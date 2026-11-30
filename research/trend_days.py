#!/usr/bin/env python3
"""
Trend-Day Research  —  what do big intraday trend days have in common?

A "trend day" here = the stock holds one direction for most of the session:
  * the day's low (up-trend) or high (down-trend) is set early (by 11:00 ET by default),
    so it can open one way, flip, and then trend for the rest of the day;
  * it closes in the top/bottom 25% of the day's range;
  * the day's range is big for that stock (>= 1.2x its 20-day average RTH range);
  * the leg is clean: path efficiency >= 0.20 and no pullback deeper than 50% of the leg.

For every stock-day we compute features that are KNOWN BEFORE THE ENTRY:
  * pre-open (09:25 ET): gap, premarket volume vs usual, premarket range/trend/volume delta,
    prior-day compression (NR7 / inside day), trend context, news & earnings headlines, SPY context
  * first 30 minutes (10:00 ET): relative volume, opening range size, open-drive, VWAP side,
    volume delta (CVD proxy from bars, i.e. close-location x volume, like VWAD/A-D),
    alignment of all signals, strength vs SPY

Then it measures which features (and combinations) separate trend days from normal days,
trains a simple scanner model on the older period and grades it on the newer period
("of the top 10 stocks the scanner flags each day, how many really trended?").

Data: Alpaca market data (SIP feed with Algo Trader Plus). Keys from env:
  APCA_API_KEY_ID / APCA_API_SECRET_KEY  (also ALPACA_API_KEY / ALPACA_SECRET_KEY, ALPACA_KEY_ID / ALPACA_SECRET)

Usage:
  python research/trend_days.py --days 180 --max-symbols 600 --out research/out/trend-days
  python research/trend_days.py --selftest            # synthetic data, no API needed
"""
import argparse
import json
import math
import os
import re
import sys
import time
from concurrent.futures import ThreadPoolExecutor, as_completed
from datetime import datetime, timedelta, timezone

import numpy as np
import pandas as pd

NY = "America/New_York"
DATA_URL = "https://data.alpaca.markets"
TRADING_URLS = ["https://api.alpaca.markets", "https://paper-api.alpaca.markets"]

PM_START, PM_DECISION = 4 * 60, 9 * 60 + 25          # premarket 04:00 -> 09:25 ET
RTH_OPEN, RTH_CLOSE = 9 * 60 + 30, 16 * 60            # 09:30 -> 16:00 ET
EARLY_END = 10 * 60                                   # first 30 minutes
EARNINGS_RE = re.compile(
    r"\b(earnings|eps|quarterly results|q[1-4] (results|revenue|sales|earnings)|"
    r"(first|second|third|fourth)[- ]quarter|beats?|miss(es)?|guidance|outlook|revenue)\b", re.I)
ETF_RE = re.compile(
    r"(\bETF\b|\bETN\b|ProShares|Direxion|iShares|SPDR|Vanguard|Invesco|GraniteShares|"
    r"\bLeveraged\b|\b\d(\.\d+)?[xX]\b|Ultra ?(Pro|Short)|\bFund\b|Daily .*(Bull|Bear))", re.I)


def log(*a):
    print(f"[{datetime.now().strftime('%H:%M:%S')}]", *a, flush=True)


# ----------------------------------------------------------------------------------------------
# Alpaca API
# ----------------------------------------------------------------------------------------------
def _keys():
    kid = (os.environ.get("APCA_API_KEY_ID") or os.environ.get("ALPACA_API_KEY")
           or os.environ.get("ALPACA_KEY_ID") or os.environ.get("ALPACA_KEY"))
    sec = (os.environ.get("APCA_API_SECRET_KEY") or os.environ.get("ALPACA_SECRET_KEY")
           or os.environ.get("ALPACA_SECRET") or os.environ.get("ALPACA_API_SECRET"))
    if not kid or not sec:
        sys.exit("Missing Alpaca keys: set APCA_API_KEY_ID and APCA_API_SECRET_KEY")
    return {"APCA-API-KEY-ID": kid, "APCA-API-SECRET-KEY": sec}


def api_get(url, params=None, tries=8):
    import requests
    hdr = _keys()
    for i in range(tries):
        try:
            r = requests.get(url, params=params, headers=hdr, timeout=60)
        except Exception as e:  # network blip
            log("  retry (net)", e)
            time.sleep(2 + 2 * i)
            continue
        if r.status_code == 200:
            return r.json()
        if r.status_code in (429, 500, 502, 503, 504):
            time.sleep(2 + 3 * i)
            continue
        raise RuntimeError(f"{url} -> {r.status_code}: {r.text[:300]}")
    raise RuntimeError(f"{url} failed after {tries} tries")


def fetch_bars(symbols, timeframe, start, end, feed):
    params = dict(symbols=",".join(symbols), timeframe=timeframe, start=start, end=end,
                  limit=10000, adjustment="split", feed=feed, sort="asc")
    frames = []
    while True:
        js = api_get(DATA_URL + "/v2/stocks/bars", params)
        for sym, bars in (js.get("bars") or {}).items():
            if bars:
                f = pd.DataFrame(bars)[["t", "o", "h", "l", "c", "v"]]
                f["symbol"] = sym
                frames.append(f)
        tok = js.get("next_page_token")
        if not tok:
            break
        params["page_token"] = tok
    if not frames:
        return pd.DataFrame(columns=["t", "o", "h", "l", "c", "v", "symbol"])
    return pd.concat(frames, ignore_index=True)


