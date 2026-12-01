#!/usr/bin/env python3
"""
Reversal tests (sequential, market orders, spread paid) under the +$50 / -$100 rules, 09:30-11:30:

  R  Giacomo's opening flush + CVD turn — engine/flush_turn.py v2 rules, ported 1:1:
     LONG: from the open the price falls >= `drop` to a session low (made at 09:35 or later), CVD's low so far is < 0
     and within 5 minutes of the price low; the low and the CVD low are > 3 minutes old; CVD has come back >= 25% of
     its fall, is higher than 3 minutes ago, and the bar closes above the previous 3 highs -> signal at that close.
     SHORT = mirror. One trade per stock-day (the first setup). Fill = NEXT bar's open + half the spread.
  F  Fade the opening move: at 09:45 / 10:00 go against the move since the open (needs |move| >= `min_move`).
"""
import os, sys, json
import numpy as np, pandas as pd

HERE = os.path.dirname(os.path.abspath(__file__)); sys.path.insert(0, HERE)
import backtest as B, fixed_rules as F  # noqa

NEAR, CONFIRM, BACK = 5, 3, 0.25


def strat_R(day, p, xb):
    if day.rank > p.get("top", 30): return []
    o, h, l, c, cv = day.o, day.h, day.l, day.c, day.cvd
    op = o[0]; drop = p.get("drop", 0.005); until = p.get("entry_until", 30); flat = p.get("flat_at", 119)
    lo_i = hi_i = 0
    for i in range(1, min(until, flat - 1)):
        if l[i - 1] < l[lo_i]: lo_i = i - 1
        if h[i - 1] > h[hi_i]: hi_i = i - 1
        if i < 4: continue
        cmin_i = int(np.argmin(cv[:i])); cmax_i = int(np.argmax(cv[:i]))
        if p.get("max_spread") and day.spread[i] > p["max_spread"]: continue
        side = 0
        L = l[lo_i]
        if (lo_i >= 5 and (op - L) / op >= drop and cv[cmin_i] < 0 and abs(cmin_i - lo_i) <= NEAR
                and i - lo_i > CONFIRM and i - cmin_i > CONFIRM
                and cv[i] - cv[cmin_i] >= BACK * -cv[cmin_i] and cv[i] > cv[i - 3] and c[i] > h[i - 3:i].max()):
            side = 1
        H = h[hi_i]
        if (not side and hi_i >= 5 and (H - op) / op >= drop and cv[cmax_i] > 0 and abs(cmax_i - hi_i) <= NEAR
                and i - hi_i > CONFIRM and i - cmax_i > CONFIRM
                and cv[cmax_i] - cv[i] >= BACK * cv[cmax_i] and cv[i] < cv[i - 3] and c[i] < l[i - 3:i].min()):
            side = -1
        if side:
            if p.get("with_vwap") and (c[i] - day.vwap[i]) * side < 0: continue
            t, _ = F.fixed_manage(day, side, i + 1, o[i + 1], p, xb, "R")
            t["flush_pct"] = round(((op - L) / op if side > 0 else (H - op) / op) * 100, 2)
            return [t]
    return []


def strat_F(day, p, xb):
    if day.rank > p.get("top", 30): return []
    k = p.get("at", 30); mv = day.c[k - 1] / day.o[0] - 1
    if abs(mv) < p.get("min_move", 0.0): return []
    if p.get("max_spread") and day.spread[k] > p["max_spread"]: return []
    side = -1 if mv > 0 else 1
    t, _ = F.fixed_manage(day, side, k, day.o[k], p, xb, "F")
    return [t]


B.STRATS["R"] = strat_R; B.STRATS["F"] = strat_F
W = {"flat_at": 119, "fixed": True}
VARIANTS = [
    ("Flush + CVD turn (your v2 rules), entries to 10:00", "R", dict(W)),
    ("  entries to 10:30 (live scanner window)", "R", dict(W, entry_until=60)),
    ("  entries to 11:15", "R", dict(W, entry_until=105)),
    ("  flush >= 1% from the open", "R", dict(W, drop=0.01, entry_until=60)),
    ("  flush >= 1.5% from the open", "R", dict(W, drop=0.015, entry_until=60)),
    ("  only if back on the trade's side of VWAP", "R", dict(W, entry_until=60, with_vwap=True)),
    ("  spread <= 8 bps at the signal", "R", dict(W, entry_until=60, max_spread=8)),
    ("  top 10 in play only", "R", dict(W, entry_until=60, top=10)),
    ("Fade the move since the open at 09:45", "F", dict(W, at=15)),
    ("Fade the move since the open at 10:00", "F", dict(W, at=30)),
    ("Fade at 10:00, only if the move is >= 1.5%", "F", dict(W, at=30, min_move=0.015)),
    ("Fade at 10:00, move >= 1.5%, spread <= 8 bps", "F", dict(W, at=30, min_move=0.015, max_spread=8)),
    ("Fade at 10:30, move >= 2%", "F", dict(W, at=60, min_move=0.02)),
]

if __name__ == "__main__":
    out = {}
    for tag, months in [("prior year", ["2024-12"] + [f"2025-{m:02d}" for m in range(1, 12)]),
                        ("this year", ["2025-12"] + [f"2026-{m:02d}" for m in range(1, 12)])]:
        os.environ["CFD"] = "0"
        days = B.load(os.path.join(HERE, "data"), months); nd = len({d.date for d in days})
        print(f"\n== {tag}: {len(days)} stock-days / {nd} sessions", flush=True)
        for name, s, p in VARIANTS:
            tr = []
            for d in days: tr += B.STRATS[s](d, p, 0.0)
            t = pd.DataFrame(tr)
            if t.empty: print(f"{name[:50]:50s} no trades"); continue
            m = t.groupby(t.date.str[:7]).usd_hold.sum(); acc = F.one_at_a_time(t)
            n = len(t); sd = t.usd_hold.std(); tst = t.usd_hold.mean() / (sd / np.sqrt(n)) if sd else 0
            row = {"n": n, "per_day": round(n / nd, 1), "win": round((t.outcome == "win").mean() * 100, 1),
                   "usd": round(t.usd.mean(), 2), "held": round(t.usd_hold.mean(), 2), "t": round(tst, 2),
                   "months": f"{int((m > 0).sum())}/{len(m)}", "acct": round(acc.usd_hold.sum()),
                   "nospread_est": round(t.usd_hold.mean() + (t.entry_spread_bps.mean()), 2)}
            out[f"{tag}|{name}"] = row
            print(f"{name[:50]:50s} n={n:5} /d={row['per_day']:4} win={row['win']:5} $={row['usd']:+6.2f} held$={row['held']:+6.2f} t={row['t']:+5.2f} months+={row['months']} 1-at-a-time ${row['acct']:+,}", flush=True)
    json.dump(out, open(os.path.join(HERE, "results_reversal.json"), "w"), indent=1)
