# AI scalping - 1-minute VWAP + CVD + volume (2026-05-28 to 2026-11-27)

**Rule:** $2,000 account x 5 leverage = $10,000 a trade. WIN as soon as the trade is +$50 (price 0.50% your way) at any moment; LOSS as soon as it is -$100 (1.00% against). Stop first if one minute touches both. Neither by 15:55 = closed at the market ("open" column). No costs (your setting).

**Break-even win rate: 66.7%.** Winning $50 and losing $100 means you need to win 67 trades in 100 just to stay flat.

Basket: 32 AI stocks, sessions 2026-05-28 to 2026-11-27. In-sample before 2026-09-29, out-of-sample (unseen) from 2026-09-29.

## Every setup x filter (both sides)

| Setup | Filter | Trades | Win % | Loss % | Open % | Avg $ | Total $ | IS win % | IS avg $ | OOS trades | OOS win % | OOS avg $ | OOS total $ |
|---|---|---|---|---|---|---|---|---|---|---|---|---|---|
| pullback | all | 5274 | 65.3 | 34.7 | 3.5 | -0.7 | -3,693 | 65.5 | -0.29 | 1709 | 64.8 | -1.57 | -2,677 |
| pullback | mkt | 3258 | 65.1 | 34.9 | 3.2 | -1.03 | -3,369 | 65.1 | -0.93 | 1112 | 65.1 | -1.24 | -1,383 |
| pullback | semis | 3232 | 64.4 | 35.6 | 3.1 | -2.22 | -7,178 | 64.8 | -1.45 | 1073 | 63.5 | -3.76 | -4,039 |
| pullback | inplay | 2096 | 64.1 | 35.9 | 1.5 | -3.22 | -6,750 | 64.4 | -2.47 | 733 | 63.4 | -4.61 | -3,379 |
| pullback | top3 | 410 | 66.8 | 33.2 | 1.0 | 0.85 | 350 | 65.9 | -0.18 | 137 | 68.6 | 2.92 | 400 |
| pullback | mkt+inplay | 1311 | 63.7 | 36.3 | 1.6 | -3.65 | -4,781 | 64.6 | -2.19 | 481 | 62.2 | -6.16 | -2,961 |
| pullback | mkt+top3 | 259 | 66.0 | 34.0 | 1.2 | -0.18 | -46 | 64.6 | -1.98 | 84 | 69.0 | 3.57 | 300 |
| pullback | semis+inplay | 1347 | 64.0 | 36.0 | 1.3 | -3.43 | -4,621 | 64.7 | -2.24 | 488 | 62.7 | -5.52 | -2,694 |
| pullback (long) | all | 2579 | 65.1 | 34.9 | 3.5 | -0.93 | -2,401 | 65.8 | 0.08 | 809 | 63.5 | -3.15 | -2,546 |
| pullback (long) | mkt | 1744 | 64.3 | 35.7 | 3.4 | -2.1 | -3,667 | 64.5 | -2.11 | 568 | 64.1 | -2.09 | -1,187 |
| pullback (short) | all | 2695 | 65.4 | 34.6 | 3.6 | -0.48 | -1,293 | 65.1 | -0.65 | 900 | 66.0 | -0.15 | -131 |
| pullback (short) | mkt | 1514 | 66.1 | 33.9 | 3.0 | 0.2 | 298 | 66.0 | 0.51 | 544 | 66.2 | -0.36 | -197 |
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
| absorption | all | 634 | 66.4 | 33.6 | 2.1 | 0.12 | 76 | 69.6 | 5.15 | 229 | 60.7 | -8.77 | -2,009 |
| absorption | mkt | 169 | 68.0 | 32.0 | 2.4 | 3.41 | 576 | 72.2 | 10.51 | 61 | 60.7 | -9.16 | -558 |
| absorption | semis | 149 | 67.8 | 32.2 | 2.7 | 3.12 | 465 | 69.8 | 6.83 | 43 | 62.8 | -6.01 | -258 |
| absorption | inplay | 295 | 69.2 | 30.8 | 1.7 | 4.51 | 1,329 | 73.1 | 10.7 | 124 | 63.7 | -4.04 | -500 |
| absorption | top3 | 61 | 63.9 | 36.1 | 3.3 | -3.56 | -217 | 65.9 | 0.2 | 20 | 60.0 | -11.27 | -225 |
| absorption | mkt+inplay | 77 | 68.8 | 31.2 | 1.3 | 4.0 | 308 | 76.1 | 15.4 | 31 | 58.1 | -12.9 | -400 |
| absorption | mkt+top3 | 20 | 70.0 | 30.0 | 5.0 | 7.92 | 158 | 81.8 | 28.03 | 9 | 55.6 | -16.67 | -150 |
| absorption | semis+inplay | 59 | 71.2 | 28.8 | 1.7 | 7.77 | 458 | 75.0 | 13.96 | 19 | 63.2 | -5.26 | -100 |
| absorption (long) | all | 357 | 65.5 | 34.5 | 1.1 | -1.75 | -623 | 69.1 | 3.61 | 140 | 60.0 | -10.05 | -1,408 |
| absorption (long) | mkt | 87 | 62.1 | 37.9 | 1.1 | -6.89 | -599 | 66.7 | 0.17 | 33 | 54.5 | -18.44 | -608 |
| absorption (short) | all | 277 | 67.5 | 32.5 | 3.2 | 2.52 | 699 | 70.2 | 6.92 | 89 | 61.8 | -6.76 | -601 |
| absorption (short) | mkt | 82 | 74.4 | 25.6 | 3.7 | 14.34 | 1,176 | 77.8 | 20.84 | 28 | 67.9 | 1.79 | 50 |
| levelbreak | all | 1737 | 65.7 | 34.3 | 6.9 | 1.48 | 2,563 | 64.5 | -0.2 | 541 | 68.2 | 5.19 | 2,808 |
| levelbreak | mkt | 1319 | 65.4 | 34.6 | 6.5 | 1.1 | 1,449 | 63.9 | -0.94 | 446 | 68.2 | 5.08 | 2,266 |
| levelbreak | semis | 1260 | 64.8 | 35.2 | 5.7 | -0.24 | -306 | 63.5 | -2.3 | 427 | 67.4 | 3.77 | 1,608 |
| levelbreak | inplay | 532 | 69.0 | 31.0 | 3.4 | 4.6 | 2,445 | 66.9 | 1.48 | 175 | 73.1 | 10.96 | 1,918 |
| levelbreak | top3 | 119 | 69.7 | 30.3 | 3.4 | 5.51 | 656 | 70.9 | 7.18 | 33 | 66.7 | 1.16 | 38 |
| levelbreak | mkt+inplay | 394 | 68.8 | 31.2 | 3.3 | 4.47 | 1,760 | 66.5 | 1.01 | 152 | 72.4 | 9.97 | 1,516 |
| levelbreak | mkt+top3 | 89 | 70.8 | 29.2 | 3.4 | 7.72 | 687 | 73.3 | 11.64 | 29 | 65.5 | -0.4 | -12 |
| levelbreak | semis+inplay | 402 | 67.4 | 32.6 | 2.5 | 1.84 | 738 | 64.8 | -2.51 | 152 | 71.7 | 8.99 | 1,366 |
| levelbreak (long) | all | 835 | 65.5 | 34.5 | 6.3 | 1.32 | 1,102 | 65.4 | 0.86 | 266 | 65.8 | 2.31 | 614 |
| levelbreak (long) | mkt | 656 | 64.8 | 35.2 | 6.2 | 0.43 | 279 | 64.4 | -0.43 | 229 | 65.5 | 2.01 | 461 |
| levelbreak (short) | all | 902 | 65.9 | 34.1 | 7.3 | 1.62 | 1,461 | 63.8 | -1.17 | 275 | 70.5 | 7.98 | 2,193 |
| levelbreak (short) | mkt | 663 | 65.9 | 34.1 | 6.8 | 1.76 | 1,170 | 63.5 | -1.42 | 217 | 71.0 | 8.32 | 1,805 |

