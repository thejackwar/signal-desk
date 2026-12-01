"""VWAP + CVD morning setups: backtest of the signals Giacomo wants as live Terminal alerts.

The goal (27 Nov 2026): from ~15:45-16:00 Italian time (15-30 minutes after the US open) get told when a
setup is forming on an S&P 100 stock, instead of scanning the market by hand. Before building the live
alert, this tests which setups actually work.

Exact rules tested here (signals on 5-minute candles built from 1-minute bars):
  Universe    S&P 100 and S&P 500 (current members), the last month (WINDOW_FROM, default 2026-10-28).
  CVD         every stock. Buy/sell is decided the way ATAS does it on dxFeed: a trade at or above the ask
              (NBBO at that moment) is a buy, at or below the bid a sell, inside the spread it doesn't count.
              Every venue (dark pools included); auction, cross and odd-condition prints left out.
              Checked on SNDK 27 Nov 2026 against an ATAS chart (engine/cvd_compare.py): same shape.
              CVD = running sum of buy volume - sell volume since 09:30.
  VWAP        session VWAP from 09:30: sum(bar vwap x volume) / sum(volume).
  Window      a signal can fire on a 5-minute candle closing between 09:45 and 11:30 New York
              (15:45-17:30 Italy). One trade per setup, per stock, per day (the first signal).
  Setups
    reclaim     LONG. At least 3 of the previous 6 candles closed under VWAP, the previous one too, and this
                one closes back above it. Stop just under the lowest low of the last 6 candles.
                CVD agrees if CVD rose over the last 3 candles.
    rejection   SHORT. The previous 2 candles closed under VWAP, this one reaches up to VWAP (high within
                0.05%) but closes under it. Stop just above the highest high of the last 3 candles.
                CVD agrees if CVD fell over the last 3 candles.
    divergence  (CVD pilot only) SHORT when a candle makes a new session high but CVD is lower than at the
                previous session high (set at least 3 candles earlier); LONG for the mirror at a new low.
                Stop just beyond the new extreme.
    drive       The opening drive, as a stand-in for "CVD as a filter on my open strategies": if the first
                15 minutes moved at least 0.5%, trade in that direction at the 09:45 close. Stop beyond the
                first 15 minutes' range. CVD agrees if CVD over those 15 minutes has the same sign.
  Filters     "all" (every signal), "cvd" (only when CVD agrees), "anti" (only when it disagrees) - the
              last two exist only for the pilot, which is also reported as "all" for a fair comparison.
    reclaim_cap the reclaim with the stop no more than 1% below the entry (STOP_CAP).
  Filters     vw = VWAP itself flat or rising over the last 3 candles (falling for the rejection).
              Top 5 a day = only the 5 signals with the highest first-15-minute relative volume.
  Target      1R, 2R (default) or 3R (R = entry to stop).
  Time exit   12:00 New York (default) or the 15:55 close.
  Exit rules  1-minute bars; stop first if one bar hits both (cautious); a gap through a level fills at the
              bar's open.
  Costs       none (fees and spread are added once the broker is chosen).

Data: Alpaca SIP 1-minute bars (split adjusted), SIP trades and NBBO quotes (Algo Trader Plus). Current
members only (survivorship bias). The slow part (trades + quotes) runs as --fetch shards in parallel and is
cached per stock and day in research/vwapcvd/cvd/, so later runs only fetch new days.

    python engine/vwap_cvd.py --fetch --shard 0 --shards 20   # CVD cache for 1/20 of the stock-days
    python engine/vwap_cvd.py --universe sp100                # backtest from bars + the CVD cache
    python engine/vwap_cvd.py --demo                          # synthetic data, writes /tmp/vwapcvd-demo.json
Output: research/vwapcvd/<universe>/backtest.json and report.md (not on the website).
"""
from __future__ import annotations

import argparse
import bisect
import gzip
import json
import math
import os
import random
import sys
import threading
import time
import urllib.error
import urllib.parse
import urllib.request
from collections import defaultdict, deque
from array import array
from concurrent.futures import ProcessPoolExecutor, ThreadPoolExecutor, as_completed
from datetime import datetime, timedelta, timezone
from pathlib import Path
from zoneinfo import ZoneInfo

