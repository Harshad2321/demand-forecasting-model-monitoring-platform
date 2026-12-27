# Decision brief · Where the pilot should start

**Recommendation for the planning director**

Pilot Weekday 56 alongside the top-down research challenger in shadow mode on established food lines. Keep planners responsible for purchase orders. Defer automation for intermittent products and investigate WI_1 and CA_4 before expanding. Measure the number of affected locations alongside units served.

### What the study answers

Daily unit forecasts drive replenishment. Systematic underforecasting can cause lost sales. Excess orders tie up working capital. The study asks whether a more stable estimate improves forecasts, whether that estimate supports a transparent stocking policy and whether the organization could reverse a bad deployment. It covers 30 products at ten stores and excludes warehouse capacity, supplier routing, channel allocation, markdowns, perishability and purchase execution.

**Decision requirements**

| Owner | Decision | Evidence required |
|---|---|---|
| Demand planner | Review orders by store and product | Expected cycle demand, opening inventory assumptions, safety allowance and historical errors |
| Operations lead | Balance coverage with carrying cost | Fill, units lost, frequency and closing stock by scenario |
| Model owner | Approve a new version | Common rolling origins, bias, regional performance, intervals and rollback target |
| Data steward | Admit a new source | Checksum, daily continuity, valid key and intact event schedule |

### Evidence for a limited rollout

The preferred forecast summed to 91,852.5 units versus 91,029 sold in the final 28 days. The total difference conceals large offsetting errors. Daily store-product WAPE was 38.57%. Hobbies reached 87.38% and intermittent lines exceeded 100%. These are material operational risks even when the aggregate looks stable. A shift toward high-volume food items can make an overall score look better without fixing the tail.

### Inventory experiment

All policy variables and dollar rates are **synthetic**. Sales are the observed proxy for demand. One independent review cycle starts with five days of stock calculated from the prior 28-day mean and rounded up. A single order is placed and received immediately before the first day's sales. The cycle length represents time to the next replenishment opportunity. It does not model a shipment arriving midway through a cycle.

For each series, sum the next L point forecasts. Add a safety allowance of buffer × daily absolute-error quantile × √L, then round up. Buy the positive difference between this target and opening stock. The square-root heuristic assumes approximately independent daily errors. It is not a calibrated lead-time quantile. Until replenishment, inventory falls to a floor of zero and unmet units are lost. No negative orders, backlogs or cross-store substitution. Each model uses its own calibration and identical initial stock.

The default seven days begin April 25, 2016. Each end-of-day unit costs $0.05 to hold. A lost unit costs $3 and each nonzero order costs $2. The rates model penalties, not margins or cash savings. Fill equals one minus lost units divided by observed units. Average stock is mean total end-of-day inventory.

| Forecast | Buffer | Fill | Pairs short | Lost units | Avg. stock | End units | Modeled cost |
|---|---:|---:|---:|---:|---:|---:|---:|
| Weekly naïve | 0 | 91.2% | 127 | 1,915 | 11,335 | 2,654 | $10,150.10 |
| Weekday 56 | 0 | 92.2% | 133 | 1,709 | 11,795 | 2,948 | $9,785.10 |
| Weekly naïve | 0.5 | 97.6% | 43 | 522 | 16,102 | 6,330 | $7,777.55 |
| Weekday 56 | 0.5 | 98.1% | 54 | 415 | 15,639 | 5,770 | $7,304.65 |
| Weekly naïve | 1 | 99.5% | 14 | 102 | 21,207 | 11,096 | $8,316.35 |
| Weekday 56 | 1 | 99.6% | 21 | 98 | 19,687 | 9,570 | $7,772.50 |

At buffer 0.5 the modeled difference was **$472.90** for one cycle. Carrying costs fell by $161.90 and lost-unit penalties by $321, offset by $10 more in fixed fees. Yet 11 additional pairs stocked out. If shelf presence matters more than volume, apply minimum service constraints per group before accepting the lower-cost policy. Doubling the selected model's buffer prevented 317 lost units but increased modeled cost by $467.85. No annualization or realized savings claim is justified.

### Implementation plan

1. **Data readiness.** The data steward reconciles stock ledgers, sales, closures, backorders, transfers and promotion publication timestamps. Require a traceable as-of snapshot before forecasting.
2. **Shadow operation.** Demand planning compares current practice and challengers on multiple holidays and quiet periods. Review high-value exceptions, sparse lines and bias by location. Evaluate a two-part model against the audited SBA benchmark for sparse lines.
3. **Controlled pilot.** Finance replaces assumed costs. Operations simulates multi-cycle replenishment with lead times, pack sizes, capacity and expiry. Test across matched store groups with spillover checks. Agree on service, inventory and guardrail criteria before the pilot.
4. **Scale decision.** Independent reviewers approve a release after shadow tests, restoration rehearsal and signed lineage. Expand only if service improvements persist after controlling for mix and uncertainty. Revert if protected segments deteriorate.

| Risk | Consequence | Mitigation |
|---|---|---|
| Sales censored by stockouts | Demand learned too low | Join availability and estimate missed sales under explicit assumptions |
| One test season and selected cohort | Inflated generalization | Repeat across seasonal blocks and a random sample of items |
| Missing or revised plans | Temporal leakage | Persist publication timestamps and withhold late revisions |
| Role-level credentials | Limited accountability | Named roles, two-person approval and external audit sink |
| Single host | Recovery depends on backups | Versioned object storage, database replication and recovery drills |
| Data rights unresolved for distribution | Inappropriate reuse | Build data artifacts locally and review upstream rights before redistribution |
