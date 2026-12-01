"""Implied volatility that mean-reverts: two intraday tests (Giacomo, 2 Dec 2026).

Implied volatility (the move the options market prices in) is one of the few series that reliably comes back to
its normal level: fear spikes fade, calm periods end. Giacomo trades stocks intraday only, so this file tests the
two ways that can help him without holding options overnight.

Part A - VIX fade on SPY / QQQ (from 2021-01-04)
  Before the open, the VIX's previous close vs its own 20-day average (previous closes only, no look-ahead):
     spike = 15%+ above it, calm = 10%+ below it.
  At the open, VIXY (an ETF on short-term VIX futures; Alpaca has no index data, so it stands in for the VIX
  intraday): its 09:30 open vs its previous close, gap = 3%+ either way. Opening range = VIXY's 09:30-09:44 high/low.
  Trigger: the first 1-minute VIXY close below its opening-range low (fear starting to fade) between 09:45 and 11:29
  -> LONG the traded symbol at that minute's close. SHORT = mirror (first close above the range high).
  Rules (each on SPY and QQQ):
     vix    long on spike days, short on calm days
     gap    long when VIXY gapped up 3%+, short when it gapped down 3%+
     both   both conditions together
     any    the same trigger on EVERY day, no volatility condition: the control. If "vix"/"gap" are not better
            than "any", the implied-volatility part adds nothing.
  One trade per rule, side, symbol and day.

Part B - IV rank as a filter (from 2024-02, the start of Alpaca's option history)
  For every AI-basket stock (engine/ai_scalp.py) plus SPY and QQQ, a daily at-the-money 30-day implied vol:
  Alpaca daily option bars for the first monthly expiry 21+ days out, the strikes either side of the close, call and
  put, Black-Scholes implied vol from each closing price (engine/options_model.py), averaged and interpolated to the
  stock's close. Strikes are built from the usual strike grids (OCC symbols), contracts that never traded are skipped.
  IV rank for a day = where the PREVIOUS day's IV sits in its last 252 days (0 = lowest, 100 = highest; at least 60
  days needed). Buckets: low < 30, mid 30-70, high >= 70.
  Then: the AI-scalp trades already in research/ai_scalp/trades.json.gz and the Part A trades split by the stock's
  IV rank that morning, plus each stock's daily range by bucket (does high IV rank pick the days that move?).
  Also the mean reversion itself: half-life of the VIX and of each stock's IV (AR(1) on log IV).

Part C - "fear fading this morning" as a filter on the AI-scalp trades (2 Dec 2026)
  Every trade in research/ai_scalp/trades.json.gz gets VIXY's state at its entry, from 1-minute bars that closed
  BEFORE the entry (no look-ahead):
     vs_open   VIXY below its 09:30 open = fading, above = rising
     or_break  VIXY has closed below its 09:30-09:44 range low = fading, above its high = rising (and later the
               other way, the latest break counts), no break yet / before 09:45 = none
  A long "agrees" when fear is fading, a short when it is rising. Results by state, side and setup, and the first
  2/3 vs the last 1/3 of the sessions, so a filter that only worked by chance shows up.

Exits  Giacomo's rule, the same code as ai_scalp.py: $2,000 x 5 = $10,000 position, +$50 at any moment = win,
       -$100 = loss, else out at 15:55 (stop first if one bar hits both, a gap through a level fills at the open).
       Also his "let it run" version (ai_scalp.simulate_run, candles + room to the next level; floor +$50 / +$25),
       without the CVD check (no CVD cache before mid-2025).
Costs  none, as Giacomo asked.
Split  Part A: first 2/3 of the sessions in-sample, last 1/3 out-of-sample. Thresholds were fixed in advance
       (15% / 10% / 3%), not fitted; the sensitivity table only shows how much they matter.
Bias   VIXY is VIX futures, not the VIX itself (it lags a little on the day). IV from daily option closes: the last
       trade can be earlier than the stock's close, so single days are noisy; the rank smooths most of it.

    python engine/iv_revert.py            # needs ALPACA_KEY_ID / ALPACA_SECRET_KEY
    python engine/iv_revert.py --demo     # synthetic data, writes /tmp/iv_revert-demo/
    PART=a / b / c / ab ...               # run only some parts (default: all three)
Output: research/iv_revert/report.md, backtest.json, trades.json.gz, iv_history.csv.
"""
from __future__ import annotations

import argparse
import bisect
import csv
import gzip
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
from concurrent.futures import ThreadPoolExecutor
from datetime import date, datetime, timedelta, timezone
from pathlib import Path

sys.path.insert(0, str(Path(__file__).resolve().parent))
import vwap_cvd as V  # noqa: E402  (Alpaca bars, trading days, rate limiter)
import ai_scalp as A  # noqa: E402  (the dollar rule, "let it run", AI basket)
import options_model as OM  # noqa: E402  (Black-Scholes, monthly expiries)

