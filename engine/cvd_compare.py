"""CVD check against ATAS: one stock, one morning, several ways of deciding buy/sell.

Why: ATAS (dxFeed data) splits each stock trade into buy or sell by comparing it with the bid and ask at
that moment. engine/vwap_cvd.py used the tick rule. This computes the same morning both ways (and a few
variants) so the curves can be laid over the ATAS chart before the backtest switches method.

Variants (CVD = running sum of buy volume - sell volume from 09:30 New York):
  tick_lit      tick rule, lit exchanges only, auction / odd prints skipped (what vwap_cvd.py did)
  quote_lit     Lee-Ready: at/above ask = buy, at/below bid = sell, inside the spread by the midpoint,
                exactly at the midpoint by the tick rule. Lit exchanges only, odd prints skipped
  quote_all     Lee-Ready on every print, off-exchange (dark pools, wholesalers) included
  strict_all    only prints at/through the bid or ask count; inside-spread prints are left out

    python engine/cvd_compare.py SNDK 2026-11-27 [12:30]   # optional end time; needs ALPACA_KEY_ID / ALPACA_SECRET_KEY (SIP plan)
Prints one line "CVDJSON {...}" with per-minute values.
"""
from __future__ import annotations

import bisect
import json
import sys
from collections import defaultdict

sys.path.insert(0, __file__.rsplit("/", 1)[0])
from vwap_cvd import SKIP_COND, minute, paged, utc  # noqa: E402

START, END = "09:30", "11:31"


def main(sym: str, d: str, end: str = END) -> None:
    global END
    END = end
    trades = paged("trades", "trades", {"symbols": sym, "start": utc(d, START), "end": utc(d, END),
                                        "limit": "10000", "feed": "sip"}).get(sym, [])
    quotes = paged("quotes", "quotes", {"symbols": sym, "start": utc(d, "09:29"), "end": utc(d, END),
                                        "limit": "10000", "feed": "sip"}).get(sym, [])
    qt, qb, qa = [], [], []
    for q in quotes:
        b, a = q.get("bp") or 0, q.get("ap") or 0
        if b > 0 and a > 0 and a >= b:
            qt.append(q["t"]); qb.append(b); qa.append(a)
    print(f"{sym} {d}: {len(trades)} trades, {len(quotes)} quotes ({len(qt)} usable)")

    V = ["tick_lit", "quote_lit", "quote_all", "strict_all"]
    delta = {v: defaultdict(float) for v in V}
    vol, vol_lit = defaultdict(float), defaultdict(float)
    last = {"lit": None, "all": None}
    side_tick = {"lit": 0, "all": 0}
    n_inside = n_mid = 0
    for tr in trades:
        t, p, sz = tr["t"], tr["p"], tr["s"]
        m = minute(t)[1]
        vol[m] += sz
        odd = bool(SKIP_COND & set(tr.get("c") or []))
        lit = tr.get("x") != "D" and not odd
        # tick rule state, per stream
        for k, use in (("lit", lit), ("all", not odd)):
            if not use:
                continue
            if last[k] is not None and p != last[k]:
                side_tick[k] = 1 if p > last[k] else -1
            last[k] = p
        if odd:
            continue
        if lit:
            vol_lit[m] += sz
            if side_tick["lit"]:
                delta["tick_lit"][m] += side_tick["lit"] * sz
        i = bisect.bisect_right(qt, t) - 1
        if i < 0:
            continue
        b, a = qb[i], qa[i]
        if p >= a:
            strict = lr = 1
        elif p <= b:
            strict = lr = -1
        else:
            strict = 0
            n_inside += 1
            mid = (a + b) / 2
            if p > mid:
                lr = 1
            elif p < mid:
                lr = -1
            else:
                n_mid += 1
                lr = side_tick["all"]
        if lit:
            delta["quote_lit"][m] += lr * sz
        delta["quote_all"][m] += lr * sz
        delta["strict_all"][m] += strict * sz

    mins = sorted(vol)
    out = {"sym": sym, "date": d, "minutes": [f"{m // 60:02d}:{m % 60:02d}" for m in mins],
           "volume": [vol[m] for m in mins], "volume_lit": [vol_lit[m] for m in mins],
           "inside_spread_prints": n_inside, "at_mid_prints": n_mid, "trades": len(trades)}
    for v in V:
        c, cum = 0.0, []
        for m in mins:
            c += delta[v][m]
            cum.append(round(c))
        out[v] = cum
    print("CVDJSON " + json.dumps(out))


if __name__ == "__main__":
    main(sys.argv[1], sys.argv[2], *(sys.argv[3:4]))
