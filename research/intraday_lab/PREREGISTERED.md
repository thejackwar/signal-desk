# Out-of-sample candidates — frozen BEFORE the Dec 2024 – Nov 2025 data was seen

Rules: S&P 500 Stocks in Play (top 30 by opening-5-min RVOL), 09:30–11:30 ET, flat at 11:30,
$10,000 position (= $2,000 × 5), WIN = +$50 reached first, LOSS = −$100 reached first, undecided → closed at 11:30.
Spread (NBBO) is charged; "exchange limit" = limit order resting on the exchange bid/ask (no spread on entry);
"CFD" = broker fills the limit at its own ask/bid (full spread on entry).

All candidates were chosen after looking at Dec 2025 – Nov 2026. They count only if they hold on the prior year.

| ID | Candidate | In-sample (Dec25–Nov26) $/trade, held | Months + |
|---|---|---|---|
| P1 | LEVEL trend (buy support / sell resistance with VWAP+open bias), spread ≤ 8 bps, exchange limit | +$2.95 | 8/12 |
| P2 | same as P1, CFD costs | −$0.61 | 2/12 |
| P3 | ORB 15-min breakout, top 20, only entries with spread ≤ 5 bps (market order) | +$5.42 | 9/12 |
| P4 | LIMIT drive → pullback 38–62% + CVD holds + turning, spread ≤ 5 bps | +$3.63 | 8/12 |
| P5 | LIMIT every pullback, spread ≤ 8 bps, 1-min bars ≥ 0.25%, CVD 5-min with me, 2 of 3 candles with me | +$2.58 | 7/12 |
| P6 | LEVEL trend, start 10:00, exchange limit (no spread filter) | +$0.58 | 4/12 |

Pass = positive $/trade (held) AND positive in at least 7 of 12 months on the prior year.

## Result on Dec 2024 – Nov 2025 (run after freezing, 1 Dec 2026)

| ID | Prior year $/trade (held) | Months + (held) | Verdict |
|---|---|---|---|
| P1 | +$3.76 (n=7,941) | 12/12 | PASS |
| P2 | +$0.55 | 7/12 | borderline pass |
| P3 | −$1.25 | 5/12 | fail |
| P4 | −$6.37 | 3/12 | fail |
| P5 | −$13.05 | 3/12 | fail |
| P6 | +$1.24 | 8/12 | pass (weak) |

Stress test (robust.py): P1 shrinks to +$2.71 / +$1.74 (prior / this year) if a fill needs 2 bps of trade-through,
and to ≈ $0 at 5 bps or if orders live only 5 minutes → the edge depends on being filled right at the level.
VWAP ±1σ/±2σ levels were positive in both years; VWAP itself and the 61.8% Fibonacci level were not.

## RETRACTION (1 Dec 2026, 12:40) — P1/P2/P6 were a look-ahead artifact

While wiring P1 into a live scanner, the parity check found a bug in `levels.strat_D`: when an order was not filled
within its 20-minute life, the loop went back to the bar right after it was placed and picked a NEW order from there.
A live trader would still have the first order resting during those minutes; only the backtest knew it would never fill
(= the price never came back to that level), which is information about the future.
`levels.strat_D_seq` simulates orders strictly in time order (seqcheck.py):

| P1 handled sequentially | Prior year $/trade (held) | Months + | This year $/trade (held) | Months + |
|---|---|---|---|---|
| order rests up to 20 min | −$3.53 | 2/12 | −$3.63 | 1/12 |
| re-placed every minute | −$1.97 | 3/12 | −$4.01 | 1/12 |

No candidate has an edge. The LIMIT pullback/scalp variants (backtest.pullback_entries with limit=True) share the same
re-pick pattern; they were already negative and would be at least as bad when sequential.
