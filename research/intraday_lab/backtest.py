#!/usr/bin/env python3
"""
Intraday Lab backtester — S&P 500 Stocks in Play, 1-minute bars + NBBO order flow.

Rules common to every strategy
  * Signals use only completed 1-min bars; orders fill on the NEXT bar (market = next open, stop-entry = the
    trigger level or the open if it gaps through). Stops are checked intrabar; if stop and target sit in the same
    bar the stop is assumed to hit first (conservative).
  * Costs per side = half the quoted NBBO spread at that minute + `extra_bps` (CFD mark-up / slippage).
  * Results in R (risk = entry - stop) and in % of entry price, net of costs. Everything flat by 15:59 ET.

Strategies
  A0  naive "follow the move": enter at 09:45 in the direction of the first 15 min, stop other side of the 15-min range
  A   5-min Opening Range Breakout on the top-N Stocks in Play (Zarattini-Barbon-Aziz): stop-entry at OR high/low in the
      direction of the first 5-min candle, stop 10% ATR, exit at the close
  B   "Drive + pullback, ride the trend": opening drive >= k*ATR on the trend side of VWAP, first pullback into a Fibonacci
      zone of the drive, entry when a bar closes back in the trend direction; optional CVD / WVAD confirmation;
      exits: close, VWAP break, ATR trail, or fixed R target
  C   "Scalp every pullback": B's entry, take profit at a retest of the last swing extreme (or a fixed R),
      then re-enter on each new pullback in the same trend (max K trades/day)
"""
import argparse, glob, json, os, sys, time
from dataclasses import dataclass, asdict
import numpy as np
import pandas as pd

HERE = os.path.dirname(os.path.abspath(__file__))
ET = "America/New_York"


# ───────────────────────────── data ─────────────────────────────
@dataclass
class Day:
    date: str; sym: str; rank: int; atr: float; o: np.ndarray; h: np.ndarray; l: np.ndarray; c: np.ndarray
    v: np.ndarray; vwap: np.ndarray; cvd: np.ndarray; wvad: np.ndarray; spread: np.ndarray; t: list
    pm_high: float; pm_low: float; prev_close: float; spy_c: np.ndarray
    prev_high: float = np.nan; prev_low: float = np.nan


def load(data_dir, months=None, sel_path=None):
    files = sorted(glob.glob(os.path.join(data_dir, "*.parquet")))
    if months: files = [f for f in files if os.path.basename(f)[:7] in months]
    df = pd.concat([pd.read_parquet(f) for f in files], ignore_index=True)
    df["ts"] = pd.to_datetime(df.ts, utc=True).dt.tz_convert(ET)
    df["hm"] = df.ts.dt.hour * 60 + df.ts.dt.minute
    sel = pd.read_csv(sel_path or os.path.join(HERE, "selection.csv"))
    sel = sel.set_index(["date", "sym"])
    days = []
    full = np.arange(570, 960)  # 09:30 .. 15:59
    spy = {d: g[(g.hm >= 570) & (g.hm < 960)].set_index("hm").close.reindex(full).ffill().bfill().values
           for d, g in df[df.sym == "SPY"].groupby("date")}
    for (d, s), g in df[df.sym != "SPY"].groupby(["date", "sym"], sort=True):
        if (d, s) not in sel.index: continue
        info = sel.loc[(d, s)]
        pm = g[g.hm < 570]
        r = g[(g.hm >= 570) & (g.hm < 960)].set_index("hm").reindex(full)
        if r.close.notna().sum() < 300: continue
        r["close"] = r.close.ffill().bfill()
        for k in ("open", "high", "low"): r[k] = r[k].fillna(r.close)
        for k in ("buy", "sell"):
            if k not in r: r[k] = 0.0
        r = r.fillna({"volume": 0, "buy": 0, "sell": 0})
        tp = (r.high + r.low + r.close) / 3
        cv = r.volume.cumsum().replace(0, np.nan)
        vwap = ((tp * r.volume).cumsum() / cv).ffill().fillna(tp).values
        rng = (r.high - r.low).replace(0, np.nan)
        wvad = (((r.close - r.open) / rng).fillna(0) * r.volume).cumsum().values
        sp = r.spread_bps.ffill().bfill().fillna(5).values if "spread_bps" in r else np.full(len(r), 5.0)
        days.append(Day(d, s, int(info["rank"]), float(info.atr14), r.open.values.astype(float), r.high.values.astype(float),
                        r.low.values.astype(float), r.close.values.astype(float), r.volume.values.astype(float), vwap,
                        (r.buy - r.sell).cumsum().values.astype(float), wvad, np.clip(sp, 0.5, 200),
                        [f"{m // 60:02d}:{m % 60:02d}" for m in full],
                        float(pm.high.max()) if len(pm) else np.nan, float(pm.low.min()) if len(pm) else np.nan,
                        float(info.prev_close), spy.get(d, np.full(390, np.nan)),
                        float(info.get('prev_high', np.nan)), float(info.get('prev_low', np.nan))))
    return days


