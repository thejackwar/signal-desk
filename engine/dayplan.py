"""
Day Plan history for the Terminal's PLAN panel: how each stock has behaved during the US session, so the
browser can turn today's numbers (gap, pre-market, volatility) into "what usually happens next" for this stock.

For every stock, from the last two years of 5-minute bars (Alpaca, all US exchanges, regular hours 9:30-16:00):

  gap buckets      today's gap in units of the stock's own ATR (big down, down, flat, up, big up), and for each:
                   how often the gap filled (same day and by 10:00), first 15/30 minutes green, closed above the
                   open, the day kept the gap's direction, and the spread of the move from the open to
                   9:45, 10:00, 10:30, 11:30, 13:00 and the close (10th/25th/50th/75th/90th percentile, in ATR)
  opening range    size of the first 15 and 30 minutes, which side of the 30-minute range broke first after 10:00,
                   how often that break held into the close, and the push up/down in the first 30 minutes
  time of day      in which half hour the day's high and low were made, how much of the day's movement happens in
                   each half hour (so the browser can draw time-scaled ranges), and the average drift
  VWAP and days    above/below VWAP at 10:00 vs the close, weekday record, the last 10 sessions

Moves are in ATR units (ATR 14 of the sessions before), so they scale with how volatile the stock is today.
Past behaviour, not a forecast.

  python engine/dayplan.py                    # S&P 100 + SPY + QQQ (needs ALPACA_KEY_ID / ALPACA_SECRET_KEY)
  python engine/dayplan.py --list rest        # the rest of the S&P 500
  python engine/dayplan.py --demo             # synthetic bars, no keys, writes to /tmp/dayplan-demo
Output: docs/data/dayplan/<TICKER>.json and docs/data/dayplan/index.json
"""
from __future__ import annotations

import argparse
import json
import math
import random
import sys
import time
from collections import defaultdict
from datetime import date, datetime, timedelta, timezone
from pathlib import Path

sys.path.insert(0, str(Path(__file__).resolve().parent))

ROOT = Path(__file__).resolve().parent.parent
OUT = ROOT / "docs" / "data" / "dayplan"
YEARS = 2
CHUNK = 8
# checkpoints: name, minute of the New York day (the price at that moment = close of the bar before it)
CK = [("945", 585), ("1000", 600), ("1030", 630), ("1130", 690), ("1300", 780), ("close", 960)]
BUCKETS = ["bigdown", "down", "flat", "up", "bigup"]
HH = 13                                       # half hours from 9:30 to 16:00
DOW = ["Mon", "Tue", "Wed", "Thu", "Fri"]


def bucket_of(gu: float) -> str:
    return "bigdown" if gu <= -0.5 else "down" if gu <= -0.15 else "flat" if gu < 0.15 else "up" if gu < 0.5 else "bigup"


def rd(x, n=3):
    return None if x is None or isinstance(x, float) and (math.isnan(x) or math.isinf(x)) else round(x, n)


def q(xs: list[float], ps=(10, 25, 50, 75, 90)) -> list | None:
    xs = sorted(x for x in xs if x is not None)
    if len(xs) < 8:
        return None
    out = []
    for p in ps:
        k = (len(xs) - 1) * p / 100
        f, c = math.floor(k), math.ceil(k)
        out.append(rd(xs[f] + (xs[c] - xs[f]) * (k - f)))
    return out


def pct(flags: list) -> float | None:
    fl = [f for f in flags if f is not None]
    return rd(100 * sum(1 for f in fl if f) / len(fl), 1) if fl else None


def med(xs):
    v = q(xs, (50,))
    return v[0] if v else None


# ===================================================================== sessions
def sessions_from(bars: list[dict]) -> list[dict]:
    """5-minute Alpaca bars -> regular-hours sessions [{d, bars: [(minute, o, h, l, c, v)]}] (full days only)."""
    from open_breakout import ny
    by = defaultdict(list)
    for b in bars:
        t = ny(b["t"])
        m = t.hour * 60 + t.minute
        if 570 <= m < 960:
            by[t.date().isoformat()].append((m, b["o"], b["h"], b["l"], b["c"], b.get("v", 0)))
    out = []
    for d in sorted(by):
        bs = sorted(by[d])
        if bs[0][0] == 570 and bs[-1][0] >= 955 and len(bs) >= 60:      # full day (no half days, no holes at the ends)
            out.append({"d": d, "bars": bs})
    return out


