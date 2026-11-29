# VWAP + CVD morning setups - S&P 100 backtest (2026-11-29T19:26+00:00)

S&P 100, 2026-10-28 to 2026-11-27. CVD (bid/ask rule) on 2230 of 2230 stock-mornings. Default: 2R target, exit 1200 NY. No costs.

| Setup | Filter | Trades | Win % | Avg % | Avg R | PF | t |
|---|---|---|---|---|---|---|---|
| reclaim | all | 1104 | 50.2 | 0.042 | 0.049 | 1.17 | 1.99 |
| reclaim | cvd | 623 | 49.6 | 0.035 | 0.041 | 1.14 | 1.2 |
| reclaim | anti | 481 | 50.9 | 0.052 | 0.059 | 1.22 | 1.68 |
| reclaim | mkt | 623 | 56.5 | 0.126 | 0.179 | 1.59 | 4.37 |
| reclaim | inplay | 246 | 55.3 | 0.163 | 0.135 | 1.55 | 2.7 |
| reclaim | cvd+mkt | 334 | 54.5 | 0.119 | 0.164 | 1.54 | 2.87 |
| reclaim | cvd+inplay | 147 | 53.1 | 0.121 | 0.108 | 1.36 | 1.5 |
| reclaim | mkt+inplay | 146 | 57.5 | 0.157 | 0.138 | 1.52 | 2.0 |
| rejection | all | 1046 | 37.2 | 0.021 | 0.016 | 1.12 | 1.39 |
| rejection | cvd | 524 | 39.7 | 0.03 | 0.062 | 1.18 | 1.35 |
| rejection | anti | 522 | 34.7 | 0.013 | -0.03 | 1.07 | 0.6 |
| rejection | mkt | 545 | 41.7 | 0.084 | 0.13 | 1.52 | 3.52 |
| rejection | inplay | 211 | 37.0 | 0.027 | 0.004 | 1.12 | 0.59 |
| rejection | cvd+mkt | 283 | 45.6 | 0.104 | 0.205 | 1.69 | 3.12 |
| rejection | cvd+inplay | 101 | 37.6 | 0.028 | -0.029 | 1.13 | 0.41 |
| rejection | mkt+inplay | 108 | 38.9 | 0.066 | 0.012 | 1.29 | 0.92 |
| divergence | all | 858 | 34.8 | -0.011 | 0.016 | 0.92 | -0.9 |
| divergence | mkt | 296 | 41.2 | 0.03 | 0.22 | 1.25 | 1.49 |
| divergence | inplay | 211 | 32.2 | -0.007 | -0.045 | 0.96 | -0.21 |
| divergence | mkt+inplay | 67 | 34.3 | 0.006 | 0.025 | 1.04 | 0.13 |
| drive | all | 1243 | 50.0 | 0.032 | 0.026 | 1.07 | 0.86 |
| drive | cvd | 789 | 49.7 | 0.023 | 0.022 | 1.04 | 0.47 |
| drive | anti | 454 | 50.4 | 0.05 | 0.033 | 1.11 | 0.82 |
| drive | mkt | 683 | 55.6 | 0.153 | 0.123 | 1.31 | 2.72 |
| drive | inplay | 393 | 47.6 | -0.031 | 0.008 | 0.96 | -0.36 |
| drive | cvd+mkt | 442 | 56.6 | 0.157 | 0.117 | 1.31 | 2.24 |
| drive | cvd+inplay | 264 | 49.2 | 0.028 | 0.029 | 1.04 | 0.26 |
| drive | mkt+inplay | 265 | 47.5 | -0.095 | -0.006 | 0.88 | -0.88 |

Full grids (every target/exit, long/short) are in backtest.json.

Filters: cvd = CVD agrees (rose over the last 3 candles for a long, fell for a short); anti = it disagrees; mkt = SPY on the trade's side of its VWAP; inplay = first-15-min volume >= 1.5x its 20-day average or a gap of 2%+.
