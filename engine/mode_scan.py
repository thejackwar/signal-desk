"""SNDK-mode scanner: which stocks are behaving the way SNDK did when the ATAS level-pullback bots made money?

In Nov 2026 SNDK's bot weeks were good when the stock had big daily moves (~9-11 %/day) and a clean trend
(10-day "cleanliness" 0.5-0.75: net move / total up-and-down path). In December both faded (moves 4.7-7.9 %,
cleanliness 0.06-0.19) and the same bots lost. This script ranks liquid stocks by that fingerprint.

    python engine/mode_scan.py              # tonight's ranking -> docs/data/mode/scan.json (+ ntfy topic <NTFY_PREFIX>-mode)
    python engine/mode_scan.py --validate   # honesty check: does a high score THIS week predict bot profit NEXT week?
                                            # 5-minute bars, about a year, -> docs/data/mode/validate.json
    python engine/mode_scan.py --demo       # offline smoke test with made-up prices (no keys needed)

Needs ALPACA_KEY_ID / ALPACA_SECRET_KEY (SIP data, like the other intraday studies).
Fingerprint uses only data up to the day BEFORE it is used (no look-ahead). Bot proxy = the ATAS bot family:
pullback to a key level on the VWAP side, 3 ATR stop, hold to the close, one trade at a time, $2,000 x 5.
Information only: it never places orders.
"""
from __future__ import annotations

import json
import math
import os
import random
import sys
import time
import urllib.error
import urllib.parse
import urllib.request
from collections import defaultdict
from datetime import date, datetime, timedelta, timezone
from pathlib import Path
from zoneinfo import ZoneInfo

ROOT = Path(__file__).resolve().parent.parent
OUT = ROOT / "docs" / "data" / "mode"
NY = ZoneInfo("America/New_York")
BARS = "https://data.alpaca.markets/v2/stocks/bars"

MIN_PRICE = 10.0
MIN_USD_VOL = 300e6          # 20-day average $ volume: as liquid as SNDK / MU
TOP_N = 10
ALWAYS = ["SNDK", "MU", "ANT"]
MARGIN, LEVERAGE = 2000.0, 5.0
WEIGHTS = {"rng10": 0.45, "eff10": 0.40, "relvol": 0.15}
REF = {"rng10": 9.5, "eff10": 0.6}   # SNDK in its good November weeks
VALIDATE_STOCKS = 150        # most liquid names get the 5-minute test
VALIDATE_DAYS = 260          # about a year of sessions


# ===================================================================== data
def _get(params: dict) -> dict:
    key, sec = os.environ["ALPACA_KEY_ID"], os.environ["ALPACA_SECRET_KEY"]
    req = urllib.request.Request(BARS + "?" + urllib.parse.urlencode(params),
                                 headers={"APCA-API-KEY-ID": key, "APCA-API-SECRET-KEY": sec})
    for attempt in range(8):
        try:
            return json.loads(urllib.request.urlopen(req, timeout=90).read())
        except (urllib.error.HTTPError, urllib.error.URLError, TimeoutError) as e:
            code = getattr(e, "code", 0)
            if code in (0, 429, 500, 502, 503, 504) and attempt < 7:
                time.sleep(4 * (attempt + 1))
                continue
            raise
    return {}


def fetch(symbols: list[str], tf: str, start: str, end: str) -> dict[str, list[dict]]:
    out: dict[str, list[dict]] = defaultdict(list)
    for i in range(0, len(symbols), 100 if tf == "1Day" else 20):
        chunk = symbols[i:i + (100 if tf == "1Day" else 20)]
        params = {"symbols": ",".join(chunk), "timeframe": tf, "start": start, "end": end,
                  "limit": "10000", "adjustment": "all", "feed": "sip"}
        while True:
            js = _get(params)
            for s, bars in (js.get("bars") or {}).items():
                out[s].extend(bars)
            if not js.get("next_page_token"):
                break
            params["page_token"] = js["next_page_token"]
        params.pop("page_token", None)
    return out


