"""Scale-in reversal: find a bottom (top), enter small, add on confirmation, add the rest after a small dip.

Why (4 Dec 2026): Giacomo's SNDK long on 4 Dec. The stock trended above VWAP most of the morning; when it came back to
VWAP (~99.38) and the CVD candle turned green he bought a small piece, added when price confirmed (99.52), and added
the rest after a small pullback that held (100.44); out around 101.35. He wants rules like that, some strict, some
loose, tested on the AI stocks over the last 3 weeks before anything else.

Position (his plan): the account's buying power, $2,000 x 5 = $10,000.
  E1  the bottom: 25%  ($2,500)
  E2  confirmation: 50% of what is left ($3,750). Within 15 minutes of E1: a close above every high since E1's bar,
      CVD above its level at E1, and that minute's CVD delta positive.
  E3  after a small correction: the rest ($3,750). Within 30 minutes of E2: price pulls back at least 0.15% off its
      high since E2 (a red candle) without touching the stop, then a candle closes above the previous candle's high
      with positive delta. The stop moves to just under that correction low.
  If E2 / E3 never come, the trade stays smaller. Adds only up to 11:30 (the CVD window).
Stop  just under the bottom (0.05% below its low) for everything; risk from E1 0.1%-1.5% of price, else no trade.
Exits (both tested):  t05   all out when price is 0.5% above the average price (= +$50 on the full $10,000)
                      trail once +0.5% is reached, out when a candle closes below the previous candle's low (his
                            "let it run"), or back at the average price.
       Everything still open at 11:45 New York is closed. Stop first if one candle hits both (cautious).
Compared with "all-in": the full $10,000 at E1, same exits - does scaling in help?

The bottom (long; SHORT = the mirror, a top). Signal on a 1-minute close 09:35-11:29, entry at that close.
  v1 strict VWAP pullback (his SNDK trade): 75%+ of the session's closes above VWAP and VWAP higher than 15 min ago;
     a pullback of 0.5%+ off the 30-minute high whose low (in the last 5 candles) came within 0.2% of VWAP; CVD fell
     from the high to that low and the 3 minutes before were net selling; then a green CVD candle that closes above
     the previous candle's high, back within 0.1% of VWAP.
  v2 medium VWAP pullback: 60%+ of closes above VWAP (no slope); 0.4%+ pullback, low within 0.4% of VWAP; 3 minutes
     of net selling; then a green candle with a green CVD candle.
  v3 loose VWAP touch: no trend filter; 0.3%+ pullback whose low is within 0.6% of VWAP (either side); the minute
     before was net selling; then a green candle with a green CVD candle.
  v4 strict swing bottom (any location, no VWAP): the lowest low of the last 30 minutes, 0.8%+ under the 30-minute
     high, CVD fell into it, 3 minutes of net selling, then a green CVD candle closing above the previous high.
  v5 loose swing bottom: the lowest low of the last 15 minutes, 0.5%+ under the 15-minute high, the minute before
     was net selling, then a green candle with a green CVD candle.
  One trade at a time per stock, version and side (the next only after the last one closed), at most 3 a day.

Data   Alpaca SIP 1-minute bars + the bid/ask CVD cache (research/vwapcvd/cvd/); stock-days missing from the cache are
       rebuilt from trades + quotes and saved to the cache. No trading costs (his rule for now).
Period the last SESSIONS (default 15, about 3 weeks) sessions. That is a SMALL sample, one market regime, and the
       versions were written after seeing one winning trade: treat it as a first look, not proof.

    python engine/scale_in.py            # needs ALPACA_KEY_ID / ALPACA_SECRET_KEY
    python engine/scale_in.py --demo     # synthetic data, writes /tmp/scale_in-demo/
Output: research/scale_in/report.md, results.json, trades.json
"""
from __future__ import annotations

import argparse
import gzip
import json
import os
import sys
import time
from collections import defaultdict
from concurrent.futures import ThreadPoolExecutor
from datetime import datetime, timedelta
from pathlib import Path

sys.path.insert(0, str(Path(__file__).resolve().parent))
import ai_scalp as A  # noqa: E402
import vwap_cvd as V  # noqa: E402