ROOT = Path(__file__).resolve().parent.parent
OUT = ROOT / "research" / "iv_revert"
PART = os.environ.get("PART", "abc").lower()
TRADE = [s for s in os.environ.get("TRADE_SYMS", "SPY,QQQ").split(",") if s]
PROXY = "VIXY"
FROM = os.environ.get("WINDOW_FROM", "2021-01-04")
OR_END = 585                         # opening range: 09:30-09:44 bars
FIRST_SIG, LAST_SIG = 585, 689       # trigger bars 09:45..11:29 -> entries up to 11:30 (first 2 hours)
SMA_N = 20
SPIKE, CALM, GAP = 1.15, 0.90, 0.03  # fixed in advance
RULES = ["vix", "gap", "both", "any"]
EXITS = ["usd", "run_mr50", "run_mr25"]
EXIT_NAMES = {"usd": "close at +$50", "run_mr50": "let it run, floor +$50", "run_mr25": "let it run, floor +$25"}
IV_FROM = os.environ.get("IV_FROM", "2024-02-01")
RANK_N, RANK_MIN = 252, 60
BUCKETS = [("low", 0, 30), ("mid", 30, 70), ("high", 70, 101)]
IV_SYMS = list(dict.fromkeys(A.BASKET + TRADE))
OPT_API = "https://data.alpaca.markets/v1beta1/options/"


# ===================================================================== small helpers
def bucket(rank):
    if rank is None:
        return None
    for name, lo, hi in BUCKETS:
        if lo <= rank < hi:
            return name
    return None


def summ(rows: list[dict], key: str = "usd") -> dict:
    """Dollar results of one exit rule: n, win %, average and total $, profit factor, t-stat, % stopped out."""
    res = [r["res"][key] for r in rows if r.get("res", {}).get(key)]
    xs = [x["usd"] for x in res]
    n = len(xs)
    if not n:
        return {"n": 0}
    mean = sum(xs) / n
    sd = math.sqrt(sum((x - mean) ** 2 for x in xs) / max(1, n - 1))
    gp, gl = sum(x for x in xs if x > 0), -sum(x for x in xs if x < 0)
    return {"n": n, "win": round(100 * sum(x > 0 for x in xs) / n, 1), "avg": round(mean, 2), "total": round(sum(xs)),
            "pf": round(gp / gl, 2) if gl else None, "t": round(mean / (sd / math.sqrt(n)), 2) if sd and n > 1 else None,
            "stop": round(100 * sum(x["why"] == "stop" for x in res) / n, 1)}


def fmt(s: dict) -> str:
    if not s.get("n"):
        return "| 0 | - | - | - | - | - |"
    return (f"| {s['n']} | {s['win']}% | {s['avg']:+.2f} | {s['total']:+,} | {s['pf'] if s['pf'] is not None else '-'} | "
            f"{s['t'] if s['t'] is not None else '-'} |")


def hdr(*cols: str) -> list[str]:
    """Header + separator for a table: the given first columns, then the result columns of fmt()."""
    c = list(cols) + ["n", "win %", "avg $", "total $", "PF", "t"]
    return ["| " + " | ".join(c) + " |", "|" + "---|" * len(c)]


def half_life(vals: list[float]) -> float | None:
    """Days for half of a move away from the average to fade: AR(1) on log values."""
    x = [math.log(v) for v in vals if v and v > 0]
    if len(x) < 60:
        return None
    a, b = x[:-1], x[1:]
    ma, mb = sum(a) / len(a), sum(b) / len(b)
    cov = sum((p - ma) * (q - mb) for p, q in zip(a, b))
    var = sum((p - ma) ** 2 for p in a)
    phi = cov / var if var else None
    if phi is None or not 0 < phi < 1:
        return None
    return round(-math.log(2) / math.log(phi), 1)


# ===================================================================== Part A: VIX fade
def vix_daily() -> dict[str, float]:
    """VIX daily closes from Cboe's file (Yahoo as a fallback)."""
    url = "https://cdn.cboe.com/api/global/us_indices/daily_prices/VIX_History.csv"
    out = {}
    try:
        req = urllib.request.Request(url, headers={"User-Agent": "Mozilla/5.0 (signal-desk)"})
        rows = list(csv.reader(urllib.request.urlopen(req, timeout=60).read().decode().splitlines()))
        for r in rows[1:]:
            try:
                d = datetime.strptime(r[0], "%m/%d/%Y").date().isoformat()
                out[d] = float(r[4])
            except (ValueError, IndexError):
                continue
    except Exception as ex:                                        # noqa: BLE001
        print(f"  Cboe VIX file not available ({ex}), trying Yahoo", flush=True)
    if len(out) < 500:
        import yfinance as yf
        s = yf.download("^VIX", start="2019-01-01", interval="1d", auto_adjust=False, progress=False)["Close"]
        s = s.iloc[:, 0] if hasattr(s, "columns") else s
        out = {i.date().isoformat(): float(v) for i, v in s.dropna().items()}
    return out


def vix_ratio(vix_days: list[str], vix_vals: list[float], d: str) -> float | None:
    """Previous VIX close / average of the SMA_N closes up to it - only closes BEFORE day d."""
    k = bisect.bisect_left(vix_days, d)
    if k < SMA_N:
        return None
    w = vix_vals[k - SMA_N:k]
    return w[-1] / (sum(w) / SMA_N)


