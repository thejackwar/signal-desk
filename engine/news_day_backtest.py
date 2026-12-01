"""News Day backtest: does overnight news, read the way engine/news_day.py reads it, predict the move
after the 09:30 open? S&P 100, 5-minute bars incl. pre-market, Alpaca/Benzinga headlines (as far back as Alpaca serves).

The earlier news study (research/news-study) asked whether news predicts the next 1-10 *days*: it didn't.
This asks the intraday question instead: news published between yesterday's 16:00 close and 09:25 today,
scored by the live scanner's own rules (same function, same weights), against the move from 09:30.

For every stock-day with news (|news| >= 0.1), plus every stock-day gapping 1.5%+ with no news (the control
group), it records the pre-market (gap at 09:25, VWAP trend, dollar volume), the opening 5-minute range
and the price at 10:00, 10:30, 12:00 and the close. Then:

  1. Correlation tables: return from the open, signed in the news direction, by what the pre-market did
     (confirmed / fighting / unpriced / no story), by catalyst, and by news strength. Split into a first and
     a second half of the period with news, so a pattern has to hold twice.
  2. Strategy grid (nothing tuned in advance, every combination reported):
       signal   follow  trade in the news direction  |  fade  trade against it
       filter   any | confirmed (pre-market agrees) | unpriced (flat pre-market) | fighting
       entry    open  at the 09:30 open  |  orb  when price breaks the first 5-minute range in the
                trade's direction, up to 11:00 (fill at the range edge, or the bar's open if it gaps past)
       stop     or  other side of the first 5-minute range  |  1  1%  |  2  2%
       exit     1030 | 1200 | eod (15:55 close). Intraday only: never held overnight.
     Up to 3 trades a day (strongest score first), a third of the account each, no leverage, no costs
     (costs are added once the broker is chosen). Stop first when a bar touches both.
  3. Walk-forward: the best combination on the first half, judged only on the second half.

Limits: Alpaca serves only about the last 7-8 months of news (nothing before mid-April 2026 as of Dec 2026), so
the test covers that period only - months, not years: treat every number as a first look. Each month fetched is
archived as scores (research/news-day/archive) so the history grows from here. Current S&P 100 members; only
Benzinga headlines (the live scanner reads many more sources); a news timestamp is when Benzinga published it.

    python engine/news_day_backtest.py          # ALPACA_KEY_ID / ALPACA_SECRET_KEY
    python engine/news_day_backtest.py --demo   # synthetic news and prices, writes /tmp/newsday-bt-demo.json
Output: docs/data/newsday/backtest.json. Alpaca doesn't allow republishing headlines, so only catalyst
labels and scores are kept, never headline text.
"""
from __future__ import annotations

import argparse
import gzip
import itertools
import json
import math
import os
import random
import statistics as st
import sys
import time
from collections import defaultdict
from datetime import date, datetime, timedelta, timezone
from pathlib import Path

sys.path.insert(0, str(Path(__file__).resolve().parent))
from news_day import NY, Item, MIN_NEWS, _alpaca, _iso, combine, load_sp100, score_news  # noqa: E402

ROOT = Path(__file__).resolve().parent.parent
OUT = ROOT / "docs" / "data" / "newsday" / "backtest.json"
# Alpaca only serves about the last 7-8 months of news (found 1 Dec 2026: nothing before mid-April 2026), so every
# fetched month is archived as scores only - time, tickers, direction, strength, catalysts; never headline text - and
# the archive is read for months the API no longer serves. Archived months keep the rules they were scored with.
ARCHIVE = ROOT / "research" / "news-day" / "archive"
CACHE = Path(os.getenv("NEWSDAY_CACHE", "/tmp/newsday-cache"))
FROM = "2021-01-04"          # bars from here; the test itself starts at the first session with news
SPLIT = None                 # set in main(): the middle of the period that has news
KEEP_NEWS = 0.10
NO_NEWS_GAP = 0.015
PER_DAY = 3
COST = 0.0
H = {"1000": 595, "1030": 625, "1200": 715, "eod": 955}       # start minute (NY) of the bar we read the close of
LAST_ENTRY = 660                                              # 11:00