## Let winners run vs close at +$50

Win = closed in profit. Held % = trades that reached +$50 and looked promising, so were kept open; Held avg $ = what those made in the end.

| Setup | Exit rule | Trades | Win % | Avg win $ | Avg $ | Total $ | Held % | Held avg $ | OOS avg $ | OOS total $ |
|---|---|---|---|---|---|---|---|---|---|---|
| pullback | close at +$50 | 5274 | 65.3 | 49.6 | -0.7 | -3,693 | 0.0 | - | -1.57 | -2,677 |
| pullback | run: candles+CVD+room, floor +$50 | 5274 | 65.1 | 49.8 | -0.61 | -3,222 | 40.1 | 50.2 | -1.11 | -1,895 |
| pullback | run: candles+CVD+room, floor +$25 | 5274 | 65.1 | 49.3 | -0.98 | -5,172 | 40.1 | 49.3 | -1.51 | -2,578 |
| pullback | run: candles+room, floor +$50 | 5274 | 65.0 | 50.1 | -0.53 | -2,786 | 51.8 | 50.3 | -1.53 | -2,615 |
| pullback | run: candles+room, floor +$25 | 5274 | 65.0 | 49.4 | -0.97 | -5,110 | 51.8 | 49.5 | -2.06 | -3,524 |
| orb | close at +$50 | 606 | 67.3 | 49.8 | 1.64 | 995 | 0.0 | - | -2.12 | -386 |
| orb | run: candles+CVD+room, floor +$50 | 606 | 66.8 | 49.7 | 1.26 | 762 | 51.8 | 49.3 | -3.06 | -557 |
| orb | run: candles+CVD+room, floor +$25 | 606 | 66.8 | 49.8 | 1.3 | 789 | 51.8 | 49.3 | -2.1 | -381 |
| orb | run: candles+room, floor +$50 | 606 | 66.8 | 49.9 | 1.39 | 839 | 55.3 | 49.5 | -3.39 | -617 |
| orb | run: candles+room, floor +$25 | 606 | 66.8 | 50.0 | 1.46 | 883 | 55.3 | 49.7 | -2.09 | -380 |
| absorption | close at +$50 | 634 | 66.4 | 49.7 | 0.12 | 76 | 0.0 | - | -8.77 | -2,009 |
| absorption | run: candles+CVD+room, floor +$50 | 634 | 66.1 | 51.0 | 0.8 | 509 | 42.3 | 51.6 | -7.47 | -1,712 |
| absorption | run: candles+CVD+room, floor +$25 | 634 | 66.1 | 49.7 | -0.05 | -32 | 42.3 | 49.6 | -8.53 | -1,952 |
| absorption | run: candles+room, floor +$50 | 634 | 66.1 | 50.7 | 0.65 | 413 | 51.4 | 51.0 | -8.15 | -1,866 |
| absorption | run: candles+room, floor +$25 | 634 | 66.1 | 48.9 | -0.58 | -368 | 51.4 | 48.6 | -9.71 | -2,223 |
| levelbreak | close at +$50 | 1737 | 65.7 | 49.3 | 1.48 | 2,563 | 0.0 | - | 5.19 | 2,808 |
| levelbreak | run: candles+CVD+room, floor +$50 | 1737 | 65.5 | 49.4 | 1.44 | 2,498 | 48.9 | 49.9 | 5.19 | 2,806 |
| levelbreak | run: candles+CVD+room, floor +$25 | 1737 | 65.5 | 50.0 | 1.81 | 3,141 | 48.9 | 50.7 | 6.14 | 3,320 |
| levelbreak | run: candles+room, floor +$50 | 1737 | 65.5 | 49.6 | 1.53 | 2,663 | 54.3 | 50.1 | 5.39 | 2,918 |
| levelbreak | run: candles+room, floor +$25 | 1737 | 65.5 | 50.4 | 2.06 | 3,578 | 54.3 | 51.1 | 6.52 | 3,527 |
| pullback short top3 | close at +$50 | 228 | 70.6 | 50.1 | 6.4 | 1,460 | 0.0 | - | 8.23 | 650 |
| pullback short top3 | run: candles+CVD+room, floor +$50 | 228 | 69.7 | 50.1 | 5.69 | 1,298 | 34.6 | 48.0 | 8.16 | 645 |
| pullback short top3 | run: candles+CVD+room, floor +$25 | 228 | 69.7 | 48.0 | 4.25 | 969 | 34.6 | 43.8 | 6.95 | 549 |
| pullback short top3 | run: candles+room, floor +$50 | 228 | 69.7 | 49.9 | 5.6 | 1,277 | 54.4 | 48.5 | 7.32 | 578 |
| pullback short top3 | run: candles+room, floor +$25 | 228 | 69.7 | 49.0 | 4.91 | 1,120 | 54.4 | 47.3 | 4.71 | 372 |

