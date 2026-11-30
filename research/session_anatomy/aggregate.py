#!/usr/bin/env python3
"""
Trend-Day Study — pools many Session Anatomy runs and asks:
  1. What do trend days (|Trend Day Score| >= THRESH) have in common?
  2. Which of those traits are already visible at 10:00 / 10:30 ET?
  3. Does a simple scanner score built from them pick trend days out-of-sample
     (leave-one-day-out: every day is scored with rules learned only on the other days)?

Usage: python aggregate.py --days out_days --out study
"""
import argparse, glob, json, os
import numpy as np
import pandas as pd
from scipy.stats import rankdata

THRESH = 65   # ≈ top 10% of stock-days by |Trend Day Score|
BENCH = {"SPY", "QQQ"}


def auc(score, y):
    s = pd.Series(score, dtype=float); y = pd.Series(y).astype(bool)
    ok = s.notna(); s, y = s[ok], y[ok]
    n1, n0 = int(y.sum()), int((~y).sum())
    if n1 == 0 or n0 == 0: return np.nan
    r = rankdata(s.values)
    return float((r[y.values].sum() - n1 * (n1 + 1) / 2) / (n1 * n0))


def load(days_dir):
    rows = []
    for f in sorted(glob.glob(os.path.join(days_dir, "**", "metrics_*.csv"), recursive=True)):
        d = os.path.basename(f)[8:18]
        m = pd.read_csv(f, index_col=0); m["date"] = d; m["ticker"] = m.index
        rows.append(m)
    df = pd.concat(rows, ignore_index=True).sort_values(["ticker", "date"])
    return df


def add_relative(df):
    """Volume ratios vs the same stock's own prior sessions (RTH-only, consistent with the 1-min data)."""
    g = df.groupby("ticker")
    for col, out in [("volume", "rvol_rth"), ("vol30", "rvol30"), ("vol60", "rvol60"), ("vol15", "rvol15"), ("pm_volume", "pm_rvol")]:
        prior = g[col].transform(lambda x: x.shift(1).rolling(20, min_periods=3).mean())
        df[out] = df[col] / prior
    return df


def features(df, k):
    sgn = np.sign(df[f"r{k}"]).replace(0, 1)
    F = pd.DataFrame(index=df.index)
    F["|gap %|"] = df.gap_pct.abs()
    F["|pre-market %|"] = df.pm_change_pct.abs()
    F["pre-market RVOL"] = df.pm_rvol
    F[f"RVOL first {k}m"] = df[f"rvol{k}"]
    F[f"|move first {k}m %|"] = df[f"r{k}"].abs()
    F[f"move in ATRs ({k}m)"] = (df[f"r{k}"].abs() / 100 * df.open) / df.atr
    F[f"efficiency {k}m"] = df[f"eff{k}"]
    F[f"VWAP crosses {k}m"] = df[f"vwapx{k}"]
    F[f"% time one side of VWAP {k}m"] = (df[f"above{k}"] - 50).abs() + 50
    F[f"|distance from VWAP| ATR {k}m"] = df[f"dvwap{k}"].abs()
    F[f"|CVD % vol| {k}m"] = df[f"cvd{k}"].abs()
    F[f"CVD agrees with move {k}m"] = sgn * df[f"cvd{k}"]
    F[f"CVD-price corr {k}m"] = df[f"cvdcorr{k}"]
    F[f"range / ATR {k}m"] = df[f"rng{k}"]
    F[f"close at extreme of range {k}m"] = (df[f"loc{k}"] - 0.5).abs()
    F[f"|rel. strength vs SPY| {k}m"] = df[f"rs{k}"].abs()
    F[f"open was the HOD/LOD so far {k}m"] = df[f"hodlod_open{k}"]
    F[f"move with the gap {k}m"] = sgn * np.sign(df.gap_pct)
    F["beta to SPY"] = df.beta_spy
    return F


