"""Giacomo's setup: the opening flush and the CVD turn (one stock, one date range, 1-minute bars, full day).

LONG (short = the same upside down)
  Flush   from the 09:30 open the price falls at least 0.5% to a session low, and CVD falls with it: CVD's low so
          far is below zero and comes within 5 minutes of the price low.
  Turn    between 09:35 and 10:00 (the first 30 minutes): CVD has come back up by at least 25% of its fall
          (from 0 to its low) and is higher than 3 minutes ago, and the price closes above the highs of the
          previous 3 minutes. Entry at that 1-minute close. One trade per day (the first setup, long or short).
          v2: the flush low must be at least 3 minutes old (no new price low, and no new CVD low, in the
          last 3 minutes) - a confirmed low, not the first uptick.
  Stop    one tick under the flush low.
  Levels  previous day high, low and close, half gap (midpoint of yesterday's close and today's open),
          previous day volume profile POC, value area high and low (70% of volume), VWAP and its +-1 and
          +-2 standard deviation bands (v2: the bands only from 10:00, when they have spread out).
  Exit    1) at a level: the price reaches a level above the entry, bounces (closes back under it within 3
             minutes) and CVD is falling (lower than 3 minutes before) -> out at that close;
          2) otherwise let it run until the price stops rising: a finished 5-minute candle closes under the
             low of the 5-minute candle before it -> out at that close;
          3) the stop; 4) 15:55 at the latest (never overnight). No costs.

    python engine/flush_turn.py MU 2026-10-28 2026-11-27     # needs ALPACA_KEY_ID / ALPACA_SECRET_KEY
Writes research/vwapcvd/flush_<SYM>.json (not the website).
"""
from __future__ import annotations

import json
import math
import sys
from concurrent.futures import ProcessPoolExecutor
from pathlib import Path

sys.path.insert(0, str(Path(__file__).resolve().parent))
import vwap_cvd as V  # noqa: E402

DROP = 0.005
CVD_BACK = 0.25
NEAR = 5
TOL = 0.0005
EOD = 955
# v2 (default): wait for a confirmed low/high and ignore the VWAP bands before 10:00. VERSION=1 gives the first rules.
import os  # noqa: E402
VERSION = int(os.environ.get("VERSION", "2"))
CONFIRM = 3 if VERSION >= 2 else 0      # minutes with no new price low and no new CVD low before entering
BANDS_FROM = 600 if VERSION >= 2 else 0  # VWAP +-1/+-2 sd count as levels only from 10:00
# EXITS=v5: Giacomo's management - stop to breakeven at +1R, then trail under each finished 5-minute candle;
# out when CVD makes a new 10-minute low against a long (high against a short) after 5+ minutes; no level exits.
EXITS_V5 = os.environ.get("EXITS") == "v5"
# EARLY tier (adaptive, price only): the move must be >= EARLY_MOVE x the stock's usual first-15-minute range and
# >= EARLY_CANDLES of today's median 1-minute candles; the turn = price back EARLY_PULL median candles off the
# extreme on a candle closing against the move. Nothing in fixed % or fixed minutes.
EARLY_MOVE = float(os.environ.get("EARLY_MOVE", "1.0"))
EARLY_CANDLES = float(os.environ.get("EARLY_CANDLES", "6"))
EARLY_PULL = float(os.environ.get("EARLY_PULL", "2"))


def profile(bars: list[tuple]) -> dict:
    """Previous day volume profile: POC, value area high / low (70%)."""
    if not bars:
        return {}
    px = bars[-1][4]
    step = max(0.01, round(px * 0.0005, 2))
    vol: dict[int, float] = {}
    for m, o, h, l, c, v, vw in bars:
        k = round(vw / step)
        vol[k] = vol.get(k, 0) + v
    keys = sorted(vol)
    poc = max(keys, key=lambda k: vol[k])
    total, inside = sum(vol.values()), vol[poc]
    lo = hi = keys.index(poc)
    while inside < 0.7 * total and (lo > 0 or hi < len(keys) - 1):
        up = vol[keys[hi + 1]] if hi < len(keys) - 1 else -1
        dn = vol[keys[lo - 1]] if lo > 0 else -1
        if up >= dn:
            hi += 1
            inside += up
        else:
            lo -= 1
            inside += dn
    return {"POC": poc * step, "VAH": keys[hi] * step, "VAL": keys[lo] * step}


