# Scale-in reversal backtest - AI stocks, 2026-05-28 to 2026-12-04 (133 sessions)

32 AI stocks, entries 09:35-11:30 New York, everything closed by 11:45. Buying power $10,000: 25% at the bottom, 50% of the rest on confirmation, the rest after a dip. No trading costs. Rules and variants: the top of engine/scale_in.py.

**unseen** = 2026-05-28 to 2026-11-12 (118 sessions): the variants were NOT designed on this, so it is the fair test. **design** = 2026-11-13 to 2026-12-04 (15 sessions): the 3 weeks the variants came from (looks better than it is).

Combos: **base** first run (3 a day, small dip); **A** no cap; **B** no cap + dip 0.3%; **C** no cap + dip 0.5%; **F** no cap + strong stocks; **D** no cap + dip 0.3% + strong; **E** no cap + dip 0.5% + strong.

## One trade at a time, whole account - scale-in, let it run - unseen (118 sessions)

Total $ (trades, win %, green days). One trade at a time across all 32 stocks.

| Version | base | A | B | C | F | D | E |
|---|---|---|---|---|---|---|---|
| v1 strict VWAP pullback | -603 (717, 34.0%, 52/118) | -410 (719, 34.4%, 51/118) | -914 (699, 34.9%, 50/118) | -1,187 (685, 36.6%, 49/118) | +502 (601, 38.9%, 58/118) | -113 (581, 38.7%, 56/118) | -328 (574, 40.6%, 55/118) |
| v2 medium VWAP pullback | -790 (1071, 29.7%, 55/118) | -351 (1142, 29.9%, 52/118) | +131 (1089, 31.1%, 58/118) | -230 (1093, 32.2%, 58/118) | +674 (1058, 32.8%, 57/118) | +218 (1032, 32.8%, 61/118) | +288 (1020, 33.5%, 61/118) |
| v3 loose VWAP touch | +1,654 (1066, 35.5%, 64/118) | +451 (1124, 32.7%, 54/118) | +858 (1037, 35.3%, 63/118) | +739 (1021, 36.7%, 54/118) | +1,311 (1136, 33.6%, 57/118) | +1,024 (1096, 33.4%, 58/118) | +916 (1066, 35.3%, 58/118) |
| v4 strict swing bottom | +170 (1038, 33.5%, 51/118) | -10 (1043, 33.9%, 53/118) | -1,134 (1009, 34.5%, 48/118) | -981 (1000, 34.9%, 50/118) | -700 (716, 35.8%, 56/118) | -1,074 (662, 37.0%, 51/118) | -1,152 (654, 38.1%, 48/118) |
| v5 loose swing bottom | +324 (1232, 31.0%, 55/118) | -190 (1336, 29.9%, 55/118) | -1,731 (1282, 31.1%, 49/118) | -1,602 (1281, 31.2%, 47/118) | +1,536 (1225, 33.3%, 58/118) | +909 (1171, 33.9%, 55/118) | +779 (1148, 35.1%, 53/118) |

## One trade at a time, whole account - scale-in, let it run - design (15 sessions)

Total $ (trades, win %, green days). One trade at a time across all 32 stocks.

| Version | base | A | B | C | F | D | E |
|---|---|---|---|---|---|---|---|
| v1 strict VWAP pullback | -176 (87, 32.2%, 3/15) | -196 (89, 31.5%, 3/15) | +25 (83, 33.7%, 6/15) | -31 (80, 35.0%, 4/15) | -102 (75, 32.0%, 8/15) | -178 (72, 33.3%, 7/15) | -177 (69, 34.8%, 7/15) |
| v2 medium VWAP pullback | -191 (145, 30.3%, 5/15) | -65 (155, 31.6%, 7/15) | +117 (149, 32.9%, 7/15) | +51 (150, 36.7%, 7/15) | -16 (140, 31.4%, 8/15) | -165 (136, 30.9%, 6/15) | -147 (136, 33.8%, 7/15) |
| v3 loose VWAP touch | +216 (176, 29.5%, 9/15) | -220 (178, 28.1%, 5/15) | -319 (171, 28.1%, 6/15) | -310 (164, 30.5%, 7/15) | +395 (168, 34.5%, 10/15) | +148 (169, 32.0%, 9/15) | +39 (166, 32.5%, 10/15) |
| v4 strict swing bottom | +399 (161, 33.5%, 8/15) | +387 (164, 33.5%, 9/15) | +100 (146, 36.3%, 8/15) | +14 (146, 36.3%, 8/15) | -190 (100, 34.0%, 8/15) | -121 (93, 35.5%, 7/15) | -134 (93, 35.5%, 7/15) |
| v5 loose swing bottom | -479 (203, 30.0%, 5/15) | -470 (224, 30.4%, 5/15) | -263 (216, 30.6%, 5/15) | -214 (216, 31.9%, 6/15) | +108 (190, 33.7%, 9/15) | +76 (186, 33.3%, 8/15) | +167 (185, 35.7%, 9/15) |

