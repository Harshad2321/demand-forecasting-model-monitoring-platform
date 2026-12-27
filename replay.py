"""Offline lifecycle drill. No changes to the serving registry or production credentials."""

import json
import os
import sqlite3
import tempfile
from pathlib import Path

from data import day, ingest
from monitor import replay
from pipeline import build
from registry import initialize, register, switch
from service import view


def drill():
    panel = ingest(Path(os.getenv("M5_PATH", "m5.zip")))
    # Only the historical observations available to monitoring enter the trigger.
    historical = (panel[0][:, :1801], *panel[1:])
    report = replay(historical)
    for window in report["windows"]:
        print(day(window["origin"]), window["through"], window["metrics"]["wape"])
    if not any(a["severity"] == "High" for a in report["alerts"]):
        print("No trigger. No retraining.")
        return
    with tempfile.TemporaryDirectory() as tmp, sqlite3.connect(":memory:") as db:
        initialize(db, bootstrap=False)
        path = Path(tmp) / "trial.gz"
        build(path, panel=panel)
        d = register(db, path, "offline")
        db.execute("insert into route values('trial-1',null)")
        baseline = view(db, asof=0)
        assert baseline["actual"] == []
        if not switch(db, "trial-6", "reviewer"):
            raise RuntimeError("expected rejection")
        selected = next(
            i for i, m in enumerate(d["models"], 1) if m["name"] == d["winner"]
        )
        reason = switch(db, f"trial-{selected}", "reviewer")
        if reason:
            raise RuntimeError(reason)
        new = view(db, asof=0)
        switch(db, None, "reviewer", rollback=True)
        old = view(db, asof=0)
        if new["forecast"] == old["forecast"] or old != baseline:
            raise RuntimeError("routing mismatch")
        print(
            json.dumps(
                dict(
                    alerts=report["alerts"],
                    before=baseline["name"],
                    promoted=new["name"],
                    restored=old["name"],
                    audit=list(db.execute("select event,version,detail from audit")),
                ),
                indent=2,
            )
        )


if __name__ == "__main__":
    drill()
