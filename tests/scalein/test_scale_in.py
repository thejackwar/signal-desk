"""Scale-in rules without network: python tests/scalein/test_scale_in.py
A made-up morning shaped like Giacomo's SNDK long of 4 Dec 2026: trend above VWAP, a pullback to VWAP with CVD
falling, a green CVD candle (E1), confirmation (E2), a small dip that holds, then the rest (E3)."""
import sys
from pathlib import Path
sys.path.insert(0, str(Path(__file__).resolve().parents[2] / "engine"))
import scale_in as S

closes = [98.0]
for k in range(40):                    # 09:30-10:10 trend up to ~101.2
    closes.append(closes[-1] + 0.08 + (0.05 if k % 4 == 0 else 0) - (0.1 if k % 5 == 4 else 0))
for k in range(35):                    # 10:10-10:45 drift sideways / slightly down
    closes.append(closes[-1] + (0.04 if k % 2 else -0.06))
path = []
for k in range(80):                    # then step down towards VWAP until a close comes within reach
    closes.append(closes[-1] - 0.12)
    if closes[-1] < 99.75:
        break
turn = len(closes)                     # the turn candle: green, above the previous high
closes += [closes[-1] + 0.20]
closes += [closes[-1] + 0.12, closes[-1] + 0.24]          # confirmation
closes += [closes[-1] + 0.15, closes[-1] + 0.25, closes[-1] - 0.25, closes[-1] - 0.32]   # run, small dip
dip_end = len(closes)
closes += [closes[-1] + 0.25]          # resumes: the rest goes in
for k in range(25):
    closes.append(closes[-1] + 0.07)
closes.append(closes[-1] - 0.5)        # a close below the previous low: out
while len(closes) < 200:
    closes.append(closes[-1])

bb, delta = [], {}
for j, c in enumerate(closes):
    m = 570 + j
    o = closes[j - 1] if j else c - 0.05
    h, l = max(o, c) + 0.03, min(o, c) - 0.03
    v = 30000 if m < 600 else 8000
    bb.append((m, o, h, l, c, v, (o + c) / 2))
    delta[m] = (3000 if c > o else -3000 if c < o else 0) if m < 690 else 0
x = S.prep(bb, delta)
vw = x[5]
assert abs(x[3][turn - 1] - vw[turn - 1]) / 100 < 0.004, (x[3][turn - 1], vw[turn - 1])
tr = [t for t in S.day_trades("SNDK", "2026-12-04", bb, delta) if t["side"] == "LONG" and t["c"] == "base"]
got = {t["v"]: t for t in tr}
assert "v1" in got and "v2" in got, sorted(got)
t = got["v1"]
assert t["at"] == bb[turn][0] + 1, (t["time"], bb[turn][0])
r = t["res"]["scale_trail"]
assert len(r["fills"]) == 3, r
assert [f[1] for f in r["fills"]] == [2500, 3750, 3750], r["fills"]
assert r["fills"][0][0] < r["fills"][1][0] < r["fills"][2][0], r["fills"]
assert r["usd"] > 0 and r["why"] in ("trail", "breakeven"), r
assert t["res"]["allin_trail"]["fills"][0][1] == 10000
print(f"SNDK-shaped morning: v1 at {t['time']}, fills {[f[0] for f in r['fills']]}, out {r['exit']:.2f} "
      f"({r['why']}), {r['usd']:+.2f}$")

# the mirror: the same morning upside down is a SHORT with the same result
fb, fd = S.flip(bb, delta)
fb = [(m, o + 300, h + 300, l + 300, c + 300, v, w + 300) for m, o, h, l, c, v, w in fb]   # positive prices again
sh = {t["v"]: t for t in S.day_trades("SNDK", "2026-12-04", fb, fd) if t["side"] == "SHORT" and t["c"] == "base"}
assert "v1" in sh and len(sh["v1"]["res"]["scale_trail"]["fills"]) == 3, sorted(sh)

# stop first: a candle through the stop closes everything at the stop
x = S.prep(bb, delta)
res = S.manage(x, turn, stop=x[3][turn] + 0.5, exit_rule="t05")
assert res["why"] == "stop", res
# deep dip: the made-up dip is ~0.57% off the high and holds above VWAP and E2 -> 0.3% and 0.5% both add the rest,
# a 1% dip never comes -> stays at two entries
for dip, n in ((0.003, 3), (0.005, 3), (0.01, 2)):
    r = S.manage(x, turn, stop=x[3][turn - 1] - 0.05, exit_rule="trail", dip=dip)
    assert len(r["fills"]) == n, (dip, r)
# the strength filter: a long needs the top third, a short the bottom third
weak = {m: 0.1 for m in range(570, 960)}
strong = {m: 0.9 for m in range(570, 960)}
only = {"F": S.COMBOS["F"]}
assert not [t for t in S.day_trades("SNDK", "d", bb, delta, weak, only) if t["side"] == "LONG"]
assert [t for t in S.day_trades("SNDK", "d", bb, delta, strong, only) if t["side"] == "LONG"]
# no cap: never fewer trades than with the 3-a-day cap
n_cap = len([t for t in S.day_trades("SNDK", "d", bb, delta) if t["c"] == "base"])
n_all = len([t for t in S.day_trades("SNDK", "d", bb, delta) if t["c"] == "A"])
assert n_all >= n_cap
# ranks: the stock up the most since the open is 1.0
rk = S.ranks({"A": [(570, 100, 101, 99, 100, 1, 100), (575, 100, 103, 99, 103, 1, 101)],
              "B": [(570, 50, 51, 49, 50, 1, 50), (575, 50, 51, 49, 49, 1, 50)],
              "C": [(570, 10, 11, 9, 10, 1, 10), (575, 10, 11, 9, 10.1, 1, 10)],
              "D": [(570, 20, 21, 19, 20, 1, 20)], "E": [(570, 30, 31, 29, 30, 1, 30)]})
assert rk["A"][575] == 1.0 and rk["B"][575] == 0.0, rk
print("scale-in rules: all checks passed")
