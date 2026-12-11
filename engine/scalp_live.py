"""Live AI scalping alerts: the backtested setups of engine/ai_scalp.py, as fast as the data allows.

Speed (1 Dec 2026, "entrance is key"): instead of downloading each minute after it closes (how flush_live.py works,
several seconds late), this keeps ONE live connection to Alpaca's SIP stream (Algo Trader Plus) and receives every
trade and NBBO quote of the AI basket as it happens. It builds the 1-minute candles and the bid/ask CVD itself
(trade at/above the ask = buy, at/below the bid = sell - the same rule as the backtest's CVD), so when a minute closes
the rules are checked ~0.3 s later (GRACE) and the alert goes out at once:
  * phone: ntfy topic <NTFY_PREFIX>-scalp, urgent priority
  * the page docs/scalp.html: listens to the same ntfy channel (instant) and reads docs/data/scalp/live.json
    (committed on every alert, a few seconds to a minute behind).
The rules are ai_scalp.signals() itself, so a live alert is exactly what the backtest counted.

Tiers
  A  the backtest cells that made money before and after the in-sample cut (research/ai_scalp/report.md):
     pullback SHORT on one of the day's top-3 relative-volume AI stocks (first 5 minutes vs 20 sessions), and
     levelbreak LONG off VWAP (held 3+ times, then broken up on volume with CVD). Phone + page.
  B  every other signal of the three setups: page only (no edge in the backtest). PUSH_ALL=1 pushes them too.
Entries 09:35-11:30 New York (15:35-17:30 Italy). Each alert carries your plan: $2,000 x 5 = $10,000, +$50 = price
0.5% your way, -$100 = 1.0% against. The outcome is tracked live to 12:00 and settled after the close (--resolve).

Robustness: the candles of minutes already closed are replaced every minute by Alpaca's own 1-minute bars (REST),
so VWAP and volume match the backtest; a dropped connection reconnects, and the CVD of the minutes it missed (or
the minutes before a late start) is rebuilt from REST trades + quotes.

    python engine/scalp_live.py                   # live (needs ALPACA_KEY_ID / ALPACA_SECRET_KEY, websockets)
    python engine/scalp_live.py --replay 2026-11-27   # a past morning at full speed from REST data, no push
    python engine/scalp_live.py --resolve         # settle today's alerts with the full day's bars (after 16:00)
    python engine/scalp_live.py --check           # connect, log in, count 15 s of NVDA messages
    python engine/scalp_live.py --test            # one test alert to the phone / page
"""
from __future__ import annotations

import argparse
import asyncio
import json
import os
import sys
import threading
import time
import urllib.request
from collections import defaultdict
from concurrent.futures import ThreadPoolExecutor
from datetime import datetime, timedelta
from pathlib import Path
from zoneinfo import ZoneInfo

sys.path.insert(0, str(Path(__file__).resolve().parent))
import ai_scalp as A  # noqa: E402
import vwap_cvd as V  # noqa: E402

NY = ZoneInfo("America/New_York")
STREAM = os.environ.get("ALPACA_STREAM", "wss://stream.data.alpaca.markets/v2/sip")
OUT_DIR = V.ROOT / "docs" / "data" / "scalp"
LIVE, HIST = OUT_DIR / "live.json", OUT_DIR / "history.json"
BARS_DIR = OUT_DIR / "bars"                    # bars/<date>.json: each alerted stock's 1-minute candles, for the chart
CVD_DIR = OUT_DIR / "cvd"                      # cvd/<date>.json: the live stream's per-minute CVD delta (4 Dec 2026),
                                               # so a replay of that day can show where live and REST data differ
BASKET = A.BASKET
ENTRY_UNTIL = A.LAST + 1                      # 690 = 11:30, last entry
TRACK_UNTIL = int(os.environ.get("TRACK_UNTIL", "720"))   # follow outcomes live to 12:00, then --resolve
GRACE = float(os.environ.get("GRACE", "0.35"))            # seconds after the minute for late prints
PUSH_ALL = os.environ.get("PUSH_ALL") == "1"
SKIP_PRICE = V.SKIP_COND | {"I"}              # odd lots and special prints don't set the candle's price
# Position plan (1 Dec 2026): $2,000 x 5 = $10,000 split into SLOTS positions of POSITION each, so two trades can
# run at once (backtest: +71% vs +8% for one $10,000 position, worst drop -20% vs -64%). Win / stop stay 0.5% / 1%
# of the position: +$25 / -$50 at $5,000.
POSITION = float(os.environ.get("POSITION_USD", "5000"))
SLOTS = int(os.environ.get("SLOTS", "2"))
WIN_PCT, STOP_PCT = A.WIN_USD / A.SIZE, A.STOP_USD / A.SIZE
SITE = os.environ.get("SITE_URL", "https://thejackwar.github.io/signal-desk/")


def hm(m: int) -> str:
    return f"{m // 60:02d}:{m % 60:02d}"


def ny_now() -> datetime:
    return datetime.now(NY)


