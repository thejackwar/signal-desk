# AI scalping - 1-minute VWAP + CVD + volume (2026-05-28 to 2026-11-30)

Basket: 32 AI stocks. Sessions 2026-05-28 to 2026-11-30; in-sample before 2026-09-30, out-of-sample from 2026-09-30. No costs (your setting). **Break-even** = round-trip cost in basis points (fees + spread + slippage) that would wipe out the average trade; liquid AI names usually cost 1-4 bps round trip in spread alone, more on fast moves.

## Default exit (1.5R target, 20 min time stop), every setup x filter

| Setup | Filter | IS trades | IS win % | IS avg % | IS PF | IS t | OOS trades | OOS win % | OOS avg % | OOS PF | OOS t | OOS break-even bps |
|---|---|---|---|---|---|---|---|---|---|---|---|---|
| pullback | all | 3076 | 43.9 | 0.016 | 1.07 | 1.57 | 1429 | 42.5 | -0.019 | 0.92 | -1.37 | -1.9 |
| pullback | mkt | 1831 | 44.5 | 0.02 | 1.09 | 1.56 | 913 | 42.3 | -0.038 | 0.84 | -2.21 | -3.8 |
| pullback | semis | 1842 | 43.5 | 0.017 | 1.07 | 1.26 | 874 | 40.4 | -0.043 | 0.83 | -2.36 | -4.3 |
| pullback | inplay | 1131 | 43.1 | 0.005 | 1.02 | 0.26 | 592 | 41.6 | -0.044 | 0.85 | -1.8 | -4.4 |
| pullback | top3 | 222 | 45.9 | 0.053 | 1.21 | 1.21 | 105 | 44.8 | -0.04 | 0.87 | -0.65 | -4.0 |
| pullback | mkt+inplay | 671 | 43.2 | 0.002 | 1.01 | 0.07 | 377 | 40.8 | -0.082 | 0.73 | -2.73 | -8.2 |
| pullback | mkt+top3 | 136 | 41.9 | 0.006 | 1.02 | 0.11 | 64 | 45.3 | -0.082 | 0.75 | -1.05 | -8.2 |
| pullback | semis+inplay | 702 | 42.6 | 0.008 | 1.03 | 0.34 | 376 | 41.0 | -0.061 | 0.8 | -1.93 | -6.1 |
| orb | all | 342 | 42.1 | -0.004 | 0.99 | -0.11 | 152 | 41.4 | -0.037 | 0.88 | -0.7 | -3.7 |
| orb | mkt | 220 | 43.6 | 0.014 | 1.05 | 0.31 | 119 | 42.9 | -0.009 | 0.97 | -0.16 | -0.9 |
| orb | semis | 226 | 42.9 | 0.024 | 1.08 | 0.53 | 110 | 42.7 | -0.014 | 0.96 | -0.21 | -1.4 |
| orb | inplay | 112 | 37.5 | -0.083 | 0.76 | -1.27 | 62 | 33.9 | -0.086 | 0.77 | -0.94 | -8.6 |
| orb | top3 | 26 | 34.6 | -0.147 | 0.63 | -1.08 | 11 | 27.3 | -0.027 | 0.91 | -0.14 | -2.7 |
| orb | mkt+inplay | 68 | 41.2 | -0.029 | 0.92 | -0.32 | 48 | 37.5 | -0.038 | 0.89 | -0.37 | -3.8 |
| orb | mkt+top3 | 13 | 46.2 | 0.013 | 1.03 | 0.05 | 8 | 37.5 | 0.12 | 1.52 | 0.48 | 12.0 |
| orb | semis+inplay | 80 | 41.2 | -0.031 | 0.91 | -0.37 | 47 | 38.3 | -0.042 | 0.88 | -0.38 | -4.2 |
| absorption | all | 339 | 44.2 | 0.029 | 1.12 | 0.88 | 186 | 37.6 | -0.039 | 0.86 | -0.87 | -3.9 |
| absorption | mkt | 93 | 49.5 | 0.078 | 1.38 | 1.38 | 49 | 38.8 | -0.052 | 0.81 | -0.63 | -5.2 |
| absorption | semis | 87 | 50.6 | 0.109 | 1.57 | 1.81 | 38 | 36.8 | -0.107 | 0.64 | -1.2 | -10.7 |
| absorption | inplay | 134 | 45.5 | 0.065 | 1.25 | 1.16 | 94 | 35.1 | -0.064 | 0.81 | -0.9 | -6.4 |
| absorption | top3 | 32 | 53.1 | 0.06 | 1.19 | 0.45 | 13 | 15.4 | -0.27 | 0.35 | -1.6 | -27.0 |
| absorption | mkt+inplay | 37 | 45.9 | 0.072 | 1.31 | 0.73 | 20 | 25.0 | -0.182 | 0.53 | -1.21 | -18.2 |
| absorption | mkt+top3 | 8 | 62.5 | 0.073 | 1.38 | 0.4 | 5 | 0.0 | -0.603 | 0.0 | -4.7 | -60.3 |
| absorption | semis+inplay | 33 | 45.5 | 0.077 | 1.34 | 0.74 | 14 | 21.4 | -0.218 | 0.44 | -1.32 | -21.8 |