## One trade at a time, whole account - scale-in, out at +0.5% - unseen (118 sessions)

Total $ (trades, win %, green days). One trade at a time across all 32 stocks.

| Version | base | A | B | C | F | D | E |
|---|---|---|---|---|---|---|---|
| v1 strict VWAP pullback | -356 (791, 39.8%, 57/118) | -182 (791, 40.2%, 58/118) | -302 (772, 42.4%, 59/118) | -361 (754, 44.3%, 58/118) | +616 (658, 44.4%, 65/118) | -30 (636, 45.4%, 61/118) | +97 (622, 47.3%, 57/118) |
| v2 medium VWAP pullback | +484 (1196, 37.9%, 62/118) | +130 (1279, 37.3%, 57/118) | +51 (1219, 39.1%, 56/118) | +150 (1214, 40.9%, 64/118) | +1,363 (1236, 40.2%, 59/118) | +454 (1183, 40.7%, 62/118) | +814 (1165, 42.7%, 63/118) |
| v3 loose VWAP touch | +1,221 (1328, 40.7%, 61/118) | +229 (1362, 38.8%, 58/118) | +1,033 (1306, 41.6%, 61/118) | +1,435 (1296, 43.6%, 66/118) | +1,240 (1345, 40.3%, 66/118) | +983 (1336, 41.2%, 67/118) | +867 (1300, 42.5%, 60/118) |
| v4 strict swing bottom | +894 (1173, 43.6%, 66/118) | +728 (1187, 43.6%, 64/118) | +568 (1143, 46.0%, 62/118) | +563 (1143, 46.3%, 61/118) | -207 (779, 42.1%, 57/118) | -476 (737, 44.0%, 54/118) | -398 (729, 45.0%, 53/118) |
| v5 loose swing bottom | +1,288 (1497, 38.5%, 70/118) | +2,050 (1602, 38.8%, 73/118) | +794 (1506, 40.1%, 64/118) | +580 (1509, 40.4%, 63/118) | +3,104 (1416, 39.8%, 75/118) | +1,635 (1372, 40.2%, 67/118) | +1,721 (1356, 41.2%, 71/118) |

## One trade at a time, whole account - scale-in, out at +0.5% - design (15 sessions)

Total $ (trades, win %, green days). One trade at a time across all 32 stocks.