# ===================================================================== state built from the stream
class Book:
    """Per stock: last NBBO, own 1-minute candles, per-minute CVD delta. Minutes are New York minutes of the day."""

    def __init__(self, d: str):
        u = datetime.fromisoformat(V.utc(d, "09:30").replace("Z", "+00:00"))
        self.off = u.hour * 60 + u.minute - 570                  # UTC minus New York, minutes
        self.bid: dict[str, float] = {}
        self.ask: dict[str, float] = {}
        self.bars: dict[str, dict[int, list]] = defaultdict(dict)  # m -> [o, h, l, c, v, pv]
        self.delta: dict[str, dict[int, float]] = defaultdict(lambda: defaultdict(float))
        self.n = 0
        # feed health (4 Dec 2026): trades of a minute that arrived after that minute was already decided, i.e.
        # the rules ran on incomplete CVD / candles; and the largest delay between a trade print and its arrival
        self.decided = 0
        self.late_n, self.late_vol, self.late_min = 0, 0.0, set()
        self.lag_max = 0.0

    def minute(self, t: str) -> int:
        return V._sec(t) // 60_000_000_000 - self.off

    def quote(self, s: str, bp: float, ap: float) -> None:
        if bp and ap and ap >= bp:
            self.bid[s], self.ask[s] = bp, ap

    def trade(self, s: str, p: float, size: float, conds, m: int) -> None:
        self.n += 1
        if not 570 <= m < 960:
            return
        if m < self.decided:
            self.late_n += 1
            self.late_vol += size
            self.late_min.add(m)
        cs = set(conds or ())
        if not (cs & V.SKIP_COND) and s in self.ask:
            side = 1 if p >= self.ask[s] else -1 if p <= self.bid[s] else 0
            if side:
                self.delta[s][m] += side * size
        b = self.bars[s].get(m)
        if b is None:
            if cs & SKIP_PRICE:
                self.bars[s][m] = [None, None, None, None, size, 0.0]
                return
            self.bars[s][m] = [p, p, p, p, size, p * size]
            return
        b[4] += size
        if cs & SKIP_PRICE:
            return
        if b[0] is None:
            b[0] = b[1] = b[2] = b[3] = p
        else:
            b[1], b[2], b[3] = max(b[1], p), min(b[2], p), p
        b[5] += p * size

    def own_bars(self, s: str, upto: int) -> list[tuple]:
        out = []
        for m in sorted(k for k in self.bars[s] if k < upto):
            o, h, l, c, v, pv = self.bars[s][m]
            if o is not None and v:
                out.append((m, o, h, l, c, v, pv / v if pv else c))
        return out


def merged(rest: list[tuple], own: list[tuple]) -> list[tuple]:
    """Alpaca's bars where it has them, our own candles for the newest minutes."""
    last = rest[-1][0] if rest else 0
    return list(rest) + [b for b in own if b[0] > last]


# ===================================================================== REST helpers
def bars_range(syms, d, a, b):
    raw = V.paged("bars", "bars", {"symbols": ",".join(syms), "timeframe": "1Min", "start": V.utc(d, a),
                                   "end": V.utc(d, b), "limit": "10000", "adjustment": "split", "feed": "sip"})
    out = {}
    for s, rows in raw.items():
        out[s] = [(m, x["o"], x["h"], x["l"], x["c"], x["v"], x.get("vw") or x["c"])
                  for x in rows for dd, m in [V.minute(x["t"])] if dd == d and 570 <= m < 960 and x.get("v")]
    return out


def first5_history(days: list[str]) -> dict[str, list[float]]:
    h: dict[str, list[float]] = defaultdict(list)
    for d in days[-20:]:
        for s, bb in bars_range(BASKET, d, "09:30", "09:35").items():
            if bb and bb[0][0] == 570:
                h[s].append(sum(b[5] for b in bb))
    return h


def write_bars(d: str, bars: dict[str, list[tuple]]) -> None:
    """The alerted stocks' 1-minute candles of that day: {sym: [[minute, o, h, l, c, v], ...]} (chart.html?sc=...)."""
    BARS_DIR.mkdir(parents=True, exist_ok=True)
    f = BARS_DIR / f"{d}.json"
    old = json.loads(f.read_text()) if f.exists() else {}
    for s, bb in bars.items():
        if bb:
            old[s] = [[b[0], round(b[1], 4), round(b[2], 4), round(b[3], 4), round(b[4], 4), int(b[5])] for b in bb]
    f.write_text(json.dumps(old, separators=(",", ":")))


def notify(title: str, msg: str, tags: str, urgent: bool, quiet: bool = False) -> None:
    prefix = os.environ.get("NTFY_PREFIX", "").strip()
    if not prefix or os.environ.get("NO_PUSH"):
        print(f"  (no phone push) {title}: {msg}", flush=True)
        return
    req = urllib.request.Request(f"https://ntfy.sh/{prefix}-scalp", data=msg.encode(), method="POST",
                                 headers={"Title": title, "Tags": tags, "Priority": "5" if urgent else "2" if quiet else "3",
                                          "Click": SITE + "scalp.html"})
    try:
        urllib.request.urlopen(req, timeout=10).read()
    except Exception as e:                                            # noqa: BLE001
        print(f"  push failed: {e}", flush=True)


def best_time(setup: str, at: int) -> bool:
    """The times that carried the tier-A profit in the backtest (found on the same data: being checked live).
    Pullback shorts 10:00-11:00 New York; VWAP breakout longs any time but 10:00-10:30."""
    m = at - 1
    if setup == "pullback":
        return 600 <= m < 660
    if setup == "levelbreak":
        return not 600 <= m < 630
    return None                                   # no time rule tested for the other setups


