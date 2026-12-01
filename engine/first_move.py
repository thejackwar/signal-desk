"""First Move: get in as fast as possible after the open and follow the first big move.

Why (1 Dec 2026): Giacomo's idea - at 09:30 New York, jump on the first big move of the day in its direction.
This file tests that on the S&P 100 from 2021 before anything goes live. Intraday only (out by 15:55).

What "the first big move" means here (several definitions, all tested, one trade per stock, day and variant):
  bar1      fastest possible: the direction of the first 1-minute candle (09:30-09:31). Entry at its close.
  move30    the first minute, 09:30-10:00, whose high (low) is at least +0.30% (-0.30%) from the 09:30 open.
  move50    same, 0.50%            move75   same, 0.75%            move100  same, 1.00%
  rel25     same, but "big" is measured against the stock itself: 25% of its average daily range
            (high-low as % of open) over the previous 20 sessions. A calm stock needs less, a wild one more.
  Direction = the side the move went (up -> LONG, down -> SHORT: mirrored rules). Entry = the CLOSE of the
  minute that made the move (what you can realistically get after seeing it). A minute that hits both sides
  is skipped (no way to know which came first).
Exits (Giacomo's rule): $2,000 x 5 leverage = $10,000 a trade.
  usd        +$50 at any moment = win, -$100 = loss, else out at 15:55. Stop first if a minute hits both;
             a gap through a level fills at the minute's open.
  usd_t75 / usd_t100   same stop, bigger target (+$75 / +$100)
  run_mr50 / run_mr25  "let it run": at +$50, hold if 3 of the last 5 candles went your way and a level
             (prev-day value area / POC / high / low, today's extremes, fib extensions) is still 0.25%+ ahead;
             then out at the level, at a +$50 / +$25 floor, or when a candle closes past the previous one.
             Same code as engine/ai_scalp.py (without the CVD check: no CVD cache before 2025).
  ride       follow the move all day: -$100 stop, no target, out at 15:55.
Costs  none (Giacomo's setting). Report also shows the break-even round-trip cost in basis points.
Real-life view  the whole S&P 100 fires dozens of signals a day but the account takes two at a time, so the
  report also shows "first 2 a day": only the two earliest signals of each day (ties: the bigger move).
Split  first 2/3 of the sessions = in-sample, last 1/3 = out-of-sample.
Bias   today's S&P 100 members only (survivorship); 1-minute SIP bars; entry at a candle close, no slippage.

    python engine/first_move.py            # needs ALPACA_KEY_ID / ALPACA_SECRET_KEY
    python engine/first_move.py --demo     # synthetic data, writes /tmp/first_move-demo/
Output: research/first_move/backtest.json, report.md, trades.json.gz
"""
from __future__ import annotations

import argparse
import gzip
import json
import math
import os
import sys
import time
from collections import defaultdict, deque
from concurrent.futures import ThreadPoolExecutor
from datetime import datetime, timedelta
from pathlib import Path

sys.path.insert(0, str(Path(__file__).resolve().parent))
import vwap_cvd as V  # noqa: E402  (bars, trading days)
import ai_scalp as A  # noqa: E402  (dollar rule, let-it-run, levels)

ROOT = Path(__file__).resolve().parent.parent
OUT = ROOT / "research" / "first_move"
FROM = os.environ.get("WINDOW_FROM", "2021-02-01")      # 20 warm-up sessions from 2021-01-04
WARM = 20
OPEN, LAST_SIG = 570, 599                                # signal minutes 09:30..09:59
VARIANTS = {"bar1": None, "move30": 0.003, "move50": 0.005, "move75": 0.0075, "move100": 0.01, "rel25": "rel"}
REL_SHARE = 0.25
EXITS = ["usd", "usd_t75", "usd_t100", "run_mr50", "run_mr25", "ride"]
SIZE, WIN_USD, STOP_USD = A.SIZE, A.WIN_USD, A.STOP_USD


# ===================================================================== signals
def signals(bb, avg_range):
    """bb = [(m, o, h, l, c, v, vw)] from 09:30. One signal per variant (or none)."""
    if not bb or bb[0][0] != OPEN:
        return []
    op = bb[0][1]
    out = []
    first = bb[0]
    if first[4] != first[1]:
        out.append({"variant": "bar1", "side": 1 if first[4] > first[1] else -1, "at": first[0] + 1,
                    "entry": first[4], "move": abs(first[4] / op - 1), "sig_m": first[0]})
    for name, th in VARIANTS.items():
        if th is None:
            continue
        if th == "rel":
            if not avg_range:
                continue
            th = REL_SHARE * avg_range
        for m, o, h, l, c, v, vw in bb:
            if m > LAST_SIG:
                break
            up, dn = h >= op * (1 + th), l <= op * (1 - th)
            if up and dn:
                break                                    # both sides in one minute: unknown order, skip
            if up or dn:
                out.append({"variant": name, "side": 1 if up else -1, "at": m + 1, "entry": c,
                            "move": abs(c / op - 1), "sig_m": m, "th": round(th * 100, 3)})
                break
    return out


