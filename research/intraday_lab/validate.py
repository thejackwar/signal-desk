#!/usr/bin/env python3
"""Run the frozen candidates (PREREGISTERED.md) on a set of months. CFD candidates via env CFD=1 per run."""
import argparse, os, sys, json
import numpy as np, pandas as pd
HERE = os.path.dirname(os.path.abspath(__file__)); sys.path.insert(0, HERE)
import backtest as B, fixed_rules as F, levels as LV  # noqa

W = {"flat_at": 119, "entry_until": 119, "fixed": True}
CANDS = {
    "P1": ("D", dict(W, mode="trend", max_spread=8), None, False),
    "P2": ("D", dict(W, mode="trend", max_spread=8), None, True),
    "P3": ("A", dict(W, top=20, or_min=15), lambda t: t.f_spread_bps <= 5, False),
    "P4": ("B", dict(W, limit=True, cvd_hold=0.5, cvd_turn=True), lambda t: t.f_spread_bps <= 5, False),
    "P5": ("C", dict(W, limit=True, max_trades=6), lambda t: (t.f_spread_bps <= 8) & (t.f_bar_range_pct >= 0.25) & (t.f_cvd5 > 0) & (t.f_mom3 >= 2), False),
    "P6": ("D", dict(W, mode="trend", start=30), None, False),
}

ap = argparse.ArgumentParser(); ap.add_argument("--months", nargs="+", required=True); ap.add_argument("--tag", required=True)
a = ap.parse_args()
days = B.load(os.path.join(HERE, "data"), a.months); nd = len({d.date for d in days})
print(f"{a.tag}: {len(days)} stock-days / {nd} sessions", flush=True)
res = {}
for cid, (s, p, filt, cfd) in CANDS.items():
    os.environ["CFD"] = "1" if cfd else "0"
    tr = []
    for d in days: tr += B.STRATS[s](d, p, 0.0)
    t = pd.DataFrame([x for x in tr if x])
    if filt is not None and len(t): t = t[filt(t)]
    if t.empty: res[cid] = {"trades": 0}; continue
    if "held" not in t: t["held"] = False
    st = F.summarize(t, nd); m = t.groupby(t.date.str[:7]).usd_hold.sum()
    st["months_pos_held"] = f"{int((m > 0).sum())}/{len(m)}"; res[cid] = st
    print(f"{cid}: n={st['trades']} /d={st['per_day']} win={st['win%']} $={st['avg_usd']:+.2f} held$={st['avg_usd_hold']:+.2f} months+ (held)={st['months_pos_held']}", flush=True)
json.dump(res, open(os.path.join(HERE, f"validate_{a.tag}.json"), "w"), default=float)
