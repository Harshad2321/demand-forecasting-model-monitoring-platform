# Portfolio case study · Harshad Agrawal

**Demand Forecasting & Model Monitoring Platform**

Independent engineering study · Symbiosis Institute of Technology, Pune · [GitHub profile](https://github.com/Harshad2321)

I built Tallyline to examine two retail decisions together. Which demand forecast deserves deployment, and what should planners do when lower forecast error changes the distribution of stockouts?

I selected 300 Walmart M5 series using early history, isolated calibration and model selection, and compared six forecasting recipes. A global ridge model had the best validation WAPE but exceeded the allowed bias. The approved weekday average achieved 38.57% WAPE on the held-out month against 47.23% for seasonal persistence.

I connected precomputed forecasts to a FastAPI service, six browser workspaces and a SQLite registry. A historical replay revealed six rising error windows, triggered challenger evaluation and exercised both rejection and rollback. The result I would highlight to an executive is the mixed inventory outcome. Under one hypothetical policy, fewer units went unfilled while more store-product pairs had shortages. That is a reason to define the service target with the business before automating orders.

### Résumé options

Use the line closest to the role. Keep the independent project label and avoid stacking the same result eight times.

| Role | Suggested accomplishment |
|---|---|
| AI/ML Engineer | Evaluated six forecasting recipes across 300 M5 series and reduced held-out WAPE by 8.66 percentage points versus weekly naïve using rolling validation and bias guardrails. |
| Machine Learning Engineer | Built direct multi-horizon regression and local seasonal forecasts with leakage tests and residual intervals, measuring 88.65% coverage over 8,400 held-out observations. |
| MLOps Engineer | Implemented versioned releases, drift monitoring and transactional routing, verifying challenger rejection, promotion and rollback in a six-window historical replay. |
| Data Scientist | Identified a validation bias breach in the lowest-WAPE candidate and quantified the gap between high-volume and intermittent series using segmented backtests. |
| Data Engineer | Converted 30,490 source series into a checksum-pinned panel of 582,300 daily observations with hierarchy, calendar and missing-value checks. |
| Software Development Engineer | Reduced median repeated full-panel retrieval from 24.67 to 5.01 ms in an in-process single-client benchmark by caching version-specific projections behind FastAPI. |
| Technology Consultant | Modeled six replenishment scenarios and identified a trade-off of 107 fewer unmet units against 11 additional shortage-affected pairs under a simulated seven-day policy. |
| Data Analyst | Built six interactive retail workspaces with SKU drill-downs, revealing 25.66% food WAPE versus 87.38% for hobbies on held-out M5 sales. |

### Four-minute walkthrough

**0:00–0:40 · The planning question.** Open Demand overview. Point out the April 24 origin and distinguish historical outcomes from the forecast. Hover over a weekend. Explain why the aggregate band differs from individual intervals.

**0:40–1:20 · The failure hidden by totals.** Open Forecast explorer. Compare aggregate and bottom-level WAPE, inspect WI_1 and select a product. Compare the weekly baseline by version. Explain how a zero denominator is handled. Show the separate June forward check on the Models page. Reset.

**1:20–2:00 · Operations.** Open Inventory planning. Inspect an approaching shortfall, edit the proposed quantity, choose a reason and save. Switch to With draft to compare the impact, then undo the review. Explain the carrying-cost trade-off, immediate receipt assumption and missing warehouse constraints.

**2:00–2:40 · Monitoring.** Open Monitoring. Compare two release-specific residual distributions, then trace the six rising baseline WAPE windows and the single-window thresholds. Identify holiday confounding. Describe why this is an investigation trigger. Run `python replay.py` in a prepared terminal with the archive cached.

**2:40–3:35 · Release control.** Show the registry bias rejection and trial output. In an isolated, operator-enabled demo roll back to demo-1, try promoting Last value and inspect the rejection. Promote demo-3 again. Return to the overview to verify service routing. In read-only mode show the terminal's trial audit instead.

**3:35–4:00 · Proof and next step.** Show the quality report, tests and benchmark conditions. Propose a shadow food-category pilot with inventory availability, prospective validation and independent approvals. State that no business savings were observed.
