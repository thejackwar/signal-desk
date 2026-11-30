"""Chart data for reviewing the live flush scanner's setups of one morning (docs/data/flush/live.json).

For each setup: 1-minute bars 09:30-12:00, VWAP and bands, CVD (cache, 09:30-11:30), previous-day levels, and what
happened after the entry: best and worst move, whether the stop was hit, the price at 10:30, 11:00 and 12:00.
Writes research/vwapcvd/live_review_<date>.json (not the website).

    python engine/live_review.py      # needs ALPACA_KEY_ID / ALPACA_SECRET_KEY
"""
from __future__ import annotations

import json
import sys
from pathlib import Path

sys.path.insert(0, str(Path(__file__).resolve().parent))
import flush_turn as F  # noqa: E402
import vwap_cvd as V  # noqa: E402


def main() -> None:
    live = json.loads((V.ROOT / "docs" / "data" / "flush" / "live.json").read_text())
    d = live["date"]
    days = V.trading_days()
    prev_d = days[days.index(d) - 1]
    syms = sorted({x["s"] for x in live["setups"]})
    bars, prev = V.day_bars(syms, d), V.day_bars(syms, prev_d)
    cache = V.load_cache()
    out = []
    for no, x in enumerate(live["setups"], 1):
        s = x["s"]
        bb = [b for b in bars.get(s, []) if b[0] < 720]
        cv = cache.get(f"{s}|{d}") or V.day_cvd(s, d, "12:00")
        r = F.run_day(bb, cv, prev.get(s, []))
        h, mm = x["time"].split(":")
        em = int(h) * 60 + int(mm) - 1                      # the entry candle (closes at x["time"])
        side = 1 if x["side"] == "LONG" else -1
        e, st = x["entry"], x["stop"]
        after = [b for b in bb if b[0] > em]
        best = max((side * (b[2] if side > 0 else b[3]) - side * e) / e * 100 for b in after) if after else 0
        worst = min((side * (b[3] if side > 0 else b[2]) - side * e) / e * 100 for b in after) if after else 0
        hit = next((b[0] for b in after if (b[3] <= st if side > 0 else b[2] >= st)), None)
        at = lambda m: next((b[4] for b in bb if b[0] >= m), bb[-1][4])
        mv = lambda p: round(side * (p / e - 1) * 100, 2)
        out.append({"no": no, "s": s, "d": d, "tier": x.get("tier"), "side": x["side"], "entry_m": em, "entry": e, "stop": st,
                    "vol_x": x.get("vol_x"), "flush_pct": x.get("flush_pct"), "levels": x.get("levels"),
                    "best": round(best, 2), "worst": round(worst, 2),
                    "stop_hit": f"{hit // 60}:{hit % 60:02d}" if hit else None,
                    "p1030": mv(at(630)), "p1100": mv(at(660)), "p1200": mv(at(719)),
                    "static": {k: round(v, 3) for k, v in r["static"].items()},
                    "bars": [[b[0], b[1], b[2], b[3], b[4]] for b in bb],
                    "vwap": [round(v, 3) for v in r["vwap"]], "sd": [round(v, 3) for v in r["sd"]],
                    "cvd": [round(v) for v in r["cvd"]]})
        print(f"  #{no} {x['side']} {s} {x['time']}: best {best:+.2f}%, worst {worst:+.2f}%, stop {'hit ' + out[-1]['stop_hit'] if hit else 'not hit'}")
    (V.OUT_DIR / f"live_review_{d}.json").write_text(json.dumps(out, separators=(",", ":")))


if __name__ == "__main__":
    main()
