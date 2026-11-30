# Trend-Day Research — what big trend days have in common

Period **2026-03-16 → 2026-11-30** · 600 stocks · 180 trading days · 106,583 stock-days

**Trend day** = range ≥ 1.2× the stock's 20-day average, day's low/high set before 11:00 ET, close in the top/bottom 25% of the range, leg efficiency ≥ 0.2, no pullback deeper than 50% of the leg.

## 1. How often

- Base rate: **13.6%** of stock-days are trend days (up 6.8%, down 6.8%).
- Per day across the universe: median **66** trend stocks (10th–90th pct: 41–145).
- Type: open-drive 76%, flip/late-start 24% (open-drive = extreme set in the first 15 min; flip/late-start = opened the other way or chopped first).
- When **SPY itself is a trend day**, stocks trend 22.6% of the time vs 12.1% otherwise (×1.86).
- Typical trend leg: median 1.34× the stock's average daily range.

## 2. What separates trend days — single features

AUC 0.5 = useless, 1.0 = perfect (below 0.5 means the LOW end is the trend end). Rate/lift for the top and bottom 20% of each feature.

### Known before the open (09:25 ET)

| name | auc | rate_top20 | lift_top20 | rate_bottom20 | lift_bottom20 |
|---|---|---|---|---|---|
| Yesterday's range vs usual | 0.560 | 17.8% | 1.308 | 10.3% | 0.761 |
| Yesterday's volume vs usual | 0.560 | 17.6% | 1.295 | 10.2% | 0.749 |
| Premarket range (ATR) | 0.551 | 17.5% | 1.288 | 11.9% | 0.872 |
| Premarket volume vs usual | 0.548 | 17.1% | 1.255 | 11.6% | 0.853 |
| Gap size (ATR units) | 0.545 | 17.0% | 1.249 | 11.9% | 0.878 |
| Premarket $ volume | 0.532 | 15.5% | 1.142 | 12.0% | 0.880 |
| Gap vs SPY gap | 0.523 | 15.8% | 1.162 | 12.9% | 0.948 |
| Yesterday was a trend day | 0.519 | 15.6% | 1.148 | 12.8% | 0.942 |
| Premarket outside yesterday's range | 0.519 | 15.4% | 1.135 | 13.0% | 0.956 |
| SPY gap size | 0.518 | 14.7% | 1.085 | 12.5% | 0.922 |
| 5-day move (ATR) | 0.517 | 14.9% | 1.094 | 12.8% | 0.942 |
| Overnight/premarket headlines | 0.517 | 15.2% | 1.118 | 13.0% | 0.958 |
| ATR % (volatility) | 0.484 | 12.9% | 0.947 | 14.9% | 1.099 |
| Premarket volume delta (CVD proxy) | 0.516 | 13.7% | 1.006 | 12.2% | 0.899 |
| Premarket trend cleanliness | 0.514 | 13.5% | 0.990 | 11.9% | 0.879 |

### Known after the first 30 minutes (10:00 ET)

| name | auc | rate_top20 | lift_top20 | rate_bottom20 | lift_bottom20 |
|---|---|---|---|---|---|
| 30-min opening range vs usual range | 0.687 | 27.1% | 1.994 | 5.1% | 0.375 |
| Distance from VWAP at 10:00 | 0.647 | 26.3% | 1.933 | 8.4% | 0.617 |
| First-30-min move size | 0.647 | 26.0% | 1.913 | 8.2% | 0.601 |
| First-30-min relative volume | 0.616 | 21.2% | 1.560 | 7.6% | 0.557 |
| 30-min move vs SPY | 0.601 | 22.3% | 1.638 | 10.3% | 0.755 |
| First-30-min cleanliness | 0.599 | 21.5% | 1.580 | 9.7% | 0.714 |
| Time on one side of VWAP | 0.583 | 19.3% | 1.422 | 10.3% | 0.756 |
| First-30-min volume delta (CVD proxy) | 0.571 | 19.3% | 1.422 | 10.9% | 0.802 |
| SPY first-30-min move | 0.530 | 15.3% | 1.122 | 12.5% | 0.919 |
| All signals aligned (gap, PM, move, VWAP, CVD) | 0.530 | 16.6% | 1.220 | 12.3% | 0.907 |
| CVD agrees with price | 0.530 | 14.5% | 1.069 | 10.6% | 0.780 |
| Open at the low/high (open-drive) | 0.519 | 15.2% | 1.115 | 12.8% | 0.939 |
| Gap filled in 30 min | 0.505 | 13.9% | 1.021 | 13.4% | 0.987 |

