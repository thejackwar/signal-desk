# VWAP + CVD morning setups - S&P 500 backtest (2026-12-05T06:18+00:00)

S&P 500, 2026-05-28 to 2026-12-04. CVD (bid/ask rule) on 66247 of 66247 stock-mornings. Default: 2R target, exit 1200 NY. No costs.

| Setup | Filter | Trades | Win % | Avg % | Avg R | PF | t |
|---|---|---|---|---|---|---|---|
| reclaim | all | 34948 | 47.1 | 0.017 | 0.009 | 1.06 | 4.33 |
| reclaim | cvd | 19721 | 47.4 | 0.018 | 0.012 | 1.07 | 3.4 |
| reclaim | anti | 15227 | 46.6 | 0.016 | 0.007 | 1.06 | 2.68 |
| reclaim | mkt | 18245 | 49.1 | 0.041 | 0.046 | 1.15 | 7.24 |
| reclaim | inplay | 6472 | 49.3 | 0.065 | 0.057 | 1.19 | 5.14 |
| reclaim | cvd+mkt | 10376 | 49.2 | 0.043 | 0.047 | 1.16 | 5.6 |
| reclaim | cvd+inplay | 3742 | 49.4 | 0.054 | 0.048 | 1.15 | 3.15 |
| reclaim | mkt+inplay | 3627 | 51.6 | 0.089 | 0.083 | 1.26 | 5.21 |
| reclaim | vw | 4315 | 46.5 | 0.013 | 0.017 | 1.05 | 1.15 |
| reclaim | mkt+vw | 2218 | 49.1 | 0.04 | 0.065 | 1.14 | 2.39 |
| reclaim_cap | all | 34948 | 46.5 | 0.016 | 0.013 | 1.06 | 4.35 |
| reclaim_cap | cvd | 19721 | 46.7 | 0.018 | 0.014 | 1.07 | 3.54 |
| reclaim_cap | anti | 15227 | 46.2 | 0.014 | 0.01 | 1.05 | 2.56 |
| reclaim_cap | mkt | 18245 | 48.3 | 0.04 | 0.051 | 1.16 | 7.65 |
| reclaim_cap | inplay | 6472 | 47.4 | 0.065 | 0.071 | 1.2 | 5.93 |
| reclaim_cap | cvd+mkt | 10376 | 48.3 | 0.042 | 0.052 | 1.16 | 5.93 |
| reclaim_cap | cvd+inplay | 3742 | 47.2 | 0.057 | 0.059 | 1.17 | 3.9 |
| reclaim_cap | mkt+inplay | 3627 | 49.2 | 0.088 | 0.103 | 1.27 | 5.85 |
| reclaim_cap | vw | 4315 | 45.9 | 0.013 | 0.016 | 1.05 | 1.21 |
| reclaim_cap | mkt+vw | 2218 | 48.3 | 0.047 | 0.066 | 1.17 | 3.02 |
| rejection | all | 32444 | 38.5 | 0.004 | 0.029 | 1.02 | 1.53 |
| rejection | cvd | 17263 | 39.0 | 0.008 | 0.031 | 1.04 | 1.93 |
| rejection | anti | 15181 | 37.9 | 0.0 | 0.026 | 1.0 | 0.09 |
| rejection | mkt | 16759 | 39.6 | 0.019 | 0.055 | 1.1 | 4.67 |
| rejection | inplay | 5792 | 36.9 | -0.008 | 0.0 | 0.97 | -0.89 |
| rejection | cvd+mkt | 9043 | 40.0 | 0.02 | 0.051 | 1.1 | 3.57 |
| rejection | cvd+inplay | 2946 | 37.9 | 0.006 | 0.013 | 1.02 | 0.47 |
| rejection | mkt+inplay | 2933 | 38.2 | 0.009 | 0.03 | 1.03 | 0.69 |
| rejection | vw | 30787 | 38.2 | 0.004 | 0.029 | 1.02 | 1.51 |
| rejection | mkt+vw | 15901 | 39.4 | 0.018 | 0.055 | 1.1 | 4.52 |
| divergence | all | 24637 | 35.5 | -0.001 | 0.01 | 1.0 | -0.25 |
| divergence | mkt | 10414 | 36.4 | 0.006 | 0.04 | 1.04 | 1.68 |
| divergence | inplay | 4911 | 33.1 | -0.012 | -0.039 | 0.93 | -1.91 |
| divergence | mkt+inplay | 1966 | 33.4 | -0.015 | -0.034 | 0.91 | -1.46 |
| drive | all | 36498 | 46.9 | -0.009 | -0.013 | 0.98 | -1.31 |
| drive | cvd | 23807 | 46.9 | -0.016 | -0.015 | 0.97 | -1.77 |
| drive | anti | 12691 | 46.9 | 0.003 | -0.009 | 1.01 | 0.25 |
| drive | mkt | 18161 | 46.8 | -0.026 | -0.017 | 0.95 | -2.38 |
| drive | inplay | 9434 | 46.7 | -0.02 | -0.011 | 0.97 | -1.09 |
| drive | cvd+mkt | 11883 | 46.9 | -0.032 | -0.02 | 0.95 | -2.31 |
| drive | cvd+inplay | 6152 | 46.1 | -0.043 | -0.021 | 0.94 | -1.85 |
| drive | mkt+inplay | 5353 | 46.3 | -0.062 | -0.02 | 0.92 | -2.38 |

