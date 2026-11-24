"""Field-meaning probe for screen 2026-11-24 (director). Scores nothing: it reads the METAR archive's format for two
stations on one day, the reach of aviationweather.gov, and the timing fields and resolution text of ONE closed
daily-temperature event. No bucket outcome is compared with any observation here.

    .venv/bin/python -I lab/tick.py --run screens 2026-11-24-dead-buckets/probe.py
"""
from __future__ import annotations

import json

from lab import common as c

GAMMA = "https://gamma-api.polymarket.com"
IEM = "https://mesonet.agron.iastate.edu/cgi-bin/request/asos.py"


def iem(station: str) -> None:
    try:
        txt = c.get_text(IEM, station=station, data="metar", year1=2026, month1=11, day1=1, year2=2026, month2=11,
                         day2=2, tz="Etc/UTC", format="onlycomma", latlon="no", missing="M", report_type="3")
        lines = txt.splitlines()
        print(f"IEM {station}: {len(lines)} lines; head:", lines[:3], "tail:", lines[-1:])
    except Exception as e:  # noqa: BLE001
        print(f"IEM {station} failed: {e!r}"[:300])


def main() -> None:
    for s in ("EHAM", "KLGA", "LGA"):
        iem(s)
    for q in ({"ids": "EHAM", "format": "json", "hours": 2},
              {"ids": "EHAM", "format": "json", "hours": 2, "date": "2026-11-01T12:00:00Z"}):
        try:
            r = c.get("https://aviationweather.gov/api/data/metar", **q)
            print("AWC", q, "->", len(r), "rows;", json.dumps(r[:1])[:400] if r else "")
        except Exception as e:  # noqa: BLE001
            print("AWC", q, "failed", repr(e)[:200])
    evs = c.get(f"{GAMMA}/events", tag_slug="highest-temperature", closed="true", limit=1,
                end_date_min="2026-11-02T00:00:00Z", end_date_max="2026-11-02T23:59:59Z")
    if evs:
        e = evs[0]
        print("event keys:", sorted(k for k in e if k != "markets"))
        print({k: e.get(k) for k in ("slug", "endDate", "closedTime", "startDate", "creationDate")})
        m = (e.get("markets") or [{}])[0]
        print("market keys:", sorted(m))
        print({k: m.get(k) for k in ("groupItemTitle", "endDate", "closedTime", "umaEndDate", "umaResolutionStatus",
                                     "resolutionSource", "orderPriceMinTickSize", "acceptingOrders",
                                     "acceptingOrdersTimestamp")})
        print("description:", (m.get("description") or "")[:1500])


if __name__ == "__main__":
    main()
