#!/usr/bin/env python3
"""
"VWAP + CVD turn" — Giacomo's NVDA trade of 30 Nov 2026 (10:47 long, stop under VWAP, out when CVD dropped at 11:15),
written as rules. LONG shown; SHORT is the mirror (CVD rose, turns down, price below VWAP, stop above VWAP).

  1 Pullback with selling   CVD fell for >= `min_fall_min` minutes from its high of the last 60 minutes to its low of the
                            last 10, and the fall is >= `min_fall` x the volume traded meanwhile (real selling, not noise)
  2 CVD turns               CVD is >= `turn` x that fall above its low and higher than 3 minutes ago
  3 Price above VWAP        the 1-min close is above VWAP, by at most `max_ext` (keeps the stop small)
  [4 optional]              the close is above the previous candle's high
  Entry                     next minute's open + half the spread. Signals 09:45-11:15, one trade per stock-day.
  Stop                      `stop_buf` under VWAP at the signal (never more than -$100 on $10,000)
  Ride exit                 a 1-min close where CVD has dropped >= `give_back` of its rise since the entry (from its peak),
                            or a close under VWAP, or the stop, or 11:30 (end of the CVD data) -> out next open / at the stop.
Results: the ride P&L on $10,000 (spread paid both ways) and, for comparison, the +$50 / -$100 classification.
"""
import glob, gzip, json, os, sys
import numpy as np, pandas as pd

HERE = os.path.dirname(os.path.abspath(__file__)); sys.path.insert(0, HERE)
import backtest as B, fixed_rules as F  # noqa

NOTIONAL = 10_000.0
P0 = dict(min_fall_min=15, min_fall=0.03, turn=0.10, max_ext=0.004, stop_buf=0.0005, give_back=0.33, first=15, last=105,
          flat=119, confirm_high=False, side=0)


def signal(day, p):
    o, h, l, c, cv, vw, v = day.o, day.h, day.l, day.c, day.cvd, day.vwap, day.v
    for i in range(max(p["first"], 20), p["last"] + 1):
        for side in ((1, -1) if not p["side"] else (p["side"],)):
            w0 = max(0, i - 60)
            seg = cv[w0:i + 1] * side                       # long: CVD as is; short: flipped
            k_hi = w0 + int(np.argmax(seg[:max(1, i - 9 - w0)]))      # the high, before the last 10 minutes
            k_lo = i - 10 + int(np.argmin(cv[i - 10:i + 1] * side))  # the low, within the last 10 minutes
            fall = (cv[k_hi] - cv[k_lo]) * side
            if fall <= 0 or k_lo - k_hi < p["min_fall_min"]: continue
            if fall < p["min_fall"] * v[k_hi:k_lo + 1].sum(): continue
            if (cv[i] - cv[k_lo]) * side < p["turn"] * fall or (cv[i] - cv[i - 3]) * side <= 0: continue
            ext = (c[i] - vw[i]) / vw[i] * side
            if not (0 < ext <= p["max_ext"]): continue
            if p["confirm_high"] and (c[i] - (h[i - 1] if side > 0 else l[i - 1])) * side <= 0: continue
            return i, side
    return None


def ride(day, i, side, p):
    """Enter at bar i+1 open, manage to the exit. Returns a trade dict ($ on $10k, spread paid)."""
    o, h, l, c, cv, vw = day.o, day.h, day.l, day.c, day.cvd, day.vwap
    half = lambda j: day.spread[j] / 2 / 1e4
    e = i + 1; px = o[e]; fill = px * (1 + side * half(e)); sh = NOTIONAL / fill
    stop = vw[i] * (1 - side * p["stop_buf"])
    stop = stop if (fill - stop) * side <= 100 / sh else fill - side * 100 / sh          # never more than -$100
    pnl = lambda x, j: (x * (1 - side * half(j)) - fill) * side * sh
    peak = cv[e - 1]; base = cv[e - 1]; first50 = None; why = "11:30"; x_px, xj = c[p["flat"]], p["flat"]
    for j in range(e, p["flat"] + 1):
        if (l[j] <= stop) if side > 0 else (h[j] >= stop):
            x_px, xj, why = (min(stop, o[j]) if side > 0 else max(stop, o[j])) if j > e else stop, j, "stop"; break
        best = h[j] if side > 0 else l[j]
        if first50 is None and pnl(best, j) >= 50: first50 = j
        if j >= p["flat"]: break
        peak = max(peak * side, cv[j] * side) * side
        rise = (peak - base) * side
        if rise > 0 and (peak - cv[j]) * side >= p["give_back"] * rise:
            x_px, xj, why = o[j + 1], j + 1, "CVD dropped"; break
        if (c[j] - vw[j]) * side < 0:
            x_px, xj, why = o[j + 1], j + 1, "back under VWAP" if side > 0 else "back over VWAP"; break
    usd = pnl(x_px, xj)
    return {"date": day.date, "sym": day.sym, "side": "long" if side > 0 else "short", "t_in": day.t[e], "t_out": day.t[min(xj, 389)],
            "entry": round(px, 2), "stop": round(stop, 2), "exit": round(x_px, 2), "why": why, "usd": round(usd, 2),
            "risk_usd": round((fill - stop) * side * sh, 1), "hit50": first50 is not None, "mins": xj - e,
            "spread_bps": round(float(day.spread[e]), 1)}


def run(days, p, rule50=True):
    out = []
    for d in days:
        s = signal(d, p)
        if not s: continue
        i, side = s
        t = ride(d, i, side, p)
        if rule50:
            r, _ = F.fixed_manage(d, side, i + 1, d.o[i + 1], {"flat_at": p["flat"]}, 0.0, "VT")
            t["rule50"] = r["outcome"]; t["rule50_usd"] = r["usd"]
        out.append(t)
    return pd.DataFrame(out)
