# VWAP + CVD morning setups - S&P 500 backtest (2026-12-19T07:20+00:00)

S&P 500, 2026-05-28 to 2026-12-18. CVD (bid/ask rule) on 69883 of 71205 stock-mornings. Default: 2R target, exit 1200 NY. No costs.

| Setup | Filter | Trades | Win % | Avg % | Avg R | PF | t |
|---|---|---|---|---|---|---|---|
| reclaim | all | 37273 | 47.2 | 0.019 | 0.012 | 1.07 | 4.83 |
| reclaim | cvd | 20654 | 47.4 | 0.018 | 0.011 | 1.07 | 3.4 |
| reclaim | anti | 15980 | 46.7 | 0.017 | 0.007 | 1.07 | 3.02 |
| reclaim | mkt | 19307 | 49.8 | 0.049 | 0.059 | 1.19 | 8.93 |
| reclaim | inplay | 7001 | 50.2 | 0.077 | 0.075 | 1.22 | 6.34 |
| reclaim | cvd+mkt | 10735 | 49.5 | 0.048 | 0.054 | 1.18 | 6.31 |
| reclaim | cvd+inplay | 3934 | 50.1 | 0.062 | 0.061 | 1.17 | 3.71 |
| reclaim | mkt+inplay | 3960 | 53.3 | 0.11 | 0.117 | 1.33 | 6.77 |
| reclaim | vw | 4612 | 46.9 | 0.023 | 0.027 | 1.08 | 2.04 |
| reclaim | mkt+vw | 2360 | 49.7 | 0.048 | 0.08 | 1.17 | 2.99 |
| reclaim_cap | all | 37273 | 46.6 | 0.017 | 0.015 | 1.06 | 4.8 |
| reclaim_cap | cvd | 20654 | 46.7 | 0.017 | 0.014 | 1.06 | 3.5 |
| reclaim_cap | anti | 15980 | 46.2 | 0.015 | 0.011 | 1.06 | 2.81 |
| reclaim_cap | mkt | 19307 | 49.0 | 0.048 | 0.064 | 1.19 | 9.43 |
| reclaim_cap | inplay | 7001 | 48.4 | 0.076 | 0.088 | 1.24 | 7.18 |
| reclaim_cap | cvd+mkt | 10735 | 48.6 | 0.046 | 0.058 | 1.18 | 6.64 |
| reclaim_cap | cvd+inplay | 3934 | 47.9 | 0.064 | 0.072 | 1.19 | 4.51 |
| reclaim_cap | mkt+inplay | 3960 | 51.0 | 0.108 | 0.137 | 1.35 | 7.59 |
| reclaim_cap | vw | 4612 | 46.3 | 0.022 | 0.028 | 1.08 | 2.09 |
| reclaim_cap | mkt+vw | 2360 | 48.9 | 0.057 | 0.082 | 1.21 | 3.74 |
| rejection | all | 34785 | 38.7 | 0.007 | 0.035 | 1.04 | 2.73 |
| rejection | cvd | 18196 | 39.2 | 0.011 | 0.038 | 1.06 | 2.86 |
| rejection | anti | 15981 | 38.0 | 0.002 | 0.03 | 1.01 | 0.47 |
| rejection | mkt | 18299 | 40.2 | 0.025 | 0.071 | 1.14 | 6.57 |
| rejection | inplay | 6241 | 36.5 | -0.01 | -0.011 | 0.96 | -1.23 |
| rejection | cvd+mkt | 9698 | 40.6 | 0.027 | 0.066 | 1.14 | 4.93 |
| rejection | cvd+inplay | 3102 | 37.7 | 0.005 | 0.005 | 1.02 | 0.39 |
| rejection | mkt+inplay | 3151 | 38.5 | 0.012 | 0.038 | 1.05 | 1.01 |
| rejection | vw | 32990 | 38.4 | 0.007 | 0.035 | 1.04 | 2.7 |
| rejection | mkt+vw | 17364 | 40.0 | 0.025 | 0.073 | 1.14 | 6.49 |
| divergence | all | 26039 | 35.2 | -0.002 | 0.002 | 0.99 | -0.93 |
| divergence | mkt | 10803 | 36.6 | 0.007 | 0.044 | 1.05 | 1.87 |
| divergence | inplay | 5214 | 32.9 | -0.012 | -0.049 | 0.93 | -1.96 |
| divergence | mkt+inplay | 2027 | 34.0 | -0.009 | -0.016 | 0.95 | -0.86 |
| drive | all | 39115 | 46.9 | -0.011 | -0.01 | 0.98 | -1.57 |
| drive | cvd | 25020 | 46.8 | -0.019 | -0.015 | 0.96 | -2.13 |
| drive | anti | 13383 | 47.0 | 0.002 | -0.007 | 1.0 | 0.18 |
| drive | mkt | 19667 | 46.6 | -0.035 | -0.017 | 0.94 | -3.32 |
| drive | inplay | 10159 | 46.8 | -0.018 | -0.007 | 0.97 | -1.01 |
| drive | cvd+mkt | 12575 | 46.4 | -0.046 | -0.026 | 0.92 | -3.44 |
| drive | cvd+inplay | 6421 | 45.9 | -0.047 | -0.022 | 0.93 | -2.07 |
| drive | mkt+inplay | 5831 | 46.9 | -0.05 | -0.007 | 0.93 | -2.02 |

