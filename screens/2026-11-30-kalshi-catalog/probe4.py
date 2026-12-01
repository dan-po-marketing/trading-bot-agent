"""Director probe 4, 2026-11-30 (coverage only): can settled events be listed without parlays (`/events` with
`mve_filter=exclude`), and do event rows carry the series and category? One day of closes, counts only."""
from __future__ import annotations

import time
from collections import Counter
from datetime import datetime, timezone

from lab import common as c

K = "https://api.elections.kalshi.com/trade-api/v2"
A = int(datetime(2026, 11, 25, tzinfo=timezone.utc).timestamp())
B = int(datetime(2026, 11, 26, tzinfo=timezone.utc).timestamp())


def main() -> None:
    t0 = time.monotonic()
    evs, cursor, pages = [], None, 0
    for _ in range(200):
        q = {"status": "settled", "limit": 200, "min_close_ts": A, "max_close_ts": B, "mve_filter": "exclude"}
        if cursor:
            q["cursor"] = cursor
        r = c.get(f"{K}/events", **q)
        pages += 1
        evs += r.get("events", [])
        cursor = r.get("cursor")
        if not cursor or not r.get("events"):
            break
    print(f"events closing 11-25: {len(evs)} in {pages} pages, {time.monotonic() - t0:.0f} s;"
          f" KXMVE: {sum(1 for e in evs if e.get('event_ticker', '').startswith('KXMVE'))}")
    if evs:
        print("event fields:", sorted(evs[0].keys()))
        print("by category:", dict(Counter(e.get("category") for e in evs).most_common()))
        print("series:", len({e.get("series_ticker") for e in evs}))


if __name__ == "__main__":
    main()
