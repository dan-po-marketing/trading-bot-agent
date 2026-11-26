"""Probe 2, field meanings only (director, 2026-11-26, before PROTOCOL.md). It reads no price and no outcome.

1. gamma: on which target date did highest-temperature events switch their resolution source from the NOAA timeseries
   page (weather.gov/wrh/timeseries, all observations) to aviationweather.gov METARs (`ids=XXXX`)? Counts per day.
2. aviationweather.gov: the earliest `date` the METAR API still answers (it refused 2026-10-20 in probe 1).
"""
from __future__ import annotations

import re
from collections import Counter
from datetime import date, timedelta

from lab import common as c

c.set_rate("aviationweather.gov", 1.5)   # published limit 100 requests a minute -> 90%


def gamma() -> None:
    d = date(2026, 10, 16)
    while d <= date(2026, 11, 3):
        evs = c.get("https://gamma-api.polymarket.com/events", tag_slug="highest-temperature", closed="true",
                    limit=100, end_date_min=f"{d}T00:00:00Z", end_date_max=f"{d}T23:59:59Z")
        k = Counter()
        for e in evs:
            src = str(e.get("resolutionSource") or "") + " " + " ".join(
                str(m.get("resolutionSource") or "") for m in e.get("markets") or [])
            host = re.search(r"https?://([^/\s]+)", src)
            k[(host.group(1) if host else None) + ("+ids" if re.search(r"ids=([A-Z0-9]{4})", src) else "")
              if host else "none"] += 1
        print(d, len(evs), dict(k))
        d += timedelta(days=1)


def awc() -> None:
    for ds in ("2026-11-04T00:00:00Z", "2026-11-03T00:00:00Z", "2026-11-02T00:00:00Z", "2026-11-01T00:00:00Z",
               "2026-10-31T00:00:00Z", "2026-10-29T00:00:00Z", "2026-10-25T00:00:00Z"):
        try:
            j = c.get("https://aviationweather.gov/api/data/metar", ids="KLGA", format="json", hours=24, date=ds)
            print("awc", ds, "rows", len(j) if isinstance(j, list) else str(j)[:100])
        except Exception as ex:  # noqa: BLE001
            print("awc", ds, "ERR", repr(ex)[:120])


if __name__ == "__main__":
    gamma()
    awc()
