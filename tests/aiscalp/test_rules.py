"""Checks of the AI scalping rules on hand-made 1-minute days: python tests/aiscalp/test_rules.py"""
import sys
from pathlib import Path
sys.path.insert(0, str(Path(__file__).resolve().parents[2] / "engine"))
import ai_scalp as A


def day(closes, vols=None, start=570):
    """1-minute bars from a list of closes: open = previous close, 0.02 wicks."""
    bb, prev = [], closes[0]
    for k, c in enumerate(closes):
        v = (vols or [1000] * len(closes))[k]
        bb.append((start + k, prev, max(prev, c) + 0.02, min(prev, c) - 0.02, c, v, (prev + c) / 2))
        prev = c
    return bb


# ---- ORB: flat opening range 100.0-100.2, then a volume burst through the high with buying
cl = [100.1, 100.2, 100.0, 100.1, 100.15] + [100.1] * 10 + [100.6] + [100.7] * 30
vol = [1000] * 15 + [5000] + [1000] * 30
bb = day(cl, vol)
delta = {b[0]: (500 if b[4] >= b[1] else -100) for b in bb}
sig = [s for s in A.signals(bb, delta) if s["setup"] == "orb"]
assert sig and sig[0]["side"] == 1, "volume burst through the 5-minute high with buying = ORB long"
assert sig[0]["at"] == 570 + 15 + 1, "entry at the close of the breakout bar (next minute), no look-ahead"
delta_sell = {b[0]: -500 for b in bb}
assert not [s for s in A.signals(bb, delta_sell) if s["setup"] == "orb" and s["side"] == 1], \
    "no ORB long when CVD is negative (sellers)"

# ---- no CVD, no trades
assert A.signals(bb, None) == []

# ---- pullback: trend above VWAP, dip to VWAP on selling, buyers step in
up = [100 + 0.05 * k for k in range(30)]                     # steady climb, VWAP lags under price
dip = [up[-1] - 0.12 * k for k in range(1, 6)]               # pullback toward VWAP
bb = day(up + dip + [dip[-1] + 0.2] + [dip[-1] + 0.25] * 20)
vw, _ = A.series(bb, {})
delta = {}
for k, b in enumerate(bb):
    delta[b[0]] = -400 if 30 <= k < 35 else 600
sig = [s for s in A.signals(bb, delta) if s["setup"] == "pullback"]
assert any(s["side"] == 1 for s in sig), "dip to VWAP in an uptrend + buying turn = pullback long"
for s in sig:
    assert s["stop"] < s["entry"] if s["side"] > 0 else s["stop"] > s["entry"]

# ---- absorption: two pushes lower, second makes a new low but CVD is higher, then reclaim
path = [100] * 12 + [99.6, 99.3, 99.0] + [99.2] * 6 + [98.8] + [99.3, 99.5] + [99.5] * 20
bb = day(path)
delta = {b[0]: 0 for b in bb}
for k in (12, 13, 14):
    delta[570 + k] = -3000                                   # heavy selling into the first low
for k in range(15, 21):
    delta[570 + k] = 1000                                    # buyers in the bounce
delta[570 + 21] = -500                                       # the lower low on much lighter selling
delta[570 + 22] = 800                                        # buyers on the reclaim bar
sig = [s for s in A.signals(bb, delta) if s["setup"] == "absorption"]
assert sig and sig[0]["side"] == 1, "new low on weaker selling, then a close above that bar's high = long"
assert abs(sig[0]["stop"] - (98.8 - 0.02 - sig[0]["entry"] * 0.0002)) < 1e-6, "stop under the new low"

# ---- exits
bb = day([100] * 5 + [100] * 3 + [101.0] * 3, start=600)
s = {"side": 1, "entry": 100.0, "stop": 99.5, "at": 605}
r = A.simulate(s, bb, "1", 45)
assert r["why"] == "target" and r["r"] == 1.0, r
both = [(605, 100, 101, 99, 100, 1, 100)]                    # one bar hits stop and target
assert A.simulate(s, both, "1", 45)["why"] == "stop", "cautious: stop first when a bar hits both"
gap = [(605, 99.0, 99.2, 98.9, 99.1, 1, 99)]                 # opens through the stop
assert A.simulate(s, gap, "1", 45)["r"] == -2.0, "gap through the stop fills at the open"
flat = [(605 + k, 100, 100.1, 99.9, 100, 1, 100) for k in range(30)]
r = A.simulate(s, flat, "2", 10)
assert r["why"] == "time" and r["min"] == 10, "time stop after 10 minutes"
late = {"side": 1, "entry": 100.0, "stop": 99.5, "at": 700}
r = A.simulate(late, [(700 + k, 100, 100.1, 99.9, 100, 1, 100) for k in range(30)], "2", 45)
assert r["min"] == A.HARD - 700, "hard close at 11:45 New York"
print("ai_scalp rules: all checks passed")

