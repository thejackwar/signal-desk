# VWAP + CVD morning setups - S&P 500 backtest (2026-12-12T06:45+00:00)

S&P 500, 2026-05-28 to 2026-12-11. CVD (bid/ask rule) on 68728 of 68728 stock-mornings. Default: 2R target, exit 1200 NY. No costs.

| Setup | Filter | Trades | Win % | Avg % | Avg R | PF | t |
|---|---|---|---|---|---|---|---|
| reclaim | all | 36080 | 47.0 | 0.016 | 0.006 | 1.06 | 4.03 |
| reclaim | cvd | 20361 | 47.3 | 0.017 | 0.009 | 1.06 | 3.16 |
| reclaim | anti | 15719 | 46.5 | 0.015 | 0.002 | 1.05 | 2.51 |
| reclaim | mkt | 18550 | 49.2 | 0.042 | 0.046 | 1.16 | 7.48 |
| reclaim | inplay | 6635 | 49.2 | 0.065 | 0.054 | 1.18 | 5.16 |
| reclaim | cvd+mkt | 10550 | 49.3 | 0.044 | 0.047 | 1.16 | 5.8 |
| reclaim | cvd+inplay | 3831 | 49.4 | 0.053 | 0.047 | 1.15 | 3.15 |
| reclaim | mkt+inplay | 3666 | 51.8 | 0.091 | 0.085 | 1.27 | 5.4 |
| reclaim | vw | 4475 | 46.7 | 0.019 | 0.018 | 1.07 | 1.65 |
| reclaim | mkt+vw | 2264 | 49.1 | 0.04 | 0.064 | 1.14 | 2.41 |
| reclaim_cap | all | 36080 | 46.3 | 0.014 | 0.009 | 1.05 | 3.92 |
| reclaim_cap | cvd | 20361 | 46.6 | 0.016 | 0.012 | 1.06 | 3.25 |
| reclaim_cap | anti | 15719 | 46.0 | 0.012 | 0.006 | 1.05 | 2.23 |
| reclaim_cap | mkt | 18550 | 48.4 | 0.04 | 0.051 | 1.16 | 7.82 |
| reclaim_cap | inplay | 6635 | 47.4 | 0.064 | 0.068 | 1.2 | 5.9 |
| reclaim_cap | cvd+mkt | 10550 | 48.3 | 0.042 | 0.052 | 1.16 | 6.09 |
| reclaim_cap | cvd+inplay | 3831 | 47.3 | 0.056 | 0.058 | 1.17 | 3.91 |
| reclaim_cap | mkt+inplay | 3666 | 49.4 | 0.09 | 0.106 | 1.28 | 6.06 |
| reclaim_cap | vw | 4475 | 46.0 | 0.017 | 0.019 | 1.06 | 1.61 |
| reclaim_cap | mkt+vw | 2264 | 48.3 | 0.048 | 0.065 | 1.17 | 3.07 |
| rejection | all | 33703 | 38.7 | 0.007 | 0.036 | 1.04 | 2.59 |
| rejection | cvd | 17940 | 39.3 | 0.011 | 0.04 | 1.06 | 2.88 |
| rejection | anti | 15763 | 38.1 | 0.002 | 0.031 | 1.01 | 0.61 |
| rejection | mkt | 17753 | 40.0 | 0.023 | 0.064 | 1.12 | 5.86 |
| rejection | inplay | 5957 | 36.9 | -0.007 | 0.002 | 0.97 | -0.85 |
| rejection | cvd+mkt | 9584 | 40.5 | 0.026 | 0.062 | 1.13 | 4.65 |
| rejection | cvd+inplay | 3038 | 38.2 | 0.009 | 0.02 | 1.04 | 0.72 |
| rejection | mkt+inplay | 3057 | 38.4 | 0.01 | 0.035 | 1.04 | 0.81 |
| rejection | vw | 31969 | 38.5 | 0.007 | 0.036 | 1.04 | 2.58 |
| rejection | mkt+vw | 16844 | 39.8 | 0.022 | 0.065 | 1.12 | 5.74 |
| divergence | all | 25573 | 35.3 | -0.001 | 0.006 | 0.99 | -0.55 |
| divergence | mkt | 10678 | 36.5 | 0.007 | 0.041 | 1.05 | 1.85 |
| divergence | inplay | 5028 | 33.3 | -0.01 | -0.036 | 0.94 | -1.5 |
| divergence | mkt+inplay | 1994 | 33.8 | -0.009 | -0.024 | 0.95 | -0.88 |
| drive | all | 37820 | 46.8 | -0.013 | -0.014 | 0.97 | -1.88 |
| drive | cvd | 24670 | 46.7 | -0.02 | -0.017 | 0.96 | -2.3 |
| drive | anti | 13150 | 46.9 | 0.0 | -0.009 | 1.0 | 0.02 |
| drive | mkt | 18935 | 46.1 | -0.045 | -0.028 | 0.92 | -4.2 |
| drive | inplay | 9680 | 46.5 | -0.026 | -0.015 | 0.96 | -1.42 |
| drive | cvd+mkt | 12380 | 46.2 | -0.05 | -0.03 | 0.91 | -3.74 |
| drive | cvd+inplay | 6299 | 45.8 | -0.05 | -0.024 | 0.93 | -2.17 |
| drive | mkt+inplay | 5522 | 45.7 | -0.081 | -0.031 | 0.89 | -3.18 |

