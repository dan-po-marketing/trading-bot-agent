"""Director probe, 2026-11-18: which keyless sources of Polymarket wallet-level trades answer from this GitHub runner?
Family L (following skilled wallets) passes the director's data rule only if one does. Prints status and a sample."""
from __future__ import annotations

import json
import urllib.error

from lab import common as c

GOLDSKY = "https://api.goldsky.com/api/public/project_cl6mb8i9h0003e201j6li0diw/subgraphs"


def try_get(label: str, url: str, **params) -> None:
    try:
        out = c.get(url, **params)
        print(f"OK   {label}: {json.dumps(out)[:400]}")
    except urllib.error.HTTPError as e:
        print(f"HTTP {e.code} {label}")
    except Exception as e:  # noqa: BLE001
        print(f"FAIL {label}: {e!r}"[:300])


def try_gql(label: str, sub: str, query: str) -> None:
    try:
        out = c.post(f"{GOLDSKY}/{sub}/gn", {"query": query})
        print(f"OK   {label}: {json.dumps(out)[:600]}")
    except urllib.error.HTTPError as e:
        print(f"HTTP {e.code} {label}")
    except Exception as e:  # noqa: BLE001
        print(f"FAIL {label}: {e!r}"[:300])


def main() -> None:
    try_get("data-api trades", "https://data-api.polymarket.com/trades", limit=1)
    try_get("lb-api profit", "https://lb-api.polymarket.com/profit", window="1m", limit=3)
    try_get("gamma markets", "https://gamma-api.polymarket.com/markets", limit=1, closed="false")
    try_gql("goldsky orderbook fills", "orderbook-subgraph/0.0.1",
            "{ orderFilledEvents(first: 2, orderBy: timestamp, orderDirection: desc) "
            "{ id timestamp maker taker makerAssetId takerAssetId makerAmountFilled takerAmountFilled } }")
    try_gql("goldsky pnl", "pnl-subgraph/0.0.14",
            "{ userPositions(first: 2, orderBy: realizedPnl, orderDirection: desc) { id user tokenId realizedPnl } }")


if __name__ == "__main__":
    main()
