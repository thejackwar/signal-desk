"""Replay the trend scout on one stock and day, minute by minute as it would have run live (4 Dec 2026).

Reads research/trend_scout/score_request.json {"sym": "SNDK", "date": "2026-12-03"} and research/trend_scout/model.json
(the logistic models from engine/trend_scout.py). Rebuilds that morning's inputs exactly like the research (20 earlier
sessions for the usual volume, the previous day's close and range, QQQ / SMH, the day's top-3 relative volume in the basket,
bid/ask CVD from every trade), scores every minute 09:35-11:20 for long and short, and lists:
  - the alerts: the first minute the score passes each alert level (one per side and day, as in the research), and
  - every time the score passes the level again after staying under it for 10+ minutes (what a looser bot would show),
with what happened next (30 minutes later, by 11:30, and whether the +1.5% / -0.5% big move came).
Output: research/trend_scout/day_<SYM>_<DATE>.md and .json
"""
from __future__ import annotations

import json
import sys
from pathlib import Path

import numpy as np

sys.path.insert(0, str(Path(__file__).resolve().parent))
import vwap_cvd as V  # noqa: E402
import trend_scout as T  # noqa: E402

OUT = T.OUT
LEVELS = {"2": "strict (about 2 a day across the 32 stocks)", "5": "medium (about 5 a day)", "10": "loose (about 10 a day)"}


def score(model, f, side):
    x = np.array([f[k] * (side if k in model["signed"] else 1) for k in model["feats"]], float)
    z = (x - np.array(model["mean"])) / np.array(model["scale"])
    return float(1 / (1 + np.exp(-(z @ np.array(model["coef"]) + model["intercept"]))))


def main():
    req = json.loads((OUT / "score_request.json").read_text())
    for d in req.get("dates") or [req["date"]]:
        one(req["sym"].upper(), d)


