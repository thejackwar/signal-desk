# VWAP + CVD morning setups - S&P 500 backtest (2026-12-26T07:33+00:00)

S&P 500, 2026-05-28 to 2026-12-24. CVD (bid/ask rule) on 71465 of 73191 stock-mornings. Default: 2R target, exit 1200 NY. No costs.

| Setup | Filter | Trades | Win % | Avg % | Avg R | PF | t |
|---|---|---|---|---|---|---|---|
| reclaim | all | 38466 | 47.3 | 0.018 | 0.014 | 1.07 | 4.7 |
| reclaim | cvd | 21124 | 47.5 | 0.018 | 0.013 | 1.07 | 3.51 |
| reclaim | anti | 16382 | 46.7 | 0.018 | 0.009 | 1.07 | 3.08 |
| reclaim | mkt | 19939 | 49.7 | 0.046 | 0.059 | 1.18 | 8.61 |
| reclaim | inplay | 7067 | 50.1 | 0.075 | 0.072 | 1.22 | 6.17 |
| reclaim | cvd+mkt | 11018 | 49.7 | 0.049 | 0.058 | 1.18 | 6.56 |
| reclaim | cvd+inplay | 3977 | 50.1 | 0.064 | 0.064 | 1.18 | 3.9 |
| reclaim | mkt+inplay | 4003 | 53.2 | 0.106 | 0.114 | 1.32 | 6.63 |
| reclaim | vw | 4778 | 47.0 | 0.023 | 0.032 | 1.08 | 2.07 |
| reclaim | mkt+vw | 2449 | 49.6 | 0.046 | 0.083 | 1.17 | 2.94 |
| reclaim_cap | all | 38466 | 46.7 | 0.016 | 0.016 | 1.06 | 4.64 |
| reclaim_cap | cvd | 21124 | 46.8 | 0.017 | 0.016 | 1.07 | 3.62 |
| reclaim_cap | anti | 16382 | 46.3 | 0.015 | 0.013 | 1.06 | 2.86 |
| reclaim_cap | mkt | 19939 | 49.0 | 0.045 | 0.063 | 1.18 | 9.05 |
| reclaim_cap | inplay | 7067 | 48.3 | 0.073 | 0.085 | 1.23 | 6.99 |
| reclaim_cap | cvd+mkt | 11018 | 48.7 | 0.047 | 0.063 | 1.18 | 6.91 |
| reclaim_cap | cvd+inplay | 3977 | 48.0 | 0.067 | 0.075 | 1.2 | 4.71 |
| reclaim_cap | mkt+inplay | 4003 | 50.9 | 0.105 | 0.133 | 1.33 | 7.4 |
| reclaim_cap | vw | 4778 | 46.4 | 0.022 | 0.032 | 1.08 | 2.11 |
| reclaim_cap | mkt+vw | 2449 | 48.9 | 0.054 | 0.084 | 1.2 | 3.65 |
| rejection | all | 35890 | 38.4 | 0.005 | 0.026 | 1.03 | 1.83 |
| rejection | cvd | 18654 | 39.1 | 0.01 | 0.034 | 1.05 | 2.65 |
| rejection | anti | 16345 | 37.8 | 0.0 | 0.024 | 1.0 | 0.1 |
| rejection | mkt | 18881 | 39.8 | 0.021 | 0.06 | 1.11 | 5.58 |
| rejection | inplay | 6291 | 36.4 | -0.011 | -0.013 | 0.96 | -1.34 |
| rejection | cvd+mkt | 9924 | 40.5 | 0.025 | 0.063 | 1.13 | 4.69 |
| rejection | cvd+inplay | 3130 | 37.6 | 0.004 | 0.003 | 1.02 | 0.35 |
| rejection | mkt+inplay | 3182 | 38.4 | 0.011 | 0.036 | 1.04 | 0.89 |
| rejection | vw | 34031 | 38.2 | 0.005 | 0.027 | 1.03 | 1.82 |
| rejection | mkt+vw | 17902 | 39.6 | 0.021 | 0.062 | 1.11 | 5.5 |
| divergence | all | 26651 | 35.2 | -0.002 | 0.003 | 0.99 | -0.9 |
| divergence | mkt | 10993 | 36.7 | 0.007 | 0.047 | 1.05 | 2.11 |
| divergence | inplay | 5281 | 32.9 | -0.012 | -0.049 | 0.93 | -1.99 |
| divergence | mkt+inplay | 2041 | 34.1 | -0.008 | -0.013 | 0.95 | -0.78 |
| drive | all | 39765 | 46.9 | -0.011 | -0.01 | 0.98 | -1.62 |
| drive | cvd | 25373 | 46.9 | -0.017 | -0.014 | 0.97 | -1.95 |
| drive | anti | 13583 | 47.1 | 0.003 | -0.006 | 1.01 | 0.24 |
| drive | mkt | 20101 | 46.7 | -0.035 | -0.017 | 0.94 | -3.43 |
| drive | inplay | 10228 | 46.8 | -0.017 | -0.007 | 0.98 | -0.98 |
| drive | cvd+mkt | 12814 | 46.6 | -0.042 | -0.023 | 0.93 | -3.17 |
| drive | cvd+inplay | 6486 | 46.0 | -0.045 | -0.02 | 0.94 | -1.99 |
| drive | mkt+inplay | 5863 | 46.9 | -0.049 | -0.007 | 0.93 | -2.0 |

