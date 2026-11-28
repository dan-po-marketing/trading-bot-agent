"""Director probe, 2026-11-28 (coverage only: no price is compared with any outcome; no outcome is read).
Question: can a replay see when a Polymarket market was disputed in UMA's resolution process, and how many such
disputes happen a day? Checks:
  1. keccak-256 (pure Python) against known vectors, for event topics and UMA question ids;
  2. gamma: which fields carry the resolution process (resolvedBy, questionID, umaResolutionStatuses) on one day of
     closed markets, with counts of each status history (no prices, no outcomes);
  3. Polygon RPC (publicnode, keyless): the adapters' logs by topic over a recent block span, and the maximum span.
    --run screens 2026-11-28-dispute-discount/probe.py
"""
from __future__ import annotations

import json
import sys
import urllib.error
from collections import Counter
from datetime import datetime, timedelta, timezone

from lab import common as c

GAMMA = "https://gamma-api.polymarket.com"
RPC = "https://polygon-bor-rpc.publicnode.com"
# publicnode publishes no numeric limit for its free endpoint; 4/s is conservative, and the lab's retries back off on 429.
c.set_rate("polygon-bor-rpc.publicnode.com", 4.0)

# ---------- keccak-256 (Ethereum's, pad 0x01), pure Python ----------
RC = [0x0000000000000001, 0x0000000000008082, 0x800000000000808A, 0x8000000080008000, 0x000000000000808B,
      0x0000000080000001, 0x8000000080008081, 0x8000000000008009, 0x000000000000008A, 0x0000000000000088,
      0x0000000080008009, 0x000000008000000A, 0x000000008000808B, 0x800000000000008B, 0x8000000000008089,
      0x8000000000008003, 0x8000000000008002, 0x8000000000000080, 0x000000000000800A, 0x800000008000000A,
      0x8000000080008081, 0x8000000000008080, 0x0000000080000001, 0x8000000080008008]
ROT = [[0, 36, 3, 41, 18], [1, 44, 10, 45, 2], [62, 6, 43, 15, 61], [28, 55, 25, 21, 56], [27, 20, 39, 8, 14]]
M64 = (1 << 64) - 1


def _rol(v, n):
    return ((v << n) | (v >> (64 - n))) & M64 if n else v


def _f(A):
    for rnd in range(24):
        C = [A[x][0] ^ A[x][1] ^ A[x][2] ^ A[x][3] ^ A[x][4] for x in range(5)]
        D = [C[(x - 1) % 5] ^ _rol(C[(x + 1) % 5], 1) for x in range(5)]
        A = [[A[x][y] ^ D[x] for y in range(5)] for x in range(5)]
        B = [[0] * 5 for _ in range(5)]
        for x in range(5):
            for y in range(5):
                B[y][(2 * x + 3 * y) % 5] = _rol(A[x][y], ROT[x][y])
        A = [[B[x][y] ^ ((~B[(x + 1) % 5][y]) & B[(x + 2) % 5][y]) for y in range(5)] for x in range(5)]
        A[0][0] ^= RC[rnd]
    return A


