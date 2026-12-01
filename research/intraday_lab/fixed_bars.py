#!/usr/bin/env python3
"""1-minute bars (04:00-16:00 ET) + daily context for a FIXED list of liquid stocks (AI basket + 50 biggest S&P 500),
for the window covered by the bid/ask CVD cache on main (research/vwapcvd/cvd, 09:30-11:30, from 2026-05-28).
Writes data_fixed/YYYY-MM.parquet (same columns as data/, without order flow) and selection_fixed.csv."""
import os, sys
import numpy as np, pandas as pd
HERE = os.path.dirname(os.path.abspath(__file__))
sys.path.insert(0, os.path.join(HERE, "..", "session_anatomy"))
from analyze_session import Alpaca, ET, TOP50  # noqa: E402

AI = ["NVDA", "AMD", "AVGO", "MU", "PLTR", "SMCI", "ORCL", "DELL", "MRVL", "ANET", "VRT", "CEG", "VST", "SNDK", "WDC", "STX",
      "MSFT", "GOOGL", "META", "AMZN", "TSLA", "INTC", "QCOM", "LRCX", "AMAT", "KLAC", "CRWD", "APP", "COHR", "GLW", "HPE", "NOW"]
U = sorted(set(AI + TOP50)) + ["SPY", "QQQ"]
START, END = os.getenv("START", "2026-05-28"), os.getenv("END", "2026-11-30")
api = Alpaca()
cal = [d["date"] for d in api.s.get("https://api.alpaca.markets/v2/calendar", params={"start": START, "end": END}).json() if d["close"] == "16:00"]
daily = api.bars(U, "1Day", "2026-03-01T00:00:00Z", f"{END}T23:59:00Z")
rows, out_dir = [], os.path.join(HERE, "data_fixed"); os.makedirs(out_dir, exist_ok=True)
for s, d in daily.items():
    d = d.copy(); d["date"] = d.index.tz_convert(ET).strftime("%Y-%m-%d"); pc = d.close.shift(1)
    tr = pd.concat([d.high - d.low, (d.high - pc).abs(), (d.low - pc).abs()], axis=1).max(axis=1)
    d["atr14"] = tr.rolling(14).mean().shift(1); d["prev_close"], d["prev_high"], d["prev_low"] = pc, d.high.shift(1), d.low.shift(1)
    d["sym"] = s; rows.append(d[["sym", "date", "atr14", "prev_close", "prev_high", "prev_low"]])
sel = pd.concat(rows); sel = sel[sel.date.isin(cal) & (sel.sym != "SPY")].copy(); sel["rank"] = 1
sel.to_csv(os.path.join(HERE, "selection_fixed.csv"), index=False)
months = sorted({d[:7] for d in cal})
for m in months:
    days = [d for d in cal if d[:7] == m]
    b = api.bars(U, "1Min", pd.Timestamp(days[0] + " 04:00", tz=ET).tz_convert("UTC").strftime("%Y-%m-%dT%H:%M:%SZ"),
                 pd.Timestamp(days[-1] + " 16:00", tz=ET).tz_convert("UTC").strftime("%Y-%m-%dT%H:%M:%SZ"))
    fr = []
    for s, x in b.items():
        x = x[["open", "high", "low", "close", "volume", "trades"]].copy(); x["sym"] = s
        x["date"] = x.index.tz_convert(ET).strftime("%Y-%m-%d"); x = x[x.date.isin(days)]
        fr.append(x.reset_index().rename(columns={"time": "ts"}))
    df = pd.concat(fr, ignore_index=True)
    for c in ("open", "high", "low", "close"): df[c] = df[c].astype("float32")
    df.to_parquet(os.path.join(out_dir, f"{m}.parquet"), index=False, compression="zstd")
    print(m, len(days), "days", len(df), "rows", flush=True)
print(f"{len(U)} symbols, {len(cal)} sessions, api calls {api.calls}")
