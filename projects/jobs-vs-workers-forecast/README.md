# Where will jobs outrun workers? A demand-supply forecast

**Live demo:** https://surabhihn27.github.io/product-portfolio/projects/jobs-vs-workers-forecast/

Forecasts job openings (JOLTS) against unemployed workers by last industry (CPS) for six US segments, 12 months ahead, using 26 years of monthly FRED data. Methods were chosen by backtest; a segment is flagged only when its change beats the forecast's own error.

**Files:** `queries.sql` (DuckDB), `forecast.py` (Python, statsmodels). Data: [FRED](https://fred.stlouisfed.org/).
