# AI scalping - 1-minute VWAP + CVD + volume (2026-05-28 to 2026-12-01)

**Rule:** $2,000 account x 5 leverage = $10,000 a trade. WIN as soon as the trade is +$50 (price 0.50% your way) at any moment; LOSS as soon as it is -$100 (1.00% against). Stop first if one minute touches both. Neither by 15:55 = closed at the market ("open" column). No costs (your setting).

**Break-even win rate: 66.7%.** Winning $50 and losing $100 means you need to win 67 trades in 100 just to stay flat.

Basket: 32 AI stocks, sessions 2026-05-28 to 2026-12-01. In-sample before 2026-09-30, out-of-sample (unseen) from 2026-09-30.

## Every setup x filter (both sides)

| Setup | Filter | Trades | Win % | Loss % | Open % | Avg $ | Total $ | IS win % | IS avg $ | OOS trades | OOS win % | OOS avg $ | OOS total $ |
|---|---|---|---|---|---|---|---|---|---|---|---|---|---|
| pullback | all | 7245 | 64.9 | 35.1 | 6.3 | -0.2 | -1,436 | 65.0 | 0.04 | 2282 | 64.7 | -0.71 | -1,622 |
| pullback | mkt | 4433 | 64.6 | 35.4 | 5.8 | -0.91 | -4,045 | 64.3 | -1.36 | 1463 | 65.3 | -0.01 | -19 |
| pullback | semis | 4399 | 64.0 | 36.0 | 5.8 | -1.73 | -7,609 | 64.1 | -1.58 | 1428 | 64.0 | -2.04 | -2,909 |
| pullback | inplay | 2884 | 64.9 | 35.1 | 2.9 | -1.7 | -4,900 | 65.1 | -1.15 | 991 | 64.5 | -2.76 | -2,731 |
| pullback | top3 | 582 | 66.5 | 33.5 | 2.2 | 0.44 | 258 | 66.1 | 0.08 | 193 | 67.4 | 1.17 | 225 |
| pullback | mkt+inplay | 1800 | 64.0 | 36.0 | 2.8 | -2.96 | -5,321 | 63.7 | -3.21 | 651 | 64.5 | -2.51 | -1,632 |
| pullback | mkt+top3 | 371 | 64.7 | 35.3 | 2.4 | -1.67 | -619 | 62.8 | -4.41 | 118 | 68.6 | 4.21 | 496 |
| pullback | semis+inplay | 1822 | 63.9 | 36.1 | 2.6 | -3.19 | -5,806 | 63.8 | -3.17 | 650 | 64.2 | -3.21 | -2,086 |
| pullback (long) | all | 3592 | 64.4 | 35.6 | 6.5 | -0.91 | -3,265 | 65.2 | 0.18 | 1111 | 62.5 | -3.33 | -3,704 |
| pullback (long) | mkt | 2445 | 63.4 | 36.6 | 6.7 | -2.46 | -6,014 | 63.6 | -2.35 | 779 | 62.8 | -2.69 | -2,097 |
| pullback (short) | all | 3653 | 65.5 | 34.5 | 6.0 | 0.5 | 1,829 | 64.8 | -0.1 | 1171 | 66.9 | 1.78 | 2,082 |
| pullback (short) | mkt | 1988 | 66.2 | 33.8 | 4.6 | 0.99 | 1,969 | 65.1 | -0.08 | 684 | 68.3 | 3.04 | 2,078 |
| orb | all | 606 | 67.3 | 32.7 | 1.8 | 1.64 | 995 | 68.0 | 2.64 | 178 | 65.7 | -0.76 | -136 |
| orb | mkt | 430 | 67.2 | 32.8 | 2.1 | 1.43 | 617 | 69.1 | 4.37 | 142 | 63.4 | -4.52 | -641 |
| orb | semis | 427 | 67.2 | 32.8 | 1.6 | 1.25 | 536 | 68.5 | 3.26 | 132 | 64.4 | -3.23 | -427 |
| orb | inplay | 235 | 65.1 | 34.9 | 0.4 | -2.45 | -575 | 64.1 | -4.09 | 82 | 67.1 | 0.61 | 50 |
| orb | top3 | 48 | 64.6 | 35.4 | 0.0 | -3.12 | -150 | 59.4 | -10.94 | 16 | 75.0 | 12.5 | 200 |
| orb | mkt+inplay | 166 | 65.7 | 34.3 | 0.6 | -1.66 | -275 | 67.3 | 0.74 | 65 | 63.1 | -5.38 | -350 |
| orb | mkt+top3 | 31 | 64.5 | 35.5 | 0.0 | -3.23 | -100 | 61.1 | -8.33 | 13 | 69.2 | 3.85 | 50 |
| orb | semis+inplay | 176 | 65.3 | 34.7 | 0.6 | -2.13 | -375 | 66.1 | -1.12 | 64 | 64.1 | -3.9 | -250 |
| orb (long) | all | 284 | 67.3 | 32.7 | 1.1 | 0.82 | 234 | 67.6 | 1.39 | 80 | 66.2 | -0.62 | -50 |
| orb (long) | mkt | 204 | 69.1 | 30.9 | 1.0 | 3.24 | 661 | 70.9 | 5.75 | 63 | 65.1 | -2.38 | -150 |
| orb (short) | all | 322 | 67.4 | 32.6 | 2.5 | 2.36 | 761 | 68.3 | 3.78 | 98 | 65.3 | -0.88 | -86 |
| orb (short) | mkt | 226 | 65.5 | 34.5 | 3.1 | -0.2 | -44 | 67.3 | 3.04 | 79 | 62.0 | -6.22 | -492 |
| absorption | all | 897 | 65.7 | 34.3 | 4.3 | -0.22 | -199 | 67.8 | 3.03 | 326 | 62.0 | -5.91 | -1,928 |
| absorption | mkt | 211 | 65.4 | 34.6 | 2.8 | -0.2 | -42 | 68.3 | 5.16 | 72 | 59.7 | -10.53 | -758 |
| absorption | semis | 198 | 65.2 | 34.8 | 5.6 | 0.52 | 104 | 67.6 | 5.09 | 56 | 58.9 | -11.05 | -619 |
| absorption | inplay | 419 | 67.3 | 32.7 | 2.6 | 1.86 | 781 | 68.5 | 3.54 | 181 | 65.7 | -0.33 | -60 |
| absorption | top3 | 78 | 64.1 | 35.9 | 3.8 | -3.62 | -283 | 68.6 | 4.08 | 27 | 55.6 | -18.18 | -491 |
| absorption | mkt+inplay | 98 | 65.3 | 34.7 | 1.0 | -1.45 | -142 | 70.3 | 6.38 | 34 | 55.9 | -16.18 | -550 |
| absorption | mkt+top3 | 20 | 70.0 | 30.0 | 5.0 | 7.92 | 158 | 84.6 | 31.41 | 7 | 42.9 | -35.71 | -250 |
| absorption | semis+inplay | 75 | 66.7 | 33.3 | 1.3 | 0.78 | 58 | 70.4 | 6.64 | 21 | 57.1 | -14.29 | -300 |
| absorption (long) | all | 489 | 64.6 | 35.4 | 3.3 | -2.12 | -1,038 | 67.2 | 2.05 | 196 | 60.7 | -8.36 | -1,638 |
| absorption (long) | mkt | 112 | 60.7 | 39.3 | 1.8 | -8.45 | -946 | 63.2 | -4.23 | 44 | 56.8 | -14.97 | -658 |
| absorption (short) | all | 408 | 66.9 | 33.1 | 5.6 | 2.06 | 839 | 68.3 | 4.06 | 130 | 63.8 | -2.23 | -290 |
| absorption (short) | mkt | 99 | 70.7 | 29.3 | 4.0 | 9.14 | 905 | 73.2 | 14.15 | 28 | 64.3 | -3.57 | -100 |
| levelbreak | all | 3088 | 65.4 | 34.6 | 9.6 | 1.99 | 6,141 | 64.5 | 0.67 | 937 | 67.6 | 5.03 | 4,711 |
| levelbreak | mkt | 2219 | 64.8 | 35.2 | 9.0 | 1.16 | 2,580 | 63.1 | -1.1 | 711 | 68.5 | 5.97 | 4,242 |
| levelbreak | semis | 2159 | 65.1 | 34.9 | 8.4 | 0.91 | 1,955 | 63.9 | -0.67 | 697 | 67.6 | 4.22 | 2,938 |
| levelbreak | inplay | 966 | 68.9 | 31.1 | 5.2 | 4.98 | 4,808 | 67.7 | 2.8 | 328 | 71.3 | 9.22 | 3,023 |
| levelbreak | top3 | 203 | 65.0 | 35.0 | 4.9 | -0.75 | -152 | 64.8 | -0.62 | 58 | 65.5 | -1.06 | -62 |
| levelbreak | mkt+inplay | 697 | 68.6 | 31.4 | 4.6 | 4.51 | 3,147 | 65.0 | -0.77 | 268 | 74.3 | 12.98 | 3,478 |
| levelbreak | mkt+top3 | 142 | 64.1 | 35.9 | 3.5 | -1.71 | -243 | 63.2 | -2.43 | 47 | 66.0 | -0.25 | -12 |
| levelbreak | semis+inplay | 700 | 68.1 | 31.9 | 4.3 | 3.28 | 2,297 | 64.8 | -1.81 | 265 | 73.6 | 11.63 | 3,083 |
| levelbreak (long) | all | 1494 | 63.4 | 36.6 | 9.0 | -0.8 | -1,192 | 63.6 | -0.56 | 454 | 63.0 | -1.34 | -610 |
| levelbreak (long) | mkt | 1141 | 62.1 | 37.9 | 9.6 | -2.02 | -2,307 | 62.2 | -2.04 | 364 | 62.1 | -1.99 | -724 |
| levelbreak (short) | all | 1594 | 67.4 | 32.6 | 10.1 | 4.6 | 7,333 | 65.4 | 1.81 | 483 | 71.8 | 11.02 | 5,321 |
| levelbreak (short) | mkt | 1078 | 67.7 | 32.3 | 8.3 | 4.53 | 4,887 | 64.2 | -0.11 | 347 | 75.2 | 14.31 | 4,966 |