| Version | base | A | B | C | F | D | E |
|---|---|---|---|---|---|---|---|
| v1 strict VWAP pullback | -18 (95, 45.3%, 6/15) | -7 (98, 44.9%, 6/15) | -75 (94, 46.8%, 6/15) | -133 (91, 48.4%, 6/15) | +256 (82, 50.0%, 9/15) | +73 (79, 49.4%, 6/15) | +182 (77, 54.5%, 7/15) |
| v2 medium VWAP pullback | -75 (167, 42.5%, 7/15) | +111 (181, 45.3%, 7/15) | -45 (168, 44.0%, 7/15) | +236 (168, 50.0%, 7/15) | -218 (159, 42.8%, 6/15) | -403 (158, 42.4%, 5/15) | -167 (157, 45.9%, 6/15) |
| v3 loose VWAP touch | +25 (195, 40.5%, 8/15) | -276 (203, 37.9%, 7/15) | -145 (194, 39.7%, 6/15) | +80 (201, 42.8%, 7/15) | -273 (191, 37.2%, 6/15) | -284 (191, 38.7%, 6/15) | -412 (192, 39.6%, 5/15) |
| v4 strict swing bottom | -87 (177, 46.3%, 9/15) | +153 (178, 48.3%, 10/15) | -45 (148, 48.6%, 6/15) | -57 (147, 48.3%, 6/15) | -229 (109, 39.4%, 7/15) | -182 (101, 42.6%, 8/15) | -201 (101, 42.6%, 8/15) |
| v5 loose swing bottom | -722 (238, 37.4%, 3/15) | -646 (244, 36.5%, 6/15) | -488 (231, 39.0%, 5/15) | -433 (230, 40.0%, 5/15) | -143 (205, 39.5%, 8/15) | +306 (199, 44.7%, 9/15) | +329 (206, 45.1%, 9/15) |

## One trade at a time, whole account - all-in, let it run - unseen (118 sessions)

Total $ (trades, win %, green days). One trade at a time across all 32 stocks.

| Version | base | A | B | C | F | D | E |
|---|---|---|---|---|---|---|---|
| v1 strict VWAP pullback | -2,311 (717, 40.6%, 55/118) | -2,004 (716, 41.2%, 55/118) | -2,318 (712, 40.7%, 53/118) | -2,314 (713, 40.7%, 53/118) | +489 (600, 44.2%, 59/118) | +456 (596, 44.1%, 59/118) | +511 (597, 44.1%, 59/118) |
| v2 medium VWAP pullback | -709 (1073, 36.4%, 63/118) | +942 (1144, 37.2%, 60/118) | +909 (1150, 37.0%, 63/118) | +607 (1167, 36.8%, 63/118) | -379 (1102, 37.3%, 59/118) | -921 (1104, 36.8%, 54/118) | -1,035 (1106, 36.4%, 54/118) |
| v3 loose VWAP touch | +4,323 (1085, 40.5%, 63/118) | +2,922 (1119, 39.4%, 61/118) | +3,825 (1117, 40.1%, 64/118) | +4,067 (1120, 40.3%, 62/118) | -1,530 (1157, 35.7%, 57/118) | -501 (1139, 36.7%, 60/118) | -537 (1132, 37.0%, 59/118) |
| v4 strict swing bottom | -2,529 (1046, 39.3%, 56/118) | -3,886 (1053, 38.2%, 54/118) | -4,247 (1057, 38.1%, 53/118) | -4,247 (1057, 38.1%, 53/118) | -1,463 (694, 41.2%, 58/118) | -1,463 (694, 41.2%, 58/118) | -1,435 (689, 41.1%, 59/118) |
| v5 loose swing bottom | +3,531 (1188, 38.8%, 67/118) | -742 (1336, 36.2%, 56/118) | -1,524 (1339, 35.5%, 54/118) | -1,481 (1334, 35.6%, 54/118) | -1,375 (1201, 35.7%, 52/118) | -1,729 (1204, 35.6%, 52/118) | -1,615 (1198, 35.8%, 51/118) |

## One trade at a time, whole account - all-in, let it run - design (15 sessions)

Total $ (trades, win %, green days). One trade at a time across all 32 stocks.

