"""Probe 3 for the weather-maker screen: when one taker transaction fills at several maker prices, is the taker row's
`price` the size-weighted average of the maker prices (execution), or something else (the limit)? Field meanings only;
no outcome is scored and no return computed.

    .venv/bin/python -I lab/tick.py --run screens 2026-11-23-weather-maker/probe3.py
"""
from __future__ import annotations

import json
from collections import defaultdict

from lab import common as c

c.set_rate("data-api.polymarket.com", 10.0)   # published 1,000 per 10 s per IP; a tenth of it
GAMMA, DATA = "https://gamma-api.polymarket.com", "https://data-api.polymarket.com/v2"


def main() -> None:
    evs = c.get(f"{GAMMA}/events", tag_slug="highest-temperature", closed="true", limit=12,
                end_date_min="2026-11-10T00:00:00Z", end_date_max="2026-11-10T23:59:59Z")
    found, scanned = 0, 0
    for e in evs:
        for m in e["markets"]:
            if found >= 8 or scanned >= 60:
                break
            scanned += 1
            toks = json.loads(m["clobTokenIds"])
            lab = {toks[0]: "YES", toks[1]: "NO"}
            tk = c.get(f"{DATA}/trades", condition=m["conditionId"], taker_only="true", limit=1000).get("data") or []
            al = c.get(f"{DATA}/trades", condition=m["conditionId"], taker_only="false", limit=1000).get("data") or []
            by = defaultdict(list)
            for r in al:
                by[r["transaction_hash"]].append(r)
            for r in tk:
                if not (0.02 < float(r["price"]) < 0.98):
                    continue
                makers = [x for x in by.get(r["transaction_hash"], []) if x["proxy_wallet"] != r["proxy_wallet"]]
                # a maker price in the taker's token: same token as is, the other token as 1 - price
                eq = [(float(x["price"]) if x["token_id"] == r["token_id"] else 1 - float(x["price"]), float(x["size"]))
                      for x in makers]
                levels = {round(p, 3) for p, _ in eq}
                if len(levels) >= 2:
                    vw = sum(p * s for p, s in eq) / sum(s for _, s in eq)
                    print(f"{e['slug'][23:60]:38s} {m.get('groupItemTitle'):>8s} taker {lab[r['token_id']]} {r['side']} "
                          f"price {r['price']} size {r['size']} | maker levels {sorted(levels)} vwap {vw:.4f} "
                          f"maker size {sum(s for _, s in eq):.2f}")
                    found += 1
                    if found >= 8:
                        break
    print(f"scanned {scanned} markets, multi-level taker transactions shown: {found}")


if __name__ == "__main__":
    main()
