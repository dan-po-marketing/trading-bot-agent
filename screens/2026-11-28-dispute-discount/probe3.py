"""Director probe 3, 2026-11-28 (coverage only: event counts; no price, no outcome).
publicnode caps oracle log queries at 10 blocks, so count disputes from the adapters' own logs instead: UmaCtfAdapter
resets a question on its first dispute (`QuestionReset(bytes32)`). Counts every adapter event by name and day.
    --run screens 2026-11-28-dispute-discount/probe3.py [days]
"""
from __future__ import annotations

import importlib.util
import json
import sys
from collections import Counter, defaultdict
from pathlib import Path

from lab import common as c

spec = importlib.util.spec_from_file_location("kk", Path(__file__).with_name("keccak.py"))
kk = importlib.util.module_from_spec(spec)
spec.loader.exec_module(kk)

RPC = "https://polygon-bor-rpc.publicnode.com"
c.set_rate("polygon-bor-rpc.publicnode.com", 4.0)   # no published numeric limit; conservative, retries on 429
ADAPTERS = ["0x65070BE91477460D8A7AeEb94ef92fe056C2f2A7", "0x69c47De9D4D3Dad79590d61b9e05918E03775f24"]
SIGS = ["QuestionInitialized(bytes32,uint256,address,bytes,address,uint256,uint256)", "QuestionReset(bytes32)",
        "QuestionResolved(bytes32,int256,uint256[])", "QuestionFlagged(bytes32)", "QuestionUnflagged(bytes32)",
        "QuestionPaused(bytes32)", "QuestionUnpaused(bytes32)", "QuestionEmergencyResolved(bytes32,uint256[])",
        "AncillaryDataUpdated(bytes32,address,bytes)", "QuestionManuallyResolved(bytes32,uint256[])"]
NAME = {kk.topic(s): s.split("(")[0] for s in SIGS}
RESET = kk.topic("QuestionReset(bytes32)")
DAYS = int(sys.argv[1]) if len(sys.argv) > 1 else 30


def rpc(method, params):
    r = c.post(RPC, {"jsonrpc": "2.0", "id": 1, "method": method, "params": params})
    if "error" in r:
        raise RuntimeError(json.dumps(r["error"])[:200])
    return r["result"]


bn = int(rpc("eth_blockNumber", []), 16)
t_now = int(rpc("eth_getBlockByNumber", [hex(bn), False])["timestamp"], 16)
spb = 1.5
n_blocks = int(DAYS * 86400 / spb)
# first: does a topic-0 filter on the adapter keep the 10,000-block range?
for a in ADAPTERS:
    for span in (10000, 5000):
        try:
            r = rpc("eth_getLogs", [{"address": a, "fromBlock": hex(bn - span), "toBlock": hex(bn), "topics": [RESET]}])
            print(f"{a[:10]} QuestionReset filter, span {span}: ok, {len(r)} logs")
            break
        except Exception as e:  # noqa: BLE001
            print(f"{a[:10]} QuestionReset filter, span {span}: {repr(e)[:140]}")
by = defaultdict(Counter)
resets = []
for a in ADAPTERS:
    errs = 0
    for hi in range(bn, bn - n_blocks, -10000):
        lo = max(hi - 9999, bn - n_blocks)
        try:
            r = rpc("eth_getLogs", [{"address": a, "fromBlock": hex(lo), "toBlock": hex(hi), "topics": [RESET]}])
        except Exception as e:  # noqa: BLE001
            errs += 1
            if errs < 3:
                print("error", a[:10], lo, repr(e)[:120])
            continue
        for g in r:
            d = c.iso(t_now - (bn - int(g["blockNumber"], 16)) * spb)[:10]
            by[a][d] += 1
            resets.append((a, g["topics"][1], int(g["blockNumber"], 16), g["transactionHash"]))
    print(f"{a}: {sum(by[a].values())} QuestionReset in {DAYS} days ({errs} failed spans)")
    print("  by day:", dict(sorted(by[a].items())))
q = Counter(x[1] for x in resets)
print(f"distinct questions reset: {len(q)}; reset more than once: {sum(1 for v in q.values() if v > 1)}")
# what else happens in a reset transaction? (one example's receipt: which contracts and events)
if resets:
    rc = rpc("eth_getTransactionReceipt", [resets[0][3]])
    print("example reset tx: from", rc.get("from"), "to", rc.get("to"), "; logs:",
          [(g["address"][:10], NAME.get(g["topics"][0], g["topics"][0][:10])) for g in rc.get("logs", [])][:12])
c.write_json(Path(__file__).with_name("probe3_resets.json"),
             [{"adapter": a, "qid": qi, "block": b, "tx": tx} for a, qi, b, tx in resets])