| Version | base | A | B | C | F | D | E |
|---|---|---|---|---|---|---|---|
| v1 strict VWAP pullback | -159 (86, 45.3%, 6/15) | -242 (88, 44.3%, 6/15) | -204 (87, 44.8%, 6/15) | -256 (86, 44.2%, 6/15) | -265 (76, 42.1%, 8/15) | -227 (75, 42.7%, 8/15) | -227 (75, 42.7%, 8/15) |
| v2 medium VWAP pullback | -609 (150, 40.0%, 7/15) | -68 (159, 42.1%, 7/15) | -65 (156, 42.9%, 7/15) | -90 (157, 43.3%, 7/15) | -1,113 (141, 37.6%, 6/15) | -1,081 (140, 37.9%, 6/15) | -1,049 (138, 38.4%, 6/15) |
| v3 loose VWAP touch | +239 (156, 37.8%, 7/15) | +363 (163, 40.5%, 7/15) | -249 (164, 37.2%, 6/15) | -249 (164, 37.2%, 6/15) | +8 (172, 37.8%, 8/15) | -238 (176, 36.4%, 7/15) | -208 (175, 36.6%, 7/15) |
| v4 strict swing bottom | -504 (149, 38.3%, 7/15) | -468 (153, 38.6%, 7/15) | -516 (153, 38.6%, 7/15) | -516 (153, 38.6%, 7/15) | -391 (99, 40.4%, 6/15) | -357 (98, 40.8%, 6/15) | -357 (98, 40.8%, 6/15) |
| v5 loose swing bottom | +45 (193, 37.8%, 8/15) | -676 (226, 34.5%, 7/15) | -607 (227, 34.8%, 7/15) | -607 (227, 34.8%, 7/15) | +575 (187, 39.0%, 9/15) | +546 (188, 39.4%, 9/15) | +544 (189, 39.2%, 9/15) |

## Every signal, scale-in let it run - unseen: avg $ per trade LONG / SHORT (trades)

| Version | base | A | B | C | F | D | E |
|---|---|---|---|---|---|---|---|
| v1 strict VWAP pullback | -1.13 / 1.16 (2477) | -1.16 / 1.1 (2529) | -1.06 / 1.02 (2507) | -1.24 / 1.0 (2487) | -0.88 / 1.3 (1723) | -0.83 / 1.35 (1710) | -0.83 / 1.05 (1697) |
| v2 medium VWAP pullback | 0.39 / -0.36 (7778) | 0.12 / -0.38 (9448) | -0.35 / -0.33 (9320) | -0.18 / -0.23 (9205) | 0.71 / -0.18 (5649) | 0.12 / -0.32 (5594) | 0.19 / -0.17 (5536) |
| v3 loose VWAP touch | -0.26 / 0.16 (17715) | -0.1 / 0.05 (26331) | -0.25 / 0.08 (25578) | -0.22 / 0.18 (25250) | 0.11 / 0.3 (11345) | 0.0 / 0.3 (11124) | -0.0 / 0.41 (10968) |
| v4 strict swing bottom | 0.21 / -0.94 (9785) | 0.16 / -0.93 (10693) | 0.12 / -0.73 (10638) | 0.13 / -0.78 (10632) | -0.06 / -1.77 (2133) | -0.25 / -1.89 (2126) | -0.11 / -2.14 (2122) |
| v5 loose swing bottom | -0.19 / -0.24 (20195) | -0.18 / -0.52 (31973) | -0.34 / -0.48 (31434) | -0.31 / -0.48 (31347) | -0.13 / -0.13 (8801) | -0.26 / -0.34 (8703) | -0.23 / -0.37 (8660) |

## The third entry on its own - unseen: $ per $1,000 put in (how often it filled)

| Version | base | A | B | C | F | D | E |
|---|---|---|---|---|---|---|---|
| v1 strict VWAP pullback | -0.01 (31%) | -0.01 (31%) | -0.23 (23%) | -0.70 (10%) | -0.13 (32%) | -0.23 (24%) | -0.77 (12%) |
| v2 medium VWAP pullback | -0.08 (26%) | -0.08 (26%) | -0.26 (17%) | -0.38 (8%) | +0.06 (26%) | -0.22 (19%) | -0.47 (9%) |
| v3 loose VWAP touch | -0.09 (27%) | -0.04 (27%) | -0.15 (16%) | -0.19 (7%) | -0.04 (27%) | -0.12 (20%) | -0.22 (10%) |
| v4 strict swing bottom | -0.07 (28%) | -0.09 (28%) | -0.12 (4%) | -0.33 (2%) | -0.08 (28%) | -0.43 (10%) | -0.60 (4%) |
| v5 loose swing bottom | +0.04 (24%) | -0.01 (24%) | -0.08 (7%) | -0.10 (3%) | +0.04 (24%) | -0.16 (13%) | -0.39 (6%) |

