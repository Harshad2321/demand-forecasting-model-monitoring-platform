"""Acquire and cache the local release only when it does not already exist."""

import os
import tempfile
from pathlib import Path

from data import digest
from pipeline import build


def ensure_demo():
    path = Path(os.environ.get("TALLY_DEMO", "demo.gz"))
    if path.name != "demo.gz":
        raise ValueError("TALLY_DEMO must end in demo.gz")
    sidecar = path.with_suffix(".sha256")
    if path.exists() or sidecar.exists():
        if not (
            path.is_file()
            and sidecar.is_file()
            and digest(path) == sidecar.read_text().strip()
        ):
            raise ValueError(
                "Invalid local release. Restore demo.gz and demo.sha256 as a pair."
            )
        return path

    path.parent.mkdir(parents=True, exist_ok=True)
    print(
        "Preparing local M5 release from the checksum-pinned research archive",
        flush=True,
    )
    with tempfile.TemporaryDirectory(dir=path.parent) as tmp:
        candidate = Path(tmp) / "demo.gz"
        build(candidate)
        candidate.replace(path)
        candidate.with_suffix(".sha256").replace(sidecar)
    return path


if __name__ == "__main__":
    print("Ready", ensure_demo())
