# Engineering review · release 3

**Decision.** Suitable for a private engineering demonstration and supervised historical planning exercises. Keep operational purchasing disabled. The most consequential risks in the first release were trusting headline validation numbers, showing a single vintage, and coupling order generation to the availability of outcomes.

## Requirements audit

| Area reviewed | Finding and change | Verification or remaining limit |
|---|---|---|
| Scope and provenance | Real, fixed 300-series research cohort. Added a further 8,400 label cells from the M5 evaluation member for a separate forward check | [Protocol](protocol.md) frozen in commit d12cec6 before reading those outcomes. No claim to channel, warehouse, stock or unrestricted licensing |
| Data engineering | Pinned archive integrity, hierarchy and daily validation. Added a panel guard for nonfinite, fractional, negative or duplicate training data and finite calendar checks | Schema, gaps, negative values, malformed downloads and altered future histories covered. No live CDC or as-of promotion feed |
| Temporal correctness | Formerly only final predictions were retrievable. Store four validation issues and a test issue for each recipe. Slice outcomes at the replay clock | Tests reconcile every replay to its stored fold. Validation forecasts are historical research predictions, not evidence of actual deployment |
| Forecast methodology | Single local/global comparison left sparse and hierarchical demand underexplored. Added top-down allocation and SBA, plus a calendar-week sensitivity analysis | [Sensitivity](sensitivity.json) and [forward check](confirmation.json). Selection of six original recipes remains frozen |
| Uncertainty | Coverage by itself rewarded wide intervals. Added mean width and a central 90% interval score across models, slices and horizons | Width plus 20 times the miss beyond the nearest endpoint. Lower is better. No independent seasonal guarantee |
| Registry | Recalculated metrics from signed calibration residuals, archived predictions and actuals. Check dimensions, finiteness, cohort, protocol, selected winner, calibration and regional evidence | Eight mutated-artifact cases including a checksum-valid but inconsistent summary. This verifies consistency under trusted file ownership. An attacker able to replace all evidence is outside the trust model |
| Deployment safety | Reject stale UI routing decisions using expected champion. Recheck targets on disk. Invalidate cached artifacts when size or modification time changes | Stale approval, warm replacement, deployment, retirement, prior version and rollback tests |
| Roles | Optional separate trainer and approver roles disable the local all-purpose key | Cross-role denial, partial configuration failure and audit actor checked. Still no named user directory or enterprise sign-on |
| Serving | Expose origin, as-of count, matched historical comparisons, planning quantities, matured outcomes and typed diagnostic parameters | Single and bounded batch requests. The API serves issued predictions. Retraining builds fresh experiment artifacts from the pinned data |
| Monitoring | Historical baseline-only view could be confused with the routed release. Added separate release-specific residual histograms, matched-horizon distances, regional scores, interval score and age | Tests check three models/origins, zero and partial maturity, counts and equality with the serving path. No causal attribution or prospective alert calibration |
| Retraining and orchestration | Replayed the alert-driven drill from source in Python and the non-root container. Protected manual runs have a lease, cooldown, logs and no automatic deployment | The isolated drill never writes to the live route. An always-on external scheduler and incremental source watermark are deployment work |
| Decision support | Recommended quantities are now known at issue even without labels. Added a day-by-day ledger, draft comparisons, saved decisions and CSV | Drafts are per-browser and specific to release, issue, product, store and policy. Costs and opening stock are hypothetical. No ERP write, real lead-time feed, multi-cycle backorders or pack-size validation |
| UX | Replaced the original sidebar and repeated reporting views with planning navigation, forecast player, heatmap, priority queue and inspection drawer | Browser coverage includes 1440×1000 and 390×844. The narrow inventory ledger scrolls horizontally with the product column pinned |
| Performance | Static data expanded, exposing repeated traversal during response encoding. Return JSON directly from the already native forecast payload and retain bounded projection caching | [Benchmark record](../PROGRESS.md). CPU, memory and concurrency are local observations |
| Reliability | Reran tests, packaged the study reports, updated Docker and kept version 2 state separate | No HA, continuous external availability probe, disaster recovery exercise or public service commitment |
| Portfolio | Replaced screenshots, included product review examples, refreshed demo notes and attached reproducible study evidence | Private independent work. Business decisions require separate rights and procurement review |

## Results to present

| Method | Original holdout WAPE | Additional month WAPE | New coverage | New sparse WAPE |
|---|---:|---:|---:|---:|
| Weekly naïve | 47.23% | 45.54% | 91.37% | 141.48% |
| Weekday 56 | 38.57% | 39.01% | 87.29% | 116.00% |
| Top-down share allocation | 37.89% | 38.44% | 86.02% | 113.45% |
| SBA | 40.43% | 39.83% | 87.51% | 113.08% |

The top-down method improved WAPE by 0.57 percentage points versus Weekday 56 on the additional month and scored better in all three states. Its coverage fell by 1.26 percentage points and its interval score worsened from 26.99 to 27.27. The point-forecast improvement merits a shadow trial. SBA narrowly improved the sparse subset over Weekday 56 but missed more units than the subset sold in total absolute terms. Keep sparse items under manual review. The two new methods are research candidates outside the six-version registry. No holdout was reused to reset the live route.

## Planner acceptance exercise

1. Start on the latest test issue. Switch the chart to day zero, turn on weekly naïve and advance one week. Actuals, errors and supply outcomes follow the replay clock. The forecast remains fixed.
2. Switch the heatmap from WAPE to bias and choose a store-category intersection. Inspect the week breakdown and earlier origins. Reset filters.
3. Open a supply gap in Inventory watch. For the default FOODS_3_090 / CA_3 line, starting stock is 552, seven-day point demand is 776 and the safety allowance is 138.74. The 363-unit proposal follows from rounding the target upward.
4. To illustrate a hypothetical 12-unit case pack, enter 372, choose Case pack rounding and save. No supplier constraint has been inferred. Select Review replenishment, Reviewed and With draft. Inspect ending stock and the simulated cost difference. Export draft writes every line in the selected scope with its review status. Undo review restores the proposal.
5. In Monitoring change release, origin and available actuals. The historical incident timeline below stays fixed. Select a baseline window and segment to investigate. In Models compare the research report and the original approval decision.

![Inventory ledger](inventory.png)

![Example local review](review.png)
