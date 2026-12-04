"""AI-stock scalping: 1-minute VWAP + CVD + volume setups on the AI basket, morning session.

Why (1 Dec 2026): AI names (NVDA, AMD, AVGO, MU, PLTR, ...) move a lot inside the session, so Giacomo wants a
scalping strategy built on what he already reads in ATAS - CVD, VWAP, volume - plus whatever else helps.
This file tests that before anything goes live. Intraday only: every trade is closed by 11:45 New York.

Data   Alpaca SIP 1-minute bars (Algo Trader Plus) for the basket + QQQ + SMH, and the bid/ask CVD cache that
       engine/vwap_cvd.py already built (research/vwapcvd/cvd/, every S&P 500 stock, 09:30-11:30, from
       2026-05-28). So this needs no new trades/quotes download: only bars (a few hundred requests).
Extra inputs besides CVD / VWAP / volume
       relative volume of the first 5 minutes (vs the last 20 sessions) -> "in play" and "top 3 of the day"
       gap vs the previous close
       opening range (first 5 minutes) high / low
       market filter: QQQ on the trade's side of its own VWAP; semis filter: same for SMH
       VWAP slope (trend) and distance from VWAP (stretch)

Setups (signal on a 1-minute close, entry at that close, 09:36-11:30 New York: the first 2 hours)
  pullback    Trend scalp. LONG: 8+ of the last 10 closes above VWAP, VWAP higher than 10 minutes ago, the
              last 4 bars dipped to within 0.15% of VWAP, the 3 minutes before this one had net selling (CVD
              delta < 0) and this minute has net buying and closes above the previous bar's high.
              Stop under the 4-bar low. SHORT = mirror.
  orb         Opening-range breakout with order flow. LONG: first close above the 09:30-09:35 high, before 10:30,
              this bar's volume >= 1.5x the average of the 10 before, CVD > 0 and at its session high.
              Stop under the low of this bar and the one before. SHORT = mirror.
  absorption  Exhaustion fade. LONG: a new session low (after 09:40) at least 0.5% under VWAP while CVD is
              HIGHER than at the previous session low (sellers hit the bid but price stopped giving way);
              entry when one of the next 3 bars closes above that bar's high with net buying.
              Stop under the new low. SHORT = mirror at a new high.
  Max 2 signals per setup, side, stock and day, at least 15 minutes apart. Risk must be 0.10%-1.0% of price.
Exits  DEFAULT (Giacomo, 1 Dec 2026): $2,000 x 5 leverage; +$50 at any moment = win, -$100 = loss, else 15:55.
       Older grid kept: target 1R / 1.5R / 2R, time stop 10 / 20 / 45 minutes, hard close 11:45. 1-minute bars; stop first if a
       bar hits both (cautious); a gap through a level fills at the bar's open.
Costs  none, as Giacomo asked (added once the broker is chosen). Because scalps are small, the report also
       shows the break-even cost: the round-trip cost (fees + spread + slippage, in basis points) that would
       wipe out the average trade.
Split  first 2/3 of the sessions = in-sample (pick the settings), last 1/3 = out-of-sample (judge them).
Bias   current index members only; 6 months of data (the CVD cache); one market regime.

    python engine/ai_scalp.py            # needs ALPACA_KEY_ID / ALPACA_SECRET_KEY
    python engine/ai_scalp.py --demo     # synthetic data, writes /tmp/ai_scalp-demo/
Output: research/ai_scalp/backtest.json, report.md, trades.json.gz (not on the website).
"""
from __future__ import annotations

import argparse
from concurrent.futures import ThreadPoolExecutor
import gzip
import json
import os
import random
import sys
import time
from collections import defaultdict, deque
from datetime import datetime, timedelta
from pathlib import Path

sys.path.insert(0, str(Path(__file__).resolve().parent))
import vwap_cvd as V  # noqa: E402  (bars, trading days, CVD cache, stats)

ROOT = Path(__file__).resolve().parent.parent
OUT = ROOT / "research" / "ai_scalp"
BASKET = ["NVDA", "AMD", "AVGO", "MU", "PLTR", "SMCI", "ORCL", "DELL", "MRVL", "ANET", "VRT", "CEG", "VST",
          "SNDK", "WDC", "STX", "MSFT", "GOOGL", "META", "AMZN", "TSLA", "INTC", "QCOM", "LRCX", "AMAT", "KLAC",
          "CRWD", "APP", "COHR", "GLW", "HPE", "NOW"]
INDEX = ["QQQ", "SMH"]
# UNIVERSE=sp500 (1 Dec 2026): the same rules on every S&P 500 stock, results in research/ai_scalp/sp500/. Lighter:
# only the dollar rule and the target variants (no R grid, no "let it run"), so 500 stocks fit in memory and time.
UNIVERSE = os.environ.get("UNIVERSE", "ai")
LIGHT = UNIVERSE == "sp500"
if UNIVERSE == "sp500":
    BASKET = V.load_list("sp500")
    OUT = OUT / "sp500"
FROM = os.environ.get("WINDOW_FROM", "2026-05-28")          # first session with CVD in the cache
WARM = 20                                                    # sessions before FROM for relative volume
SETUPS = ["pullback", "orb", "absorption", "levelbreak", "flushbase", "retest_abs", "retest_div", "cvdbase", "vwapcvd", "exhaust"]
# exhaust (4 Dec 2026, Giacomo's SNDK 1 Dec: reversal BUY at 09:40 after the opening flush, reversal SELL at 09:59 at the top
#   of the bounce): an exhaustion reversal.
#   BUY: in the last EX_LOOK minutes price fell EX_MOVE+ from its high to a low set in the last 3 minutes; at that low the
#   close was EX_Z+ standard deviations under VWAP; CVD fell during the drop (sellers drove it); now a minute closes above
#   the previous close, in the upper half of its range, on net buying. SELL = mirror (fast rise, stretched above VWAP, CVD
#   rose, then a close under the previous close in the lower half of the candle on net selling - a wick at the top is fine).
#   Stop beyond the extreme. Fields: move (% of the run), z (sigma at the extreme), cvd_run (CVD change over the run / shares).
# vwapcvd (4 Dec 2026, Giacomo's SNDK 3 Dec: price pulled back to VWAP, CVD turned up, ride it until CVD stops rising ~101):
#   LONG: most of the session so far (VB_SESS of the closes before the pullback) above VWAP; in the last VB_LOOK minutes
#   price came down to VWAP (a low within VB_NEAR of it, at most VB_UNDER under it) and closed at or under it in the last
#   3 minutes; now CVD makes a new high since its lowest point in that window, on a buying minute, and price closes back
#   above VWAP. Stop under the pullback's low. SHORT = mirror (session under VWAP, rally to it, CVD turns down).
#   rho = CVD gained since its low / shares traded since then (how hard buyers came in), tested as a threshold.
#   Exits (simulate_cvd): CVD "stops rising" = it gives back a share of its gain since the entry (cvd_dd*) or makes no
#   new high for N minutes (cvd_nh*); the stop under the pullback low always applies.
# cvdbase (2 Dec 2026, his NVDA 10:20-10:35 on 1 Dec): price goes sideways in a tight base for CB_W minutes while CVD
#   climbs (buyers absorbed by sellers / accumulation), then a close above the base on buying. Short = mirror (CVD
#   falling in a flat base, break below). Each signal carries the base height (% of price) and rho = CVD change over
#   the base / the base's volume, so the thresholds are chosen on the first part of the data and judged on the rest.
CB_W, CB_RANGE, CB_RHO = 10, 0.015, 0.03
# flushbase (2 Dec 2026, Giacomo's SNDK and MU longs on 1 Dec): a 2%+ flush to a new session low, then a base of
#   5-25 minutes that holds it (no new low, base at most 2% tall) while CVD is back above its level at the low,
#   then a close above the base on buying. Short = mirror at a new session high.
# retest_abs / retest_div (his SNDK double top at 90.30 vs 90.36): price comes back to within 0.15% of the session
#   high (low) set 15+ minutes earlier, after a 1%+ pullback, without going 0.1% beyond it; then a close below the
#   previous candle's low on selling = short (above the high on buying = long at a retested low).
#   abs = CVD at the retest is BEYOND its level at the first extreme (aggressive buyers absorbed at a top, sellers
#   at a bottom); div = the classic divergence (CVD weaker at the retest).
FB_MIN, FB_MAX, FB_FLUSH, FB_ROOM = 5, 25, 0.02, 0.02
RT_GAP, RT_NEAR, RT_OVER, RT_PULL = 15, 0.0015, 0.001, 0.01
TPS = ["1", "1.5", "2"]
HOLDS = [10, 20, 45]
HARD = 705                                                   # 11:45 New York
FIRST, LAST = 575, 689                                       # signal bars 09:35..11:29: entries up to 11:30,
_EL = os.environ.get("ENTRY_LAST")                           # e.g. 13:00: test a later window (needs cvd_late/)
if _EL:
    LAST = int(_EL[:2]) * 60 + int(_EL[3:5]) - 1
    HARD = max(HARD, LAST + 16)
    if UNIVERSE != "sp500":
        OUT = OUT / f"to{_EL.replace(':', '')}"
                                                             # the first 2 hours (Giacomo, 1 Dec 2026)