## Every signal, scale-in let it run - design: avg $ per trade LONG / SHORT (trades)

| Version | base | A | B | C | F | D | E |
|---|---|---|---|---|---|---|---|
| v1 strict VWAP pullback | -6.78 / -5.31 (286) | -6.66 / -5.44 (293) | -5.9 / -5.57 (289) | -5.46 / -5.23 (285) | -8.29 / -2.25 (184) | -8.92 / -3.43 (182) | -8.23 / -3.58 (181) |
| v2 medium VWAP pullback | -3.42 / -2.47 (953) | -0.89 / -2.31 (1123) | -1.45 / -2.74 (1107) | -1.7 / -2.68 (1098) | -2.12 / -3.91 (619) | -2.47 / -4.4 (612) | -2.68 / -3.79 (608) |
| v3 loose VWAP touch | -1.5 / -0.63 (2205) | -0.43 / -0.79 (3235) | -0.84 / -1.15 (3180) | -1.15 / -1.03 (3160) | 0.35 / 0.1 (1358) | 0.1 / -0.44 (1342) | -0.65 / -0.37 (1340) |
| v4 strict swing bottom | -1.02 / -1.39 (1204) | -0.94 / -1.66 (1348) | -0.8 / -1.21 (1343) | -0.77 / -1.1 (1343) | -3.2 / -8.15 (334) | -2.89 / -7.62 (333) | -2.95 / -7.71 (333) |
| v5 loose swing bottom | -2.33 / 2.4 (2680) | -1.59 / 0.95 (4628) | -1.49 / 1.2 (4562) | -1.61 / 1.24 (4552) | -2.6 / 1.27 (1348) | -2.57 / 1.65 (1326) | -2.74 / 1.93 (1320) |

## The third entry on its own - design: $ per $1,000 put in (how often it filled)

| Version | base | A | B | C | F | D | E |
|---|---|---|---|---|---|---|---|
| v1 strict VWAP pullback | -0.58 (24%) | -0.69 (25%) | -1.29 (20%) | -1.92 (10%) | -0.57 (24%) | -1.46 (21%) | -2.57 (8%) |
| v2 medium VWAP pullback | -0.28 (21%) | -0.05 (22%) | -0.52 (16%) | -1.16 (9%) | -0.46 (21%) | -0.90 (16%) | -1.05 (7%) |
| v3 loose VWAP touch | +0.11 (23%) | +0.11 (23%) | -0.19 (16%) | -0.64 (9%) | +0.43 (23%) | +0.53 (18%) | +0.15 (10%) |
| v4 strict swing bottom | -0.04 (22%) | -0.09 (23%) | -0.22 (4%) | -0.64 (2%) | -0.62 (22%) | -0.51 (7%) | -1.47 (3%) |
| v5 loose swing bottom | +0.41 (20%) | +0.07 (20%) | +0.31 (7%) | +0.02 (4%) | -0.07 (20%) | +0.04 (11%) | +0.15 (6%) |

## His reference trade: SNDK 4 Dec 2026, longs (bought 99.38 / 99.52 / 100.44, out about 101.35)