GRID = {"signal": ["follow", "fade"], "filter": ["any", "confirmed", "unpriced", "fighting"],
        "entry": ["open", "orb"], "stop": ["or", "1", "2"], "exit": ["1030", "1200", "eod"]}
DEFAULT = {"signal": "follow", "filter": "confirmed", "entry": "orb", "stop": "or", "exit": "eod"}   # fixed before any run


# ============================================================ data
def get_bars(symbols, tf, start, end):
    from open_breakout import fetch                           # shared Alpaca loader (SIP, adjusted)
    out = {}
    for i in range(0, len(symbols), 100):
        out.update(fetch(symbols[i:i + 100], tf, start, end))
    return out


def news_month(syms: list[str], y: int, m: int) -> list[dict]:
    """One month of Benzinga headlines for the S&P 100 (cached; only time, symbols and catalyst text)."""
    f = CACHE / f"news-{y}-{m:02d}.json"
    if f.exists() and (y, m) < (date.today().year, date.today().month):
        return json.loads(f.read_text())
    start = datetime(y, m, 1, tzinfo=timezone.utc)
    end = datetime(y + (m == 12), m % 12 + 1, 1, tzinfo=timezone.utc)
    out, p = [], {"symbols": ",".join(syms), "start": _iso(start), "end": _iso(min(end, datetime.now(timezone.utc))),
                  "limit": 50, "sort": "asc", "include_content": "false"}
    while True:
        for k in range(6):
            try:
                js = _alpaca("/v1beta1/news", p)
                break
            except Exception:  # noqa: BLE001
                if k == 5:
                    raise
                time.sleep(5 * (k + 1))
        for n in js.get("news", []):
            if n.get("headline") and n.get("symbols"):
                out.append({"t": n["created_at"], "h": n["headline"], "s": [x.upper() for x in n["symbols"]]})
        if not js.get("next_page_token"):
            break
        p["page_token"] = js["next_page_token"]
        time.sleep(0.05)
    CACHE.mkdir(parents=True, exist_ok=True)
    f.write_text(json.dumps(out))
    return out


def archive_month(y: int, m: int, raw: list[dict]) -> None:
    """Scores only (Alpaca's terms: no republishing headlines)."""
    from news_day import read_headline
    rows = []
    for n in raw:
        d, st_, cats = read_headline(n["h"])
        rows.append([n["t"], n["s"], d, st_, cats])
    ARCHIVE.mkdir(parents=True, exist_ok=True)
    (ARCHIVE / f"{y}-{m:02d}.json.gz").write_bytes(gzip.compress(json.dumps(rows, separators=(",", ":")).encode(), mtime=0))


def load_archive(y: int, m: int) -> list[dict] | None:
    f = ARCHIVE / f"{y}-{m:02d}.json.gz"
    if not f.exists():
        return None
    return [{"t": t, "s": s_, "pre": (d, st_, cats)} for t, s_, d, st_, cats in json.loads(gzip.decompress(f.read_bytes()))]


def ny_min(t: str) -> tuple[str, int]:
    d = datetime.fromisoformat(t.replace("Z", "+00:00")).astimezone(NY)
    return d.date().isoformat(), d.hour * 60 + d.minute


# ============================================================ per stock-day facts
def facts(bars: list[dict], pc: float) -> dict | None:
    pm, ses = [], []
    for b in bars:
        _, m = ny_min(b["t"])
        if 240 <= m < 565:          # 04:00 - 09:20 bar (closes 09:25): what the scanner sees at 09:25
            pm.append(b)
        elif 570 <= m < 960:
            ses.append((m, b))
    if not ses or ses[0][0] != 570:
        return None
    vol = sum(b["v"] for b in pm)
    vwap = sum(b.get("vw", b["c"]) * b["v"] for b in pm) / vol if vol else None
    last = pm[-1]["c"] if pm else None
    at = {}
    for m, b in ses:
        for k, hm in H.items():
            if m <= hm:
                at[k] = b["c"]
    return {"gap": (last / pc - 1) if last else None, "trend": (last / vwap - 1) if (last and vwap) else None,
            "pm_usd": round(vol * (vwap or 0)), "o": ses[0][1]["o"], "orh": ses[0][1]["h"], "orl": ses[0][1]["l"],
            "px": at, "bars": [(m, b["o"], b["h"], b["l"], b["c"]) for m, b in ses]}


