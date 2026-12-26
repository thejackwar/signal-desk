# VWAP + CVD morning setups - S&P 100 backtest (2026-12-26T07:03+00:00)

S&P 100, 2026-05-28 to 2026-12-24. CVD (bid/ask rule) on 14376 of 14905 stock-mornings. Default: 2R target, exit 1200 NY. No costs.

| Setup | Filter | Trades | Win % | Avg % | Avg R | PF | t |
|---|---|---|---|---|---|---|---|
| reclaim | all | 7586 | 47.3 | 0.013 | 0.017 | 1.05 | 1.73 |
| reclaim | cvd | 4051 | 47.7 | 0.018 | 0.028 | 1.07 | 1.68 |
| reclaim | anti | 3247 | 46.1 | 0.003 | -0.01 | 1.01 | 0.25 |
| reclaim | mkt | 3971 | 49.2 | 0.035 | 0.05 | 1.15 | 3.3 |
| reclaim | inplay | 1237 | 52.0 | 0.078 | 0.088 | 1.26 | 3.15 |
| reclaim | cvd+mkt | 2129 | 48.3 | 0.033 | 0.053 | 1.13 | 2.13 |
| reclaim | cvd+inplay | 697 | 51.5 | 0.068 | 0.079 | 1.21 | 1.95 |
| reclaim | mkt+inplay | 725 | 53.7 | 0.097 | 0.118 | 1.33 | 2.96 |
| reclaim | vw | 860 | 46.2 | 0.014 | 0.046 | 1.05 | 0.57 |
| reclaim | mkt+vw | 421 | 50.4 | 0.049 | 0.108 | 1.18 | 1.36 |
| reclaim_cap | all | 7586 | 47.1 | 0.016 | 0.021 | 1.06 | 2.15 |
| reclaim_cap | cvd | 4051 | 47.4 | 0.023 | 0.035 | 1.09 | 2.25 |
| reclaim_cap | anti | 3247 | 46.0 | 0.004 | -0.007 | 1.01 | 0.33 |
| reclaim_cap | mkt | 3971 | 48.8 | 0.038 | 0.057 | 1.16 | 3.72 |
| reclaim_cap | inplay | 1237 | 51.0 | 0.084 | 0.103 | 1.29 | 3.65 |
| reclaim_cap | cvd+mkt | 2129 | 47.9 | 0.035 | 0.059 | 1.15 | 2.45 |
| reclaim_cap | cvd+inplay | 697 | 50.5 | 0.073 | 0.093 | 1.24 | 2.3 |
| reclaim_cap | mkt+inplay | 725 | 52.3 | 0.1 | 0.131 | 1.35 | 3.28 |
| reclaim_cap | vw | 860 | 46.0 | 0.02 | 0.053 | 1.07 | 0.85 |
| reclaim_cap | mkt+vw | 421 | 50.1 | 0.067 | 0.119 | 1.26 | 1.92 |
| rejection | all | 7377 | 38.0 | 0.003 | 0.009 | 1.02 | 0.67 |
| rejection | cvd | 3872 | 39.0 | 0.007 | 0.02 | 1.04 | 0.99 |
| rejection | anti | 3223 | 37.0 | -0.001 | 0.002 | 0.99 | -0.16 |
| rejection | mkt | 3900 | 39.2 | 0.02 | 0.031 | 1.12 | 2.63 |
| rejection | inplay | 1120 | 38.1 | 0.02 | 0.047 | 1.1 | 1.14 |
| rejection | cvd+mkt | 2099 | 40.3 | 0.026 | 0.041 | 1.15 | 2.39 |
| rejection | cvd+inplay | 554 | 38.8 | 0.028 | 0.057 | 1.13 | 1.03 |
| rejection | mkt+inplay | 566 | 39.9 | 0.053 | 0.086 | 1.25 | 1.94 |
| rejection | vw | 7039 | 37.8 | 0.005 | 0.011 | 1.03 | 0.9 |
| rejection | mkt+vw | 3704 | 38.9 | 0.021 | 0.032 | 1.13 | 2.7 |
| divergence | all | 5280 | 34.5 | -0.003 | -0.005 | 0.97 | -0.81 |
| divergence | mkt | 2223 | 35.7 | 0.001 | 0.03 | 1.01 | 0.17 |
| divergence | inplay | 909 | 30.7 | -0.018 | -0.097 | 0.88 | -1.41 |
| divergence | mkt+inplay | 365 | 28.2 | -0.035 | -0.16 | 0.76 | -2.07 |
| drive | all | 7744 | 48.5 | -0.003 | 0.007 | 0.99 | -0.2 |
| drive | cvd | 5174 | 47.9 | -0.021 | -0.009 | 0.96 | -1.27 |
| drive | anti | 2327 | 50.2 | 0.044 | 0.047 | 1.11 | 1.87 |
| drive | mkt | 3869 | 49.2 | 0.01 | 0.02 | 1.02 | 0.52 |
| drive | inplay | 1832 | 47.4 | -0.042 | -0.013 | 0.93 | -1.18 |
| drive | cvd+mkt | 2597 | 49.3 | -0.0 | 0.008 | 1.0 | -0.01 |
| drive | cvd+inplay | 1259 | 46.9 | -0.074 | -0.033 | 0.88 | -1.74 |
| drive | mkt+inplay | 1053 | 48.8 | -0.003 | 0.02 | 1.0 | -0.06 |

