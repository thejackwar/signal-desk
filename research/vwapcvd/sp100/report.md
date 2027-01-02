# VWAP + CVD morning setups - S&P 100 backtest (2027-01-02T07:14+00:00)

S&P 100, 2026-05-28 to 2026-12-31. CVD (bid/ask rule) on 14671 of 15307 stock-mornings. Default: 2R target, exit 1200 NY. No costs.

| Setup | Filter | Trades | Win % | Avg % | Avg R | PF | t |
|---|---|---|---|---|---|---|---|
| reclaim | all | 7798 | 46.9 | 0.008 | 0.007 | 1.03 | 1.13 |
| reclaim | cvd | 4142 | 47.5 | 0.016 | 0.024 | 1.06 | 1.47 |
| reclaim | anti | 3319 | 46.1 | 0.002 | -0.01 | 1.01 | 0.2 |
| reclaim | mkt | 4050 | 49.0 | 0.032 | 0.046 | 1.13 | 3.02 |
| reclaim | inplay | 1239 | 51.9 | 0.078 | 0.087 | 1.26 | 3.11 |
| reclaim | cvd+mkt | 2165 | 48.4 | 0.032 | 0.054 | 1.13 | 2.13 |
| reclaim | cvd+inplay | 700 | 51.7 | 0.071 | 0.085 | 1.22 | 2.05 |
| reclaim | mkt+inplay | 726 | 53.6 | 0.096 | 0.117 | 1.32 | 2.94 |
| reclaim | vw | 893 | 45.5 | 0.004 | 0.031 | 1.01 | 0.16 |
| reclaim | mkt+vw | 439 | 49.2 | 0.033 | 0.084 | 1.12 | 0.93 |
| reclaim_cap | all | 7798 | 46.7 | 0.011 | 0.011 | 1.04 | 1.53 |
| reclaim_cap | cvd | 4142 | 47.2 | 0.021 | 0.03 | 1.08 | 2.04 |
| reclaim_cap | anti | 3319 | 45.9 | 0.003 | -0.007 | 1.01 | 0.29 |
| reclaim_cap | mkt | 4050 | 48.7 | 0.034 | 0.052 | 1.15 | 3.43 |
| reclaim_cap | inplay | 1239 | 50.9 | 0.083 | 0.102 | 1.29 | 3.61 |
| reclaim_cap | cvd+mkt | 2165 | 48.0 | 0.035 | 0.061 | 1.15 | 2.45 |
| reclaim_cap | cvd+inplay | 700 | 50.7 | 0.076 | 0.099 | 1.25 | 2.41 |
| reclaim_cap | mkt+inplay | 726 | 52.2 | 0.099 | 0.13 | 1.35 | 3.26 |
| reclaim_cap | vw | 893 | 45.4 | 0.009 | 0.038 | 1.03 | 0.41 |
| reclaim_cap | mkt+vw | 439 | 49.0 | 0.05 | 0.094 | 1.19 | 1.48 |
| rejection | all | 7639 | 38.5 | 0.006 | 0.023 | 1.04 | 1.15 |
| rejection | cvd | 3968 | 39.1 | 0.007 | 0.022 | 1.04 | 0.99 |
| rejection | anti | 3311 | 37.5 | 0.001 | 0.012 | 1.01 | 0.13 |
| rejection | mkt | 4089 | 39.8 | 0.022 | 0.049 | 1.14 | 3.02 |
| rejection | inplay | 1123 | 38.1 | 0.02 | 0.046 | 1.1 | 1.15 |
| rejection | cvd+mkt | 2169 | 40.4 | 0.026 | 0.046 | 1.16 | 2.44 |
| rejection | cvd+inplay | 556 | 38.8 | 0.028 | 0.058 | 1.13 | 1.03 |
| rejection | mkt+inplay | 568 | 40.0 | 0.054 | 0.086 | 1.25 | 1.96 |
| rejection | vw | 7289 | 38.3 | 0.007 | 0.026 | 1.04 | 1.38 |
| rejection | mkt+vw | 3887 | 39.6 | 0.023 | 0.052 | 1.14 | 3.12 |
| divergence | all | 5404 | 34.4 | -0.004 | -0.007 | 0.97 | -0.97 |
| divergence | mkt | 2249 | 35.7 | 0.0 | 0.03 | 1.0 | 0.08 |
| divergence | inplay | 920 | 30.5 | -0.019 | -0.102 | 0.87 | -1.52 |
| divergence | mkt+inplay | 366 | 28.1 | -0.035 | -0.162 | 0.76 | -2.09 |
| drive | all | 7842 | 48.5 | -0.003 | 0.007 | 0.99 | -0.21 |
| drive | cvd | 5230 | 47.9 | -0.02 | -0.009 | 0.96 | -1.26 |
| drive | anti | 2352 | 50.4 | 0.046 | 0.049 | 1.11 | 2.01 |
| drive | mkt | 3946 | 49.0 | 0.008 | 0.018 | 1.02 | 0.39 |
| drive | inplay | 1836 | 47.3 | -0.044 | -0.014 | 0.93 | -1.24 |
| drive | cvd+mkt | 2636 | 49.2 | -0.001 | 0.007 | 1.0 | -0.04 |
| drive | cvd+inplay | 1262 | 47.0 | -0.073 | -0.033 | 0.88 | -1.72 |
| drive | mkt+inplay | 1056 | 48.7 | -0.006 | 0.018 | 0.99 | -0.11 |

