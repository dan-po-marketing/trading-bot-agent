"""Director probe, 2026-11-21 (development only, no outcomes scored): what a weather screen needs.
1. gamma: how closed daily-temperature events look (buckets, prices, tokens, end times), and how to list them.
2. Open-Meteo Single Runs API: one ECMWF IFS run by initialisation time, keyless from a runner?
3. Live CLOB books of open temperature markets: spread and depth by price band (the replay's cost assumption).
"""
from __future__ import annotations

import json
import re
import statistics
import sys
from collections import Counter, defaultdict

from lab import common as c

GAMMA, CLOB = "https://gamma-api.polymarket.com", "https://clob.polymarket.com"


def jl(x):
    return json.loads(x) if isinstance(x, str) else x


def events_probe() -> None:
    for q in ({"tag_slug": "weather"}, {"tag_slug": "temperature"}, {"tag_slug": "daily-temperature"}):
        try:
            r = c.get(f"{GAMMA}/events", closed="true", limit=100, order="endDate", ascending="false", **q)
            sl = [e.get("slug") for e in r]
            print(q, len(r), "temperature:", sum(1 for s in sl if "highest-temperature" in str(s)), sl[:4])
        except Exception as e:  # noqa: BLE001
            print(q, "failed", repr(e)[:150])
    r = c.get(f"{GAMMA}/events", slug="highest-temperature-in-nyc-on-november-15-2026")
    if not r:
        print("no event by slug")
        return
    e = r[0]
    print("event keys:", sorted(e.keys()))
    print({k: e.get(k) for k in ("id", "slug", "title", "startDate", "endDate", "closedTime", "volume", "negRisk",
                                  "tags")})
    for m in e.get("markets", [])[:12]:
        print(" ", m.get("groupItemTitle"), "|", m.get("question")[:70], "| prices", m.get("outcomePrices"),
              "| vol", round(float(m.get("volumeNum") or m.get("volume") or 0)), "| end", m.get("endDate"),
              "| closed", m.get("closedTime"), "| fee", m.get("feeSchedule"), m.get("feeType"))
    print("description:", (e.get("markets", [{}])[0].get("description") or "")[:900])


def single_runs_probe() -> None:
    c.set_rate("single-runs-api.open-meteo.com", 2.0)     # free tier 600 calls/min; stay far below
    c.set_rate("previous-runs-api.open-meteo.com", 2.0)
    for model in ("ecmwf_ifs025", "ecmwf_ifs", "gfs_seamless", "gfs_global"):
        try:
            r = c.get("https://single-runs-api.open-meteo.com/v1/forecast", latitude=40.7769, longitude=-73.8740,
                      hourly="temperature_2m", models=model, run="2026-11-14T00:00", forecast_days=3,
                      temperature_unit="fahrenheit", timezone="America/New_York")
            h = r.get("hourly", {})
            v = h.get("temperature_2m") or []
            print("single run", model, "times", (h.get("time") or [None])[0], "..", (h.get("time") or [None])[-1],
                  "n", len(v), "max day2", max([x for x in v[24:48] if x is not None], default=None))
        except Exception as e:  # noqa: BLE001
            print("single run", model, "failed", repr(e)[:200])
    try:
        r = c.get("https://previous-runs-api.open-meteo.com/v1/forecast", latitude=40.7769, longitude=-73.8740,
                  start_date="2026-09-20", end_date="2026-11-20", hourly="temperature_2m_previous_day1,"
                  "temperature_2m_previous_day2", models="ecmwf_ifs025", temperature_unit="fahrenheit",
                  timezone="America/New_York")
        h = r.get("hourly", {})
        for k in ("temperature_2m_previous_day1", "temperature_2m_previous_day2"):
            v = h.get(k) or []
            print("previous runs ecmwf_ifs025", k, len(v), "non-null", sum(x is not None for x in v))
    except Exception as e:  # noqa: BLE001
        print("previous runs failed", repr(e)[:200])


