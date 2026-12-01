import os, sys, pandas as pd
HERE = os.path.dirname(os.path.abspath(__file__)); sys.path.insert(0, HERE)
import backtest as B, fixed_rules as F, levels as LV
os.environ["CFD"] = "0"
W = {"flat_at": 119, "fixed": True, "mode": "trend", "max_spread": 8}
VAR = [("old (look-ahead re-pick)", "D", {}), ("sequential: order rests up to 20 min", "Dseq", {"rest": "ttl"}),
       ("sequential: re-place every minute", "Dseq", {"rest": "minute"}),
       ("sequential: rests 20 min, CFD costs", "Dseq", {"rest": "ttl", "cfd": 1}), ("sequential: every minute, CFD costs", "Dseq", {"rest": "minute", "cfd": 1})]
for tag, months in [("prior yr", ["2024-12"] + [f"2025-{m:02d}" for m in range(1, 12)]), ("this yr", ["2025-12"] + [f"2026-{m:02d}" for m in range(1, 12)])]:
    days = B.load(os.path.join(HERE, "data"), months)
    for name, s, extra in VAR:
        os.environ["CFD"] = "1" if extra.pop("cfd", 0) else "0"
        tr = []
        for d in days: tr += B.STRATS[s](d, dict(W, **extra), 0.0)
        t = pd.DataFrame(tr); m = t.groupby(t.date.str[:7]).usd_hold.sum(); acc = F.one_at_a_time(t)
        print(f"{tag:8s} {name:40s} n={len(t):5} win={(t.outcome=='win').mean()*100:5.1f} $={t.usd.mean():+5.2f} held$={t.usd_hold.mean():+5.2f} months+={int((m>0).sum())}/12 1-at-a-time ${acc.usd_hold.sum():+,.0f}", flush=True)
