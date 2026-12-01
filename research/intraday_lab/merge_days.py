#!/usr/bin/env python3
"""Merge day_*.parquet into data/YYYY-MM.parquet (keeps already-committed months, replaces days present in input)."""
import glob, os, sys
import pandas as pd
src, dst = sys.argv[1], sys.argv[2]
os.makedirs(dst, exist_ok=True)
files = sorted(glob.glob(os.path.join(src, "**", "day_*.parquet"), recursive=True))
by_month = {}
for f in files:
    by_month.setdefault(os.path.basename(f)[4:11], []).append(f)
for m, fs in sorted(by_month.items()):
    new = pd.concat([pd.read_parquet(f) for f in fs], ignore_index=True)
    out = os.path.join(dst, f"{m}.parquet")
    if os.path.exists(out):
        old = pd.read_parquet(out); new = pd.concat([old[~old.date.isin(new.date.unique())], new], ignore_index=True)
    new.sort_values(["date", "sym", "ts"]).to_parquet(out, index=False, compression="zstd")
    print(m, len(fs), "days", len(new), "rows", f"{os.path.getsize(out) / 1e6:.1f} MB")
