"""Weekly theme check: which group of stocks would the AI scalp rules work on now?

Why (1 Dec 2026): the scalp edge showed up only on the 32 AI stocks (S&P 500 test: research/ai_scalp/sp500/), most
likely because AI was the market's theme in 2026 - big, trending intraday moves with lots of order flow. Themes fade,
so every week this ranks stock groups (engine/themes.json, S&P 500 members only) by
  * how much they move: average intraday range (high - low, % of the open) over the last 20 sessions vs the whole
    test period ("heating up" when it rises), and dollar volume
  * how the two tier-A rules did on the group: pullback SHORT on the group's day's top-3 by first-5-minute relative
    volume, and VWAP held 3+ times then broken UP, with the live plan ($5,000 positions, +0.5% win / -1% stop, at
    most 2 open at once), over the last 40 sessions and the whole period.
Input: the S&P 500 run of engine/ai_scalp.py (research/ai_scalp/sp500/trades.json.gz + daystats.json.gz).
Output: docs/data/scalp/themes.json (the scalp page shows it) and research/ai_scalp/sp500/themes.md.

    python engine/theme_scan.py
"""
from __future__ import annotations

import gzip
import json
from collections import defaultdict
from datetime import datetime, timezone
from pathlib import Path

ROOT = Path(__file__).resolve().parent.parent
SRC = ROOT / "research" / "ai_scalp" / "sp500"
OUT = ROOT / "docs" / "data" / "scalp" / "themes.json"
RECENT = 40
POS, SLOTS = 5000.0, 2


def is_vwap_long(r):
    return r["setup"] == "levelbreak" and r["side"] > 0 and r.get("level") == "VWAP"


def two_slot(rows):
    """The live plan on a list of signals: at most SLOTS open at once, $POS each. Returns per-trade dollars."""
    by = defaultdict(list)
    for r in rows:
        by[r["d"]].append(r)
    out = []
    for d in sorted(by):
        busy = []
        for r in sorted(by[d], key=lambda r: r["at"]):
            busy = [e for e in busy if e > r["at"]]
            if len(busy) >= SLOTS or "usd" not in r["res"]:
                continue
            u = r["res"]["usd"]
            busy.append(r["at"] + u["min"])
            out.append((d, u["pct"] / 100 * POS))
    return out


def summary(pnl):
    if not pnl:
        return {"n": 0}
    x = [p for _, p in pnl]
    return {"n": len(x), "win": round(100 * sum(v > 0 for v in x) / len(x), 1), "avg": round(sum(x) / len(x), 2),
            "total": round(sum(x))}


def main() -> None:
    trades = json.loads(gzip.decompress((SRC / "trades.json.gz").read_bytes()))
    stats = json.loads(gzip.decompress((SRC / "daystats.json.gz").read_bytes()))
    groups = {k: v.split() for k, v in json.loads((ROOT / "engine" / "themes.json").read_text()).items()
              if not k.startswith("_")}
    days = sorted({d for s in stats.values() for d in s})
    recent = set(days[-RECENT:])
    rows = []
    for name, syms in groups.items():
        syms = [s for s in syms if s in stats]
        if len(syms) < 4:
            continue
        S = set(syms)
        # the group's own top 3 each day (first-5-minute relative volume)
        top = {}
        for d in days:
            rv = sorted(((stats[s][d][2], s) for s in syms if d in stats[s] and stats[s][d][2]), reverse=True)
            top[d] = {s for _, s in rv[:3]}
        sig = [r for r in trades if r["s"] in S and (is_vwap_long(r) or
               (r["setup"] == "pullback" and r["side"] < 0 and r["s"] in top.get(r["d"], ())))]
        pnl = two_slot(sig)
        rng_all = [stats[s][d][0] for s in syms for d in stats[s]]
        rng_new = [stats[s][d][0] for s in syms for d in stats[s] if d in recent]
        dv_new = [stats[s][d][1] for s in syms for d in stats[s] if d in recent]
        a, b = sum(rng_all) / len(rng_all), sum(rng_new) / max(len(rng_new), 1)
        rows.append({"group": name, "stocks": len(syms), "range_pct": round(b, 2), "range_vs_avg": round(b / a, 2),
                     "dollar_vol_m": round(sum(dv_new) / max(len(dv_new), 1)),
                     "recent": summary([p for p in pnl if p[0] in recent]), "all": summary(pnl),
                     "vwap_long_recent": summary([p for p in two_slot([r for r in sig if is_vwap_long(r)]) if p[0] in recent]),
                     "pullback_short_recent": summary([p for p in two_slot([r for r in sig if not is_vwap_long(r)])
                                                       if p[0] in recent])})
    rows.sort(key=lambda r: -(r["recent"].get("avg") or -99))
    js = {"generated": datetime.now(timezone.utc).strftime("%Y-%m-%d %H:%M UTC"), "sessions": [days[0], days[-1]],
          "recent_from": days[-RECENT], "recent_sessions": RECENT, "plan": f"${POS:,.0f} positions, +0.5% / -1%, max {SLOTS} open",
          "groups": rows}
    OUT.parent.mkdir(parents=True, exist_ok=True)
    OUT.write_text(json.dumps(js, indent=1))
    L = [f"# Theme check ({js['generated']})", "",
         f"Tier-A rules per stock group, live plan ({js['plan']}), before costs. Last {RECENT} sessions from "
         f"{days[-RECENT]}; whole period {days[0]} to {days[-1]}. Range = average high-low as % of the open "
         "(last 40 sessions; x = vs the whole period).", "",
         "| Group | Stocks | Range % | vs avg | Last 40: trades | win % | avg $ | total $ | Whole: trades | avg $ |",
         "|---|---|---|---|---|---|---|---|---|---|"]
    for r in rows:
        a, b = r["recent"], r["all"]
        L.append(f"| {r['group']} | {r['stocks']} | {r['range_pct']} | {r['range_vs_avg']}x | {a.get('n', 0)} | "
                 f"{a.get('win', '-')} | {a.get('avg', '-')} | {a.get('total', '-')} | {b.get('n', 0)} | {b.get('avg', '-')} |")
    (SRC / "themes.md").write_text("\n".join(L) + "\n")
    print("\n".join(L))


if __name__ == "__main__":
    main()
