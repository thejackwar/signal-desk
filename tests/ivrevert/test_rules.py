"""Checks of the IV mean-reversion rules on hand-made data: python tests/ivrevert/test_rules.py"""
import sys
from datetime import date
from pathlib import Path
sys.path.insert(0, str(Path(__file__).resolve().parents[2] / "engine"))
import iv_revert as I
import options_model as OM


def day(closes, start=570):
    bb, prev = [], closes[0]
    for k, c in enumerate(closes):
        bb.append((start + k, prev, max(prev, c) + 0.01, min(prev, c) - 0.01, c, 1000, (prev + c) / 2))
        prev = c
    return bb


# ---- implied vol: Black-Scholes price -> IV comes back
for t in "CP":
    for K in (90.0, 100.0, 110.0):
        p = OM.bs(100.0, K, 30 / 365, 0.42, t)
        iv = I.implied_vol(p, 100.0, K, 30 / 365, t)
        assert iv and abs(iv - 0.42) < 1e-4, (t, K, iv)
assert I.implied_vol(0.001, 100.0, 80.0, 30 / 365, "C") is None, "below intrinsic -> no IV"

# ---- ATM IV interpolates between the strikes either side of the stock price
pr = {(k, t): OM.bs(101.0, k, 0.1, iv, t) for k, iv in ((100.0, 0.30), (102.5, 0.40)) for t in "CP"}
v = I.atm_iv(101.0, 0.1, pr)
assert abs(v - (0.30 + 0.10 * 1.0 / 2.5)) < 1e-3, v

# ---- OCC symbols and strike candidates
assert I.occ("NVDA", date(2026, 12, 18), "C", 182.5) == "NVDA261218C00182500"
assert {180.0, 182.5, 185.0} <= I.cand_strikes(181.3)

# ---- IV rank only uses days BEFORE the trading day
iv = {f"2025-01-{d:02d}": 0.2 for d in range(1, 31)}
iv.update({f"2025-02-{d:02d}": 0.2 + d / 100 for d in range(1, 29)})
I.RANK_MIN = 20
r = I.rank_series(iv, ["2025-02-10", "2025-02-11"])
assert r["2025-02-10"]["iv"] == iv["2025-02-09"], "the morning rank comes from the previous day's IV"
assert r["2025-02-10"]["rank"] == 100.0
I.RANK_MIN = 60

# ---- VIXY opening-range break: first close below the 09:30-09:44 low after 09:45, not during the range
px = day([20.0, 20.5, 19.6, 20.2] + [20.1] * 11 + [20.0] * 5 + [19.5] + [19.4] * 20)
dn, up = I.or_breaks(px)
assert dn == 570 + 20, dn
assert up is None
late = day([20.0] * 15 + [20.0] * 106 + [19.0])            # break only at 11:31 -> too late
assert I.or_breaks(late) == (None, None)

# ---- rules: spike -> long, calm -> short, "any" always, "both" needs both
tr = I.day_triggers(1.2, 0.05, 590, 600)
assert ("vix", 1, 590) in tr and ("gap", 1, 590) in tr and ("both", 1, 590) in tr and ("any", -1, 600) in tr
assert not [x for x in tr if x[0] in ("vix", "gap", "both") and x[1] == -1]
tr = I.day_triggers(1.0, 0.0, 590, 600)
assert {x[0] for x in tr} == {"any"}

# ---- trade: entry at the trigger minute's close of the traded symbol, simulated from the next minute
spy = day([500.0] * 20 + [500.0, 503.0] + [503.0] * 300)    # +0.6% one minute after entry -> +$50 win
t = I.trade_day("2025-03-03", {"VIXY": px, "SPY": spy, "QQQ": []}, {}, 1.2, 0.05)
t = [x for x in t if x["rule"] == "vix" and x["s"] == "SPY"]
assert t and t[0]["entry"] == 500.0 and t[0]["at"] == 591 and t[0]["res"]["usd"]["usd"] == 50.0, t

# ---- half-life of a mean-reverting series is finite and short
import math, random
rnd, x, xs = random.Random(1), 0.0, []
for _ in range(2000):
    x = 0.9 * x + rnd.gauss(0, 0.1)
    xs.append(math.exp(x))
hl = I.half_life(xs)
assert hl and 4 < hl < 10, hl     # phi 0.9 -> about 6.6 days
print("iv_revert rule checks passed")

# ---- Part C: VIXY state at entry uses only bars that closed before the entry
px = day([20.0, 20.5, 19.6, 20.2] + [20.1] * 11 + [20.0] * 5 + [19.5] + [19.4] * 20)   # break down at 09:50
st = I.vixy_state(px, 590)                    # entry 09:50 = the close of the 09:49 bar: break not seen yet
assert st["or_break"] == "none", st
st = I.vixy_state(px, 591)                    # entry 09:51: the 09:50 bar closed below the range
assert st["or_break"] == "fading" and st["vs_open"] == "fading", st
assert I.vixy_state(px, 584)["or_break"] == "none", "before 09:45 there is no range break"
assert I.agree({"side": 1, "or_break": "fading"}, "or_break") == "with"
assert I.agree({"side": -1, "or_break": "fading"}, "or_break") == "against"
assert I.agree({"side": -1, "or_break": "none"}, "or_break") == "none"
print("part C checks passed")
