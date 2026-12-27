"""SQLite control plane. Immutable checksummed JSON bundles, transactional routing."""

import gzip
import json
import sqlite3
import time
from contextlib import contextmanager
from functools import lru_cache
from pathlib import Path

import numpy as np

from bootstrap import ensure_demo
from data import SHA, digest
from forecast import MODELS, H, metrics
from pipeline import PROTOCOL, ROOT, TEST, gate


def check_metrics(record, expected):
    if record.keys() != expected.keys() or any(
        not np.isclose(record[k], v, rtol=1e-9, atol=1e-10) for k, v in expected.items()
    ):
        raise ValueError("Evaluation mismatch")


def matrix(value, shape, sales=False, signed=False):
    x = np.asarray(value, dtype=float)
    if (
        x.shape != shape
        or not np.isfinite(x).all()
        or (not signed and (x < 0).any())
        or (sales and (x % 1).any())
    ):
        raise ValueError("Invalid release matrix")
    x.setflags(write=False)
    return x


def verify_evidence(data):
    if any(data["config"].get(k) != v for k, v in PROTOCOL.items()):
        raise ValueError("Different evaluation protocol")
    if len(set(map(tuple, data["keys"]))) != 300 or any(
        len(k) != 4 or k[1][:2] != k[3] or not k[0].startswith(k[2] + "_")
        for k in data["keys"]
    ):
        raise ValueError("Hierarchy mismatch")
    states = np.asarray(data["keys"])[:, 3]
    if set(states) != {"CA", "TX", "WI"}:
        raise ValueError("State coverage")
    data["archive"] = matrix(data["archive"], (300, 168), True)
    data["history"] = matrix(data["history"], (300, 56), True)
    data["observed"] = matrix(data["observed"], (300, 28), True)
    if not np.array_equal(data["history"], data["archive"][:, -56:]):
        raise ValueError("History mismatch")
    a = data["archive"][:, 56:]
    for m in data["models"]:
        p = m["issued"] = matrix(m["issued"], a.shape)
        r = m["residuals"] = matrix(m["residuals"], (300, 168), signed=True)
        w = m["width"] = matrix(m["width"], (300,))
        if not np.allclose(
            np.quantile(abs(r), 0.9, axis=1, method="higher"), w, rtol=0, atol=1e-9
        ):
            raise ValueError("Calibration mismatch")
        w = w[:, None]
        check_metrics(m["validation"], metrics(a, p, w))
        for i, fold in enumerate(m["folds"]):
            sl = slice(i * H, (i + 1) * H)
            check_metrics(fold, metrics(a[:, sl], p[:, sl], w))
        for state, value in m["states"].items():
            mask = states == state
            if not np.isclose(
                value, metrics(a[mask], p[mask], w[mask])["wape"], rtol=1e-9
            ):
                raise ValueError("Regional evaluation mismatch")
        m["forecast"] = matrix(m["forecast"], (300, 28))
        check_metrics(m["test"], metrics(data["observed"], m["forecast"], w))
        if m["reasons"] != gate(m, data["models"][0]):
            raise ValueError("Gate mismatch")
    eligible = [m for m in data["models"] if not m["reasons"]] or data["models"][:1]
    if data["winner"] != min(eligible, key=lambda m: m["validation"]["wape"])["name"]:
        raise ValueError("Selection mismatch")


def load(path, sha):
    # An in-memory release must not hide a replaced or missing bundle.
    try:
        stamp = Path(path).stat()
        return _read(path, sha, stamp.st_mtime_ns, stamp.st_size)
    except (
        FileNotFoundError,
        KeyError,
        IndexError,
        TypeError,
        EOFError,
        gzip.BadGzipFile,
    ) as exc:
        raise ValueError("Unreadable release") from exc


@lru_cache(maxsize=3)
def _read(path, sha, mtime, size):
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
    recipes = [m["name"] for m in data["models"]]
    if len(set(recipes)) != len(recipes) or not set(
        (MODELS[0], MODELS[1], MODELS[2], MODELS[-1])
    ).issubset(recipes):
        raise ValueError("Invalid recipe set")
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
    verify_evidence(data)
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
    entry = db.execute("select path,sha from models where version=?", (v,)).fetchone()
    if entry and (not Path(entry[0]).is_file() or digest(entry[0]) != entry[1]):
        raise ValueError("Target integrity failure")
    _, data, m = resolve(db, v)
    if db.execute("select retired from models where version=?", (v,)).fetchone()[0]:
        raise ValueError("Retired model")
    if not rollback:
        _, base_data, current = resolve(db, live)
        failures = gate(m, data["models"][0]) + gate(m, current)
        if (
            data["keys"] != base_data["keys"]
            or not np.array_equal(data["archive"], base_data["archive"])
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
        data = register(db, ensure_demo(), "replay")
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