How held trades ended: run: candles+CVD+room, floor +$50: floor 3068, level 268, momentum 205, time 3; run: candles+CVD+room, floor +$25: floor 1151, level 598, momentum 1790, time 5; run: candles+room, floor +$50: floor 3748, level 340, momentum 245, time 3; run: candles+room, floor +$25: floor 1475, level 749, momentum 2107, time 5

## Focus: pullback shorts on the top-3 stocks (entries 09:30-11:30 New York)

| Exit rule | Period | Trades | Win % | Avg $ | Total $ | Held % |
|---|---|---|---|---|---|---|
| close at +$50 | first part | 149 | 69.8 | 5.43 | 810 | 0.0 |
| close at +$50 | unseen | 79 | 72.2 | 8.23 | 650 | 0.0 |
| close at +$50 | all | 228 | 70.6 | 6.4 | 1,460 | 0.0 |
| run: candles+CVD+room, floor +$50 | first part | 149 | 69.1 | 4.39 | 653 | 32.2 |
| run: candles+CVD+room, floor +$50 | unseen | 79 | 70.9 | 8.16 | 645 | 39.2 |
| run: candles+CVD+room, floor +$50 | all | 228 | 69.7 | 5.69 | 1,298 | 34.6 |
| run: candles+CVD+room, floor +$25 | first part | 149 | 69.1 | 2.82 | 420 | 32.2 |
| run: candles+CVD+room, floor +$25 | unseen | 79 | 70.9 | 6.95 | 549 | 39.2 |
| run: candles+CVD+room, floor +$25 | all | 228 | 69.7 | 4.25 | 969 | 34.6 |
| run: candles+room, floor +$50 | first part | 149 | 69.1 | 4.69 | 699 | 52.3 |
| run: candles+room, floor +$50 | unseen | 79 | 70.9 | 7.32 | 578 | 58.2 |
| run: candles+room, floor +$50 | all | 228 | 69.7 | 5.6 | 1,277 | 54.4 |
| run: candles+room, floor +$25 | first part | 149 | 69.1 | 5.02 | 748 | 52.3 |
| run: candles+room, floor +$25 | unseen | 79 | 70.9 | 4.71 | 372 | 58.2 |
| run: candles+room, floor +$25 | all | 228 | 69.7 | 4.91 | 1,120 | 54.4 |