Full grids (every target/exit, long/short) are in backtest.json.

Filters: cvd = CVD agrees (rose over the last 3 candles for a long, fell for a short); anti = it disagrees; mkt = SPY on the trade's side of its VWAP; inplay = first-15-min volume >= 1.5x its 20-day average or a gap of 2%+.

## Top 5 a day (highest first-15-min relative volume), 2|1200

| Setup | Filter | Trades | Win % | Avg % | Avg R | PF | t |
|---|---|---|---|---|---|---|---|
| reclaim | all | 755 | 47.9 | 0.003 | 0.01 | 1.01 | 0.1 |
| reclaim | mkt | 631 | 45.8 | -0.038 | -0.038 | 0.88 | -1.23 |
| reclaim | vw | 651 | 46.5 | 0.021 | 0.061 | 1.08 | 0.78 |
| reclaim | mkt+vw | 364 | 51.1 | 0.051 | 0.124 | 1.19 | 1.31 |
| reclaim | cvd+mkt | 602 | 43.9 | -0.062 | -0.057 | 0.81 | -1.98 |
| reclaim_cap | all | 755 | 46.9 | 0.001 | 0.0 | 1.0 | 0.05 |
| reclaim_cap | mkt | 631 | 44.5 | -0.038 | -0.048 | 0.87 | -1.33 |
| reclaim_cap | vw | 651 | 46.4 | 0.026 | 0.067 | 1.1 | 0.99 |
| reclaim_cap | mkt+vw | 364 | 50.8 | 0.067 | 0.134 | 1.26 | 1.79 |
| reclaim_cap | cvd+mkt | 602 | 43.0 | -0.052 | -0.056 | 0.83 | -1.81 |
| rejection | all | 755 | 37.4 | 0.01 | 0.0 | 1.05 | 0.53 |
| rejection | mkt | 626 | 40.7 | 0.049 | 0.083 | 1.28 | 2.24 |
| rejection | vw | 755 | 37.1 | 0.01 | 0.002 | 1.06 | 0.56 |
| rejection | mkt+vw | 623 | 40.4 | 0.052 | 0.089 | 1.3 | 2.4 |
| rejection | cvd+mkt | 599 | 40.9 | 0.036 | 0.066 | 1.2 | 1.56 |
| divergence | all | 755 | 32.7 | -0.01 | -0.046 | 0.93 | -0.76 |
| divergence | mkt | 723 | 34.0 | -0.006 | -0.007 | 0.95 | -0.59 |
| divergence | cvd+mkt | 723 | 34.0 | -0.006 | -0.007 | 0.95 | -0.59 |
| drive | all | 755 | 50.6 | -0.032 | -0.002 | 0.94 | -0.6 |
| drive | mkt | 755 | 51.1 | 0.055 | 0.051 | 1.11 | 1.07 |
| drive | cvd+mkt | 742 | 48.9 | -0.012 | 0.001 | 0.98 | -0.23 |