ROOT = Path(__file__).resolve().parent.parent
OUT = ROOT / "research" / "scale_in"
BASKET = A.BASKET
SESSIONS = int(os.environ.get("SESSIONS", "15"))
BUYING = float(os.environ.get("ACCOUNT_USD", "2000")) * float(os.environ.get("LEVERAGE", "5"))   # $10,000
STEPS = (0.25, 0.375, 0.375)        # 25%, then 50% of the remaining 75%, then the rest
FIRST, LAST, ADD_LAST, HARD = 575, 689, 690, 705
E2_WITHIN, E3_WITHIN, CORR = 15, 30, 0.0015
TGT = 0.005
STOP_PAD, MIN_RISK, MAX_RISK = 0.0005, 0.001, 0.015
MAX_PER_DAY = 3

VERSIONS = {
    "v1": dict(name="strict VWAP pullback", vwap=True, above=0.75, slope=True, near=0.002, back=0.001, pb=0.005,
               look=30, pre=3, strict_turn=True, lowest=None),
    "v2": dict(name="medium VWAP pullback", vwap=True, above=0.60, slope=False, near=0.004, back=0.003, pb=0.004,
               look=30, pre=3, strict_turn=False, lowest=None),
    "v3": dict(name="loose VWAP touch", vwap=True, above=None, slope=False, near=0.006, back=None, pb=0.003,
               look=30, pre=1, strict_turn=False, lowest=None, both_sides=True),
    "v4": dict(name="strict swing bottom", vwap=False, pb=0.008, look=30, pre=3, strict_turn=True, lowest=30,
               cvd_fell=True),
    "v5": dict(name="loose swing bottom", vwap=False, pb=0.005, look=15, pre=1, strict_turn=False, lowest=15),
}
VERSIONS["v1"]["cvd_fell"] = VERSIONS["v2"]["cvd_fell"] = True


# ===================================================================== mirror: a short is a long on negated prices
def flip(bb, delta):
    return ([(m, -o, -l, -h, -c, v, -vw) for m, o, h, l, c, v, vw in bb],
            {m: -x for m, x in delta.items()})


def prep(bb, delta):
    vwap, cvd = A.series(bb, delta)
    D = [cvd[0]] + [cvd[i] - cvd[i - 1] for i in range(1, len(cvd))]
    M = [b[0] for b in bb]
    O, H, L, C = ([b[k] for b in bb] for k in (1, 2, 3, 4))
    return M, O, H, L, C, vwap, cvd, D


# ===================================================================== E1: the bottom
def is_bottom(x, i, p, why: list | None = None) -> tuple[int, float] | None:
    """Long form. Returns (bottom index, stop) if candle i is an E1 signal for version p. why: the failed rule."""
    def no(r):
        if why is not None:
            why.append(r)
        return None
    M, O, H, L, C, vwap, cvd, D = x
    if i < max(10, p["pre"] + 1):
        return no("too early")
    ref = abs(C[i])
    b = min(range(i - 4, i + 1), key=lambda k: L[k])            # the bottom: lowest low of the last 5 candles
    if p.get("lowest") and L[b] > min(L[max(0, i - p["lowest"] + 1):i + 1]):
        return no("not the lowest low")
    lo = max(0, b - p["look"])
    hk = max(range(lo, b + 1), key=lambda k: H[k])               # the high the pullback came from
    if (H[hk] - L[b]) / ref < p["pb"]:
        return no(f"pullback {(H[hk] - L[b]) / ref * 100:.2f}% < {p['pb'] * 100:.1f}%")
    if p.get("cvd_fell") and not cvd[b] < cvd[hk]:
        return no("CVD did not fall into the low")
    if sum(D[i - p["pre"]:i]) >= 0:                              # net selling into it
        return no("no net selling before")
    if not (D[i] > 0 and C[i] > O[i]):                           # the turn: green candle, green CVD candle
        return no("no green candle + green CVD")
    if p["strict_turn"] and not C[i] > H[i - 1]:
        return no("close not above previous high")
    if p["vwap"]:
        if p.get("both_sides"):
            if abs(L[b] - vwap[b]) / ref > p["near"]:
                return no(f"low {(L[b] - vwap[b]) / ref * 100:+.2f}% from VWAP")
        elif (L[b] - vwap[b]) / ref > p["near"]:                  # the low came down to VWAP
            return no(f"low {(L[b] - vwap[b]) / ref * 100:+.2f}% above VWAP")
        if p.get("back") is not None and (vwap[i] - C[i]) / ref > p["back"]:
            return no(f"close {(C[i] - vwap[i]) / ref * 100:+.2f}% from VWAP")
        if p.get("above") is not None and sum(C[k] > vwap[k] for k in range(i + 1)) / (i + 1) < p["above"]:
            return no(f"only {100 * sum(C[k] > vwap[k] for k in range(i + 1)) / (i + 1):.0f}% of closes above VWAP")
        if p.get("slope") and not (i >= 15 and vwap[i] > vwap[i - 15]):
            return no("VWAP not rising")
    stop = L[b] - STOP_PAD * ref
    risk = (C[i] - stop) / ref
    if not MIN_RISK <= risk <= MAX_RISK:
        return no(f"risk {risk * 100:.2f}% outside 0.1-1.5%")
    return b, stop