def run_day(bb: list[tuple], cvd_d: dict[int, float], prev: list[tuple], rule: dict | None = None) -> dict:
    """rule (v3, scanner): {"range15": the stock's average first-15-minute range as a fraction of the open,
    "vol": {minute index: its average volume from 09:30 up to that minute}} - from the previous 20 sessions.
    With it: the flush low/high must come at 09:35 or later, the drop must be >= 1.5x range15, and volume so far
    must be >= 2x the average for that time of day.
    rule["price_only"] (EARLY tier, adaptive): no CVD condition and no fixed % or minutes. Measured in the stock's
    own terms: the move from the open must be >= its usual first-15-minute range (range15) and >= 6 of today's median
    1-minute candles; the turn is price coming back 2 median candles off the high/low on a candle closing against the
    move. Wild days need bigger moves and bigger pullbacks, quiet days smaller ones. Catches tops where buyers keep
    buying into it (CVD still rising, absorption) as soon as price turns.
    rule["min_cvd_usd"] (v4): the CVD move behind the flush, in dollars (shares x price), must be at least this -
    so thinly traded stocks, where a CVD "turn" is a few thousand shares of noise, are left out."""
    n = len(bb)
    mins = [b[0] for b in bb]
    cum, cv = 0.0, []
    for m in mins:
        cum += cvd_d.get(m, 0.0)
        cv.append(cum)
    pv = vol = pv2 = 0.0
    vwap, sd = [], []
    for m, o, h, l, c, v, vw in bb:
        pv += vw * v
        vol += v
        pv2 += vw * vw * v
        mu = pv / vol
        vwap.append(mu)
        sd.append(math.sqrt(max(0.0, pv2 / vol - mu * mu)))
    op = bb[0][1]
    static = {}
    if prev:
        pc = prev[-1][4]
        static = {"Prev high": max(b[2] for b in prev), "Prev low": min(b[3] for b in prev), "Prev close": pc,
                  "Half gap": (pc + op) / 2, **{f"Prev {k}": v for k, v in profile(prev).items()}}

    def levels(i):
        lv = dict(static)
        lv["VWAP"] = vwap[i]
        if mins[i] >= BANDS_FROM:
            lv.update({"VWAP +1sd": vwap[i] + sd[i], "VWAP +2sd": vwap[i] + 2 * sd[i],
                       "VWAP -1sd": vwap[i] - sd[i], "VWAP -2sd": vwap[i] - 2 * sd[i]})
        return lv

    # ---------------------------------------------------------------- entry
    sig = None
    lo_i = hi_i = 0
    want = (rule or {}).get("side", 0)            # live scanner: 1 = only look for the long turn, -1 = only the short
    for i in range(1, n):
        m = mins[i]
        if m >= (rule or {}).get("entry_until", 600):     # entries in the first 30 minutes (live scanner: to 10:30)
            break
        if bb[i - 1][3] < bb[lo_i][3]:
            lo_i = i - 1
        if bb[i - 1][2] > bb[hi_i][2]:
            hi_i = i - 1
        if m < 574 or i < 4:
            continue
        cmin_i = min(range(i), key=lambda k: cv[k])
        cmax_i = max(range(i), key=lambda k: cv[k])
        c = bb[i][4]
        v3_ok = True
        loose = bool(rule and rule.get("loose"))       # live scanner "watch" tier: only the flush-after-09:35 rule
        price_only = bool(rule and rule.get("price_only"))  # live scanner "early" tier: price only, CVD ignored
        if rule and not loose and not price_only:
            cum_v = sum(b[5] for b in bb[:i + 1])
            v3_ok = rule["vol"].get(i, 0) > 0 and cum_v >= 2 * rule["vol"][i]
        need = max(DROP, 1.5 * rule["range15"]) if rule and not loose and not price_only else DROP
        # long: flush down with CVD, then the turn
        L = bb[lo_i][3]
        big_l = not rule or loose or -cv[cmin_i] * L >= rule.get("min_cvd_usd", 0)
        big_h = not rule or loose or cv[cmax_i] * bb[hi_i][2] >= rule.get("min_cvd_usd", 0)
        if price_only:                                 # EARLY tier: adaptive, price only, no CVD conditions
            # "unit" = the median 1-minute candle (high - low) so far today, as a fraction of price: it grows on wild
            # days and shrinks on quiet ones, so every distance below is measured in this stock's own candles today.
            rng = sorted((b[2] - b[3]) / b[4] for b in bb[:i + 1])
            unit = rng[len(rng) // 2]
            base = (rule or {}).get("range15") or DROP  # the stock's usual first-15-minute range (last 20 sessions)
            need_e = max(EARLY_MOVE * base, EARLY_CANDLES * unit)
            o = bb[i][1]
            if want >= 0 and (op - L) / op >= need_e and i > lo_i and c - L >= EARLY_PULL * unit * L and c > o:
                sig = {"side": 1, "i": i, "entry": c, "stop": L * (1 - V.TICK), "flush_m": mins[lo_i]}
                break
            H = bb[hi_i][2]
            if want <= 0 and (H - op) / op >= need_e and i > hi_i and H - c >= EARLY_PULL * unit * H and c < o:
                sig = {"side": -1, "i": i, "entry": c, "stop": H * (1 + V.TICK), "flush_m": mins[hi_i]}
                break
            continue
        if want >= 0 and v3_ok and big_l and (not rule or mins[lo_i] >= 575) and (op - L) / op >= need and cv[cmin_i] < 0 and abs(mins[cmin_i] - mins[lo_i]) <= NEAR and i > lo_i \
                and i - lo_i > CONFIRM and i - cmin_i > CONFIRM:
            back = cv[i] - cv[cmin_i]
            if back >= CVD_BACK * -cv[cmin_i] and cv[i] > cv[i - 3] and c > max(b[2] for b in bb[i - 3:i]):
                sig = {"side": 1, "i": i, "entry": c, "stop": L * (1 - V.TICK), "flush_m": mins[lo_i]}
                break
        H = bb[hi_i][2]
        if want <= 0 and v3_ok and big_h and (not rule or mins[hi_i] >= 575) and (H - op) / op >= need and cv[cmax_i] > 0 and abs(mins[cmax_i] - mins[hi_i]) <= NEAR and i > hi_i \
                and i - hi_i > CONFIRM and i - cmax_i > CONFIRM:
            back = cv[cmax_i] - cv[i]
            if back >= CVD_BACK * cv[cmax_i] and cv[i] < cv[i - 3] and c < min(b[3] for b in bb[i - 3:i]):
                sig = {"side": -1, "i": i, "entry": c, "stop": H * (1 + V.TICK), "flush_m": mins[hi_i]}
                break
    out = {"static": static}
    if not sig:
        return {**out, "trade": None, "vwap": vwap, "sd": sd, "cvd": cv}

    # ---------------------------------------------------------------- exit
    side, e, st, i0 = sig["side"], sig["entry"], sig["stop"], sig["i"]
    touched: dict[str, int] = {}
    passed: set[str] = set()
    ex = None
    risk, be, st0 = abs(e - st), False, st
    for i in range(i0 + 1, n):
        m, o, h, l, c, v, vw = bb[i]
        if m >= EOD:
            ex = (i, o, "15:55 close")
            break
        if (l <= st) if side > 0 else (h >= st):
            ex = (i, (o if (o < st if side > 0 else o > st) else st),
                  "trailing stop" if be and st != e else "breakeven stop" if be else "stop")
            break
        if EXITS_V5:
            if not be and ((h >= e + risk) if side > 0 else (l <= e - risk)):
                be, st = True, e
            if m - mins[i0] >= 5 and i >= 10:
                w = cv[i - 10:i]
                if (cv[i] < min(w)) if side > 0 else (cv[i] > max(w)):
                    ex = (i, c, "CVD turned against")
                    break
            if be and (m - 570) % 5 == 4:
                k = (m - 570) // 5
                cur = [b for b in bb[:i + 1] if (b[0] - 570) // 5 == k]
                if cur:
                    st = max(st, min(b[3] for b in cur)) if side > 0 else min(st, max(b[2] for b in cur))
            continue
        for name, lv in levels(i).items():
            if name in passed or (side > 0 and lv <= e * (1 + 0.001)) or (side < 0 and lv >= e * (1 - 0.001)):
                continue
            reach = h >= lv * (1 - TOL) if side > 0 else l <= lv * (1 + TOL)
            if reach and name not in touched:
                touched[name] = i
            if name in touched:
                if i - touched[name] > 3:
                    passed.add(name)                       # it went through: no longer a level for this trade
                    continue
                back = c < lv * (1 - TOL) if side > 0 else c > lv * (1 + TOL)
                cvd_turn = cv[i] < cv[i - 3] if side > 0 else cv[i] > cv[i - 3]
                if back and cvd_turn:
                    ex = (i, c, f"rejected at {name}")
                    break
        if ex:
            break
        if (m - 570) % 5 == 4 and m - mins[i0] >= 9:          # a 5-minute candle just finished
            k = (m - 570) // 5
            cur = [b for b in bb if (b[0] - 570) // 5 == k]
            prv = [b for b in bb if (b[0] - 570) // 5 == k - 1]
            if cur and prv:
                if side > 0 and cur[-1][4] < min(b[3] for b in prv):
                    ex = (i, c, "price stopped rising")
                    break
                if side < 0 and cur[-1][4] > max(b[2] for b in prv):
                    ex = (i, c, "price stopped falling")
                    break
    if not ex:
        ex = (n - 1, bb[-1][4], "close")
    xi, xp, why = ex
    pct = side * (xp / e - 1) * 100
    trade = {"side": side, "entry_m": mins[i0], "entry": e, "stop": st0, "flush_m": sig["flush_m"],
             "exit_m": mins[xi], "exit": xp, "why": why, "pct": round(pct, 3),
             "r": round(side * (xp - e) / risk, 2)}
    return {**out, "trade": trade, "vwap": vwap, "sd": sd, "cvd": cv}



# ---------------------------------------------------------------- EARLY tier: scored reversal (live scanner)
# No fixed % or minutes and no CVD condition. Everything is measured in today's typical 1-minute candle for the
# stock ("unit" = median candle high-low so far, as a fraction of price), so wild days and quiet days scale alike.
EARLY_FRESH = int(os.environ.get("EARLY_FRESH", "12"))      # the high/low must be at most this many minutes old
EARLY_MIN_SCORE = float(os.environ.get("EARLY_MIN_SCORE", "4"))


def early_score(bb: list[tuple], cvd_d: dict[int, float], rule: dict, side: int) -> dict | None:
    """Score the reversal on the LAST bar of bb. side -1 = a run up that is failing (short), +1 = a flush failing (long).
    Candidate: the session high (low) came 1..EARLY_FRESH minutes ago and the last candle closes against the move,
    at least 1 typical candle off the extreme. Score (each part ~1 = ordinary, more = more extreme):
      stretch  how far the extreme got from VWAP, in typical candles / 6
      speed    how far price travelled in the 10 minutes into the extreme, in typical candles / 6
      turn     how far price has already come back off the extreme, in typical candles / 2   (x0.5)
      absorb   1 if CVD is still pushing the old way while price turns (buyers absorbed at a top)  (x1)
      volume   volume so far vs usual for the time of day, capped at 3   (x0.5)"""
    n = len(bb)
    if n < 5:
        return None
    s = -side                                     # +1: the move was up (we look at the high)
    ext = [b[2] for b in bb] if s > 0 else [-b[3] for b in bb]
    e_i = max(range(n - 1), key=lambda k: ext[k])
    if not 1 <= n - 1 - e_i <= EARLY_FRESH or ext[n - 1] >= ext[e_i]:
        return None
    rng = sorted((b[2] - b[3]) / b[4] for b in bb)
    unit = max(rng[len(rng) // 2], 1e-4)
    X = abs(ext[e_i])
    o, c = bb[-1][1], bb[-1][4]
    back = s * (X - c) / (unit * X)
    if back < 1 or not (c < o if s > 0 else c > o):
        return None
    pv = vol = 0.0
    for b in bb[:e_i + 1]:
        pv += b[6] * b[5]
        vol += b[5]
    vw = pv / vol if vol else X
    stretch = s * (X - vw) / (unit * X) / 6
    w = bb[max(0, e_i - 10):e_i + 1]
    start = min(b[3] for b in w) if s > 0 else max(b[2] for b in w)
    speed = s * (X - start) / (unit * X) / 6
    if stretch <= 0 or speed <= 0:
        return None
    mins = [b[0] for b in bb]
    cv, cum = [], 0.0
    for m in mins:
        cum += cvd_d.get(m, 0.0)
        cv.append(cum)
    absorb = 1.0 if s * cv[e_i] > 0 and s * (cv[-1] - cv[e_i]) >= 0 else 0.0
    usual = (rule.get("vol") or {}).get(n - 1)
    rvol = min(3.0, sum(b[5] for b in bb) / usual) if usual else 1.0
    score = stretch + speed + 0.5 * back / 2 + absorb + 0.5 * rvol
    return {"side": side, "score": round(score, 2), "entry": c, "stop": X * (1 + V.TICK) if s > 0 else X * (1 - V.TICK),
            "extreme_m": mins[e_i], "stretch": round(stretch * 6, 1), "speed": round(speed * 6, 1),
            "back": round(back, 1), "absorb": bool(absorb), "rvol": round(rvol, 1)}

def _cvd(job):
    s, d = job
    return d, V.day_cvd(s, d, "16:00")


def main(sym: str, d0: str, d1: str) -> None:
    days = V.trading_days()
    win = [d for d in days if d0 <= d <= d1]
    prev_of = {d: days[days.index(d) - 1] for d in win}
    with ProcessPoolExecutor(max_workers=int(os.environ.get("PROCS", "11"))) as pool:
        cvds = dict(pool.map(_cvd, [(sym, d) for d in win]))
    out = []
    for d in win:
        bb = V.day_bars([sym], d).get(sym, [])
        prev = V.day_bars([sym], prev_of[d]).get(sym, [])
        if len(bb) < 60:
            continue
        r = run_day(bb, cvds[d], prev)
        t = r["trade"]
        last = min(len(bb), (bb.index(next(b for b in bb if b[0] == t["exit_m"])) + 25) if t else 120)
        last = max(last, 120)
        out.append({"d": d, "static": {k: round(v, 3) for k, v in r["static"].items()}, "trade": t,
                    "bars": [[b[0], b[1], b[2], b[3], b[4]] for b in bb[:last]],
                    "vwap": [round(x, 3) for x in r["vwap"][:last]], "sd": [round(x, 3) for x in r["sd"][:last]],
                    "cvd": [round(x) for x in r["cvd"][:last]]})
        print(f"  {d}: " + (f"{'LONG' if t['side'] > 0 else 'SHORT'} {t['entry_m'] // 60}:{t['entry_m'] % 60:02d} "
                            f"-> {t['exit_m'] // 60}:{t['exit_m'] % 60:02d} {t['pct']:+.2f}% ({t['why']})" if t
                            else "no setup"), flush=True)
    (V.OUT_DIR / f"flush_{sym}{'' if VERSION == 1 else f'_v{VERSION}'}{'' if d0 == '2026-10-28' else '_' + d0}.json").write_text(json.dumps(out, separators=(",", ":")))
    tr = [x["trade"] for x in out if x["trade"]]
    if tr:
        print(f"{len(tr)} trades, {sum(t['pct'] > 0 for t in tr)} winners, total {sum(t['pct'] for t in tr):+.2f}%")


if __name__ == "__main__":
    main(sys.argv[1], sys.argv[2], sys.argv[3])