ROOT = Path(__file__).resolve().parent.parent
OUT_DIR = ROOT / "research" / "vwapcvd"
CACHE_DIR = OUT_DIR / "cvd"
# Later window (1 Dec 2026, for engine/ai_scalp.py): CVD 11:30-13:00 New York for the AI scalp basket, cached in
# research/vwapcvd/cvd_late/ (minutes 690-779). load_cache() merges both folders. CVD_LATE=1 makes --fetch fill it.
LATE_DIR = OUT_DIR / "cvd_late"
LATE = os.environ.get("CVD_LATE") == "1"
WINDOW_FROM = os.environ.get("WINDOW_FROM", "2026-10-28")
WARM_DAYS = 22                         # sessions before the window, for the relative-volume filter
NY = ZoneInfo("America/New_York")
API = "https://data.alpaca.markets/v2/stocks/"
FROM = "2021-01-04"
CVD_FROM = os.environ.get("CVD_FROM", "2025-06-01")
PILOT = ["AAPL", "MSFT", "NVDA", "AMZN", "META", "TSLA", "GOOGL", "AMD", "AVGO", "NFLX"]
COST = 0.0
TICK = 0.0005
SIG_FIRST, SIG_LAST = 585, 690          # 5-minute candle CLOSE times, minutes after midnight NY (09:45-11:30)
CVD_END = 690                          # trades and quotes are fetched 09:30-11:30 (last signal)
EXITS = {"1200": 720, "eod": 955}
TPS = ["1", "2", "3"]
SETUPS = ["reclaim", "reclaim_cap", "rejection", "divergence", "drive"]
STOP_CAP = 0.01                        # reclaim_cap: stop at most 1% from the entry
DEFAULT = {"tp": "2", "exit": "1200"}
# W avg price, Z/U/T out of sequence or extended, 4/7/9/C/G/H/P/V special, O/Q/X/5/6/M auction and cross
# prints (the opening cross is huge and has no buyer/seller side - it swamped CVD before this was excluded)
# Off-exchange prints (venue D: dark pools, retail wholesalers) are left out of CVD: retail buys filled at a
# sub-penny under the ask look like downticks, which dragged tick-rule CVD down all morning.
LIT_ONLY = os.environ.get("CVD_LIT_ONLY", "1") == "1"
SKIP_COND = {"W", "Z", "4", "7", "9", "C", "G", "H", "P", "T", "U", "V", "O", "Q", "X", "5", "6", "M"}


# ===================================================================== data
class Limiter:
    """Free Alpaca plan: 200 requests a minute. Stay a little under it across threads."""
    def __init__(self, per_min: int):
        self.gap, self.next, self.lock = 60.0 / per_min, 0.0, threading.Lock()

    def wait(self):
        with self.lock:
            now = time.monotonic()
            t = max(now, self.next)
            self.next = t + self.gap
        time.sleep(max(0.0, t - now))


LIMIT = Limiter(int(os.environ.get("ALPACA_RPM", "190")))


def _get(path: str, params: dict) -> dict:
    key, sec = os.environ["ALPACA_KEY_ID"], os.environ["ALPACA_SECRET_KEY"]
    req = urllib.request.Request(API + path + "?" + urllib.parse.urlencode(params),
                                 headers={"APCA-API-KEY-ID": key, "APCA-API-SECRET-KEY": sec,
                                          "Accept-Encoding": "gzip"})
    for attempt in range(8):
        LIMIT.wait()
        try:
            r = urllib.request.urlopen(req, timeout=90)
            raw = r.read()
            if r.headers.get("Content-Encoding") == "gzip":
                raw = gzip.decompress(raw)
            return json.loads(raw)
        except (urllib.error.HTTPError, urllib.error.URLError, TimeoutError) as e:
            code = getattr(e, "code", 0)
            if code in (0, 429, 500, 502, 503, 504) and attempt < 7:
                time.sleep(4 * (attempt + 1))
                continue
            raise
    return {}


def pages(path: str, field: str, sym: str, params: dict):
    """One symbol, page by page (so a million quotes never sit in memory as dicts)."""
    params = dict(params, symbols=sym)
    while True:
        js = _get(path, params)
        yield (js.get(field) or {}).get(sym, [])
        if not js.get("next_page_token"):
            return
        params["page_token"] = js["next_page_token"]


