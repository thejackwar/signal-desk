# VWAP + CVD morning setups - S&P 100 backtest (2026-11-29T21:01+00:00)

S&P 100, 2026-05-28 to 2026-11-27. CVD (bid/ask rule) on 12982 of 12982 stock-mornings. Default: 2R target, exit 1200 NY. No costs.

| Setup | Filter | Trades | Win % | Avg % | Avg R | PF | t |
|---|---|---|---|---|---|---|---|
| reclaim | all | 6610 | 47.1 | 0.013 | 0.014 | 1.05 | 1.57 |
| reclaim | cvd | 3680 | 47.6 | 0.016 | 0.026 | 1.06 | 1.41 |
| reclaim | anti | 2930 | 46.6 | 0.009 | -0.001 | 1.04 | 0.76 |
| reclaim | mkt | 3492 | 48.5 | 0.029 | 0.038 | 1.12 | 2.51 |
| reclaim | inplay | 1088 | 50.8 | 0.063 | 0.06 | 1.2 | 2.37 |
| reclaim | cvd+mkt | 1969 | 47.6 | 0.026 | 0.041 | 1.1 | 1.62 |
| reclaim | cvd+inplay | 642 | 50.5 | 0.051 | 0.054 | 1.15 | 1.4 |
| reclaim | mkt+inplay | 633 | 51.0 | 0.067 | 0.064 | 1.21 | 1.88 |
| reclaim | vw | 739 | 44.4 | -0.01 | 0.011 | 0.96 | -0.41 |
| reclaim | mkt+vw | 364 | 47.8 | 0.014 | 0.054 | 1.05 | 0.36 |
| reclaim_cap | all | 6610 | 46.9 | 0.016 | 0.018 | 1.07 | 2.04 |
| reclaim_cap | cvd | 3680 | 47.3 | 0.021 | 0.032 | 1.09 | 1.98 |
| reclaim_cap | anti | 2930 | 46.5 | 0.009 | 0.002 | 1.04 | 0.8 |
| reclaim_cap | mkt | 3492 | 48.1 | 0.031 | 0.044 | 1.13 | 2.84 |
| reclaim_cap | inplay | 1088 | 49.8 | 0.07 | 0.076 | 1.24 | 2.85 |
| reclaim_cap | cvd+mkt | 1969 | 47.2 | 0.029 | 0.047 | 1.12 | 1.9 |
| reclaim_cap | cvd+inplay | 642 | 49.4 | 0.057 | 0.066 | 1.18 | 1.73 |
| reclaim_cap | mkt+inplay | 633 | 49.4 | 0.067 | 0.076 | 1.22 | 2.05 |
| reclaim_cap | vw | 739 | 44.2 | -0.004 | 0.016 | 0.99 | -0.15 |
| reclaim_cap | mkt+vw | 364 | 47.5 | 0.032 | 0.062 | 1.12 | 0.89 |
| rejection | all | 6363 | 37.6 | 0.001 | -0.002 | 1.0 | 0.09 |
| rejection | cvd | 3455 | 38.1 | 0.002 | -0.005 | 1.01 | 0.31 |
| rejection | anti | 2908 | 37.0 | -0.002 | 0.001 | 0.99 | -0.24 |
| rejection | mkt | 3282 | 38.1 | 0.015 | 0.005 | 1.09 | 1.86 |
| rejection | inplay | 998 | 38.7 | 0.027 | 0.066 | 1.13 | 1.41 |
| rejection | cvd+mkt | 1830 | 38.6 | 0.019 | -0.002 | 1.11 | 1.58 |
| rejection | cvd+inplay | 513 | 39.0 | 0.04 | 0.07 | 1.18 | 1.4 |
| rejection | mkt+inplay | 503 | 39.4 | 0.053 | 0.078 | 1.24 | 1.78 |
| rejection | vw | 6082 | 37.4 | 0.001 | -0.002 | 1.01 | 0.25 |
| rejection | mkt+vw | 3123 | 37.8 | 0.015 | 0.003 | 1.09 | 1.83 |
| divergence | all | 4780 | 34.8 | -0.002 | 0.004 | 0.98 | -0.44 |
| divergence | mkt | 2078 | 35.6 | 0.001 | 0.029 | 1.01 | 0.1 |
| divergence | inplay | 842 | 30.4 | -0.019 | -0.104 | 0.87 | -1.42 |
| divergence | mkt+inplay | 349 | 27.5 | -0.036 | -0.176 | 0.75 | -2.13 |
| drive | all | 6873 | 48.9 | 0.007 | 0.012 | 1.01 | 0.46 |
| drive | cvd | 4758 | 48.2 | -0.011 | -0.004 | 0.98 | -0.62 |
| drive | anti | 2115 | 50.4 | 0.045 | 0.048 | 1.11 | 1.83 |
| drive | mkt | 3376 | 49.7 | 0.022 | 0.025 | 1.05 | 1.02 |
| drive | inplay | 1660 | 47.5 | -0.045 | -0.012 | 0.93 | -1.21 |
| drive | cvd+mkt | 2371 | 50.0 | 0.019 | 0.019 | 1.04 | 0.73 |
| drive | cvd+inplay | 1188 | 47.4 | -0.067 | -0.029 | 0.89 | -1.5 |
| drive | mkt+inplay | 947 | 48.0 | -0.035 | 0.003 | 0.95 | -0.68 |

