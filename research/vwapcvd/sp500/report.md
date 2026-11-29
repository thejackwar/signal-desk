# VWAP + CVD morning setups - S&P 500 backtest (2026-11-29T21:17+00:00)

S&P 500, 2026-05-28 to 2026-11-27. CVD (bid/ask rule) on 63758 of 63758 stock-mornings. Default: 2R target, exit 1200 NY. No costs.

| Setup | Filter | Trades | Win % | Avg % | Avg R | PF | t |
|---|---|---|---|---|---|---|---|
| reclaim | all | 33470 | 46.9 | 0.013 | 0.007 | 1.05 | 3.22 |
| reclaim | cvd | 18904 | 47.2 | 0.013 | 0.007 | 1.05 | 2.4 |
| reclaim | anti | 14566 | 46.6 | 0.013 | 0.006 | 1.05 | 2.16 |
| reclaim | mkt | 17537 | 49.1 | 0.039 | 0.045 | 1.15 | 6.73 |
| reclaim | inplay | 6188 | 48.6 | 0.049 | 0.047 | 1.14 | 3.8 |
| reclaim | cvd+mkt | 9993 | 49.0 | 0.04 | 0.045 | 1.15 | 5.09 |
| reclaim | cvd+inplay | 3597 | 48.7 | 0.038 | 0.037 | 1.1 | 2.2 |
| reclaim | mkt+inplay | 3503 | 51.1 | 0.081 | 0.077 | 1.23 | 4.65 |
| reclaim | vw | 4116 | 46.3 | 0.008 | 0.013 | 1.03 | 0.67 |
| reclaim | mkt+vw | 2130 | 48.8 | 0.033 | 0.059 | 1.12 | 1.96 |
| reclaim_cap | all | 33470 | 46.3 | 0.012 | 0.009 | 1.05 | 3.27 |
| reclaim_cap | cvd | 18904 | 46.4 | 0.013 | 0.009 | 1.05 | 2.55 |
| reclaim_cap | anti | 14566 | 46.1 | 0.011 | 0.009 | 1.04 | 2.05 |
| reclaim_cap | mkt | 17537 | 48.3 | 0.038 | 0.05 | 1.15 | 7.19 |
| reclaim_cap | inplay | 6188 | 46.8 | 0.052 | 0.058 | 1.16 | 4.65 |
| reclaim_cap | cvd+mkt | 9993 | 48.0 | 0.039 | 0.049 | 1.15 | 5.46 |
| reclaim_cap | cvd+inplay | 3597 | 46.6 | 0.044 | 0.045 | 1.13 | 2.97 |
| reclaim_cap | mkt+inplay | 3503 | 48.7 | 0.082 | 0.097 | 1.25 | 5.37 |
| reclaim_cap | vw | 4116 | 45.7 | 0.009 | 0.012 | 1.03 | 0.85 |
| reclaim_cap | mkt+vw | 2130 | 48.1 | 0.042 | 0.059 | 1.15 | 2.64 |
| rejection | all | 31154 | 38.5 | 0.007 | 0.031 | 1.04 | 2.51 |
| rejection | cvd | 16555 | 38.9 | 0.01 | 0.03 | 1.05 | 2.55 |
| rejection | anti | 14599 | 38.1 | 0.003 | 0.031 | 1.02 | 0.88 |
| rejection | mkt | 15981 | 39.8 | 0.025 | 0.061 | 1.13 | 6.0 |
| rejection | inplay | 5568 | 37.1 | -0.0 | 0.007 | 1.0 | -0.02 |
| rejection | cvd+mkt | 8595 | 40.1 | 0.026 | 0.053 | 1.14 | 4.58 |
| rejection | cvd+inplay | 2814 | 38.3 | 0.017 | 0.022 | 1.07 | 1.29 |
| rejection | mkt+inplay | 2781 | 38.7 | 0.024 | 0.044 | 1.1 | 1.82 |
| rejection | vw | 29593 | 38.2 | 0.007 | 0.03 | 1.04 | 2.32 |
| rejection | mkt+vw | 15194 | 39.6 | 0.023 | 0.06 | 1.13 | 5.6 |
| divergence | all | 23734 | 35.4 | -0.001 | 0.007 | 0.99 | -0.42 |
| divergence | mkt | 10092 | 36.4 | 0.006 | 0.039 | 1.04 | 1.64 |
| divergence | inplay | 4750 | 33.0 | -0.014 | -0.042 | 0.92 | -2.16 |
| divergence | mkt+inplay | 1921 | 33.2 | -0.018 | -0.04 | 0.9 | -1.74 |
| drive | all | 35248 | 46.9 | -0.009 | -0.013 | 0.98 | -1.26 |
| drive | cvd | 23020 | 46.9 | -0.015 | -0.015 | 0.97 | -1.67 |
| drive | anti | 12228 | 46.9 | 0.002 | -0.009 | 1.0 | 0.19 |
| drive | mkt | 17506 | 46.6 | -0.031 | -0.02 | 0.95 | -2.8 |
| drive | inplay | 9141 | 46.8 | -0.018 | -0.011 | 0.97 | -0.98 |
| drive | cvd+mkt | 11508 | 46.7 | -0.038 | -0.023 | 0.93 | -2.71 |
| drive | cvd+inplay | 5958 | 46.2 | -0.041 | -0.02 | 0.94 | -1.75 |
| drive | mkt+inplay | 5195 | 46.2 | -0.069 | -0.023 | 0.91 | -2.59 |

