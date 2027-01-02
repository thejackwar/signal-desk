# VWAP + CVD morning setups - S&P 500 backtest (2027-01-02T07:32+00:00)

S&P 500, 2026-05-28 to 2026-12-31. CVD (bid/ask rule) on 72963 of 75210 stock-mornings. Default: 2R target, exit 1200 NY. No costs.

| Setup | Filter | Trades | Win % | Avg % | Avg R | PF | t |
|---|---|---|---|---|---|---|---|
| reclaim | all | 39482 | 46.9 | 0.012 | 0.004 | 1.05 | 3.34 |
| reclaim | cvd | 21539 | 47.3 | 0.015 | 0.008 | 1.05 | 2.91 |
| reclaim | anti | 16748 | 46.4 | 0.014 | 0.003 | 1.05 | 2.53 |
| reclaim | mkt | 20330 | 49.4 | 0.041 | 0.052 | 1.16 | 7.73 |
| reclaim | inplay | 7130 | 49.9 | 0.069 | 0.066 | 1.2 | 5.77 |
| reclaim | cvd+mkt | 11170 | 49.6 | 0.045 | 0.054 | 1.17 | 6.08 |
| reclaim | cvd+inplay | 3994 | 49.9 | 0.062 | 0.061 | 1.17 | 3.76 |
| reclaim | mkt+inplay | 4030 | 52.8 | 0.101 | 0.108 | 1.3 | 6.31 |
| reclaim | vw | 4918 | 46.3 | 0.012 | 0.016 | 1.04 | 1.06 |
| reclaim | mkt+vw | 2522 | 48.7 | 0.031 | 0.06 | 1.11 | 2.03 |
| reclaim_cap | all | 39482 | 46.3 | 0.011 | 0.006 | 1.04 | 3.23 |
| reclaim_cap | cvd | 21539 | 46.6 | 0.014 | 0.011 | 1.05 | 3.06 |
| reclaim_cap | anti | 16748 | 45.9 | 0.012 | 0.006 | 1.04 | 2.25 |
| reclaim_cap | mkt | 20330 | 48.7 | 0.04 | 0.056 | 1.16 | 8.14 |
| reclaim_cap | inplay | 7130 | 48.1 | 0.069 | 0.079 | 1.21 | 6.59 |
| reclaim_cap | cvd+mkt | 11170 | 48.6 | 0.044 | 0.059 | 1.17 | 6.48 |
| reclaim_cap | cvd+inplay | 3994 | 47.9 | 0.065 | 0.073 | 1.2 | 4.63 |
| reclaim_cap | mkt+inplay | 4030 | 50.5 | 0.1 | 0.126 | 1.32 | 7.12 |
| reclaim_cap | vw | 4918 | 45.8 | 0.011 | 0.016 | 1.04 | 1.09 |
| reclaim_cap | mkt+vw | 2522 | 48.1 | 0.039 | 0.061 | 1.14 | 2.72 |
| rejection | all | 37089 | 38.8 | 0.008 | 0.037 | 1.04 | 2.98 |
| rejection | cvd | 19108 | 39.4 | 0.012 | 0.041 | 1.06 | 3.16 |
| rejection | anti | 16773 | 38.1 | 0.003 | 0.031 | 1.01 | 0.7 |
| rejection | mkt | 19743 | 40.4 | 0.024 | 0.076 | 1.13 | 6.63 |
| rejection | inplay | 6361 | 36.6 | -0.01 | -0.01 | 0.96 | -1.21 |
| rejection | cvd+mkt | 10238 | 40.8 | 0.027 | 0.072 | 1.14 | 5.12 |
| rejection | cvd+inplay | 3146 | 37.9 | 0.007 | 0.009 | 1.03 | 0.53 |
| rejection | mkt+inplay | 3223 | 38.6 | 0.012 | 0.039 | 1.05 | 1.02 |
| rejection | vw | 35184 | 38.6 | 0.008 | 0.038 | 1.04 | 2.98 |
| rejection | mkt+vw | 18733 | 40.2 | 0.024 | 0.078 | 1.14 | 6.56 |
| divergence | all | 27249 | 35.1 | -0.002 | 0.0 | 0.98 | -0.97 |
| divergence | mkt | 11136 | 36.7 | 0.008 | 0.049 | 1.06 | 2.31 |
| divergence | inplay | 5313 | 32.8 | -0.013 | -0.05 | 0.93 | -2.05 |
| divergence | mkt+inplay | 2045 | 34.0 | -0.008 | -0.013 | 0.95 | -0.8 |
| drive | all | 40502 | 47.1 | -0.008 | -0.009 | 0.98 | -1.25 |
| drive | cvd | 25709 | 47.0 | -0.015 | -0.013 | 0.97 | -1.8 |
| drive | anti | 13774 | 47.3 | 0.004 | -0.004 | 1.01 | 0.4 |
| drive | mkt | 20559 | 46.8 | -0.034 | -0.016 | 0.94 | -3.34 |
| drive | inplay | 10329 | 46.9 | -0.015 | -0.005 | 0.98 | -0.86 |
| drive | cvd+mkt | 13045 | 46.8 | -0.04 | -0.021 | 0.93 | -3.08 |
| drive | cvd+inplay | 6515 | 46.1 | -0.043 | -0.019 | 0.94 | -1.92 |
| drive | mkt+inplay | 5919 | 47.0 | -0.048 | -0.007 | 0.93 | -1.98 |

