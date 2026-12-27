import json
import logging
import os
import secrets
import threading
import time
from contextlib import asynccontextmanager
from pathlib import Path
from typing import Literal

from fastapi import (
    Body,
    Depends,
    FastAPI,
    Header,
    HTTPException,
    Query,
    Request,
    Response,
)
from fastapi.responses import JSONResponse
from fastapi.staticfiles import StaticFiles
from pydantic import BaseModel, ConfigDict, Field, field_validator

from data import digest
from pipeline import train
from registry import connection, init, log, register, resolve, switch
from service import catalog, diagnostics, view


@asynccontextmanager
async def lifespan(app):
    init()
    yield


app = FastAPI(
    title="Tallyline · Demand Forecasting & Model Monitoring Platform",
    version="2.0",
    lifespan=lifespan,
)
counts = dict(requests=0, errors=0, latency_ms=0.0, forecast_failures=0)
lock = threading.Lock()


@app.middleware("http")
async def observe(req: Request, call_next):
    start = time.perf_counter()
    try:
        res = await call_next(req)
    except Exception:
        logging.exception("request failure")
        res = JSONResponse({"detail": "Internal service failure"}, 500)
    res.headers["X-Content-Type-Options"] = "nosniff"
    res.headers["X-Frame-Options"] = "DENY"
    if req.url.path.startswith("/api"):
        with lock:
            counts["requests"] += 1
            counts["latency_ms"] += (time.perf_counter() - start) * 1000
            counts["errors"] += int(res.status_code >= 400)
            counts["forecast_failures"] += int(
                res.status_code >= 400 and req.url.path.endswith(("forecast", "batch"))
            )
    return res


@app.exception_handler(LookupError)
async def missing(req, exc):
    return JSONResponse({"detail": str(exc)}, 404)


@app.exception_handler(ValueError)
async def invalid(req, exc):
    return JSONResponse({"detail": str(exc)}, 409)


def operator(authorization: str = Header(default="")):
    # A single operator remains available for local demos. The optional two-key
    # configuration disables that shortcut and isolates approval from training.
    roles = {
        "trainer": os.getenv("TALLY_TRAIN_KEY", ""),
        "approver": os.getenv("TALLY_APPROVE_KEY", ""),
    }
    if any(roles.values()):
        if len(set(roles.values())) < 2 or any(len(k) < 16 for k in roles.values()):
            raise HTTPException(
                503, "Configure two distinct role keys of 16+ characters."
            )
    else:
        roles = {"operator": os.getenv("TALLY_KEY", "")}
    for role, key in roles.items():
        if len(key) >= 16 and secrets.compare_digest(
            authorization.encode(), ("Bearer " + key).encode()
        ):
            return role
    raise HTTPException(403, "An authorized local operator or role key is required.")


@app.get("/health")
def health():
    return {"status": "up"}


@app.get("/ready")
def ready():
    with connection() as db:
        try:
            v, _, _ = resolve(db)
        except (LookupError, ValueError, OSError) as exc:
            raise HTTPException(503, "No healthy release") from exc
        path, sha = db.execute(
            "select path,sha from models where version=?", (v,)
        ).fetchone()
        if digest(path) != sha:
            raise HTTPException(503, "Checksum mismatch")
        return {"version": v}


@app.get("/api/study")
def study():
    """Post-selection research, independent of the model registry."""
    return {
        name: json.loads(Path(f"docs/{name}.json").read_text())
        for name in ("confirmation", "sensitivity")
    }


@app.get("/api/catalog")
def overview():
    with connection() as db:
        return catalog(db)


@app.get("/api/health")
def stats():
    with lock:
        return {**counts, "mean_ms": counts["latency_ms"] / max(1, counts["requests"])}


