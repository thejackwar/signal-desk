#!/usr/bin/env python3
"""
Entry Lab — first 2 hours only (09:30-11:30 ET), +$50 / -$100 rules on $10k (fixed_rules.py).
1) every entry variant (market and limit-order versions), flat at 11:30
2) what is different about entries that reach +$50: win rate by quintile of each entry feature
3) can a filter learned ONLY from past months pick entries above the 66.7% break-even? (walk-forward by month)
"""
import json, os, sys, time
import numpy as np
import pandas as pd

HERE = os.path.dirname(os.path.abspath(__file__)); sys.path.insert(0, HERE)
import backtest as B, fixed_rules as F  # noqa: E402

FLAT = 119            # last bar 11:29 -> closed at 11:30
W = {"flat_at": FLAT, "entry_until": FLAT, "fixed": True}
VARIANTS = [(n, s, dict(p, **W)) for n, s, p in F.VARIANTS] + [
    ("LIMIT: follow 15-min move (join bid/ask)", "A0", dict(W, or_min=15, limit=True)),
    ("LIMIT: drive → pullback 38-62%", "B", dict(W, limit=True)),
    ("LIMIT: drive → pullback + CVD holds + turning", "B", dict(W, limit=True, cvd_hold=0.5, cvd_turn=True)),
    ("LIMIT: every pullback (scalps)", "C", dict(W, limit=True, max_trades=6)),
    ("LIMIT: every pullback + CVD turning", "C", dict(W, limit=True, max_trades=6, cvd_turn=True)),
    ("Drive → pullback, only after 10:00", "B", dict(W, drive_from=30)),
]


def auc(x, y):
    from scipy.stats import rankdata
    ok = np.isfinite(x); x, y = x[ok], y[ok]; n1 = y.sum(); n0 = len(y) - n1
    if n1 == 0 or n0 == 0: return np.nan
    r = rankdata(x); return float((r[y].sum() - n1 * (n1 + 1) / 2) / (n1 * n0))


def walk_forward(T, feats):
    from sklearn.ensemble import HistGradientBoostingClassifier
    T = T.sort_values("date").copy(); T["month"] = T.date.str[:7]
    months = sorted(T.month.unique()); out = []
    for m in months[3:]:
        tr, te = T[T.month < m], T[T.month == m]
        clf = HistGradientBoostingClassifier(max_depth=3, max_iter=200, learning_rate=0.05, l2_regularization=1.0,
                                             min_samples_leaf=80, random_state=0)
        clf.fit(tr[feats], tr.win)
        te = te.assign(p=clf.predict_proba(te[feats])[:, 1])
        thr = {q: np.quantile(clf.predict_proba(tr[feats])[:, 1], q) for q in (0.5, 0.8, 0.9, 0.95)}  # thresholds from TRAIN only
        for q, th in thr.items():
            s = te[te.p >= th]
            out.append({"month": m, "top": f"top {int(round((1 - q) * 100))}%", "n": len(s),
                        "win": s.win.mean() * 100 if len(s) else np.nan, "usd": s.usd.mean() if len(s) else np.nan,
                        "usd_hold": s.usd_hold.mean() if len(s) else np.nan})
        out.append({"month": m, "top": "all", "n": len(te), "win": te.win.mean() * 100, "usd": te.usd.mean(), "usd_hold": te.usd_hold.mean()})
    R = pd.DataFrame(out)
    agg = R.groupby("top").apply(lambda g: pd.Series({"n": g.n.sum(), "win": np.average(g.win.fillna(0), weights=g.n) if g.n.sum() else np.nan,
                                                      "usd": np.average(g.usd.fillna(0), weights=g.n) if g.n.sum() else np.nan,
                                                      "usd_hold": np.average(g.usd_hold.fillna(0), weights=g.n) if g.n.sum() else np.nan,
                                                      "months_pos": int((g.usd > 0).sum()), "months": len(g)}), include_groups=False)
    return R, agg


def main():
    out = os.path.join(HERE, "results_entry"); os.makedirs(out, exist_ok=True)
    t0 = time.time(); days = B.load(os.path.join(HERE, "data")); n_days = len({d.date for d in days})
    print(f"loaded {len(days)} stock-days", flush=True)
    rows, allt = [], []
    for name, s, p in VARIANTS:
        tr = []
        for d in days: tr += B.STRATS[s](d, p, 0.0)
        t = pd.DataFrame([x for x in tr if x])
        if t.empty: continue
        if "held" not in t: t["held"] = False
        st = F.summarize(t, n_days); st["variant"] = name
        acc = F.one_at_a_time(t); st["acct_total_usd"] = round(acc.usd.sum()); st["acct_total_usd_hold"] = round(acc.usd_hold.sum())
        rows.append(st); t["variant"] = name; allt.append(t)
        print(f"{name[:46]:46s} n={st['trades']:5} win={st['win%']:5} loss={st['loss%']:5} 11:30={st['eod%']:5} $={st['avg_usd']:+6.2f} hold$={st['avg_usd_hold']:+6.2f} sp={st['avg_entry_spread_bps']} mo+={st['months_positive']}", flush=True)
    S = pd.DataFrame(rows); S.to_csv(os.path.join(out, "summary.csv"), index=False)
    T = pd.concat(allt, ignore_index=True); T.to_csv(os.path.join(out, "trades.csv.gz"), index=False, compression="gzip")

    # pooled unique entries (market-order versions only) for the feature study
    P = T[~T.variant.str.startswith("LIMIT")].drop_duplicates(["date", "sym", "t_in", "side"]).copy()
    P["win"] = P.outcome == "win"
    feats = [c for c in P.columns if c.startswith("f_")]
    fs = []
    for f in feats:
        x = P[f].astype(float).values; a = auc(x, P.win.values)
        q = pd.qcut(P[f], 5, duplicates="drop")
        g = P.groupby(q, observed=True).agg(win=("win", "mean"), usd=("usd", "mean"), n=("win", "size"))
        fs.append({"feature": f, "auc": a, "buckets": [{"b": f"{iv.left:.3g}…{iv.right:.3g}", "win": round(r.win * 100, 1),
                   "usd": round(r.usd, 2), "n": int(r.n)} for iv, r in g.iterrows()]})
    fs.sort(key=lambda r: -abs((r["auc"] if r["auc"] == r["auc"] else .5) - .5))
    print(f"\npooled unique entries: {len(P)}  win {P.win.mean()*100:.1f}%  $ {P.usd.mean():+.2f}")
    for r in fs[:12]:
        print(f"  {r['feature']:20s} AUC {r['auc']:.3f}  " + "  ".join(f"{b['b']}:{b['win']}%" for b in r["buckets"]))
    R, agg = walk_forward(P.dropna(subset=feats), feats)
    print("\nwalk-forward entry filter (trained only on earlier months):"); print(agg.round(2).to_string())
    json.dump({"summary": S.replace({np.nan: None}).to_dict("records"), "features": fs,
               "wf": agg.reset_index().replace({np.nan: None}).to_dict("records"), "wf_month": R.replace({np.nan: None}).to_dict("records"),
               "pooled": {"n": int(len(P)), "win": float(P.win.mean() * 100), "usd": float(P.usd.mean())}},
              open(os.path.join(out, "report_data.json"), "w"), default=float)
    print(f"done in {time.time() - t0:.0f}s")


if __name__ == "__main__":
    main()
