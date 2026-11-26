"""Probe for screen S = 18 (family L, #25's revive): field meanings and API behaviour only, no returns.
1. Data API v2 /v2/trades by user: do taker_only, side, start and end filter? Page size, fields, oldest reachable row.
2. How fresh the public tape is: age of the newest global trade (how soon a follower could see a fill).
3. CLOB /prices-history windows at fidelity=1 for a closed market from August: spacing of points.
4. Gamma /markets lookups by several condition_ids at once, closed=true.
"""
from __future__ import annotations

import json
import time

from lab import common as c

DATA = "https://data-api.polymarket.com/v2"
GAMMA = "https://gamma-api.polymarket.com"
CLOB = "https://clob.polymarket.com"
# Data API v2 /v2/trades: 300 requests per 10 s published (docs.polymarket.com, rate limits) -> 18/s as in screen 17.
c.set_rate("data-api.polymarket.com", 18.0)

W = "0xef185339944167fa992958c53bc371464a8b4d70"   # a wallet from screen 25's list (public address)


def show(tag, j, n=2):
    rows = j.get("data") if isinstance(j, dict) else j
    rows = rows or []
    print(tag, "rows", len(rows), "keys", sorted(rows[0].keys()) if rows else None)
    for r in rows[:n]:
        print("   ", {k: r.get(k) for k in ("proxy_wallet", "side", "price", "size", "timestamp", "outcome_index",
                                            "condition_id", "slug", "event_slug", "title", "transaction_hash")})
    if isinstance(j, dict):
        print("    pagination", j.get("pagination"))
    return rows


# 1. by user
j = c.get(f"{DATA}/trades", user=W, limit=5)
r0 = show("user all", j)
j = c.get(f"{DATA}/trades", user=W, taker_only="true", limit=5)
r1 = show("user taker_only", j)
j = c.get(f"{DATA}/trades", user=W, taker_only="true", side="BUY", limit=5)
r2 = show("user taker_only BUY", j)
# start/end filters (epoch seconds), Aug 2026
a, b = 1785542400, 1786147200   # 2026-08-01 .. 2026-08-08
for kw in ({"start": a, "end": b}, {"start_ts": a, "end_ts": b}, {"after": a, "before": b}):
    j = c.get(f"{DATA}/trades", user=W, taker_only="true", limit=5, **kw)
    rows = j.get("data") or []
    print("filter", kw, "first ts", [r.get("timestamp") for r in rows[:5]])
# paging depth: walk 3 pages of 1000
cur, n, oldest = None, 0, None
for i in range(3):
    p = dict(user=W, taker_only="true", limit=1000)
    if cur:
        p["cursor"] = cur
    j = c.get(f"{DATA}/trades", **p)
    rows = j.get("data") or []
    n += len(rows)
    if rows:
        oldest = rows[-1]["timestamp"]
    cur = (j.get("pagination") or {}).get("next_cursor")
    print("page", i, len(rows), "oldest", c.iso(oldest) if oldest else None, "next", bool(cur))
    if not cur:
        break
# does a taker_only row of this wallet mean the wallet was the taker? compare with the full rows of one tx
if r1:
    tx = r1[0].get("transaction_hash")
    cid = r1[0].get("condition_id")
    j = c.get(f"{DATA}/trades", condition=cid, taker_only="false", limit=1000)
    same = [x for x in (j.get("data") or []) if x.get("transaction_hash") == tx]
    print("rows sharing the tx in the full tape:", len(same))
    for x in same[:6]:
        print("   ", x.get("proxy_wallet")[:10], x.get("side"), x.get("price"), x.get("size"), x.get("outcome_index"),
              x.get("is_taker", x.get("taker")), {k: x[k] for k in x if k.startswith("maker") or k.startswith("taker")})

# 2. freshness of the global tape
for i in range(3):
    j = c.get(f"{DATA}/trades", limit=20, taker_only="true")
    rows = j.get("data") or []
    ts = max(r["timestamp"] for r in rows) if rows else None
    print("global newest trade age s:", round(time.time() - ts, 1) if ts else None)
    time.sleep(5)

# 3. CLOB windows on an August market of this wallet, if any
aug = None
cur = None
for i in range(10):
    p = dict(user=W, taker_only="true", limit=1000)
    if cur:
        p["cursor"] = cur
    j = c.get(f"{DATA}/trades", **p)
    rows = j.get("data") or []
    for r in rows:
        if a <= r["timestamp"] <= b:
            aug = r
            break
    cur = (j.get("pagination") or {}).get("next_cursor")
    if aug or not cur:
        break
print("august row", {k: aug.get(k) for k in ("timestamp", "token_id", "condition_id", "slug", "price")} if aug else None)
if aug:
    t0 = aug["timestamp"]
    h = c.get(f"{CLOB}/prices-history", market=aug["token_id"], startTs=t0 - 60, endTs=t0 + 660, fidelity=1)
    pts = h.get("history") or []
    print("clob window points", len(pts), [(p["t"] - t0, p["p"]) for p in pts[:14]])
    # 4. gamma by condition ids (two at once)
    cids = [aug["condition_id"]] + ([r1[0]["condition_id"]] if r1 else [])
    g = c.get(f"{GAMMA}/markets", condition_ids=cids, closed="true")
    print("gamma rows", len(g))
    for x in g[:2]:
        print("   ", {k: x.get(k) for k in ("conditionId", "slug", "endDate", "closedTime", "closed", "outcomePrices",
                                          "feesEnabled", "feeSchedule", "umaResolutionStatus", "volumeNum")},
              "event", (x.get("events") or [{}])[0].get("slug"))
    # repeated-param form
    import urllib.parse
    q = "&".join(f"condition_ids={urllib.parse.quote(x)}" for x in cids) + "&closed=true"
    g2 = json.loads(c._send(__import__("urllib.request").request.Request(f"{GAMMA}/markets?{q}", headers=c.HEADERS)))
    print("gamma repeated-param rows", len(g2))
