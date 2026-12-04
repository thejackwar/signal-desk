# Turns study: SNDK, fitted on 2026-11-30..2026-12-03, tested on 2026-11-23..2026-11-27

Turn = a swing of 3.0%+ (09:30-11:30). Caught = the right signal within 5 min after the extreme. Rules fitted on the first week (score = caught - 0.5 x false), then tested unchanged on the other.

## Rule set 1: {'look': 15, 'move': 2.5, 'age': 3, 'z': 1.5, 'cvd': 'any', 'conf': 'engulf', 'gap': 10}

Fit week: caught 5 of 12 turns, 5 false signals; all 10 signals: 60.0% right after 30 min, avg +0.86%.
**Test week: caught 1 of 11, 12 false signals; all 13 signals: 38.5% right after 30 min, avg -1.27%.**

### Fit week, turn by turn

| Day | Time | What | Price | Signal at | 30 min later (signal's way) |
|---|---|---|---|---|---|
| 2026-11-30 | 09:30 | bottom | 89.93 | missed |  |
| 2026-11-30 | 09:36 | top | 94.51 | missed |  |
| 2026-11-30 | 10:02 | FALSE BUY | 90.24 | 10:02 | -3.16% |
| 2026-11-30 | 10:32 | bottom | 87.17 | 10:34 | +1.38% |
| 2026-12-01 | 09:30 | top | 89.61 | missed |  |
| 2026-12-01 | 09:39 | bottom | 85.80 | missed |  |
| 2026-12-01 | 09:59 | top | 90.36 | 09:59 | +3.50% |
| 2026-12-01 | 10:14 | bottom | 85.26 | missed |  |
| 2026-12-01 | 10:58 | FALSE SELL | 89.86 | 10:58 | +1.38% |
| 2026-12-02 | 09:41 | bottom | 87.52 | 09:44 | -0.01% |
| 2026-12-02 | 09:56 | top | 92.80 | 09:58 | +4.70% |
| 2026-12-02 | 10:28 | FALSE BUY | 86.65 | 10:28 | +1.56% |
| 2026-12-03 | 09:30 | bottom | 93.66 | missed |  |
| 2026-12-03 | 09:38 | FALSE SELL | 95.75 | 09:38 | -2.04% |
| 2026-12-03 | 09:59 | FALSE SELL | 98.19 | 09:59 | -0.34% |
| 2026-12-03 | 10:19 | top | 99.45 | 10:20 | +1.60% |
| 2026-12-03 | 10:38 | bottom | 95.86 | missed |  |

### Test week, turn by turn

| Day | Time | What | Price | Signal at | 30 min later (signal's way) |
|---|---|---|---|---|---|
| 2026-11-23 | 09:30 | top | 99.07 | missed |  |
| 2026-11-23 | 09:37 | FALSE BUY | 95.59 | 09:37 | -2.70% |
| 2026-11-23 | 09:49 | FALSE BUY | 91.70 | 09:49 | +2.52% |
| 2026-11-23 | 09:53 | bottom | 88.30 | missed |  |
| 2026-11-23 | 10:32 | top | 95.62 | missed |  |
| 2026-11-24 | 09:30 | top | 83.82 | missed |  |
| 2026-11-24 | 09:39 | bottom | 78.85 | missed |  |
| 2026-11-24 | 09:46 | top | 82.02 | missed |  |
| 2026-11-24 | 10:09 | FALSE BUY | 79.00 | 10:09 | -3.98% |
| 2026-11-24 | 10:20 | FALSE BUY | 77.56 | 10:20 | -2.06% |
| 2026-11-24 | 10:31 | FALSE BUY | 76.80 | 10:31 | -1.99% |
| 2026-11-24 | 10:45 | FALSE BUY | 75.56 | 10:45 | +0.05% |
| 2026-11-25 | 09:32 | top | 72.52 | missed |  |
| 2026-11-25 | 09:45 | bottom | 69.03 | missed |  |
| 2026-11-25 | 10:00 | top | 72.60 | missed |  |
| 2026-11-25 | 10:21 | FALSE BUY | 69.28 | 10:21 | -1.63% |
| 2026-11-25 | 10:48 | FALSE BUY | 68.26 | 10:48 | -1.35% |
| 2026-11-27 | 09:30 | top | 79.92 | missed |  |
| 2026-11-27 | 09:34 | bottom | 77.10 | 09:36 | +0.79% |
| 2026-11-27 | 09:50 | FALSE BUY | 79.30 | 09:50 | +1.26% |
| 2026-11-27 | 09:59 | FALSE SELL | 79.37 | 09:59 | -3.24% |
| 2026-11-27 | 10:15 | FALSE SELL | 80.90 | 10:15 | -4.29% |
| 2026-11-27 | 10:41 | FALSE SELL | 83.00 | 10:41 | +0.08% |

## Rule set 2: {'look': 15, 'move': 2.5, 'age': 3, 'z': 1.5, 'cvd': 'with', 'conf': 'engulf', 'gap': 10}

Fit week: caught 5 of 12 turns, 5 false signals; all 10 signals: 60.0% right after 30 min, avg +0.86%.
**Test week: caught 1 of 11, 6 false signals; all 7 signals: 57.1% right after 30 min, avg -1.15%.**

## Rule set 3: {'look': 20, 'move': 2.5, 'age': 3, 'z': 1.5, 'cvd': 'any', 'conf': 'engulf', 'gap': 10}

Fit week: caught 5 of 12 turns, 5 false signals; all 10 signals: 60.0% right after 30 min, avg +0.86%.
**Test week: caught 1 of 11, 11 false signals; all 12 signals: 33.3% right after 30 min, avg -1.48%.**

## Rule set 4: {'look': 20, 'move': 2.5, 'age': 3, 'z': 1.5, 'cvd': 'with', 'conf': 'engulf', 'gap': 10}

Fit week: caught 5 of 12 turns, 5 false signals; all 10 signals: 60.0% right after 30 min, avg +0.86%.
**Test week: caught 2 of 11, 6 false signals; all 8 signals: 50.0% right after 30 min, avg -0.9%.**

## Rule set 5: {'look': 30, 'move': 2.0, 'age': 3, 'z': 1.0, 'cvd': 'any', 'conf': 'engulf', 'gap': 10}

Fit week: caught 6 of 12 turns, 7 false signals; all 13 signals: 46.2% right after 30 min, avg +0.26%.
**Test week: caught 4 of 11, 13 false signals; all 17 signals: 35.3% right after 30 min, avg -1.05%.**

