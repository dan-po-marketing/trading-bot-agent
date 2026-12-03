"""Coverage probe 2 for the TSA weekly screen: data formats only.

- Kalshi candles: the field names inside `yes_bid` / `yes_ask` and the Python type of each value (no value), on the
  historical route (one 2021 and one 2025 market) and the live route (one market settled after the cutoff).
- tsa.gov yearly tables: the header cells' text (digits masked) and the number of cells per row. No passenger number.
- Kalshi listing: how many rules texts name the week-ending date (regex hit count), and how many markets carry a
  result at all (not which result).

Output: work/probe2.json.
Run: .venv/bin/python -I lab/tick.py --run screens 2026-12-03-tsa-weekly/probe2.py
"""
from __future__ import annotations

import json
import re
from collections import Counter

from lab import common as c

HERE = c.ROOT / "screens" / "2026-12-03-tsa-weekly"
K = "https://api.elections.kalshi.com/trade-api/v2"
# Kalshi basic tier: 20 reads a second published (docs.kalshi.com); 3.5 a second as in probe.py.
c.set_rate("api.elections.kalshi.com", 3.5)
c.set_rate("www.tsa.gov", 1.0)   # no published limit; a handful of pages
WEEK = re.compile(r"week ending ([A-Z][a-z]+ \d{1,2}, \d{4})")


def shape(route: str, tk: str, a: int, b: int) -> dict:
    url = (f"{K}/historical/markets/{tk}/candlesticks" if route == "historical"
           else f"{K}/series/KXTSAW/markets/{tk}/candlesticks")
    try:
        cs = c.get(url, start_ts=a, end_ts=b, period_interval=60).get("candlesticks") or []
    except Exception as e:  # noqa: BLE001
        return {"error": repr(e)[:120]}
    out = {"n": len(cs)}
    if cs:
        cd = cs[0]
        out["top_types"] = {k: type(v).__name__ for k, v in cd.items()}
        for side in ("yes_bid", "yes_ask", "price"):
            d = cd.get(side)
            if isinstance(d, dict):
                out[side] = {k: type(v).__name__ for k, v in d.items()}
        # how often each side's close is missing (None or empty), counts only
        for side in ("yes_bid", "yes_ask"):
            miss = 0
            for x in cs:
                d = x.get(side) or {}
                v = d.get("close_dollars", d.get("close"))
                miss += v in (None, "")
            out[f"{side}_close_missing"] = miss
    return out


def main() -> None:
    res = {}
    rows = {}
    for route, extra in (("markets", {"status": "settled"}), ("historical/markets", {})):
        cur = None
        for _ in range(40):
            q = {"series_ticker": "KXTSAW", "limit": 1000, **extra}
            if cur:
                q["cursor"] = cur
            j = c.get(f"{K}/{route}", **q)
            for m in j.get("markets") or []:
                rows.setdefault(m["ticker"], {"route": route, "event": m.get("event_ticker"),
                                              "open": m.get("open_time"), "close": m.get("close_time"),
                                              "rules": m.get("rules_primary") or "",
                                              "has_result": m.get("result") not in (None, "")})
            cur = j.get("cursor")
            if not cur or not j.get("markets"):
                break
    res["listing"] = {"markets": len(rows), "by_route": dict(Counter(r["route"] for r in rows.values())),
                      "week_ending_in_rules": sum(bool(WEEK.search(r["rules"])) for r in rows.values()),
                      "with_result": sum(r["has_result"] for r in rows.values())}
    print("listing", res["listing"])
    by_route = {"historical/markets": [], "markets": []}
    for tk, r in sorted(rows.items(), key=lambda kv: kv[1]["close"] or ""):
        by_route[r["route"]].append((tk, r))
    picks = []
    if by_route["historical/markets"]:
        h = by_route["historical/markets"]
        picks += [("historical", h[5]), ("historical", h[len(h) * 4 // 5])]
    if by_route["markets"]:
        picks += [("live", by_route["markets"][len(by_route["markets"]) // 2])]
    res["candles"] = []
    for route, (tk, r) in picks:
        a, b = int(c.parse(r["open"]).timestamp()), int(c.parse(r["close"]).timestamp())
        s = {"route": route, "ticker": tk, **shape(route, tk, a, b)}
        res["candles"].append(s)
        print("candles", json.dumps(s))
    res["tsa"] = {}
    for y in ("2019", "2020", "2021", "2022", "2025"):
        try:
            t = c.get_text(f"https://www.tsa.gov/travel/passenger-volumes/{y}")
        except Exception as e:  # noqa: BLE001
            res["tsa"][y] = {"error": repr(e)[:100]}
            continue
        heads = [re.sub(r"\d", "#", re.sub(r"<[^>]+>", " ", h)).strip()
                 for h in re.findall(r"(?is)<th[^>]*>(.*?)</th>", t)]
        trs = re.findall(r"(?is)<tr[^>]*>(.*?)</tr>", t)
        cells = Counter(len(re.findall(r"(?is)<td[^>]*>", tr)) for tr in trs)
        res["tsa"][y] = {"headers": heads[:8], "cells_per_row": dict(cells)}
        print("tsa", y, res["tsa"][y])
    (HERE / "work").mkdir(parents=True, exist_ok=True)
    (HERE / "work" / "probe2.json").write_text(json.dumps(res, indent=1))


if __name__ == "__main__":
    main()
