# System design and operations

## Runtime boundaries

```mermaid
flowchart TD
  subgraph Batch
    A[Nixtla M5 archive] --> B[data.py integrity and calendar]
    B --> C[Daily panel and known schedules]
    C --> D[forecast.py fit and calibration]
    C --> E[monitor.py historical replay]
    D --> F[pipeline.py selection and scoring]
    E --> F
    F --> G[Immutable JSON gzip and SHA-256]
  end
  G --> H[registry.py SQLite control plane]
  H --> I[service.py filtered projections]
  I --> J[inventory.py cycle simulation]
  J --> K[FastAPI]
  K --> L[Browser and API clients]
  L -->|Operator actions| H
  L -->|Authenticated retraining| F
```

`app.py` owns HTTP validation, authentication, job control and process counters. `web/` contains the same-origin application with SVG charts. There is no online model inference or browser-side refitting. Every displayed prediction is a slice of a precomputed batch. A 96-entry projection cache is keyed by path, checksum, recipe index, version and controls after routing is resolved. The release cache holds three decompressed bundles and checks file metadata before reuse. One process serves the local deployment.

**Why this stack.** NumPy broadcasting makes one direct forecast over all series cheap. ZIP streaming and an in-memory panel avoid an extra warehouse for a fixed archive. A Python entry point makes a bounded dependency graph inspectable. Airflow or Dagster would help with multiple sources, partition backfills and distributed retries. A custom SQLite registry plus immutable files keeps runs queryable without MLflow infrastructure. The trade-off is single-host coordination, limited concurrent writes, local retention and no independent identity provider. Adopt an external registry, object storage and an event ledger before sharing across hosts.

## Monitoring sequence

```mermaid
sequenceDiagram
  participant R as Replay clock
  participant B as Weekly baseline
  participant M as Monitor
  participant T as Trainer
  participant G as Trial registry
  R->>B: Calibrate through day 1633
  loop Six 28-day blocks
    B->>M: Issue at origin t with seasonal-1633
    R->>M: Reveal through t+28
    M->>M: Score same keys and horizons
  end
  M->>T: High severity trend triggers offline trial
  T->>G: Register after validation and test reporting
  G->>G: Reject last value, approve eligible winner
  G->>G: Resolve new forecast and roll back
```

`python replay.py` runs this policy in an isolated in-memory database using a temporary release. A fresh drill cannot change serving. The weekly baseline is fitted by calibrating historical errors and refreshing its last-week state at each origin. All targets are withheld until maturity. The challenger comparison fits ridge on an earlier prefix, calibrates on the now-mature history and scores four new blocks. The simulated reviewer exercises the same switching and retrieval functions used by the API. The demo release also captures the monitoring windows. The live monitoring screen explicitly shows this baseline timeline, independent of today's selected registry version.

**Signals.** Compare each 28-day window with the window ending 364 days earlier. This preserves weekdays but moving holidays may differ. For equal empirical sample sizes, mean absolute distance between sorted arrays computes one-dimensional Wasserstein distance. Apply it to 8,400 daily sales, 300 trailing means and 8,400 actual-minus-predicted residuals. Total variation is half the L1 difference in category sales shares. Measure WAPE, bias, coverage and elapsed model age separately. Changes in feature mix or target volume do not identify a changed conditional relationship.

Use the higher empirical 95th percentile from 26 preceding four-week windows as a review threshold for each distance and WAPE. This operational choice tolerates roughly an upper-tail window per twenty under similar conditions. Dependence, multiple signals and small samples prevent treating it as a calibrated false-alarm rate. None crossed the individual limits in the monitored period. A separate exploratory warning fires on six strictly rising WAPE readings. Under independent continuous exchangeable readings a specified six-block run has probability 1/720. Retail readings are dependent and this rule was added after review. Validate it prospectively. Do not infer concept drift from the holiday peak.

**Triage.** Confirm reporting completeness, series composition and the forecast vintage first. Inspect promotion calendars, zero runs, store closures and residuals by horizon. Acknowledge the event after assigning an owner. Compare recent patterns to a matched seasonal window. Rebuild a candidate on confirmed degradation or schedule a review when enough new data matures. Require policy review before activation. Acknowledgement records an audit event and leaves the evidence visible.

## Governance and artifact lineage

```mermaid
stateDiagram-v2
  [*] --> Registered: checked bundle
  Registered --> Registered: rejected attempt
  Registered --> Live: operator and gates
  Live --> Fallback: successor approved
  Fallback --> Live: rollback
  Registered --> Retired: operator
  Live --> Registered: rollback to fallback
```

