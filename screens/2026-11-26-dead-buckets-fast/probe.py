"""Probe, field meanings only (director, 2026-11-26, before PROTOCOL.md). It reads no price and no outcome.

1. aviationweather.gov METAR JSON: which fields exist (receiptTime?), how far back it reaches, and the delay from a
   report's time stamp to its receipt, for three stations.
2. gamma: October highest-temperature events: do they name a station (`ids=XXXX`) in resolutionSource, and what does
   the description say about the source and rounding (text only).
3. IEM: which report types it serves for one half-hourly station (EHAM) on one October day.
"""
from __future__ import annotations

import json
import re
from collections import Counter
from datetime import datetime, timezone

from lab import common as c

AWC = "https://aviationweather.gov/api/data/metar"
# aviationweather.gov Data API: published limit 100 requests a minute (aviationweather.gov/data/api, "Usage") ->
# 1.5/s is 90% of it.
c.set_rate("aviationweather.gov", 1.5)


def awc() -> None:
    for st in ("KLGA", "EGLC", "RJTT"):
        for kw in ({"hours": 24}, {"hours": 400}, {"hours": 24, "date": "2026-11-05T00:00:00Z"},
                   {"hours": 24, "date": "2026-10-20T00:00:00Z"}):
            try:
                j = c.get(AWC, ids=st, format="json", **kw)
            except Exception as ex:  # noqa: BLE001
                print(st, kw, "ERR", repr(ex)[:200])
                continue
            if not isinstance(j, list) or not j:
                print(st, kw, "empty", str(j)[:200])
                continue
            keys = sorted(j[0].keys())
            obs = sorted(int(r.get("obsTime") or 0) for r in j)
            print(st, kw, "rows", len(j), "first obs", c.iso(obs[0]), "last obs", c.iso(obs[-1]))
            if kw == {"hours": 24}:
                print("  keys:", keys)
                print("  sample:", {k: j[0].get(k) for k in ("receiptTime", "obsTime", "reportTime", "metarType",
                                                             "rawOb")})
            lags = []
            types = Counter()
            for r in j:
                types[r.get("metarType")] += 1
                rt = r.get("receiptTime")
                if rt and r.get("obsTime"):
                    try:
                        t = datetime.strptime(rt[:19], "%Y-%m-%d %H:%M:%S").replace(tzinfo=timezone.utc).timestamp()
                    except ValueError:
                        try:
                            t = c.parse(rt).timestamp()
                        except Exception:  # noqa: BLE001
                            continue
                    lags.append(t - int(r["obsTime"]))
            lags.sort()
            if lags:
                q = lambda p: lags[min(len(lags) - 1, int(p * len(lags)))]  # noqa: E731
                print(f"  types {dict(types)}; receipt - obs seconds: min {lags[0]:.0f} p10 {q(.1):.0f} "
                      f"p50 {q(.5):.0f} p90 {q(.9):.0f} max {lags[-1]:.0f}")


def gamma() -> None:
    d = "2026-10-15"
    evs = c.get("https://gamma-api.polymarket.com/events", tag_slug="highest-temperature", closed="true", limit=100,
                end_date_min=f"{d}T00:00:00Z", end_date_max=f"{d}T23:59:59Z")
    print("gamma events ending", d, len(evs))
    srcs = Counter()
    for e in evs:
        src = str(e.get("resolutionSource") or "") + " " + " ".join(
            str(m.get("resolutionSource") or "") for m in e.get("markets") or [])
        st = re.search(r"ids=([A-Z0-9]{4})", src)
        host = re.search(r"https?://([^/\s]+)", src)
        srcs[(host.group(1) if host else None, bool(st))] += 1
    print("  source hosts (host, has ids=):", dict(srcs))
    if evs:
        e = evs[0]
        print("  slug", e.get("slug"), "closedTime", e.get("closedTime"), "endDate", e.get("endDate"))
        desc = str(e.get("description") or "")
        print("  description:", desc[:1500].replace("\n", " "))
        m = (e.get("markets") or [{}])[0]
        print("  market keys:", sorted(m.keys())[:80])
        print("  feeSchedule:", m.get("feeSchedule"), "tick", m.get("orderPriceMinTickSize"))


def iem() -> None:
    url = "https://mesonet.agron.iastate.edu/cgi-bin/request/asos.py"
    for rt in ("1", "2", "3", "4"):
        try:
            txt = c.get_text(url, station="EHAM", data="metar", year1=2026, month1=10, day1=15, year2=2026,
                             month2=10, day2=16, tz="Etc/UTC", format="onlycomma", latlon="no", missing="M",
                             report_type=rt)
        except Exception as ex:  # noqa: BLE001
            print("iem", rt, "ERR", repr(ex)[:150])
            continue
        lines = txt.splitlines()
        mins = Counter(line.split(",")[1][-2:] for line in lines[1:] if "," in line)
        print(f"iem report_type={rt}: {len(lines) - 1} rows; minutes {dict(mins)}; first {lines[1][:90] if len(lines) > 1 else ''}")


if __name__ == "__main__":
    awc()
    gamma()
    iem()