MIN_RISK, MAX_RISK = 0.001, 0.01
GAP_MIN = 15
DEFAULT = "usd"
# Giacomo's rule (1 Dec 2026): $2,000 account, 5x leverage = $10,000 position. A trade is a WIN as soon as it is
# $50 in profit at any moment, a LOSS as soon as it is $100 down; if neither happens it closes at 15:55.
ACCOUNT = float(os.environ.get("ACCOUNT_USD", "2000"))
LEVERAGE = float(os.environ.get("LEVERAGE", "5"))
WIN_USD = float(os.environ.get("WIN_USD", "50"))
STOP_USD = float(os.environ.get("STOP_USD", "100"))
SIZE = ACCOUNT * LEVERAGE
EOD = 955
# target variants tested on every signal (1 Dec 2026): win at +0.75% / +1.0% instead of +0.5%, same 1% stop
TARGETS = {"usd_t75": 75.0, "usd_t100": 100.0}
VB_LOOK, VB_SESS, VB_NEAR, VB_UNDER = 20, 0.6, 0.002, 0.015
EX_LOOK, EX_MOVE, EX_Z = 20, 0.025, 1.0
CVD_EXITS = {"cvd_dd25": ("dd", 0.25), "cvd_dd40": ("dd", 0.40), "cvd_dd60": ("dd", 0.60),
             "cvd_nh10": ("nh", 10), "cvd_nh20": ("nh", 20)}


# ===================================================================== per-minute series
def series(bb, delta):
    """bb = [(m, o, h, l, c, v, vw)] from 09:30. Adds session VWAP, cumulative CVD (None without CVD)."""
    pv = vol = cvd = 0.0
    vwap, cv = [], []
    for m, o, h, l, c, v, vw in bb:
        pv += vw * v
        vol += v
        vwap.append(pv / vol if vol else c)
        if delta is not None:
            cvd += delta.get(m, 0.0)
            cv.append(cvd)
    return vwap, (cv if delta is not None else None)


LV_TOL = 0.001          # levelbreak: a "test" = the candle's low (long) comes within 0.10% of the level
LV_HOLD = 0.0015        # ... and no candle CLOSES more than 0.15% through it while the level is holding
LV_LOOK = 60            # look back at most 60 minutes for the tests
LV_SPAN = 15            # the first test at least 15 minutes before the breakout
LV_ROOM = 0.015         # the range above the level is at most 1.5% tall