def build_universe(args):
    if args.symbols:
        return [s.strip().upper() for s in args.symbols.split(",") if s.strip()]
    if args.symbols_file:
        with open(args.symbols_file) as fh:
            txt = fh.read()
        return sorted({s.upper() for s in re.findall(r"[A-Za-z][A-Za-z.\-]{0,6}", txt)})
    assets = None
    for base in TRADING_URLS:
        try:
            assets = api_get(base + "/v2/assets", {"status": "active", "asset_class": "us_equity"}, tries=2)
            break
        except Exception as e:
            log("assets via", base, "failed:", str(e)[:120])
    if assets is None:
        sys.exit("Could not list assets; pass --symbols-file instead")
    cands = [a["symbol"] for a in assets
             if a.get("tradable") and a.get("exchange") in ("NYSE", "NASDAQ", "ARCA", "AMEX", "BATS")
             and "/" not in a["symbol"] and not ETF_RE.search(a.get("name") or "")]
    log(f"{len(cands)} tradable US stocks (ETFs/leveraged products removed); ranking by $ volume...")
    end = datetime.now(timezone.utc) - timedelta(minutes=20)
    start = end - timedelta(days=35)
    stats = []
    for i in range(0, len(cands), 200):
        b = fetch_bars(cands[i:i + 200], "1Day", start.isoformat(), end.isoformat(), args.feed)
        if b.empty:
            continue
        b["dv"] = b["c"] * b["v"]
        g = b.groupby("symbol").agg(dv=("dv", "median"), px=("c", "last"), n=("c", "size"))
        stats.append(g)
    st = pd.concat(stats)
    st = st[(st.px >= args.min_price) & (st.dv >= args.min_dollar_volume) & (st.n >= 15)]
    st = st.sort_values("dv", ascending=False).head(args.max_symbols)
    log(f"universe: {len(st)} stocks (price >= {args.min_price}, median $vol >= {args.min_dollar_volume:,.0f})")
    return list(st.index)


def fetch_news(start, end, workers=6):
    """All Alpaca/Benzinga headlines in [start, end): list of (created_at, symbols, headline)."""
    chunks, cur = [], start
    while cur < end:
        nxt = min(cur + timedelta(days=7), end)
        chunks.append((cur, nxt))
        cur = nxt

    def one(a, b):
        out, params = [], dict(start=a.isoformat(), end=b.isoformat(), limit=50, sort="asc",
                               include_content="false")
        while True:
            js = api_get(DATA_URL + "/v1beta1/news", params)
            for n in js.get("news", []):
                out.append((n["created_at"], n.get("symbols") or [], n.get("headline") or ""))
            tok = js.get("next_page_token")
            if not tok:
                return out
            params["page_token"] = tok

    rows = []
    with ThreadPoolExecutor(workers) as ex:
        for f in as_completed([ex.submit(one, a, b) for a, b in chunks]):
            rows.extend(f.result())
    log(f"news: {len(rows):,} headlines")
    return rows


def news_table(rows, trading_dates):
    """Count headlines per (symbol, trading date): pre-open window = prev 16:00 -> 09:25 ET."""
    if not rows:
        return pd.DataFrame(columns=["symbol", "date", "news_pre", "earn_pre", "news_rth"])
    td = np.array(sorted(trading_dates), dtype="datetime64[ns]")
    recs = []
    ts = pd.to_datetime([r[0] for r in rows], utc=True).tz_convert(NY)
    mins = ts.hour * 60 + ts.minute
    day = ts.tz_localize(None).normalize().values
    for i, (_, syms, head) in enumerate(rows):
        if not syms:
            continue
        d, m = day[i], mins[i]
        k = np.searchsorted(td, d)
        is_td = k < len(td) and td[k] == d
        if is_td and m < PM_DECISION:
            tgt, bucket = d, "pre"
        elif is_td and m < RTH_CLOSE:
            tgt, bucket = d, "rth"
        else:  # after close / weekend -> next trading day
            k2 = np.searchsorted(td, d, side="right")
            if k2 >= len(td):
                continue
            tgt, bucket = td[k2], "pre"
        earn = 1 if (bucket == "pre" and EARNINGS_RE.search(head)) else 0
        for s in syms:
            recs.append((s, tgt, bucket == "pre", earn, bucket == "rth"))
    df = pd.DataFrame(recs, columns=["symbol", "date", "news_pre", "earn_pre", "news_rth"])
    return df.groupby(["symbol", "date"], as_index=False).sum()


# ----------------------------------------------------------------------------------------------
# Per stock-day computation (5-minute bars incl. extended hours)
# ----------------------------------------------------------------------------------------------
def _eff(prices, start):
    path = np.abs(np.diff(prices)).sum() + abs(prices[0] - start) if len(prices) else 0.0
    return (prices[-1] - start) / path if path > 0 else 0.0


def _delta(o, h, l, c, v):
    """Bar-based volume delta (close-location value x volume), normalised to [-1, 1]."""
    rng = h - l
    clv = np.where(rng > 0, (2 * c - h - l) / np.where(rng > 0, rng, 1), 0.0)
    tv = v.sum()
    return float((clv * v).sum() / tv) if tv > 0 else 0.0


