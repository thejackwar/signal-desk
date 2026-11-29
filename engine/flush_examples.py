"""Chart data for the S&P 500 flush + CVD turn scan (v3): the last N sessions with setups.

Reads research/vwapcvd/flush_scan_v3/trades.json, fetches each trade's 1-minute bars (and the previous day's, for
the levels) and writes research/vwapcvd/flush_scan_v3/examples.json (not the website).

    python engine/flush_examples.py 10      # needs ALPACA_KEY_ID / ALPACA_SECRET_KEY
"""
from __future__ import annotations

import json
import sys
from collections import defaultdict
from pathlib import Path

sys.path.insert(0, str(Path(__file__).resolve().parent))
import flush_turn as F  # noqa: E402
import vwap_cvd as V  # noqa: E402

D = V.OUT_DIR / "flush_scan_v3"


def main(n_days: int) -> None:
    trades = json.loads((D / "trades.json").read_text())
    by = defaultdict(list)
    for t in trades:
        by[t["d"]].append(t)
    days = sorted(by)[-n_days:]
    all_days = V.trading_days()
    cache = V.load_cache()
    out = []
    for d in days:
        syms = sorted({t["s"] for t in by[d]})
        bars = V.day_bars(syms, d)
        prev = V.day_bars(syms, all_days[all_days.index(d) - 1])
        for t in sorted(by[d], key=lambda t: t["entry_m"]):
            bb = bars.get(t["s"], [])
            r = F.run_day(bb, cache.get(f"{t['s']}|{d}", {}), prev.get(t["s"], []))
            xi = next((i for i, b in enumerate(bb) if b[0] >= t["exit_m"]), len(bb) - 1)
            last = max(min(len(bb), xi + 25), 90)
            out.append({"d": d, "trade": t, "static": {k: round(v, 3) for k, v in r["static"].items()},
                        "bars": [[b[0], b[1], b[2], b[3], b[4]] for b in bb[:last]],
                        "vwap": [round(x, 3) for x in r["vwap"][:last]], "sd": [round(x, 3) for x in r["sd"][:last]],
                        "cvd": [round(x) for x in r["cvd"][:last]]})
        print(f"  {d}: {len(by[d])} trades", flush=True)
    (D / "examples.json").write_text(json.dumps(out, separators=(",", ":")))


if __name__ == "__main__":
    main(int(sys.argv[1]))