def signals(bb, delta, prev=None):
    """Every setup's signals for one stock-day. Needs CVD (returns [] without it). prev = the previous day's
    1-minute bars (for its value area / POC / high / low as levels); without it only today's levels are used."""
    if delta is None or len(bb) < 6 or bb[0][0] != 570:   # causal: works on a morning so far (live)
        return []
    vwap, cvd = series(bb, delta)
    vsd, _pv, _pv2, _vv = [], 0.0, 0.0, 0.0                 # sigma of (h + l + c) / 3 around VWAP, volume-weighted
    for b in bb:
        tp = (b[2] + b[3] + b[4]) / 3
        _pv += tp * b[5]; _pv2 += tp * tp * b[5]; _vv += b[5]
        vsd.append(max(0.0, _pv2 / _vv - (_pv / _vv) ** 2) ** 0.5 if _vv else 0.0)
    M = [b[0] for b in bb]
    O, H, L, C, Vo = ([b[k] for b in bb] for k in (1, 2, 3, 4, 5))
    D = [cvd[0]] + [cvd[i] - cvd[i - 1] for i in range(1, len(cvd))]       # per-minute delta
    orn = [i for i, m in enumerate(M) if m < 575]
    if len(orn) < 3:
        return []
    orh, orl = max(H[i] for i in orn), min(L[i] for i in orn)
    out, count, last = [], defaultdict(int), {}
    # levels for levelbreak: today's VWAP and developing POC (both move), the previous day's VAH / VAL / POC / H / L
    step = C[0] * 0.0005
    pv_vol, poc_k, poc = defaultdict(float), None, []
    for i in range(len(bb)):
        k = round(bb[i][6] / step)
        pv_vol[k] += Vo[i]
        if poc_k is None or pv_vol[k] > pv_vol[poc_k]:
            poc_k = k
        poc.append(poc_k * step)
    LEVELS = [("VWAP", vwap), ("POC", poc)]
    if prev:
        va = value_area(prev)
        stat = {"prev VAL": va[0], "prev POC": va[1], "prev VAH": va[2],
                "prev high": max(b[2] for b in prev), "prev low": min(b[3] for b in prev)}
        LEVELS += [(n, [x] * len(bb)) for n, x in stat.items()]

    def level_break(i, side):
        """Tests of a level that held (3+, first one 15+ min ago), then a close out of the range above (long) /
        below (short) it. Returns (level name, stop) or None."""
        for name, lv in LEVELS:
            touches, first, prev_touch = 0, None, False
            for k in range(i - 1, max(-1, i - 1 - LV_LOOK), -1):
                x = lv[k]
                if (C[k] < x * (1 - LV_HOLD)) if side > 0 else (C[k] > x * (1 + LV_HOLD)):
                    break                                          # the level gave way: tests before this don't count
                t = (L[k] <= x * (1 + LV_TOL)) if side > 0 else (H[k] >= x * (1 - LV_TOL))
                if t and not prev_touch:
                    touches += 1
                if t:
                    first = k
                prev_touch = t
            if touches < 3 or first is None or M[i] - M[first] < LV_SPAN:
                continue
            if side > 0:
                top = max(H[first:i])
                if C[i] > top >= C[i - 1] and top <= lv[i] * (1 + LV_ROOM):
                    return name, min(L[first:i + 1]) - C[i] * 0.0002
            else:
                bot = min(L[first:i])
                if C[i] < bot <= C[i - 1] and bot >= lv[i] * (1 - LV_ROOM):
                    return name, max(H[first:i + 1]) + C[i] * 0.0002
        return None

    cumv = []
    _cv = 0.0
    for v_ in Vo:
        _cv += v_
        cumv.append(_cv)

    def add(setup, side, i, stop, extra=None):
        e = C[i]
        risk = abs(e - stop) / e
        key = (setup, side)
        if count[key] >= 2:
            return
        if key in last and M[i] - last[key] < GAP_MIN:
            return
        count[key] += 1
        last[key] = M[i]
        out.append({"setup": setup, "side": side, "at": M[i] + 1, "entry": e, "stop": stop,
                    "stretch": round((e / vwap[i] - 1) * 100, 3), "r_ok": MIN_RISK <= risk <= MAX_RISK,
                    **cvd_context(i, side), **(extra or {})})

    def cvd_context(i, side):
        """CVD read around the signal (4 Dec 2026, SNDK 3 Dec 10:46: a pullback SHORT fired while price climbed 1%
        off its 10:38 low and CVD kept falling - sellers absorbed by passive buyers - and it ran to 100+).
          ag_px   % price has moved AGAINST the trade off the last 10 minutes' extreme (short: up off the low)
          ag_cvd  CVD change since that extreme, in the trade's direction, per share traded (>0 = CVD agreed
                  with the trade while price went the other way)
          absorbed  ag_px >= 0.3% and ag_cvd >= 0: the flow was with the trade but price would not follow
          flow_corr  correlation of 1-minute price change and 1-minute delta over 15 minutes (does CVD move price?)
          sess_vw    share of closes since 09:30 on the trade's side of VWAP
          vw30       VWAP change over 30 minutes, in the trade's direction (%)
          cvd_sess   session CVD in the trade's direction, per share traded since 09:30"""
        w0 = max(0, i - 10)
        if i - w0 < 3:
            return {}
        if side < 0:
            j = min(range(w0, i), key=lambda k: L[k])
            ag_px = (C[i] / L[j] - 1) * 100
        else:
            j = max(range(w0, i), key=lambda k: H[k])
            ag_px = (1 - C[i] / H[j]) * 100
        vwin = (cumv[i] - cumv[j]) or 1
        ag_cvd = side * (cvd[i] - cvd[j]) / vwin
        k0 = max(1, i - 14)
        xs = [C[k] - C[k - 1] for k in range(k0, i + 1)]
        ys = [D[k] for k in range(k0, i + 1)]
        n = len(xs)
        mx, my = sum(xs) / n, sum(ys) / n
        sxy = sum((a - mx) * (b - my) for a, b in zip(xs, ys))
        sxx = sum((a - mx) ** 2 for a in xs)
        syy = sum((b - my) ** 2 for b in ys)
        corr = sxy / (sxx * syy) ** 0.5 if sxx > 0 and syy > 0 else None
        return {"ag_px": round(ag_px, 3), "ag_cvd": round(ag_cvd, 4),
                "absorbed": ag_px >= 0.3 and ag_cvd >= 0,
                "flow_corr": round(corr, 3) if corr is not None else None,
                "sess_vw": round(sum(side * (C[k] - vwap[k]) > 0 for k in range(i + 1)) / (i + 1), 3),
                "vw30": round(side * (vwap[i] / vwap[max(0, i - 30)] - 1) * 100, 3),
                "cvd_sess": round(side * cvd[i] / (cumv[i] or 1), 4)}

    hiix, loix = [0] * len(bb), [0] * len(bb)        # index of the session high / low up to each bar
    for k in range(1, len(bb)):
        hiix[k] = k if H[k] > H[hiix[k - 1]] else hiix[k - 1]
        loix[k] = k if L[k] < L[loix[k - 1]] else loix[k - 1]
    lo_i = hi_i = 0                                   # index of the running session low / high
    pend = []                                         # absorption bars waiting for their trigger
    cmax = cmin = cvd[0]                              # CVD extremes before bar i
    for i in range(1, len(bb)):
        m = M[i]
        prev_max, prev_min = cmax, cmin
        cmax, cmin = max(cmax, cvd[i]), min(cmin, cvd[i])
        # --- absorption: track session extremes and CVD at them (needs history before i)
        new_lo, new_hi = L[i] < L[lo_i], H[i] > H[hi_i]
        if new_lo:
            if m >= 580 and i - lo_i >= 5 and cvd[i] > cvd[lo_i] and C[i] < vwap[i] * 0.995:
                pend.append((1, i))
            lo_i = i
        if new_hi:
            if m >= 580 and i - hi_i >= 5 and cvd[i] < cvd[hi_i] and C[i] > vwap[i] * 1.005:
                pend.append((-1, i))
            hi_i = i
        if not (FIRST <= m <= LAST):
            continue
        keep = []
        for side, j in pend:
            if i == j:
                keep.append((side, j))
                continue
            if i - j > 3 or (side > 0 and L[i] < L[j]) or (side < 0 and H[i] > H[j]):
                continue                              # too late, or the extreme broke again
            if (side > 0 and C[i] > H[j] and D[i] > 0) or (side < 0 and C[i] < L[j] and D[i] < 0):
                tick = C[i] * 0.0002
                add("absorption", side, i, L[j] - tick if side > 0 else H[j] + tick)
            else:
                keep.append((side, j))
        pend = keep
        if i < 10:
            continue
        # --- pullback (trend scalp)
        above = sum(C[k] > vwap[k] for k in range(i - 10, i))
        d3 = D[i - 3] + D[i - 2] + D[i - 1]
        lo4, hi4 = min(L[i - 3:i + 1]), max(H[i - 3:i + 1])
        tick = C[i] * 0.0002
        if (above >= 8 and vwap[i] > vwap[i - 10] and C[i] > vwap[i] and lo4 <= vwap[i] * 1.0015
                and d3 < 0 < D[i] and C[i] > H[i - 1]):
            add("pullback", 1, i, lo4 - tick)
        if (above <= 2 and vwap[i] < vwap[i - 10] and C[i] < vwap[i] and hi4 >= vwap[i] * 0.9985
                and d3 > 0 > D[i] and C[i] < L[i - 1]):
            add("pullback", -1, i, hi4 + tick)
        # --- flush, then base, then breakout
        for side, k in ((1, lo_i), (-1, hi_i)):
            if not FB_MIN <= i - k <= FB_MAX:
                continue
            ext = L[k] if side > 0 else H[k]
            pre = H[max(0, k - 30):k + 1] if side > 0 else L[max(0, k - 30):k + 1]
            if ((max(pre) / ext - 1) if side > 0 else (1 - min(pre) / ext)) < FB_FLUSH:
                continue
            top = max(H[k + 1:i]) if side > 0 else min(L[k + 1:i])
            if ((top / ext - 1) if side > 0 else (1 - top / ext)) > FB_ROOM:
                continue
            if (C[i] > top >= C[i - 1] and D[i] > 0) if side > 0 else (C[i] < top <= C[i - 1] and D[i] < 0):
                vb = sum(Vo[k:i + 1]) or 1
                # cvd_rel > 0: CVD recovered in the base; < 0: CVD kept going with the flush while price held (absorbed)
                add("flushbase", side, i, ext - side * C[i] * 0.0002,
                    {"cvd_rel": round(side * (cvd[i - 1] - cvd[k]) / vb, 3), "base_pct": round(abs(top / ext - 1) * 100, 3)})
        # --- retest of the session high (short) / low (long)
        if i >= RT_GAP + 2:
            for side in (-1, 1):
                a = (hiix if side < 0 else loix)[i - RT_GAP]
                ext = H[a] if side < 0 else L[a]
                win = range(max(a + RT_GAP, i - 5), i)
                if not win:
                    continue
                r = max(win, key=lambda q: H[q]) if side < 0 else min(win, key=lambda q: L[q])
                if side < 0:
                    ok = (H[r] >= ext * (1 - RT_NEAR) and max(H[a + 1:i + 1]) <= ext * (1 + RT_OVER)
                          and min(L[a + 1:r]) <= ext * (1 - RT_PULL) and C[i] < L[i - 1] and D[i] < 0)
                else:
                    ok = (L[r] <= ext * (1 + RT_NEAR) and min(L[a + 1:i + 1]) >= ext * (1 - RT_OVER)
                          and max(H[a + 1:r]) >= ext * (1 + RT_PULL) and C[i] > H[i - 1] and D[i] > 0)
                if ok:
                    beyond = (cvd[r] >= cvd[a]) if side < 0 else (cvd[r] <= cvd[a])
                    stp = (max(H[a], H[r]) + C[i] * 0.0002) if side < 0 else (min(L[a], L[r]) - C[i] * 0.0002)
                    add("retest_abs" if beyond else "retest_div", side, i, stp)
        # --- exhaustion reversal (exhaust)
        if i >= 3:
            w0 = max(0, i - EX_LOOK)
            for side in (1, -1):
                # side 1 = BUY after a drop: the extreme is the window's low
                ke = min(range(w0, i + 1), key=lambda k: L[k]) if side > 0 else max(range(w0, i + 1), key=lambda k: H[k])
                if i - ke > 2:
                    continue
                ks = max(range(w0, ke + 1), key=lambda k: H[k]) if side > 0 else min(range(w0, ke + 1), key=lambda k: L[k])
                move = (H[ks] / L[ke] - 1) if side > 0 else (H[ke] / L[ks] - 1)
                if move < EX_MOVE:
                    continue
                zc = (C[ke] - vwap[ke]) / vsd[ke] if vsd[ke] > 0 else 0.0
                if -side * zc < EX_Z:
                    continue
                vr = sum(Vo[ks:ke + 1]) or 1
                cvd_run = (cvd[ke] - cvd[ks]) / vr
                if -side * cvd_run <= 0:                           # CVD did not drive the run
                    continue
                rng = H[i] - L[i]
                pos = (C[i] - L[i]) / rng if rng > 0 else 0.5
                if side > 0 and C[i] > C[i - 1] and pos >= 0.5 and D[i] > 0 or \
                        side < 0 and C[i] < C[i - 1] and pos <= 0.5 and D[i] < 0:
                    add("exhaust", side, i, (L[ke] if side > 0 else H[ke]) - side * C[i] * 0.0002,
                        {"move": round(move * 100, 2), "z": round(-side * zc, 2), "cvd_run": round(-side * cvd_run, 3)})
        # --- VWAP bounce with a CVD turn (vwapcvd)
        if i >= VB_LOOK + 10 and m >= 585:
            w0 = i - VB_LOOK
            for side in (1, -1):
                pre = sum(side * (C[k] - vwap[k]) > 0 for k in range(w0)) / w0
                if pre < VB_SESS:
                    continue
                near = (min(L[k] / vwap[k] for k in range(w0, i)) - 1) if side > 0 else (1 - max(H[k] / vwap[k] for k in range(w0, i)))
                if near > VB_NEAR or near < -VB_UNDER:            # never came to VWAP, or went too far through it
                    continue
                if not (side * (C[i] - vwap[i]) > 0 and min(side * (C[k] - vwap[k]) for k in range(i - 3, i)) <= 0):
                    continue
                j = min(range(w0, i), key=lambda k: side * cvd[k])
                if not (side * D[i] > 0 and side * cvd[i] > max(side * cvd[k] for k in range(j, i))):
                    continue
                vj = sum(Vo[j + 1:i + 1]) or 1
                ext = min(L[w0:i + 1]) if side > 0 else max(H[w0:i + 1])
                add("vwapcvd", side, i, ext - side * C[i] * 0.0002,
                    {"rho": round(side * (cvd[i] - cvd[j]) / vj, 3), "under": round(-near * 100, 3), "pre": round(pre, 3),
                     "turn": side * (cvd[i] - cvd[j])})
        # --- CVD base: flat price, CVD climbing (falling), then the break
        if i > CB_W:
            lo_b, hi_b = min(L[i - CB_W:i]), max(H[i - CB_W:i])
            rng = hi_b / lo_b - 1
            vol_b = sum(Vo[i - CB_W:i])
            if rng <= CB_RANGE and vol_b > 0:
                rho = (cvd[i - 1] - cvd[i - 1 - CB_W]) / vol_b
                drift = C[i - 1] / C[i - 1 - CB_W] - 1
                for side in (1, -1):
                    if side * rho >= CB_RHO and side * drift <= 0.006 and side * D[i] > 0 and \
                            ((C[i] > hi_b) if side > 0 else (C[i] < lo_b)):
                        add("cvdbase", side, i, (lo_b if side > 0 else hi_b) - side * C[i] * 0.0002,
                            {"base_pct": round(rng * 100, 3), "rho": round(side * rho, 3),
                             "drift": round(side * drift * 100, 3)})
        # --- level hold, then breakout (both sides): volume 1.5x the last 20 minutes, CVD with the move
        if i >= 20:
            avg20 = sum(Vo[i - 20:i]) / 20
            if avg20 > 0 and Vo[i] >= 1.5 * avg20:
                for side in (1, -1):
                    if side * D[i] > 0 and side * (cvd[i] - cvd[i - 5]) > 0 and side * (C[i] - C[i - 1]) > 0:
                        hit = level_break(i, side)
                        if hit:
                            add("levelbreak", side, i, hit[1], {"level": hit[0]})
        # --- opening-range breakout with order flow
        if m <= 630:
            avg10 = sum(Vo[i - 10:i]) / 10
            hot = avg10 > 0 and Vo[i] >= 1.5 * avg10
            if hot and C[i] > orh >= C[i - 1] and cvd[i] > 0 and cvd[i] >= prev_max:
                add("orb", 1, i, min(L[i], L[i - 1]) - tick)
            if hot and C[i] < orl <= C[i - 1] and cvd[i] < 0 and cvd[i] <= prev_min:
                add("orb", -1, i, max(H[i], H[i - 1]) + tick)
    return out


