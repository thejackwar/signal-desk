"""Two CVD setups measured against each stock's own normal order flow (S&P 500, 09:30-12:00 New York).

Rules were fixed before the first run; thresholds 1.5 / 2 / 3 are all reported so the result can't be picked.

"Normal" for a stock = its previous 20 sessions in the CVD cache (needs at least 10, so the first ~2 weeks of
the cache only build history):
  typ5      median |CVD change in one 5-minute candle|, 09:30-11:30
  typcum[k] median |CVD since 09:30| at the close of candle k

absorb_X (absorption at VWAP)
  Long : the previous candle closed above VWAP; this candle dips to VWAP (low <= VWAP + 0.05%) and still closes
         at or above it, while its CVD change is <= -X * typ5 (heavy selling into the bid, price held).
  Short: mirror - previous close below VWAP, high reaches VWAP, close at/below it, CVD change >= +X * typ5.
  Entry at the candle close, stop one tick past the candle's low (high). Candles closing 09:45-11:30.
extreme_X (CVD far from normal)
  Long : first candle closing 10:00-11:30 with CVD / typcum >= X and the close above VWAP.
  Short: CVD / typcum <= -X and the close below VWAP.
  Entry at the close, stop one tick past the lowest low (highest high) of the last 3 candles.
Both: first signal per stock per day, 2R target (1R/3R in the json), exit 12:00 New York, no costs.
Top 5 a day = the 5 strongest signals (|CVD| relative to normal). SPY agrees = SPY on the trade's side of its VWAP.

    python engine/cvd_setups.py          # needs ALPACA_KEY_ID / ALPACA_SECRET_KEY, reads research/vwapcvd/cvd/
Output: research/vwapcvd/cvd_setups/report.md, summary.json, trades.json.gz (not the website).
"""
from __future__ import annotations

import gzip
import json
import statistics
import sys
import time
from collections import defaultdict, deque
from pathlib import Path

sys.path.insert(0, str(Path(__file__).resolve().parent))
import vwap_cvd as V  # noqa: E402

OUT = V.OUT_DIR / "cvd_setups"
LEVELS = (1.5, 2.0, 3.0)
MAIN = 2.0
KEY = "2|1200"


def setups(B: list[dict], typ5: float, typcum: dict[int, float]) -> list[dict]:
    got: dict[str, dict] = {}

    def add(name, side, entry, stop, at, strength):
        if name in got or (side > 0 and stop >= entry) or (side < 0 and stop <= entry):
            return
        if abs(entry - stop) < entry * 0.0005:
            return
        got[name] = {"setup": name, "side": side, "entry": entry, "stop": stop, "at": at,
                     "strength": round(abs(strength), 2)}

    for i in range(3, len(B)):
        b, p = B[i], B[i - 1]
        if b["end"] > 690:
            break
        d5 = (b["cvd"] - p["cvd"]) / typ5 if typ5 else 0.0
        vw = b["vwap"]
        for X in LEVELS:
            if p["c"] > p["vwap"] and b["l"] <= vw * 1.0005 and b["c"] >= vw and d5 <= -X:
                add(f"absorb_{X}", 1, b["c"], b["l"] * (1 - V.TICK), b["end"], d5)
            if p["c"] < p["vwap"] and b["h"] >= vw * 0.9995 and b["c"] <= vw and d5 >= X:
                add(f"absorb_{X}", -1, b["c"], b["h"] * (1 + V.TICK), b["end"], d5)
        tc = typcum.get(b["k"])
        if b["end"] >= 600 and tc:
            z = b["cvd"] / tc
            for X in LEVELS:
                if z >= X and b["c"] > vw:
                    add(f"extreme_{X}", 1, b["c"], min(x["l"] for x in B[i - 2:i + 1]) * (1 - V.TICK), b["end"], z)
                if z <= -X and b["c"] < vw:
                    add(f"extreme_{X}", -1, b["c"], max(x["h"] for x in B[i - 2:i + 1]) * (1 + V.TICK), b["end"], z)
    return list(got.values())