# ───────────────────────────── trade engine ─────────────────────────────
def close_trade(day, side, i_in, px_in, stop0, i_out, px_out, why, extra_bps, tag=""):
    risk = abs(px_in - stop0)
    if risk <= 0: return None
    cost = (day.spread[i_in] / 2 + extra_bps) / 1e4 * px_in + (day.spread[i_out] / 2 + extra_bps) / 1e4 * px_out
    gross = (px_out - px_in) * side
    return {"date": day.date, "sym": day.sym, "rank": day.rank, "side": "long" if side > 0 else "short",
            "t_in": day.t[i_in], "t_out": day.t[i_out], "px_in": round(px_in, 4), "stop": round(stop0, 4),
            "px_out": round(px_out, 4), "why": why, "R_gross": gross / risk, "R": (gross - cost) / risk,
            "pct": (gross - cost) / px_in * 100, "cost_R": cost / risk, "risk_atr": risk / day.atr, "tag": tag,
            "mins": i_out - i_in}


def manage(day, side, i, px_in, stop, p, extra_bps, target=None, tag=""):
    if p.get("fixed"):
        import fixed_rules
        return fixed_rules.fixed_manage(day, side, i, px_in, p, extra_bps, tag)
    """Walk forward from bar i (entry bar) applying stop / target / exit rule. Returns (trade, exit_index)."""
    stop0 = stop; risk = abs(px_in - stop0); best = px_in
    o, h, l, c = day.o, day.h, day.l, day.c
    for j in range(i, 390):
        # entry bar: 1-min bars can't tell whether the low/high came before or after the fill.
        # entry_bar="strict" (default): any touch stops out; "close": only if the bar closes beyond the stop.
        if j == i and p.get("entry_bar") == "close":
            if (c[j] - stop) * side <= 0:
                return close_trade(day, side, i, px_in, stop0, j, c[j], "stop", extra_bps, tag), j
            continue
        # intrabar stop first (conservative), then target
        if side > 0 and l[j] <= stop:
            return close_trade(day, side, i, px_in, stop0, j, min(stop, o[j]) if j > i else stop, "stop", extra_bps, tag), j
        if side < 0 and h[j] >= stop:
            return close_trade(day, side, i, px_in, stop0, j, max(stop, o[j]) if j > i else stop, "stop", extra_bps, tag), j
        if target is not None:
            if side > 0 and h[j] >= target:
                return close_trade(day, side, i, px_in, stop0, j, max(target, o[j]) if j > i else target, "target", extra_bps, tag), j
            if side < 0 and l[j] <= target:
                return close_trade(day, side, i, px_in, stop0, j, min(target, o[j]) if j > i else target, "target", extra_bps, tag), j
        if j >= p.get("flat_at", 389):
            return close_trade(day, side, i, px_in, stop0, j, c[j], "close", extra_bps, tag), j
        # end-of-bar exit rules (fill next bar open)
        ex = p.get("exit", "close")
        if ex == "vwap" and j > i and (c[j] - day.vwap[j]) * side < 0 and j + 1 < 390:
            return close_trade(day, side, i, px_in, stop0, j + 1, o[j + 1], "vwap", extra_bps, tag), j + 1
        if ex == "atr_trail":
            best = max(best, h[j]) if side > 0 else min(best, l[j])
            trail = best - side * p.get("trail_atr", 0.5) * day.atr
            if (trail - stop) * side > 0 and (best - px_in) * side >= p.get("trail_after_R", 1.0) * risk: stop = trail
        if ex == "breakeven" and (c[j] - px_in) * side >= risk: stop = px_in
    return close_trade(day, side, i, px_in, stop0, 389, c[389], "close", extra_bps, tag), 389


