"""Trend scout: can order flow spot the big trend moves of the first two hours EARLY? (research, 4 Dec 2026)

Giacomo's scalping plan: trade only 09:30-11:30 New York, only the big trend moves (and reversals) that happen in those
two hours, entering early. Instead of guessing rules, this learns them:

Label   for every minute 09:35-11:20 and both sides: a "big move entry" if price runs TARGET in that direction before it goes
        ADVERSE against it, by 11:30 (stop first when one minute touches both). Main label 1.5% / 0.5%; 1% / 0.4% and
        2% / 0.7% are reported too. A REVERSAL = a big move that starts after price moved 1%+ the other way since the open.
Inputs  what Giacomo reads, measured at that minute with nothing from the future: CVD (session, last 5 / 15 minutes per
        share traded, does it move price, absorption), VWAP (distance in sigma, slope, share of the session above it),
        volume (relative to the usual at that time of day, bursts), opening range, gap, day's range, distance from the
        day's high / low, QQQ and SMH (direction, VWAP side), relative strength vs QQQ, time of day.
        Order book depth: not available as history for stocks (and not in the Alpaca plan), so it can't be tested.
Models  logistic regression and gradient-boosted trees (scikit-learn), one per side, trained on the first 2/3 of the
        sessions and judged ONLY on the last 1/3 (unseen).
Alerts  the first minute a stock's score passes a threshold (one per stock, side and day). Thresholds are set on the
        first part to give about 2, 5 or 10 alerts a day across the 32 stocks. Judged on: how often an alert becomes a
        big move (vs the base rate of a random minute), how often price is the alert's way 30 minutes later, and how many
        of the day's big moves were caught early (the alert itself was a big-move entry).

    python engine/trend_scout.py           # needs ALPACA_KEY_ID / ALPACA_SECRET_KEY, numpy, scikit-learn
Output: research/trend_scout/report.md, results.json, model.json (logistic weights, for a live version)
"""
from __future__ import annotations

import gzip
import json
import os
import sys
import time
from collections import defaultdict, deque
from concurrent.futures import ThreadPoolExecutor
from pathlib import Path

import numpy as np

sys.path.insert(0, str(Path(__file__).resolve().parent))
import vwap_cvd as V  # noqa: E402
import ai_scalp as A  # noqa: E402

ROOT = Path(__file__).resolve().parent.parent
OUT = ROOT / "research" / "trend_scout"
BASKET, INDEX = A.BASKET, ["QQQ", "SMH"]
FROM = os.environ.get("WINDOW_FROM", "2026-05-28")
WARM = 20
E_FIRST, E_LAST, WIN_END = 575, 680, 690           # entries 09:35-11:20, the move must happen by 11:30
LABELS = {"1.5/0.5": (0.015, 0.005), "1/0.4": (0.010, 0.004), "2/0.7": (0.020, 0.007)}
MAIN = "1.5/0.5"
PER_DAY = [2, 5, 10]                                # alerts a day across the basket


def vw_sd(bb):
    pv = pv2 = v = 0.0
    m_, s_ = [], []
    for b in bb:
        tp = (b[2] + b[3] + b[4]) / 3
        pv += tp * b[5]; pv2 += tp * tp * b[5]; v += b[5]
        mu = pv / v if v else b[4]
        m_.append(mu); s_.append(max(0.0, pv2 / v - mu * mu) ** 0.5 if v else 0.0)
    return m_, s_


def corr(x, y):
    x, y = np.asarray(x, float), np.asarray(y, float)
    if len(x) < 5 or x.std() == 0 or y.std() == 0:
        return 0.0
    return float(np.corrcoef(x, y)[0, 1])