### Typical trend day vs normal day (medians)

| name | trend_days | normal_days |
|---|---|---|
| 30-min opening range vs usual range | 0.729 | 0.559 |
| Distance from VWAP at 10:00 | 0.178 | 0.107 |
| First-30-min move size | 0.390 | 0.234 |
| First-30-min relative volume | -0.015 | -0.222 |
| 30-min move vs SPY | 0.388 | 0.273 |
| First-30-min cleanliness | 0.512 | 0.376 |
| Time on one side of VWAP | 0.667 | 0.667 |
| First-30-min volume delta (CVD proxy) | 0.268 | 0.213 |
| Yesterday's range vs usual | 0.988 | 0.918 |
| Yesterday's volume vs usual | -0.034 | -0.102 |
| Premarket range (ATR) | 0.316 | 0.258 |
| Premarket volume vs usual | -0.574 | -0.822 |

### Detail: trend-day rate by quintile for the strongest features

**30-min opening range vs usual range**

| bucket | trend_rate | size |
|---|---|---|
| Q1 [0.04..0.42] | 5.1% | 21317 |
| Q2 [0.42..0.53] | 8.0% | 21316 |
| Q3 [0.53..0.64] | 11.6% | 21317 |
| Q4 [0.64..0.81] | 16.1% | 21316 |
| Q5 [0.81..7.92] | 27.1% | 21317 |

**Distance from VWAP at 10:00**

| bucket | trend_rate | size |
|---|---|---|
| Q1 [0.00..0.04] | 8.4% | 21317 |
| Q2 [0.04..0.09] | 9.0% | 21316 |
| Q3 [0.09..0.14] | 10.3% | 21317 |
| Q4 [0.14..0.22] | 14.0% | 21316 |
| Q5 [0.22..1.73] | 26.3% | 21317 |

**First-30-min move size**

| bucket | trend_rate | size |
|---|---|---|
| Q1 [0.00..0.09] | 8.2% | 21317 |
| Q2 [0.09..0.19] | 9.2% | 21316 |
| Q3 [0.19..0.31] | 10.6% | 21317 |
| Q4 [0.31..0.50] | 14.0% | 21316 |
| Q5 [0.50..5.60] | 26.0% | 21317 |

**First-30-min relative volume**

| bucket | trend_rate | size |
|---|---|---|
| Q1 [-2.62..-0.58] | 7.6% | 21317 |
| Q2 [-0.58..-0.31] | 10.4% | 21316 |
| Q3 [-0.31..-0.07] | 12.9% | 21317 |
| Q4 [-0.07..0.25] | 15.8% | 21316 |
| Q5 [0.25..4.89] | 21.2% | 21317 |

**30-min move vs SPY**

| bucket | trend_rate | size |
|---|---|---|
| Q1 [0.00..0.11] | 10.3% | 21317 |
| Q2 [0.11..0.22] | 10.0% | 21316 |
| Q3 [0.22..0.36] | 11.7% | 21317 |
| Q4 [0.36..0.57] | 13.8% | 21316 |
| Q5 [0.57..6.12] | 22.3% | 21317 |

**First-30-min cleanliness**

| bucket | trend_rate | size |
|---|---|---|
| Q1 [0.00..0.15] | 9.7% | 21317 |
| Q2 [0.15..0.31] | 10.5% | 21316 |
| Q3 [0.31..0.48] | 11.6% | 21317 |
| Q4 [0.48..0.69] | 14.7% | 21316 |
| Q5 [0.69..1.00] | 21.5% | 21317 |

## 3. Direction — once it's a trend day, which way?

Share of trend days where the sign of the signal matched the trend's direction (50% = coin flip).