def day_summaries(sym, bars, cutoff_min):
    """bars: one symbol, columns t(ET tz-aware), o,h,l,c,v. Returns one row per trading day."""
    bars = bars.sort_values("t")
    t = bars["t"]
    m_all = (t.dt.hour * 60 + t.dt.minute).to_numpy()
    d_all = t.dt.tz_localize(None).dt.normalize().to_numpy()
    O, Hh, Ll, Cc, V = (bars[k].to_numpy(float) for k in ("o", "h", "l", "c", "v"))
    cuts = np.flatnonzero(d_all[1:] != d_all[:-1]) + 1
    starts, ends = np.r_[0, cuts], np.r_[cuts, len(d_all)]
    out = []
    for s, e in zip(starts, ends):
        m = m_all[s:e]
        o, h, l, c, v = O[s:e], Hh[s:e], Ll[s:e], Cc[s:e], V[s:e]
        rth = (m >= RTH_OPEN) & (m < RTH_CLOSE)
        if rth.sum() < 70:          # half days / sparse data
            continue
        pm = (m >= PM_START) & (m < PM_DECISION)
        ro, rh, rl, rc, rv, rm = o[rth], h[rth], l[rth], c[rth], v[rth], m[rth]
        Od, Cd, Hd, Ld = ro[0], rc[-1], rh.max(), rl.min()
        rng = Hd - Ld
        if rng <= 0 or Od <= 0:
            continue
        tp = (rh + rl + rc) / 3
        cv = np.cumsum(rv)
        vwap = np.cumsum(tp * rv) / np.where(cv > 0, cv, 1)
        n_cut = int((rm < cutoff_min).sum())
        iL, iH = int(np.argmin(rl)), int(np.argmax(rh))

        # up leg (low -> close)
        legU = Cd - Ld
        effU = _eff(rc[iL:], Ld)
        runmax = np.maximum.accumulate(rh[iL:])
        hiU = runmax[-1] - Ld
        retrU = float((runmax - rl[iL:]).max() / hiU) if hiU > 0 else 1.0
        # down leg (high -> close)
        legD = Hd - Cd
        effD = -_eff(rc[iH:], Hd)
        runmin = np.minimum.accumulate(rl[iH:])
        loD = Hd - runmin[-1]
        retrD = float((rh[iH:] - runmin).max() / loD) if loD > 0 else 1.0

        r = dict(symbol=sym, date=d_all[s], O=Od, H=Hd, L=Ld, C=Cd, rng=rng, rth_vol=rv.sum(),
                 iL=iL, iH=iH, n_cut=n_cut, legU=legU, effU=effU, retrU=retrU,
                 legD=legD, effD=effD, retrD=retrD,
                 locU=(Cd - Ld) / rng, locD=(Hd - Cd) / rng,
                 above_vwap_after_low=float((rc[iL:] > vwap[iL:]).mean()),
                 below_vwap_after_high=float((rc[iH:] < vwap[iH:]).mean()))

        # premarket (known at 09:25)
        if pm.sum() > 0:
            po, ph, pl, pc, pv = o[pm], h[pm], l[pm], c[pm], v[pm]
            r.update(pm_last=pc[-1], pm_first=po[0], pm_h=ph.max(), pm_l=pl.min(), pm_vol=pv.sum(),
                     pm_eff=_eff(pc, po[0]), pm_delta=_delta(po, ph, pl, pc, pv), pm_bars=int(pm.sum()))
        else:
            r.update(pm_last=np.nan, pm_first=np.nan, pm_h=np.nan, pm_l=np.nan, pm_vol=0.0,
                     pm_eff=0.0, pm_delta=0.0, pm_bars=0)

        # first 30 minutes (known at 10:00)
        f = rm < EARLY_END
        if f.sum() >= 4:
            fo, fh, fl, fc, fv = ro[f], rh[f], rl[f], rc[f], rv[f]
            orh, orl = fh.max(), fl.min()
            orr = orh - orl
            pos = (Od - orl) / orr if orr > 0 else 0.5
            k = int(f.sum()) - 1
            r.update(vol30=fv.sum(), or_h=orh, or_l=orl, p10=fc[-1], vwap10=vwap[k],
                     eff30=_eff(fc, Od), delta30=_delta(fo, fh, fl, fc, fv),
                     frac_above_vwap30=float((fc > vwap[: k + 1]).mean()),
                     open_drive=1.0 if pos <= 0.1 else (-1.0 if pos >= 0.9 else 0.0))
        else:
            continue
        out.append(r)
    return pd.DataFrame(out)