def or_breaks(px: list[tuple]):
    """VIXY's opening range (09:30-09:44) and the first 1-minute close below its low / above its high, 09:45-11:29.
    Returns (minute of the break down or None, minute of the break up or None)."""
    orb = [b for b in px if b[0] < OR_END]
    if len(orb) < 5:
        return None, None
    hi, lo = max(b[2] for b in orb), min(b[3] for b in orb)
    dn = up = None
    for b in px:
        if b[0] < FIRST_SIG or b[0] > LAST_SIG:
            continue
        if dn is None and b[4] < lo:
            dn = b[0]
        if up is None and b[4] > hi:
            up = b[0]
    return dn, up


def day_triggers(ratio, gap, dn, up) -> list[tuple[str, int, int]]:
    """(rule, side, trigger minute) for one day. Long on a VIXY break down, short on a break up."""
    c = {"vix": (ratio is not None and ratio >= SPIKE, ratio is not None and ratio <= CALM),
         "gap": (gap is not None and gap >= GAP, gap is not None and gap <= -GAP),
         "any": (True, True)}
    c["both"] = (c["vix"][0] and c["gap"][0], c["vix"][1] and c["gap"][1])
    out = []
    for rule in RULES:
        lc, sc = c[rule]
        if lc and dn is not None:
            out.append((rule, 1, dn))
        if sc and up is not None:
            out.append((rule, -1, up))
    return out


def trade_day(d, bars, prev_bars, ratio, gap) -> list[dict]:
    px = bars.get(PROXY) or []
    dn, up = or_breaks(px)
    out = []
    for rule, side, m in day_triggers(ratio, gap, dn, up):
        for s in TRADE:
            bb = bars.get(s) or []
            at = {b[0]: b for b in bb}
            if m not in at:
                continue
            sig = {"s": s, "d": d, "rule": rule, "side": side, "at": m + 1, "entry": at[m][4],
                   "ratio": None if ratio is None else round(ratio, 3), "gap": None if gap is None else round(gap * 100, 2)}
            r = {"usd": A.simulate_usd(sig, bb)}
            lv = A.levels_for(sig, bb, prev_bars.get(s))
            for k in EXITS[1:]:
                r[k] = A.simulate_run(sig, bb, None, lv, k)
            sig["res"] = {k: v for k, v in r.items() if v}
            if sig["res"]:
                out.append(sig)
    return out


def sensitivity(days, bars, vix_days, vix_vals) -> list[dict]:
    """How much the spike / calm thresholds matter (rule "vix", close at +$50, all sessions)."""
    out = []
    for spike, calm in [(1.05, 0.95), (1.10, 0.92), (1.15, 0.90), (1.25, 0.85), (1.35, 0.80)]:
        rows = []
        for i in range(1, len(days)):
            d = days[i]
            ratio = vix_ratio(vix_days, vix_vals, d)
            dn, up = or_breaks(bars[d].get(PROXY) or [])
            for side, m, ok in ((1, dn, ratio is not None and ratio >= spike), (-1, up, ratio is not None and ratio <= calm)):
                if not ok or m is None:
                    continue
                for s in TRADE:
                    bb = bars[d].get(s) or []
                    at = {b[0]: b for b in bb}
                    if m in at:
                        r = A.simulate_usd({"at": m + 1, "entry": at[m][4], "side": side}, bb)
                        if r:
                            rows.append({"side": side, "res": {"usd": r}})
        out.append({"spike": spike, "calm": calm, "long": summ([r for r in rows if r["side"] > 0]),
                    "short": summ([r for r in rows if r["side"] < 0])})
    return out


def part_a(days: list[str], bars: dict, vix: dict[str, float]):
    vix_days = sorted(vix)
    vix_vals = [vix[d] for d in vix_days]
    trades = []
    for i in range(1, len(days)):
        d, p = days[i], days[i - 1]
        px, ppx = bars[d].get(PROXY) or [], bars[p].get(PROXY) or []
        gap = px[0][1] / ppx[-1][4] - 1 if px and ppx and px[0][0] == 570 else None
        trades += trade_day(d, bars[d], bars[p], vix_ratio(vix_days, vix_vals, d), gap)
    w = [vix[d] for d in vix_days if d >= days[0]]
    return trades, sensitivity(days, bars, vix_days, vix_vals), half_life(w), sum(
        1 for d in days[1:] if (vix_ratio(vix_days, vix_vals, d) or 1) >= SPIKE)


# ===================================================================== Part B: IV history and rank
def _opt_get(path: str, params: dict) -> dict:
    key, sec = os.environ["ALPACA_KEY_ID"], os.environ["ALPACA_SECRET_KEY"]
    req = urllib.request.Request(OPT_API + path + "?" + urllib.parse.urlencode(params),
                                 headers={"APCA-API-KEY-ID": key, "APCA-API-SECRET-KEY": sec})
    for attempt in range(8):
        V.LIMIT.wait()
        try:
            return json.loads(urllib.request.urlopen(req, timeout=90).read())
        except (urllib.error.HTTPError, urllib.error.URLError, TimeoutError) as e:
            code = getattr(e, "code", 0)
            if code in (0, 429, 500, 502, 503, 504) and attempt < 7:
                time.sleep(4 * (attempt + 1))
                continue
            raise
    return {}