def tickers() -> list[str]:
    read = lambda f: [l.strip().replace("-", ".") for l in (ROOT / "engine" / f).read_text().splitlines()
                      if l.strip() and not l.startswith("#")]
    extra = [k for k in json.loads((ROOT / "engine" / "extra_tickers.json").read_text()) if not k.startswith("_")]
    return sorted(set(read("tickers500.txt")) | set(read("tickers.txt")) | set(extra) | set(ALWAYS))


# ===================================================================== fingerprint
def features(bars: list[dict]) -> list[dict]:
    """Per day i: the fingerprint as of day i's close (use row i-1 to trade day i)."""
    rows = []
    c = [b["c"] for b in bars]
    for i, b in enumerate(bars):
        if i < 50:
            rows.append(None)
            continue
        rng10 = sum((bars[j]["h"] - bars[j]["l"]) / c[j - 1] * 100 for j in range(i - 9, i + 1)) / 10
        path = sum(abs(c[j] - c[j - 1]) for j in range(i - 9, i + 1))
        eff10 = abs(c[i] - c[i - 10]) / path if path > 0 else 0.0
        v5 = sum(bars[j]["v"] for j in range(i - 4, i + 1)) / 5
        v50 = sum(bars[j]["v"] for j in range(i - 49, i + 1)) / 50
        usd = sum(bars[j]["v"] * c[j] for j in range(i - 19, i + 1)) / 20
        rows.append({"d": b["t"][:10], "price": c[i], "rng10": rng10, "eff10": eff10,
                     "dir10": 1 if c[i] > c[i - 10] else -1, "relvol": v5 / v50 if v50 else 0.0, "usd": usd})
    return rows


def pct_rank(values: dict[str, float]) -> dict[str, float]:
    order = sorted(values, key=lambda k: values[k])
    n = len(order)
    return {k: (i + 1) / n for i, k in enumerate(order)}


def score(snap: dict[str, dict]) -> dict[str, float]:
    """Rank-based score 0-100 among liquid names (one wild outlier can't dominate)."""
    ok = {s: f for s, f in snap.items() if f and f["price"] >= MIN_PRICE and f["usd"] >= MIN_USD_VOL}
    if not ok:
        return {}
    ranks = {k: pct_rank({s: f[k] for s, f in ok.items()}) for k in WEIGHTS}
    return {s: 100 * sum(w * ranks[k][s] for k, w in WEIGHTS.items()) for s in ok}


# ===================================================================== tonight's scan
def ntfy(msg: str) -> None:
    prefix = os.environ.get("NTFY_PREFIX", "").strip()
    if not prefix:
        return
    try:
        urllib.request.urlopen(urllib.request.Request(f"https://ntfy.sh/{prefix}-mode", data=msg.encode(),
                               method="POST", headers={"Title": "SNDK-mode scan"}), timeout=20)
    except Exception as e:                                   # never fail the run over a phone alert
        print("ntfy failed:", e)


def summary(md: str) -> None:
    p = os.environ.get("GITHUB_STEP_SUMMARY")
    if p:
        with open(p, "a") as f:
            f.write(md + "\n")


def run_scan(daily: dict[str, list[dict]]) -> dict:
    snap = {}
    for s, bars in daily.items():
        f = features(bars)
        if f and f[-1]:
            snap[s] = f[-1]
    sc = score(snap)
    ranked = sorted(sc, key=lambda s: -sc[s])
    top = [{"t": s, "score": round(sc[s], 1), **{k: round(snap[s][k], 3) for k in ("rng10", "eff10", "relvol")},
            "dir": "up" if snap[s]["dir10"] > 0 else "down", "price": round(snap[s]["price"], 2)} for s in ranked[:TOP_N]]
    mine = []
    for s in ALWAYS:
        if s in snap:
            mine.append({"t": s, "rank": ranked.index(s) + 1 if s in sc else None, "of": len(ranked),
                         **{k: round(snap[s][k], 3) for k in ("rng10", "eff10", "relvol")}})
    res = {"generated": datetime.now(timezone.utc).isoformat(timespec="minutes"), "asof": max(
        (f["d"] for f in snap.values()), default=None), "reference": REF, "weights": WEIGHTS,
        "universe": len(sc), "top": top, "mine": mine}
    lines = ["SNDK-mode: big daily moves + clean trend + active", ""]
    for i, r in enumerate(top, 1):
        lines.append(f"{i}. {r['t']} {r['score']:.0f}  {r['rng10']:.1f}%/day  clean {r['eff10']:.2f}  "
                     f"{r['dir']}  vol x{r['relvol']:.1f}")
    lines.append("")
    for m in mine:
        lines.append(f"{m['t']}: rank {m['rank']}/{m['of']}  {m['rng10']:.1f}%/day  clean {m['eff10']:.2f}"
                     if m["rank"] else f"{m['t']}: below the liquidity bar  {m['rng10']:.1f}%/day  clean {m['eff10']:.2f}")
    lines.append(f"\nSNDK in its good weeks: ~{REF['rng10']}%/day, clean ~{REF['eff10']}")
    msg = "\n".join(lines)
    print(msg)
    summary("```\n" + msg + "\n```")
    ntfy(msg)
    return res


