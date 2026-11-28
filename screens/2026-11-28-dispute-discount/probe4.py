"""Director probe 4, 2026-11-28 (coverage only: counts of markets and events; no price, no outcome is printed).
Ties probe 3's reset question ids to gamma markets, and counts independent events, kinds and closures. Also checks
how far back the two adapters have resets (the window a screen could use).
    --run screens 2026-11-28-dispute-discount/probe4.py
"""
from __future__ import annotations

import importlib.util
import json
from collections import Counter
from pathlib import Path

from lab import common as c

HERE = Path(__file__).parent
spec = importlib.util.spec_from_file_location("kk", HERE / "keccak.py")
kk = importlib.util.module_from_spec(spec)
spec.loader.exec_module(kk)
GAMMA = "https://gamma-api.polymarket.com"
RPC = "https://polygon-bor-rpc.publicnode.com"
c.set_rate("polygon-bor-rpc.publicnode.com", 4.0)   # no published numeric limit; conservative, retries on 429
RESET = kk.topic("QuestionReset(bytes32)")
INIT = kk.topic("QuestionInitialized(bytes32,uint256,address,bytes,address,uint256,uint256)")

resets = json.loads((HERE / "probe3_resets.json").read_text())
qids = sorted({r["qid"] for r in resets})
print(f"{len(resets)} resets, {len(qids)} questions")


def lookup(batch, key):
    out = []
    for closed in ("true", "false"):
        try:
            r = c.get(f"{GAMMA}/markets", **{key: batch}, closed=closed, limit=100)
        except Exception as e:  # noqa: BLE001
            print("gamma", key, repr(e)[:120])
            return None
        out += r
    return out


# which parameter works? (a repeated parameter, as with condition_ids)
import urllib.parse  # noqa: E402

for key in ("question_ids", "questionID", "question_id"):
    q = qids[:3]
    url = f"{GAMMA}/markets?" + urllib.parse.urlencode([(key, x) for x in q] + [("closed", "true"), ("limit", 100)])
    try:
        r = c.get(url)
        hit = sum(1 for m in r if (m.get("questionID") or "").lower() in q)
        print(f"?{key}: {len(r)} rows, {hit} match")
    except Exception as e:  # noqa: BLE001
        print(f"?{key}: {repr(e)[:120]}")
mk = {}
for i in range(0, len(qids), 50):
    q = qids[i:i + 50]
    for closed in ("true", "false"):
        url = f"{GAMMA}/markets?" + urllib.parse.urlencode([("question_ids", x) for x in q] +
                                                          [("closed", closed), ("limit", 100)])
        try:
            for m in c.get(url):
                k = (m.get("questionID") or "").lower()
                if k in q:
                    mk[k] = m
        except Exception as e:  # noqa: BLE001
            print("gamma batch", i, repr(e)[:120])
print(f"gamma found {len(mk)} of {len(qids)} questions")
if mk:
    ev = Counter(str((m.get("events") or [{}])[0].get("id")) for m in mk.values())
    print(f"distinct events: {len(ev)}; largest events (markets): {ev.most_common(8)}")
    kind = Counter("sports" if (m.get("sportsMarketType") or m.get("gameId")) else
                   ("crypto" if m.get("cryptoMarketConfigId") else "other") for m in mk.values())
    print("kinds (markets):", dict(kind))
    evk = {}
    for m in mk.values():
        e = str((m.get("events") or [{}])[0].get("id"))
        evk[e] = "sports" if (m.get("sportsMarketType") or m.get("gameId")) else "other"
    print("kinds (events):", dict(Counter(evk.values())))
    print("negRisk markets:", sum(1 for m in mk.values() if m.get("negRisk")))
    print("closed now:", sum(1 for m in mk.values() if m.get("closed")), "of", len(mk))
    print("resolvedBy:", Counter(str(m.get("resolvedBy")) for m in mk.values()).most_common(3))
    vol = sorted(float(m.get("volumeNum") or 0) for m in mk.values())
    print("final volume quartiles ($):", [round(vol[int(len(vol) * f)]) for f in (0.1, 0.25, 0.5, 0.75, 0.9)])
    # events per day by first reset
    first = {}
    for r in resets:
        m = mk.get(r["qid"].lower())
        if not m:
            continue
        e = str((m.get("events") or [{}])[0].get("id"))
        first[e] = min(first.get(e, 10 ** 12), r["block"])
    print(f"events with a reset: {len(first)} in 30 days = {len(first) / 30:.1f} a day")
    ex = [((m.get("events") or [{}])[0].get("title") or m.get("question") or "")[:70] for m in list(mk.values())[:0]]
    titles = Counter(((m.get("events") or [{}])[0].get("title") or "")[:60] for m in mk.values())
    print("event titles with most disputed markets:", titles.most_common(12))

# how far back do resets go? one 10,000-block span every 15 days, back 360 days
bn = int(c.post(RPC, {"jsonrpc": "2.0", "id": 1, "method": "eth_blockNumber", "params": []})["result"], 16)
for a in ("0x65070BE91477460D8A7AeEb94ef92fe056C2f2A7", "0x69c47De9D4D3Dad79590d61b9e05918E03775f24"):
    row = []
    for k in range(0, 25):
        hi = bn - int(k * 15 * 86400 / 1.5)
        r = c.post(RPC, {"jsonrpc": "2.0", "id": 1, "method": "eth_getLogs",
                         "params": [{"address": a, "fromBlock": hex(hi - 9999), "toBlock": hex(hi), "topics": [INIT]}]})
        row.append(len(r.get("result", [])) if "result" in r else "err")
    print(f"{a[:10]} QuestionInitialized per 10,000 blocks, every 15 days back from now:", row)
