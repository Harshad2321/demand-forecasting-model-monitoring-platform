"""Filtered projections over a fixed forecast vintage."""

from functools import lru_cache

import numpy as np

from data import day
from forecast import metrics
from inventory import plan, simulate
from pipeline import ORIGINS, TEST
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
        origins=[
            dict(id=t, date=day(t), phase="Test" if t == TEST else "Validation")
            for t in ORIGINS
        ],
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
    origin=TEST,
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
    if origin not in ORIGINS:
        raise ValueError("Unknown origin")
    start = origin - ORIGINS[0]
    hist = d["archive"][mask, start : start + 56]
    n = min(horizon, asof)
    a = (
        d["observed"][mask, :n]
        if origin == TEST
        else d["archive"][mask, start + 56 : start + 56 + n]
    )
    opening = np.ceil(hist[:, -28:].mean(1) * cover)
    lead = min(lead, horizon)

    def arrays(model):
        pred = (
            model["forecast"][mask, :horizon]
            if origin == TEST
            else model["issued"][mask, start : start + horizon]
        )
        return pred, model["width"][mask, None]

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
    order = plan(p, w, lead, buffer, opening)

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
                order=int(order[r]),
                history=hist[r, -14:].astype(int).tolist(),
                signed_error=float((p[r, :n] - a[r]).sum()) if n else None,
                absolute_error=float(abs(p[r, :n] - a[r]).sum()) if n else None,
                projected_gap=float(max(0, p[r, :lead].sum() - opening[r])),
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
        origin=day(origin),
        phase="Test" if origin == TEST else "Validation",
        through=day(origin + n),
        dates=[day(t) for t in range(origin - 55, origin + horizon + 1)],
        baseline_forecast=arrays(d["models"][0])[0].sum(0).tolist(),
        baseline_metrics=evaluate(a, *arrays(d["models"][0])),
        comparison=[
            dict(
                date=day(u),
                phase="Test" if u == TEST else "Validation",
                **metrics(
                    d["archive"][
                        mask, 56 + u - ORIGINS[0] : 56 + u - ORIGINS[0] + horizon
                    ],
                    m["issued"][mask, u - ORIGINS[0] : u - ORIGINS[0] + horizon],
                    w,
                ),
            )
            for u in ORIGINS
            if u < origin
        ],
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