# ===================================================================== honesty check
def bot_day(bars: list[dict], lv: list[float], atr0: float | None) -> tuple[float, int, float | None]:
    """One session of 5-minute RTH bars. Pullback to a level on the VWAP side, 3 ATR stop, hold to close."""
    n = len(bars)
    if n < 30:
        return 0.0, 0, atr0
    o = [b["o"] for b in bars]; h = [b["h"] for b in bars]; l = [b["l"] for b in bars]; c = [b["c"] for b in bars]
    pv = vv = 0.0
    vw, atr = [], []
    a = atr0
    for i in range(n):
        tp = (h[i] + l[i] + c[i]) / 3
        pv += tp * bars[i]["v"]; vv += bars[i]["v"]
        vw.append(pv / vv if vv else tp)
        tr = h[i] - l[i] if i == 0 else max(h[i] - l[i], abs(h[i] - c[i - 1]), abs(l[i] - c[i - 1]))
        a = tr if a is None else a + (tr - a) / 10
        atr.append(a)
    levels = [x for x in lv if x and not math.isnan(x)] + [o[0], max(h[:2]), min(l[:2])]
    last = [-99] * (len(levels) + 1)
    pos, pnl, ntr = None, 0.0, 0
    for i in range(3, n):
        if pos:
            d, e, s = pos
            hit = (d == 1 and l[i] <= s) or (d == -1 and h[i] >= s)
            if hit or i == n - 1:
                x = s if hit else c[i]
                pnl += d * (x - e) / e * MARGIN * LEVERAGE
                ntr += 1
                pos = None
            continue
        hm = bars[i]["hm"]
        if hm < 1000 or hm >= 1530:
            continue
        side = 1 if c[i] > vw[i - 1] else -1
        for k, v in enumerate(levels + [vw[i - 1]]):
            if i - last[k] < 3:
                continue
            if side == 1 and l[i] <= v + 0.5 * atr[i] and c[i] > v and c[i] > o[i] and c[i - 1] > v:
                pos = (1, c[i], c[i] - 3 * atr[i]); last[k] = i; break
            if side == -1 and h[i] >= v - 0.5 * atr[i] and c[i] < v and c[i] < o[i] and c[i - 1] < v:
                pos = (-1, c[i], c[i] + 3 * atr[i]); last[k] = i; break
    return pnl, ntr, atr[-1]


def sessions(m5: list[dict]) -> dict[str, dict]:
    """Group 5-minute bars into per-day {rth: [...], pmh, pml}."""
    days: dict[str, dict] = {}
    for b in m5:
        t = datetime.fromisoformat(b["t"].replace("Z", "+00:00")).astimezone(NY)
        d = t.date().isoformat()
        hm = t.hour * 100 + t.minute
        day = days.setdefault(d, {"rth": [], "pmh": None, "pml": None})
        if 400 <= hm < 930:
            day["pmh"] = max(day["pmh"] or b["h"], b["h"]); day["pml"] = min(day["pml"] or b["l"], b["l"])
        elif 930 <= hm < 1600:
            day["rth"].append({**b, "hm": hm})
    return days