def labels_for(bb, i, side, cl, end):
    """{label: 0/1}, plus fwd30 and the move to 11:30 (side-adjusted %). cl: {minute: close}, end: last minute <= 11:30."""
    e = bb[i][4]
    out = {}
    for name, (up, dn) in LABELS.items():
        tgt, stp, hit = e * (1 + side * up), e * (1 - side * dn), 0
        for b in bb[i + 1:]:
            if b[0] > WIN_END:
                break
            if (side > 0 and b[3] <= stp) or (side < 0 and b[2] >= stp):
                break
            if (side > 0 and b[2] >= tgt) or (side < 0 and b[3] <= tgt):
                hit = 1
                break
        out[name] = hit
    m = bb[i][0]
    out["fwd30"] = side * (cl[m + 30] / e - 1) * 100 if (m + 30) in cl else None
    out["to1130"] = side * (cl[end] / e - 1) * 100
    return out


FEATS = ["t", "r_open", "r5", "r15", "vw_sd", "vw_pct", "vw_sl10", "vw_sl30", "above", "cvd_sess", "cvd5", "cvd15",
         "fcorr", "absorb", "vol5", "rvol_cum", "rvol5", "gap", "or_pos", "or_up", "or_dn", "range", "d_hi", "d_lo",
         "prev_rng", "q_open", "q_vw", "q15", "s_open", "s_vw", "rs_q", "top3"]


def features(bb, delta, ctx):
    """[(index, minute, {feature: value})] for every entry minute. ctx: gap, rvol5, cumvol (usual cumulative volume
    by minute index, or None), prev_rng, q / s (index: {minute: (r_open, vw_pct, r15)}), top3."""
    vwap, sd = vw_sd(bb)
    _, cvd = A.series(bb, delta)
    C, H, L, Vo = [b[4] for b in bb], [b[2] for b in bb], [b[3] for b in bb], [b[5] for b in bb]
    D = [cvd[0]] + [cvd[k] - cvd[k - 1] for k in range(1, len(cvd))]
    cum = np.cumsum(Vo)
    o0 = bb[0][1]
    orn = [k for k, b in enumerate(bb) if b[0] < 575]
    orh, orl = max(H[k] for k in orn), min(L[k] for k in orn)
    out, above, hi, lo = [], 0, H[0], L[0]
    for i in range(len(bb)):
        above += C[i] > vwap[i]
        hi, lo = max(hi, H[i]), min(lo, L[i])
        m = bb[i][0]
        if not (E_FIRST <= m <= E_LAST) or i < 15:
            continue
        v5, v15 = cum[i] - cum[i - 5], cum[i] - cum[i - 15]
        w0 = i - 10
        jl = min(range(w0, i), key=lambda k: L[k]); jh = max(range(w0, i), key=lambda k: H[k])
        ab = 1 if (C[i] / L[jl] - 1) >= 0.003 and cvd[i] <= cvd[jl] else -1 if (1 - C[i] / H[jh]) >= 0.003 and cvd[i] >= cvd[jh] else 0
        q, s_ = ctx["q"].get(m), ctx["s"].get(m)
        f = {"t": m - 570, "r_open": C[i] / o0 - 1, "r5": C[i] / C[i - 5] - 1, "r15": C[i] / C[i - 15] - 1,
             "vw_sd": (C[i] - vwap[i]) / sd[i] if sd[i] > 0 else 0.0, "vw_pct": C[i] / vwap[i] - 1,
             "vw_sl10": vwap[i] / vwap[i - 10] - 1, "vw_sl30": vwap[i] / vwap[max(0, i - 30)] - 1, "above": above / (i + 1),
             "cvd_sess": cvd[i] / cum[i] if cum[i] else 0.0, "cvd5": (cvd[i] - cvd[i - 5]) / v5 if v5 else 0.0,
             "cvd15": (cvd[i] - cvd[i - 15]) / v15 if v15 else 0.0,
             "fcorr": corr([C[k] - C[k - 1] for k in range(i - 14, i + 1)], D[i - 14:i + 1]), "absorb": ab,
             "vol5": (v5 / 5) / (cum[i] / (i + 1)), "rvol_cum": (cum[i] / ctx["cumvol"][i]) if ctx["cumvol"] is not None and i < len(ctx["cumvol"]) and ctx["cumvol"][i] else 1.0,
             "rvol5": ctx["rvol5"] or 1.0, "gap": ctx["gap"] or 0.0,
             "or_pos": (C[i] - orl) / (orh - orl) if orh > orl else 0.5, "or_up": float(C[i] > orh), "or_dn": float(C[i] < orl),
             "range": hi / lo - 1, "d_hi": C[i] / hi - 1, "d_lo": C[i] / lo - 1, "prev_rng": ctx["prev_rng"] or 0.0,
             "q_open": q[0] if q else 0.0, "q_vw": q[1] if q else 0.0, "q15": q[2] if q else 0.0,
             "s_open": s_[0] if s_ else 0.0, "s_vw": s_[1] if s_ else 0.0, "rs_q": (C[i] / o0 - 1) - (q[0] if q else 0.0),
             "top3": float(ctx["top3"])}
        out.append((i, m, f))
    return out