def simulate_cvd(sig, bb, delta, rule: str, end=EOD):
    """Hold until CVD stops rising (falling for a short): rule from CVD_EXITS. dd = exit at the close of the first minute
    CVD has given back `x` of its gain since the entry (a CVD that never gains exits on its first down minute); nh = exit
    when CVD has made no new high for `x` minutes. The stop under the pullback low always applies (a gap fills at the open).
    Where the CVD data ends (11:30 or 13:00 New York) the trade closes at that minute's close ("cvd_end"); else 15:55."""
    kind, x = CVD_EXITS[rule]
    # dd: "gain" is measured from the entry, but never smaller than the CVD turn that triggered it, so one small
    # down minute right after the entry doesn't end the trade; giving back that much means the turn failed
    side, e, at, stop = sig["side"], sig["entry"], sig["at"], sig["stop"]
    if not delta:
        return None
    cvd_end = max(delta)
    cum, cv = 0.0, {}
    for b in bb:
        cum += delta.get(b[0], 0.0)
        cv[b[0]] = cum
    c0 = cv.get(at - 1)
    if c0 is None:
        return None
    peak, last_new, px, why, mins = side * c0, at - 1, None, "time", 0
    for b in bb:
        m, o, h, l, c = b[0], b[1], b[2], b[3], b[4]
        if m < at:
            continue
        mins = m - at + 1
        if (side > 0 and l <= stop) or (side < 0 and h >= stop):
            px, why = ((o if (side > 0 and o < stop) or (side < 0 and o > stop) else stop)), "stop"
            break
        if m > cvd_end:
            px, why = c, "cvd_end"
            break
        v = side * cv[m]
        if v > peak:
            peak, last_new = v, m
        gain = max(peak - side * c0, sig.get("turn") or 0.0)   # at least the CVD turn that started the trade
        if (kind == "dd" and peak - v > 0 and peak - v >= x * gain) or (kind == "nh" and m - last_new >= x):
            px, why = c, "cvd"
            break
        if m >= end:
            px, why = c, "time"
            break
    if px is None:
        px = bb[-1][4]
    pct = side * (px / e - 1) * 100
    return {"pct": round(pct, 4), "usd": round(pct / 100 * SIZE, 2), "why": why, "min": mins}


def simulate_usd(sig, bb, win_usd=None, stop_usd=None, end=EOD):
    """The dollar rule: +WIN_USD at any moment = win, -STOP_USD = loss (stop first if one bar hits both;
    a gap through the stop fills at the open, so a loss can be bigger than STOP_USD). Else out at 15:55."""
    e, side = sig["entry"], sig["side"]
    up = (win_usd or WIN_USD) / SIZE
    dn = (stop_usd or STOP_USD) / SIZE
    tgt, s = e * (1 + side * up), e * (1 - side * dn)
    out, why, mins = None, "time", 0
    for m, o, h, l, c, v, vw in bb:
        if m < sig["at"]:
            continue
        if m >= end:
            out, mins = o, m - sig["at"]
            break
        mins = m - sig["at"] + 1
        if (l <= s) if side > 0 else (h >= s):
            out, why = (o if ((o < s) if side > 0 else (o > s)) else s), "stop"
            break
        if (h >= tgt) if side > 0 else (l <= tgt):
            out, why = (o if ((o > tgt) if side > 0 else (o < tgt)) else tgt), "target"
            break
        out = c
    if out is None:
        return None
    pct = side * (out / e - 1)
    return {"r": round(pct / dn, 3), "pct": round(pct * 100, 4), "usd": round(pct * SIZE, 2), "why": why,
            "min": mins}


# ===================================================================== "let it run" (1 Dec 2026)
# Giacomo doesn't always close at +$50: if the move still looks promising - candles keep going his way, or a
# level (value area high/low, fib, previous day high/low) is still ahead - he holds. Made objective like this:
#   When a trade first reaches +$50, look at the candles CLOSED BEFORE that minute (no look-ahead):
#     momentum  3+ of the last 5 one-minute candles closed in the trade's direction
#     flow      CVD over those 5 minutes in the trade's direction (only checked while CVD exists, to 11:30)
#     room      the nearest level beyond the +$50 price is at least 0.25% (another $25) further on
#   Levels: previous day value area high / low and POC (70% of volume, from 1-minute bars), previous day high /
#   low, today's high / low before the entry, and fib extensions 1.272 / 1.618 of today's range at the entry.
#   Promising -> hold: the stop jumps to a profit floor (+$50 or +$25, both tested); out when price reaches
#   that level (limit), a candle closes past the previous candle's low (long) / high (short), or 15:55.
#   Not promising -> close at +$50 as before. The -$100 stop before +$50 is unchanged.
RUN_RULES = {"run_mfr50": ("mfr", 50), "run_mfr25": ("mfr", 25), "run_mr50": ("mr", 50), "run_mr25": ("mr", 25)}
ROOM = 0.0025


def value_area(bb, share=0.70):
    """(VAL, POC, VAH) from 1-minute bars: each bar's volume at its average price, buckets of 0.05%."""
    if not bb:
        return None
    step = bb[0][4] * 0.0005
    vol = defaultdict(float)
    for m, o, h, l, c, v, vw in bb:
        vol[round(vw / step)] += v
    keys = sorted(vol)
    poc = max(keys, key=lambda k: vol[k])
    i = j = keys.index(poc)
    got, tot = vol[poc], sum(vol.values())
    while got < share * tot and (i > 0 or j < len(keys) - 1):
        lo = vol[keys[i - 1]] if i > 0 else -1
        hi = vol[keys[j + 1]] if j < len(keys) - 1 else -1
        if hi >= lo:
            j += 1
            got += hi
        else:
            i -= 1
            got += lo
    return keys[i] * step, poc * step, keys[j] * step


def levels_for(sig, bb, prev):
    """Price levels a trade could run into: previous day VA / POC / high / low, today's extremes, fib extensions."""
    lv = []
    if prev:
        va = value_area(prev)
        if va:
            lv += list(va)
        lv += [max(b[2] for b in prev), min(b[3] for b in prev)]
    before = [b for b in bb if b[0] < sig["at"]]
    if before:
        hi, lo = max(b[2] for b in before), min(b[3] for b in before)
        rng = hi - lo
        lv += [hi, lo, hi + 0.272 * rng, hi + 0.618 * rng, lo - 0.272 * rng, lo - 0.618 * rng]
    return lv


def simulate_run(sig, bb, delta, levels, rule: str):
    """The dollar rule plus "let it run" (see above). Returns the same fields as simulate_usd + how it ended."""
    kind, floor_usd = RUN_RULES[rule]
    e, side = sig["entry"], sig["side"]
    tgt = e * (1 + side * WIN_USD / SIZE)
    stp = e * (1 - side * STOP_USD / SIZE)
    flr = e * (1 + side * floor_usd / SIZE)
    idx = [k for k, b in enumerate(bb) if b[0] >= sig["at"]]
    out, why, mins, held, lvl = None, "time", 0, False, None
    for n, k in enumerate(idx):
        m, o, h, l, c, v, vw = bb[k]
        if m >= EOD:
            out, mins = o, m - sig["at"]
            break
        mins = m - sig["at"] + 1
        if not held:
            if (l <= stp) if side > 0 else (h >= stp):
                out, why = (o if ((o < stp) if side > 0 else (o > stp)) else stp), "stop"
                break
            if (h >= tgt) if side > 0 else (l <= tgt):
                if (o > tgt) if side > 0 else (o < tgt):           # opened through +$50: take the open
                    out, why = o, "target"
                    break
                last5 = bb[max(0, k - 5):k]
                mom = sum((b[4] > b[1]) if side > 0 else (b[4] < b[1]) for b in last5) >= 3
                fl = True
                if kind == "mfr" and delta is not None and m <= 690:
                    fl = side * sum(delta.get(b[0], 0.0) for b in last5) > 0
                ahead = [x for x in levels if side * (x - tgt) > tgt * ROOM]
                lvl = (min(ahead) if side > 0 else max(ahead)) if ahead else None
                if not (mom and fl and lvl is not None):
                    out, why = tgt, "target"
                    break
                held = True
                # the rest of this minute after +$50: only the level can be reached (cautious: no floor check)
                if (h >= lvl) if side > 0 else (l <= lvl):
                    out, why = lvl, "run_level"
                    break
                out = c
                continue
            out = c
            continue
        # holding past +$50
        if (l <= flr) if side > 0 else (h >= flr):
            out, why = (o if ((o < flr) if side > 0 else (o > flr)) else flr), "run_floor"
            break
        if (h >= lvl) if side > 0 else (l <= lvl):
            out, why = (o if ((o > lvl) if side > 0 else (o < lvl)) else lvl), "run_level"
            break
        pb = bb[k - 1]
        if (c < pb[3]) if side > 0 else (c > pb[2]):
            out, why = c, "run_momentum"
            break
        out = c
    if out is None:
        return None
    pct = side * (out / e - 1)
    return {"r": round(pct / (STOP_USD / SIZE), 3), "pct": round(pct * 100, 4), "usd": round(pct * SIZE, 2),
            "why": why, "min": mins, "held": held}


