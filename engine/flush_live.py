"""Live scanner: the opening move + CVD reversal on the 50 biggest, most traded S&P 500 stocks (from 09:30 New York).

The stock moves away from the open - down with CVD falling, or up with CVD rising - and the scanner keeps checking
every new 1-minute candle for the reversal: the price turns back the other way and CVD turns with it. That is the
alert (down then up = LONG, up then down = SHORT); you check the chart and decide. Each stock can give one LONG
and one SHORT a day. Scans until UNTIL_NY (default 12:30 New York).

Started at 09:25 New York by the scheduler Worker (worker/README.md). It
  1) picks the watch list: the 50 S&P 500 stocks with the highest average dollar volume over the last 20 sessions
     (the biggest companies are also the most traded, so this is market cap and liquidity together),
  2) loads each stock's normal first-30-minute range and volume (20 sessions) and yesterday's levels,
  3) every minute from 09:31 to 10:30 fetches the last minute's 1-minute bars and SIP trades + NBBO quotes,
     adds that minute's CVD (trade at/above the ask = buy, at/below the bid = sell, as ATAS does it) and runs the
     setup rules (engine/flush_turn.py, v3 entry: flush low/high from 09:35, drop >= 1.5x the usual first-15-min
     range, volume >= 2x usual, CVD down with price and then turning up with price - short is the mirror),
  4) sends each new setup to the phone (ntfy topic <NTFY_PREFIX>-flush) and to docs/data/flush/live.json
     (the page docs/flush.html shows it).
Trade management is yours: the alert gives the entry, the flush low/high as the stop and the levels around.

    python engine/flush_live.py                     # live (waits for the minutes)
    python engine/flush_live.py --replay 2026-11-27 # replay a past morning at full speed, no phone alerts
"""
from __future__ import annotations

import argparse
import json
import os
import sys
import time
import urllib.request
from concurrent.futures import ThreadPoolExecutor
from datetime import datetime, timedelta
from pathlib import Path
from zoneinfo import ZoneInfo

sys.path.insert(0, str(Path(__file__).resolve().parent))
import flush_turn as F  # noqa: E402
import vwap_cvd as V  # noqa: E402

NY = ZoneInfo("America/New_York")
TOP = int(os.environ.get("TOP", "50"))
OUT = V.ROOT / "docs" / "data" / "flush" / "live.json"
_u = os.environ.get("UNTIL_NY", "12:30")
UNTIL = int(_u[:2]) * 60 + int(_u[3:5])      # reversals until this minute closes (default 12:30 New York)
NMIN = UNTIL - 570 + 1


def hm(m: int) -> str:
    return f"{m // 60:02d}:{m % 60:02d}"


def ny_now() -> datetime:
    return datetime.now(NY)


def notify(title: str, msg: str, up: bool) -> None:
    prefix = os.environ.get("NTFY_PREFIX", "").strip()
    if not prefix or os.environ.get("NO_PUSH"):
        print(f"  (no phone push) {title}: {msg}", flush=True)
        return
    req = urllib.request.Request(f"https://ntfy.sh/{prefix}-flush", data=msg.encode(), method="POST",
                                 headers={"Title": title.encode("utf-8").decode("latin-1", "ignore"),
                                          "Priority": "high",
                                          "Tags": "chart_with_upwards_trend" if up else "chart_with_downwards_trend"})
    try:
        urllib.request.urlopen(req, timeout=10)
    except Exception as e:                       # noqa: BLE001
        print(f"  ! notification failed: {e}", flush=True)


def bars_range(syms: list[str], d: str, a: str, b: str) -> dict[str, list[tuple]]:
    raw = V.paged("bars", "bars", {"symbols": ",".join(syms), "timeframe": "1Min", "start": V.utc(d, a),
                                   "end": V.utc(d, b), "limit": "10000", "adjustment": "split", "feed": "sip"})
    out = {}
    for s, rows in raw.items():
        out[s] = [(m, x["o"], x["h"], x["l"], x["c"], x["v"], x.get("vw") or x["c"])
                  for x in rows for dd, m in [V.minute(x["t"])] if dd == d and 570 <= m < 960 and x.get("v")]
    return out


def watch_list(days: list[str]) -> list[dict]:
    syms = sorted(set(V.load_list("sp500")) | set(V.load_list("sp100")))
    start = days[-21]
    dv: dict[str, list[float]] = {}
    for j in range(0, len(syms), 100):
        raw = V.paged("bars", "bars", {"symbols": ",".join(syms[j:j + 100]), "timeframe": "1Day",
                                       "start": V.utc(start, "00:00"), "end": V.utc(days[-1], "23:59"),
                                       "limit": "10000", "adjustment": "split", "feed": "sip"})
        for s, rows in raw.items():
            dv[s] = [x["c"] * x["v"] for x in rows[-20:]]
    ranked = sorted(((sum(v) / len(v), s) for s, v in dv.items() if len(v) >= 10), reverse=True)[:TOP]
    return [{"s": s, "adv": round(a / 1e9, 2)} for a, s in ranked]


