#!/usr/bin/env python3
"""
Session Anatomy — full single-day analysis of the top S&P 500 names + ANT + SPCX.

Data (Alpaca, Algo Trader Plus / SIP):
  * 1-minute bars 04:00-20:00 ET (pre-market, regular, after-hours)
  * every trade of the regular session -> real tick-by-tick CVD, big prints
  * 60 daily bars for context (ATR, average volume, prior-day levels)

Outputs (in --out):
  session_<date>.json   all series + metrics (feeds the dashboard / the site)
  metrics_<date>.csv    one row per ticker, every measured number
  report_<date>.html    self-contained dashboard (Plotly via CDN)

Usage:
  ALPACA_API_KEY=... ALPACA_SECRET_KEY=... python analyze_session.py --date 2026-11-30
  python analyze_session.py --synthetic        # offline test with fake data
"""
import argparse, json, math, os, sys, time, threading
from concurrent.futures import ThreadPoolExecutor, as_completed
from datetime import datetime, timedelta, timezone
from zoneinfo import ZoneInfo

import numpy as np
import pandas as pd

ET = ZoneInfo("America/New_York")
DATA = "https://data.alpaca.markets"

# Top 50 S&P 500 by market cap (late-2026 snapshot — edit freely) + the two new mega IPOs.
TOP50 = ["NVDA","AAPL","MSFT","GOOGL","AMZN","META","AVGO","TSLA","BRK.B","JPM",
         "LLY","WMT","V","ORCL","MA","XOM","NFLX","JNJ","COST","PLTR",
         "ABBV","HD","BAC","AMD","PG","UNH","GE","CVX","KO","CSCO",
         "WFC","IBM","MU","MS","CAT","GS","AXP","PM","CRM","TMUS",
         "MRK","RTX","ABT","MCD","LRCX","AMAT","LIN","PEP","DIS","INTU"]
EXTRA = ["ANT", "SPCX"]
BENCH = ["SPY", "QQQ"]

# trade conditions that are not real-time auction prints (excluded from CVD sign logic)
SKIP_COND = {"W", "C", "N", "Z", "U", "4", "7", "9", "B", "G", "H", "M", "P", "Q", "V", "O", "5", "6"}  # incl. opening/closing auction prints