def index_ctx(bb):
    vwap, _ = vw_sd(bb)
    o0 = bb[0][1]
    cl = {b[0]: b[4] for b in bb}
    return {b[0]: (b[4] / o0 - 1, b[4] / w - 1, (b[4] / cl[b[0] - 15] - 1) if (b[0] - 15) in cl else 0.0) for b, w in zip(bb, vwap)}


# ------------------------------------------------------------------ data
def build():
    days = V.trading_days()
    cache = V.load_cache()
    i0 = next((i for i, d in enumerate(days) if d >= FROM), len(days))
    days = days[max(0, i0 - WARM):]
    rows = []
    hist5, histcum, prev = defaultdict(lambda: deque(maxlen=20)), defaultdict(lambda: deque(maxlen=20)), {}
    t0 = time.time()
    for d in days:
        live = d >= FROM
        syms = BASKET + INDEX
        try:
            with ThreadPoolExecutor(max_workers=6) as ex:
                parts = ex.map(lambda j: V.day_bars(syms[j:j + 100], d), range(0, len(syms), 100))
            bars = {k: v for p in parts for k, v in p.items()}
        except Exception as e:                                          # noqa: BLE001
            print(f"  {d}: skipped ({e})", flush=True)
            continue
        q = index_ctx(bars["QQQ"]) if bars.get("QQQ") else {}
        s_ = index_ctx(bars["SMH"]) if bars.get("SMH") else {}
        info = {}
        for s in BASKET:
            bb = bars.get(s) or []
            if len(bb) < 120 or bb[0][0] != 570:
                continue
            v5 = sum(b[5] for b in bb if b[0] < 575)
            h = hist5[s]
            rv5 = v5 / (sum(h) / len(h)) if len(h) >= 10 and sum(h) else None
            hc = histcum[s]
            n = min(len(x) for x in hc) if len(hc) >= 10 else 0
            cumvol = np.mean([x[:n] for x in hc], axis=0) if n else None
            pc = prev.get(s)
            info[s] = {"rvol5": rv5, "cumvol": cumvol, "gap": (bb[0][1] / pc[0] - 1) if pc else None,
                       "prev_rng": pc[1] if pc else None}
            h.append(v5)
            hc.append(np.cumsum([b[5] for b in bb])[:121])
            prev[s] = (bb[-1][4], max(b[2] for b in bb) / min(b[3] for b in bb) - 1)
        if not live:
            continue
        top3 = set(sorted((s for s in info if info[s]["rvol5"]), key=lambda s: -info[s]["rvol5"])[:3])
        n0 = len(rows)
        for s, ctx in info.items():
            cv = cache.get(f"{s}|{d}")
            if cv is None:
                continue
            bb = [b for b in bars[s] if b[0] <= 700]
            ctx = {**ctx, "q": q, "s": s_, "top3": s in top3}
            cl = {b[0]: b[4] for b in bb}
            end = max(k for k in cl if k <= WIN_END)
            for i, m, f in features(bb, cv, ctx):
                for side in (1, -1):
                    lab = labels_for(bb, i, side, cl, end)
                    rows.append({"d": d, "s": s, "m": m, "side": side, "f": f, "lab": lab,
                                 "rev": float(side * f["r_open"] <= -0.01)})
        print(f"  {d}: {len(rows) - n0} rows ({time.time() - t0:.0f}s)", flush=True)
    return rows


