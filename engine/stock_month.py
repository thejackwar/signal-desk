"""Every tested setup on one stock over a date range, with what each trade looked like.

For each session: 5-minute candles 09:30-12:00 New York, VWAP, CVD (cache) and every signal from engine/vwap_cvd.py
(reclaim, reclaim_cap, rejection, divergence, drive) and engine/cvd_setups.py (absorb_2.0, extreme_2.0), simulated
with the backtest rules (2R target, exit 12:00, no costs). Writes research/vwapcvd/stock_<SYM>.json.

    python engine/stock_month.py MU 2026-10-28 2026-11-27     # needs ALPACA_KEY_ID / ALPACA_SECRET_KEY
"""
from __future__ import annotations

import json
import statistics
import sys
from collections import deque
from pathlib import Path

sys.path.insert(0, str(Path(__file__).resolve().parent))
import cvd_setups as C  # noqa: E402
import vwap_cvd as V  # noqa: E402


def sim(sig: dict, bb: list[tuple]) -> dict:
    e, s, side = sig["entry"], sig["stop"], sig["side"]
    tgt = e + side * 2 * abs(e - s)
    m_out, out, why = None, None, "time"
    for m, o, h, l, c, v, vw in bb:
        if m < sig["at"]:
            continue
        if m >= 720:
            m_out, out = m, o
            break
        if (l <= s) if side > 0 else (h >= s):
            m_out, out, why = m, (o if (o < s if side > 0 else o > s) else s), "stop"
            break
        if (h >= tgt) if side > 0 else (l <= tgt):
            m_out, out, why = m, (o if (o > tgt if side > 0 else o < tgt) else tgt), "target"
            break
        m_out, out = m, c
    return {"target": round(tgt, 4), "exit_m": m_out, "exit": out, "why": why,
            "pct": round(side * (out / e - 1) * 100, 3), "r": round(side * (out - e) / abs(e - s), 2)}


def main(sym: str, d0: str, d1: str) -> None:
    cache = V.load_cache()
    days = [d for d in V.trading_days() if f"{sym}|{d}" in cache]
    i0 = next(i for i, d in enumerate(days) if d >= d0)
    days = days[max(0, i0 - 22):]                       # 20 sessions of history for the CVD setups
    hist5: deque = deque(maxlen=20)
    histc: deque = deque(maxlen=20)
    out = []
    for d in days:
        if d > d1:
            break
        cv = cache[f"{sym}|{d}"]
        live = d >= d0
        bars = V.day_bars([sym, "SPY"], d) if live else {sym: V.day_bars([sym], d).get(sym, [])}
        bb = bars.get(sym, [])
        if len(bb) < 60:
            continue
        B = V.five_min(bb, cv)
        mB = [b for b in B if b["end"] <= 690]
        if live:
            spy_up = {b["end"]: b["c"] > b["vwap"] for b in V.five_min(bars.get("SPY", []), None)}
            sigs = [x for x in V.signals(B, True)]
            if len(hist5) >= 10:
                flat = [x for day in hist5 for x in day]
                typ5 = statistics.median(flat) if flat else 0.0
                typcum = {k: statistics.median([day[k] for day in histc if k in day])
                          for k in range(len(mB)) if sum(k in day for day in histc) >= 10}
                sigs += [x for x in C.setups(B, typ5, typcum) if x["setup"] in ("absorb_2.0", "extreme_2.0")]
            trades = []
            for x in sigs:
                up = spy_up.get(x["at"])
                trades.append({"setup": x["setup"], "side": x["side"], "at": x["at"], "entry": x["entry"],
                               "stop": round(x["stop"], 4), "cvd_agrees": x.get("cvd"),
                               "spy_agrees": None if up is None else (up if x["side"] > 0 else not up), **sim(x, bb)})
            out.append({"d": d, "candles": [[570 + 5 * b["k"], b["o"], b["h"], b["l"], b["c"], round(b["vwap"], 4),
                                             round(b["cvd"])] for b in B if b["end"] <= 720],
                        "trades": sorted(trades, key=lambda t: t["at"])})
            print(f"  {d}: " + ", ".join(f"{t['setup']} {'L' if t['side'] > 0 else 'S'} {t['pct']:+.2f}%"
                                         for t in out[-1]["trades"]), flush=True)
        hist5.append([abs(mB[i]["cvd"] - mB[i - 1]["cvd"]) for i in range(1, len(mB))])
        histc.append({b["k"]: abs(b["cvd"]) for b in mB})
    (V.OUT_DIR / f"stock_{sym}.json").write_text(json.dumps(out, separators=(",", ":")))
    print(f"{len(out)} sessions written", flush=True)


if __name__ == "__main__":
    main(sys.argv[1], sys.argv[2], sys.argv[3])
