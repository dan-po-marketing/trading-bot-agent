"""Director prep for family O, 2026-11-19 (development only, no outcomes looked at): the resolution station of each
city's daily-temperature markets, read from one market's description per city, with the station's coordinates from
the public OurAirports list when the station is an airport. Writes stations.json in this folder for the next screen."""
from __future__ import annotations

import csv
import io
import json
import re

from lab import common as c

GAMMA = "https://gamma-api.polymarket.com"
CACHE = c.ROOT / "experiments" / "E2-endgame-favourites" / "cache" / "screen-2026-11-19"
HERE = c.ROOT / "screens" / "2026-11-19-weather-probe"


def main() -> None:
    one = {}
    for f in sorted(CACHE.glob("list-*.jsonl"), reverse=True):
        for m in c.read_jsonl(f):
            mm = re.match(r"highest-temperature-in-(.+?)-on-", str(m.get("slug") or ""))
            if mm and mm.group(1) not in one:
                one[mm.group(1)] = m["id"]
    c.set_rate("davidmegginson.github.io", 0.4)
    try:
        rows = csv.DictReader(io.StringIO(c.get_text("https://davidmegginson.github.io/ourairports-data/airports.csv")))
        apt = {r["ident"]: (float(r["latitude_deg"]), float(r["longitude_deg"]), r["name"]) for r in rows}
    except Exception as e:  # noqa: BLE001
        print("OurAirports failed:", repr(e)[:150])
        apt = {}
    out = {}
    for city, mid in sorted(one.items()):
        g = c.get(f"{GAMMA}/markets", id=mid, closed="true")
        d = (g[0].get("description") or "") if g else ""
        src = str(g[0].get("resolutionSource") or "") if g else ""
        # resolution: the highest METAR temperature at an airport, e.g. "LaGuardia Airport (KLGA)",
        # resolutionSource "https://aviationweather.gov/api/data/metar?ids=KLGA&..." (probe 2026-11-19)
        code = re.search(r"ids=([A-Z0-9]{4})", src) or re.search(r"\(([A-Z][A-Z0-9]{3})\)", d)
        icao = code.group(1) if code else None
        url = re.search(r"https?://\S+", src)
        unit = "F" if re.search(r"°F|Fahrenheit", d) else "C" if re.search(r"°C|Celsius", d) else None
        out[city] = {"icao": icao, "lat_lon": apt.get(icao, (None, None, None))[:2] if icao else None,
                     "airport": apt.get(icao, (None, None, None))[2] if icao else None, "unit": unit,
                     "source_url": url.group(0).rstrip(".,)") if url else None, "example_market": mid}
        print(f"{city:16s} {icao} {out[city]['lat_lon']} {unit} {out[city]['airport']}")
    (HERE / "stations.json").write_text(json.dumps(out, indent=1, ensure_ascii=False))
    print(f"{len(out)} cities, {sum(1 for v in out.values() if v['lat_lon'])} with coordinates")


if __name__ == "__main__":
    main()
