"""Does gamma /markets honour start_date_min/max? Prints the startDate of a few rows for a 1-hour window, and the
row count of one page. Shape only: no price, no outcome.
Run: .venv/bin/python -I lab/tick.py --run screens 2026-12-03-notes-map-review/check_filter.py
"""
from datetime import timedelta

from lab import common as c

GAMMA = "https://gamma-api.polymarket.com/markets"


def main() -> None:
    b = c.now().replace(minute=0, second=0, microsecond=0) - timedelta(hours=24)
    a = b - timedelta(hours=1)
    for closed in ("false", "true"):
        rows = c.get(GAMMA, start_date_min=c.iso(a), start_date_max=c.iso(b), closed=closed, limit=100, offset=0)
        starts = sorted((r.get("startDate") or "")[:19] for r in rows)
        print(closed, len(rows), "first", starts[:3], "last", starts[-3:])
        rows = c.get(GAMMA, start_date_min=c.iso(a), start_date_max=c.iso(b), closed=closed, limit=100, offset=2000)
        print(closed, "offset 2000 rows:", len(rows))


if __name__ == "__main__":
    main()