Bundles record data checksum, hashes of the five batch modules, Python and NumPy versions, split configuration, deterministic fitting, penalties, coefficients, calibration errors, timings, folds, segment scores, forecasts and simulations. `python pipeline.py 10` selects only the 10 penalty plus local recipes. Omit arguments for the canonical grid. Each successful CLI invocation emits a unique gzip file, sidecar checksum and job-log entry. Failures append diagnostic JSON lines. `bootstrap.py` generates `demo.gz` and its checksum locally at first start. The default Python path is the project root. You can supply a previously downloaded, matching archive through `M5_PATH`. The startup transaction registers six historical versions, bootstraps weekly naïve, rejects last value and applies the validation winner once. A restart preserves the current route.

The models table stores version, path, SHA, index and retirement. Route contains live and prior. Audit stores time, action, version, actor and detail. Jobs tracks the server's retraining attempts. Ack records incident IDs for this fixed timeline. Version identities use a run stem and one-based recipe index. SQLite immediate transactions serialize decisions. A failed registration rolls back metadata. Unreferenced files may require archival.

Validation requires strictly lower WAPE than weekly naïve and current champion, ≤10% absolute bias, ≥85% coverage and ≤2 percentage points of state regression against each. These illustrative risk limits express a tolerance of one systematically misplanned unit per ten, five points of interval undercoverage and a cap on regional harm. Business owners must revisit them against real constraints. Code validates panel metadata, finite evaluation fields, fold counts and forecast shapes. A tie fails. Rollback consumes one previously approved fallback and bypasses the improvement requirement. Neither live nor fallback may be retired. Retired versions remain available for explicit historical comparison.

Trust is local. Checksums detect accidents, not an attacker able to rewrite both metadata and files. Accept artifacts only from the trusted pipeline. No pickle, arbitrary file upload or user-selected filesystem path. Use signed provenance, separate training and approval identities, reviewer comments, immutable audit storage, rate limiting and a shadow deployment for real use.

## Runbook

Default Compose uses port 8765 on loopback, a non-root container, read-only root filesystem, two CPUs, 2 GiB memory, a private named volume and no Linux capabilities. No public host is provisioned. Read endpoints expose the historical panel. Keep the service local.

To exercise operator controls set a private random value of 16 or more characters before startup. Use a password manager or a shell prompt. For PowerShell 7 run the following in the project folder.

```powershell
$env:TALLY_KEY = Read-Host "Local operator key" -MaskInput
docker compose up -d --build --wait
```

Enter the same key in the action dialog. For a Python server set the environment variable in its shell before launching Uvicorn. No default operator password exists. The single shared key is a local demonstration option. Split roles are documented below. Recreate the container after changing or removing the variable. Avoid logging the key or storing it in Git. Use TLS and individual authenticated roles before serving over a network.

| Route | Semantics |
|---|---|
| GET /health and /ready | Process availability and routed artifact integrity |
| GET /api/catalog | Registered versions, tests, folds, lineage, alerts, jobs and last 60 audit actions |
| GET /api/forecast | Scope by item, store, category, state and version. Horizon 1–28. As-of maturity 0–28 |
| POST /api/batch | Array of 1–20 selections using the same fields. One consistent database read |
| GET /api/health | Process-local counts and mean application latency |
| POST /api/operations/{action} | Bearer operator key. Actions promote, retire, rollback, retrain or ack. Query version is the target ID or alert number |

```sh
curl "http://127.0.0.1:8765/api/forecast?store=CA_3&item=FOODS_3_090&horizon=7&asof=0"
curl -H "Content-Type: application/json" -d '[{"state":"TX"},{"version":"demo-1","category":"FOODS"}]' http://127.0.0.1:8765/api/batch
```

