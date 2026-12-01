# AI scalping - 1-minute VWAP + CVD + volume (2026-05-28 to 2026-11-27)

**Rule:** $2,000 account x 5 leverage = $10,000 a trade. WIN as soon as the trade is +$50 (price 0.50% your way) at any moment; LOSS as soon as it is -$100 (1.00% against). Stop first if one minute touches both. Neither by 15:55 = closed at the market ("open" column). No costs (your setting).

**Break-even win rate: 66.7%.** Winning $50 and losing $100 means you need to win 67 trades in 100 just to stay flat.

Basket: 32 AI stocks, sessions 2026-05-28 to 2026-11-27. In-sample before 2026-09-29, out-of-sample (unseen) from 2026-09-29.

## Every setup x filter (both sides)

| Setup | Filter | Trades | Win % | Loss % | Open % | Avg $ | Total $ | IS win % | IS avg $ | OOS trades | OOS win % | OOS avg $ | OOS total $ |
|---|---|---|---|---|---|---|---|---|---|---|---|---|---|
| pullback | all | 4856 | 65.4 | 34.6 | 3.3 | -0.64 | -3,123 | 65.7 | -0.04 | 1599 | 64.7 | -1.88 | -3,007 |
| pullback | mkt | 3004 | 65.1 | 34.9 | 3.0 | -1.22 | -3,657 | 65.2 | -1.05 | 1035 | 64.9 | -1.55 | -1,599 |
| pullback | semis | 2989 | 64.5 | 35.5 | 2.9 | -2.25 | -6,726 | 65.0 | -1.42 | 1004 | 63.4 | -3.88 | -3,900 |
| pullback | inplay | 1927 | 63.8 | 36.2 | 1.3 | -3.7 | -7,133 | 64.2 | -2.88 | 690 | 63.0 | -5.18 | -3,575 |
| pullback | top3 | 379 | 66.8 | 33.2 | 0.8 | 0.68 | 256 | 66.0 | -0.17 | 129 | 68.2 | 2.33 | 300 |
| pullback | mkt+inplay | 1200 | 63.0 | 37.0 | 1.4 | -4.62 | -5,544 | 63.6 | -3.47 | 449 | 61.9 | -6.54 | -2,936 |
| pullback | mkt+top3 | 238 | 65.5 | 34.5 | 0.8 | -1.01 | -240 | 63.8 | -3.37 | 78 | 69.2 | 3.85 | 300 |
| pullback | semis+inplay | 1240 | 63.7 | 36.3 | 1.0 | -3.9 | -4,833 | 64.3 | -2.95 | 456 | 62.7 | -5.52 | -2,518 |
| pullback (long) | all | 2384 | 65.0 | 35.0 | 3.3 | -1.27 | -3,024 | 65.7 | -0.25 | 765 | 63.4 | -3.42 | -2,613 |
| pullback (long) | mkt | 1612 | 63.8 | 36.2 | 3.2 | -3.08 | -4,972 | 63.7 | -3.35 | 539 | 63.8 | -2.56 | -1,379 |
| pullback (short) | all | 2472 | 65.7 | 34.3 | 3.3 | -0.04 | -99 | 65.7 | 0.18 | 834 | 65.8 | -0.47 | -394 |
| pullback (short) | mkt | 1392 | 66.6 | 33.4 | 2.8 | 0.94 | 1,315 | 66.9 | 1.71 | 496 | 66.1 | -0.44 | -220 |
| orb | all | 606 | 67.3 | 32.7 | 1.8 | 1.64 | 995 | 68.4 | 3.26 | 182 | 64.8 | -2.12 | -386 |
| orb | mkt | 430 | 67.2 | 32.8 | 2.1 | 1.43 | 617 | 69.6 | 5.1 | 144 | 62.5 | -5.84 | -841 |
| orb | semis | 427 | 67.2 | 32.8 | 1.6 | 1.25 | 536 | 68.6 | 3.46 | 134 | 64.2 | -3.56 | -477 |
| orb | inplay | 235 | 65.1 | 34.9 | 0.4 | -2.45 | -575 | 64.7 | -3.17 | 85 | 65.9 | -1.17 | -100 |
| orb | top3 | 48 | 64.6 | 35.4 | 0.0 | -3.12 | -150 | 59.4 | -10.94 | 16 | 75.0 | 12.5 | 200 |
| orb | mkt+inplay | 166 | 65.7 | 34.3 | 0.6 | -1.66 | -275 | 68.0 | 1.75 | 66 | 62.1 | -6.81 | -450 |
| orb | mkt+top3 | 31 | 64.5 | 35.5 | 0.0 | -3.23 | -100 | 61.1 | -8.33 | 13 | 69.2 | 3.85 | 50 |
| orb | semis+inplay | 176 | 65.3 | 34.7 | 0.6 | -2.13 | -375 | 66.4 | -0.68 | 66 | 63.6 | -4.54 | -300 |
| orb (long) | all | 284 | 67.3 | 32.7 | 1.1 | 0.82 | 234 | 68.2 | 2.16 | 83 | 65.1 | -2.41 | -200 |
| orb (long) | mkt | 204 | 69.1 | 30.9 | 1.0 | 3.24 | 661 | 71.4 | 6.5 | 64 | 64.1 | -3.9 | -250 |
| orb (short) | all | 322 | 67.4 | 32.6 | 2.5 | 2.36 | 761 | 68.6 | 4.25 | 99 | 64.6 | -1.88 | -186 |
| orb (short) | mkt | 226 | 65.5 | 34.5 | 3.1 | -0.2 | -44 | 67.8 | 3.75 | 80 | 61.2 | -7.4 | -592 |
| absorption | all | 583 | 65.7 | 34.3 | 1.2 | -0.94 | -548 | 69.3 | 4.7 | 209 | 59.3 | -11.04 | -2,308 |
| absorption | mkt | 158 | 65.8 | 34.2 | 2.5 | 0.17 | 26 | 70.9 | 8.59 | 55 | 56.4 | -15.61 | -858 |
| absorption | semis | 142 | 66.2 | 33.8 | 2.8 | 0.81 | 115 | 68.3 | 4.69 | 41 | 61.0 | -8.74 | -358 |
| absorption | inplay | 266 | 69.2 | 30.8 | 0.8 | 4.2 | 1,118 | 74.2 | 12.05 | 111 | 62.2 | -6.75 | -749 |
| absorption | top3 | 53 | 64.2 | 35.8 | 1.9 | -2.67 | -142 | 65.7 | 0.24 | 18 | 61.1 | -8.33 | -150 |
| absorption | mkt+inplay | 69 | 65.2 | 34.8 | 1.4 | -1.33 | -92 | 74.4 | 12.98 | 26 | 50.0 | -25.0 | -650 |
| absorption | mkt+top3 | 17 | 64.7 | 35.3 | 5.9 | 0.49 | 8 | 75.0 | 19.79 | 9 | 55.6 | -16.67 | -150 |
| absorption | semis+inplay | 55 | 69.1 | 30.9 | 1.8 | 4.7 | 258 | 73.7 | 12.06 | 17 | 58.8 | -11.76 | -200 |
| absorption (long) | all | 329 | 65.3 | 34.7 | 0.9 | -1.92 | -632 | 69.3 | 4.09 | 127 | 59.1 | -11.48 | -1,458 |
| absorption (long) | mkt | 82 | 59.8 | 40.2 | 1.2 | -10.35 | -849 | 66.0 | -0.77 | 29 | 48.3 | -27.88 | -808 |
| absorption (short) | all | 254 | 66.1 | 33.9 | 1.6 | 0.33 | 84 | 69.2 | 5.43 | 82 | 59.8 | -10.37 | -850 |
| absorption (short) | mkt | 76 | 72.4 | 27.6 | 3.9 | 11.52 | 876 | 76.0 | 18.51 | 26 | 65.4 | -1.92 | -50 |