# ---- the dollar rule: $10,000 position, +$50 (0.5%) = win, -$100 (1%) = loss, first touch decides
s = {"side": 1, "entry": 100.0, "stop": 99.5, "at": 600}
r = A.simulate_usd(s, [(600, 100, 100.3, 99.8, 100.2, 1, 100), (601, 100.2, 100.55, 100.1, 100.4, 1, 100)])
assert r["why"] == "target" and r["usd"] == 50.0, r
r = A.simulate_usd(s, [(600, 100, 100.6, 98.9, 100, 1, 100)])
assert r["why"] == "stop" and r["usd"] == -100.0, "both touched in one minute: stop first"
sh = {"side": -1, "entry": 100.0, "stop": 100.5, "at": 600}
r = A.simulate_usd(sh, [(600, 100, 100.1, 99.45, 99.6, 1, 100)])
assert r["why"] == "target" and r["usd"] == 50.0, "short wins when price falls 0.5%"
r = A.simulate_usd(sh, [(600 + k, 100, 100.2, 99.9, 100.1, 1, 100) for k in range(400)])
assert r["why"] == "time" and r["usd"] == 0 and r["min"] == 355, "neither touched: out at 15:55"
print("ai_scalp dollar rule: all checks passed")

# ---- let it run: +$50 reached with 5 green candles before and a level 1% higher -> held, exits at the level
lead = [(590 + k, 99.5 + 0.1 * k, 99.62 + 0.1 * k, 99.48 + 0.1 * k, 99.6 + 0.1 * k, 1, 100) for k in range(5)]
s = {"side": 1, "entry": 100.0, "stop": 99.0, "at": 595}
run = [(595, 100.0, 100.55, 99.95, 100.5, 1, 100), (596, 100.55, 100.8, 100.52, 100.75, 1, 100),
       (597, 100.75, 101.1, 100.7, 101.0, 1, 100)]
dl = {590 + k: 100.0 for k in range(5)}
r = A.simulate_run(s, lead + run, dl, [101.0], "run_mfr50")
assert r["held"] and r["why"] == "run_level" and r["usd"] == 100.0, r
r = A.simulate_run(s, lead + run, {590 + k: -100.0 for k in range(5)}, [101.0], "run_mfr50")
assert not r["held"] and r["usd"] == 50.0, "sellers in the last 5 minutes: not promising, close at +$50"
r = A.simulate_run(s, lead + run, dl, [100.6], "run_mfr50")
assert not r["held"] and r["usd"] == 50.0, "level too close (under 0.25% beyond +$50): close at +$50"
fade = run[:1] + [(596, 100.5, 100.52, 100.2, 100.3, 1, 100)]
r = A.simulate_run(s, lead + fade, dl, [101.0], "run_mfr25")
assert r["held"] and r["why"] == "run_floor" and r["usd"] == 25.0, r
r = A.simulate_run(s, lead + fade, dl, [101.0], "run_mfr50")
assert r["why"] == "run_floor" and r["usd"] == 50.0, "floor +$50 keeps the $50"
va = A.value_area([(570 + k, 100, 100, 100, 100, 1000 if k == 5 else 10, 100 + 0.1 * k) for k in range(20)])
assert va[0] <= va[1] <= va[2] and abs(va[1] - 100.5) < 0.06, va
print("ai_scalp let-it-run: all checks passed")

# ---- level hold, then breakout: four tests of a flat level at 100 (VWAP-like), then a close above the range on volume
base = [100.6, 100.3, 100.05, 100.4, 100.7, 100.3, 100.04, 100.5, 100.8, 100.35, 100.03, 100.45, 100.6,
        100.2, 100.06, 100.5, 100.7, 100.75]
pre = [100.8] * 20                                               # above the level before the tests
cl = [100.8] * 5 + pre + base + [101.2] + [101.3] * 10
vol = [1000] * (5 + len(pre) + len(base)) + [5000] + [1000] * 10
bb = day(cl, vol)
dl = {b[0]: (300 if b[4] >= b[1] else -200) for b in bb}
sig = [x for x in A.signals(bb, dl, [(570 + k, 100, 100.02, 99.98, 100, 1000, 100) for k in range(30)])
       if x["setup"] == "levelbreak"]
assert sig and sig[0]["side"] == 1 and sig[0]["at"] == bb[5 + len(pre) + len(base)][0] + 1, sig
assert sig[0]["stop"] < 100.0, "stop under the lowest test"
print("ai_scalp levelbreak: all checks passed")
