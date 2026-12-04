"""Turns study (4 Dec 2026): find the first two hours' tops and bottoms, fit reversal rules on one week, test on another.

Giacomo: look at SNDK from Monday to Thursday (30 Nov - 3 Dec), 09:30-11:30, pick the tops and bottoms, make rules that
catch all or most of them, then test them on the week before (23-27 Nov).

Turns   a zigzag on 1-minute highs / lows: a top is a high followed by a fall of TURN% or more before price makes a
        higher high (bottoms mirrored). The first one of the morning counts from the open.
Caught  a SELL (top) / BUY (bottom) signal within CATCH minutes after the turn's extreme.
False   a signal that catches no turn. Both are counted, because a rule that fires every minute catches every turn.
Rules   one family with knobs, fitted by grid search on the fit week (score = caught - FALSE_COST x false), then frozen:
          run     price moved `move`% in the last `look` minutes to an extreme set at most `age` minutes ago
          stretch the extreme is `z`+ standard deviations from VWAP (0 = no condition)
          cvd     "with": CVD drove the run; "div": CVD did NOT confirm the extreme (a divergence); "any": either
          turn    the confirming minute: delta flips to the new side and, depending on `conf`: "close" closes past the
                  previous close, "half" also in the reversal half of its range, "engulf" closes past the previous high/low
        at most one signal per side every `gap` minutes.
Data    research/turns/<SYM>_<DATE>.json from engine/dump_days.py: [minute, o, h, l, c, v, vwap, sigma, cvd].
    python engine/turns.py SNDK 2026-11-30,2026-12-01,2026-12-02,2026-12-03 2026-11-23,2026-11-24,2026-11-25,2026-11-27
"""
from __future__ import annotations

import itertools
import json
import sys
from pathlib import Path

DIR = Path(__file__).resolve().parent.parent / "research" / "turns"
import os
TURN = float(os.environ.get("TURN", "3"))   # % swing that makes a top / bottom (3: the big ones; 1.5 is mostly noise on SNDK)
CATCH = 5           # minutes after the extreme a signal may come and still catch it
FALSE_COST = 0.5
FIRST, LAST = 570, 689                         # signals on candles 09:30..11:29 (entry by 11:30)


def load(sym, d):
    rows = json.loads((DIR / f"{sym}_{d}.json").read_text())
    return [r for r in rows if r[0] <= 750]


def turns(rows, pct=TURN):
    """Tops and bottoms 09:30-11:30 (a zigzag on highs / lows): [(index, "top"|"bottom", price)]."""
    n = sum(1 for r in rows if r[0] < 690)
    H, L = [r[2] for r in rows], [r[3] for r in rows]
    out, mode, hi, lo = [], None, 0, 0
    up = lambda a, b: (a / b - 1) * 100 >= pct                                  # noqa: E731
    for i in range(1, n):
        if mode is None:
            if H[i] > H[hi]:
                hi = i
            if L[i] < L[lo]:
                lo = i
            if hi < i and up(H[hi], L[i]):
                out.append((hi, "top", H[hi])); mode, lo = "down", i
            elif lo < i and up(H[i], L[lo]):
                out.append((lo, "bottom", L[lo])); mode, hi = "up", i
        elif mode == "down":
            if L[i] < L[lo]:
                lo = i
            elif up(H[i], L[lo]):
                out.append((lo, "bottom", L[lo])); mode, hi = "up", i
        else:
            if H[i] > H[hi]:
                hi = i
            elif up(H[hi], L[i]):
                out.append((hi, "top", H[hi])); mode, lo = "down", i
    return out


def signals(rows, p):
    """The rule family's signals: [(index, side)] with side 1 = BUY, -1 = SELL."""
    M = [r[0] for r in rows]
    H, L, C = [r[2] for r in rows], [r[3] for r in rows], [r[4] for r in rows]
    W, S, CV = [r[6] for r in rows], [r[7] for r in rows], [r[8] for r in rows]
    D = [CV[0]] + [CV[k] - CV[k - 1] for k in range(1, len(CV))]
    out, last = [], {}
    for i in range(2, len(rows)):
        if not FIRST <= M[i] <= LAST:
            continue
        w0 = max(0, i - p["look"])
        for side in (1, -1):
            ke = min(range(w0, i + 1), key=lambda k: L[k]) if side > 0 else max(range(w0, i + 1), key=lambda k: H[k])
            if i - ke > p["age"]:
                continue
            ks = max(range(w0, ke + 1), key=lambda k: H[k]) if side > 0 else min(range(w0, ke + 1), key=lambda k: L[k])
            move = (H[ks] / L[ke] - 1) * 100 if side > 0 else (H[ke] / L[ks] - 1) * 100
            if move < p["move"]:
                continue
            z = -side * (C[ke] - W[ke]) / S[ke] if S[ke] > 0 else 0.0
            if z < p["z"]:
                continue
            drove = -side * (CV[ke] - CV[ks]) > 0
            # divergence: CVD at the extreme is not beyond its level at the previous extreme of the run
            prev = [k for k in range(w0, ke - 2) if (L[k] <= min(L[w0:k + 1]) if side > 0 else H[k] >= max(H[w0:k + 1]))]
            div = bool(prev) and (CV[ke] >= CV[prev[-1]] if side > 0 else CV[ke] <= CV[prev[-1]])
            if p["cvd"] == "with" and not drove or p["cvd"] == "div" and not div:
                continue
            rng = H[i] - L[i]
            pos = (C[i] - L[i]) / rng if rng > 0 else 0.5
            flip = side * D[i] > 0
            ok = flip and side * (C[i] - C[i - 1]) > 0
            if p["conf"] == "half":
                ok = ok and (pos >= 0.5 if side > 0 else pos <= 0.5)
            elif p["conf"] == "engulf":
                ok = flip and (C[i] > H[i - 1] if side > 0 else C[i] < L[i - 1])
            if not ok:
                continue
            if side in last and i - last[side] < p["gap"]:
                continue
            last[side] = i
            out.append((i, side))
    return out