def add_features(d, thr):
    """d: day summaries for ONE symbol sorted by date -> features (only prior info) + labels."""
    d = d.sort_values("date").reset_index(drop=True)
    pC, pH, pL = d.C.shift(1), d.H.shift(1), d.L.shift(1)
    tr = np.maximum(d.H, pC) - np.minimum(d.L, pC)
    atr = tr.rolling(14).mean().shift(1)
    avgR = d.rng.rolling(20).mean().shift(1)
    d["atr14"], d["avgR20"] = atr, avgR

    # ---- labels -------------------------------------------------------------------------
    d["range_rel"] = d.rng / avgR
    big = d.range_rel >= thr["range_rel"]
    up = (big & (d.iL < d.n_cut) & (d.locU >= thr["close_loc"]) & (d.effU >= thr["eff"])
          & (d.retrU <= thr["retrace"]))
    dn = (big & (d.iH < d.n_cut) & (d.locD >= thr["close_loc"]) & (d.effD >= thr["eff"])
          & (d.retrD <= thr["retrace"]))
    d["trend_up"], d["trend_dn"] = up.astype(int), dn.astype(int)
    d["trend"] = (up | dn).astype(int)
    d["trend_dir"] = up.astype(int) - dn.astype(int)
    d["leg_rel"] = np.where(up, d.legU, np.where(dn, d.legD, np.nan)) / avgR
    d["trend_type"] = np.where(d.trend == 0, "",
                               np.where(np.where(up, d.iL, d.iH) <= 2, "open-drive",
                                        "flip/late-start"))

    # ---- pre-open features (09:25) ------------------------------------------------------
    pm_last = d.pm_last.fillna(pC)
    d["gap_atr"] = ((pm_last - pC) / atr).fillna(0)
    pmv = d.pm_vol
    d["pm_rvol_log"] = np.log((pmv + 1) / (pmv.rolling(20).mean().shift(1) + 1))
    d["pm_dollar_vol_log"] = np.log1p(pmv * pm_last.fillna(0))
    d["pm_range_atr"] = ((d.pm_h - d.pm_l) / atr).fillna(0)
    d["outside_prev_range"] = ((pm_last > pH) | (pm_last < pL)).astype(float)
    d["prev_range_rel"] = d.rng.shift(1) / avgR
    r1 = d.rng.shift(1)
    d["nr7"] = (r1 <= r1.rolling(7).min()).astype(float)
    d["inside_prev"] = ((d.H.shift(1) <= d.H.shift(2)) & (d.L.shift(1) >= d.L.shift(2))).astype(float)
    d["prev_close_loc"] = (2 * (d.C - d.L) / d.rng - 1).shift(1)
    d["prev_trend"] = d.trend_dir.shift(1)
    d["prev_rvol_log"] = np.log(d.rth_vol.shift(1) / d.rth_vol.rolling(20).mean().shift(2))
    d["atr_pct"] = atr / pC * 100
    d["ret5_atr"] = (pC - d.C.shift(6)) / atr
    d["ret20_atr"] = (pC - d.C.shift(21)) / atr
    d["dist_sma20_atr"] = (pC - d.C.rolling(20).mean().shift(1)) / atr
    d["dist_sma50_atr"] = (pC - d.C.rolling(50).mean().shift(1)) / atr
    for c in ("news_pre", "earn_pre", "news_rth"):
        if c not in d:
            d[c] = 0
        d[c] = d[c].fillna(0)
    d["news_pre_log"] = np.log1p(d.news_pre)
    d["news_rel_log"] = np.log((d.news_pre + 1) / (d.news_pre.rolling(20).mean().shift(1) + 1))
    d["earnings_flag"] = (d.earn_pre > 0).astype(float)

    # ---- first-30-minute features (10:00) -----------------------------------------------
    d["rvol30_log"] = np.log(d.vol30 / d.vol30.rolling(20).mean().shift(1))
    d["or30_rel"] = (d.or_h - d.or_l) / avgR
    d["move30_rel"] = (d.p10 - d.O) / avgR
    d["vwap_dist30"] = (d.p10 - d.vwap10) / avgR
    d["frac_above_vwap30"] = 2 * d.frac_above_vwap30 - 1
    d["gap_filled30"] = np.where(d.gap_atr > 0, d.or_l <= pC, np.where(d.gap_atr < 0, d.or_h >= pC, False)).astype(float)
    d["cvd_agrees30"] = (np.sign(d.delta30) == np.sign(d.move30_rel)).astype(float)
    sigs = np.sign(d[["gap_atr", "pm_eff", "move30_rel", "vwap_dist30", "delta30"]])
    d["align"] = sigs.sum(axis=1) / 5
    return d


SIGNED = ["gap_atr", "pm_eff", "pm_delta", "prev_close_loc", "prev_trend", "ret5_atr", "ret20_atr",
          "dist_sma20_atr", "dist_sma50_atr", "rel_gap_atr", "spy_gap_atr",
          "move30_rel", "eff30", "vwap_dist30", "frac_above_vwap30", "delta30", "open_drive",
          "align", "rel_move30", "spy_move30_rel"]
PRE_FEATS = ["abs_gap_atr", "pm_rvol_log", "pm_dollar_vol_log", "pm_range_atr", "abs_pm_eff",
             "abs_pm_delta", "outside_prev_range", "prev_range_rel", "nr7", "inside_prev",
             "abs_prev_close_loc", "abs_prev_trend", "prev_rvol_log", "atr_pct", "abs_ret5_atr",
             "abs_ret20_atr", "abs_dist_sma20_atr", "abs_dist_sma50_atr", "news_pre_log",
             "news_rel_log", "earnings_flag", "abs_spy_gap_atr", "abs_rel_gap_atr", "spy_trend_prev"]
EARLY_FEATS = PRE_FEATS + ["rvol30_log", "or30_rel", "abs_move30_rel", "abs_eff30", "abs_vwap_dist30",
                           "abs_frac_above_vwap30", "abs_delta30", "abs_open_drive", "cvd_agrees30",
                           "gap_filled30", "abs_align", "abs_rel_move30", "abs_spy_move30_rel"]
NICE = {
    "abs_gap_atr": "Gap size (ATR units)", "pm_rvol_log": "Premarket volume vs usual",
    "pm_dollar_vol_log": "Premarket $ volume", "pm_range_atr": "Premarket range (ATR)",
    "abs_pm_eff": "Premarket trend cleanliness", "abs_pm_delta": "Premarket volume delta (CVD proxy)",
    "outside_prev_range": "Premarket outside yesterday's range", "prev_range_rel": "Yesterday's range vs usual",
    "nr7": "Yesterday NR7 (narrowest of 7)", "inside_prev": "Yesterday inside day",
    "abs_prev_close_loc": "Yesterday closed at an extreme", "abs_prev_trend": "Yesterday was a trend day",
    "prev_rvol_log": "Yesterday's volume vs usual", "atr_pct": "ATR % (volatility)",
    "abs_ret5_atr": "5-day move (ATR)", "abs_ret20_atr": "20-day move (ATR)",
    "abs_dist_sma20_atr": "Distance from 20-day MA", "abs_dist_sma50_atr": "Distance from 50-day MA",
    "news_pre_log": "Overnight/premarket headlines", "news_rel_log": "Headlines vs usual",
    "earnings_flag": "Earnings-type headline", "abs_spy_gap_atr": "SPY gap size",
    "abs_rel_gap_atr": "Gap vs SPY gap", "spy_trend_prev": "SPY trended yesterday",
    "rvol30_log": "First-30-min relative volume", "or30_rel": "30-min opening range vs usual range",
    "abs_move30_rel": "First-30-min move size", "abs_eff30": "First-30-min cleanliness",
    "abs_vwap_dist30": "Distance from VWAP at 10:00", "abs_frac_above_vwap30": "Time on one side of VWAP",
    "abs_delta30": "First-30-min volume delta (CVD proxy)", "abs_open_drive": "Open at the low/high (open-drive)",
    "cvd_agrees30": "CVD agrees with price", "gap_filled30": "Gap filled in 30 min",
    "abs_align": "All signals aligned (gap, PM, move, VWAP, CVD)", "abs_rel_move30": "30-min move vs SPY",
    "abs_spy_move30_rel": "SPY first-30-min move",
}