def levels_text(static: dict, vwap: float, price: float, side: int) -> str:
    lv = dict(static, VWAP=vwap)
    ahead = sorted(((v, k) for k, v in lv.items() if (v > price if side > 0 else v < price)),
                   reverse=side < 0)[:4]
    return ", ".join(f"{k} {v:.2f} ({(v / price - 1) * 100:+.1f}%)" for v, k in ahead) or "none close"


def main() -> None:
    ap = argparse.ArgumentParser()
    ap.add_argument("--replay", help="a past date: run the morning at full speed, no phone alerts")
    a = ap.parse_args()
    replay = a.replay
    if replay:
        os.environ["NO_PUSH"] = "1"
    now = ny_now()
    d = replay or now.date().isoformat()
    days = [x for x in V.trading_days() if x < d]
    if not replay:
        if now.weekday() >= 5 or not (9 * 60 + 10 <= now.hour * 60 + now.minute <= 9 * 60 + 50):
            print(f"New York time {now:%a %H:%M}: not the morning window, nothing to do.")
            return
    t0 = time.time()
    wl = watch_list(days)
    syms = [w["s"] for w in wl]
    print(f"{d}: watching {len(syms)} stocks: {' '.join(syms)}", flush=True)

    # normal first-30-minute range and volume (20 sessions), yesterday's bars for the levels
    hist: dict[str, list] = {s: [] for s in syms}
    for dd in days[-20:]:
        for s, bb in bars_range(syms, dd, "09:30", hm(UNTIL + 1)).items():
            if len(bb) >= NMIN and bb[0][0] == 570:
                f15 = [b for b in bb if b[0] < 585]
                cum, cl = 0.0, []
                for b in bb[:NMIN]:
                    cum += b[5]
                    cl.append(cum)
                hist[s].append(((max(b[2] for b in f15) - min(b[3] for b in f15)) / bb[0][1], cl))
    rules = {s: {"range15": sum(x[0] for x in h) / len(h),
                 "vol": {k: sum(x[1][k] for x in h if len(x[1]) > k) / len(h) for k in range(NMIN)}, "entry_until": UNTIL}
             for s, h in hist.items() if len(h) >= 10}
    prev = bars_range(syms, days[-1], "09:30", "16:00")
    print(f"history ready ({time.time() - t0:.0f}s)", flush=True)

    state = {"date": d, "watching": wl, "setups": [], "status": "watching", "updated": None, "until": hm(UNTIL),
             "rules": "From the open every stock is checked on each new 1-minute candle. First the opening move: the price "
                      "goes at least 0.5% one way from the open with CVD going the same way (down with CVD falling, or up with "
                      "CVD rising). Then the reversal: the low (or high) holds for 3 minutes with no new price or CVD extreme, "
                      "CVD turns back at least 25% of its move and the price closes beyond the last 3 minutes' highs (or lows). "
                      "Down then up = LONG, up then down = SHORT. Each stock can give one LONG and one SHORT a day. STRONG also "
                      "needs a move of at least 1.5x the stock's usual first-15-minute range and volume at least 2x usual. "
                      "EARLY is a scored reversal with no fixed % or minutes and no CVD condition: right after a session high (or low), when a candle closes back against the move, it scores how far price stretched from VWAP and how fast it got there (both in that stock's typical 1-minute candles today), how far it has come back, volume vs usual, plus a bonus if CVD is still pushing the old way (absorption). Alerts only at a high score. "
                      f"Scanning until {UNTIL // 60}:{UNTIL % 60:02d} New York."}
    cvd: dict[str, dict[int, float]] = {s: {} for s in syms}
    alerted: set[str] = set()
    best: dict = {}                              # best EARLY score per stock and side (for tuning)

    def save(push_git: bool) -> None:
        state["early_best"] = sorted(best.values(), key=lambda x: -x["score"])[:40]
        state["updated"] = ny_now().strftime("%H:%M:%S") if not replay else "replay"
        OUT.parent.mkdir(parents=True, exist_ok=True)
        OUT.write_text(json.dumps(state, indent=1))
        if push_git and not replay and os.environ.get("GIT_PUSH"):
            os.system('git add docs/data/flush/live.json && git commit -qm "Flush scanner live" && '
                      '(git pull -q --rebase && git push -q || true)')

    save(True)
    if not replay:
        notify("Reversal scanner on", f"Watching {len(syms)} stocks from 09:30 to {UNTIL // 60}:{UNTIL % 60:02d} New York.", True)

    def minute_cvd(s: str, m: int) -> tuple[str, int, dict]:
        a_ = f"{m // 60:02d}:{m % 60:02d}"
        b_ = f"{(m + 1) // 60:02d}:{(m + 1) % 60:02d}"
        for tries in range(3):
            try:
                return s, m, V.day_cvd(s, d, b_, a_)
            except Exception as e:               # noqa: BLE001
                err = e
                time.sleep(1)
        print(f"  {s} {a_}: CVD failed ({err})", flush=True)
        return s, m, {}

    def add_setup(s, bb, rule, r, t, tier):
        side = t["side"]
        op = bb[0][1]
        vol = sum(b[5] for b in bb) / rule["vol"][len(bb) - 1]
        setup = {"s": s, "tier": tier, "side": "LONG" if side > 0 else "SHORT", "time": f"{(m + 1) // 60}:{(m + 1) % 60:02d}",
                 "entry": round(t["entry"], 2), "stop": round(t["stop"], 2),
                 "flush_pct": round((t["stop"] / op - 1) * 100, 2), "risk_pct": round(abs(t["entry"] / t["stop"] - 1) * 100, 2),
                 "vol_x": round(vol, 1), **({k: t[k] for k in ("score", "stretch", "speed", "back", "absorb")} if tier == "EARLY" else {}), "cvd_k": round(sum(cvd[s].values()) / 1e3, 1),
                 "vwap": round(r["vwap"][-1], 2), "levels": levels_text(r["static"], r["vwap"][-1], t["entry"], side)}
        state["setups"].append(setup)
        notify(f"{'' if tier == 'WATCH' else tier + ' '}{setup['side']} {s} {setup['time']} at {setup['entry']}",
               (f"Reversal score {setup['score']}: {setup['stretch']} candles from VWAP, {setup['speed']} candles in 10 min, {setup['back']} back off the {'low' if side > 0 else 'high'}{', CVD still pushing the other way (absorption)' if setup['absorb'] else ''}. " if tier == "EARLY" else
                            f"{'Fell' if side > 0 else 'Rose'} {abs(setup['flush_pct']):.1f}% from the open with CVD, now reversing: price and CVD turned {'up' if side > 0 else 'down'}. ") +
               f"Stop {setup['stop']} ({setup['risk_pct']}% away). Volume {setup['vol_x']}x usual. "
               f"VWAP {setup['vwap']}. Next levels: {setup['levels']}.", side > 0)
        return setup

    pool = ThreadPoolExecutor(max_workers=24)
    for m in range(570, UNTIL):                  # the minute that just closed: 09:30 ... 10:29
        if not replay:
            ready = datetime(*map(int, d.split("-")), m // 60, m % 60, tzinfo=NY) + timedelta(minutes=1, seconds=4)
            while ny_now() < ready:
                time.sleep(0.5)
        tm = time.time()
        for s, mm, delta in pool.map(lambda s: minute_cvd(s, m), syms):
            for k, v in delta.items():
                cvd[s][k] = cvd[s].get(k, 0.0) + v
        bars = bars_range(syms, d, "09:30", f"{(m + 1) // 60:02d}:{(m + 1) % 60:02d}")
        new = []
        for s, want in [(s, w) for s in syms for w in (1, -1)]:   # both directions: up-then-down and down-then-up
            bb, rule = bars.get(s, []), rules.get(s)
            if not rule or len(bb) < 5 or bb[0][0] != 570:
                continue
            if (s, want, "EARLY") not in alerted:   # EARLY: scored price reversal, CVD only as a bonus
                sc = F.early_score(bb, cvd[s], rule, want)
                if sc:
                    key = (s, want)
                    if sc["score"] > best.get(key, {}).get("score", -1):
                        best[key] = {"s": s, "side": "LONG" if want > 0 else "SHORT", "time": hm(m + 1), **sc}
                    if sc["score"] >= F.EARLY_MIN_SCORE:
                        alerted.add((s, want, "EARLY"))
                        r = F.run_day(bb, cvd[s], prev.get(s, []), {"loose": True, "side": want})
                        new.append(add_setup(s, bb, rule, r, {**sc, "entry_m": m}, "EARLY"))
            if (s, want) in alerted:
                continue
            r = F.run_day(bb, cvd[s], prev.get(s, []), {**rule, "side": want})          # strong: all the v3 rules
            t, tier = r["trade"], "STRONG"
            if not t or t["entry_m"] < m - 1:
                r = F.run_day(bb, cvd[s], prev.get(s, []), {"loose": True, "entry_until": UNTIL, "side": want})  # watch
                t, tier = r["trade"], "WATCH"
            if not t or t["entry_m"] < m - 1:        # new this minute (or last, if a bar came in late)
                continue
            alerted.add((s, want))
            new.append(add_setup(s, bb, rule, r, t, tier))
        print(f"  {m // 60}:{m % 60:02d} done in {time.time() - tm:.1f}s" +
              (": " + ", ".join(f"{x['side']} {x['s']} {x['entry']}" for x in new) if new else ""), flush=True)
        save(bool(new) or m % 5 == 4)
    state["status"] = "done for today"
    save(True)
    n = len(state["setups"])
    if not replay:
        notify("Reversal scanner done", f"{n} setup{'s' if n != 1 else ''} today" +
               (": " + ", ".join(f"{x['side']} {x['s']}" for x in state["setups"]) if n else "."), True)
    print(f"{n} setups, {time.time() - t0:.0f}s", flush=True)


if __name__ == "__main__":
    main()