def simulate(sig, bb, tp: str, hold: int):
    e, s, side = sig["entry"], sig["stop"], sig["side"]
    risk = abs(e - s)
    tgt = e + side * float(tp) * risk
    stop_at = min(sig["at"] + hold, HARD)
    out, why, mins = None, "time", 0
    for m, o, h, l, c, v, vw in bb:
        if m < sig["at"]:
            continue
        if m >= stop_at:
            out, mins = o, m - sig["at"]
            break
        mins = m - sig["at"] + 1
        if (l <= s) if side > 0 else (h >= s):
            out, why = (o if ((o < s) if side > 0 else (o > s)) else s), "stop"
            break
        if (h >= tgt) if side > 0 else (l <= tgt):
            out, why = (o if ((o > tgt) if side > 0 else (o < tgt)) else tgt), "target"
            break
        out = c
    if out is None:
        return None
    return {"r": round(side * (out - e) / risk, 3), "pct": round(side * (out / e - 1) * 100, 4),
            "why": why, "min": mins}


# ===================================================================== demo data
def demo_bars(syms, d):
    out = V.demo_bars(syms, d)
    for s in syms:                                 # V.demo_bars starts at 09:30 already
        out[s] = [b for b in out[s] if b[0] < 960]
    return out


def demo_cvd(bb):
    rnd = random.Random(hash((len(bb), bb[0][1])))
    return {m: (c - o) / o * 4e6 + rnd.gauss(0, 3000) for m, o, h, l, c, v, vw in bb if m < 690}


# ===================================================================== report
FILTERS = {
    "all": lambda r: True,
    "mkt": lambda r: r["mkt"] is True,
    "semis": lambda r: r["semi"] is True,
    "inplay": lambda r: r["inplay"],
    "top3": lambda r: r["top3"],
    "mkt+inplay": lambda r: r["mkt"] is True and r["inplay"],
    "mkt+top3": lambda r: r["mkt"] is True and r["top3"],
    "semis+inplay": lambda r: r["semi"] is True and r["inplay"],
}
# CVD context rules (4 Dec 2026, after the SNDK short of 3 Dec): each one is tested as a "skip the trade if ..." filter
CTX_KEYS = ["ag_px", "ag_cvd", "absorbed", "flow_corr", "sess_vw", "vw30", "cvd_sess"]
CTX = {
    "none": lambda r: True,
    "not absorbed": lambda r: not r.get("absorbed"),
    "flow_corr >= 0": lambda r: r.get("flow_corr") is None or r["flow_corr"] >= 0,
    "flow_corr >= 0.2": lambda r: r.get("flow_corr") is None or r["flow_corr"] >= 0.2,
    "sess_vw >= 50%": lambda r: r.get("sess_vw") is None or r["sess_vw"] >= 0.5,
    "vw30 with trade": lambda r: r.get("vw30") is None or r["vw30"] > 0,
    "session CVD with trade": lambda r: r.get("cvd_sess") is None or r["cvd_sess"] > 0,
    "not absorbed + sess_vw >= 50%": lambda r: not r.get("absorbed") and (r.get("sess_vw") is None or r["sess_vw"] >= 0.5),
    "not absorbed + flow_corr >= 0": lambda r: not r.get("absorbed") and (r.get("flow_corr") is None or r["flow_corr"] >= 0),
    "all three": lambda r: (not r.get("absorbed") and (r.get("sess_vw") is None or r["sess_vw"] >= 0.5)
                            and (r.get("flow_corr") is None or r["flow_corr"] >= 0)),
}


def st(rows):
    s = V.stats(rows)
    if s["n"]:
        s["breakeven_bps"] = round(s["avg_pct"] * 100, 1)          # round-trip cost that zeroes the average
        s["avg_min"] = round(sum(r.get("min", 0) for r in rows) / len(rows), 1)
    return s


def pick(rows, key):
    return [{"d": r["d"], **r["res"][key]} for r in rows if key in r["res"]]


def ust(rows):
    """Stats under the dollar rule: rows carry usd / why from simulate_usd."""
    if not rows:
        return {"n": 0}
    n = len(rows)
    usd = [r["usd"] for r in rows]
    mean = sum(usd) / n
    sd = (sum((x - mean) ** 2 for x in usd) / max(1, n - 1)) ** 0.5
    w = sum(r["usd"] > 0 for r in rows)
    lo = sum(r["usd"] < 0 for r in rows)
    wins = [x for x in usd if x > 0]
    held = [r for r in rows if r.get("held")]
    gw = sum(x for x in usd if x > 0)
    gl = -sum(x for x in usd if x < 0)
    return {"n": n, "win": round(100 * w / n, 1), "loss": round(100 * lo / n, 1),
            "open": round(100 * sum(r["why"] == "time" for r in rows) / n, 1),
            "avg_win": round(sum(wins) / len(wins), 1) if wins else None,
            "held": round(100 * len(held) / n, 1),
            "held_avg": round(sum(r["usd"] for r in held) / len(held), 1) if held else None, "avg_usd": round(mean, 2), "total_usd": round(sum(usd), 0),
            "pf": round(gw / gl, 2) if gl else None, "t": round(mean / (sd / n ** 0.5), 2) if sd else None,
            "avg_min": round(sum(r["min"] for r in rows) / n, 1)}