def build(days: list[str], pcs: dict, news_by_day: dict, opens: dict, fetch_day) -> list[dict]:
    """Every candidate stock-day with news score, pre-market facts and the session bars."""
    cands = []
    for k, d in enumerate(days):
        at = datetime.fromisoformat(d + "T09:25").replace(tzinfo=NY)
        items = news_by_day.get(d, [])
        sc = score_news(items, at) if items else {}
        pick = {s for s, v in sc.items() if abs(v["news"]) >= KEEP_NEWS and s in pcs.get(d, {})}
        pick |= {s for s, o in opens.get(d, {}).items()
                 if s not in sc and s in pcs.get(d, {}) and abs(o / pcs[d][s] - 1) >= NO_NEWS_GAP}
        if not pick:
            continue
        intr = fetch_day(d, sorted(pick))
        for s in sorted(pick):
            f = facts(intr.get(s) or [], pcs[d][s])
            if not f or f["gap"] is None:
                continue
            v = sc.get(s, {"news": 0.0, "n": 0, "catalysts": []})
            c = combine(v["news"], f["gap"], f["trend"], v["n"] > 0)
            cands.append({"d": d, "s": s, "pc": pcs[d][s], "news": v["news"], "n": v["n"],
                          "cat": (v["catalysts"] or ["tone only"])[0], "score": c["score"], "read": c["read"], **f})
        if k % 100 == 0:
            print(f"  {d}: {k + 1}/{len(days)} sessions, {len(cands)} stock-days", flush=True)
    return cands


# ============================================================ 1. correlation tables
def signed(c: dict, h: str) -> float | None:
    px = c["px"].get(h)
    if px is None:
        return None
    d = 1 if (c["news"] if abs(c["news"]) >= KEEP_NEWS else (c["gap"] or 0)) > 0 else -1
    return d * (px / c["o"] - 1) * 100


def table(cands: list[dict], key) -> list[dict]:
    groups = defaultdict(list)
    for c in cands:
        groups[key(c)].append(c)
    rows = []
    for g, cs in groups.items():
        row = {"group": g, "n": len(cs)}
        for part, sub in (("all", cs), ("first half", [c for c in cs if c["d"] < SPLIT]), ("second half", [c for c in cs if c["d"] >= SPLIT])):
            r = {}
            for h in H:
                xs = [x for x in (signed(c, h) for c in sub) if x is not None]
                if xs:
                    r[h] = {"avg": round(st.mean(xs), 3), "hit": round(100 * sum(x > 0 for x in xs) / len(xs), 1),
                            "t": round(st.mean(xs) / (st.pstdev(xs) / math.sqrt(len(xs))), 2) if len(xs) > 2 and st.pstdev(xs) else 0}
            row[part] = r
            row[f"n_{part}"] = len(sub)
        rows.append(row)
    return sorted(rows, key=lambda r: -r["n"])


def strength(c: dict) -> str:
    a = abs(c["news"])
    return "no news" if a < KEEP_NEWS else "weak 0.1-0.25" if a < 0.25 else "medium 0.25-0.5" if a < 0.5 else "strong 0.5+"


def daily_ic(cands: list[dict]) -> dict:
    """Rank correlation between the morning score and the open->close move, per day, averaged."""
    out = {}
    for part, lo, hi in (("all", "", "9"), ("first half", "", SPLIT), ("second half", SPLIT, "9")):
        by = defaultdict(list)
        for c in cands:
            if lo <= c["d"] < hi and "eod" in c["px"] and abs(c["news"]) >= KEEP_NEWS:
                by[c["d"]].append((c["score"], c["px"]["eod"] / c["o"] - 1))
        ics = [spearman(v) for v in by.values() if len(v) >= 5]
        ics = [x for x in ics if x is not None]
        if len(ics) > 2:
            out[part] = {"ic": round(st.mean(ics), 4), "t": round(st.mean(ics) / (st.pstdev(ics) / math.sqrt(len(ics))), 2), "days": len(ics)}
    return out


