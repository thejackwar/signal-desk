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
| flushbase | all | 3866 | 67.5 | 32.5 | 0.4 | 1.39 | 5,378 | 67.1 | 0.79 | 1235 | 68.3 | 2.67 | 3,296 |
| flushbase | mkt | 1683 | 67.6 | 32.4 | 0.5 | 1.56 | 2,625 | 66.1 | -0.66 | 520 | 71.0 | 6.52 | 3,391 |
| flushbase | semis | 1642 | 67.7 | 32.3 | 0.5 | 1.65 | 2,710 | 66.7 | 0.08 | 514 | 70.0 | 5.1 | 2,623 |
| flushbase | inplay | 2011 | 68.9 | 31.1 | 0.2 | 3.41 | 6,853 | 68.1 | 2.28 | 718 | 70.2 | 5.43 | 3,902 |
| flushbase | top3 | 365 | 64.7 | 35.3 | 0.8 | -2.79 | -1,018 | 63.9 | -3.85 | 116 | 66.4 | -0.5 | -58 |
| flushbase | mkt+inplay | 881 | 69.2 | 30.8 | 0.1 | 3.94 | 3,471 | 66.8 | 0.29 | 312 | 73.7 | 10.59 | 3,305 |
| flushbase | mkt+top3 | 171 | 64.3 | 35.7 | 0.6 | -3.17 | -542 | 63.1 | -4.88 | 60 | 66.7 | 0.0 | 0 |
| flushbase | semis+inplay | 860 | 70.2 | 29.8 | 0.2 | 5.4 | 4,641 | 66.6 | -0.02 | 300 | 77.0 | 15.51 | 4,652 |
| flushbase (long) | all | 2056 | 67.0 | 33.0 | 0.3 | 0.55 | 1,140 | 67.1 | 0.86 | 665 | 66.6 | -0.08 | -50 |
| flushbase (long) | mkt | 943 | 68.8 | 31.2 | 0.4 | 3.33 | 3,144 | 68.0 | 2.1 | 303 | 70.6 | 5.94 | 1,800 |
| flushbase (short) | all | 1810 | 68.1 | 31.9 | 0.5 | 2.34 | 4,237 | 67.1 | 0.72 | 570 | 70.4 | 5.87 | 3,346 |
| flushbase (short) | mkt | 740 | 66.1 | 33.9 | 0.5 | -0.7 | -519 | 63.9 | -4.03 | 217 | 71.4 | 7.33 | 1,591 |
| retest_abs | all | 855 | 64.7 | 35.3 | 2.8 | -1.69 | -1,441 | 66.0 | 0.24 | 282 | 62.1 | -5.6 | -1,580 |
| retest_abs | mkt | 279 | 63.1 | 36.9 | 3.2 | -3.78 | -1,054 | 64.8 | -1.41 | 80 | 58.8 | -9.66 | -772 |
| retest_abs | semis | 278 | 64.0 | 36.0 | 2.2 | -3.01 | -838 | 62.9 | -4.33 | 73 | 67.1 | 0.7 | 51 |
| retest_abs | inplay | 334 | 68.0 | 32.0 | 1.5 | 2.5 | 833 | 68.8 | 3.68 | 129 | 66.7 | 0.61 | 78 |
| retest_abs | top3 | 73 | 69.9 | 30.1 | 4.1 | 6.72 | 490 | 62.5 | -3.33 | 25 | 84.0 | 26.0 | 650 |
| retest_abs | mkt+inplay | 106 | 67.0 | 33.0 | 0.9 | 1.35 | 143 | 65.7 | -1.4 | 36 | 69.4 | 6.69 | 241 |
| retest_abs | mkt+top3 | 24 | 58.3 | 41.7 | 8.3 | -8.67 | -208 | 47.1 | -24.0 | 7 | 85.7 | 28.57 | 200 |
| retest_abs | semis+inplay | 93 | 72.0 | 28.0 | 0.0 | 8.09 | 752 | 66.7 | 0.03 | 30 | 83.3 | 25.0 | 750 |
| retest_abs (long) | all | 404 | 65.1 | 34.9 | 3.7 | 0.05 | 20 | 66.9 | 2.78 | 129 | 61.2 | -5.78 | -745 |
| retest_abs (long) | mkt | 143 | 67.8 | 32.2 | 4.9 | 4.29 | 614 | 71.0 | 8.29 | 36 | 58.3 | -7.57 | -273 |
| retest_abs (short) | all | 451 | 64.3 | 35.7 | 2.0 | -3.24 | -1,461 | 65.1 | -2.11 | 153 | 62.7 | -5.45 | -834 |
| retest_abs (short) | mkt | 136 | 58.1 | 41.9 | 1.5 | -12.26 | -1,668 | 57.6 | -12.7 | 44 | 59.1 | -11.36 | -500 |
| retest_div | all | 778 | 63.0 | 37.0 | 2.7 | -4.73 | -3,682 | 62.7 | -5.19 | 298 | 63.4 | -4.0 | -1,192 |
| retest_div | mkt | 217 | 63.1 | 36.9 | 1.8 | -5.14 | -1,116 | 63.9 | -4.27 | 70 | 61.4 | -6.98 | -488 |
| retest_div | semis | 210 | 61.4 | 38.6 | 2.4 | -7.44 | -1,563 | 59.7 | -9.78 | 51 | 66.7 | -0.17 | -8 |
| retest_div | inplay | 331 | 66.2 | 33.8 | 1.8 | -0.17 | -57 | 63.5 | -3.94 | 150 | 69.3 | 4.38 | 657 |
| retest_div | top3 | 63 | 71.4 | 28.6 | 3.2 | 7.05 | 444 | 68.8 | 3.74 | 31 | 74.2 | 10.47 | 325 |
| retest_div | mkt+inplay | 97 | 62.9 | 37.1 | 2.1 | -5.52 | -535 | 61.3 | -7.83 | 35 | 65.7 | -1.43 | -50 |
| retest_div | mkt+top3 | 27 | 74.1 | 25.9 | 3.7 | 11.84 | 320 | 68.8 | 4.36 | 11 | 81.8 | 22.73 | 250 |
| retest_div | semis+inplay | 78 | 59.0 | 41.0 | 2.6 | -11.37 | -887 | 52.8 | -20.51 | 25 | 72.0 | 8.0 | 200 |
| retest_div (long) | all | 395 | 63.0 | 37.0 | 2.0 | -4.85 | -1,917 | 62.4 | -6.37 | 161 | 64.0 | -2.64 | -426 |
| retest_div (long) | mkt | 116 | 59.5 | 40.5 | 2.6 | -10.45 | -1,212 | 61.0 | -8.82 | 34 | 55.9 | -14.36 | -488 |
| retest_div (short) | all | 383 | 62.9 | 37.1 | 3.4 | -4.61 | -1,764 | 63.0 | -4.06 | 137 | 62.8 | -5.6 | -767 |
| retest_div (short) | mkt | 101 | 67.3 | 32.7 | 1.0 | 0.95 | 96 | 67.7 | 1.47 | 36 | 66.7 | 0.0 | 0 |
| cvdbase | all | 7576 | 64.8 | 35.2 | 4.6 | -1.1 | -8,365 | 65.3 | -0.4 | 2489 | 63.8 | -2.54 | -6,332 |
| cvdbase | mkt | 4706 | 64.9 | 35.1 | 4.5 | -0.98 | -4,597 | 64.4 | -1.6 | 1605 | 65.8 | 0.23 | 377 |
| cvdbase | semis | 4585 | 63.5 | 36.4 | 4.2 | -3.04 | -13,934 | 63.2 | -3.47 | 1561 | 64.3 | -2.21 | -3,448 |
| cvdbase | inplay | 2901 | 66.2 | 33.8 | 2.0 | 0.04 | 105 | 66.8 | 1.19 | 1074 | 65.2 | -1.92 | -2,064 |
| cvdbase | top3 | 616 | 64.3 | 35.7 | 2.4 | -2.68 | -1,652 | 63.5 | -3.44 | 202 | 65.8 | -1.12 | -227 |
| cvdbase | mkt+inplay | 1787 | 65.9 | 34.0 | 1.6 | -0.52 | -927 | 65.1 | -1.27 | 683 | 67.2 | 0.69 | 474 |
| cvdbase | mkt+top3 | 375 | 65.6 | 34.4 | 2.9 | -0.72 | -271 | 63.8 | -3.02 | 129 | 69.0 | 3.66 | 472 |
| cvdbase | semis+inplay | 1777 | 65.0 | 34.9 | 1.6 | -1.97 | -3,499 | 64.1 | -3.02 | 681 | 66.5 | -0.28 | -194 |
| cvdbase (long) | all | 3788 | 64.5 | 35.5 | 4.4 | -1.56 | -5,911 | 66.0 | 0.61 | 1327 | 61.7 | -5.59 | -7,423 |
| cvdbase (long) | mkt | 2515 | 64.9 | 35.1 | 4.8 | -0.87 | -2,183 | 65.2 | -0.4 | 888 | 64.3 | -1.72 | -1,526 |
| cvdbase (short) | all | 3788 | 65.1 | 34.9 | 4.8 | -0.65 | -2,454 | 64.6 | -1.35 | 1162 | 66.2 | 0.94 | 1,091 |
| cvdbase (short) | mkt | 2191 | 64.9 | 35.1 | 4.1 | -1.1 | -2,413 | 63.5 | -2.93 | 717 | 67.6 | 2.65 | 1,903 |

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
| flushbase | close at +$50 | 3866 | 67.5 | 50.0 | 1.39 | 5,378 | 0.0 | - | 2.67 | 3,296 |
| flushbase | run: candles+CVD+room, floor +$50 | 3866 | 67.0 | 49.6 | 0.79 | 3,068 | 46.4 | 48.7 | 1.81 | 2,238 |
| flushbase | run: candles+CVD+room, floor +$25 | 3866 | 67.0 | 49.8 | 0.97 | 3,733 | 46.4 | 49.1 | 2.17 | 2,679 |
| flushbase | run: candles+room, floor +$50 | 3866 | 66.9 | 49.7 | 0.77 | 2,970 | 59.0 | 48.9 | 1.36 | 1,674 |
| flushbase | run: candles+room, floor +$25 | 3866 | 66.9 | 49.9 | 0.96 | 3,709 | 59.0 | 49.3 | 2.24 | 2,766 |
| retest_abs | close at +$50 | 855 | 64.7 | 49.7 | -1.69 | -1,441 | 0.0 | - | -5.6 | -1,580 |
| retest_abs | run: candles+CVD+room, floor +$50 | 855 | 64.7 | 49.4 | -1.87 | -1,599 | 36.0 | 49.5 | -5.42 | -1,529 |
| retest_abs | run: candles+CVD+room, floor +$25 | 855 | 64.7 | 49.5 | -1.84 | -1,575 | 36.0 | 49.6 | -5.07 | -1,431 |
| retest_abs | run: candles+room, floor +$50 | 855 | 64.4 | 49.6 | -1.89 | -1,618 | 49.9 | 49.6 | -5.03 | -1,418 |
| retest_abs | run: candles+room, floor +$25 | 855 | 64.4 | 49.3 | -2.07 | -1,768 | 49.9 | 49.2 | -5.17 | -1,458 |
| retest_div | close at +$50 | 778 | 63.0 | 49.7 | -4.73 | -3,682 | 0.0 | - | -4.0 | -1,192 |
| retest_div | run: candles+CVD+room, floor +$50 | 778 | 62.7 | 49.8 | -4.82 | -3,749 | 43.8 | 49.8 | -4.19 | -1,249 |
| retest_div | run: candles+CVD+room, floor +$25 | 778 | 62.7 | 49.0 | -5.32 | -4,136 | 43.8 | 48.7 | -3.99 | -1,188 |
| retest_div | run: candles+room, floor +$50 | 778 | 62.7 | 49.5 | -4.99 | -3,881 | 52.2 | 49.5 | -3.8 | -1,133 |
| retest_div | run: candles+room, floor +$25 | 778 | 62.7 | 48.2 | -5.81 | -4,518 | 52.2 | 47.9 | -3.95 | -1,177 |
| cvdbase | close at +$50 | 7576 | 64.8 | 49.4 | -1.1 | -8,365 | 0.0 | - | -2.54 | -6,332 |
| cvdbase | run: candles+CVD+room, floor +$50 | 7576 | 64.5 | 49.9 | -0.95 | -7,221 | 50.0 | 50.3 | -2.2 | -5,472 |
| cvdbase | run: candles+CVD+room, floor +$25 | 7576 | 64.5 | 50.2 | -0.79 | -5,961 | 50.0 | 50.6 | -2.37 | -5,890 |
| cvdbase | run: candles+room, floor +$50 | 7576 | 64.5 | 50.0 | -0.9 | -6,812 | 54.8 | 50.4 | -2.14 | -5,329 |
| cvdbase | run: candles+room, floor +$25 | 7576 | 64.5 | 50.2 | -0.75 | -5,653 | 54.8 | 50.7 | -2.27 | -5,652 |
| pullback short top3 | close at +$50 | 228 | 70.6 | 50.1 | 6.4 | 1,460 | 0.0 | - | 8.23 | 650 |
| pullback short top3 | run: candles+CVD+room, floor +$50 | 228 | 69.7 | 50.1 | 5.69 | 1,298 | 34.6 | 48.0 | 8.16 | 645 |
| pullback short top3 | run: candles+CVD+room, floor +$25 | 228 | 69.7 | 48.0 | 4.25 | 969 | 34.6 | 43.8 | 6.95 | 549 |
| pullback short top3 | run: candles+room, floor +$50 | 228 | 69.7 | 49.9 | 5.6 | 1,277 | 54.4 | 48.5 | 7.32 | 578 |
| pullback short top3 | run: candles+room, floor +$25 | 228 | 69.7 | 49.0 | 4.91 | 1,120 | 54.4 | 47.3 | 4.71 | 372 |

