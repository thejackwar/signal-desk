# Scale-in reversal backtest - AI stocks, 2026-11-13 to 2026-12-04 (15 sessions)

32 AI stocks, entries 09:35-11:30 New York, everything closed by 11:45. Buying power $10,000 ($2,000 x 5): 25% at the bottom, 50% of the rest on confirmation, the rest after a small dip. No trading costs. Rules: the top of engine/scale_in.py. Small sample (about 3 weeks): a first look.

## Every signal (each stock on its own)

| Version | Side | Exit | Trades | Win % | Avg $ | Total $ | Profit factor | Worst $ | Avg fills | Avg $ in |
|---|---|---|---|---|---|---|---|---|---|---|
| v1 strict VWAP pullback | LONG | scale-in, out at +0.5% | 95 | 41.1 | -6.89 | -655 | 0.58 | -97.0 | 1.56 | 4,592 |
| v1 strict VWAP pullback | LONG | scale-in, let it run | 95 | 37.9 | -6.78 | -644 | 0.59 | -97.0 | 1.74 | 5,263 |
| v1 strict VWAP pullback | LONG | all-in, out at +0.5% | 95 | 48.4 | -9.82 | -933 | 0.71 | -142.0 | 1.0 | 10,000 |
| v1 strict VWAP pullback | LONG | all-in, let it run | 95 | 41.1 | -12.75 | -1,211 | 0.62 | -142.0 | 1.0 | 10,000 |
| v1 strict VWAP pullback | SHORT | scale-in, out at +0.5% | 191 | 39.3 | -4.04 | -771 | 0.7 | -76.0 | 1.55 | 4,581 |
| v1 strict VWAP pullback | SHORT | scale-in, let it run | 191 | 24.1 | -5.31 | -1,013 | 0.6 | -76.0 | 1.72 | 5,190 |
| v1 strict VWAP pullback | SHORT | all-in, out at +0.5% | 191 | 48.2 | -6.02 | -1,151 | 0.79 | -127.0 | 1.0 | 10,000 |
| v1 strict VWAP pullback | SHORT | all-in, let it run | 191 | 36.6 | -9.58 | -1,830 | 0.68 | -127.0 | 1.0 | 10,000 |
| v1 strict VWAP pullback | both | scale-in, out at +0.5% | 286 | 39.9 | -4.99 | -1,426 | 0.65 | -97.0 | 1.56 | 4,585 |
| v1 strict VWAP pullback | both | scale-in, let it run | 286 | 28.7 | -5.79 | -1,657 | 0.6 | -97.0 | 1.72 | 5,214 |
| v1 strict VWAP pullback | both | all-in, out at +0.5% | 286 | 48.3 | -7.28 | -2,083 | 0.76 | -142.0 | 1.0 | 10,000 |
| v1 strict VWAP pullback | both | all-in, let it run | 286 | 38.1 | -10.63 | -3,041 | 0.66 | -142.0 | 1.0 | 10,000 |
| v2 medium VWAP pullback | LONG | scale-in, out at +0.5% | 348 | 37.9 | -2.53 | -881 | 0.77 | -97.0 | 1.46 | 4,235 |
| v2 medium VWAP pullback | LONG | scale-in, let it run | 348 | 35.6 | -3.42 | -1,189 | 0.69 | -97.0 | 1.66 | 4,957 |
| v2 medium VWAP pullback | LONG | all-in, out at +0.5% | 348 | 42.8 | -7.12 | -2,479 | 0.74 | -142.0 | 1.0 | 10,000 |
| v2 medium VWAP pullback | LONG | all-in, let it run | 348 | 35.3 | -6.77 | -2,356 | 0.76 | -149.0 | 1.0 | 10,000 |
| v2 medium VWAP pullback | SHORT | scale-in, out at +0.5% | 605 | 42.1 | -1.32 | -800 | 0.88 | -93.0 | 1.52 | 4,465 |
| v2 medium VWAP pullback | SHORT | scale-in, let it run | 605 | 26.3 | -2.47 | -1,496 | 0.78 | -93.0 | 1.68 | 5,041 |
| v2 medium VWAP pullback | SHORT | all-in, out at +0.5% | 605 | 49.1 | 0.68 | 409 | 1.03 | -139.0 | 1.0 | 10,000 |
| v2 medium VWAP pullback | SHORT | all-in, let it run | 605 | 36.7 | -4.81 | -2,911 | 0.8 | -139.0 | 1.0 | 10,000 |
| v2 medium VWAP pullback | both | scale-in, out at +0.5% | 953 | 40.6 | -1.76 | -1,681 | 0.84 | -97.0 | 1.5 | 4,381 |
| v2 medium VWAP pullback | both | scale-in, let it run | 953 | 29.7 | -2.82 | -2,685 | 0.75 | -97.0 | 1.67 | 5,010 |
| v2 medium VWAP pullback | both | all-in, out at +0.5% | 953 | 46.8 | -2.17 | -2,070 | 0.91 | -142.0 | 1.0 | 10,000 |
| v2 medium VWAP pullback | both | all-in, let it run | 953 | 36.2 | -5.53 | -5,267 | 0.78 | -149.0 | 1.0 | 10,000 |
| v3 loose VWAP touch | LONG | scale-in, out at +0.5% | 1026 | 37.9 | -1.76 | -1,810 | 0.84 | -94.0 | 1.52 | 4,433 |
| v3 loose VWAP touch | LONG | scale-in, let it run | 1026 | 34.2 | -1.5 | -1,536 | 0.87 | -94.0 | 1.68 | 5,051 |
| v3 loose VWAP touch | LONG | all-in, out at +0.5% | 1026 | 42.6 | -5.22 | -5,356 | 0.8 | -147.0 | 1.0 | 10,000 |
| v3 loose VWAP touch | LONG | all-in, let it run | 1026 | 34.0 | -5.72 | -5,871 | 0.78 | -147.0 | 1.0 | 10,000 |
| v3 loose VWAP touch | SHORT | scale-in, out at +0.5% | 1179 | 44.2 | -0.01 | -7 | 1.0 | -109.0 | 1.54 | 4,542 |
| v3 loose VWAP touch | SHORT | scale-in, let it run | 1179 | 26.9 | -0.63 | -743 | 0.94 | -109.0 | 1.73 | 5,254 |
| v3 loose VWAP touch | SHORT | all-in, out at +0.5% | 1179 | 49.4 | 1.27 | 1,502 | 1.05 | -144.0 | 1.0 | 10,000 |
| v3 loose VWAP touch | SHORT | all-in, let it run | 1179 | 38.2 | -0.02 | -29 | 1.0 | -144.0 | 1.0 | 10,000 |
| v3 loose VWAP touch | both | scale-in, out at +0.5% | 2205 | 41.3 | -0.82 | -1,817 | 0.92 | -109.0 | 1.53 | 4,491 |
| v3 loose VWAP touch | both | scale-in, let it run | 2205 | 30.3 | -1.03 | -2,279 | 0.91 | -109.0 | 1.71 | 5,160 |
| v3 loose VWAP touch | both | all-in, out at +0.5% | 2205 | 46.3 | -1.75 | -3,854 | 0.93 | -147.0 | 1.0 | 10,000 |
| v3 loose VWAP touch | both | all-in, let it run | 2205 | 36.2 | -2.68 | -5,899 | 0.89 | -147.0 | 1.0 | 10,000 |
| v4 strict swing bottom | LONG | scale-in, out at +0.5% | 669 | 43.0 | -2.11 | -1,413 | 0.82 | -93.0 | 1.44 | 4,142 |
| v4 strict swing bottom | LONG | scale-in, let it run | 669 | 39.0 | -1.02 | -685 | 0.91 | -93.0 | 1.64 | 4,888 |
| v4 strict swing bottom | LONG | all-in, out at +0.5% | 669 | 48.1 | -7.97 | -5,332 | 0.75 | -149.0 | 1.0 | 10,000 |
| v4 strict swing bottom | LONG | all-in, let it run | 669 | 37.7 | -7.29 | -4,877 | 0.77 | -149.0 | 1.0 | 10,000 |
| v4 strict swing bottom | SHORT | scale-in, out at +0.5% | 535 | 46.4 | -1.46 | -780 | 0.88 | -93.0 | 1.58 | 4,666 |
| v4 strict swing bottom | SHORT | scale-in, let it run | 535 | 30.5 | -1.39 | -746 | 0.89 | -93.0 | 1.78 | 5,423 |
| v4 strict swing bottom | SHORT | all-in, out at +0.5% | 535 | 53.1 | 0.96 | 515 | 1.04 | -145.0 | 1.0 | 10,000 |
| v4 strict swing bottom | SHORT | all-in, let it run | 535 | 42.4 | 1.56 | 834 | 1.06 | -145.0 | 1.0 | 10,000 |
| v4 strict swing bottom | both | scale-in, out at +0.5% | 1204 | 44.5 | -1.82 | -2,193 | 0.85 | -93.0 | 1.5 | 4,375 |
| v4 strict swing bottom | both | scale-in, let it run | 1204 | 35.2 | -1.19 | -1,431 | 0.9 | -93.0 | 1.7 | 5,126 |
| v4 strict swing bottom | both | all-in, out at +0.5% | 1204 | 50.3 | -4.0 | -4,817 | 0.86 | -149.0 | 1.0 | 10,000 |
| v4 strict swing bottom | both | all-in, let it run | 1204 | 39.8 | -3.36 | -4,042 | 0.88 | -149.0 | 1.0 | 10,000 |
| v5 loose swing bottom | LONG | scale-in, out at +0.5% | 1368 | 36.0 | -2.3 | -3,141 | 0.79 | -91.0 | 1.41 | 4,043 |
| v5 loose swing bottom | LONG | scale-in, let it run | 1368 | 31.2 | -2.33 | -3,183 | 0.79 | -91.0 | 1.57 | 4,635 |
| v5 loose swing bottom | LONG | all-in, out at +0.5% | 1368 | 39.5 | -8.92 | -12,209 | 0.69 | -149.0 | 1.0 | 10,000 |
| v5 loose swing bottom | LONG | all-in, let it run | 1368 | 29.2 | -11.19 | -15,308 | 0.61 | -149.0 | 1.0 | 10,000 |
| v5 loose swing bottom | SHORT | scale-in, out at +0.5% | 1312 | 44.4 | 1.39 | 1,827 | 1.15 | -97.0 | 1.53 | 4,504 |
| v5 loose swing bottom | SHORT | scale-in, let it run | 1312 | 28.0 | 2.4 | 3,150 | 1.25 | -97.0 | 1.74 | 5,287 |
| v5 loose swing bottom | SHORT | all-in, out at +0.5% | 1312 | 49.4 | 4.02 | 5,270 | 1.2 | -139.0 | 1.0 | 10,000 |
| v5 loose swing bottom | SHORT | all-in, let it run | 1312 | 39.4 | 6.43 | 8,442 | 1.31 | -139.0 | 1.0 | 10,000 |
| v5 loose swing bottom | both | scale-in, out at +0.5% | 2680 | 40.1 | -0.49 | -1,314 | 0.95 | -97.0 | 1.47 | 4,269 |
| v5 loose swing bottom | both | scale-in, let it run | 2680 | 29.7 | -0.01 | -33 | 1.0 | -97.0 | 1.65 | 4,954 |
| v5 loose swing bottom | both | all-in, out at +0.5% | 2680 | 44.4 | -2.59 | -6,939 | 0.89 | -149.0 | 1.0 | 10,000 |
| v5 loose swing bottom | both | all-in, let it run | 2680 | 34.2 | -2.56 | -6,866 | 0.9 | -149.0 | 1.0 | 10,000 |