def spearman(pairs):
    def rank(xs):
        o = sorted(range(len(xs)), key=lambda i: xs[i])
        r = [0.0] * len(xs)
        for k, i in enumerate(o):
            r[i] = k
        return r
    a, b = rank([p[0] for p in pairs]), rank([p[1] for p in pairs])
    if len(set(a)) < 2:
        return None
    ma, mb = st.mean(a), st.mean(b)
    num = sum((x - ma) * (y - mb) for x, y in zip(a, b))
    den = math.sqrt(sum((x - ma) ** 2 for x in a) * sum((y - mb) ** 2 for y in b))
    return num / den if den else None


# ============================================================ 2. strategy
def trade(c: dict, v: dict) -> dict | None:
    side = (1 if c["news"] > 0 else -1) * (1 if v["signal"] == "follow" else -1)
    bars = c["bars"]
    end_m = H[v["exit"]]
    if v["entry"] == "open":
        ent, ent_m, k0 = c["o"], 570, 0
    else:
        level = c["orh"] if side > 0 else c["orl"]
        ent = None
        for k, (m, o, h, l, cl) in enumerate(bars[1:], 1):
            if m >= LAST_ENTRY:
                break
            if (side > 0 and h >= level) or (side < 0 and l <= level):
                ent = max(o, level) if side > 0 else min(o, level)
                ent_m, k0 = m, k
                break
        if ent is None:
            return None
    if v["stop"] == "or":
        sl = c["orl"] if side > 0 else c["orh"]
        if v["entry"] == "open" or (side > 0 and sl >= ent) or (side < 0 and sl <= ent):
            sl = ent * (1 - 0.01 * side)          # range not formed yet at the open -> 1%
    else:
        sl = ent * (1 - side * float(v["stop"]) / 100)
    out, why, at = None, "time", end_m
    for m, o, h, l, cl in bars[k0:]:
        if m > end_m:
            break
        if (side > 0 and l <= sl) or (side < 0 and h >= sl):       # cautious: the entry bar can stop out too
            through = m != ent_m and ((side > 0 and o <= sl) or (side < 0 and o >= sl))
            out, why, at = (o if through else sl), "stop", m
            break
        out = cl
    if out is None:
        return None
    pct = side * (out / ent - 1) * 100 - 2 * COST * 100
    risk = abs(ent - sl) / ent * 100
    return {"s": c["s"], "d": c["d"], "side": "long" if side > 0 else "short", "pc": c["pc"], "in": round(ent, 2),
            "sl": round(sl, 2), "out": round(out, 2), "why": why, "at": f"{(at + 5) // 60:02d}:{(at + 5) % 60:02d}" if why == "time" else f"{at // 60:02d}:{at % 60:02d}",
            "ent_at": f"{ent_m // 60:02d}:{ent_m % 60:02d}", "pct": round(pct, 3), "r": round(pct / risk, 2) if risk else None,
            "news": c["news"], "gap": round(100 * c["gap"], 2), "cat": c["cat"], "read": c["read"]}


def passes(c: dict, v: dict) -> bool:
    if abs(c["news"]) < MIN_NEWS:
        return False
    return v["filter"] == "any" or c["read"] == v["filter"]


def run(by_day: dict, v: dict) -> list[dict]:
    ts = []
    for d, cs in by_day.items():
        k = 0
        for c in sorted((c for c in cs if passes(c, v)), key=lambda c: -abs(c["news"])):
            t = trade(c, v)
            if t:
                ts.append(t)
                k += 1
                if k == PER_DAY:
                    break
    return ts