def add_market(df, spy):
    """Attach SPY context by date and finish derived columns."""
    s = spy[["date", "gap_atr", "move30_rel", "trend"]].rename(
        columns={"gap_atr": "spy_gap_atr", "move30_rel": "spy_move30_rel", "trend": "spy_trend"})
    s["spy_trend_prev"] = s.spy_trend.shift(1)
    df = df.merge(s, on="date", how="left")
    df["rel_gap_atr"] = df.gap_atr - df.spy_gap_atr
    df["rel_move30"] = df.move30_rel - df.spy_move30_rel
    for c in SIGNED:
        df["abs_" + c] = df[c].abs()
    return df


# ----------------------------------------------------------------------------------------------
# Analysis
# ----------------------------------------------------------------------------------------------
def auc(y, x):
    from sklearn.metrics import roc_auc_score
    m = ~(pd.isna(x) | pd.isna(y))
    if m.sum() < 50 or y[m].nunique() < 2:
        return np.nan
    return roc_auc_score(y[m], x[m])


def univariate(df, feats, target="trend"):
    base = df[target].mean()
    rows = []
    for f in feats:
        x = df[f]
        a = auc(df[target], x)
        if np.isnan(a):
            continue
        q = x.rank(pct=True, method="first")
        top = df.loc[q > 0.8, target].mean()
        bot = df.loc[q <= 0.2, target].mean()
        rows.append(dict(feature=f, name=NICE.get(f, f), auc=a, power=abs(a - 0.5) * 2,
                         rate_top20=top, rate_bottom20=bot, lift_top20=top / base, lift_bottom20=bot / base))
    return pd.DataFrame(rows).sort_values("power", ascending=False)


def quintile_table(df, f, target="trend"):
    x = df[f]
    if x.nunique() <= 3:
        g = df.groupby(x)[target].agg(["mean", "size"])
        g.index = [f"= {v:g}" for v in g.index]
    else:
        q = pd.qcut(x.rank(method="first"), 5, labels=False)
        g = df.groupby(q).agg(mean=(target, "mean"), size=(target, "size"), lo=(f, "min"), hi=(f, "max"))
        g.index = [f"Q{i + 1} [{r.lo:.2f}..{r.hi:.2f}]" for i, r in g.iterrows()]
        g = g[["mean", "size"]]
    return g


def direction_table(df):
    t = df[df.trend == 1]
    rows = []
    for f in ["gap_atr", "pm_eff", "pm_delta", "rel_gap_atr", "dist_sma50_atr", "ret20_atr", "prev_close_loc",
              "move30_rel", "vwap_dist30", "frac_above_vwap30", "delta30", "open_drive", "align", "rel_move30"]:
        s = np.sign(t[f])
        m = s != 0
        if m.sum() < 30:
            continue
        rows.append(dict(signal=f, name=NICE.get("abs_" + f, f), hit_rate=(s[m] == t.trend_dir[m]).mean(),
                         n=int(m.sum())))
    return pd.DataFrame(rows).sort_values("hit_rate", ascending=False)


def split_dates(df, frac=0.7):
    ds = np.sort(df.date.unique())
    cut = ds[int(len(ds) * frac)]
    return df[df.date < cut], df[df.date >= cut], cut


def fit_models(train, test, feats, label):
    from sklearn.ensemble import HistGradientBoostingClassifier
    from sklearn.linear_model import LogisticRegression
    from sklearn.metrics import roc_auc_score
    Xtr, Xte = train[feats].astype(float), test[feats].astype(float)
    med = Xtr.median()
    Xtr_f, Xte_f = Xtr.fillna(med), Xte.fillna(med)
    lo, hi = Xtr_f.quantile(0.01), Xtr_f.quantile(0.99)
    Xtr_c, Xte_c = Xtr_f.clip(lo, hi, axis=1), Xte_f.clip(lo, hi, axis=1)
    mu, sd = Xtr_c.mean(), Xtr_c.std().replace(0, 1)
    lr = LogisticRegression(max_iter=2000, C=0.5, class_weight="balanced")
    lr.fit((Xtr_c - mu) / sd, train.trend)
    p_lr = lr.predict_proba((Xte_c - mu) / sd)[:, 1]
    gb = HistGradientBoostingClassifier(max_iter=300, learning_rate=0.05, max_leaf_nodes=15,
                                        min_samples_leaf=200, l2_regularization=1.0)
    gb.fit(Xtr, train.trend)
    p_gb = gb.predict_proba(Xte)[:, 1]
    res = dict(label=label, auc_logistic=roc_auc_score(test.trend, p_lr), auc_gbm=roc_auc_score(test.trend, p_gb))
    model = dict(label=label, target="trend (either direction)", features=feats,
                 fill_median=med.round(6).to_dict(), clip_lo=lo.round(6).to_dict(), clip_hi=hi.round(6).to_dict(),
                 mean=mu.round(6).to_dict(), std=sd.round(6).to_dict(),
                 coef=dict(zip(feats, np.round(lr.coef_[0], 6))), intercept=float(lr.intercept_[0]),
                 note="score = intercept + sum(coef * (clip(fill(x)) - mean)/std); prob = 1/(1+exp(-score)). "
                      "class_weight=balanced, so use the score for RANKING stocks, not as a true probability.")
    return res, p_lr, p_gb, model