def opt_bars(symbols: list[str], start: str, end: str) -> dict[str, list]:
    """Daily option bars. A batch with a symbol Alpaca rejects is split in half until the bad one is alone."""
    out: dict[str, list] = defaultdict(list)

    def one(chunk):
        params = {"symbols": ",".join(chunk), "timeframe": "1Day", "start": start, "end": end, "limit": "10000"}
        try:
            while True:
                js = _opt_get("bars", params)
                for s, rows in (js.get("bars") or {}).items():
                    out[s].extend(rows)
                if not js.get("next_page_token"):
                    return
                params["page_token"] = js["next_page_token"]
        except urllib.error.HTTPError as e:
            if e.code in (400, 404, 422) and len(chunk) > 1:
                h = len(chunk) // 2
                one(chunk[:h])
                one(chunk[h:])
            elif e.code not in (400, 404, 422):
                raise

    for k in range(0, len(symbols), 100):
        one(symbols[k:k + 100])
    return out


def occ(sym: str, exp: date, t: str, k: float) -> str:
    return f"{sym}{exp:%y%m%d}{t}{int(round(k * 1000)):08d}"


def cand_strikes(S: float) -> set[float]:
    """The listed strikes just below and above S on each strike grid a stock at this price could use."""
    steps = [1.0, 2.5, 5.0]
    if S < 100:
        steps.append(0.5)
    if S > 250:
        steps.append(10.0)
    if S > 800:
        steps += [20.0, 25.0]
    out = set()
    for st in steps:
        lo = math.floor(S / st) * st
        out |= {round(lo, 3), round(lo + st, 3)}
    return {k for k in out if k > 0}


def implied_vol(price: float, S: float, K: float, T: float, t: str) -> float | None:
    if T <= 0 or price <= 0:
        return None
    intrinsic = max(S - K * math.exp(-OM.R * T), 0) if t == "C" else max(K * math.exp(-OM.R * T) - S, 0)
    if price <= intrinsic + 0.005:
        return None
    lo, hi = 0.005, 5.0
    if OM.bs(S, K, T, hi, t) < price:
        return None
    for _ in range(80):
        mid = (lo + hi) / 2
        if OM.bs(S, K, T, mid, t) > price:
            hi = mid
        else:
            lo = mid
    return (lo + hi) / 2


def atm_iv(S: float, T: float, prices: dict[tuple[float, str], float]) -> float | None:
    """At-the-money IV: per strike the average of the call and put IVs, then straight-line to S."""
    by_k = defaultdict(list)
    for (k, t), p in prices.items():
        iv = implied_vol(p, S, k, T, t)
        if iv:
            by_k[k].append(iv)
    ks = sorted(by_k)
    if not ks:
        return None
    below = [k for k in ks if k <= S]
    above = [k for k in ks if k >= S]
    if below and above:
        k1, k2 = below[-1], above[0]
        v1, v2 = sum(by_k[k1]) / len(by_k[k1]), sum(by_k[k2]) / len(by_k[k2])
        return v1 if k1 == k2 else v1 + (v2 - v1) * (S - k1) / (k2 - k1)
    k = min(ks, key=lambda x: abs(x - S))
    return sum(by_k[k]) / len(by_k[k]) if abs(k / S - 1) <= 0.025 else None


def daily_raw(syms: list[str], start: str) -> dict[str, list[tuple]]:
    """Daily (date, open, high, low, close) on RAW prices (option strikes are not split-adjusted)."""
    now = (datetime.now(timezone.utc) - timedelta(minutes=20)).strftime("%Y-%m-%dT%H:%M:%SZ")
    out = {}
    for k in range(0, len(syms), 50):
        raw = V.paged("bars", "bars", {"symbols": ",".join(syms[k:k + 50]), "timeframe": "1Day",
                                        "start": start + "T00:00:00Z", "end": now, "limit": "10000",
                                        "adjustment": "raw", "feed": "sip"})
        for s, rows in raw.items():
            out[s] = [(b["t"][:10], b["o"], b["h"], b["l"], b["c"]) for b in rows]
    return out


def iv_history(sym: str, days: list[tuple]) -> dict[str, float]:
    """Daily at-the-money ~30-day IV of one stock from Alpaca's daily option bars."""
    groups = defaultdict(list)
    for row in days:
        if row[0] >= IV_FROM:
            groups[OM.next_expiry(date.fromisoformat(row[0]), OM.MIN_DAYS)].append(row)
    out = {}
    for exp, rows in sorted(groups.items()):
        want = {}
        for d, o, h, l, c in rows:
            for k in cand_strikes(c):
                for t in "CP":
                    want[occ(sym, exp, t, k)] = (k, t)
        got = opt_bars(sorted(want), rows[0][0] + "T00:00:00Z", rows[-1][0] + "T23:59:59Z")
        px = defaultdict(dict)                         # date -> {(k, t): close}
        for s, bl in got.items():
            if s not in want:
                continue
            for b in bl:
                if b.get("v"):
                    px[b["t"][:10]][want[s]] = b["c"]
        for d, o, h, l, c in rows:
            T = (exp - date.fromisoformat(d)).days / 365
            near = {kt: p for kt, p in px.get(d, {}).items() if abs(kt[0] / c - 1) <= 0.06}
            iv = atm_iv(c, T, near)
            if iv and 0.03 < iv < 4:
                out[d] = round(iv, 4)
    return out