def stats(ts: list[dict], days: list[str], spy: dict) -> dict:
    if not ts:
        return {"n": 0}
    by = defaultdict(list)
    for t in ts:
        by[t["d"]].append(t["pct"])
    eq, peak, dd, curve = 1.0, 1.0, 0.0, []
    years = defaultdict(lambda: 1.0)
    for d in days:
        r = sum(by.get(d, [])) / PER_DAY / 100
        eq *= 1 + r
        years[d[:4]] *= 1 + r
        peak = max(peak, eq)
        dd = min(dd, eq / peak - 1)
        curve.append((d, round(eq, 4)))
    yrs = max(1e-9, (date.fromisoformat(days[-1]) - date.fromisoformat(days[0])).days / 365.25)
    w = [x["pct"] for x in ts if x["pct"] > 0]
    l = [x["pct"] for x in ts if x["pct"] <= 0]
    return {"n": len(ts), "days": len(by), "win": round(100 * len(w) / len(ts), 1), "avg": round(st.mean(x["pct"] for x in ts), 3),
            "pf": round(sum(w) / -sum(l), 2) if l and sum(l) else None,
            "total": round(100 * (eq - 1), 1), "cagr": round(100 * (eq ** (1 / yrs) - 1), 1), "maxdd": round(100 * dd, 1),
            "by_year": {y: round(100 * (g - 1), 1) for y, g in sorted(years.items())},
            "spy_cagr": round(100 * ((spy[days[-1]] / spy[days[0]]) ** (1 / yrs) - 1), 1) if days[0] in spy and days[-1] in spy else None,
            "curve": curve[::5] + [curve[-1]]}


def key(v):
    return "|".join(v[k] for k in GRID)