def scanner_oos(df, F, y, k, topn=5, nfeat=6):
    """Leave-one-day-out: learn which features/direction on the other days, rank the held-out day."""
    res, picks = [], []
    for d in sorted(df.date.unique()):
        tr, te = df.date != d, df.date == d
        aucs = {c: auc(F.loc[tr, c], y[tr]) for c in F}
        best = sorted([c for c in aucs if not np.isnan(aucs[c])], key=lambda c: -abs(aucs[c] - 0.5))[:nfeat]
        mu, sd = F.loc[tr, best].mean(), F.loc[tr, best].std().replace(0, 1)
        z = ((F.loc[te, best] - mu) / sd).clip(-3, 3).fillna(0)
        score = sum(z[c] * np.sign(aucs[c] - 0.5) for c in best) / len(best)
        sub = df.loc[te].assign(score=score.values)
        sub = sub[sub[f"r{k}"].notna()]
        top = sub.nlargest(topn, "score")
        sgn = np.sign(top[f"r{k}"]).replace(0, 1)
        res.append({"date": d, "base_rate": float(y[te].mean() * 100), "hit_rate": float(y[top.index].mean() * 100),
                    "picks": ", ".join(top.ticker), "trend_days": ", ".join(df.loc[te & y, "ticker"]),
                    "pick_ret_with_move": float((sgn * top[f"after{k}"]).mean()),
                    "all_ret_with_move": float((np.sign(sub[f"r{k}"]).replace(0, 1) * sub[f"after{k}"]).mean()),
                    "features": best})
        for _, r in top.iterrows():
            picks.append({"date": d, "ticker": r.ticker, "score": round(float(r.score), 2), "tds": r.trend_day_score,
                          "dir_at_check": "long" if r[f"r{k}"] >= 0 else "short",
                          "ret_rest_of_day_with_move": round(float(np.sign(r[f"r{k}"] or 1) * r[f"after{k}"]), 2)})
    return pd.DataFrame(res), pd.DataFrame(picks)


