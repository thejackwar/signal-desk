# Trend scout: spotting the first two hours' big moves early (AI basket)

32 AI stocks, sessions 2026-05-28 to 2026-12-01; trained before 2026-09-30 (86 sessions), judged on 2026-09-30 onward (44 sessions, unseen). Entries 09:35-11:20 New York; a big move = +1.5% the alert's way before -0.5% against, by 11:30.

## How common big moves are (any minute, unseen part)

| Label | Long entries that work | Short entries that work | Stock-days with one (long / short) |
|---|---|---|---|
| 1.5/0.5 | 12.6% | 13.4% | 68% / 65% |
| 1/0.4 | 20.4% | 20.4% | 88% / 86% |
| 2/0.7 | 8.5% | 10.0% | 50% / 47% |

## LONG

Base rate (a random minute is a big-move entry): first part 12.3%, unseen 12.6%.

| Model | AUC first part | AUC unseen | Alerts/day | Unseen alerts | Became a big move % | Right after 30 min % | Avg move 30 min % | Avg move to 11:30 % | Reversals % |
|---|---|---|---|---|---|---|---|---|---|
| logistic | 0.717 | 0.657 | 2 | 158 (3.59/day) | 20.9 | 46.2 | -0.275 | -0.898 | 69.6 |
| logistic | 0.717 | 0.657 | 5 | 272 (6.18/day) | 19.9 | 46.7 | -0.261 | -0.874 | 59.6 |
| logistic | 0.717 | 0.657 | 10 | 442 (10.05/day) | 21.3 | 47.5 | -0.166 | -0.6 | 50.9 |
| trees | 0.800 | 0.665 | 2 | 236 (5.36/day) | 22.5 | 36.0 | -0.731 | -0.845 | 62.7 |
| trees | 0.800 | 0.665 | 5 | 364 (8.27/day) | 18.1 | 39.6 | -0.448 | -0.704 | 56.0 |
| trees | 0.800 | 0.665 | 10 | 580 (13.18/day) | 22.8 | 47.4 | -0.168 | -0.451 | 48.3 |

What the logistic model leans on (standardized weights, + = favours a big move the trade's way):

range -2.07, d_lo +2.06, d_hi -2.05, t -0.69, s_open -0.50, vw_pct -0.25, s_vw +0.21, q_open +0.19, prev_rng +0.16, or_pos +0.15, rvol5 +0.13, above -0.09

## SHORT

Base rate (a random minute is a big-move entry): first part 12.9%, unseen 13.4%.

| Model | AUC first part | AUC unseen | Alerts/day | Unseen alerts | Became a big move % | Right after 30 min % | Avg move 30 min % | Avg move to 11:30 % | Reversals % |
|---|---|---|---|---|---|---|---|---|---|
| logistic | 0.738 | 0.711 | 2 | 72 (1.64/day) | 23.6 | 56.9 | 0.66 | 0.913 | 36.1 |
| logistic | 0.738 | 0.711 | 5 | 202 (4.59/day) | 30.2 | 56.4 | 0.364 | 0.545 | 35.6 |
| logistic | 0.738 | 0.711 | 10 | 385 (8.75/day) | 26.0 | 55.1 | 0.208 | 0.442 | 36.4 |
| trees | 0.814 | 0.696 | 2 | 94 (2.14/day) | 16.0 | 48.8 | -0.163 | -0.071 | 60.6 |
| trees | 0.814 | 0.696 | 5 | 243 (5.52/day) | 27.6 | 55.6 | 0.157 | 0.282 | 43.6 |
| trees | 0.814 | 0.696 | 10 | 465 (10.57/day) | 22.6 | 55.0 | 0.154 | 0.181 | 37.4 |

What the logistic model leans on (standardized weights, + = favours a big move the trade's way):

d_hi -3.13, range -2.96, d_lo +2.65, t -0.74, s_open -0.23, prev_rng +0.20, s_vw +0.16, above +0.16, vw_pct -0.11, q_open +0.08, rvol_cum -0.07, rvol5 -0.07

Reading it: an alert is useful if 'Became a big move %' is well above the base rate AND 'Right after 30 min %' is well above 50 on the unseen sessions. Costs not included. Depth of market not tested (no history for stocks).