## One trade at a time (the whole account), first signal of the moment wins

| Version | Exit | Trades | Win % | Avg $ | Total $ | Worst day $ | Best day $ | Green days |
|---|---|---|---|---|---|---|---|---|
| v1 strict VWAP pullback | scale-in, out at +0.5% | 95 | 45.3 | -0.19 | -18 | -59 | 81 | 6/15 |
| v1 strict VWAP pullback | scale-in, let it run | 87 | 32.2 | -2.02 | -176 | -144 | 203 | 3/15 |
| v1 strict VWAP pullback | all-in, out at +0.5% | 92 | 51.1 | -3.07 | -282 | -197 | 274 | 4/15 |
| v1 strict VWAP pullback | all-in, let it run | 86 | 45.3 | -1.85 | -159 | -218 | 314 | 6/15 |
| v2 medium VWAP pullback | scale-in, out at +0.5% | 167 | 42.5 | -0.45 | -75 | -125 | 181 | 7/15 |
| v2 medium VWAP pullback | scale-in, let it run | 145 | 30.3 | -1.31 | -191 | -137 | 300 | 5/15 |
| v2 medium VWAP pullback | all-in, out at +0.5% | 173 | 47.4 | -4.28 | -741 | -395 | 248 | 6/15 |
| v2 medium VWAP pullback | all-in, let it run | 150 | 40.0 | -4.06 | -609 | -543 | 397 | 7/15 |
| v3 loose VWAP touch | scale-in, out at +0.5% | 195 | 40.5 | 0.13 | 25 | -141 | 133 | 8/15 |
| v3 loose VWAP touch | scale-in, let it run | 176 | 29.5 | 1.23 | 216 | -126 | 315 | 9/15 |
| v3 loose VWAP touch | all-in, out at +0.5% | 192 | 43.8 | -3.73 | -716 | -529 | 274 | 5/15 |
| v3 loose VWAP touch | all-in, let it run | 156 | 37.8 | 1.54 | 239 | -355 | 421 | 7/15 |
| v4 strict swing bottom | scale-in, out at +0.5% | 177 | 46.3 | -0.49 | -87 | -156 | 106 | 9/15 |
| v4 strict swing bottom | scale-in, let it run | 161 | 33.5 | 2.48 | 399 | -144 | 273 | 8/15 |
| v4 strict swing bottom | all-in, out at +0.5% | 169 | 49.7 | -5.56 | -940 | -380 | 431 | 5/15 |
| v4 strict swing bottom | all-in, let it run | 149 | 38.3 | -3.38 | -504 | -386 | 357 | 7/15 |
| v5 loose swing bottom | scale-in, out at +0.5% | 238 | 37.4 | -3.04 | -722 | -228 | 302 | 3/15 |
| v5 loose swing bottom | scale-in, let it run | 203 | 30.0 | -2.36 | -479 | -210 | 291 | 5/15 |
| v5 loose swing bottom | all-in, out at +0.5% | 260 | 43.8 | -2.0 | -519 | -630 | 366 | 8/15 |
| v5 loose swing bottom | all-in, let it run | 193 | 37.8 | 0.23 | 45 | -631 | 402 | 8/15 |