How held trades ended: run: candles+CVD+room, floor +$50: floor 8549, level 596, momentum 627, time 5; run: candles+CVD+room, floor +$25: floor 3427, level 1456, momentum 4880, time 14; run: candles+room, floor +$50: floor 10131, level 727, momentum 737, time 5; run: candles+room, floor +$25: floor 4193, level 1738, momentum 5655, time 14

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
| flushbase | long|inplay | 666 | 69.8 | 4.78 | 381 | 65.9 | -1.17 | -446 |
| retest_abs | long|inplay | 92 | 72.8 | 10.85 | 63 | 63.5 | -3.3 | -208 |
| retest_div | short|mkt | 65 | 67.7 | 1.47 | 36 | 66.7 | 0.0 | 0 |
| cvdbase | long|inplay | 901 | 70.3 | 6.26 | 600 | 63.3 | -5.03 | -3,016 |

## Per stock (every setup, all sessions)

| Stock | Trades | Win % | Loss % | Avg $ | Total $ |
|---|---|---|---|---|---|
| CRWD | 604 | 70.4 | 29.6 | 5.68 | 3,432 |
| AVGO | 686 | 68.5 | 31.5 | 4.63 | 3,180 |
| META | 721 | 68.8 | 31.2 | 4.44 | 3,198 |
| HPE | 597 | 68.8 | 31.2 | 3.64 | 2,172 |
| AMAT | 670 | 68.1 | 31.9 | 3.21 | 2,153 |
| COHR | 524 | 68.3 | 31.7 | 2.7 | 1,415 |
| STX | 601 | 68.1 | 31.9 | 2.32 | 1,393 |
| ORCL | 723 | 67.9 | 32.1 | 2.09 | 1,512 |
| WDC | 621 | 67.5 | 32.5 | 1.5 | 933 |
| AMZN | 660 | 63.0 | 36.8 | 1.49 | 985 |
| AMD | 715 | 66.9 | 33.1 | 0.99 | 705 |
| APP | 692 | 67.2 | 32.8 | 0.87 | 604 |
| DELL | 639 | 66.7 | 33.3 | 0.13 | 82 |
| NVDA | 708 | 64.0 | 35.9 | -0.29 | -203 |
| KLAC | 573 | 66.1 | 33.9 | -0.32 | -186 |
| VST | 714 | 65.3 | 34.7 | -1.31 | -937 |
| TSLA | 782 | 63.9 | 36.1 | -1.4 | -1,096 |
| GLW | 687 | 65.5 | 34.5 | -1.6 | -1,098 |
| INTC | 676 | 65.2 | 34.8 | -1.9 | -1,282 |
| SMCI | 643 | 65.3 | 34.7 | -1.91 | -1,230 |
| PLTR | 699 | 65.1 | 34.9 | -1.93 | -1,352 |
| MRVL | 626 | 65.3 | 34.7 | -2.0 | -1,251 |
| VRT | 677 | 65.0 | 35.0 | -2.12 | -1,432 |
| ANET | 744 | 64.4 | 35.6 | -2.19 | -1,629 |
| SNDK | 464 | 65.1 | 34.9 | -2.23 | -1,036 |
| QCOM | 721 | 64.9 | 35.1 | -2.26 | -1,627 |
| MSFT | 647 | 60.0 | 40.0 | -2.36 | -1,529 |
| MU | 762 | 64.0 | 36.0 | -2.92 | -2,223 |
| CEG | 728 | 63.9 | 36.1 | -3.28 | -2,387 |
| LRCX | 684 | 64.0 | 36.0 | -3.65 | -2,498 |
| NOW | 671 | 63.2 | 36.8 | -4.5 | -3,023 |
| GOOGL | 667 | 58.2 | 41.8 | -5.87 | -3,915 |