# ===================================================================== the trade: E1, E2, E3, exits
def manage(x, i, stop, exit_rule: str, scale: bool = True) -> dict:
    """Long form. Fills (price, $) and the exit. P&L is per fill: (exit - price) / |price| x $."""
    M, O, H, L, C, vwap, cvd, D = x
    n = len(M)
    fills = [(C[i], BUYING * (STEPS[0] if scale else 1.0), M[i] + 1)]
    phase, e2k, hh, corr, corr_low = (1 if scale else 3), None, None, False, None
    reached = False
    out, why, k_out = None, "time", None

    def avg():
        u = sum(f[1] for f in fills)
        return sum(f[0] * f[1] for f in fills) / u     # $-weighted average entry

    for k in range(i + 1, n):
        if M[k] >= HARD:
            out, why, k_out = O[k], "time", k
            break
        a = avg()
        ref = abs(a)
        # stop first (cautious): a gap through it fills at the open
        if L[k] <= stop:
            out, why, k_out = (O[k] if O[k] < stop else stop), "stop", k
            break
        if exit_rule == "t05":
            tgt = a + TGT * ref
            if H[k] >= tgt:
                out, why, k_out = (O[k] if O[k] > tgt else tgt), "target", k
                break
        else:                                          # trail
            if reached:
                if L[k] <= a:
                    out, why, k_out = (O[k] if O[k] < a else a), "breakeven", k
                    break
                if C[k] < L[k - 1]:
                    out, why, k_out = C[k], "trail", k
                    break
            elif H[k] >= a + TGT * ref:
                reached = True
        # adds, on the candle's close
        if phase == 1:
            if k - i > E2_WITHIN or M[k] >= ADD_LAST:
                phase = 9                              # no confirmation: stays at 25%
            elif C[k] > max(H[i:k]) and cvd[k] > cvd[i] and D[k] > 0:
                fills.append((C[k], BUYING * STEPS[1], M[k] + 1))
                phase, e2k, hh = 2, k, H[k]
        elif phase == 2:
            if k - e2k > E3_WITHIN or M[k] >= ADD_LAST:
                phase = 9
            elif not corr:
                hh = max(hh, H[k])
                if C[k] < O[k] and (hh - L[k]) / abs(hh) >= CORR:
                    corr, corr_low = True, L[k]
            else:
                corr_low = min(corr_low, L[k])
                if C[k] > H[k - 1] and D[k] > 0:
                    fills.append((C[k], BUYING * STEPS[2], M[k] + 1))
                    stop = max(stop, corr_low - STOP_PAD * abs(C[k]))
                    phase = 3
    if out is None:
        out, why, k_out = C[-1], "time", n - 1
    usd = sum((out - p) / abs(p) * u for p, u, _ in fills)
    return {"fills": [[abs(p), round(u), m] for p, u, m in fills], "exit": abs(out), "why": why,
            "out_at": M[k_out] + (0 if why == "time" else 1), "usd": round(usd, 2),
            "stake": round(sum(u for _, u, _ in fills)), "k_out": k_out}


def day_trades(s: str, d: str, bb, delta) -> list[dict]:
    """Every version, side, exit rule and sizing on one stock-day."""
    if not delta or len(bb) < 30 or bb[0][0] != 570:
        return []
    out = []
    for side in (1, -1):
        b2, d2 = (bb, delta) if side > 0 else flip(bb, delta)
        x = prep(b2, d2)
        M = x[0]
        for vk, p in VERSIONS.items():
            free_at, count = 0, 0
            for i in range(len(M)):
                if not FIRST <= M[i] <= LAST or i < free_at or count >= MAX_PER_DAY:
                    continue
                hit = is_bottom(x, i, p)
                if not hit:
                    continue
                bk, stop = hit
                res = {f"{'scale' if sc else 'allin'}_{ex}": manage(x, i, stop, ex, sc)
                       for sc in (True, False) for ex in ("t05", "trail")}
                free_at = res["scale_trail"]["k_out"] + 1
                count += 1
                for r in res.values():
                    r.pop("k_out")
                out.append({"s": s, "d": d, "v": vk, "side": "LONG" if side > 0 else "SHORT", "at": M[i] + 1,
                            "time": f"{(M[i] + 1) // 60:02d}:{(M[i] + 1) % 60:02d}", "entry": abs(x[4][i]),
                            "stop": round(abs(stop), 4), "bottom": abs(x[3][bk]), "res": res})
    return out


