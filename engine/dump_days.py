"""Save one stock's 1-minute candles with VWAP, its sigma and bid/ask CVD for some mornings (research/turns/).
Request: research/turns/request.json {"sym": "SNDK", "dates": ["2026-11-30", ...]}. 09:30-11:31 New York CVD, candles to 12:30.
Output: research/turns/<SYM>_<DATE>.json  [[minute, o, h, l, c, v, vwap, sigma, cvd], ...]"""
import json
import sys
from pathlib import Path

sys.path.insert(0, str(Path(__file__).resolve().parent))
import vwap_cvd as V  # noqa: E402
import trend_scout as T  # noqa: E402

OUT = Path(__file__).resolve().parent.parent / "research" / "turns"
req = json.loads((OUT / "request.json").read_text())
sym = req["sym"].upper()
for d in req["dates"]:
    bb = [b for b in V.day_bars([sym], d).get(sym, []) if b[0] <= 750]
    if not bb:
        print(d, "no data"); continue
    cv = V.day_cvd(sym.replace("-", "."), d, "11:31", "09:30")
    vw, sd = T.vw_sd(bb)
    cum, rows = 0.0, []
    for b, w, s in zip(bb, vw, sd):
        cum += cv.get(b[0], 0.0)
        rows.append([b[0], b[1], b[2], b[3], b[4], int(b[5]), round(w, 4), round(s, 4), round(cum)])
    (OUT / f"{sym}_{d}.json").write_text(json.dumps(rows))
    print(d, len(rows), "bars")