def main() -> None:
    t0 = time.time()
    syms = V.load_list("sp500")
    sp100 = set(V.load_list("sp100"))
    syms = sorted(set(syms) | sp100)
    cache = V.load_cache()
    days = [d for d in V.trading_days() if any(f"{s}|{d}" in cache for s in syms[:20])]
    print(f"{len(syms)} stocks, {len(days)} cached sessions {days[0]}..{days[-1]}", flush=True)

    hist5: dict[str, deque] = defaultdict(lambda: deque(maxlen=20))      # per stock: list of per-day 5-min |deltas|
    histc: dict[str, deque] = defaultdict(lambda: deque(maxlen=20))      # per stock: per-day {k: |cum cvd|}
    trades = []
    for d in days:
        bars = {}
        for j in range(0, len(syms), 100):
            bars.update(V.day_bars(syms[j:j + 100] + ([] if j else ["SPY"]), d))
        spy = bars.pop("SPY", None)
        spy_up = {b["end"]: b["c"] > b["vwap"] for b in V.five_min(spy, None)} if spy else {}
        n0 = len(trades)
        for s in syms:
            cv, bb = cache.get(f"{s}|{d}"), bars.get(s)
            if cv is None or not bb or len(bb) < 60 or bb[0][0] != 570:
                continue
            B = V.five_min(bb, cv)
            mB = [b for b in B if b["end"] <= 690]
            if len(hist5[s]) >= 10:
                flat = [x for day in hist5[s] for x in day]
                typ5 = statistics.median(flat) if flat else 0.0
                typcum = {}
                for k in range(len(mB)):
                    vals = [day[k] for day in histc[s] if k in day]
                    if len(vals) >= 10:
                        typcum[k] = statistics.median(vals)
                for sig in setups(B, typ5, typcum):
                    up = spy_up.get(sig["at"])
                    row = {"s": s, "d": d, "sp100": s in sp100, **{k: sig[k] for k in ("setup", "side", "at", "strength")},
                           "mkt": None if up is None else (up if sig["side"] > 0 else not up), "res": {}}
                    for tp in V.TPS:
                        r = V.simulate(sig, bb, tp, "1200")
                        if r:
                            row["res"][f"{tp}|1200"] = r
                    if row["res"]:
                        trades.append(row)
            hist5[s].append([abs(mB[i]["cvd"] - mB[i - 1]["cvd"]) for i in range(1, len(mB))])
            histc[s].append({b["k"]: abs(b["cvd"]) for b in mB})
        print(f"  {d}: +{len(trades) - n0} signals ({time.time() - t0:.0f}s)", flush=True)

    # ------------------------------------------------------------ summary
    all_days = sorted({t["d"] for t in trades})

    def daily(rows):
        by = defaultdict(list)
        for r in rows:
            by[r["d"]].append(r["res"][KEY]["pct"])
        return {d: sum(v) / len(v) for d, v in by.items()}

    def summarize(rows):
        rows = [r for r in rows if KEY in r["res"]]
        if not rows:
            return {"n": 0}
        st = V.stats([{"d": r["d"], **r["res"][KEY]} for r in rows])
        dm = daily(rows)
        c = peak = dd = 0.0
        curve = []
        for d in all_days:
            c += dm.get(d, 0.0)
            peak = max(peak, c)
            dd = min(dd, c - peak)
            curve.append(round(c, 3))
        months = defaultdict(float)
        for d, v in dm.items():
            months[d[:7]] += v
        vals = sorted(dm.values(), reverse=True)
        return {**st, "per_day": round(len(rows) / max(1, len(dm)), 1), "days": len(dm),
                "up_days": sum(v > 0 for v in vals), "total_pct": round(c, 2), "max_drop": round(dd, 2),
                "without_best10": round(sum(vals[10:]), 2), "months": {k: round(v, 2) for k, v in sorted(months.items())},
                "longs": V.stats([{"d": r["d"], **r["res"][KEY]} for r in rows if r["side"] > 0]),
                "shorts": V.stats([{"d": r["d"], **r["res"][KEY]} for r in rows if r["side"] < 0]),
                "curve": curve}

    def top5(rows):
        by = defaultdict(list)
        for r in rows:
            by[r["d"]].append(r)
        return [r for d in by for r in sorted(by[d], key=lambda r: -r["strength"])[:5]]

    out = {"from": all_days[0] if all_days else None, "to": all_days[-1] if all_days else None,
           "days": all_days, "groups": {}}
    lines = ["# CVD setups vs each stock's normal order flow", "",
             f"S&P 500, {out['from']} to {out['to']} ({len(all_days)} sessions with signals). 2R target, exit 12:00 "
             "New York, no costs. Total % = one equal position per day (the day's signals averaged).", "",
             "| Setup | Version | Trades | Per day | Win % | Avg % | t | Total % | Without best 10 days | Up days | Worst drop |",
             "|---|---|---|---|---|---|---|---|---|---|---|"]
    for name in [f"{k}_{X}" for k in ("absorb", "extreme") for X in LEVELS]:
        rows = [t for t in trades if t["setup"] == name]
        for g, rr in (("all", rows), ("SPY agrees", [r for r in rows if r["mkt"] is True]),
                      ("top 5", top5(rows)), ("SPY + top 5", top5([r for r in rows if r["mkt"] is True])),
                      ("S&P 100", [r for r in rows if r["sp100"]])):
            sm = summarize(rr)
            out["groups"][f"{name}|{g}"] = sm
            if sm.get("n"):
                lines.append(f"| {name} | {g} | {sm['n']} | {sm['per_day']} | {sm['win']} | {sm['avg_pct']} | {sm['t']} | "
                             f"{sm['total_pct']} | {sm['without_best10']} | {sm['up_days']}/{sm['days']} | {sm['max_drop']} |")
    OUT.mkdir(parents=True, exist_ok=True)
    (OUT / "summary.json").write_text(json.dumps(out, separators=(",", ":")))
    (OUT / "trades.json.gz").write_bytes(gzip.compress(json.dumps(trades, separators=(",", ":")).encode()))
    (OUT / "report.md").write_text("\n".join(lines) + "\n")
    print("\n".join(lines), flush=True)
    print(f"done in {time.time() - t0:.0f}s", flush=True)


if __name__ == "__main__":
    main()