def main():
    ap = argparse.ArgumentParser()
    ap.add_argument("--days", default="out_days"); ap.add_argument("--out", default="study")
    ap.add_argument("--thresh", type=float, default=THRESH)
    a = ap.parse_args(); os.makedirs(a.out, exist_ok=True)
    df = add_relative(load(a.days))
    spy = df[df.ticker == "SPY"].set_index("date")
    st = df[~df.ticker.isin(BENCH)].copy().reset_index(drop=True)
    st["trend"] = st.trend_day_score.abs() >= a.thresh
    y = st.trend
    out = {"thresh": a.thresh, "n_days": int(st.date.nunique()), "n_stock_days": int(len(st)),
           "n_trend": int(y.sum()), "dates": sorted(st.date.unique().tolist())}

    # 1) whole-day traits (descriptive)
    whole = ["rvol_rth", "pct_time_above_vwap", "vwap_crosses", "efficiency", "trend_r2", "range_vs_atr", "close_location",
             "cvd_pct_of_volume", "cvd_tick_pct_of_volume", "cvd_price_corr", "wvad_pct_of_volume", "gap_pct", "pm_change_pct",
             "hod_min", "lod_min", "big_prints_net_usd_m", "beta_spy", "corr_spy"]
    desc = []
    for c in whole:
        if c not in st: continue
        v = pd.to_numeric(st[c], errors="coerce")
        up, dn, rest = v[st.trend_day_score >= a.thresh], v[st.trend_day_score <= -a.thresh], v[~y]
        desc.append({"metric": c, "trend_up_median": up.median(), "trend_down_median": dn.median(), "other_median": rest.median()})
    out["whole_day"] = pd.DataFrame(desc).round(3).to_dict("records")

    # CVD bias check (quote vs tick)
    out["cvd_bias"] = {"quote_median_pct": float(pd.to_numeric(st.cvd_pct_of_volume).median()),
                       "quote_share_negative": float((pd.to_numeric(st.cvd_pct_of_volume) < 0).mean() * 100),
                       "tick_median_pct": float(pd.to_numeric(st.cvd_tick_pct_of_volume).median()),
                       "tick_share_negative": float((pd.to_numeric(st.cvd_tick_pct_of_volume) < 0).mean() * 100),
                       "quote_vs_return_corr": float(st.cvd_pct_of_volume.corr(st.open_to_close_pct)),
                       "tick_vs_return_corr": float(st.cvd_tick_pct_of_volume.corr(st.open_to_close_pct))}

    # 2) early features: AUC for "will be a trend day"
    early = {}
    for k in (30, 60):
        F = features(st, k)
        rows = []
        for c in F:
            au = auc(F[c], y)
            rows.append({"feature": c, "auc": au, "trend_median": float(F.loc[y, c].median()),
                         "other_median": float(F.loc[~y, c].median())})
        early[k] = sorted(rows, key=lambda r: -abs((r["auc"] if r["auc"] == r["auc"] else 0.5) - 0.5))
        # direction: on trend days, how often does the final direction match signals at check time?
        T = st[y]; fin = np.sign(T.trend_day_score)
        dirs = {f"move first {k}m": np.sign(T[f"r{k}"]), "gap": np.sign(T.gap_pct), "pre-market": np.sign(T.pm_change_pct),
                f"side of VWAP at {k}m": np.sign(T[f"dvwap{k}"]), f"CVD first {k}m": np.sign(T[f"cvd{k}"]),
                f"rel. strength vs SPY {k}m": np.sign(T[f"rs{k}"])}
        out[f"direction_{k}"] = {n: float((s == fin).mean() * 100) for n, s in dirs.items()}
        bt, picks = scanner_oos(st, F, y, k)
        out[f"scanner_{k}"] = {"by_day": bt.round(3).to_dict("records"),
                               "mean_hit_rate": float(bt.hit_rate.mean()), "mean_base_rate": float(bt.base_rate.mean()),
                               "mean_pick_ret_with_move": float(bt.pick_ret_with_move.mean()),
                               "mean_all_ret_with_move": float(bt.all_ret_with_move.mean()),
                               "picks": picks.to_dict("records"),
                               "feature_freq": pd.Series([f for fs in bt.features for f in fs]).value_counts().to_dict()}
    out["early"] = {str(k): v for k, v in early.items()}

    # 2b) stability: does each early trait keep its edge month by month?
    st["month"] = st.date.str[:7]
    stab = {}
    for k in (30, 60):
        F = features(st, k)
        top = [r["feature"] for r in early[k][:6]]
        stab[str(k)] = {c: {mo: auc(F.loc[st.month == mo, c], y[st.month == mo]) for mo in sorted(st.month.unique())} for c in top}
        sc = pd.DataFrame(out[f"scanner_{k}"]["by_day"]); sc["month"] = sc.date.str[:7]
        out[f"scanner_{k}"]["by_month"] = sc.groupby("month")[["hit_rate", "base_rate", "pick_ret_with_move"]].mean().round(2).reset_index().to_dict("records")
    out["stability"] = stab

    # 2c) lift tables: trend-day rate by bucket of the strongest early traits (for scanner thresholds)
    lift = {}
    for col, lab in [("rvol30", "RVOL first 30m"), ("rvol60", "RVOL first 60m"), ("rng30", "range/ATR first 30m"),
                     ("rng60", "range/ATR first 60m"), ("pm_rvol", "pre-market RVOL")]:
        v = pd.to_numeric(st[col], errors="coerce")
        ok = v.notna()
        if ok.sum() < 50: continue
        q = pd.qcut(v[ok], 10, duplicates="drop")
        g = pd.DataFrame({"b": q, "y": y[ok], "after": st.loc[ok, "after30" if "30" in col or col == "pm_rvol" else "after60"].abs()}).groupby("b", observed=True)
        lift[lab] = [{"bucket": f"{iv.left:.2f}–{iv.right:.2f}", "n": int(n), "trend_rate": round(float(r) * 100, 1),
                      "avg_abs_rest_of_day": round(float(a), 2)}
                     for (iv, n), r, a in zip(g.size().items(), g.y.mean(), g.after.mean())]
    # 2-D: RVOL30 x range/ATR30 terciles
    a3 = pd.qcut(pd.to_numeric(st.rvol30, errors="coerce"), 3, labels=["low", "mid", "high"])
    b3 = pd.qcut(pd.to_numeric(st.rng30, errors="coerce"), 3, labels=["low", "mid", "high"])
    tab = pd.crosstab(a3, b3, values=y.astype(float), aggfunc="mean").mul(100).round(1)
    cnt = pd.crosstab(a3, b3)
    out["lift"] = lift
    out["grid_rvol30_x_range30"] = {"rows": tab.index.astype(str).tolist(), "cols": tab.columns.astype(str).tolist(),
                                    "rate": tab.values.tolist(), "n": cnt.values.tolist(), "base": round(float(y.mean() * 100), 1)}

    # 3) per-day context
    days = []
    for d, g in st.groupby("date"):
        s = spy.loc[d] if d in spy.index else None
        days.append({"date": d, "spy_o2c": float(s.open_to_close_pct) if s is not None else None,
                     "spy_tds": float(s.trend_day_score) if s is not None else None, "spy_shape": s["shape"] if s is not None else "",
                     "n_trend_up": int((g.trend_day_score >= a.thresh).sum()), "n_trend_down": int((g.trend_day_score <= -a.thresh).sum()),
                     "trend_names": ", ".join(f"{t}{'+' if v > 0 else '−'}" for t, v in zip(g.ticker, g.trend_day_score) if abs(v) >= a.thresh)})
    dd = pd.DataFrame(days)
    out["days"] = dd.to_dict("records")
    out["spy_tds_vs_n_trend_corr"] = float(dd.spy_tds.abs().corr(dd.n_trend_up + dd.n_trend_down)) if len(dd) > 3 else None
    # every trend day with its 10:00 picture
    cols = ["date", "ticker", "trend_day_score", "open_to_close_pct", "gap_pct", "pm_change_pct", "pm_rvol", "rvol30", "r30",
            "vwapx30", "above30", "dvwap30", "cvd30", "rs30", "after30", "shape"]
    out["trend_list"] = st.loc[y, [c for c in cols if c in st]].sort_values(["date", "trend_day_score"]).round(3).to_dict("records")
    # per-ticker propensity
    out["ticker_propensity"] = st.groupby("ticker").trend.mean().mul(100).round(0).sort_values(ascending=False).head(20).to_dict()

    st.to_csv(os.path.join(a.out, "all_stock_days.csv"), index=False)
    with open(os.path.join(a.out, "study.json"), "w") as fh:
        json.dump(out, fh, default=lambda x: None if isinstance(x, float) and np.isnan(x) else (x.item() if hasattr(x, "item") else str(x)))
    from study_report import build
    build(out, os.path.join(a.out, "study.html"))
    print(json.dumps({k: out[k] for k in ("n_days", "n_stock_days", "n_trend", "cvd_bias")}, indent=1, default=str))
    for k in (30, 60):
        s = out[f"scanner_{k}"]
        print(f"scanner @{k}m: hit {s['mean_hit_rate']:.1f}% vs base {s['mean_base_rate']:.1f}% | rest-of-day with move: picks {s['mean_pick_ret_with_move']:+.2f}% vs all {s['mean_all_ret_with_move']:+.2f}%")
        print("  top AUC:", [(r["feature"], round(r["auc"], 2)) for r in out["early"][str(k)][:8]])
        print("  direction match:", {n: round(v) for n, v in out[f"direction_{k}"].items()})


if __name__ == "__main__":
    main()
