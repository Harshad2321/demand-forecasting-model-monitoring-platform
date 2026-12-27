# Forward check specification

After the original 2016-04-25 to 2016-05-22 analysis and retrospective research on its validation and test periods, freeze the comparison below before evaluating the separate M5 sales_test_evaluation.csv labels. This is an internal chronological check, not an independently registered trial.

- Keep the original 300 keys. Issue once at day 1941, for days 1942–1969 (May 23 through June 19, 2016). No sampling, replacements or exclusions.
- Primary question. Does top-down allocation reduce pooled daily WAPE versus Weekday 56 in this additional block? Require strictly lower WAPE. Use the aggregate weekday profile per item and allocate by each store's fraction of trailing 56-day sales. Items with zero volume forecast zero.
- Secondary question. Does SBA with fixed smoothing 0.1 reduce WAPE versus Weekday 56 among series with over 50% zeros in the latest 56 days? Keep weekly naïve as the reference.
- Retain the original calibration dates for comparability and report coverage, interval score, signed bias and regional metrics. Do not use labels to recalibrate. No new hyperparameters or automatic route changes regardless of result.
- Keep output separate from the main service and trial registry. Two adjacent months cannot establish performance through a complete seasonal cycle.
