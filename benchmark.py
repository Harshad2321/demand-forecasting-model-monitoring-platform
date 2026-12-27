"""Local ASGI benchmark. Uses real routing, validation, SQLite and JSON serialization."""

import json
import os
import platform
import sys
import tempfile
import time
from concurrent.futures import ThreadPoolExecutor
from pathlib import Path

import fastapi
import numpy as np
import psutil
from fastapi.testclient import TestClient

import registry
import service
from app import app
from data import digest


def measure():
    cached = "--uncached" not in sys.argv
    if not cached:
        service.projection = service.projection.__wrapped__
    result = dict(
        projection_cache=cached,
        cpu=os.environ.get("PROCESSOR_IDENTIFIER", platform.machine()),
        threads=os.cpu_count(),
        ram_gib=round(psutil.virtual_memory().total / 2**30, 1),
        os=platform.platform(),
        python=platform.python_version(),
        numpy=np.__version__,
        fastapi=fastapi.__version__,
    )
    start = time.perf_counter()
    d = registry.load("demo.gz", digest("demo.gz"))
    result.update(
        load_ms=1000 * (time.perf_counter() - start),
        cells=d["quality"]["rows"],
        release=d["winner"],
        train_s=d["seconds"],
        batch_ms=d["models"][2]["batch_ms"],
    )
    cases = []
    with tempfile.TemporaryDirectory() as tmp:
        registry.ROOT = Path(tmp)
        with TestClient(app) as c:
            for path in ["?item=FOODS_3_090&store=CA_3", ""]:

                def request(i):
                    start = time.perf_counter()
                    resp = c.get("/api/forecast" + path)
                    resp.raise_for_status()
                    return 1000 * (time.perf_counter() - start)

                for concurrency in (1, 4):
                    for i in range(5):
                        request(i)
                    with ThreadPoolExecutor(concurrency) as pool:
                        start = time.perf_counter()
                        lat = list(pool.map(request, range(80)))
                        duration = time.perf_counter() - start
                    cases.append(
                        dict(
                            series=1 if path else 300,
                            clients=concurrency,
                            n=len(lat),
                            median_ms=round(float(np.median(lat)), 2),
                            p95_ms=round(float(np.percentile(lat, 95)), 2),
                            rps=round(len(lat) / duration, 1),
                        )
                    )
    result.update(
        cases=cases, rss_end_mib=round(psutil.Process().memory_info().rss / 2**20, 1)
    )
    print(cases)
    Path("docs/before.json" if not cached else "docs/benchmark.json").write_text(
        json.dumps(result, indent=2)
    )


if __name__ == "__main__":
    measure()
