#!/usr/bin/env python3
"""
Level entries — rest a LIMIT order AT a price level instead of chasing a move.

Levels known at the moment the order is placed (bar j close, nothing from the future):
  VWAP, VWAP ±1σ / ±2σ, developing POC / VAH / VAL (volume profile from 09:30), previous-day high / low / close,
  pre-market high / low, opening-range high / low (first 5 and 15 min), 61.8% retracement of the move from the open.

Modes
  trend   bias = side of VWAP and of the open (both must agree); buy at the nearest support BELOW (long bias) /
          sell at the nearest resistance ABOVE (short bias)
  fade    no bias; when price comes within `near` of a level, rest an order AT it to fade the touch
          (sell at resistance above, buy at support below — whichever is closer)
  retest  after a 1-min close beyond a key level (prev-day H/L, pre-market H/L, OR15 H/L), rest an order back AT it

Order life: filled only if a later bar trades THROUGH the price by ≥ $0.005 (queue-safe); cancelled after `ttl`
minutes or if price runs `cancel_pct` away. One position at a time per stock; up to `max_trades` per stock-day.
Trade management = fixed_rules (+$50 / -$100 on $10k, limit entry pays no spread, exit pays the spread).
"""
import numpy as np

import backtest as B
import fixed_rules as F

KEY = ("prev_high", "prev_low", "pm_high", "pm_low", "or15_high", "or15_low")


def level_set(day, j):
    o, h, l, c, v = day.o, day.h, day.l, day.c, day.v
    sd = F._vwap_sd(day, j); vw = day.vwap[j]
    L = {"vwap": vw, "vwap+1sd": vw + sd, "vwap-1sd": vw - sd, "vwap+2sd": vw + 2 * sd, "vwap-2sd": vw - 2 * sd,
         "prev_high": day.prev_high, "prev_low": day.prev_low, "prev_close": day.prev_close,
         "pm_high": day.pm_high, "pm_low": day.pm_low}
    if j >= 5: L["or5_high"], L["or5_low"] = h[:5].max(), l[:5].min()
    if j >= 15: L["or15_high"], L["or15_low"] = h[:15].max(), l[:15].min()
    va = F._value_area(day, j)
    if va: L["poc"], L["val"], L["vah"] = va
    hi, lo = h[:j + 1].max(), l[:j + 1].min()
    if c[j] >= o[0]: L["fib618"] = hi - 0.618 * (hi - o[0]) if hi > o[0] else np.nan
    else: L["fib618"] = lo + 0.618 * (o[0] - lo) if lo < o[0] else np.nan
    return {k: float(x) for k, x in L.items() if x == x and x > 0}


def pick(day, j, p):
    """Return (side, price, level_name) for an order to rest, or None."""
    c = day.c[j]; L = level_set(day, j); mind = p.get("min_dist", 0.0015); near = p.get("near", 0.004)
    allowed = p.get("levels")
    if allowed: L = {k: x for k, x in L.items() if k in allowed}
    mode = p["mode"]
    if mode == "trend":
        up = c > day.vwap[j] and c > day.o[0]; dn = c < day.vwap[j] and c < day.o[0]
        if not (up or dn): return None
        side = 1 if up else -1
        if p.get("cvd") and day.cvd[j] * side <= 0: return None
        cand = [(abs(c - x), x, k) for k, x in L.items() if (c - x) * side >= c * mind and (c - x) * side <= c * p.get("max_dist", 0.012)]
        if not cand: return None
        d, x, k = min(cand); return side, x, k
    if mode == "fade":
        cand = [(abs(c - x), x, k) for k, x in L.items() if c * mind <= abs(c - x) <= c * near]
        if not cand: return None
        d, x, k = min(cand); side = -1 if x > c else 1          # level above -> sell it; below -> buy it
        if p.get("cvd") and (day.cvd[j] - day.cvd[max(j - 5, 0)]) * side < 0: return None   # don't fade fresh aggression
        return side, x, k
    if mode == "retest":
        for k in KEY:
            x = L.get(k)
            if x is None or j < 1: continue
            if day.c[j - 1] <= x < c: side = 1                      # just closed above -> buy the retest
            elif day.c[j - 1] >= x > c: side = -1
            else: continue
            if p.get("cvd") and (day.cvd[j] - day.cvd[max(j - 5, 0)]) * side <= 0: continue
            return side, x, k
    return None


