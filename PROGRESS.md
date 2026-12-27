# Delivery journal

Private repository created. M5 evaluation archive acquired from Nixtla. Use daily SKU × store, a fixed historical cohort, calendar features and sealed temporal windows. Batch generation separates expensive model work from retrieval. This was the initial design decision. Verification follows below.

Validated 582,300 daily observations. Four validation folds selected Weekday 56 under bias and regional guardrails. Test WAPE 38.57%. Pooled ridge breached validation bias. Single-window limits produced no alerts. Added an exploratory six-window trend rule after observing monotonic degradation.

## Verified release

The delivered system is a local historical case study. A clean run rebuilds the immutable panel, scores six recipes, records a release, serves historical projections and runs a separate governance drill. The bundled demo and any retraining runs have distinct identities.

| Verification | Result |
|---|---|
| Source quality | Verified SHA-256, 30,490 source rows, 300 selected series × 1,941 dates. No missing panel values or duplicate series |
| Selection | Four validation blocks, 33,600 cells per model. Weekday 56 validation WAPE 44.57%, bias −7.29%, coverage 90.05% |
| Holdout | 8,400 cells, WAPE 38.57%, bias +0.90%, MAE 4.18 units, RMSE 6.86 and interval coverage 88.65%. Weekly naïve WAPE 47.23% |
| Replay | Historical WAPE 44.02%, 50.55%, 51.87%, 53.19%, 54.27%, 65.08%. Rejected trial-6, approved trial-3 and restored trial-1. Returned forecast matched the original |
| Simulation | Reconciled SKU shortages and ending balances with portfolio totals. Default selected scenario lost 415 units, versus 522 for weekly naïve. All costs are hypothetical |
| Python | 29 passed, including a fresh virtual environment with pinned direct dependencies and local M5. The full-archive test skips without the archive |
| Browser | Headless Edge on Windows at 1440×1000 and 390×844. Six pages each, overflow assertions, chart hover, table search, pagination, sorting, linked filters, drill-through, horizon, CSV contents, inventory cycle control and desktop rollback and promotion. No page exceptions |
| Quality | Ruff lint and formatting, Node syntax check, release module hash regression. Browser testing caught and resolved a sort-direction collision |
| Container | Built the non-root image and started Compose. Readiness reported demo-3. Docker retrieved the source archive and reproduced the winner and holdout WAPE. A seven-day request with asof=0 returned no observations |
| Pipeline | Python entry points for pinned ingestion, batch training and an alert-triggered isolated drill. CLI job logs record success and exceptions. Protected manual retraining registers new runs without moving the live route |
| Deployment | Local Docker deployment, loopback only. CI configuration runs lint, tests, browser checks and container readiness. Local verification is independent of hosted Actions status |

### Reproduce

From the project root install the development requirements as in the [README](README.md). Windows browser checks use installed Edge. On Linux run `python -m playwright install --with-deps chromium` first. Browser checks use port 8796, an ephemeral key and a separate registry. They regenerate screenshots and an ignored contact sheet.

```sh
python data.py
python pipeline.py
python replay.py
python -m pytest -q
ruff check .
ruff format --check .
node --check web/main.js
python browser_test.py
python benchmark.py --uncached
python benchmark.py
docker compose up --build -d --wait
docker compose exec -T platform python pipeline.py
```

### Performance record

Windows 11, Intel64 Family 6 Model 186 Stepping 2, 16 logical processors, 15.6 GiB RAM. Python 3.12.10, NumPy 2.4.4 and FastAPI 0.141.1. The frozen release measured 4.545 s for data loading and evaluation, including 4.367 s for archive processing and 19.7 ms for monitoring. Release load in the warm-projection benchmark process took 57.73 ms. End process RSS was 77.8 MiB, not peak training memory. A single Weekday 56 vectorized point batch for 300 series × 28 days took 0.054 ms in the release run. This tiny kernel measurement excludes calibration, persistence and transport. The separate Docker rebuild measured 8.63 s including acquisition in that environment.

The benchmark sends repeated GETs through FastAPI TestClient, one selected series or all 300, 28 days. Each case uses five warmups and 80 timed requests with one or four worker threads. Time includes routing, database lookup, aggregation on cache miss, serialization and test-client overhead. Localhost sockets, authentication of writes and TLS are excluded. The control bypasses the projection cache with the same artifact cache and response fields. Full evidence is in [control](docs/before.json) and [cached](docs/benchmark.json).

| Series | Clients | Uncached median / p95 ms | Cached median / p95 ms | Cached requests/s |
|---:|---:|---:|---:|---:|
| 1 | 1 | 2.34 / 5.23 | 1.72 / 2.10 | 561.8 |
| 1 | 4 | 7.70 / 10.06 | 4.86 / 19.85 | 596.1 |
| 300 | 1 | 15.37 / 16.14 | 8.10 / 8.66 | 122.9 |
| 300 | 4 | 63.30 / 74.23 | 30.59 / 43.98 | 126.6 |

Repeated conversions and per-row metric calculations motivated caching immutable arrays and bounded projections. Full-panel response serialization still dominates warm reads. Single-series four-client p95 worsened in this run. No causal claim about tail behavior or production capacity follows from one short run. For mixed filters, measure miss rates, page sizes and real HTTP tails before increasing worker count.

### Limitations and remaining work

- The private study uses a selected Walmart cohort and one holdout month. No public redistribution authorization was established. See [research notes](docs/research.md).
- No live sales, inventory feed, promotion snapshots, automatic ordering or real financial impact. Add point-in-time watermarks, monitoring for evolving schemas and independent seasonal replication before a pilot.
- The replay is a retrospective experiment. Its trend detector needs prospective validation. The app exposes a fixed forecast vintage and a separate historical baseline timeline.
- A shared operator secret, local audit and SQLite are demonstration controls. Production requires named roles, external monitoring, signed artifacts, tested backups, distributed job handling and approved data rights.
- No paid infrastructure, public launch or client deployment. The [business brief](docs/decision.md) sets out a staged adoption plan.