def topk_precision(test, prob, ks=(5, 10, 20), dir_col=None):
    t = test.assign(p=prob)
    rows = []
    for k in ks:
        pick = t.sort_values("p", ascending=False).groupby("date").head(k)
        r = dict(k=k, trend_rate=pick.trend.mean(), lift=pick.trend.mean() / t.trend.mean(), n=len(pick))
        if dir_col is not None:
            tp = pick[pick.trend == 1]
            s = np.sign(tp[dir_col])
            r["dir_hit_on_trend_days"] = (s == tp.trend_dir).mean() if len(tp) else np.nan
            r["right_dir_trend_rate"] = ((pick.trend == 1) & (np.sign(pick[dir_col]) == pick.trend_dir)).mean()
        rows.append(r)
    return pd.DataFrame(rows)


def rule_search(train, test, feats, min_frac=0.004, top=20):
    base_tr, base_te = train.trend.mean(), test.trend.mean()
    n_days_te = test.date.nunique()
    conds = []
    for f in feats:
        x = train[f].dropna()
        if x.nunique() <= 3:
            for v in sorted(x.unique()):
                conds.append((f, "==", float(v)))
            continue
        for qq, op in ((0.8, ">="), (0.9, ">="), (0.95, ">="), (0.2, "<="), (0.1, "<=")):
            conds.append((f, op, float(x.quantile(qq))))

    def mask(df, c):
        f, op, v = c
        return (df[f] >= v) if op == ">=" else (df[f] <= v) if op == "<=" else (df[f] == v)

    mtr = {c: mask(train, c).to_numpy() for c in conds}
    ytr = train.trend.to_numpy()
    minn = max(150, int(len(train) * min_frac))
    cands = []
    for i, a in enumerate(conds):
        ma = mtr[a]
        if ma.sum() >= minn:
            cands.append(((a,), ytr[ma].mean(), int(ma.sum())))
        for b in conds[i + 1:]:
            if b[0] == a[0]:
                continue
            mb = ma & mtr[b]
            if mb.sum() >= minn:
                cands.append(((a, b), ytr[mb].mean(), int(mb.sum())))
    cands.sort(key=lambda z: -z[1])
    rows, seen = [], set()
    for rule, rate, n in cands:
        key = tuple(sorted(c[0] for c in rule))
        if key in seen:
            continue
        seen.add(key)
        mte = np.ones(len(test), bool)
        for c in rule:
            mte &= mask(test, c).to_numpy()
        rows.append(dict(rule=" AND ".join(f"{NICE.get(f, f)} {op} {v:.2f}" for f, op, v in rule),
                         train_rate=rate, train_lift=rate / base_tr, train_n=n,
                         test_rate=test.trend[mte].mean() if mte.sum() else np.nan,
                         test_lift=(test.trend[mte].mean() / base_te) if mte.sum() else np.nan,
                         test_n=int(mte.sum()), picks_per_day=mte.sum() / n_days_te))
        if len(rows) >= top:
            break
    return pd.DataFrame(rows)


def md(df, floatfmt="{:.3f}", pct_cols=()):
    if df is None or len(df) == 0:
        return "_(no data)_\n"
    cols = list(df.columns)
    out = ["| " + " | ".join(str(c) for c in cols) + " |", "|" + "---|" * len(cols)]
    for _, r in df.iterrows():
        cells = []
        for c in cols:
            v = r[c]
            if isinstance(v, (float, np.floating)):
                cells.append("" if np.isnan(v) else (f"{v * 100:.1f}%" if c in pct_cols else floatfmt.format(v)))
            else:
                cells.append(str(v))
        out.append("| " + " | ".join(cells) + " |")
    return "\n".join(out) + "\n"