## Let winners run vs close at +$50

Win = closed in profit. Held % = trades that reached +$50 and looked promising, so were kept open; Held avg $ = what those made in the end.

| Setup | Exit rule | Trades | Win % | Avg win $ | Avg $ | Total $ | Held % | Held avg $ | OOS avg $ | OOS total $ |
|---|---|---|---|---|---|---|---|---|---|---|
| pullback | close at +$50 | 7245 | 64.9 | 49.2 | -0.2 | -1,436 | 0.0 | - | -0.71 | -1,622 |
| pullback | run: candles+CVD+room, floor +$50 | 7245 | 64.8 | 49.5 | -0.14 | -1,003 | 42.7 | 50.1 | -0.26 | -602 |
| pullback | run: candles+CVD+room, floor +$25 | 7245 | 64.8 | 48.8 | -0.56 | -4,069 | 42.7 | 49.1 | -0.33 | -760 |
| pullback | run: candles+room, floor +$50 | 7245 | 64.7 | 49.7 | -0.08 | -567 | 51.3 | 50.2 | -0.57 | -1,311 |
| pullback | run: candles+room, floor +$25 | 7245 | 64.7 | 48.9 | -0.55 | -4,007 | 51.3 | 49.3 | -0.72 | -1,648 |
| orb | close at +$50 | 606 | 67.3 | 49.8 | 1.64 | 995 | 0.0 | - | -0.76 | -136 |
| orb | run: candles+CVD+room, floor +$50 | 606 | 66.8 | 49.7 | 1.26 | 762 | 51.8 | 49.3 | -1.72 | -307 |
| orb | run: candles+CVD+room, floor +$25 | 606 | 66.8 | 49.8 | 1.3 | 789 | 51.8 | 49.3 | -0.6 | -106 |
| orb | run: candles+room, floor +$50 | 606 | 66.8 | 49.9 | 1.39 | 839 | 55.3 | 49.5 | -2.06 | -367 |
| orb | run: candles+room, floor +$25 | 606 | 66.8 | 50.0 | 1.46 | 883 | 55.3 | 49.7 | -0.59 | -105 |
| absorption | close at +$50 | 897 | 65.7 | 49.3 | -0.22 | -199 | 0.0 | - | -5.91 | -1,928 |
| absorption | run: candles+CVD+room, floor +$50 | 897 | 65.4 | 49.6 | -0.14 | -124 | 44.0 | 50.2 | -5.65 | -1,842 |
| absorption | run: candles+CVD+room, floor +$25 | 897 | 65.4 | 48.3 | -0.97 | -874 | 44.0 | 48.3 | -7.19 | -2,343 |
| absorption | run: candles+room, floor +$50 | 897 | 65.4 | 49.4 | -0.25 | -220 | 50.5 | 50.0 | -6.13 | -1,997 |
| absorption | run: candles+room, floor +$25 | 897 | 65.4 | 47.8 | -1.35 | -1,209 | 50.5 | 47.8 | -8.02 | -2,614 |
| levelbreak | close at +$50 | 3088 | 65.4 | 48.9 | 1.99 | 6,141 | 0.0 | - | 5.03 | 4,711 |
| levelbreak | run: candles+CVD+room, floor +$50 | 3088 | 65.3 | 48.9 | 1.95 | 6,009 | 50.5 | 49.9 | 5.5 | 5,149 |
| levelbreak | run: candles+CVD+room, floor +$25 | 3088 | 65.3 | 49.2 | 2.11 | 6,529 | 50.5 | 50.2 | 6.26 | 5,869 |
| levelbreak | run: candles+room, floor +$50 | 3088 | 65.3 | 49.0 | 2.0 | 6,174 | 53.5 | 50.0 | 5.61 | 5,261 |
| levelbreak | run: candles+room, floor +$25 | 3088 | 65.3 | 49.4 | 2.26 | 6,966 | 53.5 | 50.5 | 6.49 | 6,082 |
| pullback short top3 | close at +$50 | 301 | 69.4 | 49.5 | 4.38 | 1,318 | 0.0 | - | 0.81 | 81 |
| pullback short top3 | run: candles+CVD+room, floor +$50 | 301 | 68.8 | 49.2 | 3.64 | 1,097 | 38.9 | 48.1 | 0.62 | 62 |
| pullback short top3 | run: candles+CVD+room, floor +$25 | 301 | 68.8 | 47.9 | 2.76 | 830 | 38.9 | 45.8 | -0.38 | -38 |
| pullback short top3 | run: candles+room, floor +$50 | 301 | 68.8 | 49.1 | 3.57 | 1,075 | 53.8 | 48.5 | -0.02 | -2 |
| pullback short top3 | run: candles+room, floor +$25 | 301 | 68.8 | 48.6 | 3.26 | 981 | 53.8 | 47.9 | -2.08 | -208 |