## By month (all filters off)

| Month | pullback win % / total $ | orb win % / total $ | absorption win % / total $ | levelbreak win % / total $ | flushbase win % / total $ | retest_abs win % / total $ | retest_div win % / total $ | cvdbase win % / total $ |
|---|---|---|---|---|---|---|---|---|
| 2026-05 | 56.3 / -1,099 | 76.9 / 200 | 72.7 / 100 | 84.0 / 837 | 66.2 / -48 | 60.0 / -198 | 80.0 / 100 | 67.2 / 361 |
| 2026-06 | 65.1 / -1,750 | 69.2 / 432 | 63.9 / -450 | 64.3 / -498 | 67.0 / 425 | 67.5 / 264 | 67.4 / 174 | 66.0 / -58 |
| 2026-07 | 68.1 / 2,660 | 70.5 / 609 | 75.2 / 1,739 | 66.8 / 428 | 66.2 / -441 | 67.7 / 247 | 67.4 / 148 | 65.6 / -1,179 |
| 2026-08 | 68.2 / 3,549 | 68.4 / 298 | 67.1 / 221 | 60.4 / -1,729 | 66.5 / 30 | 61.4 / -616 | 52.3 / -2,139 | 65.2 / 61 |
| 2026-09 | 60.9 / -5,059 | 60.8 / -958 | 72.2 / 724 | 65.0 / 361 | 70.6 / 3,149 | 69.3 / 829 | 60.3 / -851 | 63.6 / -2,594 |
| 2026-10 | 67.5 / 2,843 | 64.3 / -286 | 52.2 / -1,950 | 68.3 / 2,107 | 66.5 / 120 | 60.9 / -1,117 | 68.0 / 369 | 63.1 / -3,757 |
| 2026-11 | 61.6 / -4,836 | 75.0 / 700 | 65.1 / -308 | 70.7 / 1,056 | 68.8 / 2,142 | 61.1 / -850 | 59.2 / -1,482 | 65.6 / -1,200 |

## CVD context rules (4 Dec 2026, after the SNDK pullback short of 3 Dec)

Each rule SKIPS a signal. absorbed = price moved 0.3%+ against the trade off the last 10 minutes' extreme while CVD went WITH the trade (short: price up off the low while CVD falls = sellers absorbed). flow_corr = correlation of 1-minute price change with 1-minute delta over 15 min. sess_vw = share of the session's closes on the trade's side of VWAP. vw30 = VWAP rising (long) / falling (short) over 30 min. A rule is worth keeping only if it lifts the avg $ in BOTH periods.

