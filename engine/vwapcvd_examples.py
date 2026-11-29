"""Example trades for the VWAP reclaim (SPY agrees, top 5 a day by first-15-minute relative volume).

Picks 10 winners and 10 losers from research/vwapcvd/sp500/backtest.json, spread evenly over the month, and
writes their 5-minute candles 09:30-12:00 with VWAP, CVD (from the cache), entry, stop, target and exit to
research/vwapcvd/examples.json (not the website).

    python engine/vwapcvd_examples.py      # needs ALPACA_KEY_ID / ALPACA_SECRET_KEY
"""
from __future__ import annotations

import json
import sys
from collections import defaultdict
from pathlib import Path

sys.path.insert(0, str(Path(__file__).resolve().parent))
import vwap_cvd as V  # noqa: E402

KEY = "2|1200"


def picks(trades: list[dict]) -> list[dict]:
    by = defaultdict(list)
    for t in trades:
        if t["setup"] == "reclaim" and t["mkt"] is True and t.get("rvol") and KEY in t["res"]:
            by[t["d"]].append(t)
    top = [t for d in sorted(by) for t in sorted(by[d], key=lambda t: -t["rvol"])[:5]]
    win = [t for t in top if t["res"][KEY]["pct"] > 0]
    los = [t for t in top if t["res"][KEY]["pct"] <= 0]
    even = lambda xs: [xs[round(i * (len(xs) - 1) / 9)] for i in range(10)] if len(xs) >= 10 else xs
    return even(win) + even(los)


def main() -> None:
    import gzip
    chosen = picks(json.loads(gzip.decompress((V.OUT_DIR / "sp500" / "trades.json.gz").read_bytes())))
    cache = V.load_cache()
    out = []
    for t in chosen:
        s, d = t["s"], t["d"]
        bb = V.day_bars([s], d).get(s, [])
        cv = cache.get(f"{s}|{d}")
        B = V.five_min(bb, cv)
        sig = next((x for x in V.signals(B, cv is not None) if x["setup"] == "reclaim"), None)
        if not sig or sig["at"] != t["at"]:
            print(f"  {s} {d}: signal not reproduced, skipped", flush=True)
            continue
        e, st = sig["entry"], sig["stop"]
        tgt = e + 2 * (e - st)
        ex_m, ex_p, why = None, None, "time"
        for m, o, h, l, c, v, vw in bb:
            if m < sig["at"]:
                continue
            if m >= V.EXITS["1200"]:
                ex_m, ex_p = m, o
                break
            if l <= st:
                ex_m, ex_p, why = m, (o if o < st else st), "stop"
                break
            if h >= tgt:
                ex_m, ex_p, why = m, (o if o > tgt else tgt), "target"
                break
            ex_m, ex_p = m, c
        candles = [{"t": f"{(570 + 5 * b['k']) // 60}:{(570 + 5 * b['k']) % 60:02d}", "o": b["o"], "h": b["h"],
                    "l": b["l"], "c": b["c"], "vwap": round(b["vwap"], 4), "cvd": round(b["cvd"])}
                   for b in B if b["end"] <= 720]
        out.append({"s": s, "d": d, "rvol": t["rvol"], "pct": t["res"][KEY]["pct"], "r": t["res"][KEY]["r"],
                    "why": why, "entry": e, "stop": round(st, 4), "target": round(tgt, 4),
                    "entry_t": f"{sig['at'] // 60}:{sig['at'] % 60:02d}",
                    "exit_t": f"{ex_m // 60}:{ex_m % 60:02d}", "exit": ex_p, "candles": candles})
        print(f"  {s} {d} {t['res'][KEY]['pct']:+.2f}% ({why})", flush=True)
    (V.OUT_DIR / "examples.json").write_text(json.dumps(out, separators=(",", ":")))
    print(f"{len(out)} examples written", flush=True)


if __name__ == "__main__":
    main()