Full grids (every target/exit, long/short) are in backtest.json.

Filters: cvd = CVD agrees (rose over the last 3 candles for a long, fell for a short); anti = it disagrees; mkt = SPY on the trade's side of its VWAP; inplay = first-15-min volume >= 1.5x its 20-day average or a gap of 2%+.

## Top 5 a day (highest first-15-min relative volume), 2|1200

| Setup | Filter | Trades | Win % | Avg % | Avg R | PF | t |
|---|---|---|---|---|---|---|---|
| reclaim | all | 690 | 45.1 | 0.041 | 0.017 | 1.1 | 0.93 |
| reclaim | mkt | 586 | 47.3 | 0.059 | 0.028 | 1.16 | 1.34 |
| reclaim | vw | 690 | 49.1 | 0.042 | 0.056 | 1.13 | 1.24 |
| reclaim | mkt+vw | 527 | 48.0 | -0.006 | 0.02 | 0.98 | -0.17 |
| reclaim | cvd+mkt | 585 | 46.7 | -0.015 | -0.016 | 0.96 | -0.34 |
| reclaim_cap | all | 690 | 42.9 | 0.026 | 0.022 | 1.07 | 0.71 |
| reclaim_cap | mkt | 586 | 44.2 | 0.013 | 0.015 | 1.04 | 0.35 |
| reclaim_cap | vw | 690 | 48.1 | 0.043 | 0.063 | 1.14 | 1.41 |
| reclaim_cap | mkt+vw | 527 | 46.9 | 0.009 | 0.027 | 1.03 | 0.27 |
| reclaim_cap | cvd+mkt | 585 | 44.4 | -0.014 | -0.02 | 0.96 | -0.4 |
| rejection | all | 690 | 34.8 | -0.051 | -0.067 | 0.82 | -1.95 |
| rejection | mkt | 610 | 35.7 | -0.041 | -0.047 | 0.85 | -1.52 |
| rejection | vw | 690 | 34.2 | -0.043 | -0.067 | 0.84 | -1.68 |
| rejection | mkt+vw | 609 | 36.5 | -0.023 | -0.017 | 0.91 | -0.89 |
| rejection | cvd+mkt | 601 | 34.4 | -0.038 | -0.075 | 0.85 | -1.43 |
| divergence | all | 690 | 34.2 | -0.004 | -0.019 | 0.97 | -0.24 |
| divergence | mkt | 690 | 36.7 | 0.021 | 0.056 | 1.13 | 1.1 |
| divergence | cvd+mkt | 690 | 36.7 | 0.021 | 0.056 | 1.13 | 1.1 |
| drive | all | 690 | 47.1 | -0.075 | -0.014 | 0.91 | -0.88 |
| drive | mkt | 690 | 47.2 | -0.099 | -0.032 | 0.88 | -1.22 |
| drive | cvd+mkt | 690 | 47.5 | -0.042 | -0.015 | 0.94 | -0.55 |