# ───────────────────────────── data access ─────────────────────────────
class Alpaca:
    def __init__(self):
        k = (os.getenv("ALPACA_API_KEY") or os.getenv("APCA_API_KEY_ID") or os.getenv("ALPACA_KEY_ID")
             or os.getenv("ALPACA_KEY"))
        s = (os.getenv("ALPACA_SECRET_KEY") or os.getenv("APCA_API_SECRET_KEY") or os.getenv("ALPACA_SECRET"))
        if not k or not s:
            sys.exit("Missing Alpaca keys (ALPACA_API_KEY / ALPACA_SECRET_KEY or APCA_* env vars).")
        import requests
        self.s = requests.Session()
        self.s.headers.update({"APCA-API-KEY-ID": k, "APCA-API-SECRET-KEY": s})
        self.lock = threading.Lock()
        self.calls = 0

    def get(self, path, params):
        for attempt in range(6):
            r = self.s.get(DATA + path, params=params, timeout=60)
            with self.lock:
                self.calls += 1
            if r.status_code == 429:
                time.sleep(2 + attempt * 2); continue
            if r.status_code >= 500:
                time.sleep(1 + attempt); continue
            r.raise_for_status()
            try:
                import orjson
                return orjson.loads(r.content)
            except ImportError:
                return r.json()
        r.raise_for_status()

    def bars(self, symbols, tf, start, end):
        out = {s: [] for s in symbols}
        for i in range(0, len(symbols), 30):
            chunk = symbols[i:i + 30]
            tok = None
            while True:
                p = {"symbols": ",".join(chunk), "timeframe": tf, "start": start, "end": end,
                     "limit": 10000, "feed": "sip", "adjustment": "raw" if tf != "1Day" else "split"}
                if tok: p["page_token"] = tok
                j = self.get("/v2/stocks/bars", p)
                for sym, rows in (j.get("bars") or {}).items():
                    out[sym].extend(rows)
                tok = j.get("next_page_token")
                if not tok: break
        frames = {}
        for sym, rows in out.items():
            if not rows: continue
            df = pd.DataFrame(rows).rename(columns={"t": "time", "o": "open", "h": "high", "l": "low",
                                                    "c": "close", "v": "volume", "n": "trades", "vw": "vwap_bar"})
            df["time"] = pd.to_datetime(df["time"], utc=True)
            frames[sym] = df.set_index("time").sort_index()
        return frames

    def pages(self, path, params, key):
        """Yield pages of records with one page prefetched in the background."""
        import queue
        q = queue.Queue(maxsize=3)
        def run():
            tok = None
            try:
                while True:
                    p = dict(params, limit=10000)
                    if tok: p["page_token"] = tok
                    j = self.get(path, p)
                    q.put(j.get(key) or [])
                    tok = j.get("next_page_token")
                    if not tok: break
            except Exception as e:
                q.put(e)
            q.put(None)
        threading.Thread(target=run, daemon=True).start()
        while True:
            x = q.get()
            if x is None: return
            if isinstance(x, Exception): raise x
            yield x

    def trade_flow(self, sym, start, end, big_usd=1_000_000, big_shares=10_000, use_quotes=True):
        """Stream every trade (and every NBBO quote) and aggregate per minute.
        Quote rule: price >= ask -> buy, <= bid -> sell, above/below mid -> buy/sell, at mid -> tick rule.
        Tick-rule CVD is kept alongside so the two can be compared."""
        agg = {}  # minute -> [buy, sell, n, big_buy, big_sell, big_buy_usd, big_sell_usd, tbuy, tsell, at_ask, at_bid, at_mid]
        bigs = []
        last_px, last_sign, total = None, 0, 0
        bid = ask = 0.0
        open_hms = start[11:19]   # RTH open in UTC (handles DST)
        qit = self.pages(f"/v2/stocks/{sym}/quotes", {"start": start, "end": end, "feed": "sip"}, "quotes") if use_quotes else iter(())
        qpage, qi, qdone, qt = [], 0, not use_quotes, ""
        def nt(t):  # normalise RFC3339 to fixed 9-digit fraction so string compare == time compare
            if len(t) == 30: return t
            b, f = t[:19], t[20:-1] if "." in t else ""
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
        if use_quotes:
            qi = -1; adv()
        for tpage in self.pages(f"/v2/stocks/{sym}/trades", {"start": start, "end": end, "feed": "sip"}, "trades"):
            for t in tpage:
                tt = nt(t["t"])
                while not qdone:
                    q = qpage[qi]
                    if nt(q["t"]) >= tt: break
                    bp, ap = q.get("bp", 0), q.get("ap", 0)
                    if bp > 0 and ap > 0 and ap >= bp: bid, ask = bp, ap
                    adv()
                px, sz, cond = t["p"], t["s"], t.get("c") or []
                key = t["t"][:16]
                a = agg.get(key)
                if a is None: a = agg[key] = [0, 0, 0, 0, 0, 0.0, 0.0, 0, 0, 0, 0, 0]
                a[2] += 1; total += 1
                if any(c in SKIP_COND for c in cond): continue
                if tt[11:19] == open_hms and sz >= 20000: continue   # opening-cross block reported without auction flag
                if last_px is not None:
                    if px > last_px: last_sign = 1
                    elif px < last_px: last_sign = -1
                last_px = px
                tsign = last_sign or 1
                if tsign > 0: a[7] += sz
                else: a[8] += sz
                if use_quotes and ask > 0:
                    mid = (bid + ask) / 2
                    if px >= ask: sign = 1; a[9] += 1
                    elif px <= bid: sign = -1; a[10] += 1
                    elif px > mid + 1e-9: sign = 1
                    elif px < mid - 1e-9: sign = -1
                    else: sign = 0; a[11] += 1      # midpoint print (mostly dark-pool cross): no aggressor -> neutral
                else:
                    sign = tsign
                if sign > 0: a[0] += sz
                elif sign < 0: a[1] += sz
                usd = px * sz
                if usd >= big_usd or sz >= big_shares:
                    if sign > 0: a[3] += 1; a[5] += usd
                    elif sign < 0: a[4] += 1; a[6] += usd
                    if len(bigs) < 400:
                        bigs.append({"t": t["t"][:19], "p": px, "sz": sz, "usd": round(usd), "side": "buy" if sign > 0 else "sell" if sign < 0 else "mid"})
        df = pd.DataFrame.from_dict(agg, orient="index",
                                    columns=["buy", "sell", "n", "big_buy", "big_sell", "big_buy_usd", "big_sell_usd",
                                             "tbuy", "tsell", "at_ask", "at_bid", "at_mid"])
        df.index = pd.to_datetime(df.index + ":00Z", utc=True)
        return df.sort_index(), sorted(bigs, key=lambda b: -b["usd"])[:60], total