def rank_series(iv: dict[str, float], days: list[str]) -> dict[str, dict]:
    """For each day: IV rank and percentile of the PREVIOUS day's IV within its last RANK_N values."""
    ks = sorted(iv)
    vals = [iv[k] for k in ks]
    out = {}
    for d in days:
        j = bisect.bisect_left(ks, d)                  # values strictly before d
        w = vals[max(0, j - RANK_N):j]
        if len(w) < RANK_MIN:
            continue
        x, lo, hi = w[-1], min(w), max(w)
        out[d] = {"iv": x, "rank": round(100 * (x - lo) / (hi - lo), 1) if hi > lo else 50.0,
                  "pct": round(100 * sum(v <= x for v in w) / len(w), 1)}
    return out


def by_bucket(rows: list[dict], key: str) -> dict:
    return {b: summ([r for r in rows if r.get("ivb") == b], key) for b, _, _ in BUCKETS}


def part_b(daily: dict[str, list[tuple]], ivs: dict[str, dict[str, float]], a_trades: list[dict], scalp: list[dict]):
    ranks = {s: rank_series(ivs.get(s, {}), [r[0] for r in daily.get(s, [])]) for s in daily}
    # mean reversion of each stock's IV
    hl = {s: half_life([v for _, v in sorted(ivs[s].items())]) for s in ivs}
    # daily range by bucket: does a high IV rank pick the days that move?
    rng = defaultdict(list)
    for s, rows in daily.items():
        for d, o, h, l, c in rows:
            b = bucket((ranks[s].get(d) or {}).get("rank"))
            if b and o:
                rng[b].append(100 * (h - l) / o)
    rng = {b: {"n": len(v), "avg_range_pct": round(sum(v) / len(v), 2)} for b, v in rng.items() if v}
    for t in a_trades + scalp:
        r = ranks.get(t["s"], {}).get(t["d"])
        t["ivr"] = r["rank"] if r else None
        t["ivb"] = bucket(t["ivr"])
    sc = [t for t in scalp if t["ivb"]]
    at = [t for t in a_trades if t["ivb"]]
    setups = sorted({t["setup"] for t in sc})
    res = {"half_life": hl, "range": rng, "coverage": {"scalp": [len(sc), len(scalp)], "part_a": [len(at), len(a_trades)]},
           "scalp": {}, "part_a": {}}
    for key in ("usd", "run_mr50"):
        res["scalp"][key] = {"all": by_bucket(sc, key),
                             "long": by_bucket([t for t in sc if t["side"] > 0], key),
                             "short": by_bucket([t for t in sc if t["side"] < 0], key),
                             "setups": {s: by_bucket([t for t in sc if t["setup"] == s], key) for s in setups}}
        res["part_a"][key] = {rule: {"long": by_bucket([t for t in at if t["rule"] == rule and t["side"] > 0], key),
                                     "short": by_bucket([t for t in at if t["rule"] == rule and t["side"] < 0], key)}
                              for rule in RULES}
    return res, ranks


# ===================================================================== Part C: VIXY state as a filter on AI scalps
def vixy_state(px: list[tuple], at: int) -> dict:
    """VIXY at a trade's entry minute `at`, from bars that closed before it (minute < at)."""
    seen = [b for b in px if b[0] < at]
    if not seen:
        return {"vs_open": None, "or_break": None}
    o, c = px[0][1], seen[-1][4]
    vo = "fading" if c < o else "rising" if c > o else None
    orb = [b for b in px if b[0] < OR_END]
    brk = "none"
    if len(orb) >= 5 and at > OR_END:
        hi, lo = max(b[2] for b in orb), min(b[3] for b in orb)
        for b in seen:
            if b[0] < OR_END:
                continue
            if b[4] < lo:
                brk = "fading"
            elif b[4] > hi:
                brk = "rising"
    return {"vs_open": vo, "or_break": brk}


def agree(t: dict, key: str) -> str | None:
    st = t.get(key)
    if st in (None, "none"):
        return "none" if st == "none" else None
    want = "fading" if t["side"] > 0 else "rising"
    return "with" if st == want else "against"


