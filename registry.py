"""SQLite control plane. Immutable checksummed JSON bundles, transactional routing."""

import gzip
import json
import sqlite3
import time
from contextlib import contextmanager
from functools import lru_cache
from pathlib import Path

import numpy as np

from data import SHA, digest
from forecast import MODELS
from pipeline import ROOT, TEST, gate


@lru_cache(maxsize=3)
def load(path, sha):
    path = Path(path)
    if digest(path) != sha:
        raise ValueError("Bundle integrity failure")
    data = json.loads(gzip.decompress(path.read_bytes()))
    q = data["quality"]
    if (
        q["source"] != SHA
        or q["missing"]
        or q["duplicates"]
        or data["origin"] != TEST
        or len(data["keys"]) != 300
    ):
        raise ValueError("Dataset contract")
    if data["models"][0]["name"] != MODELS[0]:
        raise ValueError("Baseline missing")
    for m in data["models"]:
        p = np.asarray(m["forecast"])
        w = np.asarray(m["width"])
        if (
            p.shape != (300, 28)
            or w.shape != (300,)
            or not np.isfinite(p).all()
            or not np.isfinite(w).all()
            or (p < 0).any()
            or (w < 0).any()
        ):
            raise ValueError("Invalid predictions")
        if (
            len(m["folds"]) != 4
            or m["validation"]["count"] != 33600
            or set(m["states"]) != {"CA", "TX", "WI"}
        ):
            raise ValueError("Incomplete evaluation")
        for record in [m["validation"], *m["folds"], m["states"]]:
            if not np.isfinite(list(record.values())).all():
                raise ValueError("Nonfinite evaluation")
        if m["name"] not in MODELS or any(f["count"] != 8400 for f in m["folds"]):
            raise ValueError("Evaluation contract")
        for key in ["forecast", "width", "residuals"]:
            m[key] = np.asarray(m[key])
            m[key].setflags(write=False)
    for key in ["observed", "history"]:
        data[key] = np.asarray(data[key])
        data[key].setflags(write=False)
    return data


def log(db, event, version, actor, detail=""):
    db.execute(
        "insert into audit values(?,?,?,?,?)",
        (time.time(), event, version, actor, detail),
    )


def register(db, path, actor):
    sha = path.with_suffix(".sha256").read_text().strip()
    data = load(str(path), sha)
    for i, m in enumerate(data["models"]):
        v = path.stem + "-" + str(i + 1)
        db.execute("insert into models values(?,?,?,?,0)", (v, str(path), sha, i))
    log(db, "Registered", path.stem, actor, data["winner"])
    return data


def resolve(db, v=None):
    if not v:
        v = db.execute("select live from route").fetchone()[0]
    row = db.execute("select path,sha,idx from models where version=?", (v,)).fetchone()
    if not row:
        raise LookupError("Unknown version")
    data = load(row[0], row[1])
    return v, data, data["models"][row[2]]


def switch(db, v, actor, rollback=False):
    live, prior = db.execute("select * from route").fetchone()
    if rollback:
        if not prior:
            raise ValueError("No rollback target")
        v = prior
    _, data, m = resolve(db, v)
    if db.execute("select retired from models where version=?", (v,)).fetchone()[0]:
        raise ValueError("Retired model")
    if not rollback:
        _, base_data, current = resolve(db, live)
        failures = gate(m, data["models"][0]) + gate(m, current)
        if (
            data["keys"] != base_data["keys"]
            or data["config"]["calibration_end"]
            != base_data["config"]["calibration_end"]
        ):
            failures.append("Different evaluation protocol")
        if failures:
            detail = ", ".join(dict.fromkeys(failures))
            log(db, "Rejected", v, actor, detail)
            return detail
    db.execute("update route set live=?, prior=?", (v, None if rollback else live))
    log(db, "Rollback" if rollback else "Promoted", v, actor, live)
    return ""


def initialize(db, bootstrap=True):
    db.execute(
        "create table if not exists models(version text primary key,path text,sha text,idx integer,retired integer)"
    )
    db.execute("create table if not exists route(live text,prior text)")
    db.execute(
        "create table if not exists audit(at real,event text,version text,actor text,detail text)"
    )
    db.execute("create table if not exists ack(id text primary key)")
    db.execute("create table if not exists jobs(start real,status text,detail text)")
    if bootstrap and not db.execute("select count(*) from route").fetchone()[0]:
        data = register(db, Path("demo.gz"), "replay")
        db.execute("insert into route values('demo-1',NULL)")
        log(db, "Bootstrap", "demo-1", "replay")
        winner = next(
            i for i, m in enumerate(data["models"], 1) if m["name"] == data["winner"]
        )
        switch(db, "demo-6", "replay")
        switch(db, "demo-" + str(winner), "replay")


@contextmanager
def connection(write=False):
    ROOT.mkdir(exist_ok=True, parents=True)
    db = sqlite3.connect(ROOT / "control.sqlite", timeout=10)
    try:
        with db:
            db.execute("begin immediate" if write else "begin")
            yield db
    finally:
        db.close()


def init():
    with connection(True) as db:
        initialize(db)
