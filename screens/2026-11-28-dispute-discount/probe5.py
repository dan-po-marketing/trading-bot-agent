"""Director probe 5, 2026-11-28 (coverage only): how far back can a keyless Polygon RPC serve the adapter's logs?
publicnode answered 403 somewhere past 30 days in probe 4. Tries several public endpoints at 10, 40, 60, 90, 150 days.
    --run screens 2026-11-28-dispute-discount/probe5.py
"""
from __future__ import annotations

import json

from lab import common as c

A = "0x65070BE91477460D8A7AeEb94ef92fe056C2f2A7"
RPCS = ["https://polygon-bor-rpc.publicnode.com", "https://polygon.drpc.org", "https://polygon.llamarpc.com",
        "https://polygon-mainnet.public.blastapi.io", "https://polygon.meowrpc.com", "https://1rpc.io/matic",
        "https://polygon-public.nodies.app", "https://polygon.api.onfinality.io/public",
        "https://rpc.ankr.com/polygon", "https://polygon-pokt.nodies.app"]
for u in RPCS:
    c.set_rate(u.split("/")[2], 2.0)   # a few requests each; no published limits relied on


def call(u, method, params):
    try:
        r = c.post(u, {"jsonrpc": "2.0", "id": 1, "method": method, "params": params})
    except Exception as e:  # noqa: BLE001
        return None, repr(e)[:90]
    if "error" in r:
        return None, json.dumps(r["error"])[:90]
    return r.get("result"), None


bn, err = call(RPCS[0], "eth_blockNumber", [])
bn = int(bn, 16) if bn else 98110000
print("head", bn)
for u in RPCS:
    row = []
    for days in (10, 40, 60, 90, 150):
        hi = bn - int(days * 86400 / 1.5)
        for span in (1000, 100):
            res, e = call(u, "eth_getLogs", [{"address": A, "fromBlock": hex(hi - span + 1), "toBlock": hex(hi)}])
            if res is not None:
                row.append(f"{days}d/{span}:{len(res)}")
                break
        else:
            row.append(f"{days}d:ERR {e}")
    print(u, "|", " ; ".join(row))