def build_report(trades, days, split, title):
    IS = [t for t in trades if t["d"] < split]
    OS = [t for t in trades if t["d"] >= split]
    need = 100 * STOP_USD / (WIN_USD + STOP_USD)
    grid, rgrid = {}, {}
    rkeys = [f"{tp}|{h}" for tp in TPS for h in HOLDS]
    for setup in SETUPS:
        for side in ("both", "long", "short"):
            for fname, f in FILTERS.items():
                sel = lambda rows: [t for t in rows if t["setup"] == setup and f(t)  # noqa: E731
                                    and (side == "both" or t["side"] == (1 if side == "long" else -1))]
                a, b = sel(IS), sel(OS)
                grid[f"{setup}|{side}|{fname}"] = {"is": ust(pick(a, "usd")), "oos": ust(pick(b, "usd")),
                                                   "all": ust(pick(a + b, "usd"))}
                for k in rkeys:
                    rgrid[f"{setup}|{side}|{fname}|{k}"] = {"is": st(pick(a, k)), "oos": st(pick(b, k))}
    best = {}
    for setup in SETUPS:
        cands = [(k, v) for k, v in grid.items() if k.startswith(setup + "|")
                 and v["is"]["n"] >= 60 and v["is"].get("t") is not None]
        if cands:
            k, v = max(cands, key=lambda kv: kv[1]["is"]["t"])
            best[setup] = {"cell": k, **v}
    L = [f"# AI scalping - 1-minute VWAP + CVD + volume ({title})", "",
         f"**Rule:** ${ACCOUNT:,.0f} account x {LEVERAGE:g} leverage = ${SIZE:,.0f} a trade. WIN as soon as the trade is "
         f"+${WIN_USD:g} (price {100 * WIN_USD / SIZE:.2f}% your way) at any moment; LOSS as soon as it is "
         f"-${STOP_USD:g} ({100 * STOP_USD / SIZE:.2f}% against). Stop first if one minute touches both. Neither by "
         f"15:55 = closed at the market (\"open\" column). No costs (your setting).", "",
         f"**Break-even win rate: {need:.1f}%.** Winning ${WIN_USD:g} and losing ${STOP_USD:g} means you need to win "
         f"{need:.0f} trades in 100 just to stay flat.", "",
         f"Basket: {len(BASKET)} AI stocks, sessions {days[0]} to {days[-1]}. In-sample before {split}, "
         f"out-of-sample (unseen) from {split}.", "",
         "## Every setup x filter (both sides)", "",
         "| Setup | Filter | Trades | Win % | Loss % | Open % | Avg $ | Total $ | IS win % | IS avg $ "
         "| OOS trades | OOS win % | OOS avg $ | OOS total $ |",
         "|---|---|---|---|---|---|---|---|---|---|---|---|---|---|"]
    for setup in SETUPS:
        for side in ("both", "long", "short"):
            for fname in FILTERS:
                if side != "both" and fname not in ("all", "mkt"):
                    continue
                g = grid[f"{setup}|{side}|{fname}"]
                x, a, b = g["all"], g["is"], g["oos"]
                if not x["n"]:
                    continue
                name = setup if side == "both" else f"{setup} ({side})"
                L.append(f"| {name} | {fname} | {x['n']} | {x['win']} | {x['loss']} | {x['open']} | "
                         f"{x['avg_usd']} | {x['total_usd']:,.0f} | {a.get('win', '-')} | {a.get('avg_usd', '-')} | "
                         f"{b['n']} | {b.get('win', '-')} | {b.get('avg_usd', '-')} | "
                         f"{b.get('total_usd', 0):,.0f} |")
    # ---- "let it run" vs close at +$50
    names = {"usd": "close at +$50", "run_mfr50": "run: candles+CVD+room, floor +$50",
             "run_mfr25": "run: candles+CVD+room, floor +$25", "run_mr50": "run: candles+room, floor +$50",
             "run_mr25": "run: candles+room, floor +$25"}
    cells = [(f"{x}", lambda t, x=x: t["setup"] == x) for x in SETUPS] + \
        [("pullback short top3", lambda t: t["setup"] == "pullback" and t["side"] < 0 and t["top3"])]
    L += ["", "## Let winners run vs close at +$50", "",
          "Win = closed in profit. Held % = trades that reached +$50 and looked promising, so were kept open; "
          "Held avg $ = what those made in the end.", "",
          "| Setup | Exit rule | Trades | Win % | Avg win $ | Avg $ | Total $ | Held % | Held avg $ | OOS avg $ "
          "| OOS total $ |", "|---|---|---|---|---|---|---|---|---|---|---|"]
    run = {}
    for cname, f in cells:
        for rule, rn in names.items():
            a = ust(pick([t for t in trades if f(t)], rule))
            b = ust(pick([t for t in OS if f(t)], rule))
            run[f"{cname}|{rule}"] = {"all": a, "oos": b}
            if a["n"]:
                L.append(f"| {cname} | {rn} | {a['n']} | {a['win']} | {a['avg_win']} | {a['avg_usd']} | "
                         f"{a['total_usd']:,.0f} | {a['held']} | {a['held_avg'] if a['held_avg'] is not None else '-'} | "
                         f"{b.get('avg_usd', '-')} | {b.get('total_usd', 0):,.0f} |")
    ends = defaultdict(lambda: defaultdict(int))
    for t in trades:
        for rule in RUN_RULES:
            r = t["res"].get(rule)
            if r and r.get("held"):
                ends[rule][r["why"]] += 1
    L += ["", "How held trades ended: " + "; ".join(
        f"{names[k]}: " + ", ".join(f"{w.replace('run_', '')} {n}" for w, n in sorted(v.items()))
        for k, v in ends.items())]
    # ---- focus cell: pullback shorts on the day's top-3 relative-volume stocks
    foc = [t for t in trades if t["setup"] == "pullback" and t["side"] < 0 and t["top3"]]
    L += ["", "## Focus: pullback shorts on the top-3 stocks (entries 09:30-11:30 New York)", "",
          "| Exit rule | Period | Trades | Win % | Avg $ | Total $ | Held % |", "|---|---|---|---|---|---|---|"]
    for rule, rn in names.items():
        for pname, rows in (("first part", [t for t in foc if t["d"] < split]),
                            ("unseen", [t for t in foc if t["d"] >= split]), ("all", foc)):
            x = ust(pick(rows, rule))
            if x["n"]:
                L.append(f"| {rn} | {pname} | {x['n']} | {x['win']} | {x['avg_usd']} | {x['total_usd']:,.0f} | "
                         f"{x['held']} |")
    L += ["", "By entry time (New York), all sessions:", "",
          "| Entry | " + " | ".join(f"{names[r]} (n / win % / avg $)" for r in ("usd", "run_mfr50", "run_mr50")) + " |",
          "|---|---|---|---|"]
    for lo in range(570, 690, 30):
        rows = [t for t in foc if lo <= t["at"] - 1 < lo + 30]
        cells_ = []
        for r in ("usd", "run_mfr50", "run_mr50"):
            x = ust(pick(rows, r))
            cells_.append(f"{x['n']} / {x['win']} / {x['avg_usd']}" if x["n"] else "-")
        L.append(f"| {lo // 60:02d}:{lo % 60:02d}-{(lo + 30) // 60:02d}:{(lo + 30) % 60:02d} | " + " | ".join(cells_) + " |")
    mo = defaultdict(list)
    for t in foc:
        mo[t["d"][:7]].append({"d": t["d"], **t["res"]["usd"]})
    L += ["", "By month (close at +$50): " + ", ".join(
        f"{k} {ust(v)['n']} trades {ust(v)['total_usd']:+,.0f}$" for k, v in sorted(mo.items()))]
    L += ["", "## Best in-sample cell per setup, then the unseen months", "",
          "| Setup | Side / filter | IS trades | IS win % | IS avg $ | OOS trades | OOS win % | OOS avg $ | OOS total $ |",
          "|---|---|---|---|---|---|---|---|---|"]
    for setup, v in best.items():
        a, b = v["is"], v["oos"]
        L.append(f"| {setup} | {v['cell'].split('|', 1)[1]} | {a['n']} | {a['win']} | {a['avg_usd']} | {b['n']} | "
                 f"{b.get('win', '-')} | {b.get('avg_usd', '-')} | {b.get('total_usd', 0):,.0f} |")
    per = defaultdict(list)
    for t in trades:
        if "usd" in t["res"]:
            per[t["s"]].append({"d": t["d"], **t["res"]["usd"]})
    L += ["", "## Per stock (every setup, all sessions)", "", "| Stock | Trades | Win % | Loss % | Avg $ | Total $ |",
          "|---|---|---|---|---|---|"]
    for s_, rows in sorted(per.items(), key=lambda kv: -ust(kv[1])["avg_usd"]):
        x = ust(rows)
        L.append(f"| {s_} | {x['n']} | {x['win']} | {x['loss']} | {x['avg_usd']} | {x['total_usd']:,.0f} |")
    mon = defaultdict(list)
    for t in trades:
        if "usd" in t["res"]:
            mon[(t["d"][:7], t["setup"])].append({"d": t["d"], **t["res"]["usd"]})
    L += ["", "## By month (all filters off)", "", "| Month | " + " | ".join(f"{s_} win % / total $" for s_ in SETUPS)
          + " |", "|---|" + "---|" * len(SETUPS)]
    for mo in sorted({k[0] for k in mon}):
        cells = []
        for s_ in SETUPS:
            x = ust(mon.get((mo, s_), []))
            cells.append(f"{x.get('win', '-')} / {x.get('total_usd', 0):,.0f}" if x["n"] else "-")
        L.append(f"| {mo} | " + " | ".join(cells) + " |")
    # ---- CVD context rules (4 Dec 2026)
    ctx = {}
    ccells = [("pullback short top3 (tier A)", lambda t: t["setup"] == "pullback" and t["side"] < 0 and t["top3"]),
              ("levelbreak VWAP long (tier A)", lambda t: t["setup"] == "levelbreak" and t["side"] > 0
               and t.get("level") == "VWAP"),
              ("flushbase absorbed (tier A)", lambda t: t["setup"] == "flushbase" and t.get("cvd_rel") is not None
               and t["cvd_rel"] <= -0.02)] + \
        [(f"{x} {sd}", lambda t, x=x, v=v: t["setup"] == x and t["side"] == v)
         for x in SETUPS for sd, v in (("long", 1), ("short", -1))]
    L += ["", "## CVD context rules (4 Dec 2026, after the SNDK pullback short of 3 Dec)", "",
          "Each rule SKIPS a signal. absorbed = price moved 0.3%+ against the trade off the last 10 minutes' "
          "extreme while CVD went WITH the trade (short: price up off the low while CVD falls = sellers absorbed). "
          "flow_corr = correlation of 1-minute price change with 1-minute delta over 15 min. sess_vw = share of "
          "the session's closes on the trade's side of VWAP. vw30 = VWAP rising (long) / falling (short) over "
          "30 min. A rule is worth keeping only if it lifts the avg $ in BOTH periods.", "",
          "| Cell | Rule | Kept | Kept win % | Kept avg $ | First part kept / avg $ | Unseen kept / avg $ | "
          "Skipped | Skipped win % | Skipped avg $ |", "|---|---|---|---|---|---|---|---|---|---|"]
    for cname, f in ccells:
        base = [t for t in trades if f(t)]
        if len(base) < 20:
            continue
        for rn, rf in CTX.items():
            kept = [t for t in base if rf(t)]
            skip = [t for t in base if not rf(t)]
            a, b = ust(pick([t for t in kept if t["d"] < split], "usd")), ust(pick([t for t in kept if t["d"] >= split], "usd"))
            x, s_ = ust(pick(kept, "usd")), ust(pick(skip, "usd"))
            ctx[f"{cname}|{rn}"] = {"kept": x, "is": a, "oos": b, "skipped": s_}
            if not x["n"]:
                continue
            L.append(f"| {cname} | {rn} | {x['n']} | {x['win']} | {x['avg_usd']} | {a['n']} / {a.get('avg_usd', '-')} "
                     f"| {b['n']} / {b.get('avg_usd', '-')} | {s_['n']} | {s_.get('win', '-')} | "
                     f"{s_.get('avg_usd', '-')} |")
    # ---- VWAP bounce + CVD turn (4 Dec 2026)
    vb = [t for t in trades if t["setup"] == "vwapcvd"]
    vbo = {}
    if vb:
        days_n = len({t["d"] for t in trades}) or 1
        names = {"usd": "+$50 / -$100 (house rule)", "cvd_dd25": "until CVD gives back 25% of its gain", "cvd_dd40": "... 40%",
                 "cvd_dd60": "... 60%", "cvd_nh10": "until no new CVD high for 10 min", "cvd_nh20": "... 20 min"}
        L += ["", "## VWAP bounce + CVD turn (Giacomo's SNDK, 3 Dec 2026)", "",
              f"{len(vb)} signals in {days_n} sessions ({len(vb) / days_n:.1f} a day across the basket). $ at ${SIZE:,.0f} a trade, "
              "no costs. Exits by CVD hold until CVD stops rising (or the stop under the pullback low; CVD data ends at "
              f"{'13:00' if _EL else '11:30'} New York, where open trades close).", "",
              "| Side | Exit | Trades | Win % | Avg $ | Total $ | Avg % | Avg min | First part avg $ | Unseen trades | Unseen avg $ | Stopped % |",
              "|---|---|---|---|---|---|---|---|---|---|---|---|"]
        for sd, sv in (("long", 1), ("short", -1), ("both", 0)):
            rows_ = [t for t in vb if not sv or t["side"] == sv]
            for rule, rn in names.items():
                a_, b_ = ust(pick([t for t in rows_ if t["d"] < split], rule)), ust(pick([t for t in rows_ if t["d"] >= split], rule))
                x = ust(pick(rows_, rule))
                vbo[f"{sd}|{rule}"] = {"all": x, "is": a_, "oos": b_}
                if not x["n"]:
                    continue
                stopped = sum(1 for t in rows_ if rule in t["res"] and t["res"][rule]["why"] == "stop") / x["n"] * 100
                avgp = sum(t["res"][rule]["pct"] for t in rows_ if rule in t["res"]) / x["n"]
                L.append(f"| {sd} | {rn} | {x['n']} | {x['win']} | {x['avg_usd']} | {x['total_usd']:,.0f} | {avgp:.3f} | {x['avg_min']} | "
                         f"{a_.get('avg_usd', '-')} | {b_['n']} | {b_.get('avg_usd', '-')} | {stopped:.0f} |")
        L += ["", "Stronger CVD turn (rho = CVD gained since its low / shares traded since), exit until CVD gives back 40%:", "",
              "| rho at least | Trades | Win % | Avg $ | First part avg $ | Unseen avg $ |", "|---|---|---|---|---|---|"]
        for th in (0, 0.02, 0.05, 0.1, 0.15):
            rows_ = [t for t in vb if (t.get("rho") or 0) >= th]
            x, a_, b_ = ust(pick(rows_, "cvd_dd40")), ust(pick([t for t in rows_ if t["d"] < split], "cvd_dd40")), ust(pick([t for t in rows_ if t["d"] >= split], "cvd_dd40"))
            vbo[f"rho{th}"] = {"all": x, "is": a_, "oos": b_}
            if x["n"]:
                L.append(f"| {th} | {x['n']} | {x['win']} | {x['avg_usd']} | {a_.get('avg_usd', '-')} | {b_.get('avg_usd', '-')} |")
        L += ["", "Market filter (QQQ on the trade's side of its VWAP), exit until CVD gives back 40%:", "",
              "| Filter | Trades | Win % | Avg $ | First part avg $ | Unseen avg $ |", "|---|---|---|---|---|---|"]
        for fn, f in (("all", lambda t: True), ("QQQ with the trade", lambda t: t["mkt"] is True), ("top-3 rel. volume", lambda t: t["top3"])):
            rows_ = [t for t in vb if f(t)]
            x, a_, b_ = ust(pick(rows_, "cvd_dd40")), ust(pick([t for t in rows_ if t["d"] < split], "cvd_dd40")), ust(pick([t for t in rows_ if t["d"] >= split], "cvd_dd40"))
            if x["n"]:
                L.append(f"| {fn} | {x['n']} | {x['win']} | {x['avg_usd']} | {a_.get('avg_usd', '-')} | {b_.get('avg_usd', '-')} |")
    L += ["", "Filters: mkt = QQQ on the trade's side of its VWAP; semis = same for SMH; inplay = first-5-minute "
          "volume >= 1.5x its 20-session average or a 2%+ gap; top3 = one of the day's 3 basket stocks with the "
          "highest first-5-minute relative volume. A gap through the stop fills at the open, so a few losses are "
          "bigger than the stop. Every trade in trades.json.gz; the older R-multiple grid is in backtest.json (\"r_grid\")."]
    return {"grid": grid, "run": run, "r_grid": rgrid, "cvd_ctx": ctx, "vwapcvd": vbo, "best": best, "split": split, "sessions": [days[0], days[-1]],
            "rule": {"account": ACCOUNT, "leverage": LEVERAGE, "win_usd": WIN_USD, "stop_usd": STOP_USD}}, \
        "\n".join(L) + "\n"



