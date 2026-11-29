# VWAP + CVD morning setups - S&P 500 backtest (2026-11-29T19:28+00:00)

S&P 500, 2026-10-28 to 2026-11-27. CVD (bid/ask rule) on 10964 of 10964 stock-mornings. Default: 2R target, exit 1200 NY. No costs.

| Setup | Filter | Trades | Win % | Avg % | Avg R | PF | t |
|---|---|---|---|---|---|---|---|
| reclaim | all | 5739 | 49.3 | 0.016 | 0.041 | 1.06 | 1.57 |
| reclaim | cvd | 3264 | 49.3 | 0.009 | 0.033 | 1.03 | 0.67 |
| reclaim | anti | 2475 | 49.3 | 0.025 | 0.051 | 1.09 | 1.64 |
| reclaim | mkt | 3133 | 56.8 | 0.112 | 0.186 | 1.45 | 7.93 |
| reclaim | inplay | 1380 | 54.7 | 0.126 | 0.161 | 1.35 | 4.28 |
| reclaim | cvd+mkt | 1746 | 56.8 | 0.108 | 0.18 | 1.42 | 5.54 |
| reclaim | cvd+inplay | 807 | 53.8 | 0.093 | 0.136 | 1.24 | 2.35 |
| reclaim | mkt+inplay | 851 | 59.5 | 0.196 | 0.241 | 1.63 | 5.57 |
| rejection | all | 5251 | 36.8 | 0.015 | 0.003 | 1.08 | 1.95 |
| rejection | cvd | 2674 | 37.9 | 0.037 | 0.02 | 1.19 | 3.2 |
| rejection | anti | 2577 | 35.7 | -0.007 | -0.015 | 0.97 | -0.68 |
| rejection | mkt | 2742 | 42.0 | 0.072 | 0.14 | 1.38 | 6.24 |
| rejection | inplay | 1184 | 35.6 | 0.035 | -0.02 | 1.13 | 1.5 |
| rejection | cvd+mkt | 1404 | 44.2 | 0.104 | 0.172 | 1.59 | 6.34 |
| rejection | cvd+inplay | 556 | 38.7 | 0.098 | 0.036 | 1.39 | 2.68 |
| rejection | mkt+inplay | 586 | 39.6 | 0.076 | 0.081 | 1.27 | 2.16 |
| divergence | all | 4245 | 35.2 | -0.004 | 0.012 | 0.97 | -0.7 |
| divergence | mkt | 1565 | 39.9 | 0.026 | 0.154 | 1.17 | 2.37 |
| divergence | inplay | 1211 | 31.7 | -0.026 | -0.072 | 0.86 | -1.83 |
| divergence | mkt+inplay | 398 | 35.7 | -0.019 | 0.049 | 0.91 | -0.68 |
| drive | all | 6288 | 46.8 | 0.021 | -0.02 | 1.04 | 1.07 |
| drive | cvd | 3849 | 47.0 | 0.018 | -0.015 | 1.03 | 0.69 |
| drive | anti | 2439 | 46.5 | 0.027 | -0.026 | 1.05 | 0.86 |
| drive | mkt | 3337 | 51.5 | 0.146 | 0.07 | 1.24 | 4.72 |
| drive | inplay | 2135 | 46.0 | 0.017 | -0.012 | 1.02 | 0.38 |
| drive | cvd+mkt | 2087 | 51.2 | 0.121 | 0.06 | 1.19 | 3.11 |
| drive | cvd+inplay | 1344 | 46.2 | -0.002 | -0.013 | 1.0 | -0.03 |
| drive | mkt+inplay | 1419 | 47.5 | 0.014 | 0.005 | 1.02 | 0.24 |

Full grids (every target/exit, long/short) are in backtest.json.

Filters: cvd = CVD agrees (rose over the last 3 candles for a long, fell for a short); anti = it disagrees; mkt = SPY on the trade's side of its VWAP; inplay = first-15-min volume >= 1.5x its 20-day average or a gap of 2%+.
