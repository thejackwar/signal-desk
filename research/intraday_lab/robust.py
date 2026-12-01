import os, sys, pandas as pd, numpy as np
HERE = os.path.dirname(os.path.abspath(__file__)); sys.path.insert(0, HERE)
import backtest as B, fixed_rules as F, levels as LV
W = {"flat_at": 119, "fixed": True, "mode": "trend", "max_spread": 8}
VAR = [("P1 base (through $0.005)", {}), ("fill needs 2 bps through", {"through_bps": 2}), ("fill needs 5 bps through", {"through_bps": 5}),
       ("order lives 5 min only", {"ttl": 5}), ("max 1 trade per stock-day", {"max_trades": 1}), ("top 10 in play only", {"top": 10})]
os.environ["CFD"] = "0"
for tag, months in [("prior year", [f"2024-12"] + [f"2025-{m:02d}" for m in range(1, 12)]), ("this year", ["2025-12"] + [f"2026-{m:02d}" for m in range(1, 12)])]:
    days = B.load(os.path.join(HERE, "data"), months); nd = len({d.date for d in days})
    for name, extra in VAR:
        tr = []
        for d in days: tr += LV.strat_D(d, dict(W, **extra), 0.0)
        t = pd.DataFrame(tr); acc = F.one_at_a_time(t); m = t.groupby(t.date.str[:7]).usd_hold.sum()
        print(f"{tag:10s} {name:28s} n={len(t):5} win={(t.outcome=='win').mean()*100:5.1f} $={t.usd.mean():+5.2f} held$={t.usd_hold.mean():+5.2f} months+={int((m>0).sum())}/12 | one-at-a-time: n={len(acc)} ${acc.usd_hold.sum():+,.0f}", flush=True)
        if name.startswith("P1"):
            t["win"] = t.outcome == "win"
            g = t.groupby("level").agg(n=("win", "size"), usd=("usd_hold", "mean")).sort_values("usd")
            print("   by level (held $):", ", ".join(f"{k} {r.usd:+.1f} ({r.n})" for k, r in g.iterrows()))
            print("   long/short:", t.groupby("side").usd_hold.mean().round(2).to_dict(), " avg spread at fill:", round(t.entry_spread_bps.mean(), 1))