def paged(path: str, field: str, params: dict) -> dict[str, list]:
    out: dict[str, list] = defaultdict(list)
    params = dict(params)
    while True:
        js = _get(path, params)
        for s, rows in (js.get(field) or {}).items():
            out[s].extend(rows)
        if not js.get("next_page_token"):
            return out
        params["page_token"] = js["next_page_token"]


def utc(d: str, hhmm: str) -> str:
    return (datetime.fromisoformat(f"{d}T{hhmm}").replace(tzinfo=NY).astimezone(timezone.utc)
            .strftime("%Y-%m-%dT%H:%M:%SZ"))


def minute(t: str) -> tuple[str, int]:
    x = datetime.fromisoformat(t.replace("Z", "+00:00")).astimezone(NY)
    return x.date().isoformat(), x.hour * 60 + x.minute


def load_sp100() -> list[str]:
    return sorted(l.strip().replace("-", ".") for l in (ROOT / "engine" / "tickers.txt").read_text().splitlines()
                  if l.strip() and not l.startswith("#"))


def day_bars(syms: list[str], d: str) -> dict[str, list[tuple]]:
    """1-minute regular-session bars: (minute, o, h, l, c, v, vw)."""
    end = min(datetime.fromisoformat(utc(d, "16:00").replace("Z", "+00:00")),
              datetime.now(timezone.utc) - timedelta(minutes=20)).strftime("%Y-%m-%dT%H:%M:%SZ")
    raw = paged("bars", "bars", {"symbols": ",".join(syms), "timeframe": "1Min", "start": utc(d, "09:30"),
                                  "end": end, "limit": "10000", "adjustment": "split", "feed": "sip"})
    out = {}
    for s, rows in raw.items():
        bars = []
        for b in rows:
            dd, m = minute(b["t"])
            if dd == d and 570 <= m < 960 and b.get("v"):
                bars.append((m, b["o"], b["h"], b["l"], b["c"], b["v"], b.get("vw") or b["c"]))
        out[s] = bars
    return out


def _sec(t: str) -> int:
    """'2026-11-27T14:30:01.123456789Z' -> nanoseconds since UTC midnight (fast, no datetime)."""
    frac = t[20:-1] if len(t) > 20 else ""
    return ((int(t[11:13]) * 60 + int(t[14:16])) * 60 + int(t[17:19])) * 1_000_000_000 + int((frac + "000000000")[:9] or 0)