| signal | name | hit_rate | n |
|---|---|---|---|
| vwap_dist30 | Distance from VWAP at 10:00 | 73.7% | 14489 |
| frac_above_vwap30 | Time on one side of VWAP | 73.2% | 13021 |
| align | All signals aligned (gap, PM, move, VWAP, CVD) | 71.6% | 14311 |
| move30_rel | First-30-min move size | 71.4% | 14460 |
| open_drive | Open at the low/high (open-drive) | 71.0% | 4337 |
| delta30 | First-30-min volume delta (CVD proxy) | 68.1% | 14489 |
| rel_move30 | 30-min move vs SPY | 65.6% | 14489 |
| pm_delta | Premarket volume delta (CVD proxy) | 51.0% | 10118 |
| pm_eff | Premarket trend cleanliness | 49.9% | 11272 |
| ret20_atr | 20-day move (ATR) | 49.8% | 14479 |
| gap_atr | Gap size (ATR units) | 49.8% | 12439 |
| dist_sma50_atr | Distance from 50-day MA | 49.6% | 14489 |
| rel_gap_atr | Gap vs SPY gap | 49.0% | 14489 |
| prev_close_loc | Yesterday closed at an extreme | 47.8% | 14481 |

## 4. Scanner test (trained before 2026-09-14, graded after)

### pre-open 09:25

Out-of-sample AUC: logistic **0.580**, gradient boosting **0.603**. Test-period base rate 15.3%.

Top-K stocks flagged per day → how many were real trend days, and whether the direction signal (`gap_atr`) pointed the right way:

| model | k | trend_rate | lift | n | dir_hit_on_trend_days | right_dir_trend_rate |
|---|---|---|---|---|---|---|
| boosting | 5 | 25.5% | 1.662 | 275 | 52.9% | 13.5% |
| boosting | 10 | 21.5% | 1.401 | 550 | 46.6% | 10.0% |
| boosting | 20 | 21.7% | 1.419 | 1100 | 43.9% | 9.5% |
| logistic | 5 | 20.7% | 1.353 | 275 | 47.4% | 9.8% |
| logistic | 10 | 21.6% | 1.413 | 550 | 45.4% | 9.8% |
| logistic | 20 | 21.6% | 1.413 | 1100 | 46.6% | 10.1% |

Largest logistic weights (standardised): Yesterday's range vs usual +0.15, Yesterday's volume vs usual +0.13, Gap size (ATR units) +0.09, 20-day move (ATR) +0.08, ATR % (volatility) -0.08, Distance from 50-day MA -0.08, Premarket range (ATR) +0.06, Premarket trend cleanliness -0.04, Earnings-type headline +0.03, Gap vs SPY gap +0.03, Premarket volume vs usual +0.03, Premarket $ volume +0.02

### 10:00 (first 30 min)

Out-of-sample AUC: logistic **0.693**, gradient boosting **0.695**. Test-period base rate 15.3%.

Top-K stocks flagged per day → how many were real trend days, and whether the direction signal (`align`) pointed the right way:

| model | k | trend_rate | lift | n | dir_hit_on_trend_days | right_dir_trend_rate |
|---|---|---|---|---|---|---|
| boosting | 5 | 46.5% | 3.039 | 275 | 78.1% | 36.4% |
| boosting | 10 | 42.9% | 2.802 | 550 | 82.2% | 35.3% |
| boosting | 20 | 42.1% | 2.748 | 1100 | 85.3% | 35.9% |
| logistic | 5 | 38.5% | 2.517 | 275 | 81.1% | 31.3% |
| logistic | 10 | 38.7% | 2.529 | 550 | 84.0% | 32.5% |
| logistic | 20 | 35.9% | 2.345 | 1100 | 82.5% | 29.6% |

Largest logistic weights (standardised): 30-min opening range vs usual range +0.33, Distance from VWAP at 10:00 +0.26, First-30-min move size +0.13, Distance from 50-day MA -0.11, ATR % (volatility) -0.11, First-30-min relative volume +0.11, Premarket $ volume +0.10, Yesterday's range vs usual +0.10, 20-day move (ATR) +0.09, SPY first-30-min move +0.08, Time on one side of VWAP +0.07, 30-min move vs SPY -0.07

## 5. Simple scanner rules (found on train, checked on test)

