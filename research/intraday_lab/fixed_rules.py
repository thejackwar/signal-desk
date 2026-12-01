#!/usr/bin/env python3
"""
Fixed-dollar rules (Giacomo's account): $2,000 at 5x leverage -> $10,000 position.
  WIN  = the open P&L reaches +$50 at any time      LOSS = it reaches -$100 first
P&L is what the broker shows: buy at the ask / sell at the bid (half the NBBO spread each side + extra bps),
marked to the bid (long) or ask (short) every minute. If +$50 and -$100 fall in the same 1-min bar -> LOSS.
Not decided by 15:59 -> closed at the close ("EOD"), counted by its actual $.

"Hold if promising" (his discretionary rule, approximated): at the bar where +$50 is reached, if at least 2 of the
last 3 candles moved his way AND a price level lies ahead (developing value area high/low, POC, previous-day
high/low, pre-market high/low, high/low of day, VWAP ±1σ/±2σ, Fibonacci 1.272/1.618 extensions of the day's leg),
keep the trade: stop moves to lock +$25, exit at the nearest level ahead, after two candles closing against him,
or at the close. Otherwise take +$50.
"""
import argparse, json, os, sys, time
import numpy as np
import pandas as pd

HERE = os.path.dirname(os.path.abspath(__file__))
sys.path.insert(0, HERE)
import backtest as B  # noqa: E402

NOTIONAL, WIN_USD, LOSS_USD, LOCK_USD = 10_000.0, 50.0, 100.0, 25.0


def _vwap_sd(day, j):
    tp = (day.h[:j + 1] + day.l[:j + 1] + day.c[:j + 1]) / 3; v = day.v[:j + 1]
    if v.sum() <= 0: return 0.0
    return float(np.sqrt(np.sum(v * (tp - day.vwap[j]) ** 2) / v.sum()))


def _value_area(day, j, bins=40):
    lo, hi = day.l[:j + 1].min(), day.h[:j + 1].max()
    if hi <= lo: return None
    tp = (day.h[:j + 1] + day.l[:j + 1] + day.c[:j + 1]) / 3
    hist, edges = np.histogram(tp, bins=bins, range=(lo, hi), weights=day.v[:j + 1])
    if hist.sum() <= 0: return None
    poc = int(np.argmax(hist)); a = b = poc; tot = hist[poc]
    while tot < 0.7 * hist.sum() and (a > 0 or b < bins - 1):
        up = hist[b + 1] if b < bins - 1 else -1; dn = hist[a - 1] if a > 0 else -1
        if up >= dn: b += 1; tot += hist[b]
        else: a -= 1; tot += hist[a]
    mid = (edges[:-1] + edges[1:]) / 2
    return mid[poc], edges[a], edges[b + 1]


def levels_ahead(day, side, j, price):
    sd = _vwap_sd(day, j); vw = day.vwap[j]
    lv = [vw + sd, vw + 2 * sd, vw - sd, vw - 2 * sd, day.pm_high, day.pm_low, day.prev_high, day.prev_low,
          day.h[:j].max() if j > 0 else np.nan, day.l[:j].min() if j > 0 else np.nan]
    va = _value_area(day, j)
    if va: lv += list(va)
    lo, hi = day.l[:j + 1].min(), day.h[:j + 1].max(); leg = hi - lo
    if side > 0: lv += [lo + 1.272 * leg, lo + 1.618 * leg]
    else: lv += [hi - 1.272 * leg, hi - 1.618 * leg]
    lv = np.array([x for x in lv if x == x])
    ahead = lv[(lv - price) * side > price * 0.0015]      # at least 0.15% further in his direction
    if not len(ahead): return None
    return float(ahead[np.argmin(np.abs(ahead - price))])


