"""Director audit of E1 (2026-11-18): how OKX publishes the data E1's step relies on.
Prints the newest daily candles (with the confirm flag) and the newest settled funding events. Development only."""
from __future__ import annotations

from lab import common as c

OKX = "https://www.okx.com/api/v5"


def show_candles(path: str, inst: str) -> None:
    rows = c.get(f"{OKX}/market/{path}", instId=inst, bar="1Dutc", limit=3)["data"]
    print(f"{path:16s} {inst:16s}", [(c.iso(int(r[0]) / 1000)[:10], "confirm=" + r[8]) for r in rows])


def main() -> None:
    print("now", c.iso(c.now()))
    for inst in ("BTC-USDT", "BTC-USDT-SWAP", "HUMA-USDT", "HUMA-USDT-SWAP"):
        show_candles("history-candles", inst)
        show_candles("candles", inst)
    for inst in ("BTC-USDT-SWAP", "MMT-USDT-SWAP", "BREV-USDT-SWAP"):
        rows = c.get(f"{OKX}/public/funding-rate-history", instId=inst, limit=4)["data"]
        print("history", inst, [(c.iso(int(r["fundingTime"]) / 1000), r.get("fundingRate"), r.get("realizedRate"),
                                 r.get("method")) for r in rows])
        cur = c.get(f"{OKX}/public/funding-rate", instId=inst)["data"][0]
        print("current", inst, {k: (c.iso(int(cur[k]) / 1000) if k.endswith("Time") and cur.get(k) else cur.get(k))
                                for k in ("fundingTime", "nextFundingTime", "fundingRate", "method", "ts")})


if __name__ == "__main__":
    main()