How held trades ended: run: candles+CVD+room, floor +$50: floor 4639, level 330, momentum 384, time 10; run: candles+CVD+room, floor +$25: floor 1510, level 737, momentum 3095, time 21; run: candles+room, floor +$50: floor 5319, level 402, momentum 424, time 10; run: candles+room, floor +$25: floor 1834, level 888, momentum 3412, time 21

## Focus: pullback shorts on the top-3 stocks (entries 09:30-11:30 New York)

| Exit rule | Period | Trades | Win % | Avg $ | Total $ | Held % |
|---|---|---|---|---|---|---|
| close at +$50 | first part | 201 | 70.1 | 6.16 | 1,238 | 0.0 |
| close at +$50 | unseen | 100 | 68.0 | 0.81 | 81 | 0.0 |
| close at +$50 | all | 301 | 69.4 | 4.38 | 1,318 | 0.0 |
| run: candles+CVD+room, floor +$50 | first part | 201 | 69.7 | 5.15 | 1,035 | 38.3 |
| run: candles+CVD+room, floor +$50 | unseen | 100 | 67.0 | 0.62 | 62 | 40.0 |
| run: candles+CVD+room, floor +$50 | all | 301 | 68.8 | 3.64 | 1,097 | 38.9 |
| run: candles+CVD+room, floor +$25 | first part | 201 | 69.7 | 4.32 | 868 | 38.3 |
| run: candles+CVD+room, floor +$25 | unseen | 100 | 67.0 | -0.38 | -38 | 40.0 |
| run: candles+CVD+room, floor +$25 | all | 301 | 68.8 | 2.76 | 830 | 38.9 |
| run: candles+room, floor +$50 | first part | 201 | 69.7 | 5.36 | 1,077 | 54.2 |
| run: candles+room, floor +$50 | unseen | 100 | 67.0 | -0.02 | -2 | 53.0 |
| run: candles+room, floor +$50 | all | 301 | 68.8 | 3.57 | 1,075 | 53.8 |
| run: candles+room, floor +$25 | first part | 201 | 69.7 | 5.91 | 1,189 | 54.2 |
| run: candles+room, floor +$25 | unseen | 100 | 67.0 | -2.08 | -208 | 53.0 |
| run: candles+room, floor +$25 | all | 301 | 68.8 | 3.26 | 981 | 53.8 |