Full grids (every target/exit, long/short) are in backtest.json.

Filters: cvd = CVD agrees (rose over the last 3 candles for a long, fell for a short); anti = it disagrees; mkt = SPY on the trade's side of its VWAP; inplay = first-15-min volume >= 1.5x its 20-day average or a gap of 2%+.

## Top 5 a day (highest first-15-min relative volume), 2|1200

| Setup | Filter | Trades | Win % | Avg % | Avg R | PF | t |
|---|---|---|---|---|---|---|---|
| reclaim | all | 640 | 49.1 | 0.003 | 0.015 | 1.01 | 0.1 |
| reclaim | mkt | 539 | 47.7 | -0.02 | -0.002 | 0.94 | -0.58 |
| reclaim | vw | 551 | 45.4 | 0.009 | 0.043 | 1.03 | 0.29 |
| reclaim | mkt+vw | 304 | 50.0 | 0.042 | 0.113 | 1.16 | 1.02 |
| reclaim | cvd+mkt | 520 | 43.7 | -0.065 | -0.064 | 0.81 | -1.88 |
| reclaim_cap | all | 640 | 48.0 | 0.006 | 0.007 | 1.02 | 0.21 |
| reclaim_cap | mkt | 539 | 46.2 | -0.02 | -0.013 | 0.93 | -0.64 |
| reclaim_cap | vw | 551 | 45.2 | 0.015 | 0.046 | 1.06 | 0.51 |
| reclaim_cap | mkt+vw | 304 | 49.7 | 0.059 | 0.121 | 1.23 | 1.47 |
| reclaim_cap | cvd+mkt | 520 | 42.7 | -0.055 | -0.065 | 0.83 | -1.73 |
| rejection | all | 640 | 38.3 | 0.018 | 0.047 | 1.09 | 0.85 |
| rejection | mkt | 528 | 40.7 | 0.051 | 0.093 | 1.29 | 2.1 |
| rejection | vw | 640 | 38.3 | 0.017 | 0.045 | 1.1 | 0.86 |
| rejection | mkt+vw | 525 | 40.8 | 0.054 | 0.097 | 1.32 | 2.26 |
| rejection | cvd+mkt | 506 | 39.5 | 0.036 | 0.028 | 1.19 | 1.36 |
| divergence | all | 640 | 33.1 | -0.005 | -0.031 | 0.96 | -0.33 |
| divergence | mkt | 636 | 33.5 | -0.006 | -0.02 | 0.95 | -0.55 |
| divergence | cvd+mkt | 636 | 33.5 | -0.006 | -0.02 | 0.95 | -0.55 |
| drive | all | 640 | 50.9 | -0.034 | -0.003 | 0.94 | -0.59 |
| drive | mkt | 640 | 51.2 | 0.05 | 0.046 | 1.09 | 0.86 |
| drive | cvd+mkt | 640 | 49.7 | 0.002 | 0.01 | 1.0 | 0.03 |
