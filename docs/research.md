# Research and validation record

## Choice and provenance

The [M5 organizers](https://github.com/Mcompetitions/M5-methods) supply competition methods, documentation and access to Walmart unit sales. The acquisition route follows [Nixtla's M5 loader](https://github.com/Nixtla/datasetsforecast/blob/main/datasetsforecast/m5.py). The competition [rules](https://www.kaggle.com/competitions/m5-forecasting-accuracy/rules) and upstream terms govern the data. No independent open redistribution or commercial-use grant was established. Retain attribution to Walmart, M5 and Nixtla. Keep derivative artifacts private and obtain rights clearance before wider distribution. The locally generated demo includes a limited 196-day sales slice and derived residuals for interactive analysis. The raw archive stays out of Git. Earlier Git revisions contained generated releases with a limited sales window. The current checkout builds them locally.

[Corporación Favorita](https://www.kaggle.com/competitions/favorita-grocery-sales-forecasting) offers promotion-rich grocery transactions. [UCI Online Retail II](https://archive.ics.uci.edu/dataset/502/online+retail+ii) offers invoice detail with a less suitable physical store hierarchy. M5 supports repeated item-store observations, meaningful geographic rollups and an explicit daily calendar. The checksum-pinned mirror makes a local rebuild feasible. Its competition format still leaves availability ambiguous.

## Source contract

`data.py` verifies SHA-256 `cc704ba15d6802f8262e6ec7d4c6041e4ad6366a94365e8c84f721e450eed774` before reading two named members without extracting the archive. A different checksum requires a new reviewed release and repeat evaluation. Do not silently update the hash.

| Input | Model field | Contract and treatment |
|---|---|---|
| sales_train_evaluation.csv item_id, store_id | keys 0, 1 | Strings, joint series key. All ten stores retained for each item |
| dept_id, cat_id, state_id | hierarchy, keys 2, 3 | Check prefixes. Retain category and state for grouping |
| d_1 … d_1941 | y[series, day−1] | Nonnegative whole units per calendar day, Jan 29 2011 through May 22 2016 |
| calendar.csv date | day index | Consecutive ISO dates from the anchor. Mirror uses row position |
| snap_CA, snap_TX, snap_WI | snap | Binary scheduled benefit-day flags by store state |
| event_name_1 | event | One if first event is populated. Second event omitted |
| sell_prices.csv | excluded | Realized prices and discounts lack a point-in-time plan history |
| Inventory and supplier fields | scenario parameters | No observed values. See decision brief |

Calendar and SNAP schedules are assumed available at issuance. A production importer would require an explicit publication timestamp. Missing future calendar columns or shortened blocks fail. Never fill an unknown target with zero. For source revisions quarantine gaps or duplicates and investigate before replay. The exact archive is pinned, so incremental updates would offer little benefit. The orchestrator retries acquisition three times and reuses the verified file.

### Cohort and quality

Rank products within each category by sales through day 900 across stores. Break ties by identifier. Take eight highest sellers and two at the middle index per category. This fixes the cohort before model fitting, with deliberate exposure to lower-volume series. Input includes 30,490 series. Selected panel contains 582,300 cells, zero missing, zero duplicate series, 32.11% recorded zeros and no series with an entirely zero final 56-day pretest window. The 99.9th percentile is 206 units and the maximum is 763. Retain large values as possible commercial peaks. There is no corroborating evidence to relabel them as errors. The local quality summary covers the full retrospective panel and never enters model selection.

Zeros may encode closures, missing assortment or pre-launch periods. Long zero runs warrant a catalog check before issuing orders. Unknown items return 404. There is no learned launch model or reliable discontinuation label. A real planner should quarantine inactive products and review comparable-item forecasts for launches. No imputation of promotion, holiday closure, channel or warehouse activity.

## Evaluation protocol

Inspired by [rolling forecasting origins](https://otexts.com/fpptr/tscv.html) and [grouped time series](https://otexts.com/fpp3/hierarchical-forecasting.html). Day t is the last observed day. Inputs end at t and targets start at t+1.

| Phase | Days | Information boundary |
|---|---|---|
| Cohort | 1–900 | Freeze product membership |
| Pooled estimation | Origins 905 to 1605 every 14 days | Each label block ends by day 1633. Overlapping training targets reweight central dates |
| Historical monitoring | Origins 1633 through 1773 every 28 days | A separate weekly baseline uses six older calibration blocks ending at 1633. Reveal actuals after each issue |
| Candidate calibration | 1634–1801 | Six disjoint blocks. Only training-era coefficients. No validation outcomes |
| Model choice | 1802–1913 | Issue at 1801, 1829, 1857, 1885. Refresh histories and freeze global coefficients and widths |
| Final test | 1914–1941 | Open once after the program locks the winner. 8,400 daily cells per recipe |

Monitoring and calibration share historical observations. Challenger fitting deliberately uses an older training boundary so all six calibration blocks remain out of sample. The replay is retrospective. The trend rule was designed after viewing monitoring history. Repeated verification on this static snapshot provides regression checks, not additional independent tests.

### Model cards

| Family | Estimator | Intended behavior and risks |
|---|---|---|
| Persistence | Repeat last value or last seven days | Cheap fallbacks. Repeat shocks, zero runs and anomalous event days |
| Mean 28 | Local constant mean | Smooth intermittent volume, lose weekday structure |
| Weekday 56 | Eight matching weekdays per target day | Smooth weekly noise. Reacts slowly to launches or price discontinuities. Repeats the same profile across future weeks |
| Ridge 10 and 1000 | Global direct multi-step linear regression, normal equations with L2 penalty including intercept, clamp negative forecasts to zero | Cross-series sharing. Unscaled predictors give penalties unequal influence. Shared effects can bias particular stores |

Ridge inputs include an intercept, 56/7/28-day averages, 56-day standard deviation, previous matching weekday, 8-week weekday mean, 364-day lag, SNAP and first-event interactions with level, zero share and annual sine/cosine interactions with level. All historical features derive from a truncated matrix. No recursive actuals. No randomization. Two fixed penalties trade simplicity against a broad hyperparameter search. The local winner is an important counterexample to assuming pooling always helps. Deep architectures would require more tuning origins and evidence of incremental value.

### Metrics and calibration

Error equals prediction minus observed. WAPE is total absolute error divided by total observed units. Signed bias uses signed errors in the numerator. Both return null for all-zero demand. MAE and RMSE remain interpretable in units. Mean RMSSE averages per-series root MSE divided by the root mean squared seven-day difference over the last 56 pretest days, excluding undefined scales. This local diagnostic differs from official hierarchical, revenue-weighted M5 WRMSSE. No competition rank is claimed.

Compute the empirical 90th percentile of 168 absolute calibration errors per series with the higher order statistic. Clip lower endpoints at zero. For filtered totals, sum signed calibration errors across the chosen series on matching dates before taking the absolute quantile. This preserves contemporaneous dependence. Release 3 retains unrounded calibration residuals and computes rollups for each requested scope. Bands are marginal daily estimates. Skew, dependence and changing scale limit interpretation. No guarantee applies to an entire path or a lead-time sum.

| Test segment | Weekly naïve WAPE | Weekday 56 WAPE |
|---|---:|---:|
| Foods | 31.37% | 25.66% |
| Household | 72.06% | 61.04% |
| Hobbies | 110.95% | 87.38% |
| California | 47.99% | 38.44% |
| Texas | 45.91% | 36.80% |
| Wisconsin | 47.74% | 40.96% |
| More than half recent days zero | 128.04% | 104.30% |
| Recent daily mean ≥10 | 33.10% | 26.93% |

Weekday 56 WAPE by horizon week was 40.30%, 38.60%, 37.22% and 38.27%. The easiest store was TX_2 at about 30.7%, the hardest WI_1 at 51.2%. Its mean RMSSE was 0.795 across series versus 0.984 for weekly naïve. Aggregating first reduces WAPE to 16.18% at item, 10.99% at store and 7.43% at state level. Errors cancel in totals. A planner cannot use that lower number to justify SKU-level automation. Bottom-up sums enforce coherence. A subsequent top-down comparison is documented below. Covariance-based reconciliation remains untested.

The [comparison table](../README.md#evidence) reports all recipes. Ridge 10 had slightly lower test RMSE than the selected model. Squared error rewards avoiding large misses. The bias constraint targeted systematic supply risk. Neither the difference between ridge penalties nor an apparent shift by horizon establishes statistical significance. A future study should use additional seasonal test blocks and cluster uncertainty by store and date.

To inspect per-item results run `python -c "import gzip,json; print(json.load(gzip.open('demo.gz'))['models'][2]['segments']['item.FOODS_3_090'])"`. Apply the same approach to `folds`, `coef`, `simulation` or `states`.

## Follow-up experiments

After examining the original April–May outcomes, I added the following comparisons in `research.py`. They are explicitly retrospective. Each estimator uses the same daily panel, horizons and original calibration/validation dates.

- **Top-down allocation.** Sum the weekday profiles across stores for each product and distribute the total by the preceding 56-day store sales shares. A zero-volume item receives zero. This preserves each product total and changes how demand is allocated across stores.
- **SBA.** Following the [Syntetos–Boylan approximation](https://repub.eur.nl/pub/39933/EPS2013288LIS9789058923325-1.pdf#page=94), separately update nonzero quantities and intervals between arrivals using fixed smoothing 0.1. Initialize the interval from the beginning of history. Multiply the ratio by 0.95. No nonzero history produces zero.
- **Week sensitivity.** Sample four complete network weeks with replacement 10,000 times using seed 2321. Recompute the ratio of paired absolute-error differences to sales. The 2.5th and 97.5th percentiles of Weekday 56 advantage over weekly naïve were 7.90 and 9.44 percentage points. Only four distinct weeks are represented. These percentiles do not support year-round inference.

The original comparison now has a second, separately specified evaluation. `confirmation.py` computes all forecasts before reading the sales in `sales_test_evaluation.csv`. This member contains the same item, department, category, store and state fields and days 1942 through 1969. Join by the complete retained key, verify column order, duplicates, 28 outcomes per key, integer counts and nonnegativity. Missing keys fail. No June observations enter the serving release or retraining policy. [Results and recommendation](audit.md#results-to-present) include the unfavorable coverage and sparse-series outcomes.
