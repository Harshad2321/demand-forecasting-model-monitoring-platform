"""Rebuild a versioned forecast release. Each run is isolated until atomic publication."""

import gzip
import hashlib
import json
import os
import platform
import sys
import time
import traceback
import uuid
from pathlib import Path

import numpy as np

from data import SHA, day, digest, ingest
from forecast import MODELS, H, fit, metrics, predict, score, segments
from inventory import simulate
from monitor import replay

ROOT = Path(os.environ.get("LEDGER_HOME", "runtime/v3"))
TEST = 1913
ORIGINS = tuple(range(1801, TEST + 1, H))
PROTOCOL = dict(
    fit_end=1633,
    calibration_end=1801,
    test_origin=TEST,
    horizon=H,
    calibration_blocks=6,
    origins=list(ORIGINS),
    schema=3,
)


def gate(model, base):
    m, b = model["validation"], base["validation"]
    failures = []
    if m["wape"] >= b["wape"]:
        failures.append("No WAPE improvement")
    if abs(m["bias"]) > 0.1:
        failures.append("Absolute bias above 10%")
    if m["coverage"] < 0.85:
        failures.append("Coverage below 85%")
    if any(model["states"][s] > v + 0.02 for s, v in base["states"].items()):
        failures.append("Regional regression above 2 points")
    return failures


def run(panel, penalties=(10, 1000)):
    y, k, *_ = panel
    if (
        y.shape != (300, 1941)
        or len({tuple(row) for row in k}) != 300
        or not np.isfinite(y).all()
        or (y < 0).any()
        or (y % 1).any()
    ):
        raise ValueError("Invalid sales panel")
    if not set(penalties) <= {10, 1000}:
        raise ValueError("Supported penalties are 10 and 1000")
    tick = time.perf_counter()
    monitor = replay(panel)
    elapsed = time.perf_counter() - tick
    models = []
    for name in MODELS:
        start = time.perf_counter()
        penalty = int(name.split()[-1]) if name.startswith("Ridge") else None
        if penalty and penalty not in penalties:
            continue
        coef = fit(panel, 1633, penalty) if penalty else None
        residuals = np.concatenate(
            [
                panel[0][:, u : u + H] - predict(panel, u, name, coef)
                for u in range(1633, 1801, H)
            ],
            axis=1,
        )
        width = np.quantile(abs(residuals), 0.9, axis=1, method="higher")[:, None]
        folds = []
        pred = []
        for t in range(1801, TEST, H):
            p = predict(panel, t, name, coef)
            pred.append(p)
            folds.append(score(panel, t, p, width, t + H))
        a = y[:, 1801:TEST]
        p = np.concatenate(pred, 1)
        states = {
            s: metrics(a[k[:, 3] == s], p[k[:, 3] == s], width[k[:, 3] == s])["wape"]
            for s in np.unique(k[:, 3])
        }
        models.append(
            dict(
                name=name,
                penalty=penalty,
                coef=coef.tolist() if penalty else None,
                validation=metrics(a, p, width),
                states=states,
                folds=folds,
                issued=p.tolist(),
                width=width.ravel().tolist(),
                residuals=residuals.tolist(),
                seconds=time.perf_counter() - start,
            )
        )
    for model in models:
        model["reasons"] = gate(model, models[0])
    selected = min(
        [m for m in models if not m["reasons"]] or models[:1],
        key=lambda m: m["validation"]["wape"],
    )
    # Sealed selection. Only now open the out-of-time window.
    history = y[:, TEST - 56 : TEST]
    a = y[:, TEST:]
    opening = np.ceil(history[:, -28:].mean(1) * 5)
    for m in models:
        start = time.perf_counter()
        p = predict(panel, TEST, m["name"], m["coef"])
        m["batch_ms"] = (time.perf_counter() - start) * 1000
        w = np.array(m["width"])[:, None]
        m.update(
            test=metrics(a, p, w),
            segments=segments(a, p, w, k, history),
            forecast=p.tolist(),
        )
        m["simulation"] = {
            str(v): simulate(a, p, w, buffer=v, cover=opening) for v in (0, 0.5, 1)
        }
    info = dict(
        source=SHA,
        rows=y.size,
        series=len(y),
        start=day(1),
        end=day(y.shape[1]),
        zero=float((y == 0).mean()),
        missing=int(np.isnan(y).sum()),
        duplicates=len(k) - len(set(map(tuple, k))),
        p999=float(np.quantile(y, 0.999)),
        maximum=int(y.max()),
        inactive=int((history.sum(1) == 0).sum()),
    )
    return dict(
        models=models,
        winner=selected["name"],
        quality=info,
        monitor=monitor,
        monitor_seconds=elapsed,
        keys=k.tolist(),
        origin=TEST,
        archive=y[:, 1801 - 56 : TEST].astype(int).tolist(),
        history=history.astype(int).tolist(),
        observed=a.astype(int).tolist(),
        opening=opening.tolist(),
    )


def build(target, penalties=(10, 1000), panel=None):
    start = time.perf_counter()
    panel = panel or ingest(Path(os.getenv("M5_PATH", "m5.zip")))
    load = time.perf_counter() - start
    data = run(panel, penalties)
    data.update(
        load_seconds=load,
        seconds=time.perf_counter() - start,
        python=platform.python_version(),
        numpy=np.__version__,
        code={
            f.name: digest(f)
            for f in sorted(Path(".").glob("*.py"))
            if f.name
            in {"pipeline.py", "monitor.py", "data.py", "forecast.py", "inventory.py"}
        },
        config={
            "penalties": penalties,
            **PROTOCOL,
            "seed": "deterministic",
        },
    )
    blob = gzip.compress(
        json.dumps(data, allow_nan=False, separators=(",", ":")).encode(), mtime=0
    )
    tmp = target.with_suffix(".tmp")
    tmp.write_bytes(blob)
    tmp.replace(target)
    target.with_suffix(".sha256").write_text(hashlib.sha256(blob).hexdigest())
    return data


def train(penalties=(10, 1000)):
    ROOT.mkdir(exist_ok=True, parents=True)
    target = ROOT / (uuid.uuid4().hex + ".gz")
    try:
        result = build(target, penalties)
        with (ROOT / "jobs.log").open("a") as f:
            print(
                json.dumps(
                    dict(
                        run=target.stem,
                        status="complete",
                        seconds=result["seconds"],
                        at=time.time(),
                    )
                ),
                file=f,
            )
        return target, result
    except Exception:
        with (ROOT / "jobs.log").open("a") as f:
            print(
                json.dumps(
                    dict(
                        run=target.stem,
                        status="failed",
                        error=traceback.format_exc(),
                        at=time.time(),
                    )
                ),
                file=f,
            )
        raise


if __name__ == "__main__":
    target, d = train(tuple(map(int, sys.argv[1:])) or (10, 1000))
    print(target, d["quality"], d["winner"], d["seconds"], len(d["monitor"]["alerts"]))
    for m in d["models"]:
        print(m["name"], m["validation"]["wape"], m["reasons"], m["test"])
