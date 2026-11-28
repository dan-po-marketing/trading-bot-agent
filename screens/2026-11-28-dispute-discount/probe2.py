"""Director probe 2, 2026-11-28 (coverage only: counts and formats; no market price, no outcome).
How many UMA disputes do Polymarket's adapters receive a day, which contract emits them, and can a dispute be tied
to its gamma market? Scans DisputePrice logs whose requester (topic 1) is one of the adapters seen in gamma's
`resolvedBy`, over the last N days in 10,000-block spans (publicnode's maximum).
    --run screens 2026-11-28-dispute-discount/probe2.py [days]
"""
from __future__ import annotations

import importlib.util
import json
import sys
from collections import Counter
from pathlib import Path

from lab import common as c

spec = importlib.util.spec_from_file_location("kk", Path(__file__).with_name("keccak.py"))
kk = importlib.util.module_from_spec(spec)
spec.loader.exec_module(kk)

GAMMA = "https://gamma-api.polymarket.com"
RPC = "https://polygon-bor-rpc.publicnode.com"
c.set_rate("polygon-bor-rpc.publicnode.com", 4.0)   # no published numeric limit; conservative, retries on 429
ADAPTERS = ["0x65070BE91477460D8A7AeEb94ef92fe056C2f2A7", "0x69c47De9D4D3Dad79590d61b9e05918E03775f24",
            "0x8C7c1a80d8347cc6315dBE8F1271A5ad8c5eA73C"]
DP = kk.topic("DisputePrice(address,address,address,bytes32,uint256,bytes,int256)")
DAYS = int(sys.argv[1]) if len(sys.argv) > 1 else 30


def rpc(method, params):
    r = c.post(RPC, {"jsonrpc": "2.0", "id": 1, "method": method, "params": params})
    if "error" in r:
        raise RuntimeError(json.dumps(r["error"])[:200])
    return r["result"]


bn = int(rpc("eth_blockNumber", []), 16)
t_now = int(rpc("eth_getBlockByNumber", [hex(bn), False])["timestamp"], 16)
t_old = int(rpc("eth_getBlockByNumber", [hex(bn - 400000), False])["timestamp"], 16)
spb = (t_now - t_old) / 400000
print(f"block {bn} at {c.iso(t_now)}; {spb:.3f} s a block")
n_blocks = int(DAYS * 86400 / spb)
# each adapter's oracle: the view `optimisticOracle()` (UmaCtfAdapter), read by eth_call
oracles = {}
for a in ADAPTERS:
    for fn in ("optimisticOracle()", "oo()", "getOptimisticOracle()"):
        try:
            r = rpc("eth_call", [{"to": a, "data": "0x" + kk.keccak256(fn.encode())[:4].hex()}, "latest"])
            if r and len(r) >= 66 and int(r, 16):
                oracles[a] = "0x" + r[-40:]
                print(f"adapter {a}: {fn} -> {oracles[a]}")
                break
        except Exception as e:  # noqa: BLE001
            print(f"adapter {a}: {fn} failed {repr(e)[:100]}")
logs = []
for a, oo in oracles.items():
    pad = "0x" + "0" * 24 + a[2:].lower()
    got, errs = 0, 0
    for hi in range(bn, bn - n_blocks, -10000):
        lo = max(hi - 9999, bn - n_blocks)
        try:
            r = rpc("eth_getLogs", [{"address": oo, "fromBlock": hex(lo), "toBlock": hex(hi), "topics": [DP, pad]}])
        except Exception as e:  # noqa: BLE001
            errs += 1
            if errs < 3:
                print("error", a[:10], lo, repr(e)[:120])
            continue
        for g in r:
            g["_req"] = a
        logs += r
        got += len(r)
    print(f"requester {a} (oracle {oo}): {got} DisputePrice logs in {DAYS} days ({errs} failed spans)")


def decode(g):
    d = bytes.fromhex(g["data"][2:])
    words = [d[i:i + 32] for i in range(0, len(d), 32)]
    ident = words[0].rstrip(b"\0").decode(errors="replace")
    ts = int.from_bytes(words[1], "big")
    off = int.from_bytes(words[2], "big")
    price = int.from_bytes(words[3], "big", signed=True)
    ln = int.from_bytes(d[off:off + 32], "big")
    anc = d[off + 32:off + 32 + ln]
    return ident, ts, price, anc


by_day, prices, contracts, idents = Counter(), Counter(), Counter(), Counter()
blocks = {}
sample = None
qids = []
for g in logs:
    ident, ts, price, anc = decode(g)
    contracts[g["address"]] += 1
    idents[ident] += 1
    prices[{0: "0 (p1)", 10 ** 18: "1e18 (p2)", 5 * 10 ** 17: "0.5e18 (p3)"}.get(price, str(price))] += 1
    b = int(g["blockNumber"], 16)
    by_day[c.iso(t_now - (bn - b) * spb)[:10]] += 1
    qids.append("0x" + kk.keccak256(anc).hex())
    if sample is None:
        sample = anc.decode(errors="replace")
print("contracts emitting:", contracts.most_common(5))
print("identifiers:", idents.most_common(3))
print("proposed values:", dict(prices))
print("disputes by day (approx.):", dict(sorted(by_day.items())))
print(f"total {len(logs)}; distinct question ids {len(set(qids))}")
if sample:
    print("ancillary data sample (first 700 chars):", sample[:700])
    print("... last 300 chars:", sample[-300:])
# can gamma find the market by question id? (keccak of the ancillary data, as UmaCtfAdapter computes it)
for q in qids[:3]:
    for key in ("question_ids", "questionID", "question_id"):
        try:
            r = c.get(f"{GAMMA}/markets", **{key: q})
            print(f"gamma ?{key}={q[:14]}…: {len(r)} rows;",
                  [(m.get('questionID') == q, (m.get('question') or '')[:60]) for m in r[:2]])
        except Exception as e:  # noqa: BLE001
            print(f"gamma ?{key}: {repr(e)[:120]}")