def day_facts(s: dict, pc: float, atrp: float) -> dict:
    bs = s["bars"]
    o = bs[0][1]
    hi = max(b[2] for b in bs); lo = min(b[3] for b in bs); c = bs[-1][4]
    gap = o / pc - 1
    gu = gap / atrp
    f = {"d": s["d"], "gap": gap, "gu": gu, "bk": bucket_of(gu), "oc": c / o - 1, "cc": c / pc - 1, "rng": (hi - lo) / o,
         "dow": date.fromisoformat(s["d"]).weekday()}
    # checkpoints
    for name, m in CK:
        upto = [b for b in bs if b[0] + 5 <= m]
        if not upto:
            continue
        f["p" + name] = upto[-1][4]
        f["mv" + name] = (upto[-1][4] / o - 1) / atrp
        f["hi" + name] = (max(b[2] for b in upto) / o - 1) / atrp
        f["lo" + name] = (min(b[3] for b in upto) / o - 1) / atrp
    or15 = [b for b in bs if b[0] < 585]; or30 = [b for b in bs if b[0] < 600]
    h15, l15 = max(b[2] for b in or15), min(b[3] for b in or15)
    h30, l30 = max(b[2] for b in or30), min(b[3] for b in or30)
    f.update(r15=(h15 - l15) / o, r30=(h30 - l30) / o, r30share=(h30 - l30) / (hi - lo) if hi > lo else None,
             g15=or15[-1][4] > o, g30=or30[-1][4] > o)
    brk = None
    for b in bs:
        if b[0] < 600:
            continue
        up, dn = b[2] > h30, b[3] < l30
        if up or dn:
            brk = "up" if up and (not dn or b[4] >= b[1]) else "down"
            break
    f["brk"] = brk
    f["hold"] = None if brk is None else (c > h30 if brk == "up" else c < l30)
    # gap fill
    if abs(gu) >= 0.15:
        lo30 = min(b[3] for b in or30); hi30 = max(b[2] for b in or30)
        f["fill"] = lo <= pc if gap > 0 else hi >= pc
        f["fill30"] = lo30 <= pc if gap > 0 else hi30 >= pc
        f["keep"] = (c > pc) if gap > 0 else (c < pc)
    # first 30 minutes direction vs the rest of the day
    if "p1000" in f and f["p1000"] != o and c != f["p1000"]:
        f["cont30"] = (f["p1000"] > o) == (c > f["p1000"])
    if or15[-1][4] != o:
        f["cont15"] = (or15[-1][4] > o) == (c > o)
    # time of the day's high / low (half-hour bucket)
    f["hod"] = next(min(HH - 1, (b[0] - 570) // 30) for b in bs if b[2] == hi)
    f["lod"] = next(min(HH - 1, (b[0] - 570) // 30) for b in bs if b[3] == lo)
    # half-hour returns in ATR
    hh, prev = [], o
    for k in range(HH):
        seg = [b for b in bs if 570 + 30 * k <= b[0] < 600 + 30 * k]
        if not seg:
            hh.append(None); continue
        hh.append((seg[-1][4] / prev - 1) / atrp); prev = seg[-1][4]
    f["hh"] = hh
    # VWAP (typical price)
    pv = vv = 0.0; vw10 = None
    for b in bs:
        tp = (b[2] + b[3] + b[4]) / 3
        pv += tp * b[5]; vv += b[5]
        if b[0] == 595 and vv:
            vw10 = pv / vv
    if vv and vw10:
        f["vw10"] = f["p1000"] > vw10 if "p1000" in f else None
        f["vwc"] = c > pv / vv
    return f


def stats_for(t: str, sess: list[dict]) -> dict | None:
    if len(sess) < 40:
        return None
    closes = [s["bars"][-1][4] for s in sess]
    tr = [None]
    for i in range(1, len(sess)):
        hi = max(b[2] for b in sess[i]["bars"]); lo = min(b[3] for b in sess[i]["bars"]); pc = closes[i - 1]
        tr.append(max(hi - lo, abs(hi - pc), abs(lo - pc)))
    days = []
    for i in range(15, len(sess)):
        atr = sum(tr[i - 14:i]) / 14
        pc = closes[i - 1]
        if not atr or not pc:
            continue
        days.append(day_facts(sess[i], pc, atr / pc))
    if len(days) < 30:
        return None
    atr_now = sum(tr[-14:]) / 14

    def block(D: list[dict]) -> dict:
        g = {"n": len(D),
             "fill": pct([x.get("fill") for x in D]), "fill30": pct([x.get("fill30") for x in D]),
             "keep": pct([x.get("keep") for x in D]),
             "g15": pct([x["g15"] for x in D]), "g30": pct([x["g30"] for x in D]),
             "up": pct([x["oc"] > 0 for x in D]), "upc": pct([x["cc"] > 0 for x in D]),
             "cont30": pct([x.get("cont30") for x in D]),
             "brk_up": pct([x["brk"] == "up" for x in D]), "brk_dn": pct([x["brk"] == "down" for x in D]),
             "r15": rd(med([x["r15"] * 100 for x in D]), 2), "r30": rd(med([x["r30"] * 100 for x in D]), 2),
             "rng": rd(med([x["rng"] * 100 for x in D]), 2),
             "mv": {name: q([x.get("mv" + name) for x in D]) for name, _ in CK},
             "hi30": q([x.get("hi1000") for x in D], (25, 50, 75)), "lo30": q([x.get("lo1000") for x in D], (25, 50, 75))}
        return g

    allb = block(days)
    by_bk = {b: block([x for x in days if x["bk"] == b]) for b in BUCKETS if sum(1 for x in days if x["bk"] == b) >= 10}
    # opening range break follow-through
    up_b = [x for x in days if x["brk"] == "up"]; dn_b = [x for x in days if x["brk"] == "down"]
    orb = {"up_hold": pct([x["hold"] for x in up_b]), "dn_hold": pct([x["hold"] for x in dn_b]),
           "none": pct([x["brk"] is None for x in days]), "r30share": rd(med([x["r30share"] for x in days if x["r30share"] is not None]), 3),
           "cont15": pct([x.get("cont15") for x in days]),
           "g15_up": pct([x["oc"] > 0 for x in days if x["g15"]]), "r15_up": pct([x["oc"] > 0 for x in days if not x["g15"]])}
    # time of day
    n = len(days)
    hod = [rd(100 * sum(1 for x in days if x["hod"] == k) / n, 1) for k in range(HH)]
    lod = [rd(100 * sum(1 for x in days if x["lod"] == k) / n, 1) for k in range(HH)]
    var = [sum((x["hh"][k] or 0) ** 2 for x in days) for k in range(HH)]
    tot = sum(var) or 1
    vol_share = [rd(v / tot, 4) for v in var]
    drift = [rd(sum((x["hh"][k] or 0) for x in days) / n, 4) for k in range(HH)]
    hh_up = [pct([(x["hh"][k] or 0) > 0 for x in days if x["hh"][k] is not None]) for k in range(HH)]
    vw = {"above10_close_above": pct([x.get("vwc") for x in days if x.get("vw10") is True]),
          "below10_close_below": pct([None if x.get("vwc") is None else not x["vwc"] for x in days if x.get("vw10") is False]),
          "close_above": pct([x.get("vwc") for x in days])}
    dow = {DOW[k]: {"n": sum(1 for x in days if x["dow"] == k), "up": pct([x["oc"] > 0 for x in days if x["dow"] == k]),
                    "avg": rd(100 * sum(x["oc"] for x in days if x["dow"] == k) / max(1, sum(1 for x in days if x["dow"] == k)), 3)}
           for k in range(5)}
    last = sess[-1]["bars"]
    recent = [[x["d"], rd(x["gap"] * 100, 2), rd(x["oc"] * 100, 2), rd(x["rng"] * 100, 2), x["brk"]] for x in days[-10:]]
    return {"t": t, "as_of": datetime.now(timezone.utc).isoformat(timespec="seconds"), "from": days[0]["d"], "to": days[-1]["d"],
            "n": n, "atr": rd(atr_now, 4), "atr_pct": rd(atr_now / closes[-1] * 100, 3), "close": closes[-1],
            "last_hi": max(b[2] for b in last), "last_lo": min(b[3] for b in last),
            "buckets_atr": [-0.5, -0.15, 0.15, 0.5], "ck": [c[0] for c in CK],
            "all": allb, "by_gap": by_bk, "orb": orb,
            "hod": hod, "lod": lod, "vol_share": vol_share, "drift": drift, "hh_up": hh_up,
            "vwap": vw, "dow": dow, "recent": recent}


# ===================================================================== data
def load_list(which: str) -> list[str]:
    read = lambda f: [l.strip() for l in (ROOT / "engine" / f).read_text().splitlines() if l.strip() and not l.startswith("#")]
    sp100 = read("tickers.txt")
    if which == "rest":
        return sorted(set(read("tickers500.txt")) - set(sp100))
    return sorted(set(sp100) | {"SPY", "QQQ"})


def demo_bars(t: str, start: date, end: date) -> list[dict]:
    rnd = random.Random(t)
    px, out, d = 100 + rnd.random() * 300, [], start
    vol = 0.012 + rnd.random() * 0.01
    while d <= end:
        if d.weekday() < 5:
            px *= 1 + rnd.gauss(0, vol * 0.4)                        # overnight gap
            for k in range(78):
                m = 570 + 5 * k
                w = 2.2 if k < 6 else 1.6 if k > 70 else 1.0             # U-shaped intraday volatility
                o = px; px *= 1 + rnd.gauss(0, vol / math.sqrt(78) * w)
                h, l = max(o, px) * (1 + abs(rnd.gauss(0, 0.0007))), min(o, px) * (1 - abs(rnd.gauss(0, 0.0007)))
                ts = datetime(d.year, d.month, d.day, m // 60, m % 60, tzinfo=timezone(timedelta(hours=-5)))
                out.append({"t": ts.astimezone(timezone.utc).isoformat().replace("+00:00", "Z"), "o": o, "h": h, "l": l, "c": px,
                            "v": int(rnd.random() * 1e5 * w)})
        d += timedelta(days=1)
    return out


def main() -> None:
    ap = argparse.ArgumentParser()
    ap.add_argument("--list", choices=["sp100", "rest"], default="sp100")
    ap.add_argument("--demo", action="store_true")
    ap.add_argument("--only", default="")
    a = ap.parse_args()
    out_dir = Path("/tmp/dayplan-demo") if a.demo else OUT
    out_dir.mkdir(parents=True, exist_ok=True)
    tickers = [x.strip().upper() for x in a.only.split(",") if x.strip()] or load_list(a.list)
    end = datetime.now(timezone.utc)
    start = (end - timedelta(days=365 * YEARS + 25)).date()
    done, t0 = [], time.time()
    for i in range(0, len(tickers), CHUNK):
        part = tickers[i:i + CHUNK]
        if a.demo:
            raw = {t: demo_bars(t, start, end.date() - timedelta(days=1)) for t in part}
        else:
            from open_breakout import fetch
            try:
                got = fetch([t.replace("-", ".") for t in part], "5Min", start.isoformat(), end.isoformat().replace("+00:00", "Z"))
            except Exception as e:                                       # one bad chunk doesn't stop the rest
                print(f"  {part}: {e}", flush=True); continue
            raw = {s.replace(".", "-"): b for s, b in got.items()}
        for t in part:
            try:
                st = stats_for(t, sessions_from(raw.get(t, [])))
            except Exception as e:
                print(f"  {t}: {e}", flush=True); st = None
            if st:
                (out_dir / f"{t}.json").write_text(json.dumps(st, separators=(",", ":")))
                done.append(t)
        print(f"{min(i + CHUNK, len(tickers))}/{len(tickers)} stocks · {time.time() - t0:.0f}s", flush=True)
    idx_p = out_dir / "index.json"
    try:
        idx = json.loads(idx_p.read_text())
    except Exception:
        idx = {"tickers": {}}
    stamp = datetime.now(timezone.utc).isoformat(timespec="seconds")
    for t in done:
        idx["tickers"][t] = stamp
    idx["as_of"] = stamp
    idx["years"] = YEARS
    idx_p.write_text(json.dumps(idx, separators=(",", ":"), sort_keys=True))
    print(f"wrote {len(done)} stocks to {out_dir}")


if __name__ == "__main__":
    main()
