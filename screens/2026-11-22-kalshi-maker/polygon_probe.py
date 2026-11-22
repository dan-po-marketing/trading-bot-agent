"""Director probe, 2026-11-22 (data access only, for family L, blocked since 11-18 for lack of wallet-level data): do
public keyless Polygon RPC nodes answer from a runner with Polymarket exchange fill logs (OrderFilled carries the maker
and taker addresses as indexed topics, so one wallet's fills could be filtered server-side)? A few requests each."""
from __future__ import annotations

import json

from lab import common as c

RPCS = ["https://polygon-bor-rpc.publicnode.com", "https://polygon-rpc.com", "https://polygon.drpc.org",
        "https://1rpc.io/matic"]
CTF = "0x4bFb41d5B3570DeFd03C39a9A4D8dE6Bd8B8982E"        # Polymarket CTF Exchange (Polygon)

for url in RPCS:
    try:
        bn = int(c.post(url, {"jsonrpc": "2.0", "id": 1, "method": "eth_blockNumber", "params": []})["result"], 16)
    except Exception as e:  # noqa: BLE001
        print(url, "blockNumber failed:", repr(e)[:160])
        continue
    for span in (5, 500):
        try:
            r = c.post(url, {"jsonrpc": "2.0", "id": 2, "method": "eth_getLogs",
                             "params": [{"address": CTF, "fromBlock": hex(bn - span), "toBlock": hex(bn)}]})
            if "error" in r:
                print(url, f"span {span}: error", json.dumps(r["error"])[:200])
                continue
            logs = r.get("result", [])
            t0 = {}
            for g in logs:
                t0[g["topics"][0][:10]] = t0.get(g["topics"][0][:10], 0) + 1
            print(url, f"block {bn}, span {span}: {len(logs)} logs; topic0 counts {t0}; one:",
                  json.dumps(logs[0])[:300] if logs else None)
        except Exception as e:  # noqa: BLE001
            print(url, f"span {span} failed:", repr(e)[:160])