# ------------------------------------------------------------------ models and report
def matrix(rows, side):
    X = np.array([[r["f"][k] * (side if k in SIGNED else 1) for k in FEATS] for r in rows], float)
    return np.nan_to_num(X, nan=0.0, posinf=0.0, neginf=0.0)


# features whose sign flips for a short (so one reading works for both sides: "with the trade" is positive)
SIGNED = {"r_open", "r5", "r15", "vw_sd", "vw_pct", "vw_sl10", "vw_sl30", "cvd_sess", "cvd5", "cvd15", "absorb", "gap",
          "q_open", "q_vw", "q15", "s_open", "s_vw", "rs_q", "or_pos"}


def alerts(rows, score, th):
    """First minute per stock/day/side with score >= th."""
    seen, out = set(), []
    for r, p in sorted(zip(rows, score), key=lambda x: (x[0]["d"], x[0]["s"], x[0]["side"], x[0]["m"])):
        k = (r["d"], r["s"], r["side"])
        if k in seen or p < th:
            continue
        seen.add(k)
        out.append((r, p))
    return out


def summarize(al, ndays, lab=MAIN):
    if not al:
        return {"n": 0}
    hits = [r["lab"][lab] for r, _ in al]
    f30 = [r["lab"]["fwd30"] for r, _ in al if r["lab"]["fwd30"] is not None]
    to = [r["lab"]["to1130"] for r, _ in al]
    return {"n": len(al), "per_day": round(len(al) / ndays, 2), "hit": round(100 * float(np.mean(hits)), 1),
            "right30": round(100 * float(np.mean([x > 0 for x in f30])), 1) if f30 else None,
            "avg30": round(float(np.mean(f30)), 3) if f30 else None, "to1130": round(float(np.mean(to)), 3),
            "rev_share": round(100 * float(np.mean([r["rev"] for r, _ in al])), 1)}