## Best in-sample setting per setup, and what it did afterwards

| Setup | Cell (side / filter / target R / time stop) | IS trades | IS avg % | IS t | OOS trades | OOS win % | OOS avg % | OOS PF | OOS t | OOS break-even bps |
|---|---|---|---|---|---|---|---|---|---|---|
| pullback | short|mkt|2|20 | 820 | 0.057 | 2.55 | 426 | 41.8 | -0.033 | 0.87 | -1.18 | -3.3 |
| orb | short|mkt|2|45 | 118 | 0.098 | 1.3 | 66 | 37.9 | 0.035 | 1.11 | 0.38 | 3.5 |
| absorption | short|all|1|10 | 162 | 0.134 | 3.83 | 72 | 47.2 | 0.009 | 1.05 | 0.19 | 0.9 |

## Per stock (all sessions, every setup, 1.5|20)

| Stock | Trades | Win % | Avg % | t |
|---|---|---|---|---|
| GLW | 162 | 47.5 | 0.066 | 1.3 |
| VST | 194 | 49.5 | 0.065 | 1.84 |
| TSLA | 223 | 50.2 | 0.063 | 2.08 |
| STX | 140 | 45.0 | 0.054 | 0.87 |
| CRWD | 149 | 45.0 | 0.042 | 0.87 |
| MRVL | 163 | 44.2 | 0.032 | 0.57 |
| META | 186 | 49.5 | 0.031 | 1.04 |
| SMCI | 134 | 41.0 | 0.03 | 0.5 |
| ORCL | 181 | 46.4 | 0.027 | 0.69 |
| LRCX | 168 | 42.9 | 0.026 | 0.55 |
| MSFT | 194 | 44.3 | 0.012 | 0.55 |
| SNDK | 164 | 42.7 | 0.011 | 0.19 |
| AMAT | 157 | 43.3 | 0.009 | 0.21 |
| AMD | 180 | 43.3 | 0.008 | 0.19 |
| HPE | 125 | 44.8 | 0.006 | 0.1 |
| VRT | 185 | 43.2 | 0.0 | 0.01 |
| APP | 173 | 42.8 | -0.001 | -0.02 |
| AMZN | 211 | 47.4 | -0.004 | -0.17 |
| AVGO | 188 | 42.0 | -0.006 | -0.18 |
| QCOM | 212 | 41.0 | -0.008 | -0.2 |
| ANET | 192 | 39.6 | -0.011 | -0.29 |
| GOOGL | 208 | 40.4 | -0.018 | -0.84 |
| CEG | 216 | 40.3 | -0.02 | -0.64 |
| DELL | 139 | 39.6 | -0.022 | -0.42 |
| NVDA | 203 | 43.8 | -0.022 | -0.83 |
| NOW | 163 | 42.3 | -0.032 | -0.76 |
| INTC | 165 | 38.2 | -0.035 | -0.66 |
| COHR | 104 | 39.4 | -0.036 | -0.47 |
| PLTR | 168 | 42.3 | -0.042 | -1.08 |
| WDC | 137 | 36.5 | -0.042 | -0.69 |
| MU | 196 | 41.3 | -0.042 | -0.99 |
| KLAC | 144 | 35.4 | -0.072 | -1.53 |

Filters: mkt = QQQ on the trade's side of its VWAP; semis = same for SMH; inplay = first-5-minute volume >= 1.5x its 20-session average or a 2%+ gap; top3 = one of the day's 3 basket stocks with the highest first-5-minute relative volume.
Full grid (every side, filter, target, time stop) in backtest.json; every trade in trades.json.gz.
