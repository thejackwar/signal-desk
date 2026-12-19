# VWAP + CVD morning setups - S&P 100 backtest (2026-12-19T06:49+00:00)

S&P 100, 2026-05-28 to 2026-12-18. CVD (bid/ask rule) on 14142 of 14498 stock-mornings. Default: 2R target, exit 1200 NY. No costs.

| Setup | Filter | Trades | Win % | Avg % | Avg R | PF | t |
|---|---|---|---|---|---|---|---|
| reclaim | all | 7353 | 47.2 | 0.013 | 0.014 | 1.05 | 1.71 |
| reclaim | cvd | 3987 | 47.5 | 0.017 | 0.025 | 1.07 | 1.55 |
| reclaim | anti | 3186 | 46.2 | 0.002 | -0.011 | 1.01 | 0.22 |
| reclaim | mkt | 3855 | 49.2 | 0.037 | 0.05 | 1.15 | 3.35 |
| reclaim | inplay | 1224 | 52.1 | 0.082 | 0.092 | 1.27 | 3.26 |
| reclaim | cvd+mkt | 2095 | 48.1 | 0.03 | 0.046 | 1.12 | 1.96 |
| reclaim | cvd+inplay | 692 | 51.3 | 0.065 | 0.073 | 1.2 | 1.85 |
| reclaim | mkt+inplay | 720 | 53.6 | 0.098 | 0.119 | 1.33 | 2.96 |
| reclaim | vw | 833 | 46.1 | 0.013 | 0.04 | 1.05 | 0.52 |
| reclaim | mkt+vw | 408 | 50.2 | 0.048 | 0.103 | 1.17 | 1.31 |
| reclaim_cap | all | 7353 | 47.0 | 0.016 | 0.019 | 1.06 | 2.12 |
| reclaim_cap | cvd | 3987 | 47.2 | 0.022 | 0.032 | 1.09 | 2.11 |
| reclaim_cap | anti | 3186 | 46.0 | 0.003 | -0.008 | 1.01 | 0.31 |
| reclaim_cap | mkt | 3855 | 48.8 | 0.039 | 0.057 | 1.17 | 3.77 |
| reclaim_cap | inplay | 1224 | 51.1 | 0.087 | 0.107 | 1.3 | 3.76 |
| reclaim_cap | cvd+mkt | 2095 | 47.6 | 0.033 | 0.053 | 1.14 | 2.26 |
| reclaim_cap | cvd+inplay | 692 | 50.3 | 0.07 | 0.087 | 1.23 | 2.2 |
| reclaim_cap | mkt+inplay | 720 | 52.2 | 0.1 | 0.132 | 1.35 | 3.28 |
| reclaim_cap | vw | 833 | 46.0 | 0.019 | 0.048 | 1.07 | 0.79 |
| reclaim_cap | mkt+vw | 408 | 50.0 | 0.067 | 0.115 | 1.26 | 1.88 |
| rejection | all | 7144 | 38.1 | 0.006 | 0.015 | 1.03 | 1.08 |
| rejection | cvd | 3802 | 39.0 | 0.008 | 0.02 | 1.05 | 1.07 |
| rejection | anti | 3168 | 37.2 | 0.0 | 0.006 | 1.0 | 0.03 |
| rejection | mkt | 3771 | 39.4 | 0.024 | 0.041 | 1.15 | 3.09 |
| rejection | inplay | 1111 | 38.1 | 0.02 | 0.045 | 1.09 | 1.11 |
| rejection | cvd+mkt | 2063 | 40.2 | 0.028 | 0.039 | 1.16 | 2.46 |
| rejection | cvd+inplay | 550 | 39.1 | 0.03 | 0.064 | 1.14 | 1.1 |
| rejection | mkt+inplay | 560 | 39.8 | 0.053 | 0.083 | 1.25 | 1.91 |
| rejection | vw | 6817 | 38.0 | 0.007 | 0.017 | 1.04 | 1.33 |
| rejection | mkt+vw | 3581 | 39.2 | 0.025 | 0.042 | 1.15 | 3.19 |
| divergence | all | 5184 | 34.5 | -0.003 | -0.005 | 0.98 | -0.69 |
| divergence | mkt | 2205 | 35.6 | 0.001 | 0.029 | 1.01 | 0.17 |
| divergence | inplay | 901 | 30.7 | -0.017 | -0.096 | 0.88 | -1.37 |
| divergence | mkt+inplay | 365 | 28.2 | -0.035 | -0.16 | 0.76 | -2.07 |
| drive | all | 7619 | 48.5 | -0.001 | 0.008 | 1.0 | -0.11 |
| drive | cvd | 5127 | 47.8 | -0.02 | -0.009 | 0.96 | -1.24 |
| drive | anti | 2309 | 50.2 | 0.042 | 0.046 | 1.1 | 1.8 |
| drive | mkt | 3785 | 49.2 | 0.013 | 0.023 | 1.03 | 0.64 |
| drive | inplay | 1821 | 47.3 | -0.041 | -0.012 | 0.93 | -1.15 |
| drive | cvd+mkt | 2569 | 49.1 | -0.001 | 0.008 | 1.0 | -0.03 |
| drive | cvd+inplay | 1255 | 46.9 | -0.073 | -0.032 | 0.88 | -1.72 |
| drive | mkt+inplay | 1048 | 48.7 | -0.004 | 0.02 | 0.99 | -0.09 |