By entry time (New York), all sessions:

| Entry | close at +$50 (n / win % / avg $) | run: candles+CVD+room, floor +$50 (n / win % / avg $) | run: candles+room, floor +$50 (n / win % / avg $) |
|---|---|---|---|
| 09:30-10:00 | 57 / 64.9 / -2.44 | 57 / 63.2 / -5.0 | 57 / 63.2 / -3.86 |
| 10:00-10:30 | 78 / 73.1 / 10.23 | 78 / 71.8 / 8.69 | 78 / 71.8 / 7.52 |
| 10:30-11:00 | 48 / 79.2 / 18.75 | 48 / 79.2 / 20.06 | 48 / 79.2 / 18.64 |
| 11:00-11:30 | 45 / 64.4 / -2.21 | 45 / 64.4 / -1.28 | 45 / 64.4 / 0.35 |

By month (close at +$50): 2026-05 9 trades +0$, 2026-06 47 trades -200$, 2026-07 54 trades +762$, 2026-08 51 trades +377$, 2026-09 42 trades +399$, 2026-10 57 trades +181$, 2026-11 40 trades -250$, 2026-12 1 trades +50$

## Best in-sample cell per setup, then the unseen months

| Setup | Side / filter | IS trades | IS win % | IS avg $ | OOS trades | OOS win % | OOS avg $ | OOS total $ |
|---|---|---|---|---|---|---|---|---|
| pullback | short|top3 | 201 | 70.1 | 6.16 | 100 | 68.0 | 0.81 | 81 |
| orb | both|mkt | 288 | 69.1 | 4.37 | 142 | 63.4 | -4.52 | -641 |
| absorption | short|mkt | 71 | 73.2 | 14.15 | 28 | 64.3 | -3.57 | -100 |
| levelbreak | short|inplay | 309 | 69.3 | 4.62 | 162 | 78.4 | 20.17 | 3,268 |

