"""Probe for screen S = 23 (family L, new mechanism: large first bets from brand-new wallets).
API behaviour and unit counts only. No price is compared with any outcome; no return is computed.
1. Data API v2 global /v2/trades: fields; do filterType/filterAmount, side, start/end filter the global tape?
2. Paging depth of a filtered global tape (rows per page, time span per page).
3. Per-wallet freshness test: /v2/trades?user=W&end=t-1 (any trade before t?).
4. Gamma lookup of the markets behind large buys: category hints (sports fee schedule, tags) for the count.
"""
from __future__ import annotations

import collections
import time

from lab import common as c

DATA = "https://data-api.polymarket.com/v2"
GAMMA = "https://gamma-api.polymarket.com"
# Data API v2 /v2/trades: 300 requests per 10 s published (docs.polymarket.com, rate limits) -> 18/s as in screen 17.
c.set_rate("data-api.polymarket.com", 18.0)


def rows_of(j):
    return (j.get("data") if isinstance(j, dict) else j) or []


j = c.get(f"{DATA}/trades", limit=3, taker_only="true")
r = rows_of(j)
print("global keys", sorted(r[0].keys()) if r else None)
print("pagination", j.get("pagination") if isinstance(j, dict) else None)

for kw in ({"filterType": "CASH", "filterAmount": 5000}, {"min_amount": 5000}, {"min_size": 5000},
           {"min_cash": 5000}, {"filter_type": "CASH", "filter_amount": 5000}):
    try:
        j = c.get(f"{DATA}/trades", limit=50, taker_only="true", **kw)
        rr = rows_of(j)
        cash = [float(x["price"]) * float(x["size"]) for x in rr]
        print("filter", kw, "rows", len(rr), "min cash", round(min(cash), 1) if cash else None,
              "share >= 5000", round(sum(v >= 5000 for v in cash) / max(len(cash), 1), 2))
    except Exception as e:  # noqa: BLE001
        print("filter", kw, "error", str(e)[:120])

now = int(time.time())
for kw in ({"start": now - 86400 * 30, "end": now - 86400 * 29},):
    j = c.get(f"{DATA}/trades", limit=20, taker_only="true", **kw)
    rr = rows_of(j)
    print("global time filter", kw, "first ts age days", [round((now - x["timestamp"]) / 86400, 2) for x in rr[:5]])

# 2. paging depth of the best-working filter (decided by eye from the lines above; re-run with it if needed)
best = {"filterType": "CASH", "filterAmount": 5000}
cur, span = None, []
for i in range(3):
    p = dict(limit=1000, taker_only="true", side="BUY", **best)
    if cur:
        p["cursor"] = cur
    j = c.get(f"{DATA}/trades", **p)
    rr = rows_of(j)
    if rr:
        span.append((len(rr), c.iso(rr[0]["timestamp"]), c.iso(rr[-1]["timestamp"])))
        cash = [float(x["price"]) * float(x["size"]) for x in rr]
        sides = collections.Counter(x.get("side") for x in rr)
        print("page", i, len(rr), c.iso(rr[0]["timestamp"]), "->", c.iso(rr[-1]["timestamp"]),
              "min cash", round(min(cash), 1), "sides", dict(sides))
    cur = (j.get("pagination") or {}).get("next_cursor") if isinstance(j, dict) else None
    if not cur:
        print("no cursor")
        break
last_page = rr

# 3. freshness: for 40 large buys of the last page, does the wallet have any trade before the buy?
fresh, old, seen = 0, 0, set()
examples = []
for x in last_page[:400]:
    w = x["proxy_wallet"]
    if w in seen:
        continue
    seen.add(w)
    j = c.get(f"{DATA}/trades", user=w, limit=1, taker_only="false", end=int(x["timestamp"]) - 1)
    prev = rows_of(j)
    if prev and prev[0]["timestamp"] >= x["timestamp"]:
        print("end filter NOT respected for", w[:10])
    if prev:
        old += 1
    else:
        fresh += 1
        examples.append(x)
    if len(seen) >= 40:
        break
print("freshness sample: fresh", fresh, "old", old)

# 4. markets of the fresh examples: titles and fee schedules (category hints), no prices
cids = list({x["condition_id"] for x in examples})[:40]
if cids:
    import json
    import urllib.parse
    import urllib.request
    q = "&".join(f"condition_ids={urllib.parse.quote(v)}" for v in cids)
    g = json.loads(c._send(urllib.request.Request(f"{GAMMA}/markets?{q}&limit=100", headers=c.HEADERS)))
    g2 = json.loads(c._send(urllib.request.Request(f"{GAMMA}/markets?{q}&closed=true&limit=100", headers=c.HEADERS)))
    allm = {m["conditionId"]: m for m in list(g) + list(g2)}
    for x in examples[:40]:
        m = allm.get(x["condition_id"], {})
        fs = m.get("feeSchedule") or {}
        print("  fresh buy", round(float(x["price"]) * float(x["size"])), "$ |", (x.get("title") or "")[:60], "|",
              m.get("sportsMarketType"), "|", (fs.get("name") if isinstance(fs, dict) else fs),
              "|", (m.get("category") or ""), "| events", [e.get("slug", "")[:30] for e in (m.get("events") or [])[:1]])
