#!/usr/bin/env python3
"""Turn run_days.txt into the list of sessions to analyse.

Lines:  YYYY-MM-DD                    -> that session
        range YYYY-MM-DD YYYY-MM-DD   -> every FULL session (16:00 close) in between, from Alpaca's market calendar
        # ...                         -> comment
Sessions that already have days/metrics_<date>.csv are skipped (reused by the study job).
Prints a JSON list (max 250 — GitHub's matrix limit is 256)."""
import json, os, re, sys
import requests

here = os.path.dirname(os.path.abspath(__file__))
key = os.getenv("ALPACA_API_KEY"); sec = os.getenv("ALPACA_SECRET_KEY")
H = {"APCA-API-KEY-ID": key or "", "APCA-API-SECRET-KEY": sec or ""}


def calendar(start, end):
    for base in ("https://api.alpaca.markets", "https://paper-api.alpaca.markets"):
        r = requests.get(f"{base}/v2/calendar", params={"start": start, "end": end}, headers=H, timeout=30)
        if r.ok:
            return [d["date"] for d in r.json() if d["close"] == "16:00"]
    sys.exit(f"calendar failed: {r.status_code} {r.text[:200]}")


days = []
for line in open(os.path.join(here, "run_days.txt")):
    line = line.strip()
    if not line or line.startswith("#"): continue
    m = re.match(r"range\s+(\d{4}-\d{2}-\d{2})\s+(\d{4}-\d{2}-\d{2})", line)
    if m: days += calendar(m.group(1), m.group(2))
    elif re.match(r"\d{4}-\d{2}-\d{2}$", line): days.append(line)
done = {f[8:18] for f in os.listdir(os.path.join(here, "days"))} if os.path.isdir(os.path.join(here, "days")) else set()
todo = sorted(set(days) - done)
print(f"{len(set(days))} sessions requested, {len(set(days) & done)} already done, {len(todo)} to run", file=sys.stderr)
print(json.dumps(todo[-250:]))
