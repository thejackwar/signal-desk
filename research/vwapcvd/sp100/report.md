# VWAP + CVD morning setups - S&P 100 backtest (2026-12-05T06:11+00:00)

S&P 100, 2026-05-28 to 2026-12-04. CVD (bid/ask rule) on 13489 of 13489 stock-mornings. Default: 2R target, exit 1200 NY. No costs.

| Setup | Filter | Trades | Win % | Avg % | Avg R | PF | t |
|---|---|---|---|---|---|---|---|
| reclaim | all | 6884 | 47.2 | 0.013 | 0.014 | 1.05 | 1.63 |
| reclaim | cvd | 3830 | 47.7 | 0.018 | 0.028 | 1.07 | 1.63 |
| reclaim | anti | 3054 | 46.6 | 0.006 | -0.002 | 1.03 | 0.57 |
| reclaim | mkt | 3626 | 48.4 | 0.028 | 0.036 | 1.11 | 2.47 |
| reclaim | inplay | 1124 | 51.0 | 0.064 | 0.065 | 1.21 | 2.45 |
| reclaim | cvd+mkt | 2038 | 47.7 | 0.027 | 0.041 | 1.11 | 1.75 |
| reclaim | cvd+inplay | 662 | 50.6 | 0.053 | 0.059 | 1.16 | 1.49 |
| reclaim | mkt+inplay | 653 | 51.5 | 0.07 | 0.071 | 1.22 | 2.01 |
| reclaim | vw | 771 | 45.0 | -0.003 | 0.021 | 0.99 | -0.11 |
| reclaim | mkt+vw | 378 | 48.7 | 0.031 | 0.069 | 1.11 | 0.83 |
| reclaim_cap | all | 6884 | 46.9 | 0.016 | 0.019 | 1.07 | 2.11 |
| reclaim_cap | cvd | 3830 | 47.4 | 0.023 | 0.034 | 1.09 | 2.18 |
| reclaim_cap | anti | 3054 | 46.4 | 0.007 | 0.0 | 1.03 | 0.68 |
| reclaim_cap | mkt | 3626 | 48.0 | 0.03 | 0.042 | 1.13 | 2.81 |
| reclaim_cap | inplay | 1124 | 50.0 | 0.072 | 0.082 | 1.25 | 2.98 |
| reclaim_cap | cvd+mkt | 2038 | 47.3 | 0.03 | 0.047 | 1.12 | 2.01 |
| reclaim_cap | cvd+inplay | 662 | 49.5 | 0.06 | 0.072 | 1.19 | 1.83 |
| reclaim_cap | mkt+inplay | 653 | 49.9 | 0.071 | 0.083 | 1.24 | 2.21 |
| reclaim_cap | vw | 771 | 44.9 | 0.004 | 0.027 | 1.01 | 0.16 |
| reclaim_cap | mkt+vw | 378 | 48.4 | 0.048 | 0.079 | 1.18 | 1.32 |
| rejection | all | 6638 | 37.6 | -0.001 | -0.002 | 0.99 | -0.18 |
| rejection | cvd | 3609 | 38.2 | 0.001 | -0.001 | 1.0 | 0.07 |
| rejection | anti | 3029 | 36.9 | -0.003 | -0.002 | 0.98 | -0.37 |
| rejection | mkt | 3435 | 38.3 | 0.013 | 0.005 | 1.07 | 1.55 |
| rejection | inplay | 1025 | 38.3 | 0.022 | 0.058 | 1.1 | 1.19 |
| rejection | cvd+mkt | 1921 | 38.9 | 0.015 | 0.001 | 1.08 | 1.29 |
| rejection | cvd+inplay | 531 | 38.8 | 0.034 | 0.068 | 1.15 | 1.21 |
| rejection | mkt+inplay | 518 | 39.0 | 0.048 | 0.069 | 1.22 | 1.64 |
| rejection | vw | 6335 | 37.4 | 0.0 | -0.001 | 1.0 | 0.07 |
| rejection | mkt+vw | 3258 | 37.9 | 0.013 | 0.004 | 1.08 | 1.62 |
| divergence | all | 4962 | 34.7 | -0.003 | 0.001 | 0.98 | -0.61 |
| divergence | mkt | 2142 | 35.5 | -0.0 | 0.024 | 1.0 | -0.07 |
| divergence | inplay | 862 | 30.6 | -0.019 | -0.099 | 0.87 | -1.44 |
| divergence | mkt+inplay | 354 | 27.4 | -0.039 | -0.179 | 0.73 | -2.31 |
| drive | all | 7118 | 48.9 | 0.008 | 0.012 | 1.02 | 0.59 |
| drive | cvd | 4924 | 48.2 | -0.01 | -0.004 | 0.98 | -0.61 |
| drive | anti | 2194 | 50.3 | 0.049 | 0.049 | 1.12 | 2.06 |
| drive | mkt | 3498 | 49.7 | 0.028 | 0.028 | 1.06 | 1.31 |
| drive | inplay | 1697 | 47.4 | -0.042 | -0.01 | 0.93 | -1.15 |
| drive | cvd+mkt | 2449 | 50.1 | 0.022 | 0.021 | 1.05 | 0.89 |
| drive | cvd+inplay | 1217 | 47.2 | -0.065 | -0.028 | 0.9 | -1.49 |
| drive | mkt+inplay | 966 | 48.1 | -0.028 | 0.006 | 0.96 | -0.55 |