# ============================================================ main
def main() -> None:
    ap = argparse.ArgumentParser()
    ap.add_argument("--demo", action="store_true")
    a = ap.parse_args()
    syms = sorted(load_sp100())
    t0 = time.time()
    if a.demo:
        daily, news, fetch_day = demo_inputs(syms)
    else:
        print("daily bars ...", flush=True)
        daily = get_bars(syms + ["SPY"], "1Day", "2020-12-01T00:00:00Z", _iso(datetime.now(timezone.utc)))
        print("headlines ...", flush=True)
        news = []
        d0 = date.fromisoformat(FROM) - timedelta(days=7)
        y, m = d0.year, d0.month
        while (y, m) <= (date.today().year, date.today().month):
            got = news_month(syms, y, m)
            done = (y, m) < (date.today().year, date.today().month)
            if got and done:
                archive_month(y, m, got)          # full month: keep its scores for when the API forgets it
            elif not got:
                got = load_archive(y, m) or []
            news += got
            print(f"  {y}-{m:02d}: {len(news)} headlines so far", flush=True)
            y, m = (y + 1, 1) if m == 12 else (y, m + 1)

        def fetch_day(d, ss):
            f = CACHE / "bars" / f"{d}.json.gz"
            have = json.loads(gzip.decompress(f.read_bytes())) if f.exists() else {}
            need = [s for s in ss if s not in have]
            if need:
                s0 = datetime.fromisoformat(d + "T04:00").replace(tzinfo=NY)
                s1 = datetime.fromisoformat(d + "T16:00").replace(tzinfo=NY)
                got = get_bars(need, "5Min", _iso(s0), _iso(s1))
                have.update({s: [[b["t"], b["o"], b["h"], b["l"], b["c"], b["v"], b.get("vw", b["c"])]
                                 for b in got.get(s, [])] for s in need})
                f.parent.mkdir(parents=True, exist_ok=True)
                f.write_bytes(gzip.compress(json.dumps(have, separators=(",", ":")).encode()))
            return {s: [dict(zip(("t", "o", "h", "l", "c", "v", "vw"), r)) for r in rows] for s, rows in have.items()}

    spy = {b["t"][:10]: b["c"] for b in daily.get("SPY", [])}
    days = [d for d in sorted(spy) if d >= FROM]
    sessions = sorted(spy)
    pcs, opens = defaultdict(dict), defaultdict(dict)
    for s, bars in daily.items():
        for p, b in zip(bars, bars[1:]):
            pcs[b["t"][:10]][s] = p["c"]
            opens[b["t"][:10]][s] = b["o"]

    # which session each headline counts for: after the previous session's 16:00, up to 09:25
    nxt = {}
    for p, d in zip(sessions, sessions[1:]):
        nxt[p] = d
    news_by_day = defaultdict(list)
    sset = set(syms)
    for n in news:
        tt = datetime.fromisoformat(n["t"].replace("Z", "+00:00"))
        dny, mm = ny_min(n["t"])
        if dny in spy and mm < 565:
            d = dny
        elif dny in spy and mm >= 960:
            d = nxt.get(dny)
        elif dny in spy:
            continue                                   # during the session: not overnight news
        else:                                          # weekend / holiday
            d = next((x for x in sessions if x > dny), None)
        tagged = [s for s in n["s"] if s in sset]
        if d and d >= FROM and tagged and len(n["s"]) <= 6:
            news_by_day[d].append(Item("benzinga", n.get("h", ""), tt, syms=tagged, pre=n.get("pre")))
    print(f"{sum(map(len, news_by_day.values()))} overnight headlines on {len(news_by_day)} sessions", flush=True)
    global SPLIT
    first = min(news_by_day) if news_by_day else days[0]
    days = [d for d in days if d >= first]          # no news data before this: the no-news group would be fake
    SPLIT = days[len(days) // 2]
    print(f"testing {days[0]} to {days[-1]} ({len(days)} sessions), halves split at {SPLIT}", flush=True)

    cands = build(days, pcs, news_by_day, opens, fetch_day)
    print(f"{len(cands)} stock-days ({time.time() - t0:.0f}s)", flush=True)
    by_day = defaultdict(list)
    for c in cands:
        by_day[c["d"]].append(c)

    tables = {
        "read": table(cands, lambda c: c["read"]),
        "strength": table(cands, strength),
        "catalyst": [r for r in table([c for c in cands if abs(c["news"]) >= KEEP_NEWS], lambda c: c["cat"]) if r["n"] >= 30],
        "direction": table([c for c in cands if abs(c["news"]) >= MIN_NEWS], lambda c: "good news" if c["news"] > 0 else "bad news"),
    }
    grid = []
    train_days = [d for d in days if d < SPLIT]
    test_days = [d for d in days if d >= SPLIT]
    best, best_v = None, None
    for combo in itertools.product(*GRID.values()):
        v = dict(zip(GRID, combo))
        ts = run(by_day, v)
        tr = [t for t in ts if t["d"] < SPLIT]
        te = [t for t in ts if t["d"] >= SPLIT]
        s_all, s_tr, s_te = stats(ts, days, spy), stats(tr, train_days, spy), stats(te, test_days, spy)
        for s_ in (s_all, s_tr, s_te):
            s_.pop("curve", None)
        grid.append({**v, "all": s_all, "train": s_tr, "test": s_te})
        if s_tr.get("n", 0) >= 40 and (best is None or s_tr["cagr"] > best):
            best, best_v = s_tr["cagr"], v
    dflt = run(by_day, DEFAULT)
    res = {
        "generated": datetime.now(timezone.utc).strftime("%Y-%m-%dT%H:%M+00:00"),
        "from": days[0], "to": days[-1], "split": SPLIT, "demo": a.demo,
        "rules": __doc__.split("Then:")[1].split("Limits:")[0].strip(),
        "limits": __doc__.split("Limits:")[1].split("    python")[0].strip(),
        "stock_days": len(cands), "with_news": sum(abs(c["news"]) >= KEEP_NEWS for c in cands),
        "tables": tables, "ic": daily_ic(cands),
        "default": DEFAULT, "default_stats": stats(dflt, days, spy),
        "default_split": {"first half": _nc(stats([t for t in dflt if t["d"] < SPLIT], train_days, spy)),
                          "second half": _nc(stats([t for t in dflt if t["d"] >= SPLIT], test_days, spy))},
        "grid": grid, "spy_cagr": stats([{"d": days[0], "pct": 0}], days, spy).get("spy_cagr"),
        "walk_forward": {"picked_on_first_half": best_v, "train": _nc(next((g["train"] for g in grid if best_v and key(g) == key(best_v)), {})),
                         "test": _nc(next((g["test"] for g in grid if best_v and key(g) == key(best_v)), {}))},
        "trades": [{**t, "bars": _bars_for(by_day, t)} for t in dflt[-200:]],
    }
    out = Path("/tmp/newsday-bt-demo.json") if a.demo else OUT
    out.parent.mkdir(parents=True, exist_ok=True)
    out.write_text(json.dumps(res, separators=(",", ":")))
    ds = res["default_stats"]
    print(f"default {key(DEFAULT)}: {ds.get('n')} trades, win {ds.get('win')}%, avg {ds.get('avg')}%, CAGR {ds.get('cagr')}% "
          f"(SPY {res['spy_cagr']}%), maxDD {ds.get('maxdd')}%  -> {out}")
    print(f"walk-forward pick {best_v}: test {res['walk_forward']['test']}")


def _nc(s: dict) -> dict:
    return {k: v for k, v in s.items() if k != "curve"}


def _bars_for(by_day: dict, t: dict) -> list:
    c = next(c for c in by_day[t["d"]] if c["s"] == t["s"])
    return [[m, round(o, 2), round(h, 2), round(l, 2), round(cl, 2)] for m, o, h, l, cl in c["bars"]]


# ============================================================ demo
def demo_inputs(syms: list[str]):
    """Synthetic world where good overnight news drifts up a little after the open."""
    rng = random.Random(7)
    days, d = [], date(2020, 12, 1)
    while d <= date(2026, 11, 27):
        if d.weekday() < 5:
            days.append(d.isoformat())
        d += timedelta(days=1)
    syms = syms[:30]
    daily = {s: [] for s in syms + ["SPY"]}
    px = {s: 100.0 for s in daily}
    for d in days:
        for s in daily:
            o = px[s] * (1 + rng.gauss(0, 0.01))
            px[s] = o * (1 + rng.gauss(0.0003, 0.012))
            daily[s].append({"t": d + "T05:00:00Z", "o": o, "h": max(o, px[s]), "l": min(o, px[s]), "c": px[s], "v": 1e6})
    heads = [("{} beats estimates, raises outlook", 1), ("{} upgraded to Buy", 1), ("{} misses estimates", -1),
             ("{} faces antitrust probe", -1), ("{} announces buyback", 1), ("{} CFO resigns", -1), ("{} shares trade higher", 1)]
    news, truth = [], {}
    for d in days[1:]:
        for s in rng.sample(syms, 4):
            h, dr = rng.choice(heads)
            t = datetime.fromisoformat(d + "T07:30").replace(tzinfo=NY) + timedelta(minutes=rng.randint(-600, 100))
            news.append({"t": _iso(t), "h": h.format(s), "s": [s]})
            truth[(d, s)] = dr
    pcs = {s: {b2["t"][:10]: b1["c"] for b1, b2 in zip(b, b[1:])} for s, b in daily.items()}

    def fetch_day(d, ss):
        out = {}
        for s in ss:
            r = random.Random(f"{d}{s}")
            pc = pcs[s].get(d, 100)
            dr = truth.get((d, s), 0)
            p, bars = pc, []
            t = datetime.fromisoformat(d + "T04:00").replace(tzinfo=NY)
            while t.hour < 16:
                m = t.hour * 60 + t.minute
                drift = dr * (0.0004 if m < 570 else 0.00015)
                o = p
                p = o * (1 + drift + r.gauss(0, 0.0015 if m >= 570 else 0.0006))
                bars.append({"t": _iso(t), "o": o, "h": max(o, p) * 1.0007, "l": min(o, p) * 0.9993, "c": p, "v": 5000, "vw": (o + p) / 2})
                t += timedelta(minutes=5)
            out[s] = bars
        return out
    return daily, news, fetch_day


if __name__ == "__main__":
    main()