## Let winners run vs close at +$50

Win = closed in profit. Held % = trades that reached +$50 and looked promising, so were kept open; Held avg $ = what those made in the end.

| Setup | Exit rule | Trades | Win % | Avg win $ | Avg $ | Total $ | Held % | Held avg $ | OOS avg $ | OOS total $ |
|---|---|---|---|---|---|---|---|---|---|---|
| pullback | close at +$50 | 4856 | 65.4 | 49.6 | -0.64 | -3,123 | 0.0 | - | -1.88 | -3,007 |
| pullback | run: candles+CVD+room, floor +$50 | 4856 | 65.2 | 49.9 | -0.53 | -2,557 | 39.5 | 50.3 | -1.43 | -2,292 |
| pullback | run: candles+CVD+room, floor +$25 | 4856 | 65.2 | 49.5 | -0.78 | -3,808 | 39.5 | 49.6 | -1.69 | -2,708 |
| pullback | run: candles+room, floor +$50 | 4856 | 65.1 | 50.3 | -0.41 | -1,988 | 51.9 | 50.5 | -1.88 | -3,012 |
| pullback | run: candles+room, floor +$25 | 4856 | 65.1 | 49.8 | -0.72 | -3,480 | 51.9 | 49.9 | -2.27 | -3,638 |
| orb | close at +$50 | 606 | 67.3 | 49.8 | 1.64 | 995 | 0.0 | - | -2.12 | -386 |
| orb | run: candles+CVD+room, floor +$50 | 606 | 66.8 | 49.7 | 1.26 | 762 | 51.8 | 49.3 | -3.06 | -557 |
| orb | run: candles+CVD+room, floor +$25 | 606 | 66.8 | 49.8 | 1.3 | 789 | 51.8 | 49.3 | -2.1 | -381 |
| orb | run: candles+room, floor +$50 | 606 | 66.8 | 49.9 | 1.39 | 839 | 55.3 | 49.5 | -3.39 | -617 |
| orb | run: candles+room, floor +$25 | 606 | 66.8 | 50.0 | 1.46 | 883 | 55.3 | 49.7 | -2.09 | -380 |
| absorption | close at +$50 | 583 | 65.7 | 50.0 | -0.94 | -548 | 0.0 | - | -11.04 | -2,308 |
| absorption | run: candles+CVD+room, floor +$50 | 583 | 65.4 | 51.4 | -0.16 | -91 | 42.0 | 51.9 | -9.73 | -2,034 |
| absorption | run: candles+CVD+room, floor +$25 | 583 | 65.4 | 50.0 | -1.1 | -644 | 42.0 | 49.6 | -10.8 | -2,258 |
| absorption | run: candles+room, floor +$50 | 583 | 65.4 | 51.2 | -0.32 | -187 | 51.6 | 51.2 | -10.47 | -2,189 |
| absorption | run: candles+room, floor +$25 | 583 | 65.4 | 49.0 | -1.72 | -1,003 | 51.6 | 48.5 | -12.15 | -2,540 |
| pullback short top3 | close at +$50 | 211 | 71.1 | 50.1 | 7.16 | 1,510 | 0.0 | - | 8.0 | 600 |
| pullback short top3 | run: candles+CVD+room, floor +$50 | 211 | 70.1 | 49.5 | 5.95 | 1,255 | 33.2 | 46.4 | 6.57 | 493 |
| pullback short top3 | run: candles+CVD+room, floor +$25 | 211 | 70.1 | 47.8 | 4.8 | 1,013 | 33.2 | 42.9 | 5.48 | 411 |
| pullback short top3 | run: candles+room, floor +$50 | 211 | 70.1 | 49.3 | 5.85 | 1,234 | 54.5 | 47.6 | 5.67 | 426 |
| pullback short top3 | run: candles+room, floor +$25 | 211 | 70.1 | 48.8 | 5.52 | 1,164 | 54.5 | 47.0 | 3.12 | 234 |