def outcome(days, p, n=30):
    """Every signal's move n minutes later, in the signal's direction: (count, % right, average %)."""
    v = []
    for d, rows in days.items():
        for i, side in signals(rows, p):
            f = fwd(rows, i, side, n)
            if f is not None:
                v.append(f)
    return (len(v), round(100 * sum(x > 0 for x in v) / len(v), 1) if v else None, round(sum(v) / len(v), 2) if v else None)


def score(days, p):
    caught = false = total = 0
    detail = []
    for d, rows in days.items():
        tv = turns(rows)
        sg = signals(rows, p)
        used = set()
        for k, kind, px in tv:
            side = -1 if kind == "top" else 1
            hit = next((s for s in sg if s[1] == side and 0 <= s[0] - k <= CATCH), None)
            total += 1
            if hit:
                caught += 1
                used.add(hit)
            detail.append((d, rows[k][0], kind, px, hit and rows[hit[0]][0]))
        for s in sg:
            if s not in used:
                false += 1
                detail.append((d, rows[s[0]][0], "FALSE " + ("BUY" if s[1] > 0 else "SELL"), rows[s[0]][4], rows[s[0]][0]))
    return caught, false, total, detail


GRID = {"look": [10, 15, 20, 30], "move": [1.0, 1.5, 2.0, 2.5, 3.0], "age": [1, 2, 3], "z": [0.0, 0.5, 1.0, 1.5],
        "cvd": ["any", "with", "div"], "conf": ["close", "half", "engulf"], "gap": [5, 10]}


def fwd(rows, i, side, n):
    m = rows[i][0] + n
    cl = {r[0]: r[4] for r in rows}
    return side * (cl[m] / rows[i][4] - 1) * 100 if m in cl else None


def main():
    sym, fit_days, test_days = sys.argv[1], sys.argv[2].split(","), sys.argv[3].split(",")
    fit = {d: load(sym, d) for d in fit_days}
    test = {d: load(sym, d) for d in test_days}
    best = []
    for vals in itertools.product(*GRID.values()):
        p = dict(zip(GRID, vals))
        c, f, t, _ = score(fit, p)
        best.append((c - FALSE_COST * f, c, f, p))
    best.sort(key=lambda x: (-x[0], x[2]))
    hm = lambda m: f"{m // 60:02d}:{m % 60:02d}"                         # noqa: E731
    L = [f"# Turns study: {sym}, fitted on {fit_days[0]}..{fit_days[-1]}, tested on {test_days[0]}..{test_days[-1]}", "",
         f"Turn = a swing of {TURN}%+ (09:30-11:30). Caught = the right signal within {CATCH} min after the extreme. "
         f"Rules fitted on the first week (score = caught - {FALSE_COST} x false), then tested unchanged on the other.", ""]
    out = {"top": []}
    for rank, (sc, c, f, p) in enumerate(best[:5]):
        tc, tf, tt, tdet = score(test, p)
        _, _, ft, fdet = score(fit, p)
        of, ot = outcome(fit, p), outcome(test, p)
        out["top"].append({"p": p, "fit": [c, f, ft], "test": [tc, tf, tt]})
        L += [f"## Rule set {rank + 1}: {p}", "",
              f"Fit week: caught {c} of {ft} turns, {f} false signals; all {of[0]} signals: {of[1]}% right after 30 min, avg {of[2]:+}%.",
              f"**Test week: caught {tc} of {tt}, {tf} false signals; all {ot[0]} signals: {ot[1]}% right after 30 min, avg {ot[2]:+}%.**", ""]
        if rank == 0:
            for name, det, days in (("Fit week", fdet, fit), ("Test week", tdet, test)):
                L += [f"### {name}, turn by turn", "", "| Day | Time | What | Price | Signal at | 30 min later (signal's way) |", "|---|---|---|---|---|---|"]
                for d, m, kind, px, sm in sorted(det, key=lambda x: (x[0], x[1])):
                    rows = days[d]
                    side = 1 if kind in ("bottom", "FALSE BUY") else -1
                    f30 = None
                    if sm is not None:
                        i = next(k for k, r in enumerate(rows) if r[0] == sm)
                        f30 = fwd(rows, i, side, 30)
                    L.append(f"| {d} | {hm(m)} | {kind} | {px:.2f} | {hm(sm) if sm is not None else 'missed'} | "
                             f"{'' if f30 is None else f'{f30:+.2f}%'} |")
                L.append("")
    (DIR / f"report_{sym}.md").write_text("\n".join(L) + "\n")
    (DIR / f"results_{sym}.json").write_text(json.dumps(out, indent=1))
    print("\n".join(L))


if __name__ == "__main__":
    main()
