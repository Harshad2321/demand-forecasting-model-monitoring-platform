# Delivery journal

Repository initially created privately and subsequently made public. M5 evaluation archive acquired from Nixtla. Use daily SKU × store, a fixed historical cohort, calendar features and sealed temporal windows. Batch generation separates expensive model work from retrieval. This was the initial design decision. Verification follows below.

Validated 582,300 daily observations. Four validation folds selected Weekday 56 under bias and regional guardrails. Test WAPE 38.57%. Pooled ridge breached validation bias. Single-window limits produced no alerts. Added an exploratory six-window trend rule after observing monotonic degradation.

## Verified release

The delivered system is a local historical case study. A clean run rebuilds the immutable panel, scores six recipes, records a release, serves historical projections and runs a separate governance drill. The locally generated demo and any retraining runs have distinct identities.

| Verification | Result |
|---|---|
| Source quality | Verified SHA-256, 30,490 source rows, 300 selected series × 1,941 dates. No missing panel values or duplicate series |
| Selection | Four validation blocks, 33,600 cells per model. Weekday 56 validation WAPE 44.57%, bias −7.29%, coverage 90.05% |
| Holdout | 8,400 cells, WAPE 38.57%, bias +0.90%, MAE 4.18 units, RMSE 6.86 and interval coverage 88.65%. Weekly naïve WAPE 47.23% |
| Replay | Historical WAPE 44.02%, 50.55%, 51.87%, 53.19%, 54.27%, 65.08%. Rejected trial-6, approved trial-3 and restored trial-1. Returned forecast matched the original |
| Simulation | Reconciled SKU shortages and ending balances with portfolio totals. Default selected scenario lost 415 units, versus 522 for weekly naïve. All costs are hypothetical |
| Python | 51 passed, including a fresh virtual environment with pinned direct dependencies and local M5. The full-archive test skips without the archive |
| Browser | Headless Edge on Windows at 1440×1000 and 390×844. Six pages each, overflow assertions, chart hover, table search, pagination, sorting, linked filters, drill-through, horizon, CSV contents, inventory cycle control and desktop rollback and promotion. No page exceptions |
| Quality | Ruff lint and formatting, Node syntax check, release module hash regression. Browser testing caught and resolved a sort-direction collision |
| Container | Built the non-root image and started Compose. Readiness reported demo-3. Docker retrieved the source archive and reproduced the winner and holdout WAPE. A seven-day request with asof=0 returned no observations |
| Pipeline | Python entry points for pinned ingestion, batch training and an alert-triggered isolated drill. CLI job logs record success and exceptions. Protected manual retraining registers new runs without moving the live route |
| Deployment | Local Docker deployment, loopback only. CI configuration runs lint, tests, browser checks and container readiness. Local verification is independent of hosted Actions status |

### Reproduce

From the project root install the development requirements as in the [README](README.md). Windows browser checks use installed Edge. On Linux run `python -m playwright install --with-deps chromium` first. Browser checks use port 8796, an ephemeral key and a separate registry. They regenerate screenshots and an ignored contact sheet.

```sh
python bootstrap.py
python pipeline.py
python replay.py
python research.py
python confirmation.py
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

Windows 11, Intel64 Family 6 Model 186 Stepping 2, 16 logical processors, 15.6 GiB RAM. Python 3.12.10, NumPy 2.4.4 and FastAPI 0.141.1. The frozen release measured 6.703 s for data loading and evaluation, including 6.368 s for archive processing and 41.4 ms for monitoring. Release load in the warm-projection benchmark process took 182.26 ms. End process RSS was 81.5 MiB, not peak training memory. A single Weekday 56 vectorized point batch for 300 series × 28 days took 0.076 ms in the release run. This tiny kernel measurement excludes calibration, persistence and transport. The original release's 8.63 s Docker acquisition timing was not remeasured for this artifact.

The benchmark sends repeated GETs through FastAPI TestClient, one selected series or all 300, 28 days. Each case uses five warmups and 80 timed requests with one or four worker threads. Time includes routing, database lookup, aggregation on cache miss, serialization and test-client overhead. Localhost sockets, authentication of writes and TLS are excluded. The control bypasses the projection cache with the same artifact cache and response fields. Full evidence is in [control](docs/before.json) and [cached](docs/benchmark.json).

| Series | Clients | Uncached median / p95 ms | Cached median / p95 ms | Cached requests/s |
|---:|---:|---:|---:|---:|
| 1 | 1 | 3.17 / 5.91 | 1.85 / 2.42 | 515.9 |
| 1 | 4 | 11.23 / 22.55 | 4.62 / 7.90 | 696.2 |
| 300 | 1 | 24.67 / 31.80 | 5.01 / 9.05 | 181.6 |
| 300 | 4 | 106.23 / 138.52 | 15.81 / 23.57 | 237.3 |

Repeated conversions and per-row metric calculations motivated caching immutable arrays and bounded projections. Full-panel response serialization still dominates warm reads. Direct JSON responses avoid another recursive pass through already native data. No causal claim about tail behavior or production capacity follows from one short run. For mixed filters, measure miss rates, page sizes and real HTTP tails before increasing worker count.

### Limitations and remaining work

- The study uses a selected Walmart cohort and an initial holdout and one adjacent forward month. No public redistribution authorization was established. See [research notes](docs/research.md).
- No live sales, inventory feed, promotion snapshots, automatic ordering or real financial impact. Add point-in-time watermarks, monitoring for evolving schemas and independent seasonal replication before a pilot.
- The replay is a retrospective experiment. Its trend detector needs prospective validation. The app exposes five issue dates, a separate baseline timeline and release-specific diagnostics.
- Shared or split role secrets, local audit and SQLite are demonstration controls. Production requires named roles, external monitoring, signed artifacts, tested backups, distributed job handling and approved data rights.
- No paid infrastructure, publicly hosted application or client deployment. The [business brief](docs/decision.md) sets out a staged adoption plan.

## Engineering audit and planning redesign

- The [requirements audit](docs/audit.md) maps the findings, fixes and remaining deployment work. [Study protocol](docs/protocol.md) records the additional forward comparison before scoring. On the next month, top-down allocation reached 38.44% WAPE and Weekday 56 reached 39.01%. Review the coverage trade-off before adopting either.
- Verified the five issue dates independently against the archived fold/test metrics. Tested zero maturity, partial maturity, as-of order availability, corrupt and inconsistent release evidence, role separation, stale approval and release-specific residual alignment. Local isolated environment completed all 51 cases with M5 present.
- Browser checks now include the issue-date picker, playback, uncertainty visibility, heatmap drill-through, release and segment selectors, product drawer, saved review, draft impact, CSV, undo, at-issue inventory state and routing changes. Current screenshots include [desktop](docs/review.png) and [mobile](docs/review-mobile.png) order reviews.
- Rebuilt Compose, checked readiness and exercised the isolated replay in Docker and Python. The simulation restored the original version on rollback. Benchmark JSON and the table above were regenerated against the expanded payload.
