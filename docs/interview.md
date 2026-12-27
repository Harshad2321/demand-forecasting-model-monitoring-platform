# Interview field guide

Use the numbers as evidence for this snapshot. Distinguish a measured finding from an architecture you would add later.

## Forecast design

**Why forecast sales instead of demand?**

Sales are observable. True demand includes lost purchases during stockouts. A zero can reflect no interest, unavailable stock, a closure or a delisted item. I describe the target as unit sales and require an availability feed to estimate unconstrained demand.

**Why daily store-product grain?**

That is where shelf and order decisions differ. A state total loses substitution and local shortages. Daily counts are noisier, so I also show consistent bottom-up totals.

**What did the baseline learn?**

Weekly naïve repeats the latest seven days. Weekday 56 estimates each weekday's mean over eight weeks. Both refresh state at each issue. Only the latter averages away one-week shocks. The cost is slower adaptation to permanent shifts.

**Why did a simple model win?**

The ridge models reduced validation WAPE slightly, but their signed errors indicated systematic underforecasting around 12%. A predeclared 10% tolerance excluded them. Weekly smoothing was the best eligible recipe. The holdout confirms the direction for this period only.

**How would you choose a more complex challenger?**

Start with regularized, scaled features, horizon-specific effects and pooled boosting with known calendar plans. Allocate the same rolling folds and cost budget. Add a neural sequence model only if recurring patterns, sample size and prospective gains justify training and serving costs.

**What makes the pooled model global?**

One coefficient vector fits rows across series and target horizons. Series history supplies level and variability. There are no learned item embeddings. Sharing may stabilize sparse examples, but a single response to events can be wrong by product or state.

**Where could leakage enter?**

Through ranking products on full-history sales, centered windows, fitting transformations across future folds, joining actual discounts or overwriting calendar revisions. I froze membership at day 900, sliced history at issue and tested that changing future outcomes leaves features, coefficients and predictions unchanged.

**Why not recursively predict 28 days?**

Direct prediction uses the same observed prefix for every target and known future calendar entries. Recursive rollout adds error propagation. The current simple profile cannot capture sudden changes within the horizon, and scheduled flags require validation of their publication times.

**Is overlapping training data a problem?**

The 14-day stride with 28 labels repeats some targets. That alters weighting and creates dependence. All labels still end before calibration. I would compare non-overlapping fits and avoid independent-row confidence intervals.

**How do you treat intermittent demand?**

I tag histories with more than half recent days at zero and score them separately. WAPE above 100% is a warning. I would benchmark a probability-of-sale model times a positive-quantity model, and compare Croston or bias-corrected variants for expected demand between arrivals. Stock availability must be resolved first.

**Can hierarchy improve forecasts?**

Bottom-up addition guarantees numerical consistency, yet local noise may cancel at an aggregate. Independently forecasting categories and reconciling with an estimated error covariance could improve some levels. A subsequent top-down allocation check produced 38.44% WAPE versus 39.01% for the local model on the next month, with lower interval coverage. Covariance-based reconciliation remains untested.

## Evaluation and uncertainty

**Why use WAPE and when is it misleading?**

It measures absolute unit error relative to observed volume. Zero days still contribute errors. It emphasizes high-volume lines and is undefined for an all-zero group. I return null there and retain MAE, RMSE and segments. A changing denominator can make a trend look better or worse.

**What is the bias sign?**

Prediction minus actual. Negative means systematic shortfall. A near-zero overall bias can hide equal opposing regional misses. The winner shifted from −7.29% validation bias to roughly +0.90% held-out bias.

**Why keep a final test after walk-forward validation?**

Choosing a model and penalties on several origins still selects for those origins. The last 28 days represent a separate outcome block. Repeatedly tuning on that block would require a new untouched period.

**Is this an M5 leaderboard score?**

No. The panel, weighting, scaling window and objective differ. The RMSSE diagnostic uses recent seasonal differences. Official WRMSSE involves a hierarchy, competition scales and value weights. No ranking is implied.

**How can daily coverage be high when the forecast is poor?**

Wide bands can include most outcomes while offering little decision value. Coverage of 88.65% is below nominal. I would add interval width, pinball losses and conditional calibration by horizon and volume. More seasonal blocks are necessary before narrowing the bands.

**Why not add prediction bounds across products?**

The tails of individual series need not coincide. I sum signed calibration errors on aligned days before estimating a bound for the total. Cross-sectional co-movement remains present. Serial dependence still matters for lead-time risk.

**Is the residual quantile conformal?**