## How far the scale-in got (scale-in, let it run)

| Version | Only E1 (25%) | E1+E2 (62.5%) | All three (100%) | Avg $ when all three filled | Avg $ when only E1 |
|---|---|---|---|---|---|
| v1 strict VWAP pullback | 148 (52%) | 69 (24%) | 69 (24%) | +11.38 | -9.92 |
| v2 medium VWAP pullback | 512 (54%) | 244 (26%) | 197 (21%) | +15.69 | -7.44 |
| v3 loose VWAP touch | 1147 (52%) | 552 (25%) | 506 (23%) | +19.36 | -7.54 |
| v4 strict swing bottom | 631 (52%) | 303 (25%) | 270 (22%) | +18.98 | -9.03 |
| v5 loose swing bottom | 1463 (55%) | 680 (25%) | 537 (20%) | +26.35 | -7.77 |

## What each entry earned on its own (scale-in, let it run; $ per $1,000 in that entry)

| Version | E1 bottom: n / $ per $1k | E2 confirmation: n / $ per $1k | E3 after the dip: n / $ per $1k |
|---|---|---|---|
| v1 strict VWAP pullback | 286 / -1.15 | 138 / -1.32 | 69 / -0.58 |
| v2 medium VWAP pullback | 953 / -0.46 | 441 / -0.83 | 197 / -0.28 |
| v3 loose VWAP touch | 2205 / -0.22 | 1058 / -0.32 | 506 / +0.11 |
| v4 strict swing bottom | 1204 / -0.38 | 573 / -0.12 | 270 / -0.04 |
| v5 loose swing bottom | 2680 / -0.17 | 1217 / +0.06 | 537 / +0.41 |

