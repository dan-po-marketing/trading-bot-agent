"""Ops count for screen 32's candle fix (not a screen, no rule replayed).

Counts matched games whose Kalshi close comes before the candle window's start (ESPN start + 30 minutes), by series
and ESPN start date (UTC), with their close times. Reads only listing times from games.json.gz: no price, no score,
no result."""
from __future__ import annotations

import gzip
import json
from collections import Counter

from lab import common as c

SCR = c.ROOT / "screens" / "2026-12-05-kalshi-late-leader"


def main() -> None:
    games = json.loads(gzip.decompress((SCR / "work" / "games.json.gz").read_bytes()))
    by, closes = Counter(), Counter()
    for g in games:
        if not g.get("start"):
            continue
        end = g["close"] + 120
        start = max(c.parse(g["start"]).timestamp() + 1800, end - 8 * 3600)
        start -= start % 60
        if start >= end:
            by[f"{g['series']} {g['start'][:10]}"] += 1
            closes[c.iso(g["close"])] += 1
    print(json.dumps({"games": sum(by.values()), "by_series_start_date_utc": dict(sorted(by.items())),
                      "closes": dict(sorted(closes.items()))}, indent=1))


if __name__ == "__main__":
    main()
