# VWAP + CVD morning setups - S&P 100 backtest (2026-12-12T06:20+00:00)

S&P 100, 2026-05-28 to 2026-12-11. CVD (bid/ask rule) on 13996 of 13996 stock-mornings. Default: 2R target, exit 1200 NY. No costs.

| Setup | Filter | Trades | Win % | Avg % | Avg R | PF | t |
|---|---|---|---|---|---|---|---|
| reclaim | all | 7108 | 46.8 | 0.01 | 0.008 | 1.04 | 1.23 |
| reclaim | cvd | 3953 | 47.4 | 0.016 | 0.023 | 1.06 | 1.44 |
| reclaim | anti | 3155 | 46.1 | 0.002 | -0.012 | 1.01 | 0.17 |
| reclaim | mkt | 3693 | 48.4 | 0.027 | 0.034 | 1.11 | 2.47 |
| reclaim | inplay | 1148 | 50.9 | 0.064 | 0.062 | 1.21 | 2.47 |
| reclaim | cvd+mkt | 2075 | 47.8 | 0.027 | 0.041 | 1.11 | 1.75 |
| reclaim | cvd+inplay | 676 | 50.7 | 0.057 | 0.06 | 1.17 | 1.61 |
| reclaim | mkt+inplay | 657 | 51.8 | 0.072 | 0.073 | 1.23 | 2.06 |
| reclaim | vw | 808 | 45.4 | 0.005 | 0.024 | 1.02 | 0.2 |
| reclaim | mkt+vw | 388 | 49.0 | 0.031 | 0.069 | 1.11 | 0.82 |
| reclaim_cap | all | 7108 | 46.6 | 0.013 | 0.012 | 1.05 | 1.68 |
| reclaim_cap | cvd | 3953 | 47.1 | 0.021 | 0.03 | 1.08 | 1.99 |
| reclaim_cap | anti | 3155 | 46.0 | 0.003 | -0.009 | 1.01 | 0.23 |
| reclaim_cap | mkt | 3693 | 48.0 | 0.03 | 0.041 | 1.13 | 2.82 |
| reclaim_cap | inplay | 1148 | 49.9 | 0.071 | 0.079 | 1.24 | 2.96 |
| reclaim_cap | cvd+mkt | 2075 | 47.4 | 0.03 | 0.047 | 1.12 | 2.03 |
| reclaim_cap | cvd+inplay | 676 | 49.7 | 0.062 | 0.073 | 1.2 | 1.92 |
| reclaim_cap | mkt+inplay | 657 | 50.2 | 0.073 | 0.085 | 1.25 | 2.27 |
| reclaim_cap | vw | 808 | 45.3 | 0.011 | 0.032 | 1.04 | 0.44 |
| reclaim_cap | mkt+vw | 388 | 48.7 | 0.049 | 0.079 | 1.19 | 1.36 |
| rejection | all | 6907 | 38.1 | 0.004 | 0.012 | 1.02 | 0.78 |
| rejection | cvd | 3772 | 38.9 | 0.007 | 0.016 | 1.04 | 0.96 |
| rejection | anti | 3135 | 37.2 | 0.0 | 0.007 | 1.0 | 0.04 |
| rejection | mkt | 3650 | 39.0 | 0.02 | 0.028 | 1.12 | 2.57 |
| rejection | inplay | 1053 | 38.6 | 0.021 | 0.06 | 1.1 | 1.13 |
| rejection | cvd+mkt | 2051 | 39.9 | 0.025 | 0.032 | 1.15 | 2.24 |
| rejection | cvd+inplay | 546 | 39.2 | 0.032 | 0.07 | 1.15 | 1.17 |
| rejection | mkt+inplay | 540 | 39.6 | 0.047 | 0.078 | 1.22 | 1.69 |
| rejection | vw | 6586 | 37.9 | 0.005 | 0.014 | 1.03 | 1.0 |
| rejection | mkt+vw | 3462 | 38.8 | 0.021 | 0.028 | 1.13 | 2.62 |
| divergence | all | 5133 | 34.7 | -0.003 | -0.001 | 0.98 | -0.59 |
| divergence | mkt | 2195 | 35.6 | 0.0 | 0.027 | 1.0 | 0.07 |
| divergence | inplay | 879 | 30.9 | -0.017 | -0.09 | 0.88 | -1.32 |
| divergence | mkt+inplay | 360 | 27.8 | -0.039 | -0.173 | 0.73 | -2.33 |
| drive | all | 7372 | 48.5 | -0.001 | 0.007 | 1.0 | -0.1 |
| drive | cvd | 5091 | 47.8 | -0.02 | -0.01 | 0.96 | -1.22 |
| drive | anti | 2281 | 50.1 | 0.041 | 0.045 | 1.1 | 1.72 |
| drive | mkt | 3652 | 48.7 | 0.003 | 0.012 | 1.01 | 0.12 |
| drive | inplay | 1731 | 47.0 | -0.052 | -0.017 | 0.92 | -1.42 |
| drive | cvd+mkt | 2553 | 49.0 | -0.004 | 0.005 | 0.99 | -0.15 |
| drive | cvd+inplay | 1239 | 46.8 | -0.074 | -0.034 | 0.88 | -1.72 |
| drive | mkt+inplay | 993 | 47.3 | -0.044 | -0.007 | 0.93 | -0.88 |