Full grids (every target/exit, long/short) are in backtest.json.

Filters: cvd = CVD agrees (rose over the last 3 candles for a long, fell for a short); anti = it disagrees; mkt = SPY on the trade's side of its VWAP; inplay = first-15-min volume >= 1.5x its 20-day average or a gap of 2%+.

## Top 5 a day (highest first-15-min relative volume), 2|1200

| Setup | Filter | Trades | Win % | Avg % | Avg R | PF | t |
|---|---|---|---|---|---|---|---|
| reclaim | all | 735 | 45.7 | 0.042 | 0.016 | 1.1 | 0.99 |
| reclaim | mkt | 626 | 47.8 | 0.054 | 0.029 | 1.15 | 1.29 |
| reclaim | vw | 735 | 49.0 | 0.043 | 0.06 | 1.14 | 1.33 |
| reclaim | mkt+vw | 567 | 48.3 | 0.001 | 0.031 | 1.0 | 0.02 |
| reclaim | cvd+mkt | 625 | 47.2 | -0.011 | -0.002 | 0.97 | -0.28 |
| reclaim_cap | all | 735 | 43.5 | 0.025 | 0.02 | 1.07 | 0.74 |
| reclaim_cap | mkt | 626 | 44.9 | 0.012 | 0.016 | 1.04 | 0.35 |
| reclaim_cap | vw | 735 | 48.0 | 0.044 | 0.067 | 1.15 | 1.51 |
| reclaim_cap | mkt+vw | 567 | 47.3 | 0.013 | 0.036 | 1.04 | 0.41 |
| reclaim_cap | cvd+mkt | 625 | 45.1 | -0.01 | -0.006 | 0.97 | -0.29 |
| rejection | all | 735 | 34.6 | -0.055 | -0.074 | 0.8 | -2.21 |
| rejection | mkt | 640 | 35.9 | -0.038 | -0.04 | 0.85 | -1.49 |
| rejection | vw | 735 | 34.0 | -0.048 | -0.074 | 0.83 | -1.95 |
| rejection | mkt+vw | 639 | 36.6 | -0.021 | -0.011 | 0.91 | -0.87 |
| rejection | cvd+mkt | 631 | 34.1 | -0.043 | -0.082 | 0.83 | -1.69 |
| divergence | all | 735 | 34.0 | -0.006 | -0.025 | 0.96 | -0.34 |
| divergence | mkt | 735 | 37.3 | 0.022 | 0.075 | 1.14 | 1.26 |
| divergence | cvd+mkt | 735 | 37.3 | 0.022 | 0.075 | 1.14 | 1.26 |
| drive | all | 735 | 46.7 | -0.067 | -0.014 | 0.92 | -0.81 |
| drive | mkt | 735 | 47.8 | -0.075 | -0.02 | 0.91 | -0.97 |
| drive | cvd+mkt | 735 | 48.3 | -0.015 | 0.005 | 0.98 | -0.21 |