Full grids (every target/exit, long/short) are in backtest.json.

Filters: cvd = CVD agrees (rose over the last 3 candles for a long, fell for a short); anti = it disagrees; mkt = SPY on the trade's side of its VWAP; inplay = first-15-min volume >= 1.5x its 20-day average or a gap of 2%+.

## Top 5 a day (highest first-15-min relative volume), 2|1200

| Setup | Filter | Trades | Win % | Avg % | Avg R | PF | t |
|---|---|---|---|---|---|---|---|
| reclaim | all | 715 | 45.6 | 0.045 | 0.02 | 1.11 | 1.03 |
| reclaim | mkt | 606 | 48.2 | 0.064 | 0.04 | 1.18 | 1.48 |
| reclaim | vw | 715 | 49.4 | 0.048 | 0.067 | 1.16 | 1.46 |
| reclaim | mkt+vw | 547 | 48.8 | 0.007 | 0.039 | 1.02 | 0.19 |
| reclaim | cvd+mkt | 605 | 47.1 | -0.012 | -0.009 | 0.97 | -0.3 |
| reclaim_cap | all | 715 | 43.4 | 0.028 | 0.025 | 1.08 | 0.8 |
| reclaim_cap | mkt | 606 | 45.2 | 0.02 | 0.026 | 1.06 | 0.57 |
| reclaim_cap | vw | 715 | 48.4 | 0.05 | 0.074 | 1.17 | 1.66 |
| reclaim_cap | mkt+vw | 547 | 47.7 | 0.021 | 0.047 | 1.07 | 0.64 |
| reclaim_cap | cvd+mkt | 605 | 45.0 | -0.011 | -0.014 | 0.97 | -0.34 |
| rejection | all | 715 | 34.5 | -0.054 | -0.073 | 0.81 | -2.1 |
| rejection | mkt | 625 | 36.2 | -0.036 | -0.034 | 0.86 | -1.36 |
| rejection | vw | 715 | 34.0 | -0.046 | -0.073 | 0.83 | -1.83 |
| rejection | mkt+vw | 624 | 36.9 | -0.018 | -0.004 | 0.93 | -0.72 |
| rejection | cvd+mkt | 616 | 34.4 | -0.038 | -0.074 | 0.85 | -1.44 |
| divergence | all | 715 | 33.4 | -0.008 | -0.04 | 0.95 | -0.45 |
| divergence | mkt | 715 | 36.9 | 0.021 | 0.067 | 1.13 | 1.15 |
| divergence | cvd+mkt | 715 | 36.9 | 0.021 | 0.067 | 1.13 | 1.15 |
| drive | all | 715 | 46.7 | -0.082 | -0.019 | 0.91 | -0.98 |
| drive | mkt | 715 | 47.8 | -0.075 | -0.02 | 0.91 | -0.94 |
| drive | cvd+mkt | 715 | 48.1 | -0.021 | -0.001 | 0.97 | -0.28 |