Full grids (every target/exit, long/short) are in backtest.json.

Filters: cvd = CVD agrees (rose over the last 3 candles for a long, fell for a short); anti = it disagrees; mkt = SPY on the trade's side of its VWAP; inplay = first-15-min volume >= 1.5x its 20-day average or a gap of 2%+.

## Top 5 a day (highest first-15-min relative volume), 2|1200

| Setup | Filter | Trades | Win % | Avg % | Avg R | PF | t |
|---|---|---|---|---|---|---|---|
| reclaim | all | 735 | 48.4 | 0.007 | 0.017 | 1.02 | 0.24 |
| reclaim | mkt | 614 | 46.9 | -0.029 | -0.017 | 0.9 | -0.93 |
| reclaim | vw | 634 | 46.8 | 0.029 | 0.071 | 1.11 | 1.04 |
| reclaim | mkt+vw | 352 | 51.7 | 0.063 | 0.142 | 1.24 | 1.6 |
| reclaim | cvd+mkt | 584 | 44.2 | -0.059 | -0.054 | 0.82 | -1.84 |
| reclaim_cap | all | 735 | 47.3 | 0.005 | 0.007 | 1.02 | 0.2 |
| reclaim_cap | mkt | 614 | 45.6 | -0.029 | -0.027 | 0.9 | -1.01 |
| reclaim_cap | vw | 634 | 46.7 | 0.034 | 0.077 | 1.13 | 1.27 |
| reclaim_cap | mkt+vw | 352 | 51.4 | 0.08 | 0.152 | 1.31 | 2.08 |
| reclaim_cap | cvd+mkt | 584 | 43.3 | -0.049 | -0.053 | 0.84 | -1.67 |
| rejection | all | 735 | 37.8 | 0.012 | 0.016 | 1.06 | 0.62 |
| rejection | mkt | 606 | 41.3 | 0.052 | 0.097 | 1.3 | 2.33 |
| rejection | vw | 735 | 37.7 | 0.013 | 0.02 | 1.07 | 0.7 |
| rejection | mkt+vw | 603 | 41.1 | 0.057 | 0.105 | 1.33 | 2.55 |
| rejection | cvd+mkt | 579 | 42.1 | 0.044 | 0.085 | 1.24 | 1.83 |
| divergence | all | 735 | 33.1 | -0.007 | -0.038 | 0.95 | -0.51 |
| divergence | mkt | 708 | 34.0 | -0.005 | -0.007 | 0.96 | -0.44 |
| divergence | cvd+mkt | 708 | 34.0 | -0.005 | -0.007 | 0.96 | -0.44 |
| drive | all | 735 | 50.7 | -0.032 | -0.003 | 0.94 | -0.59 |
| drive | mkt | 735 | 51.6 | 0.059 | 0.052 | 1.11 | 1.12 |
| drive | cvd+mkt | 721 | 49.7 | -0.003 | 0.013 | 0.99 | -0.06 |
