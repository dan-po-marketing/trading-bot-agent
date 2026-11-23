"""Probe for the weather-maker screen (director, 2026-11-23). Data access and field meanings only: it scores no
outcome and computes no return. It reads one closed daily-temperature event, then one bucket's Data API v2 trade tape
(taker-only and all fills) to learn what `side`, `price`, `size` and `token_id` mean.

    .venv/bin/python -I lab/tick.py --run screens 2026-11-23-weather-maker/probe.py
"""
from __future__ import annotations

import json
from collections import Counter

from lab import common as c

# Data API v2: 1,000 requests per 10 s per IP (docs.polymarket.com, rate limits) -> 10/s here, a tenth of it.
c.set_rate("data-api.polymarket.com", 10.0)
GAMMA, DATA, CLOB = "https://gamma-api.polymarket.com", "https://data-api.polymarket.com/v2", "https://clob.polymarket.com"


def main() -> None:
    evs = c.get(f"{GAMMA}/events", tag_slug="highest-temperature", closed="true", limit=5,
                end_date_min="2026-10-20T00:00:00Z", end_date_max="2026-10-20T23:59:59Z")
    print("events listed:", len(evs))
    e = evs[0]
    print("event keys:", sorted(e.keys())[:60])
    print("slug", e.get("slug"), "end", e.get("endDate"), "closedTime", e.get("closedTime"))
    m = e["markets"][len(e["markets"]) // 2]
    keys = sorted(m.keys())
    print("market keys:", keys)
    print({k: m.get(k) for k in ("groupItemTitle", "conditionId", "clobTokenIds", "orderPriceMinTickSize",
                                 "orderMinSize", "feesEnabled", "feeSchedule", "rewardsMinSize", "rewardsMaxSpread",
                                 "clobRewards", "startDate", "endDate", "closedTime", "volumeNum", "spread",
                                 "makerBaseFee", "takerBaseFee")})
    cid = m["conditionId"]
    toks = json.loads(m["clobTokenIds"])
    for taker_only in ("true", "false"):
        j = c.get(f"{DATA}/trades", condition=cid, taker_only=taker_only, limit=1000)
        rows = j.get("data") or []
        print(f"\ntaker_only={taker_only}: {len(rows)} rows, pagination {j.get('pagination')}")
        if rows:
            print("row keys:", sorted(rows[0].keys()))
            for r in rows[:6]:
                print({k: r.get(k) for k in ("side", "price", "size", "token_id", "outcome", "outcome_index",
                                             "timestamp", "proxy_wallet", "transaction_hash", "maker_address",
                                             "is_taker", "role", "fee", "type")})
            cnt = Counter((("YES" if r.get("token_id") == toks[0] else "NO" if r.get("token_id") == toks[1] else "?"),
                           r.get("side")) for r in rows)
            print("by token and side:", dict(cnt))
            ts = sorted(int(r["timestamp"]) for r in rows)
            print("time span:", c.iso(ts[0]), "..", c.iso(ts[-1]))
            tx = Counter(r.get("transaction_hash") for r in rows)
            print("rows sharing a transaction hash (max):", max(tx.values()))
    # same tape with a time window, to see whether start/end filter a condition query
    j = c.get(f"{DATA}/trades", condition=cid, taker_only="true", limit=1000,
              start=c.parse("2026-10-19T00:00:00Z").timestamp().__int__(),
              end=c.parse("2026-10-19T12:00:00Z").timestamp().__int__())
    rows = j.get("data") or []
    print("\nwindowed 10-19 00-12 UTC:", len(rows), "rows",
          (c.iso(min(int(r['timestamp']) for r in rows)), c.iso(max(int(r['timestamp']) for r in rows))) if rows else "")
    h = c.get(f"{CLOB}/prices-history", market=toks[0], startTs=int(c.parse("2026-10-19T10:00:00Z").timestamp()),
              endTs=int(c.parse("2026-10-19T12:00:00Z").timestamp()), fidelity=10).get("history", [])
    print("prices-history points 10-19 10-12 UTC:", len(h), h[:3])


if __name__ == "__main__":
    main()