def books_probe() -> None:
    """Spreads of open temperature markets now: fetch events by slug for the next two days for 12 cities."""
    from datetime import timedelta
    cities = list(json.loads((c.ROOT / "screens/2026-11-19-weather-probe/stations.json").read_text()))
    days = [c.now() + timedelta(days=k) for k in (0, 1, 2)]
    rows = []
    for city in cities:
        for d in days:
            slug = f"highest-temperature-in-{city}-on-{d:%B}-{d.day}-{d.year}".lower()
            try:
                r = c.get(f"{GAMMA}/events", slug=slug)
            except Exception as e:  # noqa: BLE001
                print(slug, repr(e)[:100])
                continue
            if not r:
                continue
            for m in r[0].get("markets", []):
                if m.get("closed"):
                    continue
                tok = (jl(m.get("clobTokenIds")) or [None])[0]
                rows.append((city, d.strftime("%m-%d"), m.get("groupItemTitle"), tok, float(m.get("volumeNum") or 0),
                             m.get("rewardsMaxSpread"), m.get("rewardsMinSize")))
    print("open temperature markets found:", len(rows), "in", len({(r[0], r[1]) for r in rows}), "events")
    stats = defaultdict(list)
    out = []
    for city, day, title, tok, vol, rms, rmin in rows[:600]:
        try:
            b = c.get(f"{CLOB}/book", token_id=tok)
        except Exception as e:  # noqa: BLE001
            continue
        bids = sorted(((float(x["price"]), float(x["size"])) for x in b.get("bids", [])), reverse=True)
        asks = sorted((float(x["price"]), float(x["size"])) for x in b.get("asks", []))
        if not bids or not asks:
            out.append({"city": city, "day": day, "b": title, "bid": None, "ask": asks[0][0] if asks else None})
            continue
        bid, ask = bids[0][0], asks[0][0]
        mid = (bid + ask) / 2
        sp = ask - bid
        depth_ask = sum(p * s for p, s in asks if p <= ask + 0.01)
        band = "<5" if mid < 0.05 else "5-15" if mid < 0.15 else "15-40" if mid < 0.40 else "40-70" if mid < 0.70 \
            else "70-90" if mid < 0.90 else "90+"
        stats[band].append((sp, depth_ask))
        out.append({"city": city, "day": day, "b": title, "bid": bid, "ask": ask, "spread": round(sp, 3),
                    "ask_depth_usd_1c": round(depth_ask, 1), "vol": round(vol), "rewards_max_spread": rms,
                    "tick": b.get("tick_size")})
    for band in ("<5", "5-15", "15-40", "40-70", "70-90", "90+"):
        v = stats.get(band, [])
        if v:
            sps = sorted(x[0] for x in v)
            print(f"band {band:6s} n={len(v):4d} spread median {statistics.median(sps):.3f} "
                  f"p25 {sps[len(sps) // 4]:.3f} p75 {sps[3 * len(sps) // 4]:.3f} "
                  f"ask depth within 1c median ${statistics.median(x[1] for x in v):.0f}")
    print("one-sided books:", sum(1 for o in out if o.get("bid") is None))
    print("ticks:", Counter(o.get("tick") for o in out))
    print("rewards max spread:", Counter(o.get("rewards_max_spread") for o in out).most_common(5))
    (c.ROOT / "screens/2026-11-21-weather-forecast/books-probe.json").write_text(
        json.dumps({"at": c.iso(c.now()), "rows": out}, indent=0))


def books_summary() -> None:
    d = json.loads((c.ROOT / "screens/2026-11-21-weather-forecast/books-probe.json").read_text())
    rows = d["rows"]
    one = [r for r in rows if r.get("bid") is None]
    print("one-sided", len(one), "asks:", Counter(None if r.get("ask") is None else round(r["ask"], 2)
                                                  for r in one).most_common(12))
    print("days all:", Counter(r["day"] for r in rows).most_common(), "one-sided:", Counter(r["day"] for r in one).most_common())
    two = [r for r in rows if r.get("bid") is not None]
    for lo, hi in ((0, 0.05), (0.05, 0.15), (0.15, 0.4), (0.4, 0.7), (0.7, 1.01)):
        x = [r for r in two if lo <= (r["bid"] + r["ask"]) / 2 < hi]
        if x:
            print(f"mid {lo}-{hi}: n {len(x)}, ask depth within 1c median ${statistics.median(r['ask_depth_usd_1c'] for r in x):.0f}, "
                  f"spread mean {statistics.mean(r['spread'] for r in x):.3f}, by day "
                  f"{sorted(Counter(r['day'] for r in x).items())}")
    for day in sorted({r["day"] for r in two}):
        x = [r["spread"] for r in two if r["day"] == day and 0.05 <= (r["bid"] + r["ask"]) / 2 < 0.95]
        if x:
            print(f"day {day}: 5-95c buckets {len(x)}, spread median {statistics.median(x):.3f}, mean {statistics.mean(x):.3f}")


if __name__ == "__main__":
    which = sys.argv[1] if len(sys.argv) > 1 else "all"
    if which == "books_summary":
        books_summary()
    if which == "rules":
        for slug in ("highest-temperature-in-nyc-on-november-15-2026", "highest-temperature-in-london-on-november-15-2026",
                     "highest-temperature-in-tokyo-on-november-15-2026"):
            r = c.get(f"{GAMMA}/events", slug=slug)
            if r:
                m = r[0]["markets"][0]
                print(slug, "| end", r[0].get("endDate"), "| closed", r[0].get("closedTime"), "| n markets",
                      len(r[0]["markets"]), [x.get("groupItemTitle") for x in r[0]["markets"]])
                print((m.get("description") or "")[850:3000])
                print("---")
        r = c.get(f"{GAMMA}/events", tag_slug="highest-temperature", closed="true", limit=100,
                  end_date_min="2026-09-10T00:00:00Z", end_date_max="2026-09-11T00:00:00Z")
        print("tag listing 09-10:", len(r), sorted(str(e.get("slug"))[:60] for e in r)[:60])
    if which in ("events", "all"):
        events_probe()
    if which in ("runs", "all"):
        single_runs_probe()
    if which in ("books", "all"):
        books_probe()