| Combo | Version | Signal | Fills (price / $ / time) | Exit (let it run) | $ |
|---|---|---|---|---|---|
| A | v2 | 09:51 | 98.58 / 2,500 / 09:51; 100.17 / 3,750 / 09:52 | 99.53 breakeven 09:54 | +0.38 |
| A | v2 | 10:30 | 99.17 / 2,500 / 10:30; 100.54 / 3,750 / 10:37 | 99.99 breakeven 10:38 | +0.28 |
| A | v2 | 10:40 | 100.43 / 2,500 / 10:40; 100.56 / 3,750 / 10:41 | 101.06 trail 10:45 | +34.42 |
| A | v2 | 10:51 | 99.32 / 2,500 / 10:51; 99.72 / 3,750 / 10:53; 100.97 / 3,750 / 10:58 | 100.24 stop 11:00 | +15.48 |
| A | v3 | 10:40 | 100.43 / 2,500 / 10:40; 100.56 / 3,750 / 10:41 | 101.06 trail 10:45 | +34.42 |
| A | v3 | 10:51 | 99.32 / 2,500 / 10:51; 99.72 / 3,750 / 10:53; 100.97 / 3,750 / 10:58 | 100.24 stop 11:00 | +15.48 |
| A | v3 | 11:03 | 100.75 / 2,500 / 11:03 | 100.75 breakeven 11:05 | -0.17 |
| B | v2 | 09:51 | 98.58 / 2,500 / 09:51; 100.17 / 3,750 / 09:52 | 99.53 breakeven 09:54 | +0.38 |
| B | v2 | 10:30 | 99.17 / 2,500 / 10:30; 100.54 / 3,750 / 10:37 | 99.99 breakeven 10:38 | +0.28 |
| B | v2 | 10:40 | 100.43 / 2,500 / 10:40; 100.56 / 3,750 / 10:41 | 101.06 trail 10:45 | +34.42 |
| B | v2 | 10:51 | 99.32 / 2,500 / 10:51; 99.72 / 3,750 / 10:53; 100.30 / 3,750 / 10:55 | 100.22 trail 11:00 | +38.38 |
| B | v3 | 10:40 | 100.43 / 2,500 / 10:40; 100.56 / 3,750 / 10:41 | 101.06 trail 10:45 | +34.42 |
| B | v3 | 10:51 | 99.32 / 2,500 / 10:51; 99.72 / 3,750 / 10:53; 100.30 / 3,750 / 10:55 | 100.22 trail 11:00 | +38.38 |
| B | v3 | 11:03 | 100.75 / 2,500 / 11:03 | 100.75 breakeven 11:05 | -0.17 |
| D | v2 | 09:51 | 98.58 / 2,500 / 09:51; 100.17 / 3,750 / 09:52 | 99.53 breakeven 09:54 | +0.38 |
| D | v2 | 10:30 | 99.17 / 2,500 / 10:30; 100.54 / 3,750 / 10:37 | 99.99 breakeven 10:38 | +0.28 |
| D | v2 | 10:40 | 100.43 / 2,500 / 10:40; 100.56 / 3,750 / 10:41 | 101.06 trail 10:45 | +34.42 |
| D | v2 | 10:51 | 99.32 / 2,500 / 10:51; 99.72 / 3,750 / 10:53; 100.30 / 3,750 / 10:55 | 100.22 trail 11:00 | +38.38 |
| D | v3 | 10:40 | 100.43 / 2,500 / 10:40; 100.56 / 3,750 / 10:41 | 101.06 trail 10:45 | +34.42 |
| D | v3 | 10:51 | 99.32 / 2,500 / 10:51; 99.72 / 3,750 / 10:53; 100.30 / 3,750 / 10:55 | 100.22 trail 11:00 | +38.38 |
| D | v3 | 11:03 | 100.75 / 2,500 / 11:03 | 100.75 breakeven 11:05 | -0.17 |
| base | v2 | 09:51 | 98.58 / 2,500 / 09:51; 100.17 / 3,750 / 09:52 | 99.53 breakeven 09:54 | +0.38 |
| base | v2 | 10:30 | 99.17 / 2,500 / 10:30; 100.54 / 3,750 / 10:37 | 99.99 breakeven 10:38 | +0.28 |
| base | v2 | 10:40 | 100.43 / 2,500 / 10:40; 100.56 / 3,750 / 10:41 | 101.06 trail 10:45 | +34.42 |
| base | v3 | 10:40 | 100.43 / 2,500 / 10:40; 100.56 / 3,750 / 10:41 | 101.06 trail 10:45 | +34.42 |
| base | v3 | 10:51 | 99.32 / 2,500 / 10:51; 99.72 / 3,750 / 10:53; 100.97 / 3,750 / 10:58 | 100.24 stop 11:00 | +15.48 |
| base | v3 | 11:03 | 100.75 / 2,500 / 11:03 | 100.75 breakeven 11:05 | -0.17 |

Win % counts a trade closed at the average price as not a win. A gap through the stop fills at the open. Every trade, with its fills, in trades.json.gz.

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