| Cell | Rule | Kept | Kept win % | Kept avg $ | First part kept / avg $ | Unseen kept / avg $ | Skipped | Skipped win % | Skipped avg $ |
|---|---|---|---|---|---|---|---|---|---|
| pullback short top3 (tier A) | none | 228 | 70.6 | 6.4 | 149 / 5.43 | 79 / 8.23 | 0 | - | - |
| pullback short top3 (tier A) | not absorbed | 200 | 70.0 | 5.49 | 132 / 3.02 | 68 / 10.29 | 28 | 75.0 | 12.89 |
| pullback short top3 (tier A) | flow_corr >= 0 | 222 | 70.7 | 6.58 | 145 / 6.27 | 77 / 7.14 | 6 | 66.7 | 0.0 |
| pullback short top3 (tier A) | flow_corr >= 0.2 | 207 | 71.0 | 7.05 | 136 / 6.69 | 71 / 7.75 | 21 | 66.7 | 0.0 |
| pullback short top3 (tier A) | sess_vw >= 50% | 167 | 68.9 | 3.65 | 110 / 5.54 | 57 / 0.0 | 61 | 75.4 | 13.94 |
| pullback short top3 (tier A) | vw30 with trade | 172 | 68.0 | 2.31 | 112 / 0.88 | 60 / 5.0 | 56 | 78.6 | 18.96 |
| pullback short top3 (tier A) | session CVD with trade | 112 | 70.5 | 6.78 | 75 / 5.46 | 37 / 9.46 | 116 | 70.7 | 6.03 |
| pullback short top3 (tier A) | not absorbed + sess_vw >= 50% | 143 | 67.8 | 2.08 | 96 / 3.63 | 47 / -1.06 | 85 | 75.3 | 13.67 |
| pullback short top3 (tier A) | not absorbed + flow_corr >= 0 | 195 | 69.7 | 5.12 | 129 / 3.09 | 66 / 9.09 | 33 | 75.8 | 13.97 |
| pullback short top3 (tier A) | all three | 141 | 68.1 | 2.47 | 94 / 4.24 | 47 / -1.06 | 87 | 74.7 | 12.78 |
| levelbreak VWAP long (tier A) | none | 417 | 68.6 | 5.58 | 280 / 2.87 | 137 / 11.11 | 0 | - | - |
| levelbreak VWAP long (tier A) | not absorbed | 417 | 68.6 | 5.58 | 280 / 2.87 | 137 / 11.11 | 0 | - | - |
| levelbreak VWAP long (tier A) | flow_corr >= 0 | 408 | 69.1 | 6.44 | 276 / 3.82 | 132 / 11.91 | 9 | 44.4 | -33.33 |
| levelbreak VWAP long (tier A) | flow_corr >= 0.2 | 391 | 69.1 | 5.85 | 266 / 2.99 | 125 / 11.92 | 26 | 61.5 | 1.59 |
| levelbreak VWAP long (tier A) | sess_vw >= 50% | 364 | 68.7 | 5.63 | 245 / 2.47 | 119 / 12.14 | 53 | 67.9 | 5.24 |
| levelbreak VWAP long (tier A) | vw30 with trade | 399 | 70.2 | 8.09 | 266 / 5.47 | 133 / 13.33 | 18 | 33.3 | -50.0 |
| levelbreak VWAP long (tier A) | session CVD with trade | 304 | 68.8 | 5.1 | 203 / 0.52 | 101 / 14.3 | 113 | 68.1 | 6.89 |
| levelbreak VWAP long (tier A) | not absorbed + sess_vw >= 50% | 364 | 68.7 | 5.63 | 245 / 2.47 | 119 / 12.14 | 53 | 67.9 | 5.24 |
| levelbreak VWAP long (tier A) | not absorbed + flow_corr >= 0 | 408 | 69.1 | 6.44 | 276 / 3.82 | 132 / 11.91 | 9 | 44.4 | -33.33 |
| levelbreak VWAP long (tier A) | all three | 356 | 69.4 | 6.74 | 241 / 3.55 | 115 / 13.43 | 61 | 63.9 | -1.18 |
| flushbase absorbed (tier A) | none | 649 | 70.0 | 5.24 | 426 / 4.92 | 223 / 5.86 | 0 | - | - |
| flushbase absorbed (tier A) | not absorbed | 644 | 70.0 | 5.36 | 425 / 4.82 | 219 / 6.42 | 5 | 60.0 | -10.0 |
| flushbase absorbed (tier A) | flow_corr >= 0 | 608 | 69.2 | 4.2 | 402 / 4.47 | 206 / 3.67 | 41 | 80.5 | 20.73 |
| flushbase absorbed (tier A) | flow_corr >= 0.2 | 549 | 69.0 | 3.92 | 371 / 3.5 | 178 / 4.81 | 100 | 75.0 | 12.5 |
| flushbase absorbed (tier A) | sess_vw >= 50% | 39 | 74.4 | 13.54 | 21 / 7.14 | 18 / 21.0 | 610 | 69.7 | 4.71 |
| flushbase absorbed (tier A) | vw30 with trade | 44 | 86.4 | 29.55 | 24 / 25.0 | 20 / 35.0 | 605 | 68.8 | 3.48 |
| flushbase absorbed (tier A) | session CVD with trade | 74 | 74.3 | 12.36 | 44 / 13.93 | 30 / 10.05 | 575 | 69.4 | 4.33 |
| flushbase absorbed (tier A) | not absorbed + sess_vw >= 50% | 38 | 73.7 | 12.58 | 20 / 5.0 | 18 / 21.0 | 611 | 69.7 | 4.79 |
| flushbase absorbed (tier A) | not absorbed + flow_corr >= 0 | 604 | 69.4 | 4.39 | 401 / 4.36 | 203 / 4.46 | 45 | 77.8 | 16.67 |
| flushbase absorbed (tier A) | all three | 34 | 70.6 | 8.18 | 19 / 2.63 | 15 / 15.2 | 615 | 69.9 | 5.08 |
| pullback long | none | 2579 | 65.1 | -0.93 | 1770 / 0.08 | 809 / -3.15 | 0 | - | - |
| pullback long | not absorbed | 2305 | 65.0 | -0.98 | 1580 / -0.29 | 725 / -2.48 | 274 | 65.7 | -0.54 |
| pullback long | flow_corr >= 0 | 2482 | 65.0 | -1.07 | 1718 / -0.01 | 764 / -3.45 | 97 | 67.0 | 2.52 |
| pullback long | flow_corr >= 0.2 | 2289 | 65.1 | -0.86 | 1596 / -0.26 | 693 / -2.23 | 290 | 64.8 | -1.51 |
| pullback long | sess_vw >= 50% | 2002 | 64.5 | -2.11 | 1387 / -1.53 | 615 / -3.42 | 577 | 67.2 | 3.16 |
| pullback long | vw30 with trade | 1967 | 65.4 | -0.53 | 1352 / -0.25 | 615 / -1.13 | 612 | 64.2 | -2.23 |
| pullback long | session CVD with trade | 1422 | 66.1 | 0.64 | 995 / 1.13 | 427 / -0.48 | 1157 | 63.9 | -2.87 |
| pullback long | not absorbed + sess_vw >= 50% | 1762 | 64.1 | -2.59 | 1217 / -2.59 | 545 / -2.58 | 817 | 67.2 | 2.64 |
| pullback long | not absorbed + flow_corr >= 0 | 2220 | 64.9 | -1.19 | 1536 / -0.43 | 684 / -2.9 | 359 | 66.3 | 0.69 |
| pullback long | all three | 1699 | 64.0 | -2.73 | 1184 / -2.79 | 515 / -2.61 | 880 | 67.2 | 2.55 |
| pullback short | none | 2695 | 65.4 | -0.48 | 1795 / -0.65 | 900 / -0.15 | 0 | - | - |
| pullback short | not absorbed | 2398 | 65.4 | -0.39 | 1604 / -1.13 | 794 / 1.09 | 297 | 65.7 | -1.19 |
| pullback short | flow_corr >= 0 | 2585 | 65.8 | -0.04 | 1728 / -0.27 | 857 / 0.42 | 110 | 57.3 | -10.88 |
| pullback short | flow_corr >= 0.2 | 2384 | 65.9 | 0.16 | 1593 / 0.02 | 791 / 0.45 | 311 | 62.1 | -5.37 |
| pullback short | sess_vw >= 50% | 2177 | 64.8 | -1.24 | 1433 / -0.53 | 744 / -2.62 | 518 | 68.0 | 2.72 |
| pullback short | vw30 with trade | 2140 | 65.1 | -0.71 | 1415 / -0.59 | 725 / -0.96 | 555 | 66.5 | 0.42 |
| pullback short | session CVD with trade | 1530 | 66.5 | 1.37 | 1037 / 2.7 | 493 / -1.41 | 1165 | 64.0 | -2.91 |
| pullback short | not absorbed + sess_vw >= 50% | 1923 | 64.8 | -1.04 | 1274 / -0.9 | 649 / -1.31 | 772 | 66.8 | 0.91 |
| pullback short | not absorbed + flow_corr >= 0 | 2308 | 65.9 | 0.29 | 1549 / -0.52 | 759 / 1.93 | 387 | 62.5 | -5.04 |
| pullback short | all three | 1858 | 65.2 | -0.55 | 1229 / -0.5 | 629 / -0.65 | 837 | 65.8 | -0.32 |
| orb long | none | 284 | 67.3 | 0.82 | 201 / 2.16 | 83 / -2.41 | 0 | - | - |
| orb long | not absorbed | 271 | 66.8 | 0.13 | 193 / 2.51 | 78 / -5.77 | 13 | 76.9 | 15.38 |
| orb long | flow_corr >= 0 | 280 | 67.1 | 0.66 | 198 / 2.19 | 82 / -3.04 | 4 | 75.0 | 12.5 |
| orb long | flow_corr >= 0.2 | 269 | 66.9 | 0.31 | 192 / 2.26 | 77 / -4.54 | 15 | 73.3 | 10.0 |
| orb long | sess_vw >= 50% | 226 | 66.4 | -0.3 | 159 / 0.2 | 67 / -1.49 | 58 | 70.7 | 5.19 |
| orb long | vw30 with trade | 202 | 71.3 | 7.09 | 146 / 7.07 | 56 / 7.15 | 82 | 57.3 | -14.62 |
| orb long | session CVD with trade | 284 | 67.3 | 0.82 | 201 / 2.16 | 83 / -2.41 | 0 | - | - |
| orb long | not absorbed + sess_vw >= 50% | 213 | 65.7 | -1.25 | 151 / 0.55 | 62 / -5.64 | 71 | 71.8 | 7.06 |
| orb long | not absorbed + flow_corr >= 0 | 267 | 66.7 | -0.06 | 190 / 2.55 | 77 / -6.49 | 17 | 76.5 | 14.71 |
| orb long | all three | 210 | 65.7 | -1.27 | 149 / 0.89 | 61 / -6.55 | 74 | 71.6 | 6.77 |
| orb short | none | 322 | 67.4 | 2.36 | 223 / 4.25 | 99 / -1.88 | 0 | - | - |
| orb short | not absorbed | 304 | 68.1 | 3.49 | 212 / 4.71 | 92 / 0.69 | 18 | 55.6 | -16.67 |
| orb short | flow_corr >= 0 | 316 | 67.4 | 2.42 | 218 / 3.91 | 98 / -0.88 | 6 | 66.7 | -0.64 |
| orb short | flow_corr >= 0.2 | 300 | 68.3 | 3.88 | 210 / 4.29 | 90 / 2.93 | 22 | 54.5 | -18.36 |
| orb short | sess_vw >= 50% | 249 | 67.5 | 2.86 | 173 / 5.77 | 76 / -3.77 | 73 | 67.1 | 0.68 |
| orb short | vw30 with trade | 232 | 68.1 | 3.94 | 158 / 9.19 | 74 / -7.25 | 90 | 65.6 | -1.71 |
| orb short | session CVD with trade | 322 | 67.4 | 2.36 | 223 / 4.25 | 99 / -1.88 | 0 | - | - |
| orb short | not absorbed + sess_vw >= 50% | 232 | 68.5 | 4.57 | 163 / 6.73 | 69 / -0.53 | 90 | 64.4 | -3.33 |
| orb short | not absorbed + flow_corr >= 0 | 298 | 68.1 | 3.57 | 207 / 4.35 | 91 / 1.8 | 24 | 58.3 | -12.66 |
| orb short | all three | 227 | 68.7 | 4.91 | 159 / 6.61 | 68 / 0.94 | 95 | 64.2 | -3.72 |
| absorption long | none | 357 | 65.5 | -1.75 | 217 / 3.61 | 140 / -10.05 | 0 | - | - |
| absorption long | not absorbed | 195 | 68.7 | 2.71 | 128 / 8.48 | 67 / -8.32 | 162 | 61.7 | -7.11 |
| absorption long | flow_corr >= 0 | 341 | 64.8 | -2.86 | 207 / 3.54 | 134 / -12.74 | 16 | 81.2 | 21.94 |
| absorption long | flow_corr >= 0.2 | 319 | 64.9 | -2.63 | 196 / 4.18 | 123 / -13.48 | 38 | 71.1 | 5.64 |
| absorption long | sess_vw >= 50% | 42 | 61.9 | -7.14 | 25 / 2.0 | 17 / -20.59 | 315 | 66.0 | -1.03 |
| absorption long | vw30 with trade | 44 | 63.6 | -4.74 | 27 / 5.56 | 17 / -21.09 | 313 | 65.8 | -1.33 |
| absorption long | session CVD with trade | 213 | 64.8 | -2.79 | 131 / 4.3 | 82 / -14.13 | 144 | 66.7 | -0.2 |
| absorption long | not absorbed + sess_vw >= 50% | 19 | 68.4 | 2.63 | 13 / 15.38 | 6 / -25.0 | 338 | 65.4 | -1.99 |
| absorption long | not absorbed + flow_corr >= 0 | 189 | 68.3 | 2.0 | 123 / 8.01 | 66 / -9.21 | 168 | 62.5 | -5.96 |
| absorption long | all three | 18 | 66.7 | 0.0 | 12 / 12.5 | 6 / -25.0 | 339 | 65.5 | -1.84 |
| absorption short | none | 277 | 67.5 | 2.52 | 188 / 6.92 | 89 / -6.76 | 0 | - | - |
| absorption short | not absorbed | 168 | 64.9 | -1.01 | 115 / 5.06 | 53 / -14.17 | 109 | 71.6 | 7.96 |
| absorption short | flow_corr >= 0 | 264 | 67.0 | 1.89 | 183 / 6.56 | 81 / -8.66 | 13 | 76.9 | 15.38 |
| absorption short | flow_corr >= 0.2 | 235 | 66.8 | 1.81 | 162 / 7.41 | 73 / -10.63 | 42 | 71.4 | 6.54 |
| absorption short | sess_vw >= 50% | 32 | 71.9 | 13.39 | 18 / 34.91 | 14 / -14.29 | 245 | 66.9 | 1.11 |
| absorption short | vw30 with trade | 30 | 73.3 | 13.88 | 14 / 15.47 | 16 / 12.5 | 247 | 66.8 | 1.14 |
| absorption short | session CVD with trade | 166 | 69.3 | 4.64 | 103 / 10.4 | 63 / -4.76 | 111 | 64.9 | -0.64 |
| absorption short | not absorbed + sess_vw >= 50% | 21 | 66.7 | 5.75 | 11 / 33.71 | 10 / -25.0 | 256 | 67.6 | 2.26 |
| absorption short | not absorbed + flow_corr >= 0 | 163 | 64.4 | -1.65 | 112 / 5.2 | 51 / -16.69 | 114 | 71.9 | 8.49 |
| absorption short | all three | 20 | 65.0 | 3.54 | 11 / 33.71 | 9 / -33.33 | 257 | 67.7 | 2.44 |
| levelbreak long | none | 835 | 65.5 | 1.32 | 569 / 0.86 | 266 / 2.31 | 0 | - | - |
| levelbreak long | not absorbed | 835 | 65.5 | 1.32 | 569 / 0.86 | 266 / 2.31 | 0 | - | - |
| levelbreak long | flow_corr >= 0 | 818 | 65.9 | 1.88 | 559 / 1.2 | 259 / 3.34 | 17 | 47.1 | -25.47 |
| levelbreak long | flow_corr >= 0.2 | 787 | 65.7 | 1.45 | 540 / 1.13 | 247 / 2.15 | 48 | 62.5 | -0.85 |
| levelbreak long | sess_vw >= 50% | 612 | 64.9 | -0.01 | 417 / -1.56 | 195 / 3.31 | 223 | 67.3 | 4.96 |
| levelbreak long | vw30 with trade | 675 | 66.7 | 2.96 | 453 / 2.53 | 222 / 3.85 | 160 | 60.6 | -5.61 |
| levelbreak long | session CVD with trade | 568 | 65.5 | 0.49 | 387 / -0.37 | 181 / 2.34 | 267 | 65.5 | 3.08 |
| levelbreak long | not absorbed + sess_vw >= 50% | 612 | 64.9 | -0.01 | 417 / -1.56 | 195 / 3.31 | 223 | 67.3 | 4.96 |
| levelbreak long | not absorbed + flow_corr >= 0 | 818 | 65.9 | 1.88 | 559 / 1.2 | 259 / 3.34 | 17 | 47.1 | -25.47 |
| levelbreak long | all three | 602 | 65.3 | 0.66 | 411 / -0.85 | 191 / 3.91 | 233 | 66.1 | 3.03 |
| levelbreak short | none | 902 | 65.9 | 1.62 | 627 / -1.17 | 275 / 7.98 | 0 | - | - |
| levelbreak short | not absorbed | 902 | 65.9 | 1.62 | 627 / -1.17 | 275 / 7.98 | 0 | - | - |
| levelbreak short | flow_corr >= 0 | 885 | 66.0 | 1.81 | 613 / -0.87 | 272 / 7.83 | 17 | 58.8 | -8.1 |
| levelbreak short | flow_corr >= 0.2 | 843 | 67.0 | 3.07 | 585 / 0.57 | 258 / 8.75 | 59 | 49.2 | -19.14 |
| levelbreak short | sess_vw >= 50% | 690 | 65.5 | 0.99 | 473 / 0.51 | 217 / 2.04 | 212 | 67.0 | 3.66 |
| levelbreak short | vw30 with trade | 735 | 65.6 | 1.22 | 510 / 0.19 | 225 / 3.56 | 167 | 67.1 | 3.37 |
| levelbreak short | session CVD with trade | 626 | 66.6 | 2.94 | 439 / 0.69 | 187 / 8.24 | 276 | 64.1 | -1.39 |
| levelbreak short | not absorbed + sess_vw >= 50% | 690 | 65.5 | 0.99 | 473 / 0.51 | 217 / 2.04 | 212 | 67.0 | 3.66 |
| levelbreak short | not absorbed + flow_corr >= 0 | 885 | 66.0 | 1.81 | 613 / -0.87 | 272 / 7.83 | 17 | 58.8 | -8.1 |
| levelbreak short | all three | 675 | 65.8 | 1.37 | 461 / 1.17 | 214 / 1.78 | 227 | 66.1 | 2.37 |
| flushbase long | none | 2056 | 67.0 | 0.55 | 1391 / 0.86 | 665 / -0.08 | 0 | - | - |
| flushbase long | not absorbed | 1896 | 66.8 | 0.34 | 1293 / 0.84 | 603 / -0.75 | 160 | 68.8 | 3.14 |
| flushbase long | flow_corr >= 0 | 1979 | 66.7 | 0.14 | 1343 / 0.44 | 636 / -0.47 | 77 | 74.0 | 11.09 |
| flushbase long | flow_corr >= 0.2 | 1860 | 66.5 | -0.14 | 1266 / -0.44 | 594 / 0.51 | 196 | 71.4 | 7.15 |
| flushbase long | sess_vw >= 50% | 117 | 70.9 | 6.41 | 77 / 3.25 | 40 / 12.51 | 1939 | 66.7 | 0.2 |
| flushbase long | vw30 with trade | 112 | 75.9 | 13.84 | 85 / 12.94 | 27 / 16.67 | 1944 | 66.5 | -0.21 |
| flushbase long | session CVD with trade | 658 | 65.3 | -1.79 | 414 / -1.89 | 244 / -1.64 | 1398 | 67.7 | 1.66 |
| flushbase long | not absorbed + sess_vw >= 50% | 108 | 70.4 | 5.56 | 73 / 2.74 | 35 / 11.44 | 1948 | 66.8 | 0.28 |
| flushbase long | not absorbed + flow_corr >= 0 | 1825 | 66.6 | -0.04 | 1248 / 0.51 | 577 / -1.22 | 231 | 70.1 | 5.22 |
| flushbase long | all three | 104 | 70.2 | 5.29 | 71 / 3.52 | 33 / 9.1 | 1952 | 66.8 | 0.3 |
| flushbase short | none | 1810 | 68.1 | 2.34 | 1240 / 0.72 | 570 / 5.87 | 0 | - | - |
| flushbase short | not absorbed | 1706 | 67.9 | 1.98 | 1172 / 0.16 | 534 / 5.99 | 104 | 72.1 | 8.21 |
| flushbase short | flow_corr >= 0 | 1749 | 67.9 | 1.93 | 1199 / 0.24 | 550 / 5.63 | 61 | 75.4 | 14.05 |
| flushbase short | flow_corr >= 0.2 | 1657 | 67.4 | 1.2 | 1147 / -0.32 | 510 / 4.62 | 153 | 75.8 | 14.69 |
| flushbase short | sess_vw >= 50% | 107 | 65.4 | -1.1 | 73 / -13.7 | 34 / 25.94 | 1703 | 68.3 | 2.56 |
| flushbase short | vw30 with trade | 108 | 73.1 | 9.76 | 64 / -3.91 | 44 / 29.63 | 1702 | 67.8 | 1.87 |
| flushbase short | session CVD with trade | 610 | 69.2 | 3.91 | 390 / 1.8 | 220 / 7.63 | 1200 | 67.6 | 1.55 |
| flushbase short | not absorbed + sess_vw >= 50% | 99 | 62.6 | -5.23 | 67 / -19.4 | 32 / 24.43 | 1711 | 68.4 | 2.78 |
| flushbase short | not absorbed + flow_corr >= 0 | 1652 | 67.6 | 1.47 | 1135 / -0.33 | 517 / 5.41 | 158 | 74.1 | 11.46 |
| flushbase short | all three | 95 | 61.1 | -7.56 | 66 / -20.45 | 29 / 21.79 | 1715 | 68.5 | 2.89 |
| retest_abs long | none | 404 | 65.1 | 0.05 | 275 / 2.78 | 129 / -5.78 | 0 | - | - |
| retest_abs long | not absorbed | 380 | 64.7 | -0.35 | 258 / 2.58 | 122 / -6.55 | 24 | 70.8 | 6.41 |
| retest_abs long | flow_corr >= 0 | 387 | 65.1 | 0.18 | 261 / 3.12 | 126 / -5.92 | 17 | 64.7 | -2.94 |
| retest_abs long | flow_corr >= 0.2 | 355 | 65.4 | 0.51 | 241 / 2.6 | 114 / -3.91 | 49 | 63.3 | -3.29 |
| retest_abs long | sess_vw >= 50% | 90 | 66.7 | 0.03 | 63 / 0.05 | 27 / 0.0 | 314 | 64.6 | 0.06 |
| retest_abs long | vw30 with trade | 79 | 67.1 | 2.96 | 54 / -4.92 | 25 / 20.0 | 325 | 64.6 | -0.66 |
| retest_abs long | session CVD with trade | 50 | 66.0 | 2.07 | 35 / -1.33 | 15 / 10.0 | 354 | 65.0 | -0.24 |
| retest_abs long | not absorbed + sess_vw >= 50% | 87 | 67.8 | 1.76 | 60 / 2.55 | 27 / 0.0 | 317 | 64.4 | -0.42 |
| retest_abs long | not absorbed + flow_corr >= 0 | 366 | 65.0 | 0.18 | 246 / 3.32 | 120 / -6.24 | 38 | 65.8 | -1.21 |
| retest_abs long | all three | 82 | 68.3 | 2.47 | 56 / 4.52 | 26 / -1.92 | 322 | 64.3 | -0.57 |
| retest_abs short | none | 451 | 64.3 | -3.24 | 298 / -2.11 | 153 / -5.45 | 0 | - | - |
| retest_abs short | not absorbed | 417 | 64.5 | -2.86 | 277 / -1.73 | 140 / -5.09 | 34 | 61.8 | -7.95 |
| retest_abs short | flow_corr >= 0 | 440 | 64.1 | -3.5 | 294 / -2.3 | 146 / -5.91 | 11 | 72.7 | 7.13 |
| retest_abs short | flow_corr >= 0.2 | 415 | 63.9 | -3.83 | 280 / -2.78 | 135 / -6.02 | 36 | 69.4 | 3.57 |
| retest_abs short | sess_vw >= 50% | 86 | 66.3 | -1.0 | 51 / -3.86 | 35 / 3.15 | 365 | 63.8 | -3.77 |
| retest_abs short | vw30 with trade | 65 | 63.1 | -5.25 | 41 / -8.37 | 24 / 0.09 | 386 | 64.5 | -2.9 |
| retest_abs short | session CVD with trade | 42 | 76.2 | 13.95 | 21 / 14.64 | 21 / 13.26 | 409 | 63.1 | -5.01 |
| retest_abs short | not absorbed + sess_vw >= 50% | 79 | 65.8 | -1.72 | 48 / -4.1 | 31 / 1.95 | 372 | 64.0 | -3.56 |
| retest_abs short | not absorbed + flow_corr >= 0 | 410 | 64.4 | -3.03 | 275 / -1.56 | 135 / -6.02 | 41 | 63.4 | -5.37 |
| retest_abs short | all three | 77 | 64.9 | -3.07 | 48 / -4.1 | 29 / -1.36 | 374 | 64.2 | -3.28 |
| retest_div long | none | 395 | 63.0 | -4.85 | 234 / -6.37 | 161 / -2.64 | 0 | - | - |
| retest_div long | not absorbed | 244 | 63.1 | -5.25 | 155 / -5.23 | 89 / -5.27 | 151 | 62.9 | -4.22 |
| retest_div long | flow_corr >= 0 | 375 | 62.9 | -4.98 | 224 / -5.54 | 151 / -4.14 | 20 | 65.0 | -2.5 |
| retest_div long | flow_corr >= 0.2 | 344 | 61.6 | -6.89 | 212 / -6.58 | 132 / -7.4 | 51 | 72.5 | 8.91 |
| retest_div long | sess_vw >= 50% | 100 | 52.0 | -19.77 | 57 / -15.36 | 43 / -25.62 | 295 | 66.8 | 0.2 |
| retest_div long | vw30 with trade | 92 | 53.3 | -20.45 | 59 / -19.03 | 33 / -22.98 | 303 | 66.0 | -0.12 |
| retest_div long | session CVD with trade | 287 | 62.0 | -6.47 | 163 / -8.09 | 124 / -4.34 | 108 | 65.7 | -0.56 |
| retest_div long | not absorbed + sess_vw >= 50% | 57 | 49.1 | -25.15 | 33 / -17.44 | 24 / -35.75 | 338 | 65.4 | -1.43 |
| retest_div long | not absorbed + flow_corr >= 0 | 232 | 62.9 | -5.52 | 148 / -4.81 | 84 / -6.78 | 163 | 63.2 | -3.91 |
| retest_div long | all three | 56 | 48.2 | -26.49 | 32 / -19.55 | 24 / -35.75 | 339 | 65.5 | -1.28 |
| retest_div short | none | 383 | 62.9 | -4.61 | 246 / -4.06 | 137 / -5.6 | 0 | - | - |
| retest_div short | not absorbed | 279 | 62.7 | -4.94 | 184 / -4.95 | 95 / -4.93 | 104 | 63.5 | -3.71 |
| retest_div short | flow_corr >= 0 | 364 | 62.4 | -5.4 | 238 / -5.24 | 126 / -5.69 | 19 | 73.7 | 10.53 |
| retest_div short | flow_corr >= 0.2 | 339 | 63.7 | -3.37 | 225 / -3.35 | 114 / -3.42 | 44 | 56.8 | -14.13 |
| retest_div short | sess_vw >= 50% | 89 | 61.8 | -6.17 | 54 / 2.46 | 35 / -19.48 | 294 | 63.3 | -4.13 |
| retest_div short | vw30 with trade | 76 | 64.5 | -2.88 | 47 / 6.44 | 29 / -17.97 | 307 | 62.5 | -5.04 |
| retest_div short | session CVD with trade | 280 | 62.9 | -4.15 | 176 / -4.22 | 104 / -4.03 | 103 | 63.1 | -5.85 |
| retest_div short | not absorbed + sess_vw >= 50% | 61 | 67.2 | 0.63 | 38 / 7.12 | 23 / -10.08 | 322 | 62.1 | -5.6 |
| retest_div short | not absorbed + flow_corr >= 0 | 270 | 62.2 | -5.66 | 179 / -5.64 | 91 / -5.69 | 113 | 64.6 | -2.09 |
| retest_div short | all three | 60 | 66.7 | -0.19 | 38 / 7.12 | 22 / -12.81 | 323 | 62.2 | -5.43 |
| cvdbase long | none | 3788 | 64.5 | -1.56 | 2461 / 0.61 | 1327 / -5.59 | 0 | - | - |
| cvdbase long | not absorbed | 3788 | 64.5 | -1.56 | 2461 / 0.61 | 1327 / -5.59 | 0 | - | - |
| cvdbase long | flow_corr >= 0 | 3631 | 64.3 | -1.87 | 2373 / 0.31 | 1258 / -5.97 | 157 | 69.4 | 5.6 |
| cvdbase long | flow_corr >= 0.2 | 3343 | 64.1 | -2.19 | 2198 / 0.07 | 1145 / -6.54 | 445 | 67.6 | 3.17 |
| cvdbase long | sess_vw >= 50% | 1848 | 64.8 | -1.77 | 1215 / -0.16 | 633 / -4.84 | 1940 | 64.2 | -1.37 |
| cvdbase long | vw30 with trade | 1854 | 65.4 | -0.74 | 1209 / 0.79 | 645 / -3.61 | 1934 | 63.7 | -2.34 |
| cvdbase long | session CVD with trade | 2496 | 65.6 | -0.35 | 1606 / 1.39 | 890 / -3.47 | 1292 | 62.4 | -3.91 |
| cvdbase long | not absorbed + sess_vw >= 50% | 1848 | 64.8 | -1.77 | 1215 / -0.16 | 633 / -4.84 | 1940 | 64.2 | -1.37 |
| cvdbase long | not absorbed + flow_corr >= 0 | 3631 | 64.3 | -1.87 | 2373 / 0.31 | 1258 / -5.97 | 157 | 69.4 | 5.6 |
| cvdbase long | all three | 1774 | 64.8 | -1.8 | 1175 / -0.31 | 599 / -4.71 | 2014 | 64.3 | -1.35 |
| cvdbase short | none | 3788 | 65.1 | -0.65 | 2626 / -1.35 | 1162 / 0.94 | 0 | - | - |
| cvdbase short | not absorbed | 3788 | 65.1 | -0.65 | 2626 / -1.35 | 1162 / 0.94 | 0 | - | - |
| cvdbase short | flow_corr >= 0 | 3601 | 65.1 | -0.6 | 2512 / -1.54 | 1089 / 1.56 | 187 | 64.7 | -1.61 |
| cvdbase short | flow_corr >= 0.2 | 3332 | 65.5 | -0.04 | 2340 / -1.2 | 992 / 2.71 | 456 | 62.3 | -5.1 |
| cvdbase short | sess_vw >= 50% | 2104 | 63.9 | -2.57 | 1446 / -2.89 | 658 / -1.87 | 1684 | 66.5 | 1.75 |
| cvdbase short | vw30 with trade | 2055 | 65.0 | -1.11 | 1431 / -0.49 | 624 / -2.54 | 1733 | 65.2 | -0.1 |
| cvdbase short | session CVD with trade | 2659 | 65.3 | -0.48 | 1828 / -0.68 | 831 / -0.02 | 1129 | 64.7 | -1.05 |
| cvdbase short | not absorbed + sess_vw >= 50% | 2104 | 63.9 | -2.57 | 1446 / -2.89 | 658 / -1.87 | 1684 | 66.5 | 1.75 |
| cvdbase short | not absorbed + flow_corr >= 0 | 3601 | 65.1 | -0.6 | 2512 / -1.54 | 1089 / 1.56 | 187 | 64.7 | -1.61 |
| cvdbase short | all three | 2008 | 63.6 | -2.95 | 1387 / -3.12 | 621 / -2.58 | 1780 | 66.7 | 1.95 |

Filters: mkt = QQQ on the trade's side of its VWAP; semis = same for SMH; inplay = first-5-minute volume >= 1.5x its 20-session average or a 2%+ gap; top3 = one of the day's 3 basket stocks with the highest first-5-minute relative volume. A gap through the stop fills at the open, so a few losses are bigger than the stop. Every trade in trades.json.gz; the older R-multiple grid is in backtest.json ("r_grid").