def fixed_manage(day, side, i, px_in, p, extra_bps, tag):
    """Returns (trade_dict, exit_index) using the +$50 / -$100 rules."""
    nospread = os.getenv("NOSPREAD") == "1"
    half = lambda j: ((0 if nospread else day.spread[j] / 2) + extra_bps) / 1e4
    maker = tag == "L" and os.getenv("CFD") != "1"      # limit at the exchange bid/ask: no spread on entry
                                                         # (CFD=1: broker fills your limit at ITS ask -> you still pay the spread)
    fill = px_in if maker else px_in * (1 + side * half(i))
    sh = NOTIONAL / fill
    o, h, l, c = day.o, day.h, day.l, day.c
    stop_entry = tag in ("A", "L")                       # filled inside bar i (stop or limit order): path unknown
    flat = min(p.get("flat_at", 389), 389)
    # price (mid) levels that produce +50 / -100 on the broker's mark
    def tgt(j): return (fill + side * WIN_USD / sh) / (1 - side * half(j))
    def stp(j): return (fill - side * LOSS_USD / sh) / (1 - side * half(j))
    def pnl(px, j): return (px * (1 - side * half(j)) - fill) * side * sh
    rec = {"date": day.date, "sym": day.sym, "rank": day.rank, "side": "long" if side > 0 else "short", "t_in": day.t[i], "why": "",
           "px_in": round(px_in, 4), "fill": round(fill, 4), "tag": tag, "entry_spread_bps": round(float(day.spread[i]), 2)}
    rec.update(entry_features(day, side, i))
    for j in range(i, flat + 1):
        T, S = tgt(j), stp(j)
        if j == i and stop_entry:          # can't order the path inside the entry minute: judge by its close
            hit_w = (c[j] - T) * side >= 0; hit_l = (c[j] - S) * side <= 0
        else:
            hit_w = (h[j] >= T) if side > 0 else (l[j] <= T)
            hit_l = (l[j] <= S) if side > 0 else (h[j] >= S)
        if hit_l:
            rec.update(why="stop", outcome="loss", usd=-LOSS_USD, usd_hold=-LOSS_USD, t_out=day.t[j], mins=j - i, both_same_bar=bool(hit_w))
            return rec, j
        if hit_w:
            rec.update(why="target", outcome="win", usd=WIN_USD, t_out=day.t[j], mins=j - i, both_same_bar=False)
            rec.update(_hold(day, side, j, fill, sh, half, pnl, flat))
            return rec, j
    u = pnl(c[flat], flat)
    rec.update(why="close", outcome="eod", usd=u, usd_hold=u, t_out=day.t[flat], mins=flat - i, both_same_bar=False)
    return rec, flat


def _hold(day, side, j, fill, sh, half, pnl, flat=389):
    c = day.c
    if j < 2 or j >= flat - 1: return {"usd_hold": WIN_USD, "held": False}
    moved = sum(1 for k in (j - 2, j - 1, j) if (c[k] - day.o[k]) * side > 0)
    lvl = levels_ahead(day, side, j, c[j])
    if moved < 2 or lvl is None or pnl(c[j], j) < LOCK_USD:
        return {"usd_hold": WIN_USD, "held": False}
    lock = (fill + side * LOCK_USD / sh)
    against = 0
    for k in range(j + 1, flat + 1):
        lk = lock / (1 - side * half(k))
        if (day.l[k] <= lk) if side > 0 else (day.h[k] >= lk):
            return {"usd_hold": LOCK_USD, "held": True, "hold_exit": "lock", "level": round(lvl, 4)}
        if (day.h[k] >= lvl) if side > 0 else (day.l[k] <= lvl):
            return {"usd_hold": round(pnl(lvl, k), 2), "held": True, "hold_exit": "level", "level": round(lvl, 4)}
        against = against + 1 if (c[k] - day.o[k]) * side < 0 else 0
        if against >= 2 and k + 1 <= flat:
            return {"usd_hold": round(max(pnl(day.o[k + 1], k + 1), -LOSS_USD), 2), "held": True, "hold_exit": "candles", "level": round(lvl, 4)}
    return {"usd_hold": round(pnl(c[flat], flat), 2), "held": True, "hold_exit": "close", "level": round(lvl, 4)}