# ───────────────────────────── synthetic data (offline test) ─────────────────────────────
def synthetic(symbols, date):
    rng = np.random.default_rng(int(date.replace("-", "")))
    d0 = pd.Timestamp(date, tz=ET)
    idx = pd.date_range(d0 + pd.Timedelta(hours=4), d0 + pd.Timedelta(hours=20), freq="1min", inclusive="left").tz_convert("UTC")
    mkt = rng.normal(0, 0.0004, len(idx)).cumsum()
    intraday, flows, daily = {}, {}, {}
    for k, s in enumerate(symbols):
        beta = rng.uniform(0.5, 1.8); drift = rng.normal(0, 0.00004)
        r = beta * np.diff(np.r_[0, mkt]) + rng.normal(drift, 0.0007, len(idx))
        if k % 5 == 0: r[330:420] += 0.0006       # some trend days
        if k % 7 == 0: r[330:360] -= 0.001; r[360:] += 0.00025  # V days
        px = 100 * np.exp(np.cumsum(r)) * rng.uniform(0.5, 5)
        o = np.r_[px[0], px[:-1]]
        h = np.maximum(o, px) * (1 + rng.uniform(0, 0.0006, len(px)))
        l = np.minimum(o, px) * (1 - rng.uniform(0, 0.0006, len(px)))
        vol = rng.gamma(2, 2000, len(px)); rth = (idx >= d0.tz_convert("UTC") + pd.Timedelta(minutes=330)) & (idx < d0.tz_convert("UTC") + pd.Timedelta(minutes=720))
        vol[rth] *= 25
        df = pd.DataFrame({"open": o, "high": h, "low": l, "close": px, "volume": vol.round(), "trades": (vol / 50).round()}, index=idx)
        df["vwap_bar"] = (df.high + df.low + df.close) / 3
        intraday[s] = df
        fr = df[rth].copy()
        pressure = np.clip(0.5 + np.sign(r[rth]) * 0.15 + rng.normal(0, 0.08, rth.sum()), 0.05, 0.95)
        flows[s] = (pd.DataFrame({"buy": (fr.volume * pressure).round(), "sell": (fr.volume * (1 - pressure)).round(),
                                  "n": fr.trades, "big_buy": rng.poisson(0.3, len(fr)), "big_sell": rng.poisson(0.3, len(fr)),
                                  "big_buy_usd": 0.0, "big_sell_usd": 0.0,
                                  "tbuy": (fr.volume * 0.48).round(), "tsell": (fr.volume * 0.52).round(),
                                  "at_ask": fr.trades * 0.4, "at_bid": fr.trades * 0.4, "at_mid": fr.trades * 0.1}, index=fr.index), [], int(fr.trades.sum()))
        didx = pd.bdate_range(end=d0.tz_localize(None) - pd.Timedelta(days=1), periods=60, tz="UTC")
        dc = px[330] * np.exp(np.cumsum(rng.normal(0, 0.015, 60)))[::-1]
        daily[s] = pd.DataFrame({"open": dc, "high": dc * 1.012, "low": dc * 0.988, "close": dc * (1 + rng.normal(0, 0.003, 60)),
                                 "volume": rng.uniform(0.7, 1.3, 60) * df.volume[rth].sum()}, index=didx)
    return intraday, flows, daily


# ───────────────────────────── analytics ─────────────────────────────
def trend_r2(y):
    x = np.arange(len(y));
    if len(y) < 3 or np.std(y) == 0: return 0.0, 0.0
    b, a = np.polyfit(x, y, 1); fit = a + b * x
    ss = ((y - y.mean()) ** 2).sum()
    return float(1 - ((y - fit) ** 2).sum() / ss), float(b)


def shape_label(path):
    """path = RTH closes normalised 0..1 of the day's range (first->last). Rule-based day-type label."""
    n = len(path); o, c = path[0], path[-1]
    imax, imin = int(np.argmax(path)), int(np.argmin(path))
    eff = abs(c - o)
    if c >= 0.8 and o <= 0.3 and imin < n * 0.25: return "Trend up"
    if c <= 0.2 and o >= 0.7 and imax < n * 0.25: return "Trend down"
    if imin > n * 0.2 and imin < n * 0.8 and o > 0.55 and c > 0.55: return "V reversal (sell-off then rally)"
    if imax > n * 0.2 and imax < n * 0.8 and o < 0.45 and c < 0.45: return "Inverted V (rally then sell-off)"
    if imax < n * 0.25 and c < 0.35: return "Open drive up, faded"
    if imin < n * 0.25 and c > 0.65: return "Open flush down, recovered"
    if c >= 0.75: return "Late-day rally"
    if c <= 0.25: return "Late-day selling"
    if eff < 0.3: return "Range / chop"
    return "Mixed"


