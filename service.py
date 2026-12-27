"""Filtered projections over a fixed forecast vintage."""

from functools import lru_cache

import numpy as np

from data import day
from forecast import metrics
from inventory import simulate
from pipeline import TEST
from registry import load, resolve


def catalog(db):
    live, prior = db.execute("select * from route").fetchone()
    versions = []
    for v, retired in db.execute("select version,retired from models order by rowid"):
        _, d, m = resolve(db, v)
        versions.append(
            dict(
                id=v,
                retired=retired,
                **{
                    key: m[key]
                    for key in [
                        "name",
                        "validation",
                        "states",
                        "test",
                        "reasons",
                        "seconds",
                        "folds",
                        "batch_ms",
                    ]
                },
            )
        )
    _, d, _ = resolve(db, live)
    return dict(
        live=live,
        prior=prior,
        versions=versions,
        keys=d["keys"],
        audit=[
            list(row)
            for row in db.execute("select * from audit order by rowid desc limit 60")
        ],
        jobs=list(db.execute("select * from jobs order by start desc limit 10")),
        ack=[r[0] for r in db.execute("select * from ack")],
        **{
            key: d[key]
            for key in [
                "monitor",
                "quality",
                "config",
                "code",
                "seconds",
                "monitor_seconds",
                "load_seconds",
                "python",
                "numpy",
            ]
        },
    )


def view(db, version=None, **kwargs):
    v, _, _ = resolve(db, version)
    path, sha, idx = db.execute(
        "select path,sha,idx from models where version=?", (v,)
    ).fetchone()
    return projection(path, sha, idx, v, **kwargs)


@lru_cache(maxsize=96)
def projection(
    path,
    sha,
    idx,
    v,
    item=None,
    store=None,
    category=None,
    state=None,
    horizon=28,
    lead=7,
    buffer=0.5,
    cover=5,
    holding=0.05,
    shortage=3,
    asof=28,
):
    d = load(path, sha)
    m = d["models"][idx]
    mask = [
        i
        for i, key in enumerate(d["keys"])
        if all(
            not q or q == value for q, value in zip((item, store, category, state), key)
        )
    ]
    if not mask:
        raise LookupError("No matching store-product series")
    hist = np.asarray(d["history"])[mask]
    a = np.asarray(d["observed"])[mask, :horizon]
    opening = np.ceil(hist[:, -28:].mean(1) * cover)
    lead = min(lead, horizon)

    def arrays(model):
        return np.asarray(model["forecast"])[mask, :horizon], np.asarray(
            model["width"]
        )[mask, None]

    p, w = arrays(m)
    total = p.sum(0)
    width = (
        float(
            np.quantile(
                abs(np.asarray(m["residuals"])[mask].sum(0)), 0.9, method="higher"
            )
        )
        if len(mask) > 1
        else float(w[0, 0])
    )
    n = min(asof, horizon)

    def evaluate(y, x, band):
        return metrics(y[..., :n], x[..., :n], band) if n else None

    def policy(model):
        return (
            simulate(a, *arrays(model), lead, buffer, opening, holding, shortage)
            if asof >= lead
            else None
        )

    scenario = policy(m)
    balance = opening + scenario["orders"] - a[:, :lead].sum(1) if scenario else None
    rows = []
    for r, i in enumerate(mask):
        rows.append(
            dict(
                key=d["keys"][i],
                units=float(p[r].sum()),
                actual=int(a[r, :n].sum()) if n else None,
                opening=int(opening[r]),
                order=scenario["orders"][r] if scenario else None,
                expected=float(p[r, :lead].sum()),
                short=max(0, int(-balance[r])) if scenario else None,
                surplus=max(0, int(balance[r])) if scenario else None,
                safety=float(w[r, 0] * np.sqrt(lead) * buffer),
                metrics=evaluate(a[r], p[r], w[r]),
            )
        )
    return dict(
        version=v,
        name=m["name"],
        origin=day(TEST),
        through=day(TEST + n),
        dates=[day(t) for t in range(TEST - 55, TEST + horizon + 1)],
        history=hist.sum(0).tolist(),
        actual=a[:, :n].sum(0).tolist(),
        forecast=total.tolist(),
        lower=np.maximum(0, total - width).tolist(),
        upper=(total + width).tolist(),
        metrics=evaluate(a, p, w),
        aggregate=evaluate(a.sum(0), total, width),
        rows=rows,
        weeks=[
            metrics(a[:, i : min(i + 7, n)], p[:, i : min(i + 7, n)], w)
            for i in range(0, n, 7)
        ],
        stores={
            store_id: evaluate(a[mask_store], p[mask_store], w[mask_store])
            for store_id in sorted({r["key"][1] for r in rows})
            if (mask_store := [r["key"][1] == store_id for r in rows])
        },
        scenario=scenario,
        baseline=policy(d["models"][0]),
        lead=lead,
    )
