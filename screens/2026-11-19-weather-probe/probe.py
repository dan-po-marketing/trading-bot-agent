"""Director probe, 2026-11-19 (development only): is a new family "weather markets vs public forecasts" testable?
1. Which cities and how many daily-temperature markets Polymarket closed in the E2 screen's listing (cache, no new calls).
2. Does Open-Meteo's Previous Runs API answer from a runner with point-in-time forecasts (what the model said 1 and 2
   days before), for a resolution station such as New York LaGuardia?"""
from __future__ import annotations

import json
import re
from collections import Counter

from lab import common as c

CACHE = c.ROOT / "experiments" / "E2-endgame-favourites" / "cache" / "screen-2026-11-19"


def main() -> None:
    cities, events, days = Counter(), set(), set()
    for f in sorted(CACHE.glob("list-*.jsonl")):
        for m in c.read_jsonl(f):
            s = str(m.get("slug") or "")
            mm = re.match(r"highest-temperature-in-(.+?)-on-([a-z]+-\d+-\d{4})", s)
            if mm:
                cities[mm.group(1)] += 1
                events.add(m.get("event"))
                days.add(f.name[5:15])
    print(f"temperature markets (final volume >= $1k): {sum(cities.values())} in {len(events)} events over {len(days)} days")
    print("cities:", cities.most_common(40))
    c.set_rate("previous-runs-api.open-meteo.com", 2.0)   # free tier: 600 calls/min, 10,000/day; stay far below
    q = {"latitude": 40.7769, "longitude": -73.8740, "start_date": "2026-11-01", "end_date": "2026-11-03",
         "daily": "temperature_2m_max", "hourly": "temperature_2m,temperature_2m_previous_day1,temperature_2m_previous_day2",
         "temperature_unit": "fahrenheit", "timezone": "America/New_York"}
    try:
        r = c.get("https://previous-runs-api.open-meteo.com/v1/forecast", **q)
        h = r.get("hourly", {})
        print("previous-runs keys:", sorted(h.keys()))
        for k in ("temperature_2m", "temperature_2m_previous_day1", "temperature_2m_previous_day2"):
            v = [x for x in (h.get(k) or []) if x is not None]
            print(f"  {k}: {len(v)} values, max over the 3 days {max(v) if v else None}")
    except Exception as e:  # noqa: BLE001
        print("previous-runs API failed:", repr(e)[:200])
    c.set_rate("ensemble-api.open-meteo.com", 2.0)
    try:
        r = c.get("https://ensemble-api.open-meteo.com/v1/ensemble", latitude=40.7769, longitude=-73.8740,
                  hourly="temperature_2m", models="ecmwf_ifs025", forecast_days=2, temperature_unit="fahrenheit")
        print("ensemble API (live only):", len([k for k in r.get("hourly", {}) if k.startswith("temperature_2m")]), "members")
    except Exception as e:  # noqa: BLE001
        print("ensemble API failed:", repr(e)[:200])


if __name__ == "__main__":
    main()
