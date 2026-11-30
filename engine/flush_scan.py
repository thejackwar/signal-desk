"""The opening flush + CVD turn (engine/flush_turn.py, v2 rules, unchanged) scanned over every S&P 500 stock.

This is what a live scanner would have found each morning between 09:35 and 10:00.
1) Entries use 1-minute bars and the CVD cache (09:30-11:30, research/vwapcvd/cvd/).
2) Trades still open at 11:30 get their CVD for 11:30-16:00 fetched and are re-run, so the level exits work
   all day exactly as in the one-stock test.
No costs, never overnight.

    python engine/flush_scan.py 2026-10-28 2026-11-27      # needs ALPACA_KEY_ID / ALPACA_SECRET_KEY
Output: research/vwapcvd/flush_scan/report.md, trades.json (not the website).
"""
from __future__ import annotations

import json
import os
import statistics
import sys
import time
from collections import defaultdict, deque
from concurrent.futures import ProcessPoolExecutor
from pathlib import Path

sys.path.insert(0, str(Path(__file__).resolve().parent))
import flush_turn as F  # noqa: E402
import vwap_cvd as V  # noqa: E402

OUT = V.OUT_DIR / ("flush_scan" if os.environ.get("V3") != "1" else
                   "flush_scan_v4" if float(os.environ.get("MIN_CVD_USD", "0")) > 0 else
                   "flush_scan_v5" if os.environ.get("EXITS") == "v5" else "flush_scan_v3")


def _pm(job):
    s, d = job
    try:
        return s, d, V.day_cvd(s, d, "16:00", "11:30")
    except Exception as e:                       # noqa: BLE001
        print(f"  {s} {d}: afternoon CVD failed ({e})", flush=True)
        return s, d, None