def analyse(sym, bars, flow, daily, date, spy_ret=None):
    d0 = pd.Timestamp(date, tz=ET)
    rth_s, rth_e = d0 + pd.Timedelta(hours=9, minutes=30), d0 + pd.Timedelta(hours=16)
    pm = bars[(bars.index >= (d0 + pd.Timedelta(hours=4)).tz_convert("UTC")) & (bars.index < rth_s.tz_convert("UTC"))]
    ah = bars[bars.index >= rth_e.tz_convert("UTC")]
    df = bars[(bars.index >= rth_s.tz_convert("UTC")) & (bars.index < rth_e.tz_convert("UTC"))].copy()
    if len(df) < 30 or df.index[0] > (rth_s + pd.Timedelta(minutes=5)).tz_convert("UTC"):
        return None, None   # no data or listing day (IPO opens midday)
    # fill missing minutes so every stock aligns 1:1
    full = pd.date_range(rth_s.tz_convert("UTC"), rth_e.tz_convert("UTC"), freq="1min", inclusive="left")
    df = df.reindex(full)
    df["close"] = df["close"].ffill().bfill()
    for c in ("open", "high", "low"): df[c] = df[c].fillna(df["close"])
    df["volume"] = df["volume"].fillna(0)

    # prior day context
    dly = daily[daily.index < rth_s.tz_convert("UTC").normalize()] if daily is not None else None
    prev = dly.iloc[-1] if dly is not None and len(dly) else None
    tr = None
    if dly is not None and len(dly) >= 3:
        pc = dly.close.shift(1)
        tr = pd.concat([dly.high - dly.low, (dly.high - pc).abs(), (dly.low - pc).abs()], axis=1).max(axis=1)
    atr = float(tr.tail(14).mean()) if tr is not None else float(df.high.max() - df.low.min())
    adv = float(dly.volume.tail(20).mean()) if dly is not None and len(dly) >= 5 else float(df.volume.sum())
    prev_close = float(prev.close) if prev is not None else float(df.open.iloc[0])

    o, c = float(df.open.iloc[0]), float(df.close.iloc[-1])
    hi, lo = float(df.high.max()), float(df.low.min())
    rng = max(hi - lo, 1e-9)
    tp = (df.high + df.low + df.close) / 3
    cumv = df.volume.cumsum().replace(0, np.nan)
    df["vwap"] = ((tp * df.volume).cumsum() / cumv).ffill().fillna(tp)
    dev = (tp - df.vwap) ** 2
    df["vwap_sd"] = np.sqrt(((dev * df.volume).cumsum() / cumv).ffill().fillna(0))

    # CVD (real trades if available)
    if flow is not None and len(flow):
        f = flow.reindex(full).fillna(0)
        df["delta"] = f.buy - f.sell
        df["big_buy"], df["big_sell"] = f.big_buy, f.big_sell
        df["big_net_usd"] = f.big_buy_usd - f.big_sell_usd
        df["delta_tick"] = f.tbuy - f.tsell
        aggr = float(f.at_ask.sum() + f.at_bid.sum()); nn = float(f.n.sum()) or 1
        cvd_source = "trades vs NBBO (quote rule, auctions & midpoint excluded)" if aggr > 0 else "trades (tick rule)"
    else:
        # bar approximation: volume * close-location
        clv = ((df.close - df.low) - (df.high - df.close)) / (df.high - df.low).replace(0, np.nan)
        df["delta"] = (clv.fillna(0) * df.volume)
        df["big_buy"] = df["big_sell"] = df["big_net_usd"] = 0
        df["delta_tick"] = df["delta"]; aggr, nn = 0.0, 1.0
        cvd_source = "bar approximation"
    df["cvd"] = df.delta.cumsum()
    # WVAD (Williams Variable Accumulation/Distribution)
    df["wvad"] = (((df.close - df.open) / (df.high - df.low).replace(0, np.nan)).fillna(0) * df.volume).cumsum()

    ret = np.log(df.close).diff().fillna(0)
    m = {}
    m["ticker"] = sym
    m["prev_close"] = prev_close
    m["open"], m["high"], m["low"], m["close"] = o, hi, lo, c
    m["gap_pct"] = (o / prev_close - 1) * 100
    m["day_ret_pct"] = (c / prev_close - 1) * 100
    m["open_to_close_pct"] = (c / o - 1) * 100
    m["range_pct"] = rng / o * 100
    m["range_vs_atr"] = rng / atr if atr else np.nan
    m["close_location"] = (c - lo) / rng                         # 0 = closed on low, 1 = on high
    m["open_location"] = (o - lo) / rng
    m["hod_time"] = df.high.idxmax().tz_convert(ET).strftime("%H:%M")
    m["lod_time"] = df.low.idxmin().tz_convert(ET).strftime("%H:%M")
    m["hod_min"] = int(np.argmax(df.high.values)); m["lod_min"] = int(np.argmin(df.low.values))
    # premarket
    if len(pm):
        m["pm_change_pct"] = (pm.close.iloc[-1] / prev_close - 1) * 100
        m["pm_volume"] = float(pm.volume.sum())
        m["pm_high"], m["pm_low"] = float(pm.high.max()), float(pm.low.min())
        m["pm_trend_r2"], _ = trend_r2(pm.close.values)
        m["open_vs_pm_range"] = (o - m["pm_low"]) / max(m["pm_high"] - m["pm_low"], 1e-9)
    else:
        m.update(pm_change_pct=np.nan, pm_volume=0.0, pm_high=np.nan, pm_low=np.nan, pm_trend_r2=np.nan, open_vs_pm_range=np.nan)
    m["pm_vol_pct_of_adv"] = m["pm_volume"] / adv * 100 if adv else np.nan
    m["ah_change_pct"] = (ah.close.iloc[-1] / c - 1) * 100 if len(ah) else np.nan
    # volume
    vol = float(df.volume.sum())
    m["volume"] = vol; m["dollar_volume_m"] = float((df.volume * tp).sum()) / 1e6
    m["rvol"] = vol / adv if adv else np.nan
    m["vol_first30_pct"] = float(df.volume.iloc[:30].sum()) / vol * 100 if vol else np.nan
    m["vol_last30_pct"] = float(df.volume.iloc[-30:].sum()) / vol * 100 if vol else np.nan
    # trend / efficiency
    m["trend_r2"], slope = trend_r2(df.close.values)
    m["efficiency"] = abs(c - o) / max(df.close.diff().abs().sum(), 1e-9)   # Kaufman efficiency ratio (whole day)
    m["first30_ret_pct"] = (df.close.iloc[29] / o - 1) * 100
    m["first60_ret_pct"] = (df.close.iloc[59] / o - 1) * 100
    m["after30_ret_pct"] = (c / df.close.iloc[29] - 1) * 100
    m["reversed_after_open"] = bool(np.sign(m["first30_ret_pct"]) != np.sign(m["after30_ret_pct"]) and abs(m["after30_ret_pct"]) > abs(m["first30_ret_pct"]))
    # VWAP
    above = (df.close > df.vwap)
    m["pct_time_above_vwap"] = float(above.mean() * 100)
    m["vwap_crosses"] = int((above.astype(int).diff().abs() == 1).sum())
    m["close_vs_vwap_atr"] = (c - float(df.vwap.iloc[-1])) / atr if atr else np.nan
    m["max_vwap_dev_sd"] = float(((df.close - df.vwap) / df.vwap_sd.replace(0, np.nan)).abs().max())
    after = above.iloc[30:]
    m["vwap_reclaims"] = int(((after.astype(int).diff()) == 1).sum())
    m["vwap_losses"] = int(((after.astype(int).diff()) == -1).sum())
    # opening range breakouts
    for k in (5, 15, 30):
        orh, orl = df.high.iloc[:k].max(), df.low.iloc[:k].min()
        rest = df.iloc[k:]
        up = rest.index[rest.close > orh]; dn = rest.index[rest.close < orl]
        first = None
        if len(up) and (not len(dn) or up[0] < dn[0]): first = "up"
        elif len(dn): first = "down"
        m[f"orb{k}_first_break"] = first or "none"
        m[f"orb{k}_held"] = bool((first == "up" and c > orh) or (first == "down" and c < orl))
    # gap fill
    if m["gap_pct"] > 0:
        filled = df.index[df.low <= prev_close]
    else:
        filled = df.index[df.high >= prev_close]
    m["gap_filled"] = bool(len(filled)); m["gap_fill_time"] = filled[0].tz_convert(ET).strftime("%H:%M") if len(filled) else ""
    # prior-day levels
    if prev is not None:
        m["broke_prev_high"] = bool(hi > prev.high); m["broke_prev_low"] = bool(lo < prev.low)
        m["closed_above_prev_high"] = bool(c > prev.high); m["closed_below_prev_low"] = bool(c < prev.low)
    # CVD
    tot_delta = float(df.delta.sum())
    m["cvd_source"] = cvd_source
    m["cvd_total"] = tot_delta
    m["cvd_tick_pct_of_volume"] = float(df.delta_tick.sum()) / vol * 100 if vol else np.nan
    if flow is not None and len(flow):
        m["pct_trades_at_ask"] = float(flow.at_ask.sum()) / nn * 100
        m["pct_trades_at_bid"] = float(flow.at_bid.sum()) / nn * 100
        m["pct_trades_at_mid"] = float(flow.at_mid.sum()) / nn * 100
    m["cvd_pct_of_volume"] = tot_delta / vol * 100 if vol else np.nan
    m["cvd_r2"], _ = trend_r2(df.cvd.values)
    m["cvd_first30"] = float(df.delta.iloc[:30].sum())
    m["cvd_price_corr"] = float(np.corrcoef(df.close.values, df.cvd.values)[0, 1]) if df.cvd.std() > 0 else np.nan
    # divergences: 30-min swing new price high w/o CVD high (and inverse)
    w = 30; bear = bull = 0
    for i in range(2 * w, len(df), 5):
        p_now, p_prev = df.close.iloc[i - w:i].max(), df.close.iloc[i - 2 * w:i - w].max()
        c_now, c_prev = df.cvd.iloc[i - w:i].max(), df.cvd.iloc[i - 2 * w:i - w].max()
        if p_now > p_prev and c_now < c_prev: bear += 1
        p_now, p_prev = df.close.iloc[i - w:i].min(), df.close.iloc[i - 2 * w:i - w].min()
        c_now, c_prev = df.cvd.iloc[i - w:i].min(), df.cvd.iloc[i - 2 * w:i - w].min()
        if p_now < p_prev and c_now > c_prev: bull += 1
    m["cvd_bear_div"], m["cvd_bull_div"] = bear, bull
    m["big_prints_buy"], m["big_prints_sell"] = int(df.big_buy.sum()), int(df.big_sell.sum())
    m["big_prints_net_usd_m"] = float(df.big_net_usd.sum()) / 1e6
    m["wvad_pct_of_volume"] = float(df.wvad.iloc[-1]) / vol * 100 if vol else np.nan
    # risk
    m["realized_vol_ann_pct"] = float(ret.std() * math.sqrt(390 * 252) * 100)
    path = df.close.values
    m["max_runup_pct"] = float((path / np.minimum.accumulate(path) - 1).max() * 100)
    m["max_drawdown_pct"] = float((path / np.maximum.accumulate(path) - 1).min() * 100)
    if spy_ret is not None:
        sr = spy_ret.reindex(df.index).fillna(0)
        m["beta_spy"] = float(np.cov(ret, sr)[0, 1] / sr.var()) if sr.var() > 0 else np.nan
        m["corr_spy"] = float(np.corrcoef(ret, sr)[0, 1]) if sr.std() > 0 else np.nan
        r5, s5 = df.close.resample("5min").last().pct_change(), spy_ret.reindex(df.index).fillna(0).resample("5min").sum()
        best, bestc = 0, -2
        for lag in range(-3, 4):
            cc = r5.corr(s5.shift(lag))
            if cc is not None and cc > bestc: best, bestc = lag, cc
        m["lead_lag_vs_spy_5m"] = best   # >0 : stock lags SPY by N*5min ; <0 : stock leads
        m["rel_strength_vs_spy_pct"] = m["open_to_close_pct"] - float((np.exp(sr.sum()) - 1) * 100)

    # ─── early-session features (what a scanner can know at 10:00 / 10:30 ET) ───
    sret = spy_ret.reindex(df.index).fillna(0) if spy_ret is not None else None
    for k in (15, 30, 60):
        e = df.iloc[:k]; ck = float(e.close.iloc[-1]); vk = float(e.volume.sum()) or 1.0
        ab = (e.close > e.vwap)
        m[f"r{k}"] = (ck / o - 1) * 100
        m[f"after{k}"] = (c / ck - 1) * 100
        m[f"vol{k}"] = vk
        m[f"vwapx{k}"] = int((ab.astype(int).diff().abs() == 1).sum())
        m[f"above{k}"] = float(ab.mean() * 100)
        m[f"dvwap{k}"] = (ck - float(e.vwap.iloc[-1])) / atr if atr else np.nan
        m[f"cvd{k}"] = float(e.delta.sum()) / vk * 100
        m[f"cvdcorr{k}"] = float(np.corrcoef(e.close.values, e.cvd.values)[0, 1]) if e.cvd.std() > 0 and e.close.std() > 0 else 0.0
        m[f"rng{k}"] = (float(e.high.max()) - float(e.low.min())) / atr if atr else np.nan
        m[f"eff{k}"] = abs(ck - o) / max(e.close.diff().abs().sum(), 1e-9)
        m[f"loc{k}"] = (ck - float(e.low.min())) / max(float(e.high.max()) - float(e.low.min()), 1e-9)
        m[f"rs{k}"] = m[f"r{k}"] - (float(np.exp(sret.iloc[:k].sum()) - 1) * 100 if sret is not None else 0.0)
        m[f"hodlod_open{k}"] = int(np.argmax(e.high.values) == 0 or np.argmin(e.low.values) == 0)
    m["atr"] = atr; m["adv"] = adv

    # ─── custom indicators ───
    side = np.sign(c - o) or 1
    tds = (0.30 * m["efficiency"] + 0.20 * max(m["trend_r2"], 0) +
           0.20 * (m["close_location"] if side > 0 else 1 - m["close_location"]) +
           0.15 * ((m["pct_time_above_vwap"] if side > 0 else 100 - m["pct_time_above_vwap"]) / 100) +
           0.15 * min(m["range_vs_atr"] / 1.5, 1) if not np.isnan(m["range_vs_atr"]) else 0)
    m["trend_day_score"] = round(100 * tds * side, 1)    # -100..+100, |>60| = strong trend day
    # confluence: how many independent measures agree with the day's direction
    votes = [np.sign(c - o), np.sign(m["cvd_total"]), np.sign(c - df.vwap.iloc[-1]), np.sign(df.wvad.iloc[-1]),
             np.sign(m["close_location"] - 0.5), np.sign(m["big_prints_net_usd_m"]) if m["big_prints_net_usd_m"] else 0,
             np.sign(m["pct_time_above_vwap"] - 50), np.sign(m.get("rel_strength_vs_spy_pct", 0) or 0)]
    m["confluence_votes"] = int(sum(1 for v in votes if v == side))
    m["confluence_of"] = len(votes)
    m["flow_price_agreement"] = m["cvd_price_corr"]
    m["absorption"] = bool(abs(m["cvd_pct_of_volume"]) > 5 and np.sign(m["cvd_total"]) != np.sign(c - o))

    # shape
    norm = (df.close.values - lo) / rng
    shp = pd.Series(norm, index=df.index).resample("10min").last().values  # 39 points
    m["shape"] = shape_label(norm)

    series = {
        "t": [x.tz_convert(ET).strftime("%H:%M") for x in df.index],
        "o": df.open.round(4).tolist(), "h": df.high.round(4).tolist(), "l": df.low.round(4).tolist(),
        "c": df.close.round(4).tolist(), "v": df.volume.astype(float).round(0).tolist(),
        "vwap": df.vwap.round(4).tolist(), "sd": df.vwap_sd.round(4).tolist(),
        "cvd": df.cvd.round(0).tolist(), "wvad": df.wvad.round(0).tolist(),
        "shape": [round(float(x), 4) for x in shp],
        "pm": {"t": [x.tz_convert(ET).strftime("%H:%M") for x in pm.index], "c": pm.close.round(4).tolist(),
               "v": pm.volume.astype(float).tolist()} if len(pm) else None,
        "levels": {"prev_close": prev_close, "prev_high": float(prev.high) if prev is not None else None,
                   "prev_low": float(prev.low) if prev is not None else None,
                   "pm_high": m["pm_high"], "pm_low": m["pm_low"]},
    }
    return m, (series, df)


