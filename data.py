"""Acquire the immutable M5 snapshot and construct a deterministic research panel."""

import csv
import hashlib
import io
import time
import urllib.request
import zipfile
from datetime import date, timedelta
from pathlib import Path

import numpy as np

SOURCE = "https://github.com/Nixtla/m5-forecasts/raw/main/datasets/m5.zip"
SHA = "cc704ba15d6802f8262e6ec7d4c6041e4ad6366a94365e8c84f721e450eed774"
START = date(2011, 1, 29)


def day(i):
    return (START + timedelta(days=int(i) - 1)).isoformat()


def digest(path):
    with open(path, "rb") as f:
        return hashlib.file_digest(f, "sha256").hexdigest()


def acquire(path):
    if not path.exists():
        tmp = path.with_suffix(".part")
        for i in range(3):
            try:
                urllib.request.urlretrieve(SOURCE, tmp)
                if digest(tmp) != SHA:
                    raise ValueError("unexpected download")
                tmp.replace(path)
                break
            except Exception:
                if i == 2:
                    raise
                time.sleep(2**i)
    if digest(path) != SHA:
        raise ValueError("archive integrity failure")


def validate(y, keys, dates):
    if y.ndim != 2 or not y.size or y.shape != (len(keys), len(dates)):
        raise ValueError("panel shape")
    if len(set(keys)) != len(keys):
        raise ValueError("duplicate key")
    if list(dates) != [day(i + 1) for i in range(len(dates))]:
        raise ValueError("calendar gap")
    if not np.isfinite(y).all() or (y < 0).any() or (y % 1).any():
        raise ValueError("unknown or invalid sales")


def ingest(path=Path("m5.zip")):
    acquire(path)
    with zipfile.ZipFile(path) as z:

        def stream(name):
            return io.TextIOWrapper(z.open(name + ".csv"), encoding="utf8")

        cal = list(csv.DictReader(stream("calendar")))[:1941]
        rows = csv.reader(stream("sales_train_evaluation"))
        if next(rows) != ["item_id", "dept_id", "cat_id", "store_id", "state_id"] + [
            f"d_{i}" for i in range(1, 1942)
        ]:
            raise ValueError("sales schema")
        scores = {}
        all_rows = []
        for item, dept, cat, store, state, *v in rows:
            a = np.asarray(v, dtype=np.int32)
            if (
                state != store[:2]
                or not item.startswith(dept + "_")
                or not dept.startswith(cat + "_")
            ):
                raise ValueError("hierarchy")
            scores[cat, item] = scores.get((cat, item), 0) + int(a[:900].sum())
            all_rows.append(((item, store, cat, state), a))
        if len(all_rows) != 30490:
            raise ValueError("incomplete source")
        chosen = set()
        for c in ["FOODS", "HOUSEHOLD", "HOBBIES"]:
            ranked = sorted(
                (i for cat, i in scores if cat == c), key=lambda i: (-scores[c, i], i)
            )
            chosen.update(ranked[:8] + ranked[len(ranked) // 2 : len(ranked) // 2 + 2])
        keys, y = zip(*sorted((k, a) for k, a in all_rows if k[0] in chosen))
        y = np.array(y, float)
        validate(y, keys, [r["date"] for r in cal])
        if len(keys) != 300:
            raise ValueError("panel coverage")
        snap = np.array([[int(r["snap_" + k[3]]) for r in cal] for k in keys])
        events = np.array([r["event_name_1"] != "NA" for r in cal], int)
        if not np.isin(snap, [0, 1]).all():
            raise ValueError("SNAP flag")
        return y, np.array(keys), snap, events


if __name__ == "__main__":
    y, k, s, e = ingest()
    print(y.shape, y.sum(), y.max(), day(y.shape[1]))