def run_exits(sig, bb, prev):
    res = {}
    r = A.simulate_usd(sig, bb)
    if r:
        res["usd"] = r
    for k, w in (("usd_t75", 75.0), ("usd_t100", 100.0)):
        r = A.simulate_usd(sig, bb, win_usd=w)
        if r:
            res[k] = r
    lv = A.levels_for(sig, bb, prev)
    for k in ("run_mr50", "run_mr25"):
        r = A.simulate_run(sig, bb, None, lv, k)
        if r:
            res[k] = r
    r = A.simulate_usd(sig, bb, win_usd=1e12)
    if r:
        r["why"] = "stop" if r["why"] == "stop" else "close"
        res["ride"] = r
    return res


# ===================================================================== stats
def ust(rows):
    if not rows:
        return {"n": 0}
    usd = [r["usd"] for r in rows]
    w = [u for u in usd if u > 0]
    lo = [-u for u in usd if u <= 0]
    mean = sum(usd) / len(usd)
    sd = math.sqrt(sum((u - mean) ** 2 for u in usd) / max(1, len(usd) - 1))
    years = defaultdict(list)
    for r in rows:
        years[r["d"][:4]].append(r["usd"])
    return {"n": len(rows), "win": round(100 * len(w) / len(usd), 1), "avg": round(mean, 2),
            "total": round(sum(usd), 0), "pf": round(sum(w) / sum(lo), 2) if sum(lo) else None,
            "t": round(mean / (sd / math.sqrt(len(usd))), 2) if sd else None,
            "be_bps": round(mean / SIZE * 1e4, 2),
            "by_year": {y: {"n": len(v), "avg": round(sum(v) / len(v), 2), "total": round(sum(v), 0)}
                        for y, v in sorted(years.items())}}


def pick(rows, ex):
    return [dict(d=t["d"], usd=t["res"][ex]["usd"]) for t in rows if ex in t["res"]]


def first2(trades):
    """Per day and variant: the two earliest signals (ties: bigger move)."""
    by = defaultdict(list)
    for t in trades:
        by[(t["d"], t["variant"])].append(t)
    out = []
    for rows in by.values():
        rows.sort(key=lambda t: (t["at"], -t["move"]))
        out += rows[:2]
    return out


def build_report(trades, days, split, title):
    IS = [t for t in trades if t["d"] < split]
    OS = [t for t in trades if t["d"] >= split]
    f2 = first2(trades)
    grid = {}
    for pool_name, pool in (("all", trades), ("first2", f2)):
        for v in VARIANTS:
            for side in ("both", "long", "short"):
                sel = [t for t in pool if t["variant"] == v and (side == "both" or t["side"] == (1 if side == "long" else -1))]
                for ex in EXITS:
                    grid[f"{pool_name}|{v}|{side}|{ex}"] = {
                        "all": ust(pick(sel, ex)),
                        "is": ust(pick([t for t in sel if t["d"] < split], ex)),
                        "oos": ust(pick([t for t in sel if t["d"] >= split], ex))}
    need = 100 * STOP_USD / (WIN_USD + STOP_USD)
    L = [f"# First Move - follow the first big move after the open ({title})", "",
         f"**Rule:** ${A.ACCOUNT:,.0f} x {A.LEVERAGE:g} = ${SIZE:,.0f} a trade. Win at +${WIN_USD:g} "
         f"({100 * WIN_USD / SIZE:.2f}%), loss at -${STOP_USD:g} ({100 * STOP_USD / SIZE:.2f}%), else out at 15:55. "
         f"No costs. Break-even win rate with +$50/-$100: **{need:.1f}%**.", "",
         f"S&P 100, sessions {days[0]} to {days[-1]} ({len(days)}). In-sample before {split}, out-of-sample after.", "",
         "Avg $ = average result per trade. BE bps = the round-trip cost (fees + spread + slippage, in 0.01%) that "
         "would wipe out the average trade - a liquid large cap costs roughly 2-5 bps all in.", ""]
    for pool_name, label in (("all", "Every signal (all S&P 100 stocks)"),
                             ("first2", "Realistic: only the first 2 signals of each day")):
        L += [f"## {label} - your +$50 / -$100 rule", "",
              "| Variant | Side | Trades | Win % | Avg $ | Total $ | PF | t | BE bps | IS avg $ | OOS avg $ |",
              "|---|---|---|---|---|---|---|---|---|---|---|"]
        for v in VARIANTS:
            for side in ("both", "long", "short"):
                g = grid[f"{pool_name}|{v}|{side}|usd"]
                a = g["all"]
                if not a["n"]:
                    continue
                L.append(f"| {v} | {side} | {a['n']} | {a['win']} | {a['avg']} | {a['total']:,.0f} | {a['pf']} | "
                         f"{a['t']} | {a['be_bps']} | {g['is'].get('avg', '-')} | {g['oos'].get('avg', '-')} |")
        L += ["", f"### {label} - other exits (both sides)", "",
              "| Variant | " + " | ".join(f"{e} avg $ (win %)" for e in EXITS) + " |",
              "|---|" + "---|" * len(EXITS)]
        for v in VARIANTS:
            cells = []
            for e in EXITS:
                a = grid[f"{pool_name}|{v}|both|{e}"]["all"]
                cells.append(f"{a['avg']} ({a['win']}%)" if a["n"] else "-")
            L.append(f"| {v} | " + " | ".join(cells) + " |")
        L.append("")
    L += ["## By year (every signal, +$50/-$100, both sides, avg $ per trade)", "",
          "| Variant | " + " | ".join(sorted({d[:4] for d in days})) + " |",
          "|---|" + "---|" * len({d[:4] for d in days})]
    for v in VARIANTS:
        by = grid[f"all|{v}|both|usd"]["all"].get("by_year", {})
        L.append(f"| {v} | " + " | ".join(str(by.get(y, {}).get("avg", "-")) for y in sorted({d[:4] for d in days}))
                 + " |")
    L.append("")
    return {"title": title, "split": split, "days": len(days), "size": SIZE, "win_usd": WIN_USD,
            "stop_usd": STOP_USD, "grid": grid}, "\n".join(L)