def main(d0: str, d1: str) -> None:
    t0 = time.time()
    syms = sorted(set(V.load_list("sp500")) | set(V.load_list("sp100")))
    sp100 = set(V.load_list("sp100"))
    cache = V.load_cache()
    days = V.trading_days()
    win = [d for d in days if d0 <= d <= d1]
    V3 = os.environ.get("V3") == "1"
    i0 = days.index(win[0])
    run = days[max(0, i0 - (21 if V3 else 1)):i0] + win
    hist: dict[str, deque] = defaultdict(lambda: deque(maxlen=20))     # per stock: (range15, cumulative volume list)
    prev_bars: dict[str, list] = {}
    trades, pending = [], []
    for d in run:
        bars = {}
        for j in range(0, len(syms), 100):
            bars.update(V.day_bars(syms[j:j + 100], d))
        rules_today = {}
        if d in win:
            n0 = len(trades)
            for s in syms:
                bb, cv = bars.get(s), cache.get(f"{s}|{d}")
                if not bb or cv is None or len(bb) < 60 or bb[0][0] != 570:
                    continue
                rule = None
                if V3:
                    h = hist[s]
                    if len(h) < 10:
                        continue
                    rule = {"range15": sum(x[0] for x in h) / len(h),
                            "vol": {k: sum(x[1][k] for x in h if len(x[1]) > k) / len(h) for k in range(31)},
                            "min_cvd_usd": float(os.environ.get("MIN_CVD_USD", "0"))}
                rules_today[s] = rule
                r = F.run_day(bb, cv, prev_bars.get(s, []), rule)
                t = r["trade"]
                if not t:
                    continue
                op = bb[0][1]
                row = {"s": s, "d": d, "sp100": s in sp100, **t,
                       "flush_pct": round(abs((t["stop"] / op) - 1) * 100, 2),
                       "risk_pct": round(abs(t["entry"] / t["stop"] - 1) * 100, 2)}
                trades.append(row)
                row["rvol"] = round(sum(b[5] for b in bb if b[0] <= t["entry_m"]) / rule["vol"][
                    next(i for i, b in enumerate(bb) if b[0] == t["entry_m"])], 2) if rule else None
                if t["exit_m"] > 690 and t["why"] != "stop":
                    pending.append((len(trades) - 1, s, d))
            print(f"  {d}: {len(trades) - n0} setups ({time.time() - t0:.0f}s)", flush=True)
            # keep the day's bars for the afternoon re-run of trades still open at 11:30
            for idx, s, dd in pending:
                if dd == d:
                    trades[idx]["_bb"] = bars[s]
                    trades[idx]["_prev"] = prev_bars.get(s, [])
                    trades[idx]["_rule"] = rules_today.get(s)
        if V3:
            for s, bb in bars.items():
                if len(bb) >= 31 and bb[0][0] == 570:
                    f15 = [b for b in bb if b[0] < 585]
                    cum, cl = 0.0, []
                    for b in bb[:31]:
                        cum += b[5]
                        cl.append(cum)
                    hist[s].append(((max(b[2] for b in f15) - min(b[3] for b in f15)) / bb[0][1], cl))
        prev_bars = bars

    print(f"{len(pending)} trades still open at 11:30 - fetching their afternoon CVD", flush=True)
    with ProcessPoolExecutor(max_workers=int(os.environ.get("PROCS", "16"))) as pool:
        for s, d, pm in pool.map(_pm, [(s, d) for _, s, d in pending]):
            idx = next(i for i, ss, dd in pending if ss == s and dd == d)
            row = trades[idx]
            if pm is None:
                row["note"] = "afternoon CVD missing - level exits after 11:30 not checked"
                continue
            cv = dict(cache[f"{s}|{d}"])
            cv.update({m: v for m, v in pm.items() if m >= 690})      # cache has 09:30-11:29, this 11:30 on
            t = F.run_day(row["_bb"], cv, row["_prev"], row.get("_rule"))["trade"]
            row.update(t)
    for row in trades:
        row.pop("_bb", None)
        row.pop("_prev", None)
        row.pop("_rule", None)

    # ------------------------------------------------------------ report
    def summ(rows):
        if not rows:
            return None
        p = [r["pct"] for r in rows]
        by = defaultdict(list)
        for r in rows:
            by[r["d"]].append(r["pct"])
        dm = {d: sum(v) / len(v) for d, v in by.items()}
        sd = statistics.pstdev(p) if len(p) > 1 else 0
        return {"n": len(p), "per_day": round(len(p) / len(win), 1), "win": round(100 * sum(x > 0 for x in p) / len(p), 1),
                "avg": round(sum(p) / len(p), 3), "t": round(sum(p) / len(p) / (sd / len(p) ** 0.5), 2) if sd else 0,
                "day_total": round(sum(dm.values()), 2), "up_days": sum(v > 0 for v in dm.values()), "days": len(dm),
                "avg_win": round(statistics.mean([x for x in p if x > 0]), 2) if any(x > 0 for x in p) else 0,
                "avg_loss": round(statistics.mean([x for x in p if x <= 0]), 2) if any(x <= 0 for x in p) else 0}

    def first_n(rows, n):
        by = defaultdict(list)
        for r in rows:
            by[r["d"]].append(r)
        return [r for d in by for r in sorted(by[d], key=lambda r: r["entry_m"])[:n]]

    groups = {"all setups": trades, "longs": [r for r in trades if r["side"] > 0],
              "shorts": [r for r in trades if r["side"] < 0], "S&P 100 only": [r for r in trades if r["sp100"]],
              **({"top 3 a day by relative volume": [r for d in {x["d"] for x in trades} for r in sorted(
                  [x for x in trades if x["d"] == d], key=lambda x: -(x.get("rvol") or 0))[:3]]} if V3 else
                 {"first 5 a day (by entry time)": first_n(trades, 5), "first 3 a day": first_n(trades, 3)}),
              **{f"month {m}": [r for r in trades if r["d"][:7] == m] for m in sorted({r["d"][:7] for r in trades})},
              "flush >= 1%": [r for r in trades if r["flush_pct"] >= 1.0],
              "risk <= 1%": [r for r in trades if r["risk_pct"] <= 1.0]}
    lines = [f"# Opening flush + CVD turn ({'v3: real flush + unusual volume' if V3 else 'v2'}"
             f"{', CVD behind the flush >= $' + format(float(os.environ.get('MIN_CVD_USD', '0')) / 1e6, 'g') + 'M' if float(os.environ.get('MIN_CVD_USD', '0')) else ''}) - S&P 500 scan", "",
             f"{win[0]} to {win[-1]}, {len(win)} sessions. Rules unchanged from the MU test. No costs. "
             "Day total = one equal position per day (the day's trades averaged).", "",
             "| Group | Trades | Per day | Win % | Avg % | Avg win | Avg loss | t | Day total % | Up days |",
             "|---|---|---|---|---|---|---|---|---|---|"]
    out = {"from": win[0], "to": win[-1], "groups": {}}
    for g, rows in groups.items():
        s0 = summ(rows)
        out["groups"][g] = s0
        if s0:
            lines.append(f"| {g} | {s0['n']} | {s0['per_day']} | {s0['win']} | {s0['avg']} | {s0['avg_win']} | "
                         f"{s0['avg_loss']} | {s0['t']} | {s0['day_total']} | {s0['up_days']}/{s0['days']} |")
    why = defaultdict(int)
    for r in trades:
        why[r["why"].split(" at ")[0]] += 1
    lines += ["", "Exits: " + ", ".join(f"{k} {v}" for k, v in sorted(why.items(), key=lambda x: -x[1]))]
    OUT.mkdir(parents=True, exist_ok=True)
    (OUT / "trades.json").write_text(json.dumps(trades, separators=(",", ":")))
    (OUT / "summary.json").write_text(json.dumps(out, separators=(",", ":")))
    (OUT / "report.md").write_text("\n".join(lines) + "\n")
    print("\n".join(lines), flush=True)
    print(f"done in {time.time() - t0:.0f}s", flush=True)


if __name__ == "__main__":
    main(sys.argv[1], sys.argv[2])