## Per stock (v2 medium, scale-in, let it run, both sides)

| Stock | Trades | Win % | Total $ |
|---|---|---|---|
| DELL | 25 | 24.0 | 363 |
| MSFT | 31 | 38.7 | 203 |
| GLW | 31 | 29.0 | 67 |
| ANET | 36 | 36.1 | 36 |
| TSLA | 34 | 35.3 | 33 |
| QCOM | 28 | 32.1 | 15 |
| STX | 32 | 25.0 | 12 |
| AVGO | 33 | 24.2 | 8 |
| AMAT | 26 | 26.9 | -11 |
| AMD | 32 | 37.5 | -12 |
| GOOGL | 33 | 30.3 | -23 |
| META | 30 | 36.7 | -27 |
| CEG | 29 | 34.5 | -37 |
| AMZN | 25 | 28.0 | -42 |
| WDC | 31 | 22.6 | -43 |
| LRCX | 24 | 25.0 | -61 |
| MRVL | 28 | 25.0 | -64 |
| NOW | 25 | 36.0 | -80 |
| APP | 26 | 34.6 | -89 |
| SNDK | 27 | 33.3 | -95 |
| CRWD | 30 | 30.0 | -97 |
| SMCI | 28 | 35.7 | -117 |
| PLTR | 35 | 40.0 | -143 |
| KLAC | 22 | 18.2 | -149 |
| INTC | 28 | 39.3 | -164 |
| COHR | 15 | 26.7 | -187 |
| VST | 37 | 27.0 | -205 |
| ORCL | 35 | 14.3 | -259 |
| HPE | 33 | 30.3 | -288 |
| NVDA | 35 | 22.9 | -306 |
| VRT | 37 | 24.3 | -437 |
| MU | 32 | 25.0 | -488 |