# ===================================================================== main
def main() -> None:
    ap = argparse.ArgumentParser()
    ap.add_argument("--demo", action="store_true")
    a = ap.parse_args()
    t0 = time.time()
    if a.demo:
        days = [(datetime(2026, 1, 1) + timedelta(days=k)).date().isoformat() for k in range(0, 160)]
        days = [d for d in days if datetime.fromisoformat(d).weekday() < 5]
        win, out_dir, syms = days[WARM], Path("/tmp/first_move-demo"), V.load_sp100()[:30]
    else:
        days, win, out_dir, syms = V.trading_days(), FROM, OUT, V.load_sp100()
    i0 = next((i for i, d in enumerate(days) if d >= win), len(days))
    days = days[max(0, i0 - WARM):]
    print(f"First Move: {len(syms)} stocks, window {win}..{days[-1]}", flush=True)
    rng_hist = defaultdict(lambda: deque(maxlen=20))
    prev_bars, trades, live_days = {}, [], []
    for d in days:
        try:
            if a.demo:
                bars = A.demo_bars(syms, d)
            else:
                with ThreadPoolExecutor(max_workers=4) as ex:
                    parts = ex.map(lambda j: V.day_bars(syms[j:j + 50], d), range(0, len(syms), 50))
                bars = {k: v for part in parts for k, v in part.items()}
        except Exception as e:                                   # noqa: BLE001
            print(f"  {d}: skipped ({e})", flush=True)
            continue
        live = d >= win
        n0 = len(trades)
        for s, bb in bars.items():
            if len(bb) < 60 or bb[0][0] != OPEN:
                continue
            h = rng_hist[s]
            avg_range = sum(h) / len(h) if len(h) >= 10 else None
            if live:
                for sig in signals(bb, avg_range):
                    res = run_exits(sig, bb, prev_bars.get(s))
                    if res:
                        trades.append({"s": s, "d": d, "variant": sig["variant"], "side": sig["side"],
                                       "at": sig["at"], "entry": round(sig["entry"], 4),
                                       "move": round(sig["move"] * 100, 3), "th": sig.get("th"), "res": res})
            hi, lo = max(b[2] for b in bb), min(b[3] for b in bb)
            h.append((hi - lo) / bb[0][1])
            prev_bars[s] = bb
        if live:
            live_days.append(d)
            print(f"  {d}: +{len(trades) - n0} signals, {len(trades)} total ({time.time() - t0:.0f}s)", flush=True)
    split = live_days[len(live_days) * 2 // 3] if len(live_days) >= 3 else live_days[-1]
    js, md = build_report(trades, live_days, split, "demo, synthetic data" if a.demo else
                          f"{live_days[0]} to {live_days[-1]}")
    out_dir.mkdir(parents=True, exist_ok=True)
    (out_dir / "backtest.json").write_text(json.dumps(js, separators=(",", ":")))
    (out_dir / "report.md").write_text(md)
    (out_dir / "trades.json.gz").write_bytes(gzip.compress(json.dumps(trades, separators=(",", ":")).encode()))
    print(md)
    print(f"Wrote {out_dir} in {time.time() - t0:.0f}s", flush=True)


if __name__ == "__main__":
    main()