def analyse(df, out_dir, meta):
    os.makedirs(out_dir, exist_ok=True)
    df = df.dropna(subset=["avgR20", "atr14", "rvol30_log"]).copy()
    df = df[np.isfinite(df.rvol30_log)]
    base = df.trend.mean()
    R = []
    R.append("# Trend-Day Research — what big trend days have in common\n\n")
    R.append(f"Period **{meta['start']} → {meta['end']}** · {df.symbol.nunique()} stocks · "
             f"{df.date.nunique()} trading days · {len(df):,} stock-days\n\n")
    R.append("**Trend day** = range ≥ {range_rel}× the stock's 20-day average, day's low/high set before "
             "{cutoff} ET, close in the top/bottom {cl:.0%} of the range, leg efficiency ≥ {eff}, "
             "no pullback deeper than {retr:.0%} of the leg.\n".format(
                 cutoff=meta["cutoff"], cl=1 - meta["thr"]["close_loc"], **{k: meta["thr"][k] for k in ("range_rel", "eff")},
                 retr=meta["thr"]["retrace"]))
    R.append(f"\n## 1. How often\n\n- Base rate: **{base:.1%}** of stock-days are trend days "
             f"(up {df.trend_up.mean():.1%}, down {df.trend_dn.mean():.1%}).\n")
    per_day = df.groupby("date").trend.sum()
    R.append(f"- Per day across the universe: median **{per_day.median():.0f}** trend stocks "
             f"(10th–90th pct: {per_day.quantile(.1):.0f}–{per_day.quantile(.9):.0f}).\n")
    tt = df[df.trend == 1].trend_type.value_counts(normalize=True)
    R.append("- Type: " + ", ".join(f"{k} {v:.0%}" for k, v in tt.items()) +
             " (open-drive = extreme set in the first 15 min; flip/late-start = opened the other way or chopped first).\n")
    if "spy_trend" in df:
        a, b = df[df.spy_trend == 1].trend.mean(), df[df.spy_trend == 0].trend.mean()
        R.append(f"- When **SPY itself is a trend day**, stocks trend {a:.1%} of the time vs {b:.1%} otherwise "
                 f"(×{a / b:.2f}).\n")
    tr = df[df.trend == 1]
    R.append(f"- Typical trend leg: median {tr.leg_rel.median():.2f}× the stock's average daily range.\n")

    uni_pre = univariate(df, PRE_FEATS)
    uni_early = univariate(df, [f for f in EARLY_FEATS if f not in PRE_FEATS])
    uni_all = univariate(df, EARLY_FEATS)
    uni_all.to_csv(os.path.join(out_dir, "univariate.csv"), index=False)
    cols = ["name", "auc", "rate_top20", "lift_top20", "rate_bottom20", "lift_bottom20"]
    pc = ("rate_top20", "rate_bottom20")
    R.append("\n## 2. What separates trend days — single features\n\nAUC 0.5 = useless, 1.0 = perfect "
             "(below 0.5 means the LOW end is the trend end). Rate/lift for the top and bottom 20% of each feature.\n")
    R.append("\n### Known before the open (09:25 ET)\n\n" + md(uni_pre[cols].head(15), pct_cols=pc))
    R.append("\n### Known after the first 30 minutes (10:00 ET)\n\n" + md(uni_early[cols], pct_cols=pc))
    prof = []
    for f in uni_all.feature.head(12):
        prof.append(dict(name=NICE.get(f, f), trend_days=df.loc[df.trend == 1, f].median(),
                         normal_days=df.loc[df.trend == 0, f].median()))
    R.append("\n### Typical trend day vs normal day (medians)\n\n" + md(pd.DataFrame(prof)))
    R.append("\n### Detail: trend-day rate by quintile for the strongest features\n")
    for f in uni_all.feature.head(6):
        q = quintile_table(df, f).reset_index().rename(columns={"index": "bucket", "mean": "trend_rate"})
        R.append(f"\n**{NICE.get(f, f)}**\n\n" + md(q, pct_cols=("trend_rate",)))

    R.append("\n## 3. Direction — once it's a trend day, which way?\n\nShare of trend days where the "
             "sign of the signal matched the trend's direction (50% = coin flip).\n\n" +
             md(direction_table(df), pct_cols=("hit_rate",)))

    train, test, cut = split_dates(df)
    R.append(f"\n## 4. Scanner test (trained before {pd.Timestamp(cut).date()}, graded after)\n")
    models = {}
    for label, feats, dcol in (("pre-open 09:25", PRE_FEATS, "gap_atr"), ("10:00 (first 30 min)", EARLY_FEATS, "align")):
        res, p_lr, p_gb, model = fit_models(train, test, feats, label)
        models[label] = model
        R.append(f"\n### {label}\n\nOut-of-sample AUC: logistic **{res['auc_logistic']:.3f}**, "
                 f"gradient boosting **{res['auc_gbm']:.3f}**. Test-period base rate {test.trend.mean():.1%}.\n\n")
        tk = topk_precision(test, p_gb, dir_col=dcol)
        tk.insert(0, "model", "boosting")
        tk2 = topk_precision(test, p_lr, dir_col=dcol)
        tk2.insert(0, "model", "logistic")
        R.append("Top-K stocks flagged per day → how many were real trend days, and whether the direction "
                 f"signal (`{dcol}`) pointed the right way:\n\n" +
                 md(pd.concat([tk, tk2]), pct_cols=("trend_rate", "dir_hit_on_trend_days", "right_dir_trend_rate")))
        coefs = pd.Series(model["coef"]).sort_values(key=abs, ascending=False).head(12)
        R.append("\nLargest logistic weights (standardised): " +
                 ", ".join(f"{NICE.get(k, k)} {v:+.2f}" for k, v in coefs.items()) + "\n")
    with open(os.path.join(out_dir, "scanner_model.json"), "w") as fh:
        json.dump(models, fh, indent=1, default=float)

    rules = rule_search(train, test, list(uni_all.feature.head(12)))
    rules.to_csv(os.path.join(out_dir, "rules.csv"), index=False)
    R.append("\n## 5. Simple scanner rules (found on train, checked on test)\n\n" +
             md(rules, pct_cols=("train_rate", "test_rate")))

    R.append("\n## Notes\n- Volume delta is a bar-based CVD proxy (close position in the bar × volume, the "
             "same idea as VWAD/accumulation-distribution). True tick CVD (like ATAS) can be added for the "
             "shortlist once the strongest filters are known.\n- Everything in sections 2–5 uses only data "
             "available at the decision time; labels use the full day.\n- Files: `features.csv.gz` (every "
             "stock-day), `univariate.csv`, `rules.csv`, `scanner_model.json` (weights for a live scanner).\n")
    report = "".join(R)
    with open(os.path.join(out_dir, "report.md"), "w") as fh:
        fh.write(report)
    keep = ["symbol", "date", "trend", "trend_dir", "trend_type", "range_rel", "leg_rel"] + SIGNED + EARLY_FEATS
    keep = list(dict.fromkeys(c for c in keep if c in df))
    df[keep].to_csv(os.path.join(out_dir, "features.csv.gz"), index=False, compression="gzip")
    return report


# ----------------------------------------------------------------------------------------------
# Pipeline
# ----------------------------------------------------------------------------------------------
def process_bars(bars, cutoff_min):
    bars = bars.copy()
    bars["t"] = pd.to_datetime(bars["t"], utc=True).dt.tz_convert(NY)
    out = [day_summaries(s, g, cutoff_min) for s, g in bars.groupby("symbol", sort=False)]
    out = [o for o in out if len(o)]
    return pd.concat(out, ignore_index=True) if out else pd.DataFrame()


def finish_symbol(d, news, thr):
    if news is not None and len(news):
        d = d.merge(news, on=["symbol", "date"], how="left")
    return add_features(d, thr)


