"""Peek 2026-11-29 (director, slot-free run): the structure of the Mac fetcher's Binance option records.

Coverage only: record times, row counts, field names, underlyings and expiries. No volatility or price is printed.

    .venv/bin/python -I lab/tick.py --run screens 2026-11-29-binance-options-level/peek.py
"""
from __future__ import annotations

from collections import Counter

from lab import mac

for eid in ("binance-options-info", "binance-options-mark", "binance-options-ticker"):
    recs = list(mac.records(eid))
    print(f"=== {eid}: {len(recs)} records, fetched_at {[r['fetched_at'][11:16] for r in recs]}")
    last = recs[-1]
    rows = last["rows"]
    print("  record keys:", [k for k in last if k not in ("rows", "data")])
    if isinstance(rows, dict):
        print("  rows is a dict with keys:", list(rows)[:20])
        for k, v in rows.items():
            if isinstance(v, list) and v and isinstance(v[0], dict):
                print(f"  {k}: {len(v)} rows; fields {list(v[0])}")
    else:
        print(f"  {len(rows)} rows; fields {list(rows[0])}")
        syms = [r.get("symbol", "") for r in rows]
        und = Counter(s.split("-")[0] for s in syms)
        exp = Counter(s.split("-")[1] for s in syms if s.count("-") >= 3)
        print("  underlyings:", dict(und))
        print("  expiries:", dict(sorted(exp.items())))