def market_layer(frames, shape_of):
    """Cross-sectional: breadth, correlations, shape clusters, similarity."""
    syms = list(frames)
    closes = pd.DataFrame({s: frames[s].close for s in syms})
    rets = np.log(closes).diff().fillna(0)
    above = pd.DataFrame({s: (frames[s].close > frames[s].vwap).astype(int) for s in syms})
    cvd_up = pd.DataFrame({s: (frames[s].cvd.diff(5) > 0).astype(int) for s in syms})
    px_up = pd.DataFrame({s: (frames[s].close.diff(5) > 0).astype(int) for s in syms})
    breadth = {
        "t": [x.tz_convert(ET).strftime("%H:%M") for x in closes.index],
        "pct_above_vwap": (above.mean(axis=1) * 100).round(1).tolist(),
        "pct_cvd_rising": (cvd_up.mean(axis=1) * 100).round(1).tolist(),
        "pct_price_rising": (px_up.mean(axis=1) * 100).round(1).tolist(),
        "confluence_long": ((above & cvd_up & px_up).mean(axis=1) * 100).round(1).tolist(),
        "confluence_short": (((1 - above) & (1 - cvd_up) & (1 - px_up)).mean(axis=1) * 100).round(1).tolist(),
        "eq_weight_index": ((closes / closes.iloc[0]).mean(axis=1) * 100 - 100).round(3).tolist(),
    }
    corr = rets.resample("5min").sum().corr().round(3)
    # shape similarity
    shapes = pd.DataFrame({s: pd.Series(shape_of[s]) for s in syms})
    shape_corr = shapes.corr().fillna(0)
    from scipy.cluster.hierarchy import linkage, fcluster, leaves_list
    from scipy.spatial.distance import squareform
    def cluster(cm, k):
        d = np.clip(1 - cm.values, 0, 2); np.fill_diagonal(d, 0)
        Z = linkage(squareform(d, checks=False), "average")
        return fcluster(Z, k, "maxclust"), leaves_list(Z)
    shape_cl, _ = cluster(shape_corr, 6)
    ret_cl, order = cluster(corr.fillna(0), 6)
    return breadth, corr, shape_corr, dict(zip(syms, shape_cl.tolist())), dict(zip(syms, ret_cl.tolist())), [syms[i] for i in order]