def ctx_skip(sig: dict) -> str | None:
    """CVD context rules (4 Dec 2026, research/ai_scalp/report.md "CVD context rules"): each one raised the average
    trade in BOTH the first part and the unseen months. Returns why the signal fails its rule, or None.
      VWAP breakout / ORB longs: VWAP must be rising over the last 30 minutes
      level-break / ORB shorts: CVD must be moving price (price-delta correlation >= 0.2 over 15 minutes)
      flush-and-base (tier-A version): the session CVD must be on the trade's side"""
    st, side = sig["setup"], sig["side"]
    if side > 0 and (st == "orb" or (st == "levelbreak" and sig.get("level") == "VWAP")):
        if sig.get("vw30") is not None and sig["vw30"] <= 0:
            return "VWAP not rising (30 min)"
    if side < 0 and st in ("orb", "levelbreak"):
        if sig.get("flow_corr") is not None and sig["flow_corr"] < 0.2:
            return "CVD not moving price"
    if st == "flushbase" and sig.get("cvd_rel") is not None and sig["cvd_rel"] <= -0.02:
        if sig.get("cvd_sess") is not None and sig["cvd_sess"] <= 0:
            return "session CVD against the trade"
    return None


def tier_a(sig: dict, top3: bool) -> bool:
    """The backtest cells that made money in both halves (research/ai_scalp/report.md, 1 Dec 2026), minus the
    signals that fail their CVD context rule (4 Dec 2026)."""
    if ctx_skip(sig):
        return False
    return ((sig["setup"] == "pullback" and sig["side"] < 0 and top3)
            or (sig["setup"] == "levelbreak" and sig["side"] > 0 and sig.get("level") == "VWAP")
            # 2 Dec 2026: flush to a new extreme, a tight base, CVD kept pushing into it while price held (absorbed);
            # both sides; 649 trades, 70.0% wins, +$2.62 at $5,000, positive in both halves
            or (sig["setup"] == "flushbase" and sig.get("cvd_rel") is not None and sig["cvd_rel"] <= -0.02))


WATCH_SETUPS = {"flushbase", "cvdbase", "retest_abs", "retest_div"}   # Giacomo's chart patterns without a tested edge
WATCH_PUSH = os.environ.get("WATCH_PUSH", "0") == "1"     # off: as rules they fire ~100 times a day (2 Dec 2026)