Full grids (every target/exit, long/short) are in backtest.json.

Filters: cvd = CVD agrees (rose over the last 3 candles for a long, fell for a short); anti = it disagrees; mkt = SPY on the trade's side of its VWAP; inplay = first-15-min volume >= 1.5x its 20-day average or a gap of 2%+.

## Top 5 a day (highest first-15-min relative volume), 2|1200

| Setup | Filter | Trades | Win % | Avg % | Avg R | PF | t |
|---|---|---|---|---|---|---|---|
| reclaim | all | 665 | 48.9 | 0.002 | 0.018 | 1.01 | 0.05 |
| reclaim | mkt | 559 | 47.4 | -0.022 | -0.007 | 0.93 | -0.66 |
| reclaim | vw | 575 | 45.7 | 0.011 | 0.046 | 1.04 | 0.37 |
| reclaim | mkt+vw | 314 | 50.6 | 0.053 | 0.117 | 1.2 | 1.27 |
| reclaim | cvd+mkt | 540 | 43.5 | -0.069 | -0.069 | 0.79 | -2.05 |
| reclaim_cap | all | 665 | 47.8 | 0.005 | 0.01 | 1.02 | 0.18 |
| reclaim_cap | mkt | 559 | 46.0 | -0.023 | -0.017 | 0.93 | -0.72 |
| reclaim_cap | vw | 575 | 45.6 | 0.017 | 0.05 | 1.06 | 0.59 |
| reclaim_cap | mkt+vw | 314 | 50.3 | 0.068 | 0.127 | 1.27 | 1.68 |
| reclaim_cap | cvd+mkt | 540 | 42.6 | -0.059 | -0.071 | 0.81 | -1.91 |
| rejection | all | 665 | 38.2 | 0.019 | 0.034 | 1.1 | 0.93 |
| rejection | mkt | 551 | 41.2 | 0.054 | 0.095 | 1.31 | 2.31 |
| rejection | vw | 665 | 38.2 | 0.019 | 0.034 | 1.11 | 0.96 |
| rejection | mkt+vw | 548 | 41.2 | 0.059 | 0.103 | 1.35 | 2.53 |
| rejection | cvd+mkt | 527 | 40.8 | 0.041 | 0.054 | 1.22 | 1.61 |
| divergence | all | 665 | 32.8 | -0.008 | -0.044 | 0.94 | -0.57 |
| divergence | mkt | 661 | 33.6 | -0.008 | -0.02 | 0.94 | -0.68 |
| divergence | cvd+mkt | 661 | 33.6 | -0.008 | -0.02 | 0.94 | -0.68 |
| drive | all | 665 | 51.1 | -0.024 | 0.004 | 0.96 | -0.42 |
| drive | mkt | 665 | 51.9 | 0.071 | 0.063 | 1.14 | 1.27 |
| drive | cvd+mkt | 665 | 50.1 | 0.011 | 0.016 | 1.02 | 0.2 |