# ===================================================================== report
def st(rows, key):
    r = [t["res"][key] for t in rows]
    if not r:
        return {"n": 0}
    u = [x["usd"] for x in r]
    w, l_ = [v for v in u if v > 0], [v for v in u if v < 0]
    return {"n": len(r), "win": round(100 * len(w) / len(r), 1), "avg": round(sum(u) / len(r), 2),
            "total": round(sum(u), 0), "worst": round(min(u), 0), "best": round(max(u), 0),
            "pf": round(sum(w) / -sum(l_), 2) if l_ else None,
            "fills": round(sum(len(x["fills"]) for x in r) / len(r), 2),
            "stake": round(sum(x["stake"] for x in r) / len(r))}


def account_path(rows, key):
    """Whole account in one trade at a time: take signals in time order, skip any while a trade is open."""
    by_day = defaultdict(list)
    for t in rows:
        by_day[t["d"]].append(t)
    taken = []
    for d, ts in sorted(by_day.items()):
        busy = 0
        for t in sorted(ts, key=lambda t: (t["at"], t["s"])):
            if t["at"] < busy:
                continue
            taken.append(t)
            busy = t["res"][key]["out_at"]
    return taken


def build_report(trades, days):
    keys = ["scale_t05", "scale_trail", "allin_t05", "allin_trail"]
    kn = {"scale_t05": "scale-in, out at +0.5%", "scale_trail": "scale-in, let it run",
          "allin_t05": "all-in, out at +0.5%", "allin_trail": "all-in, let it run"}
    res = {}
    L_ = [f"# Scale-in reversal backtest - AI stocks, {days[0]} to {days[-1]} ({len(days)} sessions)", "",
          f"{len(BASKET)} AI stocks, entries 09:35-11:30 New York, everything closed by 11:45. Buying power "
          f"${BUYING:,.0f} ($2,000 x 5): 25% at the bottom, 50% of the rest on confirmation, the rest after a small "
          "dip. No trading costs. Rules: the top of engine/scale_in.py. Small sample (about 3 weeks): a first look.", "",
          "## Every signal (each stock on its own)", "",
          "| Version | Side | Exit | Trades | Win % | Avg $ | Total $ | Profit factor | Worst $ | Avg fills | Avg $ in |",
          "|---|---|---|---|---|---|---|---|---|---|---|"]
    for vk, p in VERSIONS.items():
        for side in ("LONG", "SHORT", "both"):
            rows = [t for t in trades if t["v"] == vk and (side == "both" or t["side"] == side)]
            for k in keys:
                x = st(rows, k)
                res[f"{vk}|{side}|{k}"] = x
                if x["n"]:
                    L_.append(f"| {vk} {p['name']} | {side} | {kn[k]} | {x['n']} | {x['win']} | {x['avg']} | "
                              f"{x['total']:,.0f} | {x['pf']} | {x['worst']} | {x['fills']} | {x['stake']:,} |")
    L_ += ["", "## One trade at a time (the whole account), first signal of the moment wins", "",
           "| Version | Exit | Trades | Win % | Avg $ | Total $ | Worst day $ | Best day $ | Green days |",
           "|---|---|---|---|---|---|---|---|---|"]
    acct = {}
    for vk, p in VERSIONS.items():
        for k in keys:
            tk = account_path([t for t in trades if t["v"] == vk], k)
            x = st(tk, k)
            if not x["n"]:
                continue
            per = defaultdict(float)
            for t in tk:
                per[t["d"]] += t["res"][k]["usd"]
            acct[f"{vk}|{k}"] = {**x, "days": {d: round(v, 2) for d, v in sorted(per.items())}}
            L_.append(f"| {vk} {p['name']} | {kn[k]} | {x['n']} | {x['win']} | {x['avg']} | {x['total']:,.0f} | "
                      f"{min(per.values()):,.0f} | {max(per.values()):,.0f} | {sum(v > 0 for v in per.values())}/"
                      f"{len(per)} |")
    # how often the adds came, and what each step did
    L_ += ["", "## How far the scale-in got (scale-in, let it run)", "",
           "| Version | Only E1 (25%) | E1+E2 (62.5%) | All three (100%) | Avg $ when all three filled | "
           "Avg $ when only E1 |", "|---|---|---|---|---|---|"]
    for vk, p in VERSIONS.items():
        rows = [t for t in trades if t["v"] == vk]
        if not rows:
            continue
        g = defaultdict(list)
        for t in rows:
            g[len(t["res"]["scale_trail"]["fills"])].append(t["res"]["scale_trail"]["usd"])
        f = lambda n_: f"{len(g[n_])} ({100 * len(g[n_]) / len(rows):.0f}%)"                       # noqa: E731
        a3 = f"{sum(g[3]) / len(g[3]):+.2f}" if g[3] else "-"
        a1 = f"{sum(g[1]) / len(g[1]):+.2f}" if g[1] else "-"
        L_.append(f"| {vk} {p['name']} | {f(1)} | {f(2)} | {f(3)} | {a3} | {a1} |")
    # what each entry earned on its own ($ per $1,000 put in, scale-in, let it run)
    L_ += ["", "## What each entry earned on its own (scale-in, let it run; $ per $1,000 in that entry)", "",
           "| Version | E1 bottom: n / $ per $1k | E2 confirmation: n / $ per $1k | E3 after the dip: n / $ per $1k |",
           "|---|---|---|---|"]
    legs = {}
    for vk, p in VERSIONS.items():
        g = defaultdict(list)
        for t in trades:
            if t["v"] != vk:
                continue
            r = t["res"]["scale_trail"]
            sd = 1 if t["side"] == "LONG" else -1
            for j, (p_, u, _) in enumerate(r["fills"]):
                g[j].append(sd * (r["exit"] - p_) / p_ * 1000)
        legs[vk] = {f"E{j + 1}": [len(v), round(sum(v) / len(v), 2)] for j, v in sorted(g.items()) if v}
        L_.append(f"| {vk} {p['name']} | " + " | ".join(
            f"{len(g[j])} / {sum(g[j]) / len(g[j]):+.2f}" if g[j] else "-" for j in range(3)) + " |")
    # per stock and his reference trade
    L_ += ["", "## Per stock (v2 medium, scale-in, let it run, both sides)", "",
           "| Stock | Trades | Win % | Total $ |", "|---|---|---|---|"]
    per = defaultdict(list)
    for t in trades:
        if t["v"] == "v2":
            per[t["s"]].append(t)
    for s, rows in sorted(per.items(), key=lambda kv: -st(kv[1], "scale_trail")["total"]):
        x = st(rows, "scale_trail")
        L_.append(f"| {s} | {x['n']} | {x['win']} | {x['total']:,.0f} |")
    ref = [t for t in trades if t["s"] == "SNDK" and t["d"] == "2026-12-04"]
    L_ += ["", "## His reference trade: SNDK 4 Dec 2026 (bought 99.38 / 99.52 / 100.44, out about 101.35)", ""]
    if ref:
        L_ += ["| Version | Side | Signal | Entry | Stop | Fills (price / $ / time) | Exit (let it run) | $ |",
               "|---|---|---|---|---|---|---|---|"]
        for t in ref:
            r = t["res"]["scale_trail"]
            fl = "; ".join(f"{p_:.2f} / {u:,} / {m // 60:02d}:{m % 60:02d}" for p_, u, m in r["fills"])
            L_.append(f"| {t['v']} | {t['side']} | {t['time']} | {t['entry']:.2f} | {t['stop']:.2f} | {fl} | "
                      f"{r['exit']:.2f} {r['why']} {r['out_at'] // 60:02d}:{r['out_at'] % 60:02d} | {r['usd']:+.2f} |")
    else:
        L_.append("No version fired on SNDK that day (or the day was not in the data).")
    L_ += ["", "Avg fills = how many of the 3 entries filled on average; Avg $ in = average dollars put in. Profit "
           "factor = money won / money lost. A gap through the stop fills at the open, so a few losses are bigger "
           "than the stop. Every trade, with its fills, in trades.json."]
    return {"sessions": [days[0], days[-1]], "n_sessions": len(days), "cells": res, "account": acct, "legs": legs,
            "versions": {k: v["name"] for k, v in VERSIONS.items()}}, "\n".join(L_) + "\n"


