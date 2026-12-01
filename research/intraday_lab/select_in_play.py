#!/usr/bin/env python3
"""Stage 1 — Stocks in Play, every session, S&P 500.

For each full session in [start, end]:
  * first 5-minute RTH bar (09:30-09:35 ET) of every S&P 500 stock
  * RVOL5 = that bar's volume / mean of the same bar over the previous 14 sessions (Zarattini-Barbon-Aziz definition)
  * daily context: ATR14, 14-day average volume, prev close/high/low, gap
Keeps the top N by RVOL5 with RVOL5 >= 1, price > $5, ATR14 > $0.50 (paper's filters).
Writes selection.csv and prints the list of dates (JSON) for the stage-2 matrix.

Note: uses today's S&P 500 membership for the whole year (mild survivorship bias)."""
import argparse, json, os, sys
import numpy as np
import pandas as pd

HERE = os.path.dirname(os.path.abspath(__file__))
sys.path.insert(0, os.path.join(HERE, "..", "session_anatomy"))
from analyze_session import Alpaca, ET  # noqa: E402


def tickers():
    out = []
    for line in open(os.path.join(HERE, "..", "..", "engine", "tickers500.txt")):
        t = line.strip()
        if t and not t.startswith("#"):
            out.append(t.replace("-", "."))
    return sorted(set(out))


def calendar(api, start, end):
    import requests
    for base in ("https://api.alpaca.markets", "https://paper-api.alpaca.markets"):
        r = api.s.get(f"{base}/v2/calendar", params={"start": start, "end": end}, timeout=30)
        if r.ok:
            return [d["date"] for d in r.json() if d["close"] == "16:00"]
    raise SystemExit(f"calendar failed {r.status_code}")


def opening_bars(api, syms, start, end):
    """Only keep the 09:30 ET 5-minute bar of each day (filtered page by page to save memory)."""
    rows = []
    for i in range(0, len(syms), 100):
        chunk = syms[i:i + 100]; tok = None
        while True:
            p = {"symbols": ",".join(chunk), "timeframe": "5Min", "start": start, "end": end, "limit": 10000,
                 "feed": "sip", "adjustment": "split"}
            if tok: p["page_token"] = tok
            j = api.get("/v2/stocks/bars", p)
            for s, bars in (j.get("bars") or {}).items():
                for b in bars:
                    hm = b["t"][11:16]
                    if hm != "13:30" and hm != "14:30": continue          # 09:30 ET is 13:30Z (EDT) or 14:30Z (EST)
                    t = pd.Timestamp(b["t"]).tz_convert(ET)
                    if t.hour == 9 and t.minute == 30:
                        rows.append((s, t.strftime("%Y-%m-%d"), b["o"], b["h"], b["l"], b["c"], b["v"]))
            tok = j.get("next_page_token")
            if not tok: break
        print(f"  opening bars {i + len(chunk)}/{len(syms)}", file=sys.stderr, flush=True)
    return pd.DataFrame(rows, columns=["sym", "date", "o5", "h5", "l5", "c5", "v5"])


def main():
    ap = argparse.ArgumentParser()
    ap.add_argument("--start", default="2025-12-01"); ap.add_argument("--end", default="2026-11-30")
    ap.add_argument("--top", type=int, default=30); ap.add_argument("--out", default=os.path.join(HERE, "selection.csv"))
    a = ap.parse_args()
    api = Alpaca()
    syms = tickers() + ["SPY"]
    days = calendar(api, a.start, a.end)
    warm = (pd.Timestamp(a.start) - pd.Timedelta(days=45)).strftime("%Y-%m-%d")
    print(f"{len(syms)} symbols, {len(days)} full sessions", file=sys.stderr)

    ob = opening_bars(api, syms, f"{warm}T13:00:00Z", f"{a.end}T22:00:00Z")
    daily = api.bars(syms, "1Day", f"{warm}T00:00:00Z", f"{a.end}T23:59:00Z")
    dl = []
    for s, d in daily.items():
        d = d.copy(); d["date"] = d.index.tz_convert(ET).strftime("%Y-%m-%d")
        pc = d.close.shift(1)
        tr = pd.concat([d.high - d.low, (d.high - pc).abs(), (d.low - pc).abs()], axis=1).max(axis=1)
        d["atr14"] = tr.rolling(14).mean().shift(1)           # known before the open
        d["adv14"] = d.volume.rolling(14).mean().shift(1)
        d["prev_close"], d["prev_high"], d["prev_low"] = pc, d.high.shift(1), d.low.shift(1)
        d["sym"] = s
        dl.append(d[["sym", "date", "open", "atr14", "adv14", "prev_close", "prev_high", "prev_low"]])
    dly = pd.concat(dl)
    ob = ob.sort_values(["sym", "date"])
    ob["v5_avg14"] = ob.groupby("sym").v5.transform(lambda x: x.shift(1).rolling(14, min_periods=10).mean())
    ob["rvol5"] = ob.v5 / ob.v5_avg14
    df = ob.merge(dly, on=["sym", "date"], how="left")
    df["gap_pct"] = (df.o5 / df.prev_close - 1) * 100
    df["or_dir"] = np.sign(df.c5 - df.o5)
    df = df[df.date.isin(days)]
    spy = df[df.sym == "SPY"].set_index("date")[["rvol5", "gap_pct", "or_dir"]].add_prefix("spy_")
    ok = df[(df.sym != "SPY") & (df.o5 > 5) & (df.atr14 > 0.5) & (df.rvol5 >= 1)]
    ok = ok.sort_values(["date", "rvol5"], ascending=[True, False])
    ok["rank"] = ok.groupby("date").cumcount() + 1
    sel = ok[ok["rank"] <= a.top].merge(spy, left_on="date", right_index=True, how="left")
    sel.round(5).to_csv(a.out, index=False)
    per = sel.groupby("date").size()
    print(f"selected {len(sel)} stock-days over {per.size} days (median {per.median():.0f}/day, min {per.min()})", file=sys.stderr)
    print(json.dumps(sorted(per.index.tolist())[-250:]))


if __name__ == "__main__":
    main()