def run(args):
    thr = dict(range_rel=args.range_rel, close_loc=args.close_loc, eff=args.eff, retrace=args.retrace)
    h, mnt = map(int, args.cutoff.split(":"))
    cutoff_min = h * 60 + mnt
    if args.selftest:
        bars, news_rows = synthetic(args)
        syms = sorted(set(bars.symbol) - {"SPY"})
        end = pd.Timestamp(bars.t.max()).tz_convert(NY)
        start = pd.Timestamp(bars.t.min()).tz_convert(NY)
        summaries = process_bars(bars, cutoff_min)
    else:
        syms = [s for s in build_universe(args) if s != "SPY"]
        end = datetime.now(timezone.utc) - timedelta(minutes=20)
        start = end - timedelta(days=int(args.days * 1.45) + 90)
        log(f"fetching {args.timeframe} bars for {len(syms)} stocks + SPY, {start.date()} → {end.date()} ...")
        batches = [["SPY"]] + [syms[i:i + args.batch] for i in range(0, len(syms), args.batch)]
        parts, done = [], 0

        def job(b):
            return process_bars(fetch_bars(b, args.timeframe, start.isoformat(), end.isoformat(), args.feed),
                                cutoff_min)
        with ThreadPoolExecutor(args.workers) as ex:
            futs = {ex.submit(job, b): b for b in batches}
            for f in as_completed(futs):
                try:
                    parts.append(f.result())
                except Exception as e:
                    log("  batch failed:", futs[f][:3], str(e)[:200])
                done += 1
                if done % 5 == 0 or done == len(batches):
                    log(f"  {done}/{len(batches)} batches")
        summaries = pd.concat([p for p in parts if len(p)], ignore_index=True)
        news_rows = []
        if args.news:
            log("fetching news...")
            try:
                news_rows = fetch_news(start, end)
            except Exception as e:
                log("news failed, continuing without:", str(e)[:200])

    tdates = summaries[summaries.symbol == "SPY"].date.unique()
    news = news_table(news_rows, tdates)
    news["date"] = pd.to_datetime(news["date"])
    summaries["date"] = pd.to_datetime(summaries["date"])
    feats = [finish_symbol(g, news[news.symbol == s], thr) for s, g in summaries.groupby("symbol")]
    allf = pd.concat(feats, ignore_index=True)
    spy = allf[allf.symbol == "SPY"]
    df = add_market(allf[allf.symbol != "SPY"], spy)
    keep_dates = np.sort(df.date.unique())[-args.days:]
    df = df[df.date.isin(keep_dates)]
    meta = dict(start=str(pd.Timestamp(keep_dates[0]).date()), end=str(pd.Timestamp(keep_dates[-1]).date()),
                cutoff=args.cutoff, thr=thr)
    log(f"analysing {len(df):,} stock-days ...")
    rep = analyse(df, args.out, meta)
    log("done →", args.out)
    return rep


# ----------------------------------------------------------------------------------------------
# Synthetic data (pipeline self-test only — results are meaningless)
# ----------------------------------------------------------------------------------------------
def synthetic(args):
    rng = np.random.default_rng(7)
    days = pd.bdate_range("2025-01-02", periods=args.days + 80, tz=NY)
    syms = ["SPY"] + [f"S{i:03d}" for i in range(args.max_symbols if args.max_symbols < 200 else 40)]
    rows = []
    mins = np.arange(4 * 60, 20 * 60, 5)
    for s in syms:
        px, vol0 = 50 + rng.random() * 200, rng.uniform(2e5, 2e6)
        for d in days:
            catalyst = rng.random() < 0.08
            drift = (rng.choice([-1, 1]) * rng.uniform(0.02, 0.05) if catalyst else 0) / 78
            gap = (np.sign(drift) * rng.uniform(0.01, 0.04) if catalyst and rng.random() < 0.7 else rng.normal(0, .004))
            vm = 3.0 if catalyst else 1.0
            p = px * (1 + gap)
            for m in mins:
                sess = RTH_OPEN <= m < RTH_CLOSE
                sig = 0.0025 if sess else 0.0008
                r = rng.normal(drift if sess else 0, sig)
                o = p
                c = p * (1 + r)
                h, l = max(o, c) * (1 + abs(rng.normal(0, sig / 2))), min(o, c) * (1 - abs(rng.normal(0, sig / 2)))
                v = vol0 * vm * (rng.uniform(.5, 1.5)) * (1 if sess else 0.05) * (3 if m < 600 and sess else 1)
                rows.append((s, d + pd.Timedelta(minutes=int(m)), o, h, l, c, v))
                p = c
            px = p
    bars = pd.DataFrame(rows, columns=["symbol", "t", "o", "h", "l", "c", "v"])
    bars["t"] = bars.t.dt.tz_convert("UTC")
    return bars, []


def main():
    ap = argparse.ArgumentParser(description=__doc__, formatter_class=argparse.RawDescriptionHelpFormatter)
    ap.add_argument("--days", type=int, default=180, help="trading days to study")
    ap.add_argument("--max-symbols", type=int, default=600)
    ap.add_argument("--min-dollar-volume", type=float, default=30e6)
    ap.add_argument("--min-price", type=float, default=5)
    ap.add_argument("--symbols", help="comma list instead of the auto universe")
    ap.add_argument("--symbols-file", help="file with tickers (e.g. your S&P 500 list)")
    ap.add_argument("--timeframe", default="5Min")
    ap.add_argument("--feed", default="sip")
    ap.add_argument("--batch", type=int, default=25)
    ap.add_argument("--workers", type=int, default=4)
    ap.add_argument("--news", action=argparse.BooleanOptionalAction, default=True)
    ap.add_argument("--cutoff", default="11:00", help="trend extreme must be set before this ET time")
    ap.add_argument("--range-rel", type=float, default=1.2)
    ap.add_argument("--close-loc", type=float, default=0.75)
    ap.add_argument("--eff", type=float, default=0.20)
    ap.add_argument("--retrace", type=float, default=0.50)
    ap.add_argument("--out", default="research/trend-days")
    ap.add_argument("--selftest", action="store_true", help="run on synthetic data (no API)")
    args = ap.parse_args()
    run(args)


if __name__ == "__main__":
    main()
