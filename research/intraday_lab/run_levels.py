#!/usr/bin/env python3
"""Run level-entry variants (levels.py) on a data window; prints summary + per-level breakdown."""
import argparse, json, os, sys, time
import numpy as np, pandas as pd
HERE = os.path.dirname(os.path.abspath(__file__)); sys.path.insert(0, HERE)
import backtest as B, fixed_rules as F, levels as LV  # noqa

ap = argparse.ArgumentParser(); ap.add_argument("--months", nargs="*"); ap.add_argument("--data", default=os.path.join(HERE, "data"))
ap.add_argument("--sel", default=None); ap.add_argument("--out", default=os.path.join(HERE, "results_levels")); a = ap.parse_args()
os.makedirs(a.out, exist_ok=True)
t0 = time.time(); days = B.load(a.data, a.months, a.sel); nd = len({d.date for d in days}); print(f"{len(days)} stock-days / {nd} sessions", flush=True)
rows, allt = [], []
for name, s, p in LV.VARIANTS:
    tr = []
    for d in days: tr += B.STRATS[s](d, p, 0.0)
    t = pd.DataFrame([x for x in tr if x])
    if t.empty: print(name, "no trades"); continue
    st = F.summarize(t, nd); st["variant"] = name; acc = F.one_at_a_time(t)
    st["acct_total_usd_hold"] = round(acc.usd_hold.sum()); rows.append(st); t["variant"] = name; allt.append(t)
    print(f"{name[:58]:58s} n={st['trades']:5} /d={st['per_day']:4} win={st['win%']:5} loss={st['loss%']:5} 11:30={st['eod%']:5} $={st['avg_usd']:+6.2f} hold$={st['avg_usd_hold']:+6.2f} mo+={st['months_positive']}", flush=True)
pd.DataFrame(rows).to_csv(os.path.join(a.out, "summary.csv"), index=False)
T = pd.concat(allt, ignore_index=True); T.to_csv(os.path.join(a.out, "trades.csv.gz"), index=False, compression="gzip")
T["win"] = T.outcome == "win"
for mode in ("trend", "fade", "retest"):
    t = T[T.variant == {"trend": LV.VARIANTS[0][0], "fade": LV.VARIANTS[6][0], "retest": LV.VARIANTS[11][0]}[mode]]
    g = t.groupby("level").agg(n=("win", "size"), win=("win", "mean"), usd=("usd", "mean"), hold=("usd_hold", "mean"))
    g["win"] *= 100; print(f"\n{mode} by level:\n" + g.sort_values("usd", ascending=False).round(2).to_string())
print(f"done {time.time() - t0:.0f}s")
