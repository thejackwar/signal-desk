"""Live scanner checks without any network: python tests/aiscalp/test_live.py
1) the live path (minute by minute, through Scanner.decide) gives exactly the backtest's signals,
2) the stream book builds candles and bid/ask CVD correctly."""
import contextlib
import io
import sys
from datetime import datetime, timedelta
from pathlib import Path
sys.path.insert(0, str(Path(__file__).resolve().parents[2] / "engine"))
import ai_scalp as A
import scalp_live as L

# ---- 1) parity on synthetic mornings: live minute-by-minute == backtest on the whole day
total = 0
for k in range(8):
    d = (datetime(2026, 6, 1) + timedelta(days=k)).date().isoformat()
    full = A.demo_bars(A.BASKET, d)
    prevd = A.demo_bars(A.BASKET, d + "p")
    sc = L.Scanner(d, True)
    sc.prev = prevd
    sc.hist5 = {s: [sum(b[5] for b in full[s] if b[0] < 575)] * 20 for s in A.BASKET}
    for s in A.BASKET:
        sc.cvd_fix[s] = A.demo_cvd(full[s])
    import os
    os.environ["NO_PUSH"] = "1"
    with contextlib.redirect_stdout(io.StringIO()):
        for m in range(570, L.ENTRY_UNTIL):
            sc.rest = {s: [b for b in bb if b[0] <= m] for s, bb in full.items()}
            sc.emit(m, sc.decide(m), 0)
    want = {(s, x["setup"], x["side"], x["at"]) for s in A.BASKET
            for x in A.signals(full[s], sc.cvd_fix[s], prevd[s]) if x["at"] <= L.ENTRY_UNTIL}
    got = {(a["s"], a["setup"], 1 if a["side"] == "LONG" else -1, a["at"]) for a in sc.state["alerts"]}
    assert got == want, (d, sorted(got - want)[:3], sorted(want - got)[:3])
    assert all(a["tier"] == "A" for a in sc.state["alerts"] if a["setup"] == "pullback" and a["side"] == "SHORT"
               and a["s"] in sc.top3 and not a["ctx_skip"])
    for a in sc.state["alerts"]:
        want_a = (a["setup"] == "pullback" and a["side"] == "SHORT" and a["s"] in sc.top3) or \
                 (a["setup"] == "levelbreak" and a["side"] == "LONG" and a["level"] == "VWAP") or \
                 (a["setup"] == "flushbase" and a["cvd_rel"] is not None and a["cvd_rel"] <= -0.02)
        want_a = want_a and not a["ctx_skip"]          # CVD context rules (4 Dec 2026)
        assert (a["tier"] == "A") == want_a, a
    sc.track(960)
    taken = [x for x in sc.state["alerts"] if x["tier"] == "A" and x.get("taken")]
    for x in taken:                               # never more than 2 positions open at once
        busy = [y for y in taken if y["at"] <= x["at"] and (y.get("closed_at") or 10**9) > x["at"]]
        assert len(busy) <= L.SLOTS, (x, busy)
    for x in sc.state["alerts"]:
        if x["tier"] == "A":
            assert x["best_time"] == L.best_time(x["setup"], x["at"]) and x["pos"] == L.POSITION
            if x["usd"] is not None:
                assert abs(abs(x["usd"]) - (25 if x["usd"] > 0 else 50)) < 1e-6, x
        assert x["watch"] == (x["tier"] == "B" and x["setup"] in L.WATCH_SETUPS)
    total += len(got)
assert total > 50, total
print(f"live == backtest on 8 synthetic mornings ({total} alerts)")

# ---- CVD context rules (4 Dec 2026)
cs = L.ctx_skip
assert cs({"setup": "levelbreak", "side": 1, "level": "VWAP", "vw30": -0.1}) == "VWAP not rising (30 min)"
assert cs({"setup": "levelbreak", "side": 1, "level": "VWAP", "vw30": 0.2}) is None
assert cs({"setup": "orb", "side": 1, "vw30": 0.0})
assert cs({"setup": "orb", "side": -1, "flow_corr": 0.1}) == "CVD not moving price"
assert cs({"setup": "levelbreak", "side": -1, "flow_corr": 0.5}) is None
assert cs({"setup": "flushbase", "side": 1, "cvd_rel": -0.05, "cvd_sess": -0.01})
assert cs({"setup": "flushbase", "side": 1, "cvd_rel": 0.05, "cvd_sess": -0.01}) is None   # tier-B flushbase: no rule
assert cs({"setup": "pullback", "side": -1, "absorbed": True}) is None                       # absorbed only warns
assert not L.tier_a({"setup": "levelbreak", "side": 1, "level": "VWAP", "vw30": -0.1}, False)
print("CVD context rules: as backtested")

# ---- 2) the stream book
b = L.Book("2026-11-27")
t = lambda hh, mm, ss: f"2026-11-27T{hh:02d}:{mm:02d}:{ss:02d}.250000000Z"   # 14:30 UTC = 09:30 New York
m = b.minute(t(14, 31, 5))
assert m == 571, m
b.quote("NVDA", 100.00, 100.02)
b.trade("NVDA", 100.02, 300, ["@"], m)          # at the ask: buy
b.trade("NVDA", 100.00, 100, ["@"], m)          # at the bid: sell
b.trade("NVDA", 100.01, 50, ["@"], m)           # inside: no side
b.trade("NVDA", 99.00, 1000, ["@", "Q"], m)     # opening-cross print: no CVD, no price, counts volume
b.trade("NVDA", 100.30, 10, ["@", "I"], m)      # odd lot: CVD and volume, not the price
assert b.delta["NVDA"][571] == 210, "odd lots count in CVD (as in the backtest), the cross print does not"
bars = b.own_bars("NVDA", 572)
assert bars[0][1:5] == (100.02, 100.02, 100.00, 100.01), bars
assert bars[0][5] == 1460, bars
assert L.merged([(570, 1, 1, 1, 1, 1, 1)], bars)[1][0] == 571
print("stream book: candles and CVD as expected")

# ---- 3) feed health: a trade for a minute already decided is counted as late
b.decided = 572
b.trade("NVDA", 100.02, 40, ["@"], 571)
b.trade("NVDA", 100.02, 40, ["@"], 572)
assert (b.late_n, b.late_vol, b.late_min) == (1, 40, {571}), (b.late_n, b.late_vol, b.late_min)

# ---- 4) the after-close settle never turns a replay into that day's live record
import json as _json, tempfile
tmp = Path(tempfile.mkdtemp())
L.LIVE, L.HIST = tmp / "live.json", tmp / "history.json"
L.LIVE.write_text(_json.dumps({"date": "2026-12-03", "status": "replay of 2026-12-03 (a past morning, as a preview)",
                               "alerts": [{"s": "NVDA"}]}))
L.HIST.write_text("[]")
with contextlib.redirect_stdout(io.StringIO()):
    L.resolve()
assert _json.loads(L.HIST.read_text()) == [], "a replay was settled into history"
print("feed health and replay guard: as expected")
