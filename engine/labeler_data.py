"""Data for the Trade Labeler (docs/labeler.html): 1-minute candles 08:00-12:00 New York and per-minute CVD,
so Giacomo can replay past mornings minute by minute and mark the trades he would really take.

CVD is built to look like ATAS on dxFeed (checked on NVDA, 30 Nov 2026): odd lots (condition "I") are left out -
with that the 1-minute volume matches ATAS exactly (390,540 vs 391K at 10:25; 595,175 vs 594K at 11:15) - and each
trade is a buy at/above the ask, a sell at/below the bid (NBBO when it printed), midpoint prints neutral.
Two versions are saved: d = lit exchanges only (closest to the ATAS shape), d2 = every venue incl. dark pools.

    python engine/labeler_data.py --tickers NVDA,AMD --days 60      # needs ALPACA_KEY_ID / ALPACA_SECRET_KEY
Writes docs/data/labeler/<TICKER>/<YYYY-MM-DD>.json and docs/data/labeler/index.json.
"""
from __future__ import annotations

import argparse
import bisect
import json
import sys
from array import array
from collections import defaultdict
from concurrent.futures import ThreadPoolExecutor
from datetime import datetime
from pathlib import Path

sys.path.insert(0, str(Path(__file__).resolve().parent))
import vwap_cvd as V  # noqa: E402

OUT = V.ROOT / "docs" / "data" / "labeler"
T0, T1, C0 = 480, 720, 570          # candles 08:00-12:00, CVD from 09:30


def flow(sym: str, d: str) -> tuple[dict, dict]:
    """Per-minute delta (lit only, all venues), odd lots out, NBBO quote rule, midpoint neutral."""
    u = datetime.fromisoformat(V.utc(d, "09:30").replace("Z", "+00:00"))
    off = u.hour * 60 + u.minute - C0
    qt, qb, qa = array("q"), array("d"), array("d")
    lb = la = 0.0
    for rows in V.pages("quotes", "quotes", sym, {"start": V.utc(d, "09:29"), "end": V.utc(d, "12:00"), "limit": "10000", "feed": "sip"}):
        for q in rows:
            b, a = q.get("bp") or 0.0, q.get("ap") or 0.0
            if b <= 0 or a <= 0 or a < b or (b == lb and a == la):
                continue
            qt.append(V._sec(q["t"])); qb.append(b); qa.append(a); lb, la = b, a
    lit: dict[int, float] = defaultdict(float)
    allv: dict[int, float] = defaultdict(float)
    for rows in V.pages("trades", "trades", sym, {"start": V.utc(d, "09:30"), "end": V.utc(d, "12:00"), "limit": "10000", "feed": "sip"}):
        for tr in rows:
            cs = set(tr.get("c") or ())
            if cs & V.SKIP_COND or "I" in cs:
                continue
            ns = V._sec(tr["t"])
            i = bisect.bisect_right(qt, ns) - 1
            if i < 0:
                continue
            p = tr["p"]
            sd = 1 if p >= qa[i] else -1 if p <= qb[i] else 0
            if not sd:
                continue
            m = ns // 60_000_000_000 - off
            allv[m] += sd * tr["s"]
            if tr.get("x") != "D":
                lit[m] += sd * tr["s"]
    return dict(lit), dict(allv)


def bars(sym: str, d: str) -> list:
    raw = V.paged("bars", "bars", {"symbols": sym, "timeframe": "1Min", "start": V.utc(d, "04:00"), "end": V.utc(d, "12:00"),
                                   "limit": "10000", "adjustment": "split", "feed": "sip"}).get(sym, [])
    out = []
    for x in raw:
        dd, m = V.minute(x["t"])
        if dd == d and 240 <= m < T1:
            out.append((m, x["o"], x["h"], x["l"], x["c"], x["v"], x.get("vw") or x["c"]))
    return out


def one(job):
    sym, d, prev = job
    f = OUT / sym / f"{d}.json"
    if f.exists():
        return sym, d, "kept"
    try:
        bb = bars(sym, d)
        if not bb or not any(b[0] == C0 for b in bb):
            return sym, d, "no bars"
        lit, allv = flow(sym, d)
    except Exception as e:                                      # noqa: BLE001
        return sym, d, f"failed: {e}"
    pm = [b for b in bb if b[0] < C0]
    op = next(b[1] for b in bb if b[0] >= C0)
    lv = {"Prev close": prev["c"], "Prev high": prev["h"], "Prev low": prev["l"], "Prev open": prev["o"],
          "Half gap": round((prev["c"] + op) / 2, 4)} if prev else {}
    if pm:
        lv["PM high"], lv["PM low"] = max(b[2] for b in pm), min(b[3] for b in pm)
    show = [b for b in bb if b[0] >= T0]
    js = {"sym": sym, "date": d, "t": [b[0] for b in show], "o": [b[1] for b in show], "h": [b[2] for b in show],
          "l": [b[3] for b in show], "c": [b[4] for b in show], "v": [int(b[5]) for b in show],
          "vw": [round(b[6], 4) for b in show],
          "d": [round(lit.get(m, 0.0)) for m in (b[0] for b in show)], "d2": [round(allv.get(m, 0.0)) for m in (b[0] for b in show)],
          "lv": {k: round(v, 4) for k, v in lv.items()}}
    f.parent.mkdir(parents=True, exist_ok=True)
    f.write_text(json.dumps(js, separators=(",", ":")))
    return sym, d, "ok"


def main() -> None:
    ap = argparse.ArgumentParser()
    ap.add_argument("--tickers", default="NVDA")
    ap.add_argument("--days", type=int, default=60)
    ap.add_argument("--workers", type=int, default=4)
    a = ap.parse_args()
    syms = [s.strip().upper() for s in a.tickers.split(",") if s.strip()]
    days = V.trading_days()[-(a.days + 1):]
    daily = V.paged("bars", "bars", {"symbols": ",".join(syms), "timeframe": "1Day", "start": days[0] + "T00:00:00Z",
                                      "end": days[-1] + "T23:59:00Z", "limit": "10000", "adjustment": "split", "feed": "sip"})
    prevs = {s: {r["t"][:10]: r for r in rows} for s, rows in daily.items()}
    jobs = []
    for s in syms:
        for k in range(1, len(days)):
            jobs.append((s, days[k], prevs.get(s, {}).get(days[k - 1])))
    with ThreadPoolExecutor(a.workers) as ex:
        for s, d, st in ex.map(one, jobs):
            print(f"  {s} {d}: {st}", flush=True)
    idx = {"tickers": sorted(p.name for p in OUT.iterdir() if p.is_dir()) if OUT.exists() else [], "days": {}}
    for s in idx["tickers"]:
        idx["days"][s] = sorted(f.stem for f in (OUT / s).glob("*.json"))
    idx["note"] = "CVD: odd lots out, NBBO quote rule, midpoint neutral; d = lit exchanges, d2 = all venues (engine/labeler_data.py)"
    (OUT / "index.json").write_text(json.dumps(idx, separators=(",", ":")))
    print(f"index: {len(idx['tickers'])} tickers")


if __name__ == "__main__":
    main()
