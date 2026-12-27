"""Retrospective sensitivity study, isolated from deployment selection."""

import json
from pathlib import Path

import numpy as np

from data import SHA, digest, ingest
from forecast import H, metrics, predict
from pipeline import ORIGINS, TEST


def sba(y, alpha=0.1):
    """Croston with the Syntetos–Boylan adjustment. Initial interval starts at day one."""
    size = np.zeros(len(y))
    gap = np.zeros(len(y))
    previous = np.zeros(len(y), int)
    for t, units in enumerate(y.T, 1):
        active = units > 0
        gain = np.where(previous[active] == 0, 1.0, alpha)
        size[active] += gain * (units[active] - size[active])
        gap[active] += gain * (t - previous[active] - gap[active])
        previous[active] = t
    rate = (1 - alpha / 2) * np.divide(
        size, gap, out=np.zeros_like(size), where=gap > 0
    )
    return np.repeat(rate[:, None], H, axis=1)


def allocate(history, items, local):
    """Use each item's combined weekday profile and its stores' trailing volume shares."""
    pred = np.zeros_like(local, dtype=float)
    for item in np.unique(items):
        keep = items == item
        total = history[keep, -56:].sum(1)
        if total.sum():
            pred[keep] = local[keep].sum(0) * total[:, None] / total.sum()
    return pred


def audit(panel):
    y, keys, *_ = panel
    offsets = range(1633, TEST + 1, H)
    forecasts = {}
    for t in offsets:
        local = predict(panel, t, "Weekday 56")
        for label, p in {
            "Weekly naive": predict(panel, t, "Weekly naive"),
            "Weekday 56": local,
            "Top down": allocate(y[:, :t], keys[:, 0], local),
            "SBA": sba(y[:, :t]),
        }.items():
            forecasts.setdefault(label, {})[t] = p
    report = {}
    for label, issued in forecasts.items():
        residuals = np.concatenate(
            [abs(issued[t] - y[:, t : t + H]) for t in offsets if t < 1801], 1
        )
        width = np.quantile(residuals, 0.9, axis=1, method="higher")[:, None]
        validation = np.concatenate([issued[t] for t in ORIGINS[:-1]], 1)
        sparse = (y[:, TEST - 56 : TEST] == 0).mean(1) > 0.5
        report[label] = {
            "validation": metrics(y[:, 1801:TEST], validation, width),
            "test": metrics(y[:, TEST:], issued[TEST], width),
            "intermittent": metrics(
                y[sparse, TEST:], issued[TEST][sparse], width[sparse]
            ),
        }
    # Entire network stays together. Four independent resampled weeks are a
    # sensitivity check only, not evidence of cross-season generalization.
    a = y[:, TEST:]

    def weeks(x):
        return x.reshape(len(y), 4, 7).sum((0, 2))

    diff = weeks(
        abs(forecasts["Weekly naive"][TEST] - a)
        - abs(forecasts["Weekday 56"][TEST] - a)
    )
    draws = np.random.default_rng(2321).integers(0, 4, (10000, 4))
    gains = diff[draws].sum(1) / weeks(a)[draws].sum(1)
    return dict(
        source=SHA,
        code=digest("research.py"),
        models=report,
        gain_percentiles=np.percentile(gains, [2.5, 50, 97.5]).tolist(),
        weekly_gains=(diff / weeks(a)).tolist(),
    )


if __name__ == "__main__":
    result = audit(ingest())
    Path("docs/sensitivity.json").write_text(
        json.dumps(result, indent=2, allow_nan=False) + "\n"
    )
    for k, v in result["models"].items():
        print(k, [round(x["wape"], 5) for x in v.values()])
    print(result["gain_percentiles"], result["weekly_gains"])
