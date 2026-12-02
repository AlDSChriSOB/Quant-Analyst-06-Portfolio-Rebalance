# A06 · Portfolio rebalance workbench

A portfolio operations analyst can compare a hypothetical allocation under different drift tolerances and flat transaction-cost assumptions. Research market sleeves and cash proxies are real observations, not tradable funds, and all weights, execution and costs are hypothetical. Nothing is placed in an account or sent to a broker.

## Measured result

312 aligned months, 2000–2025. At 10 bp per unit of one-way turnover and a 3.5 percentage-point drift band: **18 rebalances**, **68.62% cumulative one-way turnover**, **6.83% net annualised growth** and **−45.73% maximum month-end drawdown**. The untraded comparator ended at 6.98% annualised growth and −45.34% drawdown. This historical result does not establish a superior policy or suitability; the model Cash and research market sleeves can differ from actual fund returns.

## Reproduce

Requirements: Python 3.10+; `python run.py` then `python -m unittest -v`. Optional `--cache` uses the original zipped downloads named `us.zip` and `ex.zip`. Open `index.html` locally and choose a scenario in the annual return viewer. `scenarios.csv` contains the summary and `report.json` the derived hypothetical annual model results, source descriptions and hashes. Raw provider returns are not packaged.

- Starting demonstration target is 55/30/15% US market, developed ex-US market and US risk-free proxy. The two market series reconstruct research total return by adding the provider's RF to Mkt−RF; RF proxy is from the US file. Ex-US is USD-denominated and unhedged.
- Each month's proposed weights depend only on prior allocations and realised past returns, not the coming return. If any sleeve's absolute deviation exceeds the threshold, interpolate towards target up to 15% one-way turnover. Require long-only, sum to one, minimum cash 5%, US maximum 80%, ex-US maximum 70%; an infeasible proposal remains unexecuted for review. Market drift means weights between rebalances do not have guaranteed limits. A comparison baseline simply holds the original allocations and allows drift, without trades.
- Deduct cost from NAV at the assumed start of the month: one-way turnover × bps. No fixed charges, taxes, spreads beyond flat cost, impact, financing frictions, portfolio flows or release-calendar lags. No model fitting or optimal-band search, and no trading signal.

Source: [Kenneth R. French Data Library](https://mba.tuck.dartmouth.edu/pages/faculty/ken.french/data_library.html), US and Developed ex-US research factors, monthly. Rebuilding from the current rolling files may alter a historical estimate if the provider revises its inputs.