# ===================================================================== data
def load_data(days):
    cache = V.load_cache()
    need = [(s, d) for d in days for s in BASKET if f"{s}|{d}" not in cache
            or min(cache[f"{s}|{d}"], default=999) >= 690]
    print(f"{len(days)} sessions {days[0]}..{days[-1]}; CVD to rebuild for {len(need)} stock-days", flush=True)
    new = {}
    if need:
        t0 = time.time()

        def one(job):
            s, d = job
            try:
                return f"{s}|{d}", V.day_cvd(s, d)
            except Exception as e:                                   # noqa: BLE001
                print(f"  {s} {d}: no CVD ({str(e)[:120]})", flush=True)
                return f"{s}|{d}", None
        with ThreadPoolExecutor(max_workers=8) as ex:
            for j, (k, dl) in enumerate(ex.map(one, need)):
                if dl is not None:
                    new[k] = dl
                    cache[k] = dl
                if j % 20 == 19:
                    print(f"  CVD {j + 1}/{len(need)} ({time.time() - t0:.0f}s)", flush=True)
        if new:
            f = V.CACHE_DIR / f"scalein-{days[-1]}.json.gz"
            f.write_bytes(gzip.compress(json.dumps({k: {str(m): round(v) for m, v in dl.items()}
                                                    for k, dl in new.items()}, separators=(",", ":")).encode()))
            print(f"  saved {len(new)} stock-days to {f.relative_to(ROOT)}", flush=True)
    bars = {}
    for d in days:
        bars[d] = V.day_bars(BASKET, d)
    return bars, cache