# ───────────────────────────── strategies ─────────────────────────────
def strat_A0(day, p, xb):
    k = p.get("or_min", 15)
    d = np.sign(day.c[k - 1] - day.o[0])
    if d == 0: return []
    if p.get("fade"): d = -d
    stop = day.l[:k].min() if d > 0 else day.h[:k].max()
    if p.get("limit"):
        lim = day.c[k - 1] * (1 - d * day.spread[k - 1] / 2 / 1e4)
        jf = next((j for j in range(k, min(k + 3, 390)) if (day.l[j] < lim - 0.005 if d > 0 else day.h[j] > lim + 0.005)), None)
        if jf is None: return []
        t, _ = manage(day, d, jf, lim, stop, p, xb, tag="L")
        return [t] if t else []
    t, _ = manage(day, d, k, day.o[k], stop, p, xb, tag="A0")
    return [t] if t else []


def strat_A(day, p, xb):
    if day.rank > p.get("top", 20): return []
    k = p.get("or_min", 5)
    d = np.sign(day.c[k - 1] - day.o[0])
    if d == 0: return []
    if p.get("cvd_or") and np.sign(day.cvd[k - 1]) != d: return []
    lvl = day.h[:k].max() if d > 0 else day.l[:k].min()
    for j in range(k, p.get("entry_until", 389)):
        hit = day.h[j] >= lvl if d > 0 else day.l[j] <= lvl
        if hit:
            px = max(lvl, day.o[j]) if d > 0 else min(lvl, day.o[j])
            stop = px - d * p.get("stop_atr", 0.10) * day.atr
            t, _ = manage(day, d, j, px, stop, p, xb, target=None, tag="A")
            return [t] if t else []
    return []


def pullback_entries(day, p, xb, scalp=False):
    """Shared engine for B (first pullback, ride) and C (every pullback, scalp)."""
    if day.rank > p.get("top", 30): return []
    atr, o, h, l, c, vw, cvd, wv = day.atr, day.o, day.h, day.l, day.c, day.vwap, day.cvd, day.wvad
    zlo, zhi = p.get("zone", (0.382, 0.618))
    drive = p.get("drive_atr", 0.3); start = p.get("drive_from", 5); last = p.get("entry_until", 120)
    trades = []; side = 0
    # 1) find the drive
    for j in range(start, last):
        mv = c[j] - o[0]
        if abs(mv) >= drive * atr and (c[j] - vw[j]) * np.sign(mv) > 0:
            side = int(np.sign(mv)); jd = j; break
    if not side: return []
    leg0 = (l[:jd + 1].min() if side > 0 else h[:jd + 1].max())     # start of the leg
    ext = (h[:jd + 1].max() if side > 0 else l[:jd + 1].min()); jext = jd   # swing extreme
    pb_ext = None; cvd_at_ext = cvd[jd]; wv_at_ext = wv[jd]
    j = jd + 1; n = 0
    while j < min(last, 388):
        # update swing extreme / pullback extreme
        if (h[j] if side > 0 else -l[j]) > (ext if side > 0 else -ext):
            if pb_ext is not None and scalp:          # new leg starts from the last pullback extreme
                leg0 = pb_ext
            ext = h[j] if side > 0 else l[j]; jext = j; pb_ext = None; cvd_at_ext = cvd[j]; wv_at_ext = wv[j]
            j += 1; continue
        pb_ext = (l[j] if pb_ext is None else min(pb_ext, l[j])) if side > 0 else (h[j] if pb_ext is None else max(pb_ext, h[j]))
        leg = abs(ext - leg0)
        if leg <= 0: j += 1; continue
        retr = abs(ext - pb_ext) / leg
        if retr > p.get("max_retr", 0.786):
            if not scalp: return trades                     # trend broken: stop looking for the ride
            leg0 = pb_ext; ext = c[j]; jext = j; pb_ext = None; j += 1; continue
        trig = retr >= zlo and (c[j] > h[j - 1] if side > 0 else c[j] < l[j - 1]) and (c[j] - vw[j]) * side > 0
        if trig and p.get("cvd_hold") is not None:
            # sellers not aggressive in the pullback: CVD gave back <= cvd_hold of what it gained during the leg
            gained = (cvd_at_ext - np.min(cvd[:jext + 1])) if side > 0 else (np.max(cvd[:jext + 1]) - cvd_at_ext)
            lost = (cvd_at_ext - cvd[j]) * side
            trig = gained > 0 and lost <= p["cvd_hold"] * gained
        if trig and p.get("cvd_turn"):
            trig = (cvd[j] - cvd[j - 2]) * side > 0
        if trig and p.get("wvad_turn"):
            trig = (wv[j] - wv[j - 2]) * side > 0
        if trig and retr <= zhi and j + 1 < 390:
            px = o[j + 1]
            if p.get("limit"):
                lim = c[j] * (1 - side * day.spread[j] / 2 / 1e4)          # join the bid (long) / ask (short)
                jf = next((k for k in range(j + 1, min(j + 1 + p.get("limit_bars", 3), 390))
                           if (l[k] < lim - 0.005 if side > 0 else h[k] > lim + 0.005)), None)
                if jf is None: j += 1; continue                          # not filled: keep scanning
                t, jx = manage(day, side, jf, lim, pb_ext - side * p.get("stop_buf_atr", 0.03) * atr, p, xb, tag="L")
                if t: trades.append(t)
                n += 1
                if not scalp or n >= p.get("max_trades", 5) or t is None or t["why"] in ("close",): return trades
                leg0 = pb_ext; ext = h[jx] if side > 0 else l[jx]; jext = jx; pb_ext = None; cvd_at_ext = cvd[jx]
                j = jx + 1; continue
            stop = pb_ext - side * p.get("stop_buf_atr", 0.03) * atr
            if (px - stop) * side < p.get("min_risk_atr", 0.05) * atr: stop = px - side * p.get("min_risk_atr", 0.05) * atr
            target = None
            if scalp:
                target = ext if p.get("tp") == "retest" else px + side * p.get("tp_R", 1.0) * abs(px - stop)
                if (target - px) * side <= 0: target = px + side * abs(px - stop)
            elif p.get("tp_R"):
                target = px + side * p["tp_R"] * abs(px - stop)
            t, jx = manage(day, side, j + 1, px, stop, p, xb, target=target, tag="C" if scalp else "B")
            if t: trades.append(t)
            n += 1
            if not scalp or n >= p.get("max_trades", 5) or t is None or t["why"] in ("close",): return trades
            # after a scalp: continue scanning from exit; new leg from the pullback low
            leg0 = pb_ext; ext = h[jx] if side > 0 else l[jx]; jext = jx; pb_ext = None; cvd_at_ext = cvd[jx]
            j = jx + 1; continue
        j += 1
    return trades