By entry time (New York), all sessions:

| Entry | close at +$50 (n / win % / avg $) | run: candles+CVD+room, floor +$50 (n / win % / avg $) | run: candles+room, floor +$50 (n / win % / avg $) |
|---|---|---|---|
| 09:30-10:00 | 57 / 64.9 / -2.44 | 57 / 63.2 / -5.0 | 57 / 63.2 / -3.86 |
| 10:00-10:30 | 78 / 73.1 / 10.23 | 78 / 71.8 / 8.69 | 78 / 71.8 / 7.52 |
| 10:30-11:00 | 48 / 79.2 / 18.75 | 48 / 79.2 / 20.06 | 48 / 79.2 / 18.64 |
| 11:00-11:30 | 45 / 64.4 / -2.21 | 45 / 64.4 / -1.28 | 45 / 64.4 / 0.35 |

By month (close at +$50): 2026-05 7 trades -100$, 2026-06 35 trades -200$, 2026-07 43 trades +511$, 2026-08 36 trades +900$, 2026-09 34 trades -1$, 2026-10 43 trades +200$, 2026-11 30 trades +150$

## Best in-sample cell per setup, then the unseen months

| Setup | Side / filter | IS trades | IS win % | IS avg $ | OOS trades | OOS win % | OOS avg $ | OOS total $ |
|---|---|---|---|---|---|---|---|---|
| pullback | short|top3 | 149 | 69.8 | 5.43 | 79 | 72.2 | 8.23 | 650 |
| orb | both|mkt | 286 | 69.6 | 5.1 | 144 | 62.5 | -5.84 | -841 |
| absorption | both|inplay | 171 | 73.1 | 10.7 | 124 | 63.7 | -4.04 | -500 |
| levelbreak | both|mkt+top3 | 60 | 73.3 | 11.64 | 29 | 65.5 | -0.4 | -12 |