def main() -> None:
    ap = argparse.ArgumentParser()
    ap.add_argument("--demo", action="store_true")
    a = ap.parse_args()
    if a.demo:
        days = [(datetime(2026, 6, 1) + timedelta(days=k)).date().isoformat() for k in range(21)]
        days = [d for d in days if datetime.fromisoformat(d).weekday() < 5]
        bars = {d: A.demo_bars(BASKET, d) for d in days}
        cache = {f"{s}|{d}": A.demo_cvd(bars[d][s]) for d in days for s in BASKET}
        out = Path("/tmp/scale_in-demo")
    else:
        now_ny = datetime.now(V.NY)
        days = V.trading_days()
        if days and days[-1] == now_ny.date().isoformat() and now_ny.hour * 60 + now_ny.minute < 12 * 60 + 5:
            days = days[:-1]                       # today's morning is not over yet
        days = days[-SESSIONS:]
        bars, cache = load_data(days)
        out = OUT
    diag = os.environ.get("DIAG", "")            # e.g. SNDK,2026-12-04,10:44,10:56: why each version did / didn't fire
    if diag:
        ds, dd, a_, b_ = diag.split(",")
        bb = bars[dd].get(ds, [])
        dl = {int(m): v for m, v in (cache.get(f"{ds}|{dd}") or {}).items()}
        x = prep(bb, dl)
        lines = [f"## Why each version did or didn't fire: {ds} {dd} {a_}-{b_} (LONG)", "",
                 "| Candle | Close | VWAP | CVD delta | " + " | ".join(VERSIONS) + " |", "|---|---|---|---|" + "---|" * len(VERSIONS)]
        for i, m in enumerate(x[0]):
            if not (int(a_[:2]) * 60 + int(a_[3:])) <= m <= (int(b_[:2]) * 60 + int(b_[3:])):
                continue
            cells = []
            for vk, p in VERSIONS.items():
                w: list = []
                cells.append("FIRES" if is_bottom(x, i, p, w) else w[0])
            lines.append(f"| {m // 60:02d}:{m % 60:02d} | {x[4][i]:.2f} | {x[5][i]:.2f} | {x[7][i]:+,.0f} | " + " | ".join(cells) + " |")
        diag_md = "\n".join(lines) + "\n"
        print(diag_md, flush=True)
    trades = []
    for d in days:
        for s in BASKET:
            dl = cache.get(f"{s}|{d}")
            trades += day_trades(s, d, bars[d].get(s, []), {int(m): v for m, v in dl.items()} if dl else None)
    print(f"{len(trades)} signals over all versions and sides", flush=True)
    js, md = build_report(trades, days)
    out.mkdir(parents=True, exist_ok=True)
    (out / "results.json").write_text(json.dumps(js, indent=1))
    (out / "report.md").write_text(md + ("\n" + diag_md if diag else ""))
    (out / "trades.json").write_text(json.dumps(trades, separators=(",", ":")))
    print(md)


if __name__ == "__main__":
    main()
