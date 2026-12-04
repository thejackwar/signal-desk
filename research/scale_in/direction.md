# Does price go the way the bot picks? AI stocks, 2026-05-28 to 2026-12-04

From the close of the signal candle (the first entry). 'right side after N min' = the close N minutes later is above the entry (long) / below it (short). '+X% before -X%' = price moves X% the bot's way before it moves X% against it (signals where neither happened by 11:45 are left out; a candle that touches both counts as against). 50% = a coin flip. No position sizes, no profit.

unseen = before 2026-11-13 (the rules were not designed on it); design = 2026-11-13 on.

## first run (3 a day, small dip) - unseen

| Version | Side | Signals | right side after 5 min | right side after 15 min | right side after 30 min | +0.25% before -0.25% | +0.5% before -0.5% | +1% before -1% |
|---|---|---|---|---|---|---|---|---|
| v1 strict VWAP pullback | LONG | 1227 | 48.3% | 46.0% | 46.7% | 47.1% | 47.4% | 47.3% |
| v1 strict VWAP pullback | SHORT | 1250 | 51.2% | 51.5% | 49.4% | 48.9% | 52.2% | 49.9% |
| v1 strict VWAP pullback | both | 2477 | 49.8% | 48.8% | 48.0% | 48.0% | 49.8% | 48.6% |
| v2 medium VWAP pullback | LONG | 3835 | 48.9% | 48.7% | 48.1% | 47.5% | 49.2% | 49.5% |
| v2 medium VWAP pullback | SHORT | 3943 | 50.4% | 51.9% | 49.9% | 48.9% | 49.9% | 48.2% |
| v2 medium VWAP pullback | both | 7778 | 49.7% | 50.3% | 49.0% | 48.2% | 49.5% | 48.8% |
| v3 loose VWAP touch | LONG | 8785 | 50.5% | 49.5% | 49.4% | 48.8% | 50.2% | 50.7% |
| v3 loose VWAP touch | SHORT | 8930 | 49.5% | 49.9% | 49.2% | 48.1% | 49.8% | 48.9% |
| v3 loose VWAP touch | both | 17715 | 50.0% | 49.7% | 49.3% | 48.5% | 50.0% | 49.8% |
| v4 strict swing bottom | LONG | 4837 | 52.1% | 51.0% | 50.8% | 49.2% | 50.3% | 50.9% |
| v4 strict swing bottom | SHORT | 4948 | 49.5% | 50.5% | 50.7% | 47.9% | 49.5% | 49.9% |
| v4 strict swing bottom | both | 9785 | 50.8% | 50.7% | 50.7% | 48.5% | 49.9% | 50.4% |
| v5 loose swing bottom | LONG | 10077 | 50.6% | 49.1% | 49.4% | 49.0% | 50.2% | 49.3% |
| v5 loose swing bottom | SHORT | 10118 | 49.2% | 49.7% | 49.7% | 47.8% | 49.2% | 49.7% |
| v5 loose swing bottom | both | 20195 | 49.9% | 49.4% | 49.5% | 48.4% | 49.7% | 49.5% |

## first run (3 a day, small dip) - design

| Version | Side | Signals | right side after 5 min | right side after 15 min | right side after 30 min | +0.25% before -0.25% | +0.5% before -0.5% | +1% before -1% |
|---|---|---|---|---|---|---|---|---|
| v1 strict VWAP pullback | LONG | 95 | 45.3% | 36.8% | 33.7% | 38.9% | 46.2% | 37.3% |
| v1 strict VWAP pullback | SHORT | 191 | 45.5% | 49.2% | 50.8% | 49.7% | 44.8% | 45.3% |
| v1 strict VWAP pullback | both | 286 | 45.5% | 45.1% | 45.1% | 46.2% | 45.3% | 42.6% |
| v2 medium VWAP pullback | LONG | 348 | 46.6% | 41.7% | 39.4% | 44.7% | 45.5% | 45.3% |
| v2 medium VWAP pullback | SHORT | 605 | 48.6% | 50.6% | 54.9% | 50.9% | 49.1% | 51.0% |
| v2 medium VWAP pullback | both | 953 | 47.8% | 47.3% | 49.2% | 48.6% | 47.8% | 48.8% |
| v3 loose VWAP touch | LONG | 1026 | 44.4% | 43.5% | 39.3% | 47.9% | 45.3% | 41.5% |
| v3 loose VWAP touch | SHORT | 1179 | 52.8% | 53.0% | 56.3% | 51.5% | 53.1% | 53.5% |
| v3 loose VWAP touch | both | 2205 | 48.9% | 48.6% | 48.4% | 49.8% | 49.5% | 48.0% |
| v4 strict swing bottom | LONG | 669 | 43.6% | 48.0% | 46.5% | 40.7% | 45.7% | 43.9% |
| v4 strict swing bottom | SHORT | 535 | 51.0% | 59.6% | 56.6% | 48.1% | 49.9% | 54.4% |
| v4 strict swing bottom | both | 1204 | 46.9% | 53.2% | 51.0% | 44.0% | 47.6% | 48.3% |
| v5 loose swing bottom | LONG | 1368 | 43.1% | 42.4% | 42.9% | 41.0% | 43.0% | 42.3% |
| v5 loose swing bottom | SHORT | 1312 | 54.6% | 58.8% | 60.4% | 50.8% | 51.7% | 57.8% |
| v5 loose swing bottom | both | 2680 | 48.8% | 50.4% | 51.5% | 45.8% | 47.2% | 49.6% |