Full grids (every target/exit, long/short) are in backtest.json.

Filters: cvd = CVD agrees (rose over the last 3 candles for a long, fell for a short); anti = it disagrees; mkt = SPY on the trade's side of its VWAP; inplay = first-15-min volume >= 1.5x its 20-day average or a gap of 2%+.

## Top 5 a day (highest first-15-min relative volume), 2|1200

| Setup | Filter | Trades | Win % | Avg % | Avg R | PF | t |
|---|---|---|---|---|---|---|---|
| reclaim | all | 715 | 48.7 | 0.009 | 0.021 | 1.03 | 0.29 |
| reclaim | mkt | 594 | 47.0 | -0.025 | -0.01 | 0.92 | -0.78 |
| reclaim | vw | 614 | 46.9 | 0.028 | 0.066 | 1.1 | 0.97 |
| reclaim | mkt+vw | 342 | 52.0 | 0.065 | 0.144 | 1.24 | 1.61 |
| reclaim | cvd+mkt | 569 | 43.9 | -0.063 | -0.068 | 0.81 | -1.94 |
| reclaim_cap | all | 715 | 47.6 | 0.007 | 0.01 | 1.02 | 0.25 |
| reclaim_cap | mkt | 594 | 45.6 | -0.025 | -0.021 | 0.92 | -0.85 |
| reclaim_cap | vw | 614 | 46.7 | 0.033 | 0.073 | 1.13 | 1.2 |
| reclaim_cap | mkt+vw | 342 | 51.8 | 0.082 | 0.155 | 1.32 | 2.11 |
| reclaim_cap | cvd+mkt | 569 | 43.1 | -0.053 | -0.067 | 0.83 | -1.78 |
| rejection | all | 715 | 38.2 | 0.017 | 0.03 | 1.09 | 0.87 |
| rejection | mkt | 591 | 42.0 | 0.06 | 0.113 | 1.35 | 2.65 |
| rejection | vw | 715 | 38.3 | 0.019 | 0.037 | 1.11 | 1.0 |
| rejection | mkt+vw | 588 | 42.0 | 0.066 | 0.124 | 1.39 | 2.91 |
| rejection | cvd+mkt | 562 | 42.2 | 0.049 | 0.09 | 1.27 | 2.0 |
| divergence | all | 715 | 32.6 | -0.007 | -0.05 | 0.95 | -0.54 |
| divergence | mkt | 693 | 33.9 | -0.005 | -0.012 | 0.96 | -0.47 |
| divergence | cvd+mkt | 693 | 33.9 | -0.005 | -0.012 | 0.96 | -0.47 |
| drive | all | 715 | 50.5 | -0.033 | -0.004 | 0.94 | -0.6 |
| drive | mkt | 715 | 51.7 | 0.067 | 0.06 | 1.13 | 1.24 |
| drive | cvd+mkt | 703 | 49.6 | -0.001 | 0.017 | 1.0 | -0.02 |