def strat_B(day, p, xb): return pullback_entries(day, p, xb, scalp=False)
def strat_C(day, p, xb): return pullback_entries(day, p, xb, scalp=True)


STRATS = {"A0": strat_A0, "A": strat_A, "B": strat_B, "C": strat_C}

VARIANTS = [
    ("A0 follow 15-min move, stop other side, hold to close", "A0", {"or_min": 15}),
    ("A0 follow 5-min move", "A0", {"or_min": 5}),
    ("A  ORB5 top20, stop 10% ATR, close (paper)", "A", {"top": 20}),
    ("A  ORB5 top10", "A", {"top": 10}),
    ("A  ORB5 top30", "A", {"top": 30}),
    ("A  ORB5 top20, stop 25% ATR", "A", {"top": 20, "stop_atr": 0.25}),
    ("A  ORB5 top20 (paper) — lenient entry bar", "A", {"top": 20, "entry_bar": "close"}),
    ("A  ORB5 top20, stop 25% ATR — lenient entry bar", "A", {"top": 20, "stop_atr": 0.25, "entry_bar": "close"}),
    ("A  ORB15 top20", "A", {"top": 20, "or_min": 15}),
    ("A  ORB5 top20 + CVD agrees in OR", "A", {"top": 20, "cvd_or": True}),
    ("A  ORB5 top20, exit on VWAP break", "A", {"top": 20, "exit": "vwap"}),
    ("A  ORB5 top20, ATR trail", "A", {"top": 20, "exit": "atr_trail"}),
    ("B  drive+pullback 38-62%, ride to close", "B", {}),
    ("B  — lenient entry bar", "B", {"entry_bar": "close"}),
    ("B  + CVD holds (<50% given back)", "B", {"cvd_hold": 0.5}),
    ("B  + CVD turning", "B", {"cvd_turn": True}),
    ("B  + WVAD turning", "B", {"wvad_turn": True}),
    ("B  + CVD holds + CVD turning", "B", {"cvd_hold": 0.5, "cvd_turn": True}),
    ("B  exit VWAP break", "B", {"exit": "vwap"}),
    ("B  exit ATR trail 0.5", "B", {"exit": "atr_trail"}),
    ("B  exit 2R target", "B", {"tp_R": 2.0}),
    ("B  zone 23.6-50%", "B", {"zone": (0.236, 0.5)}),
    ("B  zone 50-78.6%", "B", {"zone": (0.5, 0.786)}),
    ("B  drive 0.5 ATR", "B", {"drive_atr": 0.5}),
    ("B  top10 only", "B", {"top": 10}),
    ("C  scalps: TP retest of swing", "C", {"tp": "retest"}),
    ("C  scalps: TP 1R", "C", {"tp_R": 1.0}),
    ("C  scalps: TP 1.5R", "C", {"tp_R": 1.5}),
    ("C  scalps: TP 1R + CVD holds", "C", {"tp_R": 1.0, "cvd_hold": 0.5}),
    ("C  scalps: TP 1R + CVD turning", "C", {"tp_R": 1.0, "cvd_turn": True}),
    ("C  scalps: TP 1R + CVD turning — lenient entry bar", "C", {"tp_R": 1.0, "cvd_turn": True, "entry_bar": "close"}),
]