def run_validate(daily: dict[str, list[dict]], m5_loader) -> dict:
    feats = {s: features(b) for s, b in daily.items()}
    last_ok = {s: f[-1] for s, f in feats.items() if f and f[-1] and f[-1]["price"] >= MIN_PRICE}
    liquid = sorted(last_ok, key=lambda s: -last_ok[s]["usd"])[:VALIDATE_STOCKS]
    for s in ALWAYS:
        if s in daily and s not in liquid:
            liquid.append(s)
    rows = []
    for k, s in enumerate(liquid):
        f_by_day = {r["d"]: r for r in feats[s] if r}
        dates = sorted(f_by_day)
        days = sessions(m5_loader(s))
        prev, atr = None, None
        for d in sorted(days):
            day = days[d]
            if len(day["rth"]) < 60:
                continue
            lv = [day["pmh"], day["pml"]] + ([prev["h"], prev["l"], prev["c"]] if prev else [])
            pnl, n, atr = bot_day(day["rth"], [x for x in lv if x], atr)
            prev = {"h": max(b["h"] for b in day["rth"]), "l": min(b["l"] for b in day["rth"]), "c": day["rth"][-1]["c"]}
            known = [x for x in dates if x < d]           # fingerprint from BEFORE the day
            if not known:
                continue
            fr = f_by_day[known[-1]]
            rows.append({"t": s, "d": d, "pnl": pnl, "n": n, "rng10": fr["rng10"], "eff10": fr["eff10"],
                         "relvol": fr["relvol"], "usd": fr["usd"]})
        if k % 10 == 0:
            print(f"  {k + 1}/{len(liquid)} {s}", flush=True)
    # one score per stock per week, from the fingerprint known on that week's first day
    weeks: dict[tuple, dict] = {}
    for r in rows:
        wk = date.fromisoformat(r["d"]).isocalendar()[:2]
        w = weeks.setdefault((wk, r["t"]), {"wk": f"{wk[0]}-W{wk[1]:02d}", "t": r["t"], "pnl": 0.0, "n": 0, "days": 0,
                                            "rng10": r["rng10"], "eff10": r["eff10"], "relvol": r["relvol"], "usd": r["usd"]})
        w["pnl"] += r["pnl"]; w["n"] += r["n"]; w["days"] += 1
    by_wk = defaultdict(list)
    for w in weeks.values():
        by_wk[w["wk"]].append(w)
    for wk, ws in by_wk.items():
        sc = score({w["t"]: {"price": 999, "usd": 1e12, **w} for w in ws})
        order = sorted(ws, key=lambda w: sc.get(w["t"], 0))
        for i, w in enumerate(order):
            w["bucket"] = min(4, int(5 * i / len(order)))
            w["score"] = round(sc.get(w["t"], 0), 1)
    allw = [w for ws in by_wk.values() for w in ws if "bucket" in w]
    buckets = []
    for b in range(5):
        ws = [w for w in allw if w["bucket"] == b]
        if ws:
            buckets.append({"bucket": b, "stock_weeks": len(ws), "avg_usd": round(sum(w["pnl"] for w in ws) / len(ws), 1),
                            "green": round(sum(w["pnl"] > 0 for w in ws) / len(ws), 3),
                            "trades_per_week": round(sum(w["n"] for w in ws) / len(ws), 2)})
    # also: does each fingerprint piece alone help? top vs bottom fifth by that piece
    single = {}
    for k in WEIGHTS:
        hi, lo = [], []
        for ws in by_wk.values():
            o = sorted(ws, key=lambda w: w[k])
            cut = max(1, len(o) // 5)
            lo += o[:cut]; hi += o[-cut:]
        single[k] = {"top_fifth_avg_usd": round(sum(w["pnl"] for w in hi) / max(1, len(hi)), 1),
                     "bottom_fifth_avg_usd": round(sum(w["pnl"] for w in lo) / max(1, len(lo)), 1)}
    res = {"generated": datetime.now(timezone.utc).isoformat(timespec="minutes"), "stocks": len(liquid),
           "stock_weeks": len(allw), "weeks": len(by_wk), "buckets": buckets, "single_feature": single,
           "bot": "pullback to level on VWAP side, 3 ATR stop, hold to close, 1 trade at a time, $2000 x 5, 5-min bars",
           "note": "bucket 0 = least SNDK-like, 4 = most. Fingerprint from the day before each week starts."}
    lines = [f"SNDK-mode honesty check: {len(liquid)} stocks, {len(allw)} stock-weeks over {len(by_wk)} weeks",
             "bot $ per stock-week by score fifth (0 = least SNDK-like, 4 = most):"]
    for b in buckets:
        lines.append(f"  {b['bucket']}: {b['avg_usd']:+8.1f} $/wk  green {b['green']:.0%}  "
                     f"{b['trades_per_week']:.1f} trades/wk  ({b['stock_weeks']} stock-weeks)")
    lines.append("each piece alone, top fifth vs bottom fifth ($/wk):")
    for k, v in single.items():
        lines.append(f"  {k}: {v['top_fifth_avg_usd']:+.1f} vs {v['bottom_fifth_avg_usd']:+.1f}")
    msg = "\n".join(lines)
    print(msg)
    summary("```\n" + msg + "\n```")
    ntfy(msg)
    return res


# ===================================================================== demo data (offline smoke test)
def demo_daily(symbols: list[str], n: int = 120) -> dict[str, list[dict]]:
    rnd = random.Random(7)
    out = {}
    start = date(2026, 6, 1)
    for s in symbols:
        p, bars, d = 50 + rnd.random() * 200, [], start
        vol = 0.01 + rnd.random() * 0.05
        drift = rnd.choice([-1, 1]) * rnd.random() * 0.004
        while len(bars) < n:
            d += timedelta(days=1)
            if d.weekday() >= 5:
                continue
            o = p; c = p * (1 + drift + rnd.gauss(0, vol)); hi = max(o, c) * (1 + abs(rnd.gauss(0, vol / 2)))
            lo = min(o, c) * (1 - abs(rnd.gauss(0, vol / 2)))
            bars.append({"t": d.isoformat() + "T04:00:00Z", "o": o, "h": hi, "l": lo, "c": c, "v": 5e6 + rnd.random() * 1e7})
            p = c
        out[s] = bars
    return out


def demo_m5(daily_bars: list[dict]):
    rnd = random.Random(3)
    out = []
    for b in daily_bars[-40:]:
        d = date.fromisoformat(b["t"][:10])
        p = b["o"]
        for k in range(78):
            t = datetime(d.year, d.month, d.day, 9, 30, tzinfo=NY) + timedelta(minutes=5 * k)
            c = p * (1 + rnd.gauss(0, 0.003))
            out.append({"t": t.astimezone(timezone.utc).isoformat().replace("+00:00", "Z"), "o": p,
                        "h": max(p, c) * 1.001, "l": min(p, c) * 0.999, "c": c, "v": 1e5})
            p = c
    return out


# ===================================================================== main
def main() -> None:
    OUT.mkdir(parents=True, exist_ok=True)
    demo = "--demo" in sys.argv
    today = datetime.now(NY).date()
    end = (datetime.now(timezone.utc) - timedelta(minutes=20)).strftime("%Y-%m-%dT%H:%M:%SZ")   # SIP: no data newer than 15 min on this plan
    syms = tickers()
    if demo:
        syms = syms[:40] + ALWAYS
        daily = demo_daily(syms)
        global MIN_USD_VOL
        MIN_USD_VOL = 0
    else:
        print(f"{len(syms)} tickers, daily bars...", flush=True)
        daily = dict(fetch(syms, "1Day", (today - timedelta(days=500)).isoformat(), end))
        daily = {s: b for s, b in daily.items() if len(b) >= 60}
    if "--validate" in sys.argv:
        if demo:
            loader = lambda s: demo_m5(daily[s])
        else:
            start = (today - timedelta(days=int(VALIDATE_DAYS * 1.45))).isoformat()
            loader = lambda s: fetch([s], "5Min", start, end).get(s, [])
        res = run_validate(daily, loader)
        (OUT / "validate.json").write_text(json.dumps(res, indent=1))
    else:
        res = run_scan(daily)
        (OUT / "scan.json").write_text(json.dumps(res, indent=1))


if __name__ == "__main__":
    main()