# ===================================================================== the scanner (stream or replay)
class Scanner:
    def __init__(self, d: str, replay: bool):
        self.d, self.replay = d, replay
        self.book = Book(d)
        self.rest: dict[str, list[tuple]] = {}
        self.cvd_fix: dict[str, dict[int, float]] = defaultdict(dict)   # REST-rebuilt minutes (gaps)
        self.hist5: dict[str, list[float]] = {}
        self.prev: dict[str, list[tuple]] = {}                          # yesterday's bars: levels for levelbreak
        self.top3: set[str] = set()
        self.rvol: dict[str, float] = {}
        self.seen: set[tuple] = set()
        self.state = {"date": d, "status": "watching", "updated": None, "basket": BASKET, "top3": [],
                      "alerts": [], "plan": {"account": A.ACCOUNT, "leverage": A.LEVERAGE, "position": POSITION,
                                             "slots": SLOTS, "win_usd": round(POSITION * WIN_PCT),
                                             "stop_usd": round(POSITION * STOP_PCT)},
                      "rules": "Four setups on 1-minute candles of 32 AI stocks, entries 09:35-11:30 New York, longs and "
                               "shorts (mirror rules): pullback to VWAP with a CVD turn, opening-range breakout with order "
                               "flow, absorption at a new high/low, and a level held then broken. Tier A (phone) = the two "
                               "that made money both before and after the in-sample cut in the backtest: (1) pullback SHORT "
                               "on one of the day's 3 stocks with the highest first-5-minute relative volume (about 71% wins, "
                               "+$6 a trade) and (2) VWAP held 3+ times then broken UP on 1.5x volume with CVD rising (about "
                               "69% wins). 66.7% wins are needed to break even (win 0.5%, stop 1%); before costs. Plan: "
                               "$2,000 x 5 split into 2 positions of $5,000 (+$25 / -$50 each), so two trades can run at "
                               "once; an alert that comes while both are in use is marked 'both positions busy' and left out "
                               "of the paper record. * = best time: pullback shorts 10:00-11:00 New York, VWAP longs any time "
                               "but 10:00-10:30 (found on the backtest data, being checked live). "
                               "Since 2 Dec also tier A: flush to a new high/low, a tight base, CVD kept pushing into it "
                               "while price held (absorbed), then the break back the other way (70% wins, +$2.6 at $5,000). "
                               "WATCH (page only, tagged in tier B): your chart patterns without a tested edge - flush and "
                               "base, flat base with CVD building, retest of the high/low; as rules they fire ~100 times a "
                               "day, so they are not pushed. "
                               "Tier B = everything else (no edge in the backtest), on this page only. "
                               "Since 4 Dec, CVD rules (they lifted the average in both test periods): VWAP breakout and ORB "
                               "longs need VWAP rising over 30 min; level-break and ORB shorts need CVD actually moving price; "
                               "tier-A flush-and-base needs the session CVD on its side. Failing ones are marked 'CVD rule: skip' "
                               "(and drop to tier B). 'CVD absorbed' = price moving against the trade while CVD goes with it "
                               "(SNDK 3 Dec): a warning only, since in the backtest those trades still won."}
        self.pool = ThreadPoolExecutor(max_workers=16)
        self._pushing = threading.Lock()
        self._want_push = False

    # ---- data for one stock up to (not including) minute `upto`
    def day(self, s: str, upto: int):
        bb = merged([b for b in self.rest.get(s, []) if b[0] < upto], self.book.own_bars(s, upto))
        dl = dict(self.book.delta[s])
        dl.update(self.cvd_fix.get(s, {}))
        return bb, dl

    def set_top3(self) -> None:
        for s in BASKET:
            bb = [b for b in self.rest.get(s, []) if b[0] < 575] or self.book.own_bars(s, 575)
            h = self.hist5.get(s, [])
            if bb and len(h) >= 10 and sum(h):
                self.rvol[s] = sum(b[5] for b in bb) / (sum(h) / len(h))
        self.top3 = set(sorted(self.rvol, key=lambda s: -self.rvol[s])[:3])
        self.state["top3"] = [{"s": s, "rvol": round(self.rvol[s], 2)} for s in
                              sorted(self.top3, key=lambda s: -self.rvol[s])]
        print(f"  top 3 by first-5-minute relative volume: "
              f"{', '.join(f'{s} {self.rvol[s]:.1f}x' for s in sorted(self.top3, key=lambda s: -self.rvol[s]))}",
              flush=True)

    def decide(self, m: int) -> list[dict]:
        """Minute m just closed: run the backtest's rules on every stock, return the new alerts."""
        if m == 574:
            self.set_top3()
        new = []
        if m + 1 > ENTRY_UNTIL:
            return new
        for s in BASKET:
            bb, dl = self.day(s, m + 1)
            if not bb or bb[0][0] != 570:
                continue
            for sig in A.signals(bb, dl, self.prev.get(s)):
                key = (s, sig["setup"], sig["side"], sig["at"])
                if sig["at"] != m + 1 or key in self.seen:
                    continue
                self.seen.add(key)
                tier = "A" if tier_a(sig, s in self.top3) else "B"
                e, side = sig["entry"], sig["side"]
                a = {"s": s, "tier": tier, "setup": sig["setup"], "side": "LONG" if side > 0 else "SHORT",
                     "time": hm(m + 1), "at": m + 1, "entry": round(e, 2),
                     "target": round(e * (1 + side * WIN_PCT), 2),
                     "stop": round(e * (1 - side * STOP_PCT), 2),
                     "pos": POSITION, "best_time": best_time(sig["setup"], m + 1) if tier == "A" else None,
                     "watch": tier == "B" and sig["setup"] in WATCH_SETUPS, "cvd_rel": sig.get("cvd_rel"),
                     "ctx_skip": ctx_skip(sig), "absorbed": bool(sig.get("absorbed")),
                     "flow_corr": sig.get("flow_corr"), "vw30": sig.get("vw30"),
                     "structure_stop": round(sig["stop"], 2), "vwap_pct": sig["stretch"], "level": sig.get("level"),
                     "rvol": round(self.rvol[s], 2) if s in self.rvol else None, "top3": s in self.top3,
                     "detected": None, "result": "open", "usd": None}
                new.append(a)
        return new

    def track(self, upto: int) -> None:
        for a in self.state["alerts"]:
            if a["result"] != "open":
                continue
            bb, _ = self.day(a["s"], upto)
            r = A.simulate_usd({"side": 1 if a["side"] == "LONG" else -1, "entry": a["entry"], "at": a["at"]}, bb)
            if r and r["why"] in ("target", "stop"):
                a["result"], a["usd"], a["closed"] = ("WIN" if r["why"] == "target" else "LOSS"), \
                    round(r["pct"] / 100 * a.get("pos", POSITION), 2), hm(a["at"] + r["min"])
                a["closed_at"] = a["at"] + r["min"]

    def slot_free(self, at: int) -> bool:
        """Is one of your SLOTS positions free at minute `at`? (tier-A alerts taken earlier and not closed yet)"""
        busy = [x for x in self.state["alerts"] if x["tier"] == "A" and x.get("taken")
                and (x["result"] == "open" or x.get("closed_at", 0) > at)]
        return len(busy) < SLOTS

    def emit(self, m: int, new: list[dict], t_close: float) -> None:
        for a in new:
            a["detected"] = round(time.time() - t_close, 2) if not self.replay else None
            if a["tier"] == "A":
                a["taken"] = self.slot_free(a["at"])
            self.state["alerts"].append(a)
            setup = {"pullback": "Pullback to VWAP + CVD turn", "orb": "Opening-range breakout + CVD",
                     "absorption": "Absorption at a new extreme",
                     "levelbreak": f"Level held, then breakout ({a.get('level', 'level')})",
                     "flushbase": "Flush, base, then breakout", "retest_abs": "Retest of the high/low, CVD absorbed",
                     "retest_div": "Retest of the high/low, CVD divergence",
                     "cvdbase": "Flat base with CVD building, then breakout"}[a["setup"]]
            if a["tier"] == "A" or PUSH_ALL or (a.get("watch") and WATCH_PUSH):
                w, st_ = round(a["pos"] * WIN_PCT), round(a["pos"] * STOP_PCT)
                head = ("BOTH POSITIONS BUSY - " if a["tier"] == "A" and not a.get("taken") else "") + \
                       ("WATCH (no tested edge) - " if a.get("watch") else "") + \
                       ("ABSORBED? - " if a.get("absorbed") else "") + ("* " if a.get("best_time") else "")
                notify(f"{head}{a['side']} {a['s']} {a['entry']}  ({a['time']} NY)",
                       f"{setup}{({'pullback': ' - TOP-3 SHORT (tested)', 'levelbreak': ' - VWAP BREAKOUT LONG (tested)', 'flushbase': ' - SELLERS ABSORBED (tested)' if a['side'] == 'LONG' else ' - BUYERS ABSORBED (tested)'}.get(a['setup'], '')) if a['tier'] == 'A' else ' (no edge in the test: your call)'}"
                       f"{' - best time' if a.get('best_time') else ''}."
                       f" ${a['pos']:,.0f} position: win +${w} at {a['target']}, stop -${st_} at {a['stop']}. Structure stop {a['structure_stop']}."
                       f" {a['vwap_pct']:+.2f}% from VWAP. Rel. volume {a['rvol']}x."
                       + (" Warning: price is moving against the trade while CVD goes with it (flow being absorbed,"
                          " like SNDK 3 Dec) - check the tape." if a.get("absorbed") else ""),
                       "chart_with_downwards_trend" if a["side"] == "SHORT" else "chart_with_upwards_trend",
                       a["tier"] == "A", quiet=a.get("watch", False))
            print(f"  {hm(m + 1)} {a['tier']} {a['side']} {a['s']} {a['setup']} at {a['entry']}"
                  + (f" (+{a['detected']}s)" if a["detected"] is not None else ""), flush=True)

    def save(self, push_git: bool) -> None:
        self.state["updated"] = ny_now().strftime("%H:%M:%S") if not self.replay else "replay"
        if not self.replay:
            b = self.book
            self.state["feed"] = {"late_trades": b.late_n, "late_volume": int(b.late_vol),
                                  "late_minutes": len(b.late_min), "max_lag_s": round(b.lag_max, 2)}
        OUT_DIR.mkdir(parents=True, exist_ok=True)
        LIVE.write_text(json.dumps(self.state, indent=1))
        syms = {a["s"] for a in self.state["alerts"]}
        if syms:
            write_bars(self.d, {s: self.day(s, 960)[0] for s in syms})
        if push_git and not self.replay and os.environ.get("GIT_PUSH"):
            self._want_push = True
            if not self._pushing.locked():
                self.pool.submit(self._push)

    def _push(self) -> None:
        """Publish live.json without blocking the scan. Other workflows push to main every ~2 minutes in market
        hours, so retry on a rejected push; one push at a time, and a save during a push is sent right after."""
        with self._pushing:
            while self._want_push:
                self._want_push = False
                os.system('git add docs/data/scalp && git commit -qm "Scalp alerts live" >/dev/null 2>&1')
                for _ in range(5):
                    if os.system("git pull -q --rebase >/dev/null 2>&1 && git push -q >/dev/null 2>&1") == 0:
                        break
                    os.system("git rebase --abort >/dev/null 2>&1")
                    time.sleep(2)
                else:
                    print("  page update: push failed 5 times, next save retries", flush=True)

    # ---- REST refresh / gap repair (run in threads)
    def refresh_rest(self, upto: int) -> None:
        try:
            got = bars_range(BASKET, self.d, "09:30", hm(upto))
            for s, bb in got.items():
                self.rest[s] = bb
        except Exception as e:                                        # noqa: BLE001
            print(f"  REST bars refresh failed: {e}", flush=True)

    def repair_cvd(self, m0: int, m1: int) -> None:
        """Rebuild CVD for minutes m0..m1-1 from REST trades + quotes (late start or a dropped connection)."""
        if m1 <= m0:
            return
        print(f"  rebuilding CVD {hm(m0)}-{hm(m1)} from REST", flush=True)

        def one(s):
            try:
                return s, V.day_cvd(s, self.d, hm(m1), hm(m0))
            except Exception as e:                                    # noqa: BLE001
                print(f"  {s}: CVD rebuild failed ({e})", flush=True)
                return s, None
        for s, dl in self.pool.map(one, BASKET):
            if dl is not None:
                fix = self.cvd_fix[s]
                for m in range(m0, m1):
                    fix[m] = dl.get(m, 0.0)


