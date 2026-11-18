"""Director probe, 2026-11-18: gamma API behaviours E2's code relies on. Development only.
1) does `offset` work with a volume filter? 2) can several markets be fetched by id in one call, closed ones included?
3) what does a resolved market look like (closed, outcomePrices, umaResolutionStatuses)? 4) CLOB book field order."""
from __future__ import annotations

import json
import urllib.error
from datetime import timedelta

from lab import common as c

GAMMA, CLOB = "https://gamma-api.polymarket.com", "https://clob.polymarket.com"


def main() -> None:
    now = c.now()
    q = dict(closed="false", limit=100, end_date_min=c.iso(now), end_date_max=c.iso(now + timedelta(hours=48)),
             volume_num_min=1000)
    for off in (0, 100, 200, 400):
        try:
            rows = c.get(f"{GAMMA}/markets", offset=off, **q)
            print(f"offset {off}: {len(rows)} rows")
        except urllib.error.HTTPError as e:
            print(f"offset {off}: HTTP {e.code}")
    # recently resolved markets: ended in the last 2 days
    rows = c.get(f"{GAMMA}/markets", closed="true", limit=5, end_date_min=c.iso(now - timedelta(days=2)),
                 end_date_max=c.iso(now), volume_num_min=1000)
    for m in rows:
        print("closed:", m["id"], m.get("slug", "")[:50], m.get("outcomePrices"), m.get("umaResolutionStatuses"),
              m.get("closedTime"), m.get("endDate"), m.get("acceptingOrders"))
    ids = [m["id"] for m in rows[:3]]
    url = f"{GAMMA}/markets?" + "&".join(f"id={i}" for i in ids)
    try:
        got = c.get(url)
        print(f"batch by id ({len(ids)} asked, closed ones): {len(got)} returned")
    except urllib.error.HTTPError as e:
        print(f"batch by id: HTTP {e.code}")
    try:
        got = c.get(url + "&closed=true")
        print(f"batch by id with closed=true: {len(got)} returned")
    except urllib.error.HTTPError as e:
        print(f"batch by id with closed=true: HTTP {e.code}")
    one = c.get(f"{GAMMA}/markets/{ids[0]}") if ids else None
    print("single by id:", json.dumps({k: one.get(k) for k in ("id", "closed", "outcomePrices", "umaResolutionStatuses")}) if one else None)
    # an open market's book
    live = c.get(f"{GAMMA}/markets", limit=1, **{k: v for k, v in q.items() if k != "limit"})
    if live:
        tok = json.loads(live[0]["clobTokenIds"])[0]
        b = c.get(f"{CLOB}/book", token_id=tok)
        print("book keys:", sorted(b.keys()), "first bids:", b.get("bids", [])[:2], "first asks:", b.get("asks", [])[:2],
              "min size:", b.get("min_order_size"), "tick:", b.get("tick_size"))
        print("event fields:", sorted((live[0].get("events") or [{}])[0].keys())[:40])


if __name__ == "__main__":
    main()