## His reference trade: SNDK 4 Dec 2026 (bought 99.38 / 99.52 / 100.44, out about 101.35)

| Version | Side | Signal | Entry | Stop | Fills (price / $ / time) | Exit (let it run) | $ |
|---|---|---|---|---|---|---|---|
| v2 | LONG | 09:51 | 98.58 | 97.12 | 98.58 / 2,500 / 09:51; 100.17 / 3,750 / 09:52 | 99.53 breakeven 09:54 | +0.38 |
| v2 | LONG | 10:30 | 99.17 | 98.13 | 99.17 / 2,500 / 10:30; 100.54 / 3,750 / 10:37 | 99.99 breakeven 10:38 | +0.28 |
| v2 | LONG | 10:40 | 100.43 | 99.49 | 100.43 / 2,500 / 10:40; 100.56 / 3,750 / 10:41 | 101.06 trail 10:45 | +34.42 |
| v3 | LONG | 10:40 | 100.43 | 99.49 | 100.43 / 2,500 / 10:40; 100.56 / 3,750 / 10:41 | 101.06 trail 10:45 | +34.42 |
| v3 | LONG | 10:51 | 99.32 | 98.87 | 99.32 / 2,500 / 10:51; 99.72 / 3,750 / 10:53; 100.97 / 3,750 / 10:58 | 100.24 stop 11:00 | +15.48 |
| v3 | LONG | 11:03 | 100.75 | 99.93 | 100.75 / 2,500 / 11:03 | 100.75 breakeven 11:05 | -0.17 |
| v5 | LONG | 10:07 | 98.48 | 97.76 | 98.48 / 2,500 / 10:07; 99.76 / 3,750 / 10:08 | 99.25 breakeven 10:09 | +0.25 |
| v5 | LONG | 10:23 | 98.66 | 98.13 | 98.66 / 2,500 / 10:23 | 98.51 breakeven 10:25 | -3.81 |
| v5 | LONG | 10:26 | 98.72 | 98.13 | 98.72 / 2,500 / 10:26; 99.17 / 3,750 / 10:30 | 98.99 breakeven 10:31 | +0.03 |
| v3 | SHORT | 10:27 | 98.66 | 99.43 | 98.66 / 2,500 / 10:27 | 99.43 stop 10:31 | -19.49 |
| v4 | SHORT | 10:00 | 101.44 | 102.85 | 101.44 / 2,500 / 10:00 | 101.44 breakeven 10:02 | +0.00 |
| v4 | SHORT | 10:45 | 101.06 | 101.97 | 101.06 / 2,500 / 10:45; 99.84 / 3,750 / 10:46 | 99.72 trail 10:53 | +37.81 |
| v4 | SHORT | 11:20 | 102.78 | 103.82 | 102.78 / 2,500 / 11:20 | 102.78 breakeven 11:26 | +0.00 |
| v5 | SHORT | 10:00 | 101.44 | 102.85 | 101.44 / 2,500 / 10:00 | 101.44 breakeven 10:02 | +0.00 |
| v5 | SHORT | 10:38 | 100.19 | 101.16 | 100.19 / 2,500 / 10:38 | 100.43 breakeven 10:41 | -5.99 |
| v5 | SHORT | 10:45 | 101.06 | 101.97 | 101.06 / 2,500 / 10:45; 99.84 / 3,750 / 10:46 | 99.72 trail 10:53 | +37.81 |

Avg fills = how many of the 3 entries filled on average; Avg $ in = average dollars put in. Profit factor = money won / money lost. A gap through the stop fills at the open, so a few losses are bigger than the stop. Every trade, with its fills, in trades.json.

