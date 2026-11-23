"""Probe 2 for the weather-maker screen: is a taker row's `price` the execution price when one taker transaction
matches several makers? Compares taker-only rows with all fills of the same transaction hash, on a few buckets of one
closed event. Field meanings only; no outcome is scored and no return computed.

    .venv/bin/python -I lab/tick.py --run screens 2026-11-23-weather-maker/probe2.py
"""
from __future__ import annotations

import json
from collections import defaultdict

from lab import common as c

c.set_rate("data-api.polymarket.com", 10.0)   # published 1,000 per 10 s per IP; a tenth of it
GAMMA, DATA = "https://gamma-api.polymarket.com", "https://data-api.polymarket.com/v2"


def main() -> None:
    evs = c.get(f"{GAMMA}/events", tag_slug="highest-temperature", closed="true", limit=3,
                end_date_min="2026-11-05T00:00:00Z", end_date_max="2026-11-05T23:59:59Z")
    shown = 0
    for e in evs:
        for m in e["markets"]:
            if shown >= 6:
                break
            cid = m["conditionId"]
            toks = json.loads(m["clobTokenIds"])
            lab = {toks[0]: "YES", toks[1]: "NO"}
            tk = c.get(f"{DATA}/trades", condition=cid, taker_only="true", limit=1000).get("data") or []
            al = c.get(f"{DATA}/trades", condition=cid, taker_only="false", limit=1000).get("data") or []
            by = defaultdict(list)
            for r in al:
                by[r["transaction_hash"]].append(r)
            for r in tk:
                rows = by.get(r["transaction_hash"], [])
                if len(rows) >= 4:
                    print(f"\n{e['slug']} | {m.get('groupItemTitle')} | tick {m.get('orderPriceMinTickSize')}")
                    print(" taker:", lab.get(r["token_id"]), r["side"], r["price"], r["size"], c.iso(int(r["timestamp"])))
                    for x in rows:
                        tag = "T" if x["proxy_wallet"] == r["proxy_wallet"] else "m"
                        print(f"   {tag} {lab.get(x['token_id'])} {x['side']} {x['price']} {x['size']}")
                    shown += 1
                    break
    print("\nshown:", shown)


if __name__ == "__main__":
    main()