def feature_neighbours(mdf, cols, k=3):
    X = mdf[cols].astype(float)
    X = (X - X.mean()) / X.std(ddof=0).replace(0, 1)
    X = X.fillna(0).values
    nrm = np.linalg.norm(X, axis=1, keepdims=True); nrm[nrm == 0] = 1
    S = (X / nrm) @ (X / nrm).T
    out = {}
    for i, s in enumerate(mdf.index):
        o = np.argsort(-S[i]); o = [j for j in o if j != i][:k]
        out[s] = [(mdf.index[j], round(float(S[i, j]), 2)) for j in o]
    return out


def findings(mdf, breadth, shape_cl):
    """Plain-language confluence findings."""
    f = []
    n = len(mdf)
    up = (mdf.open_to_close_pct > 0).sum()
    f.append(f"{up}/{n} names closed above their open; median open→close {mdf.open_to_close_pct.median():+.2f}%.")
    strong = mdf[mdf.trend_day_score.abs() >= 60].sort_values("trend_day_score")
    if len(strong):
        f.append("Strong trend days (|Trend Day Score| ≥ 60): " + ", ".join(f"{t} ({s:+.0f})" for t, s in strong.trend_day_score.items()))
        rest = mdf.drop(strong.index)
        for col, lab in [("rvol", "relative volume"), ("pm_change_pct", "pre-market change %"),
                         ("vol_first30_pct", "share of volume in first 30 min"), ("pct_time_above_vwap", "% time on the trend side of VWAP"),
                         ("cvd_pct_of_volume", "CVD as % of volume"), ("cvd_price_corr", "CVD↔price correlation"),
                         ("efficiency", "efficiency ratio"), ("first30_ret_pct", "first-30-min return %"),
                         ("vwap_crosses", "VWAP crosses")]:
            if col in mdf and len(rest):
                tf = (lambda x: x.abs()) if col in ("pm_change_pct", "cvd_pct_of_volume", "first30_ret_pct") else \
                     (lambda x: (x - 50).abs() + 50) if col == "pct_time_above_vwap" else (lambda x: x)
                a, b = tf(strong[col]).median(), tf(rest[col]).median()
                f.append(f"  trend days vs rest — {lab}: {a:.2f} vs {b:.2f}")
    rev = mdf[mdf.reversed_after_open]
    if len(rev):
        f.append(f"{len(rev)} names reversed their first-30-min direction and went further the other way: " + ", ".join(rev.index))
    ab = mdf[mdf.absorption]
    if len(ab):
        f.append("Absorption (CVD strongly against price — passive side won): " + ", ".join(ab.index))
    bm = breadth["confluence_long"]; bs = breadth["confluence_short"]
    i, j = int(np.argmax(bm)), int(np.argmax(bs))
    f.append(f"Peak long confluence (above VWAP + CVD rising + price rising): {bm[i]:.0f}% of names at {breadth['t'][i]} ET; "
             f"peak short confluence {bs[j]:.0f}% at {breadth['t'][j]} ET.")
    for cl, names in pd.Series(shape_cl).groupby(pd.Series(shape_cl)).groups.items():
        lbl = mdf.loc[list(names), "shape"].mode().iloc[0]
        f.append(f"Shape cluster {cl} ({lbl}): " + ", ".join(names))
    for t in ("ANT", "SPCX"):
        if t in mdf.index:
            r = mdf.loc[t]
            f.append(f"{t}: {r.open_to_close_pct:+.2f}% o→c, shape '{r['shape']}', RVOL {r.rvol:.2f}, trend score {r.trend_day_score:+.0f}, "
                     f"CVD {r.cvd_pct_of_volume:+.1f}% of vol, β {r.get('beta_spy', float('nan')):.2f}, most similar: "
                     + ", ".join(f"{a} ({b})" for a, b in r.similar))
    return f