## Why each version did or didn't fire: SNDK 2026-12-04 10:40-11:05 (LONG)

| Candle | Close | VWAP | CVD delta | v1 | v2 | v3 | v4 | v5 |
|---|---|---|---|---|---|---|---|---|
| 10:40 | 100.56 | 99.38 | +1,344 | only 65% of closes above VWAP | FIRES | no net selling before | not the lowest low | not the lowest low |
| 10:41 | 101.33 | 99.40 | +86,105 | only 65% of closes above VWAP | risk 1.81% outside 0.1-1.5% | no net selling before | not the lowest low | not the lowest low |
| 10:42 | 101.72 | 99.42 | -7,617 | no net selling before | no net selling before | no net selling before | not the lowest low | not the lowest low |
| 10:43 | 101.31 | 99.45 | +41,107 | no net selling before | no net selling before | no green candle + green CVD | not the lowest low | not the lowest low |
| 10:44 | 101.06 | 99.46 | -6,755 | no net selling before | no net selling before | no net selling before | not the lowest low | not the lowest low |
| 10:45 | 99.84 | 99.47 | -79,535 | no net selling before | no net selling before | no green candle + green CVD | not the lowest low | not the lowest low |
| 10:46 | 99.34 | 99.47 | -54,774 | no green candle + green CVD | no green candle + green CVD | no green candle + green CVD | not the lowest low | not the lowest low |
| 10:47 | 99.34 | 99.47 | -26,386 | no green candle + green CVD | no green candle + green CVD | no green candle + green CVD | not the lowest low | no green candle + green CVD |
| 10:48 | 99.32 | 99.47 | -67,130 | no green candle + green CVD | no green candle + green CVD | no green candle + green CVD | not the lowest low | no green candle + green CVD |
| 10:49 | 99.19 | 99.47 | -21,000 | no green candle + green CVD | no green candle + green CVD | no green candle + green CVD | not the lowest low | no green candle + green CVD |
| 10:50 | 99.32 | 99.47 | +25,361 | close not above previous high | FIRES | FIRES | not the lowest low | FIRES |
| 10:51 | 99.38 | 99.47 | +20,259 | close not above previous high | FIRES | no net selling before | not the lowest low | no net selling before |
| 10:52 | 99.72 | 99.47 | +48,043 | no net selling before | no net selling before | no net selling before | not the lowest low | no net selling before |
| 10:53 | 99.91 | 99.47 | +3,814 | no net selling before | no net selling before | no net selling before | not the lowest low | no net selling before |
| 10:54 | 100.30 | 99.47 | +54,463 | no net selling before | no net selling before | no net selling before | not the lowest low | no net selling before |
| 10:55 | 100.36 | 99.48 | +24,792 | no net selling before | no net selling before | no net selling before | not the lowest low | not the lowest low |
| 10:56 | 100.47 | 99.49 | +28,265 | no net selling before | no net selling before | no net selling before | not the lowest low | not the lowest low |
| 10:57 | 100.97 | 99.50 | +60,369 | no net selling before | no net selling before | no net selling before | not the lowest low | not the lowest low |
| 10:58 | 100.76 | 99.51 | +84,924 | no net selling before | no net selling before | no net selling before | not the lowest low | not the lowest low |
| 10:59 | 100.22 | 99.51 | +19,551 | CVD did not fall into the low | CVD did not fall into the low | no net selling before | not the lowest low | not the lowest low |
| 11:00 | 100.41 | 99.52 | -10,597 | CVD did not fall into the low | CVD did not fall into the low | no net selling before | not the lowest low | not the lowest low |
| 11:01 | 100.45 | 99.52 | -7,399 | CVD did not fall into the low | CVD did not fall into the low | no green candle + green CVD | not the lowest low | not the lowest low |
| 11:02 | 100.75 | 99.53 | +8,247 | CVD did not fall into the low | CVD did not fall into the low | FIRES | not the lowest low | not the lowest low |
| 11:03 | 100.74 | 99.54 | +19,888 | CVD did not fall into the low | CVD did not fall into the low | no net selling before | not the lowest low | not the lowest low |
| 11:04 | 100.90 | 99.54 | -2,204 | CVD did not fall into the low | CVD did not fall into the low | no net selling before | not the lowest low | not the lowest low |
| 11:05 | 100.90 | 99.55 | +22,158 | CVD did not fall into the low | CVD did not fall into the low | low +0.77% from VWAP | not the lowest low | not the lowest low |