# ===================================================================== direction-only signals (4 Dec 2026)
# Giacomo wants buy/sell arrows on the Live Flow chart that only say "price goes up / down from here" (no stop, no target).
# So every signal is also judged on direction alone: the price N minutes later vs the entry (FWD). Two extra candidates
# come from the Live Flow page's live read (docs/flow.js readFlow), so the page can show exactly what is tested here:
#   absorb  price 0.3%+ off its 10-minute low while CVD is at or under its level at that low (selling absorbed) -> BUY;
#           mirror at the high -> SELL. Fires when the state starts, at most once per 10 minutes per side.
#   flow    CVD drives price (1-minute price change vs delta correlation >= 0.2 over 15 minutes) and both rose over the
#           last 10 minutes -> BUY (both fell -> SELL). Same onset / 10-minute rule.
FWD = [5, 15, 30, 60]
DIR_COOL = 10


def _corr(xs, ys):
    n = len(xs)
    if n < 5:
        return None
    mx, my = sum(xs) / n, sum(ys) / n
    sxy = sum((a - mx) * (b - my) for a, b in zip(xs, ys))
    sxx = sum((a - mx) ** 2 for a in xs)
    syy = sum((b - my) ** 2 for b in ys)
    return sxy / (sxx * syy) ** 0.5 if sxx > 0 and syy > 0 else None


def dir_states(bb, delta):
    """Per bar (index), the live read's states: {"absorb": +1/-1/0, "flow": +1/-1/0}. Needs CVD."""
    vwap, cvd = series(bb, delta)
    C, H, L = [b[4] for b in bb], [b[2] for b in bb], [b[3] for b in bb]
    D = [cvd[0]] + [cvd[k] - cvd[k - 1] for k in range(1, len(cvd))]
    out = []
    for i in range(len(bb)):
        st = {"absorb": 0, "flow": 0}
        if i >= 11:
            w0 = i - 10
            jl = min(range(w0, i), key=lambda k: L[k])
            jh = max(range(w0, i), key=lambda k: H[k])
            if (C[i] / L[jl] - 1) * 100 >= 0.3 and cvd[i] <= cvd[jl]:
                st["absorb"] = 1
            elif (1 - C[i] / H[jh]) * 100 >= 0.3 and cvd[i] >= cvd[jh]:
                st["absorb"] = -1
            k0 = max(1, i - 14)
            r = _corr([C[k] - C[k - 1] for k in range(k0, i + 1)], D[k0:i + 1])
            dp, dc = C[i] - C[i - 10], cvd[i] - cvd[i - 10]
            if r is not None and r >= 0.2 and dp > 0 and dc > 0:
                st["flow"] = 1
            elif r is not None and r >= 0.2 and dp < 0 and dc < 0:
                st["flow"] = -1
        out.append(st)
    return out


def dir_signals(bb, delta, first=FIRST, last=LAST):
    """The onsets of the live read's states as signals: [{setup, side, at, entry}] (entry = that minute's close)."""
    if delta is None or len(bb) < 12 or bb[0][0] != 570:
        return []
    sts = dir_states(bb, delta)
    out, lastat = [], {}
    for i in range(1, len(bb)):
        m = bb[i][0]
        if not first <= m <= last:
            continue
        for kind in ("absorb", "flow"):
            sd = sts[i][kind]
            if not sd or sts[i - 1][kind] == sd:
                continue
            key = (kind, sd)
            if key in lastat and m - lastat[key] < DIR_COOL:
                continue
            lastat[key] = m
            out.append({"setup": kind, "side": sd, "at": m + 1, "entry": bb[i][4]})
    return out


def fwd_moves(sig, bb):
    """Side-adjusted % move from the entry to the close N minutes later, for N in FWD (None past the data)."""
    cl = {b[0]: b[4] for b in bb}
    e, sd, m0 = sig["entry"], sig["side"], sig["at"] - 1
    return {str(n): (round(sd * (cl[m0 + n] / e - 1) * 100, 4) if (m0 + n) in cl else None) for n in FWD}


