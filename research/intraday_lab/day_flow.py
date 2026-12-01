#!/usr/bin/env python3
"""Stage 2 — for one session: 1-min bars (04:00-16:00 ET) + per-minute quote-matched order flow
for that day's Stocks in Play (from selection.csv) and SPY. Writes day_<date>.parquet."""
import argparse, os, sys, threading, time
from concurrent.futures import ThreadPoolExecutor, as_completed
import numpy as np
import pandas as pd

HERE = os.path.dirname(os.path.abspath(__file__))
sys.path.insert(0, os.path.join(HERE, "..", "session_anatomy"))
from analyze_session import Alpaca, ET, SKIP_COND  # noqa: E402


def flow(api, sym, start, end, big_usd=1_000_000, big_shares=10_000):
    """Per-minute: buy/sell volume by NBBO quote rule (auctions excluded, midpoint neutral), spread at trades."""
    agg = {}  # minute -> [buy, sell, mid_vol, n, big_buy, big_sell, spread_bps_sum, spread_n]
    bid = ask = 0.0
    open_hms = start[11:19]
    qit = api.pages(f"/v2/stocks/{sym}/quotes", {"start": start, "end": end, "feed": "sip"}, "quotes")
    qpage, qi, qdone = [], -1, False
    def nt(t):
        if len(t) == 30: return t
        b, f = t[:19], (t[20:-1] if "." in t else "")
        return b + "." + f.ljust(9, "0") + "Z"
    def adv():
        nonlocal qpage, qi, qdone
        qi += 1
        if qi >= len(qpage):
            try:
                qpage, qi = next(qit), 0
                while not qpage: qpage, qi = next(qit), 0
            except StopIteration:
                qdone = True
    adv()
    for tpage in api.pages(f"/v2/stocks/{sym}/trades", {"start": start, "end": end, "feed": "sip"}, "trades"):
        for t in tpage:
            tt = nt(t["t"])
            while not qdone:
                q = qpage[qi]
                if nt(q["t"]) >= tt: break
                bp, ap = q.get("bp", 0), q.get("ap", 0)
                if bp > 0 and ap > 0 and ap >= bp: bid, ask = bp, ap
                adv()
            cond = t.get("c") or []
            px, sz = t["p"], t["s"]
            a = agg.get(tt[:16])
            if a is None: a = agg[tt[:16]] = [0, 0, 0, 0, 0, 0, 0.0, 0]
            a[3] += 1
            if any(c in SKIP_COND for c in cond): continue
            if tt[11:19] == open_hms and sz >= 20000: continue
            if ask <= 0: continue
            mid = (bid + ask) / 2
            a[6] += (ask - bid) / mid * 1e4; a[7] += 1
            if px >= ask or px > mid + 1e-9: sgn = 1
            elif px <= bid or px < mid - 1e-9: sgn = -1
            else: a[2] += sz; continue
            a[0 if sgn > 0 else 1] += sz
            if px * sz >= big_usd or sz >= big_shares: a[4 if sgn > 0 else 5] += 1
    df = pd.DataFrame.from_dict(agg, orient="index", columns=["buy", "sell", "mid_vol", "n", "big_buy", "big_sell", "sp_sum", "sp_n"])
    df.index = pd.to_datetime(df.index + ":00Z", utc=True)
    df["spread_bps"] = df.sp_sum / df.sp_n.replace(0, np.nan)
    return df.drop(columns=["sp_sum", "sp_n"]).sort_index()


def main():
    ap = argparse.ArgumentParser(); ap.add_argument("--date", required=True); ap.add_argument("--workers", type=int, default=8)
    ap.add_argument("--out", default="day_out"); a = ap.parse_args()
    os.makedirs(a.out, exist_ok=True)
    sel = pd.read_csv(os.path.join(HERE, "selection.csv"))
    syms = sel[sel.date == a.date].sym.tolist() + ["SPY"]
    api = Alpaca(); t0 = time.time()
    d0 = pd.Timestamp(a.date, tz=ET)
    iso = lambda x: x.tz_convert("UTC").strftime("%Y-%m-%dT%H:%M:%SZ")
    bars = api.bars(syms, "1Min", iso(d0 + pd.Timedelta(hours=4)), iso(d0 + pd.Timedelta(hours=16)))
    s, e = iso(d0 + pd.Timedelta(hours=9, minutes=30)), iso(d0 + pd.Timedelta(hours=16))
    flows = {}
    with ThreadPoolExecutor(a.workers) as ex:
        fut = {ex.submit(flow, api, sym, s, e): sym for sym in syms if sym != "SPY"}
        for f in as_completed(fut):
            try: flows[fut[f]] = f.result()
            except Exception as err: print(f"{fut[f]} flow failed: {err}", flush=True)
    out = []
    for sym, b in bars.items():
        b = b[["open", "high", "low", "close", "volume", "trades"]].copy()
        if sym in flows: b = b.join(flows[sym].drop(columns=["n"]), how="left")
        b["sym"] = sym
        out.append(b)
    df = pd.concat(out).reset_index().rename(columns={"time": "ts"})
    df["date"] = a.date
    for c in ("open", "high", "low", "close", "spread_bps"):
        if c in df: df[c] = df[c].astype("float32")
    for c in ("volume", "trades", "buy", "sell", "mid_vol", "big_buy", "big_sell"):
        if c in df: df[c] = df[c].fillna(0).astype("int64")
    df.to_parquet(os.path.join(a.out, f"day_{a.date}.parquet"), index=False, compression="zstd")
    print(f"{a.date}: {len(syms)} symbols, {len(df)} rows, flow ok {len(flows)}/{len(syms) - 1}, {api.calls} calls, {time.time() - t0:.0f}s")


if __name__ == "__main__":
    main()
