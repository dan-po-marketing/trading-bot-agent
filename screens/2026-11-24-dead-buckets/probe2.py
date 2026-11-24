"""Field-meaning probe 2 (director, 2026-11-24): the rest of one market's resolution text (date convention, rounding),
one US (°F) market's text, and whether IEM's archive keeps half-hourly routine reports (EHAM issues them at :25 and
:55). Scores nothing.
"""
from __future__ import annotations

from lab import common as c

GAMMA = "https://gamma-api.polymarket.com"
IEM = "https://mesonet.agron.iastate.edu/cgi-bin/request/asos.py"


def main() -> None:
    for slug_day, n in (("2026-11-02", 1),):
        evs = c.get(f"{GAMMA}/events", tag_slug="highest-temperature", closed="true", limit=60,
                    end_date_min=f"{slug_day}T00:00:00Z", end_date_max=f"{slug_day}T23:59:59Z")
        print("events that day:", len(evs))
        shown_c = shown_f = False
        for e in evs:
            m = (e.get("markets") or [{}])[0]
            d = m.get("description") or ""
            is_f = "Fahrenheit" in d or "°F" in d
            if (is_f and not shown_f) or (not is_f and not shown_c):
                print("=====", e.get("slug"), "closedTime", e.get("closedTime"), "automaticallyResolved",
                      e.get("automaticallyResolved"))
                print(d[1300:3600])
                print("titles:", [x.get("groupItemTitle") for x in e.get("markets") or []])
                shown_f |= is_f
                shown_c |= not is_f
            if shown_c and shown_f:
                break
    for rt in ("1", "2", "3", "4"):
        try:
            txt = c.get_text(IEM, station="EHAM", data="metar", year1=2026, month1=11, day1=1, year2=2026, month2=11,
                             day2=1, tz="Etc/UTC", format="onlycomma", latlon="no", missing="M", report_type=rt)
            ls = txt.splitlines()
            print(f"IEM EHAM report_type={rt}: {len(ls) - 1} rows; times:", [x.split(',')[1][-5:] for x in ls[1:8]])
        except Exception as e:  # noqa: BLE001
            print(f"IEM report_type={rt} failed: {e!r}"[:200])


if __name__ == "__main__":
    main()