## no cap + strong stocks - unseen

| Version | Side | Signals | right side after 5 min | right side after 15 min | right side after 30 min | +0.25% before -0.25% | +0.5% before -0.5% | +1% before -1% |
|---|---|---|---|---|---|---|---|---|
| v1 strict VWAP pullback | LONG | 872 | 50.2% | 49.0% | 48.1% | 48.2% | 50.1% | 50.1% |
| v1 strict VWAP pullback | SHORT | 851 | 51.1% | 51.2% | 48.2% | 49.7% | 53.0% | 49.9% |
| v1 strict VWAP pullback | both | 1723 | 50.7% | 50.1% | 48.1% | 48.9% | 51.5% | 50.0% |
| v2 medium VWAP pullback | LONG | 2858 | 49.9% | 50.1% | 48.5% | 48.0% | 50.4% | 48.8% |
| v2 medium VWAP pullback | SHORT | 2791 | 49.6% | 50.5% | 48.9% | 48.5% | 50.4% | 48.6% |
| v2 medium VWAP pullback | both | 5649 | 49.7% | 50.3% | 48.7% | 48.3% | 50.4% | 48.7% |
| v3 loose VWAP touch | LONG | 5670 | 50.5% | 50.2% | 50.3% | 49.0% | 50.6% | 50.4% |
| v3 loose VWAP touch | SHORT | 5675 | 49.5% | 50.4% | 49.3% | 49.1% | 50.4% | 49.5% |
| v3 loose VWAP touch | both | 11345 | 50.0% | 50.3% | 49.8% | 49.0% | 50.5% | 49.9% |
| v4 strict swing bottom | LONG | 1104 | 56.8% | 53.4% | 51.4% | 52.2% | 54.1% | 51.7% |
| v4 strict swing bottom | SHORT | 1029 | 49.8% | 49.5% | 51.9% | 48.7% | 48.4% | 49.0% |
| v4 strict swing bottom | both | 2133 | 53.4% | 51.5% | 51.7% | 50.5% | 51.4% | 50.4% |
| v5 loose swing bottom | LONG | 4418 | 52.4% | 50.6% | 50.5% | 50.6% | 51.2% | 49.5% |
| v5 loose swing bottom | SHORT | 4383 | 49.7% | 48.8% | 48.5% | 48.2% | 48.6% | 47.8% |
| v5 loose swing bottom | both | 8801 | 51.1% | 49.7% | 49.5% | 49.4% | 49.9% | 48.6% |

## no cap + strong stocks - design

| Version | Side | Signals | right side after 5 min | right side after 15 min | right side after 30 min | +0.25% before -0.25% | +0.5% before -0.5% | +1% before -1% |
|---|---|---|---|---|---|---|---|---|
| v1 strict VWAP pullback | LONG | 71 | 49.3% | 35.2% | 33.8% | 39.4% | 48.5% | 35.1% |
| v1 strict VWAP pullback | SHORT | 113 | 45.1% | 55.8% | 56.6% | 53.1% | 47.2% | 46.6% |
| v1 strict VWAP pullback | both | 184 | 46.7% | 47.8% | 47.8% | 47.8% | 47.7% | 42.1% |
| v2 medium VWAP pullback | LONG | 267 | 50.2% | 46.1% | 41.2% | 48.7% | 51.7% | 47.9% |
| v2 medium VWAP pullback | SHORT | 352 | 46.0% | 51.1% | 53.4% | 48.9% | 46.4% | 47.9% |
| v2 medium VWAP pullback | both | 619 | 47.8% | 48.9% | 48.1% | 48.8% | 48.7% | 47.9% |
| v3 loose VWAP touch | LONG | 696 | 47.0% | 47.1% | 43.1% | 47.3% | 48.3% | 44.9% |
| v3 loose VWAP touch | SHORT | 662 | 51.4% | 56.8% | 54.2% | 51.5% | 51.5% | 53.8% |
| v3 loose VWAP touch | both | 1358 | 49.1% | 51.8% | 48.5% | 49.4% | 49.8% | 49.3% |
| v4 strict swing bottom | LONG | 205 | 43.9% | 47.3% | 44.4% | 35.6% | 43.4% | 47.1% |
| v4 strict swing bottom | SHORT | 129 | 45.0% | 50.4% | 38.0% | 49.6% | 41.2% | 40.5% |
| v4 strict swing bottom | both | 334 | 44.3% | 48.5% | 41.9% | 41.0% | 42.5% | 44.6% |
| v5 loose swing bottom | LONG | 743 | 47.4% | 47.6% | 47.2% | 44.5% | 46.6% | 46.4% |
| v5 loose swing bottom | SHORT | 605 | 55.9% | 61.2% | 54.7% | 53.4% | 52.3% | 58.6% |
| v5 loose swing bottom | both | 1348 | 51.2% | 53.7% | 50.6% | 48.5% | 49.2% | 52.0% |

