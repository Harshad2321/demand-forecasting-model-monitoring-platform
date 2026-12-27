"""Score the frozen research panel once against the next M5 block."""

import csv
import io
import json
import zipfile
from pathlib import Path

import numpy as np

from data import SHA, digest, ingest
from forecast import metrics, predict
from research import allocate, sba


def issue(panel, t):
    y, keys, *_ = panel
    local = predict(panel, t, "Weekday 56")
    return {
        "Weekly naive": predict(panel, t, "Weekly naive"),
        "Weekday 56": local,
        "Top down": allocate(y[:, :t], keys[:, 0], local),
        "SBA": sba(y[:, :t]),
    }


def freeze(panel):
    y = panel[0]
    blocks = [(t, issue(panel, t)) for t in range(1633, 1801, 28)]
    forecasts = issue(panel, 1941)
    return {
        name: (
            p,
            np.quantile(
                abs(
                    np.concatenate(
                        [y[:, t : t + 28] - pred[name] for t, pred in blocks], axis=1
                    )
                ),
                0.9,
                axis=1,
                method="higher",
            )[:, None],
        )
        for name, p in forecasts.items()
    }


def outcomes(path, keys):
    with zipfile.ZipFile(path) as z:
        rows = csv.reader(
            io.TextIOWrapper(z.open("sales_test_evaluation.csv"), encoding="utf8")
        )
        if next(rows) != ["item_id", "dept_id", "cat_id", "store_id", "state_id"] + [
            f"d_{t}" for t in range(1942, 1970)
        ]:
            raise ValueError("Invalid confirmation schema")
        out = {}
        cohort = set(map(tuple, keys))
        for item, dept, cat, store, state, *values in rows:
            key = item, store, cat, state
            if key in cohort:
                if key in out or len(values) != 28:
                    raise ValueError("Duplicate or incomplete label block")
                out[key] = [int(v) for v in values]
        if set(out) != cohort:
            raise ValueError("Incomplete cohort")
        a = np.array([out[tuple(k)] for k in keys])
        if (a < 0).any():
            raise ValueError("Negative sales")
        return a


def run():
    panel = ingest()
    forecasts = freeze(panel)
    y, keys, *_ = panel
    sparse = (y[:, -56:] == 0).mean(1) > 0.5
    actual = outcomes(Path("m5.zip"), keys)
    report = dict(
        source=SHA,
        code=digest("confirmation.py"),
        research=digest("research.py"),
        origin="2016-05-22",
        end="2016-06-19",
        models={},
    )
    for name, (p, w) in forecasts.items():
        report["models"][name] = dict(
            overall=metrics(actual, p, w),
            sparse=metrics(actual[sparse], p[sparse], w[sparse]),
            regions={
                s: metrics(
                    actual[keys[:, 3] == s], p[keys[:, 3] == s], w[keys[:, 3] == s]
                )
                for s in np.unique(keys[:, 3])
            },
        )
    return report


if __name__ == "__main__":
    report = run()
    Path("docs/confirmation.json").write_text(
        json.dumps(report, indent=2, allow_nan=False) + "\n"
    )
    for name, v in report["models"].items():
        print(
            name,
            v["overall"],
            v["sparse"]["wape"],
            {s: m["wape"] for s, m in v["regions"].items()},
        )