How held trades ended: run: candles+room, floor +$50: floor 2720, level 264, momentum 169, time 2; run: candles+room, floor +$25: floor 1154, level 569, momentum 1429, time 3; run: candles+CVD+room, floor +$50: floor 2139, level 202, momentum 133, time 2; run: candles+CVD+room, floor +$25: floor 863, level 441, momentum 1169, time 3

## Best in-sample cell per setup, then the unseen months

| Setup | Side / filter | IS trades | IS win % | IS avg $ | OOS trades | OOS win % | OOS avg $ | OOS total $ |
|---|---|---|---|---|---|---|---|---|
| pullback | short|top3 | 136 | 70.6 | 6.69 | 75 | 72.0 | 8.0 | 600 |
| orb | both|mkt | 286 | 69.6 | 5.1 | 144 | 62.5 | -5.84 | -841 |
| absorption | both|inplay | 155 | 74.2 | 12.05 | 111 | 62.2 | -6.75 | -749 |

## Per stock (every setup, all sessions)

| Stock | Trades | Win % | Loss % | Avg $ | Total $ |
|---|---|---|---|---|---|
| HPE | 150 | 73.3 | 26.7 | 10.01 | 1,502 |
| DELL | 172 | 71.5 | 28.5 | 7.22 | 1,242 |
| AVGO | 194 | 71.1 | 28.9 | 7.16 | 1,390 |
| META | 187 | 70.1 | 29.9 | 5.58 | 1,043 |
| NVDA | 206 | 66.5 | 33.5 | 3.08 | 635 |
| MRVL | 198 | 68.7 | 31.3 | 3.03 | 600 |
| COHR | 153 | 68.6 | 31.4 | 2.98 | 455 |
| ORCL | 190 | 68.4 | 31.6 | 2.63 | 500 |
| AMZN | 212 | 62.7 | 37.3 | 2.46 | 522 |
| CRWD | 169 | 68.0 | 32.0 | 2.1 | 355 |
| STX | 165 | 67.3 | 32.7 | 1.31 | 216 |
| GLW | 186 | 67.2 | 32.8 | 0.82 | 152 |
| AMAT | 168 | 66.1 | 33.9 | 0.6 | 100 |
| TSLA | 224 | 65.6 | 34.4 | 0.5 | 112 |
| NOW | 172 | 66.3 | 33.7 | -0.03 | -5 |
| MU | 217 | 65.4 | 34.6 | -0.21 | -45 |
| APP | 191 | 66.5 | 33.5 | -0.26 | -50 |
| QCOM | 224 | 66.1 | 33.9 | -0.53 | -119 |
| VST | 202 | 65.8 | 34.2 | -0.63 | -127 |
| MSFT | 197 | 61.4 | 38.6 | -1.24 | -243 |
| SNDK | 203 | 65.0 | 35.0 | -2.15 | -436 |
| LRCX | 181 | 64.6 | 35.4 | -2.38 | -430 |
| VRT | 194 | 64.9 | 35.1 | -2.55 | -495 |
| AMD | 192 | 64.6 | 35.4 | -2.73 | -525 |
| ANET | 207 | 63.8 | 36.2 | -3.53 | -732 |
| SMCI | 174 | 63.8 | 36.2 | -4.31 | -750 |
| CEG | 218 | 62.8 | 37.2 | -4.74 | -1,033 |
| PLTR | 175 | 62.9 | 37.1 | -5.4 | -945 |
| INTC | 182 | 62.1 | 37.9 | -6.59 | -1,199 |
| KLAC | 157 | 61.8 | 38.2 | -6.99 | -1,098 |
| WDC | 174 | 61.5 | 38.5 | -7.36 | -1,281 |
| GOOGL | 211 | 57.8 | 42.2 | -9.43 | -1,989 |

## By month (all filters off)

| Month | pullback win % / total $ | orb win % / total $ | absorption win % / total $ |
|---|---|---|---|
| 2026-05 | 58.2 / -884 | 76.9 / 200 | 72.7 / 100 |
| 2026-06 | 64.8 / -2,095 | 69.2 / 432 | 65.3 / -200 |
| 2026-07 | 68.3 / 2,776 | 70.5 / 609 | 74.2 / 1,413 |
| 2026-08 | 68.6 / 3,766 | 68.4 / 298 | 66.2 / 123 |
| 2026-09 | 61.0 / -4,463 | 60.8 / -958 | 70.6 / 524 |
| 2026-10 | 67.8 / 2,859 | 64.3 / -286 | 52.4 / -1,749 |
| 2026-11 | 61.0 / -5,082 | 75.0 / 700 | 62.5 / -758 |

Filters: mkt = QQQ on the trade's side of its VWAP; semis = same for SMH; inplay = first-5-minute volume >= 1.5x its 20-session average or a 2%+ gap; top3 = one of the day's 3 basket stocks with the highest first-5-minute relative volume. A gap through the stop fills at the open, so a few losses are bigger than the stop. Every trade in trades.json.gz; the older R-multiple grid is in backtest.json ("r_grid").