class Selection(BaseModel):
    model_config = ConfigDict(extra="forbid", allow_inf_nan=False, str_max_length=64)
    version: str | None = None
    item: str | None = None
    store: str | None = None
    category: str | None = None
    state: str | None = None
    origin: int = Field(
        1913, description="M5 day at issuance. Available origins appear in /api/catalog"
    )
    horizon: int = Field(28, ge=1, le=28)
    asof: int = Field(
        28, ge=0, le=28, description="Number of mature days after the historical origin"
    )

    @field_validator("origin")
    @classmethod
    def known(cls, v):
        from pipeline import ORIGINS

        if v not in ORIGINS:
            raise ValueError("Unknown forecast vintage")
        return v

    lead: int = Field(7, ge=1, le=28)
    buffer: float = Field(0.5, ge=0, le=2)
    cover: int = Field(5, ge=0, le=60)
    holding: float = Field(0.05, ge=0, le=100)
    shortage: float = Field(3, ge=0, le=100)


@app.get("/api/monitor")
def monitor_release(
    version: str | None = None, origin: int = 1913, asof: int = Query(28, ge=0, le=28)
):
    """Error distribution for the chosen release. Horizons are aligned to the reveal clock."""
    with connection() as db:
        return diagnostics(db, version, origin, asof)


@app.get("/api/forecast")
def forecast(q: Selection = Query()):
    """Retrieve an issued historical forecast, optionally joined with matured outcomes."""
    with connection() as db:
        return JSONResponse(view(db, **q.model_dump()))


@app.post("/api/batch")
def batch(
    queries: list[Selection] = Body(min_length=1, max_length=20),
):
    with connection() as db:
        return JSONResponse([view(db, **q.model_dump()) for q in queries])


@app.post("/api/operations/{action}")
def operate(
    action: Literal["promote", "rollback", "retrain", "retire", "ack"],
    response: Response,
    version: str = "",
    actor: str = Depends(operator),
    expected: str | None = None,
):
    if (
        actor == "trainer"
        and action not in ("retrain", "ack")
        or actor == "approver"
        and action == "retrain"
    ):
        raise HTTPException(403, "This role cannot perform that operation.")
    with connection(True) as db:
        if (
            action in ("promote", "rollback")
            and expected is not None
            and db.execute("select live from route").fetchone()[0] != expected
        ):
            raise ValueError("Champion changed. Review the latest routing decision.")
        if action in ("promote", "rollback"):
            if action == "promote" and not version:
                raise ValueError("Choose a challenger")
            reason = switch(db, version, actor, action == "rollback")
            if reason:
                response.status_code = 409
                return {"detail": reason}
        elif action == "retire":
            resolve(db, version)
            if not version or version in db.execute("select * from route").fetchone():
                raise ValueError("Protected routing target")
            db.execute("update models set retired=1 where version=?", (version,))
            log(db, "Retired", version, actor)
        elif action == "ack":
            _, d, _ = resolve(db)
            if not any(str(a["id"]) == version for a in d["monitor"]["alerts"]):
                raise LookupError("Unknown alert")
            db.execute("insert or ignore into ack values(?)", (version,))
            log(db, "Acknowledged", version, actor)
        elif action == "retrain":
            now = time.time()
            if db.execute(
                "select 1 from jobs where start>? or (status='running' and start>?)",
                (now - 300, now - 3600),
            ).fetchone():
                raise ValueError("Training cooldown active")
            db.execute("update jobs set status='expired' where status='running'")
            log(db, "Retraining started", "", actor)
            db.execute("insert into jobs values(?,'running','')", (now,))
        else:
            raise LookupError("Unknown operation")
    if action == "retrain":
        try:
            path, _ = train()
            with connection(True) as db:
                register(db, path, actor)
                db.execute(
                    "update jobs set status='complete',detail=? where start=?",
                    (path.stem, now),
                )
        except Exception as exc:
            with connection(True) as db:
                db.execute(
                    "update jobs set status='failed',detail=? where start=?",
                    (type(exc).__name__, now),
                )
                log(db, "Training failed", "", actor, type(exc).__name__)
            logging.exception("training")
            raise HTTPException(
                503, "Training failed. Inspect jobs.log and archive access."
            ) from exc
    return {"status": "complete"}


app.mount("/", StaticFiles(directory="web", html=True))