## Per stock (every setup, all sessions)

| Stock | Trades | Win % | Loss % | Avg $ | Total $ |
|---|---|---|---|---|---|
| MRVL | 353 | 71.1 | 28.9 | 6.54 | 2,309 |
| HPE | 298 | 70.5 | 29.5 | 6.17 | 1,840 |
| AVGO | 415 | 68.4 | 31.6 | 4.61 | 1,913 |
| META | 450 | 66.0 | 34.0 | 3.92 | 1,765 |
| ORCL | 368 | 68.5 | 31.5 | 3.38 | 1,243 |
| GLW | 333 | 68.5 | 31.5 | 2.86 | 953 |
| DELL | 343 | 67.9 | 32.1 | 2.54 | 870 |
| CRWD | 337 | 68.0 | 32.0 | 2.41 | 812 |
| AMZN | 436 | 60.6 | 39.4 | 1.93 | 842 |
| NOW | 332 | 66.6 | 33.4 | 1.28 | 425 |
| VST | 412 | 66.0 | 34.0 | 1.21 | 500 |
| MU | 404 | 65.8 | 34.2 | 1.17 | 474 |
| AMAT | 315 | 65.4 | 34.6 | 1.02 | 322 |
| VRT | 350 | 66.9 | 33.1 | 0.7 | 244 |
| NVDA | 448 | 63.2 | 36.8 | 0.44 | 199 |
| SNDK | 366 | 66.7 | 33.3 | 0.4 | 146 |
| SMCI | 334 | 66.8 | 33.2 | 0.15 | 50 |
| QCOM | 419 | 66.1 | 33.9 | -0.12 | -49 |
| TSLA | 474 | 62.9 | 37.1 | -0.28 | -133 |
| INTC | 344 | 66.3 | 33.7 | -0.3 | -103 |
| AMD | 404 | 65.3 | 34.7 | -0.36 | -146 |
| COHR | 272 | 65.8 | 34.2 | -0.39 | -107 |
| WDC | 336 | 65.5 | 34.5 | -1.15 | -386 |
| PLTR | 362 | 63.8 | 36.2 | -1.41 | -511 |
| MSFT | 393 | 58.3 | 41.7 | -1.52 | -599 |
| KLAC | 291 | 64.9 | 35.1 | -1.69 | -493 |
| STX | 305 | 64.6 | 35.4 | -2.52 | -770 |
| ANET | 383 | 63.7 | 36.3 | -2.53 | -967 |
| CEG | 414 | 63.3 | 36.7 | -2.6 | -1,078 |
| LRCX | 336 | 64.0 | 36.0 | -2.7 | -907 |
| APP | 388 | 64.4 | 35.6 | -2.93 | -1,138 |
| GOOGL | 421 | 57.5 | 42.5 | -4.79 | -2,018 |