Full grids (every target/exit, long/short) are in backtest.json.

Filters: cvd = CVD agrees (rose over the last 3 candles for a long, fell for a short); anti = it disagrees; mkt = SPY on the trade's side of its VWAP; inplay = first-15-min volume >= 1.5x its 20-day average or a gap of 2%+.

## Top 5 a day (highest first-15-min relative volume), 2|1200

| Setup | Filter | Trades | Win % | Avg % | Avg R | PF | t |
|---|---|---|---|---|---|---|---|
| reclaim | all | 755 | 44.6 | 0.024 | -0.003 | 1.06 | 0.57 |
| reclaim | mkt | 646 | 46.0 | 0.033 | -0.001 | 1.09 | 0.8 |
| reclaim | vw | 755 | 48.3 | 0.033 | 0.048 | 1.11 | 1.05 |
| reclaim | mkt+vw | 582 | 47.3 | -0.008 | 0.01 | 0.97 | -0.25 |
| reclaim | cvd+mkt | 643 | 45.4 | -0.029 | -0.03 | 0.92 | -0.73 |
| reclaim_cap | all | 755 | 42.8 | 0.016 | 0.006 | 1.04 | 0.46 |
| reclaim_cap | mkt | 646 | 43.3 | -0.001 | -0.009 | 1.0 | -0.04 |
| reclaim_cap | vw | 755 | 47.5 | 0.038 | 0.057 | 1.13 | 1.32 |
| reclaim_cap | mkt+vw | 582 | 46.2 | 0.004 | 0.016 | 1.01 | 0.12 |
| reclaim_cap | cvd+mkt | 643 | 43.5 | -0.023 | -0.033 | 0.93 | -0.7 |
| rejection | all | 755 | 34.7 | -0.054 | -0.068 | 0.81 | -2.18 |
| rejection | mkt | 660 | 36.4 | -0.032 | -0.03 | 0.87 | -1.29 |
| rejection | vw | 755 | 34.2 | -0.046 | -0.066 | 0.83 | -1.92 |
| rejection | mkt+vw | 659 | 36.7 | -0.014 | 0.002 | 0.94 | -0.58 |
| rejection | cvd+mkt | 651 | 35.3 | -0.036 | -0.055 | 0.86 | -1.44 |
| divergence | all | 755 | 32.7 | -0.011 | -0.056 | 0.94 | -0.63 |
| divergence | mkt | 755 | 36.2 | 0.018 | 0.049 | 1.11 | 1.02 |
| divergence | cvd+mkt | 755 | 36.2 | 0.018 | 0.049 | 1.11 | 1.02 |
| drive | all | 755 | 47.3 | -0.048 | -0.007 | 0.94 | -0.61 |
| drive | mkt | 755 | 47.5 | -0.071 | -0.024 | 0.91 | -0.94 |
| drive | cvd+mkt | 755 | 47.8 | -0.027 | -0.004 | 0.96 | -0.38 |