# ───────────────────────────── main ─────────────────────────────
def main():
    ap = argparse.ArgumentParser()
    ap.add_argument("--date", default=datetime.now(ET).strftime("%Y-%m-%d"))
    ap.add_argument("--out", default="session_out")
    ap.add_argument("--synthetic", action="store_true")
    ap.add_argument("--no-trades", action="store_true", help="skip tick data (CVD approximated from bars)")
    ap.add_argument("--workers", type=int, default=8)
    a = ap.parse_args()
    os.makedirs(a.out, exist_ok=True)
    symbols = TOP50 + EXTRA + BENCH
    d0 = pd.Timestamp(a.date, tz=ET)
    iso = lambda ts: ts.tz_convert("UTC").strftime("%Y-%m-%dT%H:%M:%SZ")

    t0 = time.time()
    if a.synthetic:
        intraday, flows, daily = synthetic(symbols, a.date)
    else:
        api = Alpaca()
        print("bars 1Min …", flush=True)
        intraday = api.bars(symbols, "1Min", iso(d0 + pd.Timedelta(hours=4)), iso(d0 + pd.Timedelta(hours=20)))
        print("bars 1Day …", flush=True)
        daily = api.bars(symbols, "1Day", iso(d0 - pd.Timedelta(days=100)), iso(d0))
        flows = {}
        if not a.no_trades:
            print("trades (CVD) …", flush=True)
            s, e = iso(d0 + pd.Timedelta(hours=9, minutes=30)), iso(d0 + pd.Timedelta(hours=16))
            with ThreadPoolExecutor(a.workers) as ex:
                futs = {ex.submit(api.trade_flow, sym, s, e): sym for sym in symbols if sym in intraday}
                for fu in as_completed(futs):
                    sym = futs[fu]
                    try:
                        flows[sym] = fu.result(); print(f"  {sym}: {flows[sym][2]:,} trades", flush=True)
                    except Exception as ex_:
                        print(f"  {sym}: trades failed ({ex_}) — using bar CVD", flush=True)
        print(f"API calls: {api.calls}", flush=True)
    missing = [s for s in symbols if s not in intraday]
    if missing: print("no data for:", missing)

    # SPY returns for beta / lead-lag
    spy = intraday.get("SPY")
    spy_ret = None
    if spy is not None:
        rs = spy[(spy.index >= (d0 + pd.Timedelta(hours=9, minutes=30)).tz_convert("UTC")) & (spy.index < (d0 + pd.Timedelta(hours=16)).tz_convert("UTC"))]
        spy_ret = np.log(rs.close).diff().fillna(0)

    metrics, series, frames, bigs = {}, {}, {}, {}
    for s in symbols:
        if s not in intraday: continue
        fl = flows.get(s)
        m, res = analyse(s, intraday[s], fl[0] if fl else None, daily.get(s), a.date, spy_ret)
        if m is None: continue
        metrics[s] = m; series[s] = res[0]
        frames[s] = res[1]
        if fl: bigs[s] = fl[1]; m["trade_count"] = fl[2]

    stocks = [s for s in metrics if s not in BENCH]
    breadth, corr, shape_corr, shape_cl, ret_cl, order = market_layer({s: frames[s] for s in stocks},
                                                                     {s: series[s]["shape"] for s in stocks})
    mdf = pd.DataFrame(metrics).T
    num_cols = ["gap_pct", "pm_change_pct", "pm_vol_pct_of_adv", "rvol", "range_vs_atr", "close_location", "efficiency", "trend_r2",
                "pct_time_above_vwap", "cvd_pct_of_volume", "cvd_price_corr", "wvad_pct_of_volume", "first30_ret_pct",
                "after30_ret_pct", "vol_first30_pct", "hod_min", "lod_min", "beta_spy"]
    for c in num_cols + ["open_to_close_pct", "trend_day_score", "big_prints_net_usd_m", "rel_strength_vs_spy_pct"]:
        if c in mdf: mdf[c] = pd.to_numeric(mdf[c], errors="coerce")
    sm = mdf.loc[stocks]
    nb = feature_neighbours(sm, [c for c in num_cols if c in sm])
    mdf["similar"] = pd.Series({s: nb.get(s, []) for s in mdf.index})
    mdf["shape_cluster"] = pd.Series(shape_cl); mdf["return_cluster"] = pd.Series(ret_cl)
    sm = mdf.loc[stocks]
    fnd = findings(sm, breadth, shape_cl)

    out = {"date": a.date, "generated_utc": datetime.now(timezone.utc).isoformat(timespec="seconds"),
           "synthetic": a.synthetic, "symbols": list(metrics), "benchmarks": [b for b in BENCH if b in metrics],
           "metrics": json.loads(mdf.to_json(orient="index")), "series": series, "breadth": breadth,
           "corr": {"order": order, "m": corr.loc[order, order].values.round(2).tolist()},
           "shape_corr_top": {s: shape_corr[s].drop(s).nlargest(3).round(2).to_dict() for s in shape_corr},
           "big_prints": bigs, "findings": fnd}
    js = os.path.join(a.out, f"session_{a.date}.json")
    with open(js, "w") as fh: json.dump(out, fh, default=lambda x: None if (isinstance(x, float) and math.isnan(x)) else str(x))
    mdf.drop(columns=["similar"]).to_csv(os.path.join(a.out, f"metrics_{a.date}.csv"))
    from report import build_report
    build_report(out, os.path.join(a.out, f"report_{a.date}.html"))
    print("\n".join(fnd))
    print(f"done in {time.time() - t0:.0f}s → {a.out}")


if __name__ == "__main__":
    main()