## Per stock (every setup, all sessions)

| Stock | Trades | Win % | Loss % | Avg $ | Total $ |
|---|---|---|---|---|---|
| HPE | 204 | 70.6 | 29.4 | 5.9 | 1,204 |
| ORCL | 263 | 70.3 | 29.7 | 5.52 | 1,451 |
| META | 297 | 68.7 | 31.3 | 4.25 | 1,262 |
| CRWD | 221 | 69.2 | 30.8 | 4.14 | 915 |
| AVGO | 283 | 68.6 | 31.4 | 4.09 | 1,157 |
| MRVL | 245 | 69.4 | 30.6 | 4.08 | 1,000 |
| GLW | 233 | 68.7 | 31.3 | 2.87 | 669 |
| DELL | 236 | 68.2 | 31.8 | 2.56 | 603 |
| VRT | 246 | 67.9 | 32.1 | 1.75 | 430 |
| AMZN | 318 | 61.3 | 38.7 | 1.36 | 431 |
| NVDA | 316 | 64.6 | 35.4 | 1.09 | 344 |
| MU | 290 | 66.2 | 33.8 | 0.83 | 242 |
| COHR | 188 | 67.0 | 33.0 | 0.56 | 105 |
| AMAT | 222 | 65.8 | 34.2 | 0.09 | 19 |
| MSFT | 280 | 61.4 | 38.6 | -0.05 | -14 |
| TSLA | 338 | 64.5 | 35.5 | -0.22 | -73 |
| APP | 271 | 66.4 | 33.6 | -0.36 | -97 |
| VST | 283 | 65.7 | 34.3 | -0.44 | -125 |
| STX | 217 | 65.9 | 34.1 | -0.86 | -186 |
| SNDK | 266 | 65.8 | 34.2 | -1.07 | -286 |
| NOW | 235 | 65.1 | 34.9 | -1.5 | -352 |
| LRCX | 230 | 65.2 | 34.8 | -1.65 | -379 |
| AMD | 266 | 65.0 | 35.0 | -1.82 | -484 |
| ANET | 277 | 64.6 | 35.4 | -1.89 | -523 |
| PLTR | 251 | 64.5 | 35.5 | -2.2 | -553 |
| QCOM | 287 | 64.8 | 35.2 | -2.28 | -654 |
| SMCI | 241 | 65.1 | 34.9 | -2.28 | -550 |
| WDC | 222 | 64.0 | 36.0 | -3.74 | -831 |
| INTC | 237 | 63.7 | 36.3 | -3.94 | -933 |
| CEG | 285 | 63.2 | 36.8 | -3.97 | -1,131 |
| KLAC | 194 | 62.9 | 37.1 | -5.4 | -1,048 |
| GOOGL | 309 | 58.9 | 41.1 | -5.42 | -1,674 |

## By month (all filters off)

| Month | pullback win % / total $ | orb win % / total $ | absorption win % / total $ | levelbreak win % / total $ |
|---|---|---|---|---|
| 2026-05 | 56.3 / -1,099 | 76.9 / 200 | 72.7 / 100 | 84.0 / 837 |
| 2026-06 | 65.1 / -1,750 | 69.2 / 432 | 63.9 / -450 | 64.3 / -498 |
| 2026-07 | 68.1 / 2,660 | 70.5 / 609 | 75.2 / 1,739 | 66.8 / 428 |
| 2026-08 | 68.2 / 3,549 | 68.4 / 298 | 67.1 / 221 | 60.4 / -1,729 |
| 2026-09 | 60.9 / -5,059 | 60.8 / -958 | 72.2 / 724 | 65.0 / 361 |
| 2026-10 | 67.5 / 2,843 | 64.3 / -286 | 52.2 / -1,950 | 68.3 / 2,107 |
| 2026-11 | 61.6 / -4,836 | 75.0 / 700 | 65.1 / -308 | 70.7 / 1,056 |

Filters: mkt = QQQ on the trade's side of its VWAP; semis = same for SMH; inplay = first-5-minute volume >= 1.5x its 20-session average or a 2%+ gap; top3 = one of the day's 3 basket stocks with the highest first-5-minute relative volume. A gap through the stop fills at the open, so a few losses are bigger than the stop. Every trade in trades.json.gz; the older R-multiple grid is in backtest.json ("r_grid").