Full grids (every target/exit, long/short) are in backtest.json.

Filters: cvd = CVD agrees (rose over the last 3 candles for a long, fell for a short); anti = it disagrees; mkt = SPY on the trade's side of its VWAP; inplay = first-15-min volume >= 1.5x its 20-day average or a gap of 2%+.

## Top 5 a day (highest first-15-min relative volume), 2|1200

| Setup | Filter | Trades | Win % | Avg % | Avg R | PF | t |
|---|---|---|---|---|---|---|---|
| reclaim | all | 640 | 44.5 | 0.013 | 0.003 | 1.03 | 0.28 |
| reclaim | mkt | 551 | 47.0 | 0.049 | 0.029 | 1.14 | 1.08 |
| reclaim | vw | 640 | 48.6 | 0.034 | 0.043 | 1.11 | 0.95 |
| reclaim | mkt+vw | 495 | 48.3 | -0.003 | 0.025 | 0.99 | -0.07 |
| reclaim | cvd+mkt | 550 | 46.5 | -0.022 | -0.014 | 0.94 | -0.49 |
| reclaim_cap | all | 640 | 42.3 | 0.006 | 0.004 | 1.02 | 0.16 |
| reclaim_cap | mkt | 551 | 43.9 | 0.007 | 0.013 | 1.02 | 0.19 |
| reclaim_cap | vw | 640 | 47.7 | 0.039 | 0.052 | 1.13 | 1.24 |
| reclaim_cap | mkt+vw | 495 | 47.1 | 0.014 | 0.032 | 1.05 | 0.39 |
| reclaim_cap | cvd+mkt | 550 | 44.4 | -0.012 | -0.016 | 0.96 | -0.35 |
| rejection | all | 640 | 34.5 | -0.043 | -0.072 | 0.85 | -1.6 |
| rejection | mkt | 560 | 36.4 | -0.03 | -0.029 | 0.88 | -1.09 |
| rejection | vw | 640 | 34.2 | -0.037 | -0.067 | 0.87 | -1.38 |
| rejection | mkt+vw | 559 | 37.2 | -0.019 | 0.003 | 0.92 | -0.72 |
| rejection | cvd+mkt | 551 | 34.3 | -0.035 | -0.08 | 0.86 | -1.29 |
| divergence | all | 640 | 34.5 | -0.007 | -0.006 | 0.96 | -0.38 |
| divergence | mkt | 640 | 36.2 | 0.014 | 0.044 | 1.09 | 0.74 |
| divergence | cvd+mkt | 640 | 36.2 | 0.014 | 0.044 | 1.09 | 0.74 |
| drive | all | 640 | 47.7 | -0.067 | -0.017 | 0.92 | -0.76 |
| drive | mkt | 640 | 47.5 | -0.101 | -0.036 | 0.88 | -1.19 |
| drive | cvd+mkt | 640 | 47.5 | -0.076 | -0.027 | 0.9 | -0.96 |