Full grids (every target/exit, long/short) are in backtest.json.

Filters: cvd = CVD agrees (rose over the last 3 candles for a long, fell for a short); anti = it disagrees; mkt = SPY on the trade's side of its VWAP; inplay = first-15-min volume >= 1.5x its 20-day average or a gap of 2%+.

## Top 5 a day (highest first-15-min relative volume), 2|1200

| Setup | Filter | Trades | Win % | Avg % | Avg R | PF | t |
|---|---|---|---|---|---|---|---|
| reclaim | all | 690 | 48.8 | 0.009 | 0.02 | 1.03 | 0.31 |
| reclaim | mkt | 574 | 46.9 | -0.025 | -0.015 | 0.92 | -0.77 |
| reclaim | vw | 594 | 46.0 | 0.016 | 0.047 | 1.06 | 0.55 |
| reclaim | mkt+vw | 324 | 50.9 | 0.051 | 0.115 | 1.19 | 1.26 |
| reclaim | cvd+mkt | 555 | 43.4 | -0.067 | -0.074 | 0.8 | -2.04 |
| reclaim_cap | all | 690 | 47.8 | 0.011 | 0.013 | 1.04 | 0.37 |
| reclaim_cap | mkt | 574 | 45.5 | -0.026 | -0.025 | 0.91 | -0.86 |
| reclaim_cap | vw | 594 | 45.8 | 0.021 | 0.052 | 1.08 | 0.76 |
| reclaim_cap | mkt+vw | 324 | 50.6 | 0.068 | 0.125 | 1.27 | 1.72 |
| reclaim_cap | cvd+mkt | 555 | 42.5 | -0.058 | -0.074 | 0.82 | -1.91 |
| rejection | all | 690 | 38.4 | 0.017 | 0.036 | 1.1 | 0.89 |
| rejection | mkt | 576 | 41.5 | 0.053 | 0.101 | 1.31 | 2.32 |
| rejection | vw | 690 | 38.6 | 0.02 | 0.044 | 1.11 | 1.02 |
| rejection | mkt+vw | 573 | 41.5 | 0.059 | 0.112 | 1.35 | 2.59 |
| rejection | cvd+mkt | 552 | 41.7 | 0.044 | 0.071 | 1.24 | 1.79 |
| divergence | all | 690 | 33.2 | -0.004 | -0.032 | 0.97 | -0.26 |
| divergence | mkt | 683 | 33.8 | -0.006 | -0.018 | 0.95 | -0.53 |
| divergence | cvd+mkt | 683 | 33.8 | -0.006 | -0.018 | 0.95 | -0.53 |
| drive | all | 690 | 50.4 | -0.034 | -0.003 | 0.94 | -0.61 |
| drive | mkt | 690 | 51.0 | 0.054 | 0.05 | 1.1 | 0.98 |
| drive | cvd+mkt | 690 | 49.0 | -0.015 | 0.003 | 0.97 | -0.27 |