## By month (all filters off)

| Month | pullback win % / total $ | orb win % / total $ | absorption win % / total $ | levelbreak win % / total $ |
|---|---|---|---|---|
| 2026-05 | 61.7 / -830 | 76.9 / 200 | 71.4 / 100 | 67.3 / 567 |
| 2026-06 | 64.7 / -1,929 | 69.2 / 432 | 60.4 / -1,142 | 66.4 / 793 |
| 2026-07 | 66.9 / 2,706 | 70.5 / 609 | 71.5 / 1,459 | 66.9 / 1,129 |
| 2026-08 | 67.0 / 4,478 | 68.4 / 298 | 67.7 / 310 | 61.7 / -1,451 |
| 2026-09 | 61.0 / -5,165 | 60.8 / -958 | 71.6 / 1,152 | 63.7 / 216 |
| 2026-10 | 67.5 / 5,148 | 64.3 / -286 | 54.1 / -2,287 | 66.1 / 2,598 |
| 2026-11 | 61.7 / -6,081 | 75.0 / 700 | 66.7 / 142 | 70.9 / 2,068 |
| 2026-12 | 75.0 / 237 | - | 100.0 / 67 | 77.8 / 221 |

Filters: mkt = QQQ on the trade's side of its VWAP; semis = same for SMH; inplay = first-5-minute volume >= 1.5x its 20-session average or a 2%+ gap; top3 = one of the day's 3 basket stocks with the highest first-5-minute relative volume. A gap through the stop fills at the open, so a few losses are bigger than the stop. Every trade in trades.json.gz; the older R-multiple grid is in backtest.json ("r_grid").
