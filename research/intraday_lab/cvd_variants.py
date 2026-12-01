#!/usr/bin/env python3
"""NVDA 30 Nov 2026, 09:30-11:45: per-minute delta under several trade-classification rules, to see which one matches
ATAS (dxFeed) CVD. Writes cvd_variants.json."""
import json, os, sys
HERE = os.path.dirname(os.path.abspath(__file__)); sys.path.insert(0, os.path.join(HERE, "..", "session_anatomy"))
from analyze_session import Alpaca, SKIP_COND
api = Alpaca()
SYM, S, E = os.getenv("SYM", "NVDA"), "2026-11-30T14:30:00Z", "2026-11-30T16:45:00Z"
def nt(t):
    if len(t) == 30: return t
    b, f = t[:19], (t[20:-1] if "." in t else ""); return b + "." + f.ljust(9, "0") + "Z"
Q = [(nt(q["t"]), q["bp"], q["ap"]) for pg in api.pages(f"/v2/stocks/{SYM}/quotes", {"start": "2026-11-30T14:29:00Z", "end": E, "feed": "sip"}, "quotes")
     for q in pg if q.get("bp", 0) > 0 and q.get("ap", 0) >= q.get("bp", 0)]
print("quotes", len(Q), flush=True)
V = {k: {} for k in ["quote_excl_mid", "quote_mid_tick", "tick", "quote_excl_mid_lit", "quote_mid_tick_lit", "quote_excl_mid_with_oddlots_auctions"]}
qi, bid, ask, last, ls, n = 0, 0, 0, None, 1, 0
for pg in api.pages(f"/v2/stocks/{SYM}/trades", {"start": S, "end": E, "feed": "sip"}, "trades"):
    for t in pg:
        tt = nt(t["t"])
        while qi < len(Q) and Q[qi][0] < tt: bid, ask = Q[qi][1], Q[qi][2]; qi += 1
        p, sz, c, x = t["p"], t["s"], set(t.get("c") or []), t.get("x")
        m = tt[:16]; n += 1
        if last is not None: ls = 1 if p > last else -1 if p < last else ls
        last = p
        q = 1 if p >= ask else -1 if p <= bid else 0
        add = lambda k, s: V[k].__setitem__(m, V[k].get(m, 0) + s * sz)
        if ask: add("quote_excl_mid_with_oddlots_auctions", q)
        if c & SKIP_COND: continue
        add("tick", ls)
        if not ask: continue
        add("quote_excl_mid", q); add("quote_mid_tick", q or ls)
        if x != "D": add("quote_excl_mid_lit", q); add("quote_mid_tick_lit", q or ls)
print("trades", n)
json.dump(V, open(os.path.join(HERE, "cvd_variants.json"), "w"))