def main():
    from sklearn.ensemble import HistGradientBoostingClassifier
    from sklearn.linear_model import LogisticRegression
    from sklearn.metrics import roc_auc_score
    from sklearn.preprocessing import StandardScaler
    t0 = time.time()
    rows = build()
    days = sorted({r["d"] for r in rows})
    split = days[len(days) * 2 // 3]
    IS = [r for r in rows if r["d"] < split]
    OS = [r for r in rows if r["d"] >= split]
    n_is, n_os = len({r["d"] for r in IS}), len({r["d"] for r in OS})
    res, model_out = {"split": split, "days": [days[0], days[-1]], "rows": len(rows)}, {}
    L = ["# Trend scout: spotting the first two hours' big moves early (AI basket)", "",
         f"{len(BASKET)} AI stocks, sessions {days[0]} to {days[-1]}; trained before {split} ({n_is} sessions), judged on "
         f"{split} onward ({n_os} sessions, unseen). Entries 09:35-11:20 New York; a big move = +{MAIN.split('/')[0]}% "
         f"the alert's way before -{MAIN.split('/')[1]}% against, by 11:30.", ""]
    L += ["## How common big moves are (any minute, unseen part)", "", "| Label | Long entries that work | Short entries that work | Stock-days with one (long / short) |", "|---|---|---|---|"]
    for name in LABELS:
        for_side = {}
        for sd in (1, -1):
            rs = [r for r in OS if r["side"] == sd]
            days_any = defaultdict(int)
            for r in rs:
                days_any[(r["d"], r["s"])] |= r["lab"][name]
            for_side[sd] = (100 * np.mean([r["lab"][name] for r in rs]), 100 * np.mean(list(days_any.values())))
        L.append(f"| {name} | {for_side[1][0]:.1f}% | {for_side[-1][0]:.1f}% | {for_side[1][1]:.0f}% / {for_side[-1][1]:.0f}% |")
    for sd, sname in ((1, "long"), (-1, "short")):
        a, b = [r for r in IS if r["side"] == sd], [r for r in OS if r["side"] == sd]
        Xa, Xb = matrix(a, sd), matrix(b, sd)
        ya, yb = np.array([r["lab"][MAIN] for r in a]), np.array([r["lab"][MAIN] for r in b])
        sc = StandardScaler().fit(Xa)
        lr = LogisticRegression(C=0.1, max_iter=2000).fit(sc.transform(Xa), ya)
        gb = HistGradientBoostingClassifier(max_depth=3, learning_rate=0.05, max_iter=300, min_samples_leaf=300,
                                            l2_regularization=1.0, random_state=0).fit(Xa, ya)
        L += ["", f"## {sname.upper()}", "",
              f"Base rate (a random minute is a big-move entry): first part {100 * ya.mean():.1f}%, unseen {100 * yb.mean():.1f}%.", ""]
        L += ["| Model | AUC first part | AUC unseen | Alerts/day | Unseen alerts | Became a big move % | Right after 30 min % | Avg move 30 min % | Avg move to 11:30 % | Reversals % |",
              "|---|---|---|---|---|---|---|---|---|---|"]
        for mname, pa, pb in (("logistic", lr.predict_proba(sc.transform(Xa))[:, 1], lr.predict_proba(sc.transform(Xb))[:, 1]),
                              ("trees", gb.predict_proba(Xa)[:, 1], gb.predict_proba(Xb)[:, 1])):
            auc_a = roc_auc_score(ya, pa) if 0 < ya.mean() < 1 else None
            auc_b = roc_auc_score(yb, pb) if 0 < yb.mean() < 1 else None
            for k in PER_DAY:
                # threshold set on the first part: the score that gives about k alerts a day there
                lo_, hi_ = float(pa.min()), float(pa.max())
                for _ in range(40):
                    mid = (lo_ + hi_) / 2
                    if len(alerts(a, pa, mid)) / n_is > k:
                        lo_ = mid
                    else:
                        hi_ = mid
                th = hi_
                sb = summarize(alerts(b, pb, th), n_os)
                res[f"{sname}|{mname}|{k}"] = {"th": th, "auc_is": auc_a, "auc_oos": auc_b, "oos": sb,
                                               "is": summarize(alerts(a, pa, th), n_is)}
                if sb["n"]:
                    L.append(f"| {mname} | {auc_a:.3f} | {auc_b:.3f} | {k} | {sb['n']} ({sb['per_day']}/day) | {sb['hit']} | "
                             f"{sb['right30']} | {sb['avg30']} | {sb['to1130']} | {sb['rev_share']} |")
        # what matters (logistic weights on standardized inputs; + = more likely a big move the trade's way)
        w = sorted(zip(FEATS, lr.coef_[0]), key=lambda x: -abs(x[1]))
        L += ["", "What the logistic model leans on (standardized weights, + = favours a big move the trade's way):", "",
              ", ".join(f"{k} {v:+.2f}" for k, v in w[:12])]
        model_out[sname] = {"feats": FEATS, "signed": sorted(SIGNED), "mean": sc.mean_.tolist(), "scale": sc.scale_.tolist(),
                            "coef": lr.coef_[0].tolist(), "intercept": float(lr.intercept_[0]),
                            "th": {str(k): res[f"{sname}|logistic|{k}"]["th"] for k in PER_DAY}}
    L += ["", "Reading it: an alert is useful if 'Became a big move %' is well above the base rate AND 'Right after 30 min %' "
          "is well above 50 on the unseen sessions. Costs not included. Depth of market not tested (no history for stocks)."]
    OUT.mkdir(parents=True, exist_ok=True)
    (OUT / "report.md").write_text("\n".join(L) + "\n")
    (OUT / "results.json").write_text(json.dumps(res, indent=1, default=float))
    (OUT / "model.json").write_text(json.dumps(model_out))
    print("\n".join(L))
    print(f"done in {time.time() - t0:.0f}s, {len(rows)} rows")


if __name__ == "__main__":
    main()
