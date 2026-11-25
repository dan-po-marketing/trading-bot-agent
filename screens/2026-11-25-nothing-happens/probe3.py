"""Probe 3 for screen S = 15: field names of gamma /markets rows (event id, tags) and the row count of one 6-hour
slice, for markets whose scheduled end is 2026-06-20 (before any window). No outcome or price is printed.

    --run screens 2026-11-25-nothing-happens/probe3.py
"""
from __future__ import annotations

from collections import Counter

from lab import common as c

GAMMA = "https://gamma-api.polymarket.com"


def main():
    n, keys, evk, sports, updown = 0, Counter(), Counter(), 0, 0
    for page in range(21):
        r = c.get(f"{GAMMA}/markets", closed="true", limit=100, offset=page * 100, volume_num_min=1000,
                  end_date_min="2026-06-20T00:00:00Z", end_date_max="2026-06-20T05:59:59Z")
        n += len(r)
        for m in r:
            keys.update(m.keys())
            for e in m.get("events") or []:
                evk.update(e.keys())
            sports += bool(m.get("sportsMarketType") or m.get("gameId"))
            updown += "up or down" in (m.get("question") or "").lower()
        if len(r) < 100:
            break
    print("rows in 6 h:", n, "sports:", sports, "up/down:", updown)
    print("market keys with 'event' or 'tag':", [k for k in keys if "event" in k.lower() or "tag" in k.lower()])
    print("nested event keys:", sorted(evk))


if __name__ == "__main__":
    main()