`asof=0` hides realized units and scores. Partial maturity returns only elapsed actuals and suppresses the inventory result until the cycle is complete. The date array includes 56 history days then the requested horizon. Bands apply to the returned total. The row metrics are computed at the bottom level. The endpoint is a retrospective viewer. Catalog evaluation results remain available independently. See [OpenAPI](http://127.0.0.1:8765/openapi.json) and [FastAPI testing guidance](https://fastapi.tiangolo.com/tutorial/testing/).

The service retrain command performs a synchronous batch in a worker thread, commits a job before work, then registers challengers without switching. Cooldown is five minutes. Running jobs block duplicates for one hour before expiration on the next request. The fixed archive means repeats should tie. A CLI drill runs separately and does not provide a constantly running scheduler. If scheduled externally, run `python replay.py` against the research snapshot only. For operational use key jobs by data watermark, persist issued rows and block retries on an identical watermark.

### Recovery checklist

| Incident | Response |
|---|---|
| 403 | Confirm the server was started with an operator key. Rotate locally if exposed |
| 404 / 422 | Check exact catalog identifiers, horizon and parameter spelling. Do not map unknown SKUs to fictitious demand |
| 409 | Inspect gate reasons, fallback availability or cooldown. Leave the approved version active |
| Failed ingestion or training | Inspect jobs.log and server logs. Verify source checksum and disk space. Restore a reviewed archive at M5_PATH. Retry after cooldown |
| Corrupt bundle or unavailable route | Stop writes. Restore the original bundle and sidecar from a trusted backup, restart to clear caches and check /ready. Use the prior route if readable |
| Poor forecasts | Record evidence and affected scope. Roll back once, confirm version and sample output, then review the candidate offline |
| Database loss | Stop the service, restore the SQLite file and matching release files as one snapshot. A new empty state bootstraps the demo only and cannot recover audit history |

For backup stop Compose, snapshot the named state volume and retain the exact Git revision with its generated release. Restore to an isolated instance first. Use `docker compose logs platform` for errors, `docker compose ps` for health and `docker compose down` to stop while preserving state. Do not overwrite the local release referenced by an existing registry.

## Release 3 upgrade

The new demo contains four sets of validation predictions and a final set of test predictions. Materialized outcomes are served by store-item key, issue day, version and lead. A validation-vintage chart displays historic forecasts of the selected recipe. The eventual champion label describes the present routing decision. This does not imply the eventual winner was known on earlier dates.

- Use `GET /api/catalog` for origin IDs 1801, 1829, 1857, 1885 and 1913. Add `origin=1801&asof=7` to forecast requests for one week of actuals after the first issue. Prior comparison blocks must predate the requested origin. The time slider controls the forecast view. Catalog, monitoring and research reports have their own time scopes.
- `GET /api/monitor?version=demo-3&origin=1913&asof=7` computes daily residuals, interval scores, state metrics and numeric distances using only the first seven days of each comparison window. The reference histogram averages six calibration counts. Distances compare actual-minus-predicted errors to each historical block separately. These diagnostics do not infer drift from a single crossing.
- `GET /api/study` exposes the two frozen research reports. `GET /api/health` includes process counters. `/ready` returns 503 on a damaged routed release.
- UI promotion and rollback carry `expected` with the last seen champion ID. The service returns 409 when another decision moved the route. API clients should send this field. New bundles undergo independent recomputation of validation, fold, regional, interval and holdout evidence. Holdout reporting is checked for consistency and is excluded from the selection score.
- The locally bundled [Inter font](https://fontsource.org/fonts/inter/about) is distributed with its [OFL](../web/Inter-LICENSE.txt). Browsing does not require a font CDN.

### Roles and deployment

Set both `TALLY_TRAIN_KEY` and `TALLY_APPROVE_KEY` to distinct secrets of at least 16 characters to enable split roles. In this configuration TALLY_KEY cannot authorize any operation. A partial or duplicate pair fails closed. Trainer can retrain and acknowledge incidents. Approver can promote, retire, roll back and acknowledge. The audit identifies the role. Use separate named identities for real organizational accountability.

Compose stores control state and generated release files in `/app/state/public-v3`. Existing v2 and v3 files are retained. The first public-source launch initializes a fresh demo registry, so archive older route decisions separately. The local default is `runtime/v3`. Previous v2 files stay untouched. Do not copy the older registry over v3, since its artifacts lack historical evidence. Archive older files and their matching revision for historical access. Start the current version with `docker compose up --build -d --wait`. To reproduce the old environment, restore its revision, packaged files and v2 database together in a separate instance.

### Draft inventory workflow

The planner sees an unevaluated proposal even at day zero. Realized costs and lost quantities remain hidden until the cycle ends. Each draft quantity is a whole number from 0 to 999999. The reason is selected from a fixed list. Browser local storage is scoped by bundle digest, recipe version, issue date, product, store, effective cycle, cover, buffer and cost assumptions. Plans are device-local and can be removed with Undo review. Do not enter sensitive data. The export includes all filtered series and clearly distinguishes reviewed and pending lines. The draft never changes a model or places a real order. Switching back to the original assumptions restores the corresponding saved draft.