def dir_report(rows, split):
    """Markdown + json: for each signal and side, how often price went the signal's way after 5 / 15 / 30 / 60 minutes."""
    L, js = ["", "## Direction only: does price go the signal's way? (4 Dec 2026)", "",
             "Right % = share of signals where the close N minutes later is past the entry in the signal's direction "
             "(buy: higher, sell: lower); avg = the average move in the signal's direction, %. A coin flip is 50%. "
             "Worth showing on the chart only if right % is above 50 in BOTH the first part and the unseen months.", "",
             "| Signal | Side | Count | " + " | ".join(f"{n} min right % / avg %" for n in FWD) +
             " | 15 min right %: first part / unseen | 30 min: first / unseen |", "|---|---|---|" + "---|" * len(FWD) + "---|---|"], {}
    names = sorted({r["setup"] for r in rows})
    for nm in names:
        for sd, sv in (("buy", 1), ("sell", -1)):
            rs = [r for r in rows if r["setup"] == nm and r["side"] == sv]
            if len(rs) < 20:
                continue
            def st(sub, n):
                v = [r["fwd"][str(n)] for r in sub if r["fwd"].get(str(n)) is not None]
                return (round(100 * sum(x > 0 for x in v) / len(v), 1), round(sum(v) / len(v), 3), len(v)) if v else (None, None, 0)
            cells = [st(rs, n) for n in FWD]
            a15, b15 = st([r for r in rs if r["d"] < split], 15), st([r for r in rs if r["d"] >= split], 15)
            a30, b30 = st([r for r in rs if r["d"] < split], 30), st([r for r in rs if r["d"] >= split], 30)
            js[f"{nm}|{sd}"] = {"n": len(rs), "fwd": {str(n): c for n, c in zip(FWD, cells)}, "is15": a15, "oos15": b15, "is30": a30, "oos30": b30}
            L.append(f"| {nm} | {sd} | {len(rs)} | " + " | ".join(f"{c[0]} / {c[1]}" if c[2] else "-" for c in cells) +
                     f" | {a15[0]} / {b15[0]} | {a30[0]} / {b30[0]} |")
    return js, "\n".join(L) + "\n"

# ===================================================================== main
def main() -> None:
    ap = argparse.ArgumentParser()
    ap.add_argument("--demo", action="store_true")
    a = ap.parse_args()
    t0 = time.time()
    if a.demo:
        days = [(datetime(2026, 5, 1) + timedelta(days=k)).date().isoformat() for k in range(0, 200)]
        days = [d for d in days if datetime.fromisoformat(d).weekday() < 5]
        win, cache, out_dir = days[WARM], {}, Path("/tmp/ai_scalp-demo")
    else:
        days, win, out_dir = V.trading_days(), FROM, OUT
        cache = V.load_cache()
    i0 = next((i for i, d in enumerate(days) if d >= win), len(days))
    days = days[max(0, i0 - WARM):]
    print(f"AI basket {len(BASKET)} stocks, window {win}..{days[-1]}, {len(cache)} stock-days of CVD cached",
          flush=True)
    trades, hist5, prev_close = [], defaultdict(lambda: deque(maxlen=20)), {}
    dirs = []                                                 # direction-only signals (dir_signals)
    prev_bars, today_bars = {}, {}
    daystats: dict[str, dict] = defaultdict(dict)             # {sym: {day: [range %, $ volume (M), first-5-min rvol]}}
    cov = [0, 0]
    for d in days:
        live = d >= win
        try:
            if a.demo:
                bars = demo_bars(BASKET + INDEX, d)
            else:
                syms = BASKET + INDEX
                with ThreadPoolExecutor(max_workers=6) as ex:
                    parts = ex.map(lambda j: V.day_bars(syms[j:j + 100], d), range(0, len(syms), 100))
                bars = {k: v for part in parts for k, v in part.items()}
        except Exception as e:                                   # noqa: BLE001
            print(f"  {d}: skipped ({e})", flush=True)
            continue
        side_of = {}
        for ix in INDEX:
            bb = bars.pop(ix, None)
            if bb:
                vw, _ = series(bb, None)
                side_of[ix] = {b[0] + 1: b[4] > w for b, w in zip(bb, vw)}
        info = {}
        for s, bb in bars.items():
            if len(bb) < 60 or bb[0][0] != 570:
                continue
            v5 = sum(b[5] for b in bb if b[0] < 575)
            h = hist5[s]
            rvol = v5 / (sum(h) / len(h)) if len(h) >= 10 and sum(h) else None
            gap = bb[0][1] / prev_close[s] - 1 if s in prev_close else None
            info[s] = (rvol, gap)
            if live:                                          # per stock-day facts for the theme check
                hi, lo = max(b[2] for b in bb), min(b[3] for b in bb)
                daystats[s][d] = [round((hi - lo) / bb[0][1] * 100, 2), round(sum(b[5] * b[6] for b in bb) / 1e6, 1),
                                  round(rvol, 2) if rvol else None]
            if s in today_bars:
                prev_bars[s] = today_bars[s]
            today_bars[s] = bb
            h.append(v5)
            if bb[-1][0] >= 950:
                prev_close[s] = bb[-1][4]
        if not live:
            continue
        top3 = set(sorted((s for s in info if info[s][0]), key=lambda s: -info[s][0])[:3])
        n0 = len(trades)
        for s, (rvol, gap) in info.items():
            bb = bars[s]
            cv = demo_cvd(bb) if a.demo else cache.get(f"{s}|{d}")
            cov[cv is None] += 1
            for sig in signals(bb, cv, prev_bars.get(s)):
                al = lambda ix: (None if sig["at"] not in side_of.get(ix, {})  # noqa: E731
                                 else side_of[ix][sig["at"]] == (sig["side"] > 0))
                row = {"s": s, "d": d, "setup": sig["setup"], "side": sig["side"], "at": sig["at"],
                       "entry": round(sig["entry"], 4), "stop": round(sig["stop"], 4), "stretch": sig["stretch"],
                       "level": sig.get("level"), "base_pct": sig.get("base_pct"), "rho": sig.get("rho"),
                       "cvd_rel": sig.get("cvd_rel"), "drift": sig.get("drift"), "under": sig.get("under"), "pre": sig.get("pre"),
                       **{k: sig.get(k) for k in CTX_KEYS},
                       "rvol": round(rvol, 2) if rvol else None, "gap": round(gap * 100, 2) if gap else None,
                       "inplay": bool((rvol and rvol >= 1.5) or (gap and abs(gap) >= 0.02)),
                       "top3": s in top3, "mkt": al("QQQ"), "semi": al("SMH"), "res": {}}
                r = simulate_usd(sig, bb)
                if r:
                    row["res"]["usd"] = r
                for k, tgt in TARGETS.items():                 # bigger targets, same -$100 (1%) stop
                    r = simulate_usd(sig, bb, win_usd=tgt)
                    if r:
                        row["res"][k] = r
                if sig["setup"] == "vwapcvd":
                    for rule in CVD_EXITS:
                        r = simulate_cvd(sig, bb, cv, rule)
                        if r:
                            row["res"][rule] = r
                lv = levels_for(sig, bb, prev_bars.get(s))
                for rule in ([] if LIGHT else RUN_RULES):
                    r = simulate_run(sig, bb, cv, lv, rule)
                    if r:
                        row["res"][rule] = r
                for tp in (TPS if sig["r_ok"] and not LIGHT else []):
                    for hd in HOLDS:
                        r = simulate(sig, bb, tp, hd)
                        if r:
                            row["res"][f"{tp}|{hd}"] = r
                row["fwd"] = fwd_moves(sig, bb)
                if row["res"]:
                    trades.append(row)
            for sig in dir_signals(bb, cv):
                dirs.append({"s": s, "d": d, "setup": sig["setup"], "side": sig["side"], "at": sig["at"],
                             "entry": round(sig["entry"], 4), "top3": s in top3, "fwd": fwd_moves(sig, bb)})
        print(f"  {d}: +{len(trades) - n0} signals, {len(trades)} total ({time.time() - t0:.0f}s)", flush=True)
    live_days = sorted({t["d"] for t in trades}) or [win]
    all_days = sorted({t["d"] for t in trades}) or [d for d in days if d >= win]
    split = all_days[len(all_days) * 2 // 3] if len(all_days) >= 3 else all_days[-1]
    js, md = build_report(trades, all_days, split, "demo, synthetic data" if a.demo else
                          f"{all_days[0]} to {all_days[-1]}")
    js["coverage"] = {"with_cvd": cov[0], "without_cvd": cov[1], "trade_days": len(live_days)}
    djs, dmd = dir_report([{**t, "setup": t["setup"]} for t in trades] + dirs, split)
    js["direction"] = djs
    md += dmd
    out_dir.mkdir(parents=True, exist_ok=True)
    (out_dir / "backtest.json").write_text(json.dumps(js, separators=(",", ":")))
    (out_dir / "report.md").write_text(md)
    (out_dir / "daystats.json.gz").write_bytes(gzip.compress(json.dumps(daystats, separators=(",", ":")).encode()))
    (out_dir / "trades.json.gz").write_bytes(gzip.compress(json.dumps(trades, separators=(",", ":")).encode()))
    (out_dir / "dirs.json.gz").write_bytes(gzip.compress(json.dumps(dirs, separators=(",", ":")).encode()))
    print(md)
    print(f"CVD on {cov[0]} of {sum(cov)} stock-days. Wrote {out_dir} in {time.time() - t0:.0f}s", flush=True)


if __name__ == "__main__":
    main()