def stats(tr, n_days):
    if tr.empty: return {"trades": 0}
    R = tr.R; daily = tr.groupby("date").R.sum()
    eq = daily.cumsum(); dd = (eq - eq.cummax()).min()
    wins, losses = R[R > 0].sum(), -R[R < 0].sum()
    return {"trades": int(len(tr)), "per_day": round(len(tr) / n_days, 2), "win%": round((R > 0).mean() * 100, 1),
            "avg_R": round(R.mean(), 3), "avg_R_gross": round(tr.R_gross.mean(), 3), "avg_cost_R": round(tr.cost_R.mean(), 3),
            "total_R": round(R.sum(), 1), "PF": round(wins / losses, 2) if losses else None, "maxDD_R": round(dd, 1),
            "avg_pct": round(tr.pct.mean(), 3), "avg_mins": round(tr.mins.mean(), 0),
            "months_positive": f"{int((tr.groupby(tr.date.str[:7]).R.sum() > 0).sum())}/{tr.date.str[:7].nunique()}",
            "sharpe_daily": round(daily.mean() / daily.std() * np.sqrt(252), 2) if daily.std() > 0 else None,
            "t_stat": round(R.mean() / (R.std() / np.sqrt(len(R))), 2) if R.std() > 0 else None}


def main():
    ap = argparse.ArgumentParser()
    ap.add_argument("--data", default=os.path.join(HERE, "data")); ap.add_argument("--out", default=os.path.join(HERE, "results"))
    ap.add_argument("--extra_bps", type=float, default=2.0); ap.add_argument("--months", nargs="*")
    ap.add_argument("--sel", default=None)
    a = ap.parse_args(); os.makedirs(a.out, exist_ok=True)
    t0 = time.time(); days = load(a.data, a.months, a.sel)
    n_days = len({d.date for d in days})
    print(f"loaded {len(days)} stock-days / {n_days} sessions in {time.time() - t0:.0f}s", flush=True)
    summary, all_tr = [], []
    for name, s, p in VARIANTS:
        tr = []
        for d in days:
            tr += STRATS[s](d, p, a.extra_bps)
        tr = pd.DataFrame([x for x in tr if x])
        st = stats(tr, n_days); st["variant"] = name; st["strategy"] = s
        for xb in (0.0, 5.0):   # cost sensitivity (re-price with different extra bps)
            if len(tr):
                adj = (xb - a.extra_bps) * 2 / 1e4 * tr.px_in / (tr.px_in - tr.stop).abs()
                st[f"avg_R_extra{int(xb)}bps"] = round((tr.R - adj).mean(), 3)
        summary.append(st); print(json.dumps(st), flush=True)
        if len(tr): tr["variant"] = name; all_tr.append(tr)
    S = pd.DataFrame(summary)
    S.to_csv(os.path.join(a.out, "summary.csv"), index=False)
    T = pd.concat(all_tr, ignore_index=True) if all_tr else pd.DataFrame()
    T.to_csv(os.path.join(a.out, "trades.csv.gz"), index=False, compression="gzip")
    print(f"done in {time.time() - t0:.0f}s")


if __name__ == "__main__":
    main()