def day_cvd(sym: str, d: str, end_hm: str = "11:30", start_hm: str = "09:30") -> dict[int, float]:
    """Per minute 09:30-11:30: volume at/above the ask - volume at/below the bid (NBBO when the trade printed),
    every venue, auction/odd prints left out. Matches ATAS on dxFeed (see the module notes)."""
    start, end = utc(d, start_hm), utc(d, end_hm)
    u = datetime.fromisoformat(utc(d, "09:30").replace("Z", "+00:00"))
    off = u.hour * 60 + u.minute - 570                                                 # UTC minus NY, in minutes
    qt, qb, qa = array("q"), array("d"), array("d")
    lb = la = 0.0
    h, mm = divmod(int(start_hm[:2]) * 60 + int(start_hm[3:]) - 1, 60)          # quotes from one minute earlier
    for rows in pages("quotes", "quotes", sym, {"start": utc(d, f"{h:02d}:{mm:02d}"), "end": end,
                                                "limit": "10000", "feed": "sip"}):
        for q in rows:
            b, a = q.get("bp") or 0.0, q.get("ap") or 0.0
            if b <= 0 or a <= 0 or a < b or (b == lb and a == la):
                continue
            qt.append(_sec(q["t"])); qb.append(b); qa.append(a)
            lb, la = b, a
    delta: dict[int, float] = defaultdict(float)
    for rows in pages("trades", "trades", sym, {"start": start, "end": end, "limit": "10000", "feed": "sip"}):
        for tr in rows:
            if SKIP_COND & set(tr.get("c") or ()):
                continue
            ns = _sec(tr["t"])
            i = bisect.bisect_right(qt, ns) - 1
            if i < 0:
                continue
            p = tr["p"]
            sd = 1 if p >= qa[i] else -1 if p <= qb[i] else 0
            if sd:
                delta[ns // 60_000_000_000 - off] += sd * tr["s"]
    return dict(delta)


def trading_days() -> list[str]:
    now = (datetime.now(timezone.utc) - timedelta(minutes=20)).strftime("%Y-%m-%dT%H:%M:%SZ")
    rows = paged("bars", "bars", {"symbols": "SPY", "timeframe": "1Day", "start": FROM + "T00:00:00Z",
                                   "end": now, "limit": "10000", "adjustment": "split", "feed": "sip"})["SPY"]
    return [b["t"][:10] for b in rows]


# ===================================================================== signals
def five_min(bars: list[tuple], delta: dict[int, float] | None):
    """5-minute candles with VWAP and CVD at each close. Returns list of dicts + 1-minute bars."""
    pv = vol = cvd = 0.0
    out, cur = [], None
    for m, o, h, l, c, v, vw in bars:
        pv += vw * v
        vol += v
        if delta is not None:
            cvd += delta.get(m, 0.0)
        k = (m - 570) // 5
        if cur is None or cur["k"] != k:
            if cur:
                out.append(cur)
            cur = {"k": k, "o": o, "h": h, "l": l}
        cur["h"], cur["l"] = max(cur["h"], h), min(cur["l"], l)
        cur.update(c=c, vwap=pv / vol, cvd=cvd, end=570 + 5 * k + 5)
    if cur:
        out.append(cur)
    return out


def signals(B: list[dict], has_cvd: bool) -> list[dict]:
    """First signal of each setup: {setup, side, entry, stop, at (minute), cvd (True/False/None)}."""
    got: dict[str, dict] = {}

    def add(name, side, entry, stop, at, ok, vw=None):
        if name in got:
            return
        if (side > 0 and stop >= entry) or (side < 0 and stop <= entry) or abs(entry - stop) < entry * 0.0005:
            return
        got[name] = {"setup": name, "side": side, "entry": entry, "stop": stop, "at": at,
                     "cvd": ok if has_cvd else None, "vw": vw}

    for i, b in enumerate(B):
        if b["end"] > SIG_LAST:
            break
        if b["end"] < SIG_FIRST:
            continue
        # opening drive at the 09:45 close (i == 2)
        if b["end"] == 585 and i == 2 and B[0]["k"] == 0:
            mv = b["c"] / B[0]["o"] - 1
            if abs(mv) >= 0.005:
                side = 1 if mv > 0 else -1
                stop = (min(x["l"] for x in B[:3]) * (1 - TICK) if side > 0 else max(x["h"] for x in B[:3]) * (1 + TICK))
                add("drive", side, b["c"], stop, b["end"], (b["cvd"] > 0) == (side > 0))
        if i >= 6:
            prev = B[i - 6:i]
            slope = b["cvd"] - B[i - 3]["cvd"]
            if (b["c"] > b["vwap"] and B[i - 1]["c"] < B[i - 1]["vwap"]
                    and sum(x["c"] < x["vwap"] for x in prev) >= 3):
                st = min(x["l"] for x in B[i - 5:i + 1]) * (1 - TICK)
                vw_up = b["vwap"] >= B[i - 3]["vwap"]            # VWAP flat or rising over the last 3 candles
                add("reclaim", 1, b["c"], st, b["end"], slope > 0, vw_up)
                add("reclaim_cap", 1, b["c"], max(st, b["c"] * (1 - STOP_CAP)), b["end"], slope > 0, vw_up)
            if (b["c"] < b["vwap"] and b["h"] >= b["vwap"] * (1 - 0.0005)
                    and B[i - 1]["c"] < B[i - 1]["vwap"] and B[i - 2]["c"] < B[i - 2]["vwap"]):
                add("rejection", -1, b["c"], max(x["h"] for x in B[i - 2:i + 1]) * (1 + TICK), b["end"], slope < 0,
                    b["vwap"] <= B[i - 3]["vwap"])
        if has_cvd and i >= 4:
            hs = [x["h"] for x in B[:i]]
            ls = [x["l"] for x in B[:i]]
            p = max(range(i), key=lambda j: hs[j])
            if b["h"] > hs[p] and p <= i - 3 and b["cvd"] < B[p]["cvd"] and b["c"] < b["h"]:
                add("divergence", -1, b["c"], b["h"] * (1 + TICK), b["end"], True)
            q = min(range(i), key=lambda j: ls[j])
            if b["l"] < ls[q] and q <= i - 3 and b["cvd"] > B[q]["cvd"] and b["c"] > b["l"]:
                add("divergence", 1, b["c"], b["l"] * (1 - TICK), b["end"], True)
    return list(got.values())


def simulate(sig: dict, bars: list[tuple], tp: str, ex: str) -> dict | None:
    e, s, side = sig["entry"], sig["stop"], sig["side"]
    risk = abs(e - s)
    tgt = e + side * float(tp) * risk
    last = EXITS[ex]
    out, why = None, "time"
    for m, o, h, l, c, v, vw in bars:
        if m < sig["at"]:
            continue
        if m >= last:
            out = o
            break
        hit_s = l <= s if side > 0 else h >= s
        hit_t = h >= tgt if side > 0 else l <= tgt
        if hit_s:
            gap = o < s if side > 0 else o > s
            out, why = (o if gap else s), "stop"
            break
        if hit_t:
            gap = o > tgt if side > 0 else o < tgt
            out, why = (o if gap else tgt), "target"
            break
        out = c
    if out is None:
        return None
    pct = side * (out / e - 1) - 2 * COST
    return {"r": round(side * (out - e) / risk, 3), "pct": round(pct * 100, 3), "why": why}


# ===================================================================== stats
def stats(rows: list[dict]) -> dict:
    if not rows:
        return {"n": 0}
    pct = [r["pct"] for r in rows]
    rs = [r["r"] for r in rows]
    wins = [p for p in pct if p > 0]
    loss = [-p for p in pct if p <= 0]
    mean = sum(pct) / len(pct)
    sd = math.sqrt(sum((p - mean) ** 2 for p in pct) / max(1, len(pct) - 1))
    years = defaultdict(list)
    for r in rows:
        years[r["d"][:4]].append(r["pct"])
    return {"n": len(rows), "win": round(100 * len(wins) / len(pct), 1), "avg_pct": round(mean, 3),
            "avg_r": round(sum(rs) / len(rs), 3), "pf": round(sum(wins) / sum(loss), 2) if sum(loss) else None,
            "t": round(mean / (sd / math.sqrt(len(pct))), 2) if sd else None,
            "by_year": {y: {"n": len(v), "avg_pct": round(sum(v) / len(v), 3)} for y, v in sorted(years.items())}}


# ===================================================================== demo
def demo_bars(syms, d):
    rnd = random.Random(hash((d, "b")))
    out = {}
    for s in syms:
        p, bars = 100 + rnd.random() * 50, []
        for m in range(570, 960):
            o = p
            p *= 1 + rnd.gauss(0, 0.0012)
            h, l = max(o, p) * (1 + abs(rnd.gauss(0, 0.0004))), min(o, p) * (1 - abs(rnd.gauss(0, 0.0004)))
            bars.append((m, o, h, l, p, rnd.randint(1000, 50000), (o + p) / 2))
        out[s] = bars
    return out


def demo_cvd(bars):
    rnd = random.Random(len(bars))
    return {m: (c - o) * 1e5 + rnd.gauss(0, 2000) for m, o, h, l, c, v, vw in bars if m < CVD_END}


# ===================================================================== CVD cache
def load_list(universe: str) -> list[str]:
    f = ROOT / "engine" / ("tickers500.txt" if universe == "sp500" else "tickers.txt")
    return sorted({l.split("#")[0].strip().replace("-", ".") for l in f.read_text().splitlines()} - {""})


def load_cache(only_late: bool = False) -> dict[str, dict[int, float]]:
    out: dict[str, dict[int, float]] = {}
    dirs = [LATE_DIR] if only_late else [CACHE_DIR, LATE_DIR]
    for f in sorted(x for d in dirs for x in d.glob("*.json.gz")):
        for k, v in json.loads(gzip.decompress(f.read_bytes())).items():
            out.setdefault(k, {}).update({int(m): x for m, x in v.items()})
    return out


def ai_basket() -> list[str]:
    js = json.loads((ROOT / "engine" / "themes.json").read_text())
    return sorted(next(v for k, v in js.items() if k.startswith("AI")).split())


def _fetch_one(job: tuple[str, str]):
    s, d = job
    try:
        return f"{s}|{d}", (day_cvd(s, d, "13:00", "11:30") if LATE else day_cvd(s, d)), None
    except Exception as e:                       # noqa: BLE001 - one bad stock-day must not stop the shard
        return f"{s}|{d}", None, str(e)[:200]


def fetch(shard: int, shards: int) -> None:
    t0 = time.time()
    days = [d for d in trading_days() if d >= WINDOW_FROM]
    syms = ai_basket() if LATE else sorted(set(load_list("sp500")) | set(load_list("sp100")))
    have = load_cache(only_late=True) if LATE else {k: v for k, v in load_cache().items() if min(v, default=0) < 690}
    jobs = [(s, d) for d in days for s in syms][shard::shards]
    todo = [j for j in jobs if f"{j[0]}|{j[1]}" not in have]
    print(f"shard {shard}/{shards}: {len(days)} sessions {days[0]}..{days[-1]}, {len(jobs)} stock-days, "
          f"{len(todo)} to fetch", flush=True)
    cdir = LATE_DIR if LATE else CACHE_DIR
    cdir.mkdir(parents=True, exist_ok=True)
    out_f = cdir / f"{os.environ.get('RUN_TAG', datetime.now(timezone.utc).strftime('%Y%m%d%H%M'))}-{shard:02d}.json.gz"
    got: dict[str, dict] = {}
    budget = float(os.environ.get("MAX_SECONDS", "19000"))

    def save():
        if got:
            out_f.write_bytes(gzip.compress(json.dumps(got, separators=(",", ":")).encode()))

    errors = 0
    with ProcessPoolExecutor(max_workers=int(os.environ.get("CVD_PROCS", "8"))) as pool:
        futs = [pool.submit(_fetch_one, j) for j in todo]
        for n, f in enumerate(as_completed(futs), 1):
            key, delta, err = f.result()
            if err:
                errors += 1
                print(f"  {key}: {err}", flush=True)
            else:
                got[key] = {str(m): v for m, v in delta.items()}
            if n % 100 == 0:
                save()
                print(f"  {n}/{len(todo)} done ({time.time() - t0:.0f}s)", flush=True)
            if time.time() - t0 > budget:
                print("  time budget reached - the rest is fetched by the next run", flush=True)
                for x in futs:
                    x.cancel()
                break
    save()
    print(f"shard {shard}: {len(got)} stock-days saved, {errors} errors, {time.time() - t0:.0f}s", flush=True)


# ===================================================================== backtest
FILTERS = {"all": lambda r: True, "cvd": lambda r: r["cvd"] is True, "anti": lambda r: r["cvd"] is False,
           "mkt": lambda r: r["mkt"] is True, "inplay": lambda r: r["inplay"],
           "cvd+mkt": lambda r: r["cvd"] is True and r["mkt"] is True,
           "cvd+inplay": lambda r: r["cvd"] is True and r["inplay"],
           "mkt+inplay": lambda r: r["mkt"] is True and r["inplay"],
           "vw": lambda r: r.get("vw") is True, "mkt+vw": lambda r: r["mkt"] is True and r.get("vw") is True}


def main() -> None:
    ap = argparse.ArgumentParser()
    ap.add_argument("--demo", action="store_true")
    ap.add_argument("--check", action="store_true", help="check the keys get recent SIP data and the rate limit")
    ap.add_argument("--fetch", action="store_true", help="fill the CVD cache (one shard)")
    ap.add_argument("--shard", type=int, default=0)
    ap.add_argument("--shards", type=int, default=1)
    ap.add_argument("--universe", default="sp100", choices=["sp100", "sp500"])
    a = ap.parse_args()
    t0 = time.time()
    if a.check:
        key, sec = os.environ["ALPACA_KEY_ID"], os.environ["ALPACA_SECRET_KEY"]
        now = datetime.now(timezone.utc)
        q = {"symbols": "AAPL", "timeframe": "1Min", "start": (now - timedelta(days=4)).strftime("%Y-%m-%dT%H:%M:%SZ"),
             "end": now.strftime("%Y-%m-%dT%H:%M:%SZ"), "limit": "5", "feed": "sip", "sort": "desc"}
        req = urllib.request.Request(API + "bars?" + urllib.parse.urlencode(q),
                                     headers={"APCA-API-KEY-ID": key, "APCA-API-SECRET-KEY": sec})
        try:
            r = urllib.request.urlopen(req, timeout=30)
            print("recent SIP data: OK - paid plan active; rate limit", r.headers.get("X-RateLimit-Limit"), "/min")
        except urllib.error.HTTPError as e:
            print("recent SIP data: REFUSED", e.code, e.read()[:200], "limit", e.headers.get("X-RateLimit-Limit"))
        return
    if a.fetch:
        fetch(a.shard, a.shards)
        return

    if a.demo:
        syms = load_list("sp100")[:12]
        days = [(datetime(2026, 9, 1) + timedelta(days=k)).date().isoformat() for k in range(0, 90)]
        days = [d for d in days if datetime.fromisoformat(d).weekday() < 5]
        win, cache = days[WARM_DAYS], {}
    else:
        syms = load_list(a.universe)
        days, win = trading_days(), WINDOW_FROM
        cache = load_cache()
    i0 = next((i for i, d in enumerate(days) if d >= win), len(days))
    days = days[max(0, i0 - WARM_DAYS):]
    print(f"{a.universe}: {len(syms)} stocks, window {win}..{days[-1]} (+{min(i0, WARM_DAYS)} warm-up sessions), "
          f"{len(cache)} stock-days of CVD cached", flush=True)

    trades: list[dict] = []
    hist15: dict[str, deque] = defaultdict(lambda: deque(maxlen=20))
    prev_close: dict[str, float] = {}
    cov = [0, 0]                                 # stock-days in the window with / without CVD
    for d in days:
        live = d >= win
        try:
            bars = demo_bars(syms, d) if a.demo else {}
            if not a.demo:
                for j in range(0, len(syms), 100):
                    bars.update(day_bars(syms[j:j + 100] + ([] if j else ["SPY"]), d))
        except Exception as e:                   # noqa: BLE001
            print(f"  {d}: skipped ({e})", flush=True)
            continue
        spy = bars.pop("SPY", None) or (bars.get(syms[0]) if a.demo else None)
        spy_up = {b["end"]: b["c"] > b["vwap"] for b in five_min(spy, None)} if spy else {}
        for s, bb in bars.items():
            if len(bb) < 60 or bb[0][0] != 570:
                continue
            v15 = sum(b[5] for b in bb if b[0] < 585)
            h = hist15[s]
            rvol = v15 / (sum(h) / len(h)) if len(h) >= 10 and sum(h) else None
            gap = bb[0][1] / prev_close[s] - 1 if s in prev_close else None
            inplay = (rvol is not None and rvol >= 1.5) or (gap is not None and abs(gap) >= 0.02)
            h.append(v15)
            if bb[-1][0] >= 950:
                prev_close[s] = bb[-1][4]
            if not live:
                continue
            cv = demo_cvd(bb) if a.demo else cache.get(f"{s}|{d}")
            cov[cv is None] += 1
            B = five_min(bb, cv)
            for sig in signals(B, cv is not None):
                up = spy_up.get(sig["at"])
                row = {"s": s, "d": d, "setup": sig["setup"], "side": sig["side"], "at": sig["at"],
                       "cvd": sig["cvd"], "inplay": inplay,
                       "mkt": None if up is None else (up if sig["side"] > 0 else not up),
                       "rvol": round(rvol, 2) if rvol else None, "vw": sig.get("vw"), "res": {}}
                for tp in TPS:
                    for ex in EXITS:
                        r = simulate(sig, bb, tp, ex)
                        if r:
                            row["res"][f"{tp}|{ex}"] = r
                if row["res"]:
                    trades.append(row)
        if live:
            print(f"  {d}: {len(trades)} signals so far ({time.time() - t0:.0f}s)", flush=True)

    def pick(rows, key):
        return [{"d": r["d"], **r["res"][key]} for r in rows if key in r["res"]]

    last = days[-1]
    res = {"generated": datetime.now(timezone.utc).isoformat(timespec="minutes"), "universe": a.universe,
           "from": win, "to": last, "cvd_coverage": {"with": cov[0], "without": cov[1]},
           "default": DEFAULT, "tps": TPS, "exits": list(EXITS), "costs_pct_a_side": COST * 100,
           "rules": __doc__.split("Exact rules tested here")[1].split("Data:")[0].strip(), "setups": {}}
    name = {"sp100": "S&P 100", "sp500": "S&P 500"}[a.universe]
    lines = [f"# VWAP + CVD morning setups - {name} backtest ({res['generated']})", "",
             f"{name}, {win} to {last}. CVD (bid/ask rule) on {cov[0]} of {sum(cov)} stock-mornings. "
             f"Default: {DEFAULT['tp']}R target, exit {DEFAULT['exit']} NY. No costs.", "",
             "| Setup | Filter | Trades | Win % | Avg % | Avg R | PF | t |", "|---|---|---|---|---|---|---|---|"]
    dkey = f"{DEFAULT['tp']}|{DEFAULT['exit']}"
    for st in SETUPS:
        rows = [r for r in trades if r["setup"] == st]
        res["setups"][st] = {}
        for g, fn in FILTERS.items():
            if st == "divergence" and "cvd" in g or g == "anti" and st == "divergence":
                continue
            rr = [r for r in rows if fn(r)]
            res["setups"][st][g] = {key: stats(pick(rr, key)) for key in (f"{tp}|{ex}" for tp in TPS for ex in EXITS)}
            for side, nm in ((1, "long"), (-1, "short")):
                res["setups"][st][g][f"{dkey}|{nm}"] = stats(pick([r for r in rr if r["side"] == side], dkey))
            s0 = res["setups"][st][g][dkey]
            if s0.get("n"):
                lines.append(f"| {st} | {g} | {s0['n']} | {s0['win']} | {s0['avg_pct']} | "
                             f"{s0['avg_r']} | {s0['pf']} | {s0['t']} |")
    lines += ["", "Full grids (every target/exit, long/short) are in backtest.json.",
              "", "Filters: cvd = CVD agrees (rose over the last 3 candles for a long, fell for a short); anti = it "
              "disagrees; mkt = SPY on the trade's side of its VWAP; inplay = first-15-min volume >= 1.5x its 20-day "
              "average or a gap of 2%+."]
    # top N a day: only the N signals with the highest first-15-minute relative volume (known at 09:45)
    lines += ["", f"## Top 5 a day (highest first-15-min relative volume), {dkey}", "",
              "| Setup | Filter | Trades | Win % | Avg % | Avg R | PF | t |", "|---|---|---|---|---|---|---|---|"]
    res["top5"] = {}
    for st in SETUPS:
        for g in ("all", "mkt", "vw", "mkt+vw", "cvd+mkt"):
            fn, by = FILTERS[g], defaultdict(list)
            for r in trades:
                if r["setup"] == st and r["rvol"] and fn(r):
                    by[r["d"]].append(r)
            top = [r for d in by for r in sorted(by[d], key=lambda r: -r["rvol"])[:5]]
            s0 = stats(pick(top, dkey))
            res["top5"][f"{st}|{g}"] = s0
            if s0.get("n"):
                lines.append(f"| {st} | {g} | {s0['n']} | {s0['win']} | {s0['avg_pct']} | {s0['avg_r']} | "
                             f"{s0['pf']} | {s0['t']} |")
    out_dir = Path("/tmp/vwapcvd-demo") if a.demo else OUT_DIR / a.universe
    out_dir.mkdir(parents=True, exist_ok=True)
    (out_dir / "backtest.json").write_text(json.dumps(res, separators=(",", ":")))
    (out_dir / "trades.json.gz").write_bytes(gzip.compress(json.dumps(
        sorted(trades, key=lambda r: (r["d"], r["at"])), separators=(",", ":")).encode()))
    (out_dir / "report.md").write_text("\n".join(lines) + "\n")
    print("\n".join(lines), flush=True)
    print(f"done in {time.time() - t0:.0f}s", flush=True)


if __name__ == "__main__":
    main()