def one(sym, d):
    model = json.loads((OUT / "model.json").read_text())
    days = V.trading_days()
    k = days.index(d)
    hist = days[max(0, k - T.WARM):k]
    syms = T.BASKET + T.INDEX
    if sym not in syms:
        syms = syms + [sym]
    h5, hc, prev = {}, {}, {}
    for dd in hist:
        bars = {}
        for j in range(0, len(syms), 100):
            bars.update(V.day_bars(syms[j:j + 100], dd))
        for s, bb in bars.items():
            if len(bb) < 120 or bb[0][0] != 570:
                continue
            h5.setdefault(s, []).append(sum(b[5] for b in bb if b[0] < 575))
            hc.setdefault(s, []).append(np.cumsum([b[5] for b in bb])[:121])
            prev[s] = (bb[-1][4], max(b[2] for b in bb) / min(b[3] for b in bb) - 1)
    bars = {}
    for j in range(0, len(syms), 100):
        bars.update(V.day_bars(syms[j:j + 100], d))
    rv = {}
    for s in T.BASKET + ([sym] if sym not in T.BASKET else []):
        bb = bars.get(s) or []
        h = h5.get(s, [])[-20:]
        if bb and len(h) >= 10 and sum(h):
            rv[s] = sum(b[5] for b in bb if b[0] < 575) / (sum(h) / len(h))
    top3 = set(sorted((s for s in rv if s in T.BASKET), key=lambda s: -rv[s])[:3])
    bb = [b for b in bars[sym] if b[0] <= 700]
    cv = V.day_cvd(sym.replace("-", "."), d, "11:31", "09:30")
    hcs = hc.get(sym, [])[-20:]
    n = min(len(x) for x in hcs) if len(hcs) >= 10 else 0
    pc = prev.get(sym)
    ctx = {"rvol5": rv.get(sym), "cumvol": np.mean([x[:n] for x in hcs], axis=0) if n else None,
           "gap": (bb[0][1] / pc[0] - 1) if pc else None, "prev_rng": pc[1] if pc else None,
           "q": T.index_ctx(bars["QQQ"]), "s": T.index_ctx(bars["SMH"]), "top3": sym in top3}
    cl = {b[0]: b[4] for b in bb}
    end = max(m for m in cl if m <= T.WIN_END)
    # the morning's candles with VWAP, its sigma and CVD, for a close look (minute, o, h, l, c, v, vwap, sd, cvd)
    vw, sdv = T.vw_sd(bb)
    cum, dump = 0.0, []
    for b, w, sg in zip(bb, vw, sdv):
        cum += cv.get(b[0], 0.0)
        dump.append([b[0], b[1], b[2], b[3], b[4], int(b[5]), round(w, 4), round(sg, 4), round(cum)])
    (OUT / f"bars_{sym}_{d}.json").write_text(json.dumps(dump))
    rows = []
    for i, m, f in T.features(bb, cv, ctx):
        for side, nm in ((1, "long"), (-1, "short")):
            rows.append({"m": m, "side": side, "p": score(model[nm], f, side), "px": bb[i][4],
                         "lab": T.labels_for(bb, i, side, cl, end)})
    hm = lambda m: f"{m // 60:02d}:{m % 60:02d}"                                     # noqa: E731
    out = {"sym": sym, "date": d, "top3": sorted(top3), "in_top3": sym in top3, "rvol5": rv.get(sym), "levels": {}}
    L = [f"# Trend scout replay: {sym} on {d} (09:35-11:20 New York)", "",
         f"First-5-minute relative volume {rv.get(sym, 0):.2f}x; {'one' if sym in top3 else 'not one'} of the basket's top 3 "
         f"({', '.join(sorted(top3))}). Big move = +1.5% the alert's way before -0.5% against, by 11:30.", ""]
    for lv, lname in LEVELS.items():
        L += [f"## Level {lname}", "", "| Time | Side | Price | Score | Kind | 30 min later | By 11:30 | Big move? |", "|---|---|---|---|---|---|---|---|"]
        sigs = []
        for side, nm in ((1, "long"), (-1, "short")):
            th = model[nm]["th"][lv]
            below_since, first = None, True
            for r in [x for x in rows if x["side"] == side]:
                if r["p"] >= th:
                    if first or (below_since is not None and r["m"] - below_since >= 10):
                        sigs.append({**r, "kind": "alert" if first else "again", "th": th})
                        first = False
                    below_since = None
                elif below_since is None:
                    below_since = r["m"]
        sigs.sort(key=lambda r: r["m"])
        out["levels"][lv] = [{"time": hm(r["m"]), "side": "BUY" if r["side"] > 0 else "SELL", "price": r["px"], "score": round(r["p"], 3),
                              "kind": r["kind"], "fwd30": r["lab"]["fwd30"], "to1130": r["lab"]["to1130"], "big": r["lab"][T.MAIN]} for r in sigs]
        for r in sigs:
            f30 = r["lab"]["fwd30"]
            L.append(f"| {hm(r['m'])} | {'BUY' if r['side'] > 0 else 'SELL'} | {r['px']:.2f} | {r['p']:.2f} | "
                     f"{'first alert' if r['kind'] == 'alert' else 'again (10+ min under)'} | "
                     f"{'-' if f30 is None else f'{f30:+.2f}%'} | {r['lab']['to1130']:+.2f}% | {'yes' if r['lab'][T.MAIN] else 'no'} |")
        if not sigs:
            L.append("| - | none | | | | | | |")
        L.append("")
    best = {nm: max((r for r in rows if r["side"] == sd), key=lambda r: r["p"]) for sd, nm in ((1, "long"), (-1, "short"))}
    L += ["Highest scores of the morning: " + "; ".join(f"{nm} {r['p']:.2f} at {hm(r['m'])}" for nm, r in best.items()),
          "Moves in the % columns are in the signal's direction (+ = it went the signal's way). Costs not included."]
    (OUT / f"day_{sym}_{d}.md").write_text("\n".join(L) + "\n")
    (OUT / f"day_{sym}_{d}.json").write_text(json.dumps(out, indent=1))
    print("\n".join(L))


if __name__ == "__main__":
    main()
