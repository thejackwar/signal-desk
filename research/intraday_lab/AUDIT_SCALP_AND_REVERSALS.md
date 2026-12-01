# Audit of Scalp alerts tier A + reversal tests (1 Dec 2026)

## 1. Scalp alerts tier A (engine/ai_scalp.py on main, research/ai_scalp/trades.json.gz)
Code check: signals use only closed candles; "top 3" is known at 09:35; stop-first when a candle touches both; no look-ahead found.
Problems found:
- **Selection**: tier A = the cells positive in BOTH halves, chosen out of 56 setup × side × filter cells (7 qualified),
  so the "unseen" half was used to pick them — no untouched test data is left.
- **Significance**: A1 pullback SHORT top-3: n=228, +$6.40/trade, t=1.42. A2 levelbreak LONG VWAP: n=417, +$5.58, t=1.71.
  Placebo (day-level sign flips, no edge): the best of those cells shows t=2.27 by chance (median), 3.69 at the 95th pct.
  Tier A is weaker than what luck alone produces when picking the best of 56.
- **Costs**: none in the backtest; entry at the signal candle's close. Median NBBO spread of these 32 stocks when in play,
  09:35-11:30: 6.5 bps (1.2 NVDA … 17 STX). Spread alone ≈ $6.8 per $10k round trip → tier A ≈ −$1/trade;
  −$5 with 2 bps/side extra (CFD mark-up/slippage).
Verdict: no evidence of an edge; treat tier A like tier B.

## 2. Reversal / fade (reversal.py, sequential, market orders, spread paid, +$50/−$100, flat 11:30, 2 years)
| Strategy | Prior year held $/trade (t) | Months + | This year held $/trade (t) | Months + |
|---|---|---|---|---|
| Flush + CVD turn (flush_turn v2 rules), entries to 10:30 | −13.96 (−7.8) | 0/12 | −13.72 (−7.7) | 1/12 |
| … spread ≤ 8 bps at the signal | −3.17 (−1.1) | 4/12 | −0.72 (−0.2) | 5/12 |
| Fade the move since the open at 10:00 | −16.60 | 0/12 | −13.88 | 0/12 |
| Fade at 10:00, move ≥ 1.5%, spread ≤ 8 bps | −12.41 | 2/12 | −0.45 | 6/12 |
Full table: results_reversal.json. No variant is positive in either year.