def entry_features(day, side, i):
    """Everything known at the moment of entry (bars before i only)."""
    k = max(i - 1, 0); c, o, h, l, v = day.c, day.o, day.h, day.l, day.v
    a = lambda n: max(k - n, 0)
    px = c[k]; atr = day.atr; lo, hi = l[:k + 1].min(), h[:k + 1].max()
    vol5 = v[a(5):k + 1].sum() + 1; vol15 = v[a(15):k + 1].sum() + 1
    lv_up = levels_ahead(day, side, k, px); lv_dn = levels_ahead(day, -side, k, px)
    spy = day.spy_c
    f = {"f_minute": i, "f_spread_bps": float(day.spread[i]), "f_atr_pct": atr / px * 100,
         "f_target_in_atr": 0.5 / (atr / px * 100),
         "f_vwap_dist_atr": (px - day.vwap[k]) * side / atr,
         "f_cvd5": (day.cvd[k] - day.cvd[a(5)]) * side / vol5, "f_cvd15": (day.cvd[k] - day.cvd[a(15)]) * side / vol15,
         "f_cvd_day": day.cvd[k] * side / (v[:k + 1].sum() + 1),
         "f_wvad5": (day.wvad[k] - day.wvad[a(5)]) * side / vol5,
         "f_mom3": sum(1 for q in range(a(2), k + 1) if (c[q] - o[q]) * side > 0),
         "f_ret5_pct": (px / c[a(5)] - 1) * 100 * side, "f_ret_open_pct": (px / o[0] - 1) * 100 * side,
         "f_range_loc": ((px - lo) / (hi - lo) if hi > lo else 0.5) if side > 0 else ((hi - px) / (hi - lo) if hi > lo else 0.5),
         "f_range_used_atr": (hi - lo) / atr,
         "f_room_ahead_pct": abs(lv_up - px) / px * 100 if lv_up else 3.0,
         "f_room_behind_pct": abs(lv_dn - px) / px * 100 if lv_dn else 3.0,
         "f_bar_range_pct": float(np.mean(h[a(4):k + 1] - l[a(4):k + 1]) / px * 100),
         "f_vol_accel": float(v[a(4):k + 1].mean() / (v[:k + 1].mean() + 1)),
         "f_gap_pct": (o[0] / day.prev_close - 1) * 100 * side if day.prev_close else 0.0,
         "f_rank": day.rank}
    if spy is not None and np.isfinite(spy[k]) and np.isfinite(spy[0]):
        f["f_spy_ret5"] = (spy[k] / spy[a(5)] - 1) * 100 * side
        f["f_spy_open"] = (spy[k] / spy[0] - 1) * 100 * side
        f["f_rs_open"] = f["f_ret_open_pct"] - f["f_spy_open"]
    return f


VARIANTS = [
    ("Follow the first 15-min move (enter 09:45)", "A0", {"or_min": 15}),
    ("Follow the first 5-min move (enter 09:35)", "A0", {"or_min": 5}),
    ("Fade the first 15-min move (reference)", "A0", {"or_min": 15, "fade": True}),
    ("ORB 5-min breakout, top 20 in play", "A", {"top": 20}),
    ("ORB 5-min breakout, top 10 in play", "A", {"top": 10}),
    ("ORB 15-min breakout, top 20", "A", {"top": 20, "or_min": 15}),
    ("ORB 5-min + CVD agrees in the range", "A", {"top": 20, "cvd_or": True}),
    ("Drive → first pullback 38-62% (your ride)", "B", {}),
    ("  + CVD holds (sellers not aggressive)", "B", {"cvd_hold": 0.5}),
    ("  + CVD turning", "B", {"cvd_turn": True}),
    ("  + WVAD turning", "B", {"wvad_turn": True}),
    ("  + CVD holds + CVD turning", "B", {"cvd_hold": 0.5, "cvd_turn": True}),
    ("  pullback zone 23.6-50%", "B", {"zone": (0.236, 0.5)}),
    ("  pullback zone 50-78.6%", "B", {"zone": (0.5, 0.786)}),
    ("  stronger drive (0.5 ATR)", "B", {"drive_atr": 0.5}),
    ("Every pullback, re-enter (your scalps)", "C", {"max_trades": 6}),
    ("  + CVD turning", "C", {"max_trades": 6, "cvd_turn": True}),
    ("  + CVD holds + turning", "C", {"max_trades": 6, "cvd_turn": True, "cvd_hold": 0.5}),
]