def part_c(scalp: list[dict], vixy: dict[str, list]) -> dict:
    for t in scalp:
        t.update(vixy_state(vixy.get(t["d"]) or [], t["at"]))
    days = sorted({t["d"] for t in scalp})
    cut = days[len(days) * 2 // 3] if days else ""
    res = {"n": len(scalp), "from": days[0] if days else None, "to": days[-1] if days else None, "oos_from": cut}
    groups = ["with", "against", "none"]
    for key in ("vs_open", "or_break"):
        res[key] = {}
        for ex in ("usd", "run_mr50"):
            tab = {}
            for side, sv in (("long", 1), ("short", -1), ("both", 0)):
                rows = [t for t in scalp if sv == 0 or t["side"] == sv]
                tab[side] = {g: {"all": summ([t for t in rows if agree(t, key) == g], ex),
                                 "is": summ([t for t in rows if agree(t, key) == g and t["d"] < cut], ex),
                                 "oos": summ([t for t in rows if agree(t, key) == g and t["d"] >= cut], ex)}
                             for g in groups}
            setups = sorted({t["setup"] for t in scalp})
            tab["setups"] = {st: {side: {g: summ([t for t in scalp if t["setup"] == st and t["side"] == sv
                                                   and agree(t, key) == g], ex) for g in groups}
                                  for side, sv in (("long", 1), ("short", -1))} for st in setups}
            tab["base"] = {side: summ([t for t in scalp if sv == 0 or t["side"] == sv], ex)
                           for side, sv in (("long", 1), ("short", -1), ("both", 0))}
            res[key][ex] = tab
    return res


def report_c(c: dict) -> list[str]:
    L = ["## Part C - VIXY (fear) at the entry of each AI-scalp trade", "",
         f"{c['n']} AI-scalp trades, {c['from']} .. {c['to']}, later third from {c['oos_from']}. "
         "`with` = long while VIXY is fading / short while it is rising; `against` = the opposite; "
         "`none` = no opening-range break yet (or_break only).", ""]
    names = {"vs_open": "VIXY vs its 09:30 open", "or_break": "VIXY broke its 09:30-09:44 range"}
    for key in ("vs_open", "or_break"):
        for ex in ("usd", "run_mr50"):
            tab = c[key][ex]
            L += [f"### {names[key]} - {EXIT_NAMES[ex]}", ""] + hdr("side", "VIXY", "sample")
            for side in ("long", "short", "both"):
                L.append(f"| {side} | (all trades) | all " + fmt(tab["base"][side]))
                for g in ("with", "against", "none"):
                    if key == "vs_open" and g == "none":
                        continue
                    for part in ("all", "is", "oos"):
                        L.append(f"| {side} | {g} | {part} " + fmt(tab[side][g][part]))
            L.append("")
            if ex == "usd":
                L += [f"**By setup ({names[key]}, close at +$50)**", ""] + hdr("setup", "side", "VIXY")
                for st, v in tab["setups"].items():
                    for side in ("long", "short"):
                        for g in ("with", "against"):
                            L.append(f"| {st} | {side} | {g} " + fmt(v[side][g]))
                L.append("")
    return L


# ===================================================================== report
def report(a: dict | None, b: dict | None, c: dict | None = None) -> str:
    L = ["# Implied volatility mean reversion: VIX fade + IV-rank filter", "",
         f"Rule: ${A.ACCOUNT:,.0f} x {A.LEVERAGE:g} = ${A.SIZE:,.0f} position, +${A.WIN_USD:g} = win, "
         f"-${A.STOP_USD:g} = loss, else 15:55. No costs. Generated {datetime.now(timezone.utc):%Y-%m-%d %H:%M} UTC.", ""]
    if a:
        L += ["## Part A - VIX fade on " + " / ".join(TRADE), "",
              f"Sessions {a['from']} .. {a['to']} ({a['n_days']}), out-of-sample from {a['oos_from']}. "
              f"VIX half-life over the window: **{a['vix_half_life']} trading days**. "
              f"Spike days (VIX {SPIKE - 1:.0%}+ above its 20-day average): {a['spike_days']}.", "",
              "Long = VIXY breaks below its 09:30-09:44 range (fear fading); short = breaks above it. "
              "`any` = same trigger every day, the control.", ""]
        for key in EXITS:
            L += [f"### {EXIT_NAMES[key]}", ""] + hdr("rule", "side", "sample")
            for rule in RULES:
                for side in ("long", "short"):
                    for part in ("all", "is", "oos"):
                        L.append(f"| {rule} | {side} | {part} " + fmt(a["table"][key][rule][side][part]))
            L.append("")
        L += ["### By year (close at +$50)", ""] + hdr("rule", "side", "year")
        for rule in RULES:
            for side in ("long", "short"):
                for y, s in a["years"][rule][side].items():
                    L.append(f"| {rule} | {side} | {y} " + fmt(s))
        L += ["", "### Threshold sensitivity (rule `vix`, close at +$50, all sessions)", "",
              "| spike / calm | long n | long win % | long avg $ | short n | short win % | short avg $ |",
              "|---|---|---|---|---|---|---|"]
        for s in a["sensitivity"]:
            lo, sh = s["long"], s["short"]
            L.append(f"| {s['spike']:.2f} / {s['calm']:.2f} | {lo.get('n', 0)} | {lo.get('win', '-')} | {lo.get('avg', '-')} | "
                     f"{sh.get('n', 0)} | {sh.get('win', '-')} | {sh.get('avg', '-')} |")
        L.append("")
    if b:
        L += ["## Part B - IV rank as a filter", "",
              f"IV rank = the previous day's ~30-day at-the-money IV within its last {RANK_N} days "
              f"(buckets: low < 30, mid 30-70, high >= 70). Option history starts {IV_FROM}; ranks need {RANK_MIN}+ days.", "",
              "### Is it mean-reverting? Half-life of each stock's IV (trading days)", "",
              ", ".join(f"{s} {v}" for s, v in sorted(b["half_life"].items(), key=lambda x: (x[1] is None, x[1] or 0))), "",
              "### Daily high-low range by IV-rank bucket (all stocks)", "", "| bucket | stock-days | avg range % |", "|---|---|---|"]
        for name, _, _ in BUCKETS:
            r = b["range"].get(name, {})
            L.append(f"| {name} | {r.get('n', 0)} | {r.get('avg_range_pct', '-')} |")
        cov = b["coverage"]
        L += ["", f"### AI-scalp trades by IV rank ({cov['scalp'][0]} of {cov['scalp'][1]} trades have a rank)", ""]
        for key in ("usd", "run_mr50"):
            L += [f"**{EXIT_NAMES[key]}**", ""] + hdr("group", "bucket")
            sb = b["scalp"][key]
            for grp in ("all", "long", "short"):
                for name, _, _ in BUCKETS:
                    L.append(f"| {grp} | {name} " + fmt(sb[grp][name]))
            for st, v in sb["setups"].items():
                for name, _, _ in BUCKETS:
                    L.append(f"| {st} | {name} " + fmt(v[name]))
            L.append("")
        L += [f"### Part A trades by SPY/QQQ IV rank ({cov['part_a'][0]} of {cov['part_a'][1]} trades, 2024+ only)", "",
              ] + hdr("rule", "side", "bucket")
        for rule in RULES:
            for side in ("long", "short"):
                for name, _, _ in BUCKETS:
                    L.append(f"| {rule} | {side} | {name} " + fmt(b["part_a"]["usd"][rule][side][name]))
        L.append("")
    if c:
        L += report_c(c)
    L += ["## Read with care", "",
          "- No costs. Small dollar targets on SPY/QQQ are sensitive to spread and slippage.",
          "- VIXY is a futures ETF, not the VIX; the opening range break is a proxy for the VIX turning.",
          "- Daily option closes can be stale, so single-day IVs are noisy; buckets with few trades mean little.",
          "- Compare every rule with `any` (the control) and in-sample with out-of-sample before trusting it.", ""]
    return "\n".join(L)


def table_a(trades: list[dict], days: list[str]):
    cut = days[len(days) * 2 // 3]
    tab = {k: {r: {s: {} for s in ("long", "short")} for r in RULES} for k in EXITS}
    years = {r: {s: {} for s in ("long", "short")} for r in RULES}
    for rule in RULES:
        for side, sv in (("long", 1), ("short", -1)):
            rows = [t for t in trades if t["rule"] == rule and t["side"] == sv]
            for k in EXITS:
                tab[k][rule][side] = {"all": summ(rows, k), "is": summ([t for t in rows if t["d"] < cut], k),
                                      "oos": summ([t for t in rows if t["d"] >= cut], k)}
            for y in sorted({t["d"][:4] for t in rows}):
                years[rule][side][y] = summ([t for t in rows if t["d"][:4] == y])
    return tab, years, cut


# ===================================================================== demo data
def demo_world(n_days: int = 320, seed: int = 7):
    rnd = random.Random(seed)
    days, d = [], date(2024, 1, 2)
    while len(days) < n_days:
        if d.weekday() < 5:
            days.append(d.isoformat())
        d += timedelta(days=1)
    vix, v = {}, 16.0
    for dd in [(date(2023, 11, 1) + timedelta(days=k)).isoformat() for k in range(60)] + days:
        v = max(9.0, v + 0.15 * (16 - v) + rnd.gauss(0, 1.2) + (8 if rnd.random() < 0.02 else 0))
        vix[dd] = v
    bars, spy, vx = {}, 450.0, 20.0
    for dd in days:
        day = {"SPY": [], "QQQ": [], PROXY: []}
        for m in range(570, 960):
            r = rnd.gauss(0, 0.0007)
            o_s, o_v = spy, vx
            spy *= 1 + r
            vx *= 1 - 3 * r + rnd.gauss(0, 0.0005)
            for s, o, c, k in (("SPY", o_s, spy, 1), ("QQQ", o_s * 0.85, spy * 0.85, 1), (PROXY, o_v, vx, 1)):
                w = abs(c - o) * 0.5 + c * 0.0002
                day[s].append((m, o, max(o, c) + w, min(o, c) - w, c, 1000, (o + c) / 2))
        bars[dd] = day
    ivs, daily = {}, {}
    for s in ["NVDA", "AMD", "SPY", "QQQ"]:
        x, ivs[s], daily[s], p = math.log(0.4), {}, [], 100.0
        for dd in days:
            x += 0.05 * (math.log(0.4) - x) + rnd.gauss(0, 0.06)
            ivs[s][dd] = round(math.exp(x), 4)
            rngp = math.exp(x) / 16 * abs(rnd.gauss(1, 0.3))
            daily[s].append((dd, p, p * (1 + rngp / 2), p * (1 - rngp / 2), p))
    scalp = []
    for k in range(600):
        dd = rnd.choice(days[80:])
        u = rnd.choice([50.0, 50.0, -100.0])
        scalp.append({"s": rnd.choice(["NVDA", "AMD"]), "d": dd, "setup": rnd.choice(["orb", "pullback"]),
                      "side": rnd.choice([1, -1]), "at": rnd.randint(581, 690), "res": {"usd": {"usd": u, "why": "target" if u > 0 else "stop"},
                                                          "run_mr50": {"usd": u, "why": "target" if u > 0 else "stop"}}})
    return days, vix, bars, ivs, daily, scalp


def load_scalp() -> list[dict]:
    sp = ROOT / "research" / "ai_scalp" / "trades.json.gz"
    return json.load(gzip.open(sp)) if sp.exists() else []


# ===================================================================== main
def main() -> None:
    ap = argparse.ArgumentParser()
    ap.add_argument("--demo", action="store_true")
    args = ap.parse_args()
    t0 = time.time()
    out_dir = Path("/tmp/iv_revert-demo") if args.demo else OUT
    out_dir.mkdir(parents=True, exist_ok=True)
    a_res = b_res = c_res = None
    scalp: list[dict] = []
    a_trades: list[dict] = []
    if args.demo:
        days, vix, bars, ivs, daily, scalp = demo_world()
    if "a" in PART:
        if not args.demo:
            days = [d for d in V.trading_days() if d >= FROM]
            vix = vix_daily()
            print(f"Part A: {len(days)} sessions, VIX {len(vix)} days; fetching 1-minute bars {PROXY}+{TRADE}", flush=True)
            with ThreadPoolExecutor(8) as ex:
                got = list(ex.map(lambda d: V.day_bars([PROXY] + TRADE, d), days))
            bars = dict(zip(days, got))
            days = [d for d in days if bars[d].get(PROXY)]
        a_trades, sens, vhl, spikes = part_a(days, bars, vix)
        tab, years, cut = table_a(a_trades, days)
        a_res = {"from": days[0], "to": days[-1], "n_days": len(days), "oos_from": cut, "vix_half_life": vhl,
                 "spike_days": spikes, "table": tab, "years": years, "sensitivity": sens}
        print(f"  Part A: {len(a_trades)} trades ({time.time() - t0:.0f}s)", flush=True)
    if "b" in PART:
        if not args.demo:
            start = (date.fromisoformat(IV_FROM) - timedelta(days=10)).isoformat()
            daily = daily_raw(IV_SYMS, start)
            print(f"Part B: option IV for {len(daily)} symbols from {IV_FROM}", flush=True)
            with ThreadPoolExecutor(6) as ex:
                ivs = dict(zip(list(daily), ex.map(lambda s: iv_history(s, daily[s]), list(daily))))
            for s, v in ivs.items():
                print(f"  {s}: {len(v)} days of IV", flush=True)
            scalp = load_scalp()
        b_res, ranks = part_b(daily, ivs, a_trades, scalp)
        with open(out_dir / "iv_history.csv", "w", newline="") as f:
            w = csv.writer(f)
            # iv = that day's closing ATM IV; rank / pct = the morning filter for that day (from the day before)
            w.writerow(["date", "symbol", "iv_atm_30d", "morning_rank", "morning_pct"])
            for s in sorted(ivs):
                for d, v in sorted(ivs[s].items()):
                    r = ranks.get(s, {}).get(d) or {}
                    w.writerow([d, s, v, r.get("rank", ""), r.get("pct", "")])
        print(f"  Part B done ({time.time() - t0:.0f}s)", flush=True)
    if "c" in PART:
        if not args.demo:
            scalp = scalp or load_scalp()
            sd = sorted({t["d"] for t in scalp})
            print(f"Part C: {len(scalp)} AI-scalp trades on {len(sd)} sessions; fetching VIXY 1-minute bars", flush=True)
            with ThreadPoolExecutor(8) as ex:
                vixy = dict(zip(sd, ex.map(lambda d: V.day_bars([PROXY], d).get(PROXY, []), sd)))
        else:
            vixy = {d: bars[d][PROXY] for d in bars}
        c_res = part_c(scalp, vixy)
        print(f"  Part C done ({time.time() - t0:.0f}s)", flush=True)
    (out_dir / "report.md").write_text(report(a_res, b_res, c_res))
    (out_dir / "backtest.json").write_text(json.dumps({"part_a": a_res, "part_b": b_res, "part_c": c_res,
                                                       "rule": {"account": A.ACCOUNT, "leverage": A.LEVERAGE,
                                                                "win_usd": A.WIN_USD, "stop_usd": A.STOP_USD,
                                                                "spike": SPIKE, "calm": CALM, "gap": GAP}}, indent=1))
    if a_trades:
        with gzip.open(out_dir / "trades.json.gz", "wt") as f:
            json.dump(a_trades, f)
    print(f"Wrote {out_dir} in {time.time() - t0:.0f}s", flush=True)


if __name__ == "__main__":
    main()