Full grids (every target/exit, long/short) are in backtest.json.

Filters: cvd = CVD agrees (rose over the last 3 candles for a long, fell for a short); anti = it disagrees; mkt = SPY on the trade's side of its VWAP; inplay = first-15-min volume >= 1.5x its 20-day average or a gap of 2%+.

## Top 5 a day (highest first-15-min relative volume), 2|1200

| Setup | Filter | Trades | Win % | Avg % | Avg R | PF | t |
|---|---|---|---|---|---|---|---|
| reclaim | all | 665 | 45.0 | 0.027 | 0.011 | 1.07 | 0.6 |
| reclaim | mkt | 571 | 47.3 | 0.056 | 0.03 | 1.16 | 1.25 |
| reclaim | vw | 665 | 48.7 | 0.039 | 0.053 | 1.12 | 1.11 |
| reclaim | mkt+vw | 514 | 48.4 | -0.001 | 0.029 | 1.0 | -0.03 |
| reclaim | cvd+mkt | 570 | 46.8 | -0.011 | -0.011 | 0.97 | -0.26 |
| reclaim_cap | all | 665 | 42.7 | 0.018 | 0.016 | 1.05 | 0.5 |
| reclaim_cap | mkt | 571 | 44.1 | 0.01 | 0.015 | 1.03 | 0.26 |
| reclaim_cap | vw | 665 | 47.8 | 0.043 | 0.062 | 1.14 | 1.38 |
| reclaim_cap | mkt+vw | 514 | 47.3 | 0.015 | 0.037 | 1.05 | 0.43 |
| reclaim_cap | cvd+mkt | 570 | 44.6 | -0.01 | -0.014 | 0.97 | -0.28 |
| rejection | all | 665 | 34.3 | -0.056 | -0.081 | 0.81 | -2.08 |
| rejection | mkt | 585 | 35.4 | -0.046 | -0.058 | 0.83 | -1.68 |
| rejection | vw | 665 | 34.0 | -0.046 | -0.076 | 0.83 | -1.76 |
| rejection | mkt+vw | 584 | 36.3 | -0.027 | -0.022 | 0.89 | -1.02 |
| rejection | cvd+mkt | 576 | 34.0 | -0.043 | -0.09 | 0.83 | -1.59 |
| divergence | all | 665 | 34.3 | -0.008 | -0.016 | 0.95 | -0.44 |
| divergence | mkt | 665 | 36.4 | 0.016 | 0.049 | 1.1 | 0.84 |
| divergence | cvd+mkt | 665 | 36.4 | 0.016 | 0.049 | 1.1 | 0.84 |
| drive | all | 665 | 47.4 | -0.074 | -0.016 | 0.91 | -0.85 |
| drive | mkt | 665 | 47.7 | -0.088 | -0.028 | 0.89 | -1.06 |
| drive | cvd+mkt | 665 | 48.0 | -0.038 | -0.012 | 0.95 | -0.49 |
