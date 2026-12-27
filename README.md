# Tallyline
## Demand Forecasting & Model Monitoring Platform

**Harshad Agrawal** · [Harshad2321](https://github.com/Harshad2321) · B.Tech in Artificial Intelligence and Machine Learning, Symbiosis Institute of Technology, Pune

An independent retail ML case study. A planner must decide which orders to place. A model owner must decide whether to trust a challenger. Tallyline makes both decisions inspectable using the same historical forecasts.

**The result** · A weekday average over eight weeks reduced held-out WAPE from **47.23% to 38.57%** against weekly naïve. Ridge had lower validation error but breached the bias guardrail. Inventory outcomes were mixed. Fewer units went unfilled while more store-product pairs experienced a shortage in one simulated cycle.

![Tallyline demand overview with historical sales and a calibrated forecast band](docs/overview.png)

### What changed after the engineering audit

[Audit findings and evidence](docs/audit.md) · [Independent check protocol](docs/protocol.md) · [Replenishment desk](docs/inventory.png) · [Product drawer](docs/review.png)

Choose a forecast date and play through the actuals. Click a heatmap cell to isolate a store and category. Open an inventory gap, adjust a draft quantity and record the reason. Switch the ledger to **With draft** to compare projected shortages and simulated costs. Export the reviewed plan or undo the edit. Changes remain local to your browser.

The follow-up study compared two additional research methods. Top-down allocation reduced WAPE from 39.01% to 38.44% against Weekday 56 on **May 23 – June 19, 2016**, with weaker interval coverage. These are independent research results, separate from the six registered recipes and the original test below.

### Run locally

```sh
git clone --depth 1 https://github.com/Harshad2321/demand-forecasting-model-monitoring-platform.git
cd demand-forecasting-model-monitoring-platform
docker compose up --build -d --wait
```

Open [Tallyline](http://127.0.0.1:8765), [API docs](http://127.0.0.1:8765/docs) or [readiness](http://127.0.0.1:8765/ready). On first start the service downloads the 50 MB checksum-pinned M5 archive, builds six small forecasting recipes and caches the research release in the Compose volume. Review [source terms](docs/research.md) before downloading. The default issue is **April 24, 2016**. Use the date picker to compare four earlier validation issues. All dates, forecasts and realized outcomes refer to historical M5 sales. Subsequent starts reuse the local artifacts. For a download-free tour, see the screenshots below. Registry changes are disabled until you configure an operator key in the [runbook](docs/operations.md).

### Reproduce locally with Python 3.12

Create a virtual environment with `python -m venv .venv`. Activate with `.venv\Scripts\Activate.ps1` in PowerShell or `source .venv/bin/activate` on Unix. Run from the repository root.

```sh
python -m pip install -r requirements-dev.txt
python bootstrap.py
python pipeline.py
python replay.py
python research.py
python confirmation.py
python -m pytest -q
python -m uvicorn app:app --port 8765
```

Stop Compose first with `docker compose down` if reusing its port. The first data command downloads and verifies the [M5 research archive](https://github.com/Nixtla/m5-forecasts/tree/main/datasets). Review [source terms and restrictions](docs/research.md) before use. The CLI writes separate experiments under `runtime/v3`. The API retraining action also registers them. Neither replaces the locally generated demo.

### What to explore

| Workspace | Question | Desktop | Phone |
|---|---|---|---|
| Demand overview | How does the forecast compare to actual units? | [View](docs/overview.png) | [View](docs/overview-mobile.png) |
| Forecast explorer | Which stores or horizon weeks have the largest misses? | [View](docs/explorer.png) | [View](docs/explorer-mobile.png) |
| Inventory planning | Who runs short when buffer or cycle length changes? | [View](docs/inventory.png) | [View](docs/inventory-mobile.png) |
| Model registry | Why did the most accurate validation model fail? | [View](docs/registry.png) | [View](docs/registry-mobile.png) |
| Monitoring | Is rising error accompanied by distribution shifts? | [View](docs/monitoring.png) | [View](docs/monitoring-mobile.png) |
| Data & system | Which snapshot, timings and job outcomes apply? | [View](docs/system.png) | [View](docs/system-mobile.png) |

### Evidence

300 daily item-store series, 30 products, ten stores, three states. Four non-overlapping 28-day validation blocks precede a 28-day holdout from April 25 through May 22, 2016. Selection used validation only. Daily interval coverage on the winning model reached **88.65%** against a nominal 90%.

| Recipe | Validation WAPE | Validation bias | Test WAPE | Test MAE | Test RMSE |
|---|---:|---:|---:|---:|---:|
| Last value | 63.99% | +15.32% | 51.87% | 5.62 | 9.41 |
| Weekly naïve | 52.60% | −6.88% | 47.23% | 5.12 | 8.39 |
| Mean 28 | 46.60% | −6.37% | 41.24% | 4.47 | 7.57 |
| **Weekday 56** | **44.57%** | **−7.29%** | **38.57%** | **4.18** | **6.86** |
| Ridge 10 | 44.20% | −11.95% | 39.31% | 4.26 | 6.79 |
| Ridge 1000 | 44.20% | −11.97% | 39.30% | 4.26 | 6.79 |

### How it works

```mermaid
flowchart LR
  A[M5 ZIP] --> B[Integrity and panel checks]
  B --> C[NumPy temporal backtests]
  C --> D[Gzip JSON release]
  D --> E[SQLite registry and audit]
  E --> F[FastAPI batch retrieval]
  F --> G[Planner and model workspaces]
  G -->|Authenticated decisions| E
  B --> H[Delayed outcome replay]
  H -->|Offline trigger| C
```

The API resolves routing on every request. A bounded cache reuses projections per version and filter set. A local benchmark measured **5.01 ms** median for repeated 300-series requests at one client versus **24.67 ms** with projection caching disabled. These in-process results exclude network time. The verification suite includes 51 Python tests, six workspaces at two viewport sizes and a separate lifecycle drill.

### Project guide

- [Research, data dictionary, model cards and evaluation](docs/research.md)
- [Architecture, API, model governance and recovery](docs/operations.md)
- [Executive decision brief and implementation plan](docs/decision.md)
- [Verification record and benchmark protocol](PROGRESS.md)
- [Portfolio case study, résumé bullets and demo](docs/portfolio.md)
- [Interview questions and defensible answers](docs/interview.md)

### Boundaries

The cohort favors established products. Observed unit sales can be constrained by availability. Price plans, inventory, purchase orders and reliable closure signals are absent from the model. Historical batches do not produce today's replenishment orders. The public code does not confer rights to M5 data. A live rollout would need point-in-time ingestion, additional untouched test seasons, independent approvers, durable monitoring, a supply feed and a prospective pilot.