| rule | train_rate | train_lift | train_n | test_rate | test_lift | test_n | picks_per_day |
|---|---|---|---|---|---|---|---|
| 30-min opening range vs usual range >= 1.14 AND First-30-min volume delta (CVD proxy) >= 0.58 | 44.7% | 3.477 | 533 | 44.1% | 2.880 | 263 | 4.782 |
| 30-min opening range vs usual range >= 1.14 AND First-30-min cleanliness >= 0.94 | 43.7% | 3.401 | 689 | 48.4% | 3.159 | 310 | 5.636 |
| First-30-min move size >= 0.82 AND First-30-min volume delta (CVD proxy) >= 0.58 | 42.4% | 3.301 | 795 | 47.3% | 3.090 | 374 | 6.800 |
| Distance from VWAP at 10:00 >= 0.36 AND First-30-min move size >= 0.82 | 41.2% | 3.210 | 1676 | 43.2% | 2.821 | 854 | 15.527 |
| First-30-min move size >= 0.82 AND First-30-min cleanliness >= 0.94 | 40.8% | 3.178 | 1127 | 49.6% | 3.239 | 510 | 9.273 |
| 30-min opening range vs usual range >= 1.14 AND Distance from VWAP at 10:00 >= 0.36 | 39.9% | 3.104 | 1535 | 41.4% | 2.703 | 790 | 14.364 |
| Distance from VWAP at 10:00 >= 0.36 AND First-30-min volume delta (CVD proxy) >= 0.58 | 39.8% | 3.101 | 826 | 44.9% | 2.930 | 381 | 6.927 |
| Distance from VWAP at 10:00 >= 0.36 AND First-30-min cleanliness >= 0.94 | 39.2% | 3.048 | 1060 | 45.3% | 2.958 | 490 | 8.909 |
| Distance from VWAP at 10:00 >= 0.36 AND Yesterday's volume vs usual <= -0.38 | 38.0% | 2.961 | 397 | 33.0% | 2.154 | 194 | 3.527 |
| Distance from VWAP at 10:00 >= 0.36 AND Time on one side of VWAP >= 1.00 | 37.9% | 2.951 | 2026 | 42.3% | 2.759 | 982 | 17.855 |
| Distance from VWAP at 10:00 >= 0.36 AND 30-min move vs SPY >= 0.94 | 37.8% | 2.943 | 1217 | 40.9% | 2.668 | 624 | 11.345 |
| First-30-min relative volume >= 0.80 AND First-30-min cleanliness >= 0.94 | 37.5% | 2.920 | 296 | 46.2% | 3.017 | 145 | 2.636 |
| First-30-min move size >= 0.82 AND Yesterday's range vs usual <= 0.69 | 37.2% | 2.896 | 492 | 39.2% | 2.559 | 222 | 4.036 |
| First-30-min move size >= 0.82 AND Time on one side of VWAP >= 1.00 | 36.3% | 2.826 | 2981 | 39.4% | 2.575 | 1336 | 24.291 |
| 30-min move vs SPY >= 0.94 AND First-30-min cleanliness >= 0.94 | 36.1% | 2.813 | 858 | 43.8% | 2.862 | 349 | 6.345 |
| Distance from VWAP at 10:00 >= 0.36 AND First-30-min relative volume >= 0.23 | 35.9% | 2.799 | 1914 | 38.6% | 2.517 | 1009 | 18.345 |
| 30-min move vs SPY >= 0.94 AND First-30-min volume delta (CVD proxy) >= 0.58 | 35.8% | 2.787 | 651 | 40.3% | 2.632 | 253 | 4.600 |
| 30-min opening range vs usual range >= 0.97 AND First-30-min move size >= 0.82 | 35.7% | 2.778 | 3363 | 38.3% | 2.503 | 1581 | 28.745 |
| Distance from VWAP at 10:00 >= 0.36 AND Premarket range (ATR) >= 0.50 | 35.5% | 2.765 | 1419 | 38.4% | 2.507 | 763 | 13.873 |
| First-30-min move size >= 0.82 | 35.4% | 2.754 | 3712 | 38.2% | 2.492 | 1711 | 31.109 |

## Notes
- Volume delta is a bar-based CVD proxy (close position in the bar × volume, the same idea as VWAD/accumulation-distribution). True tick CVD (like ATAS) can be added for the shortlist once the strongest filters are known.
- Everything in sections 2–5 uses only data available at the decision time; labels use the full day.
- Files: `features.csv.gz` (every stock-day), `univariate.csv`, `rules.csv`, `scanner_model.json` (weights for a live scanner).