def keccak256(data: bytes) -> bytes:
    rate = 136
    p = bytearray(data)
    p.append(0x01)
    while len(p) % rate:
        p.append(0)
    p[-1] |= 0x80
    A = [[0] * 5 for _ in range(5)]
    for off in range(0, len(p), rate):
        blk = p[off:off + rate]
        for i in range(rate // 8):
            A[i % 5][i // 5] ^= int.from_bytes(blk[8 * i:8 * i + 8], "little")
        A = _f(A)
    return b"".join(A[i % 5][i // 5].to_bytes(8, "little") for i in range(4))


def topic(sig: str) -> str:
    return "0x" + keccak256(sig.encode()).hex()


assert keccak256(b"").hex() == "c5d2460186f7233c927e7db2dcc703c0e500b653ca82273b7bfad8045d85a470"
assert topic("Transfer(address,address,uint256)") == \
    "0xddf252ad1be2c89b69c2b068fc378daa952ba7f163c4a11628f55a4df523b3ef"
print("keccak ok")

SIGS = ["QuestionInitialized(bytes32,uint256,address,bytes,address,uint256,uint256)", "QuestionReset(bytes32)",
        "QuestionResolved(bytes32,int256,uint256[])", "QuestionFlagged(bytes32)", "QuestionUnflagged(bytes32)",
        "QuestionPaused(bytes32)", "QuestionUnpaused(bytes32)", "QuestionEmergencyResolved(bytes32,uint256[])",
        "AncillaryDataUpdated(bytes32,address,bytes)",
        "RequestPrice(address,bytes32,uint256,bytes,address,uint256,uint256)",
        "ProposePrice(address,address,bytes32,uint256,bytes,int256,uint256,address)",
        "DisputePrice(address,address,address,bytes32,uint256,bytes,int256)",
        "Settle(address,address,address,bytes32,uint256,bytes,int256,uint256)"]
NAME = {topic(s): s.split("(")[0] for s in SIGS}


def rpc(method, params):
    r = c.post(RPC, {"jsonrpc": "2.0", "id": 1, "method": method, "params": params})
    if "error" in r:
        raise RuntimeError(json.dumps(r["error"])[:200])
    return r["result"]


# ---------- 2. gamma fields on one day of closed markets ----------
def jl(x):
    if isinstance(x, str):
        try:
            return json.loads(x)
        except json.JSONDecodeError:
            return x
    return x


day = datetime(2026, 11, 18, tzinfo=timezone.utc)
rows, seen = [], set()
for h in range(0, 24, 2):
    a, b = day + timedelta(hours=h), day + timedelta(hours=h + 2) - timedelta(seconds=1)
    for page in range(21):
        try:
            r = c.get(f"{GAMMA}/markets", closed="true", limit=100, offset=page * 100, volume_num_min=1000,
                      end_date_min=c.iso(a), end_date_max=c.iso(b))
        except urllib.error.HTTPError as e:
            print("gamma", a, "page", page, "HTTP", e.code)
            break
        for m in r:
            if m.get("id") not in seen:
                seen.add(m.get("id"))
                rows.append(m)
        if len(r) < 100:
            break
print(f"gamma: {len(rows)} closed markets with volume >= $1k ending 2026-11-18")
if rows:
    keys = Counter(k for m in rows for k in m)
    print("fields (count):", ", ".join(f"{k}:{v}" for k, v in sorted(keys.items())))
    uma_keys = [k for k in keys if "uma" in k.lower() or "resol" in k.lower() or "question" in k.lower()]
    print("resolution-related fields:", uma_keys)
    by = Counter(str(m.get("resolvedBy")) for m in rows)
    print("resolvedBy:", by.most_common(12))
    st = Counter(str(m.get("umaResolutionStatuses")) for m in rows)
    print("umaResolutionStatuses histories:", st.most_common(15))
    st1 = Counter(str(m.get("umaResolutionStatus")) for m in rows)
    print("umaResolutionStatus:", st1.most_common(10))
    auto = Counter(str(m.get("automaticallyResolved")) for m in rows)
    print("automaticallyResolved:", auto.most_common(5))
    disp = [m for m in rows if "disput" in str(m.get("umaResolutionStatuses")).lower()]
    print(f"markets whose status history mentions a dispute: {len(disp)}")
    sp = Counter(("sports" if m.get("sportsMarketType") else "other") for m in disp)
    print("  by kind:", dict(sp), "; events:", len({str((m.get('events') or [{}])[0].get('id')) for m in disp}))
    print("  resolvedBy among them:", Counter(str(m.get("resolvedBy")) for m in disp).most_common(5))
    qid = [m.get("questionID") for m in rows if m.get("questionID")]
    print(f"questionID present on {len(qid)} of {len(rows)}; example lengths:", Counter(len(q) for q in qid).most_common(3))

# ---------- 3. Polygon logs of the adapters ----------
try:
    bn = int(rpc("eth_blockNumber", []), 16)
    blk = rpc("eth_getBlockByNumber", [hex(bn), False])
    print("polygon block", bn, "time", c.iso(int(blk["timestamp"], 16)))
except Exception as e:  # noqa: BLE001
    print("RPC failed:", repr(e)[:200])
    sys.exit(0)

addrs = [a for a, _ in Counter(str(m.get("resolvedBy")) for m in rows).most_common(6)
         if a and a.startswith("0x") and len(a) == 42]
print("adapters to scan:", addrs)
for span in (1000, 5000, 20000):
    for a in addrs[:4]:
        try:
            logs = rpc("eth_getLogs", [{"address": a, "fromBlock": hex(bn - span), "toBlock": hex(bn)}])
        except Exception as e:  # noqa: BLE001
            print(f"span {span} {a}: {repr(e)[:160]}")
            continue
        t0 = Counter(NAME.get(g["topics"][0], g["topics"][0][:12]) for g in logs)
        print(f"span {span} {a}: {len(logs)} logs; {dict(t0)}")
# DisputePrice by requester (topic1 = adapter), from any contract (the OO version is not assumed)
dp = topic("DisputePrice(address,address,address,bytes32,uint256,bytes,int256)")
pp = topic("ProposePrice(address,address,bytes32,uint256,bytes,int256,uint256,address)")
for a in addrs[:4]:
    pad = "0x" + "0" * 24 + a[2:].lower()
    for nm, tp in (("DisputePrice", dp), ("ProposePrice", pp)):
        try:
            logs = rpc("eth_getLogs", [{"fromBlock": hex(bn - 20000), "toBlock": hex(bn), "topics": [tp, pad]}])
            print(f"{nm} with requester {a}, last 20,000 blocks: {len(logs)}; contracts:",
                  Counter(g["address"] for g in logs).most_common(3))
        except Exception as e:  # noqa: BLE001
            print(f"{nm} {a}: {repr(e)[:160]}")