def summarize(t, n_days):
    if t.empty: return {"trades": 0}
    w, lo, e = (t.outcome == "win"), (t.outcome == "loss"), (t.outcome == "eod")
    decided = w.sum() + lo.sum()
    return {"trades": int(len(t)), "per_day": round(len(t) / n_days, 1),
            "win%": round(w.mean() * 100, 1), "loss%": round(lo.mean() * 100, 1), "eod%": round(e.mean() * 100, 1),
            "win%_decided": round(w.sum() / decided * 100, 1) if decided else None,
            "avg_usd": round(t.usd.mean(), 2), "total_usd": round(t.usd.sum(), 0),
            "avg_usd_hold": round(t.usd_hold.mean(), 2), "total_usd_hold": round(t.usd_hold.sum(), 0),
            "held%_of_wins": round(t.loc[w, "held"].fillna(False).astype(bool).mean() * 100, 1) if w.any() else None,
            "avg_held_usd": round(t.loc[w & t.held.fillna(False).astype(bool), "usd_hold"].mean(), 1) if w.any() else None,
            "median_mins": int(t.mins.median()), "same_bar_both": int(t.both_same_bar.sum()),
            "months_positive": f"{int((t.groupby(t.date.str[:7]).usd.sum() > 0).sum())}/{t.date.str[:7].nunique()}",
            "avg_entry_spread_bps": round(t.entry_spread_bps.mean(), 1)}


def one_at_a_time(t):
    """Realistic account: one $10k position at a time, signals taken in time order, others skipped."""
    t = t.sort_values(["date", "t_in", "rank"]); out = []; busy = {}
    for d, g in t.groupby("date"):
        free = "00:00"
        for _, r in g.iterrows():
            if r.t_in >= free:
                out.append(r); free = r.t_out if r.t_out > r.t_in else r.t_in
    return pd.DataFrame(out)


def main():
    ap = argparse.ArgumentParser(); ap.add_argument("--extra_bps", type=float, default=0.0)
    ap.add_argument("--out", default=os.path.join(HERE, "results_fixed")); ap.add_argument("--sel", default=None)
    ap.add_argument("--data", default=os.path.join(HERE, "data"))
    a = ap.parse_args(); os.makedirs(a.out, exist_ok=True)
    t0 = time.time(); days = B.load(a.data, None, a.sel); n_days = len({d.date for d in days})
    print(f"loaded {len(days)} stock-days / {n_days} sessions", flush=True)
    rows, allt = [], []
    for name, s, p in VARIANTS:
        p = dict(p, fixed=True); tr = []
        for d in days: tr += B.STRATS[s](d, p, a.extra_bps)
        t = pd.DataFrame([x for x in tr if x])
        if "held" not in t: t["held"] = False
        st = summarize(t, n_days); st["variant"] = name
        acc = one_at_a_time(t) if len(t) else t
        st["acct_trades"] = int(len(acc)); st["acct_win%"] = round((acc.outcome == "win").mean() * 100, 1) if len(acc) else None
        st["acct_total_usd"] = round(acc.usd.sum(), 0) if len(acc) else 0
        st["acct_total_usd_hold"] = round(acc.usd_hold.sum(), 0) if len(acc) else 0
        rows.append(st); print(json.dumps(st), flush=True)
        t["variant"] = name; allt.append(t)
    pd.DataFrame(rows).to_csv(os.path.join(a.out, "summary.csv"), index=False)
    pd.concat(allt, ignore_index=True).to_csv(os.path.join(a.out, "trades.csv.gz"), index=False, compression="gzip")
    print(f"done in {time.time() - t0:.0f}s")


if __name__ == "__main__":
    main()