def strat_D(day, p, xb):
    if day.rank > p.get("top", 30): return []
    o, h, l, c = day.o, day.h, day.l, day.c
    flat = p.get("flat_at", 119); start = p.get("start", 5); ttl = p.get("ttl", 20)
    trades, j, n = [], start, 0
    while j < flat - 1 and n < p.get("max_trades", 3):
        if p.get("max_spread") and day.spread[j] > p["max_spread"]: j += 1; continue
        o_ = pick(day, j, p)
        if o_ is None: j += 1; continue
        side, px, name = o_
        jf = None
        for k in range(j + 1, min(j + 1 + ttl, flat)):
            thr = max(0.005, px * p.get("through_bps", 0) / 1e4)          # how far price must trade through the order
            if (l[k] < px - thr) if side > 0 else (h[k] > px + thr): jf = k; break
            if abs(c[k] / px - 1) > p.get("cancel_pct", 0.01): break   # ran away: cancel
        if jf is None: j += 1; continue
        t, jx = F.fixed_manage(day, side, jf, px, p, xb, "L")
        t["level"] = name; trades.append(t); n += 1
        j = jx + 1
    return trades


B.STRATS["D"] = strat_D
W = {"flat_at": 119, "fixed": True}
VARIANTS_ALL = [
    ("LEVEL trend: buy support / sell resistance with the VWAP bias", "D", dict(W, mode="trend")),
    ("LEVEL trend + CVD since open agrees", "D", dict(W, mode="trend", cvd=True)),
    ("LEVEL trend, start 10:00", "D", dict(W, mode="trend", start=30)),
    ("LEVEL trend, spread <= 8 bps", "D", dict(W, mode="trend", max_spread=8)),
    ("LEVEL trend, VWAP & value area only", "D", dict(W, mode="trend", levels=("vwap", "vwap-1sd", "vwap+1sd", "poc", "val", "vah"))),
    ("LEVEL trend, prior-day / pre-market / OR only", "D", dict(W, mode="trend", levels=("prev_high", "prev_low", "prev_close", "pm_high", "pm_low", "or5_high", "or5_low", "or15_high", "or15_low"))),
    ("LEVEL fade the touch", "D", dict(W, mode="fade")),
    ("LEVEL fade + CVD not pushing into it", "D", dict(W, mode="fade", cvd=True)),
    ("LEVEL fade VWAP ±2σ only", "D", dict(W, mode="fade", levels=("vwap+2sd", "vwap-2sd"))),
    ("LEVEL fade prior-day / pre-market H/L only", "D", dict(W, mode="fade", levels=("prev_high", "prev_low", "pm_high", "pm_low"))),
    ("LEVEL fade, spread <= 8 bps", "D", dict(W, mode="fade", max_spread=8)),
    ("LEVEL retest after a break", "D", dict(W, mode="retest")),
    ("LEVEL retest + CVD agrees", "D", dict(W, mode="retest", cvd=True)),
    ("LEVEL retest, spread <= 8 bps", "D", dict(W, mode="retest", max_spread=8)),
]

import os as _os
VARIANTS = [v for v in VARIANTS_ALL if not _os.getenv("ONLY") or any(k in v[0] for k in _os.getenv("ONLY").split("|"))]


def strat_D_seq(day, p, xb):
    """Strictly sequential (what a live scanner can do), no knowledge of whether an order will fill.
    rest="ttl":    one resting order at a time; it lives until filled, cancelled (ran `cancel_pct` away) or `ttl` minutes old;
                   only then is a new order picked (at the next bar close).
    rest="minute": at every 1-min close the order is cancelled and re-placed at the current pick (may be the same price)."""
    if day.rank > p.get("top", 30): return []
    l, h, c = day.l, day.h, day.c
    flat = p.get("flat_at", 119); start = p.get("start", 5); ttl = p.get("ttl", 20); mode = p.get("rest", "ttl")
    trades, n, order, j = [], 0, None, start
    while j < flat - 1 and n < p.get("max_trades", 3):
        # 1) the order resting since an earlier close: does bar j fill it?
        if order is not None:
            side, px, name, placed = order
            thr = max(0.005, px * p.get("through_bps", 0) / 1e4)
            if (l[j] < px - thr) if side > 0 else (h[j] > px + thr):
                t, jx = F.fixed_manage(day, side, j, px, p, xb, "L")
                t["level"] = name; t["placed"] = day.t[placed]; trades.append(t); n += 1
                order = None; j = jx + 1; continue
            if mode == "minute" or j - placed >= ttl or abs(c[j] / px - 1) > p.get("cancel_pct", 0.01):
                order = None                                   # cancelled at this close
        # 2) flat with no order: place one at this close (if the spread allows)
        if order is None and not (p.get("max_spread") and day.spread[j] > p["max_spread"]):
            o_ = pick(day, j, p)
            if o_ is not None: order = (o_[0], o_[1], o_[2], j)
        j += 1
    return trades


B.STRATS["Dseq"] = strat_D_seq