It is a historical empirical quantile with the higher order statistic. I make no finite-sample conformal claim. Exchangeability is doubtful with holidays, lagged features and regime changes.

## Production engineering and governance

**How is a prediction traced?**

Start with version, origin, SKU, store and horizon. Resolve the version to a release SHA and recipe index. The artifact holds source hash, code hashes, split definitions, parameters, calibration residuals and fold metrics. Git records the implementation. Retain the matching environment and archive for exact reconstruction.

**Why build a registry instead of using MLflow?**

One local host needs metadata, an audit log and an atomic route. SQLite provides these in a small installation. The custom registry lacks federated identity, distributed artifact replication, a general experiment query language and cross-team governance. I would reconsider MLflow when those become actual requirements.

**How do concurrent promotions behave?**

An immediate write transaction reads the current route and rechecks metrics. A second writer waits and compares against the committed champion. Cached outputs include the resolved version. A reader already in flight can finish on its transaction snapshot.

**What prevents unsafe promotion?**

Only an authenticated operator or approver can request a deployment. The server checks finite summaries, complete folds, matching scope, lower WAPE, regional error, bias and calibration. It computes decisions from locally registered artifacts. Release 3 also recomputes metrics from issue-level evidence before registration. This assumes trusted storage. Independent signatures and approvers are still missing.

**Can a rollback be reversed?**

One previous approved target is retained. Rollback consumes it. To restore the removed candidate, submit a fresh promotion and pass the gates against the restored champion. This avoids endless automatic toggling.

**How do you handle delayed labels?**

Use issue time plus horizon to locate the target day. Score only matured cells for that version. At as-of zero the API returns no actuals. The historical monitor waits for each complete block. In a real system I would add ingestion timestamps, revision IDs and late-arrival watermarks.

**How is data drift different from concept drift?**

A changed feature distribution can occur even with stable conditional demand. A changed sales distribution can arise from mix or stockouts. Concept drift means the conditional relationship changes. I need label-based evidence after checking data quality, seasonality and supply before considering it.

**Why Wasserstein and total variation?**

Sorted equally sized samples give a direct distance in units for numeric values. Total variation compares a finite share vector without arbitrary bins. Neither provides causal attribution. Reference thresholds are empirical and affected by correlated readings and simultaneous testing.

**What would you tell an interviewer skeptical of the trend alarm?**

No pointwise threshold fired. The six-window trend rule came after inspecting the history, so it is exploratory. A holiday effect could explain it. Use the warning to initiate evaluation and estimate false alarms on fresh data before operationalizing it.

**What happens after a failed rebuild?**

A job records failure, the previous route remains, and registration is transactional. Check source access and logs. Partial bundles without committed metadata are never served. A scheduler should use idempotency keys, bounded retries and a durable queue for long work.

**Why batch serving?**

The forecast vintage is common across many readers. Generate once, serve filtered views and avoid divergent feature calculations. At higher volume I would partition by release and store, precompute frequent aggregates, and stream large exports asynchronously.

**Is throughput representative of production?**

No. The in-process client measures request validation, routing and serialization with repeated selections. TLS, network, remote storage and mixed cold workloads are absent. Four clients raised tail latency. I would add an external load generator with realistic filter mixes before setting service objectives.

**What would you improve in DevOps?**

The non-root container and CI cover a repeatable starting point. I would add a complete platform-specific lockfile, signed images, external secrets, durable metrics, restore rehearsals and deployment canaries. A healthy HTTP process alone does not establish useful forecasts.

## Business judgment

**Why did shortages affect more pairs when fill improved?**

Fill weights units, whereas the pair count weights each store-item equally. Reducing a few large misses can offset many small misses. A retail service policy should explicitly decide how to protect breadth.

**Why not choose the lowest simulated cost immediately?**

Rates, lead behavior and initial stock are assumed. The experiment covers one cycle and omits expiry, substitutions, ordering constraints and multi-period inventory. The lowest cost in this scenario is a hypothesis to test with real supply data.

**What is the appropriate safety factor?**

It depends on the service objective, lead variability and relative costs. With a single-period newsvendor formulation the target quantile would use underage cost divided by underage plus overage cost. The square-root buffer here is a sensitivity control. Validate cumulative demand and correlated shocks separately.

**How would you establish impact?**

Pre-register fill, unit shortages, days of supply, waste, margin and protected-segment thresholds. Randomize matched stores where feasible, account for spillovers and compare multiple replenishment cycles. Report effect intervals and implementation costs. Until then describe every dollar as simulated.