# ===================================================================== live
class Busy(Exception):
    """Alpaca refused the stream: the account's one live connection is in use elsewhere."""


async def live(sc: Scanner) -> None:
    import websockets                                                # installed by the workflow
    loop = asyncio.get_running_loop()
    key, sec = os.environ["ALPACA_KEY_ID"], os.environ["ALPACA_SECRET_KEY"]
    book = sc.book
    connected_from: list[int] = []                                   # minute each connection started
    busy_told: list[int] = []
    gaps: list[tuple[int, int]] = []

    async def reader():
        tries = 0
        while True:
            try:
                async with websockets.connect(STREAM, max_size=None, ping_interval=20, ping_timeout=20) as ws:
                    print("  stream: " + await ws.recv(), flush=True)
                    await ws.send(json.dumps({"action": "auth", "key": key, "secret": sec}))
                    msg = await ws.recv()
                    print("  stream: " + msg, flush=True)
                    if '"authenticated"' not in msg:
                        if "406" in msg or "connection limit" in msg:
                            raise Busy(msg)
                        raise RuntimeError(msg)
                    await ws.send(json.dumps({"action": "subscribe", "trades": BASKET, "quotes": BASKET}))
                    now = ny_now()
                    mnow = now.hour * 60 + now.minute
                    if connected_from and mnow >= 570:
                        gaps.append((connected_from[-1], mnow + 1))   # rebuild the minutes around the drop
                    connected_from.append(mnow)
                    tries = 0
                    async for raw in ws:
                        msgs = json.loads(raw)
                        for x in reversed(msgs):                      # arrival delay of the newest trade
                            if x.get("T") == "t":
                                book.lag_max = max(book.lag_max, time.time() - V._sec(x["t"]) / 1e9)
                                break
                        for x in msgs:
                            T = x.get("T")
                            if T == "q":
                                book.quote(x["S"], x.get("bp"), x.get("ap"))
                            elif T == "t":
                                book.trade(x["S"], x["p"], x["s"], x.get("c"), book.minute(x["t"]))
                            elif T == "error":
                                print(f"  stream error: {x}", flush=True)
            except Busy as e:
                # Alpaca allows one live connection per account: something else is using it. Tell the phone once,
                # keep trying every 10 s all morning (the alerts start as soon as the other connection closes).
                print(f"  stream busy ({e}): another connection uses these Alpaca keys", flush=True)
                if not busy_told:
                    busy_told.append(1)
                    notify("Scalp alerts BLOCKED", "Another app or script is connected to your Alpaca live stream "
                           "with the same keys (Alpaca allows one). Close it: the scanner retries every 10 s.",
                           "warning", True)
                await asyncio.sleep(10)
            except Exception as e:                                    # noqa: BLE001
                tries += 1
                print(f"  stream dropped ({e}); reconnecting ({tries})", flush=True)
                if tries > 30:
                    raise
                await asyncio.sleep(min(5, tries))

    async def clock():
        start = ny_now()
        m_start = start.hour * 60 + start.minute
        if m_start >= 570:                                           # late start: rebuild what we missed
            await loop.run_in_executor(None, sc.repair_cvd, 570, m_start + 1)
            await loop.run_in_executor(None, sc.refresh_rest, m_start + 1)
        sc.save(True)
        for m in range(max(570, m_start), TRACK_UNTIL):
            close = datetime(*map(int, sc.d.split("-")), (m + 1) // 60, (m + 1) % 60, tzinfo=NY)
            wait = (close - ny_now()).total_seconds() + GRACE
            if wait > 0:
                await asyncio.sleep(wait)
            t_close = close.timestamp()
            while gaps and gaps[0][1] <= m + 1:
                g = gaps.pop(0)
                await loop.run_in_executor(None, sc.repair_cvd, g[0], g[1])
            if m == 574:
                await loop.run_in_executor(None, sc.refresh_rest, 575)   # exact first-5-minute volume
            new = sc.decide(m)
            book.decided = m + 1
            sc.track(m + 1)
            sc.emit(m, new, t_close)
            if new or m % 5 == 4:
                sc.save(True)
            if m % 10 == 0:
                print(f"  {hm(m + 1)} {book.n:,} trades so far", flush=True)
            loop.run_in_executor(None, sc.refresh_rest, m + 1)          # Alpaca's bars for the closed minutes
        sc.state["status"] = "done for today (settled after the close)"
        save_live_cvd(sc)
        sc.save(True)

    rd = asyncio.create_task(reader())
    try:
        await clock()
    finally:
        rd.cancel()


# ===================================================================== replay / resolve / check
def save_live_cvd(sc: Scanner) -> None:
    """The stream's per-minute CVD delta 09:30-11:30 for every stock (what the live rules actually saw)."""
    try:
        CVD_DIR.mkdir(parents=True, exist_ok=True)
        js = {s: {str(m): round(v) for m, v in sorted(sc.day(s, ENTRY_UNTIL)[1].items()) if 570 <= m < ENTRY_UNTIL}
              for s in BASKET}
        (CVD_DIR / f"{sc.d}.json").write_text(json.dumps(js, separators=(",", ":")))
    except Exception as e:                                            # noqa: BLE001
        print(f"  live CVD not saved: {e}", flush=True)


def compare_live(sc: Scanner) -> None:
    """Replay of a day that ran live: how the live alerts and the live CVD differ from the REST rebuild."""
    k = lambda a: (a["s"], a["setup"], a["side"], a["at"])                       # noqa: E731
    if HIST.exists():
        live = [h for h in json.loads(HIST.read_text()) if h.get("date") == sc.d]
        if live:
            L_, R_ = {k(a) for a in live}, {k(a) for a in sc.state["alerts"]}
            LA, RA = {k(a) for a in live if a["tier"] == "A"}, {k(a) for a in sc.state["alerts"] if a["tier"] == "A"}
            print(f"live vs replay alerts: live {len(L_)}, replay {len(R_)}, both {len(L_ & R_)}; tier A: live "
                  f"{len(LA)}, replay {len(RA)}, both {len(LA & RA)}; only live {sorted(LA - RA)}, "
                  f"only replay {sorted(RA - LA)}", flush=True)
    f = CVD_DIR / f"{sc.d}.json"
    if f.exists():
        lv = json.loads(f.read_text())
        agree = tot = 0
        worst = []
        for s in BASKET:
            a, b = lv.get(s, {}), sc.cvd_fix.get(s, {})
            n = same = 0
            for m in range(570, ENTRY_UNTIL):
                x, y = a.get(str(m), 0), b.get(m, 0.0)
                if x or y:
                    n += 1
                    same += (x > 0) == (y > 0)
            agree, tot = agree + same, tot + n
            if n:
                worst.append((same / n, s))
        if tot:
            print(f"live vs REST CVD: per-minute delta has the same sign {100 * agree / tot:.1f}% of the time; "
                  f"worst {', '.join(f'{s} {100 * r:.0f}%' for r, s in sorted(worst)[:5])}", flush=True)


def replay(d: str) -> Scanner:
    """A past morning at full speed: REST bars + CVD (cache if present), minute by minute through decide()."""
    os.environ["NO_PUSH"] = "1"
    sc = Scanner(d, True)
    days = [x for x in V.trading_days() if x < d]
    sc.hist5 = first5_history(days)
    sc.prev = bars_range(BASKET, days[-1], "09:30", "16:00")
    full = bars_range(BASKET, d, "09:30", "16:00")
    cache = V.load_cache()
    for s in BASKET:
        dl = cache.get(f"{s}|{d}")
        if dl is None or min(dl, default=999) >= 690:          # no morning CVD cached (late window only)
            try:
                dl = V.day_cvd(s, d, "11:30", "09:30")
            except Exception as e:                                   # noqa: BLE001
                print(f"  {s}: no CVD ({e})", flush=True)
                dl = {}
        sc.cvd_fix[s] = dict(dl)
    for m in range(570, ENTRY_UNTIL):
        sc.rest = {s: [b for b in bb if b[0] <= m] for s, bb in full.items()}
        new = sc.decide(m)
        sc.track(m + 1)
        sc.emit(m, new, time.time())
    sc.rest = full
    sc.track(960)
    dump = [x for x in os.environ.get("DUMP", "").split(",") if x]
    if dump:                                     # minute bars + VWAP + CVD for a close look (research/ai_scalp/study/)
        st_dir = V.ROOT / "research" / "ai_scalp" / "study"
        st_dir.mkdir(parents=True, exist_ok=True)
        js = {}
        for s in dump:
            bb = full.get(s, [])
            vw, cv = A.series(bb, sc.cvd_fix.get(s, {}))
            js[s] = [[b[0], b[1], b[2], b[3], b[4], int(b[5]), round(w, 3), round(c)] for b, w, c in zip(bb, vw, cv)]
        (st_dir / f"{d}.json").write_text(json.dumps(js, separators=(",", ":")))
    sc.state["status"] = f"replay of {d} (a past morning, as a preview)"
    compare_live(sc)
    if not full:
        print(f"{d}: no bars - not a trading day?", flush=True)
    # parity with the backtest: the same signals as ai_scalp on the whole day
    want = {(s, x["setup"], x["side"], x["at"]) for s in BASKET if full.get(s)
            for x in A.signals(full[s], sc.cvd_fix[s], sc.prev.get(s)) if x["at"] <= ENTRY_UNTIL}
    got = {(a["s"], a["setup"], 1 if a["side"] == "LONG" else -1, a["at"]) for a in sc.state["alerts"]}
    print(f"parity with the backtest: {len(got)} live alerts, {len(want)} backtest signals, "
          f"{'IDENTICAL' if got == want else f'DIFFERENT: only live {sorted(got - want)[:5]}, only test {sorted(want - got)[:5]}'}",
          flush=True)
    return sc


def resolve() -> None:
    if not LIVE.exists():
        print("no live.json")
        return
    st = json.loads(LIVE.read_text())
    if str(st.get("status", "")).startswith("replay"):
        # 4 Dec 2026: live.json holds a replay (no live run today); settling it would overwrite that date's real
        # live record in history.json with the replay's alerts
        print(f"live.json is a {st['status']}: nothing live to settle", flush=True)
        return
    d = st["date"]
    full = bars_range(BASKET, d, "09:30", "16:00")
    for a in st["alerts"]:
        bb = full.get(a["s"], [])
        r = A.simulate_usd({"side": 1 if a["side"] == "LONG" else -1, "entry": a["entry"], "at": a["at"]}, bb)
        if r:
            a["result"] = {"target": "WIN", "stop": "LOSS"}.get(r["why"], "CLOSED 15:55")
            a["usd"], a["closed"] = round(r["pct"] / 100 * a.get("pos", POSITION), 2), hm(a["at"] + r["min"])
    write_bars(d, {s: full.get(s, []) for s in {a["s"] for a in st["alerts"]}})
    st["status"] = "settled"
    LIVE.write_text(json.dumps(st, indent=1))
    hist = json.loads(HIST.read_text()) if HIST.exists() else []
    hist = [h for h in hist if h.get("date") != d] + [{"date": d, **a} for a in st["alerts"]]
    HIST.write_text(json.dumps(hist, indent=1))
    A_ = [h for h in hist if h["tier"] == "A" and h.get("usd") is not None and h.get("taken", True)]
    print(f"{d}: settled {len(st['alerts'])} alerts; tier A all-time {len(A_)} trades, "
          f"{sum(h['usd'] for h in A_):+.0f}$", flush=True)
    edge_watch(A_)


EDGE = OUT_DIR / "edge.json"
EDGE_N, EDGE_MIN = 50, 30          # judge the last 50 taken tier-A trades; say nothing before 30
NEED = 100 * STOP_PCT / (WIN_PCT + STOP_PCT)       # 66.7%: break-even win rate with +0.5% / -1%


def edge_watch(trades: list[dict]) -> dict:
    """Is the edge still there? Win rate of the last EDGE_N taken tier-A trades vs the 66.7% break-even. Phone
    warning when it drops under (and once more when it recovers), so a fading theme shows up before a bad month."""
    last = trades[-EDGE_N:]
    n = len(last)
    win = 100 * sum(t["usd"] > 0 for t in last) / n if n else None
    usd = sum(t["usd"] for t in last) if n else 0.0
    status = "too few" if n < EDGE_MIN else "ok" if win >= NEED else "warning"
    old = json.loads(EDGE.read_text()).get("status") if EDGE.exists() else None
    js = {"n": n, "win": round(win, 1) if win is not None else None, "usd": round(usd), "need": round(NEED, 1),
          "status": status, "since": last[0]["date"] if last else None, "updated": ny_now().strftime("%Y-%m-%d")}
    EDGE.parent.mkdir(parents=True, exist_ok=True)
    EDGE.write_text(json.dumps(js, indent=1))
    if status == "warning" and old != "warning":
        notify("Scalp edge WARNING", f"The last {n} tier-A trades won {win:.1f}% (break-even {NEED:.1f}%), "
               f"{usd:+.0f}$. The setups may have stopped working: pause or size down, and check the theme table on "
               f"the scalp page.", "warning", True)
    elif status == "ok" and old == "warning":
        notify("Scalp edge back", f"The last {n} tier-A trades won {win:.1f}% again (break-even {NEED:.1f}%).",
               "white_check_mark", False)
    print(f"edge watch: {status} ({n} trades, {win if win is None else round(win, 1)}% wins)", flush=True)
    return js


async def check() -> None:
    import websockets
    key, sec = os.environ["ALPACA_KEY_ID"], os.environ["ALPACA_SECRET_KEY"]
    n = defaultdict(int)
    async with websockets.connect(STREAM, max_size=None) as ws:
        print(await ws.recv())
        await ws.send(json.dumps({"action": "auth", "key": key, "secret": sec}))
        print(await ws.recv())
        await ws.send(json.dumps({"action": "subscribe", "trades": ["NVDA"], "quotes": ["NVDA"]}))
        t0 = time.time()
        while time.time() - t0 < 15:
            try:
                raw = await asyncio.wait_for(ws.recv(), 15 - (time.time() - t0))
            except asyncio.TimeoutError:
                break
            for x in json.loads(raw):
                n[x.get("T")] += 1
                if x.get("T") in ("subscription", "error"):
                    print(x)
    print(f"15 s of NVDA: {dict(n)} (few or none outside US market hours is normal)")


def main() -> None:
    ap = argparse.ArgumentParser()
    ap.add_argument("--replay")
    ap.add_argument("--resolve", action="store_true")
    ap.add_argument("--check", action="store_true")
    ap.add_argument("--test", action="store_true", help="send a test alert to the phone and the page")
    a = ap.parse_args()
    if a.test:
        if not os.environ.get("NTFY_PREFIX", "").strip():
            print("NTFY_PREFIX is not set: no phone alerts (repo Settings > Secrets and variables > Actions > Variables)")
            sys.exit(1)
        notify("TEST: * SHORT NVDA 180.00  (test, not a trade)",
               "This is a test of the scalp alerts. A real alert looks like this: Pullback to VWAP + CVD turn - "
               "TOP-3 SHORT (tested) - best time. $5,000 position: win +$25 at 179.10, stop -$50 at 181.80.",
               "test_tube", True)
        print("test alert sent to the -scalp channel", flush=True)
        return
    if a.check:
        asyncio.run(check())
        return
    if a.resolve:
        resolve()
        return
    if a.replay:
        sc = replay(a.replay)
        sc.save(False)
        return
    now = ny_now()
    if now.weekday() >= 5 or not (9 * 60 + 10 <= now.hour * 60 + now.minute <= 11 * 60 + 20):
        print(f"New York time {now:%a %H:%M}: not the morning window, nothing to do.")
        return
    d = now.date().isoformat()
    days = [x for x in V.trading_days() if x < d]
    sc = Scanner(d, False)
    t0 = time.time()
    sc.hist5 = first5_history(days)
    sc.prev = bars_range(BASKET, days[-1], "09:30", "16:00")
    print(f"{d}: streaming {len(BASKET)} AI stocks, history ready in {time.time() - t0:.0f}s", flush=True)
    notify("Scalp alerts on", f"Streaming {len(BASKET)} AI stocks. Entries 09:35-11:30 New York.", "eyes", False)
    asyncio.run(live(sc))
    A_ = [a for a in sc.state["alerts"] if a["tier"] == "A"]
    notify("Scalp alerts done", f"{len(A_)} tier-A alert{'s' if len(A_) != 1 else ''} today" +
           (": " + ", ".join(f"{a['side']} {a['s']} {a['result']}" for a in A_) if A_ else "."), "checkered_flag", False)


if __name__ == "__main__":
    main()
