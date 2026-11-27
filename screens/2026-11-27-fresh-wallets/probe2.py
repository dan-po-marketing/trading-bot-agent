"""Probe 2 for screen S = 23 (family L): unit counts only. No price is compared with any outcome.
Over the last ~24 h of taker BUYs >= $1,000 (global tape, filterType=CASH), how many came from new wallets:
  - "first": no trade of the wallet before the buy;
  - "new7": every earlier trade of the wallet lies in the 7 days before the buy, and there are at most 20 of them.
Split by cash bucket, and by sports vs other (gamma: sportsMarketType or a sports fee schedule), for new7 only.
"""
from __future__ import annotations

import collections
import concurrent.futures as cf
import json
import time
import urllib.parse
import urllib.request

from lab import common as c

DATA = "https://data-api.polymarket.com/v2"
GAMMA = "https://gamma-api.polymarket.com"
# Data API v2 /v2/trades: 300 requests per 10 s published (docs.polymarket.com, rate limits) -> 18/s as in screen 17.
c.set_rate("data-api.polymarket.com", 18.0)


def rows_of(j):
    return (j.get("data") if isinstance(j, dict) else j) or []


t_end = int(time.time())
buys, cur = [], None
while True:
    p = dict(limit=1000, taker_only="true", side="BUY", filterType="CASH", filterAmount=1000)
    if cur:
        p["cursor"] = cur
    j = c.get(f"{DATA}/trades", **p)
    rr = rows_of(j)
    buys += rr
    cur = (j.get("pagination") or {}).get("next_cursor")
    if not rr or not cur or rr[-1]["timestamp"] < t_end - 86400:
        break
buys = [x for x in buys if x["timestamp"] >= t_end - 86400]
print("buys >= $1k in 24 h:", len(buys), "unique wallets", len({x["proxy_wallet"] for x in buys}))

first_buy = {}
for x in sorted(buys, key=lambda r: r["timestamp"]):
    first_buy.setdefault(x["proxy_wallet"], x)


def hist(w_x):
    w, x = w_x
    j = c.get(f"{DATA}/trades", user=w, limit=100, taker_only="false", end=int(x["timestamp"]) - 1)
    prev = rows_of(j)
    return w, len(prev), (min(r["timestamp"] for r in prev) if prev else None)


info = {}
with cf.ThreadPoolExecutor(12) as ex:
    for w, n, oldest in ex.map(hist, first_buy.items()):
        info[w] = (n, oldest)

kinds = collections.Counter()
new7 = []
for w, x in first_buy.items():
    n, oldest = info[w]
    cash = float(x["price"]) * float(x["size"])
    b = "1-5k" if cash < 5000 else "5-20k" if cash < 20000 else "20k+"
    if n == 0:
        kinds[("first", b)] += 1
    if n <= 20 and (oldest is None or oldest >= x["timestamp"] - 7 * 86400) and n < 100:
        kinds[("new7", b)] += 1
        new7.append(x)
    kinds[("all", b)] += 1
for k in sorted(kinds):
    print(k, kinds[k])

cids = list({x["condition_id"] for x in new7})
meta = {}
for i in range(0, len(cids), 50):
    q = "&".join(f"condition_ids={urllib.parse.quote(v)}" for v in cids[i:i + 50])
    for extra in ("", "&closed=true"):
        g = json.loads(c._send(urllib.request.Request(f"{GAMMA}/markets?{q}&limit=100{extra}", headers=c.HEADERS)))
        for m in g:
            meta[m["conditionId"]] = m


def is_sports(m):
    fs = m.get("feeSchedule") or {}
    name = (fs.get("name") if isinstance(fs, dict) else str(fs)) or ""
    return bool(m.get("sportsMarketType")) or "sport" in name.lower()


def is_updown(x):
    s = (x.get("slug") or "") + " " + (x.get("title") or "")
    return "up-or-down" in s.lower() or "updown" in s.lower() or "up or down" in s.lower()


split = collections.Counter()
for x in new7:
    m = meta.get(x["condition_id"], {})
    k = "sports" if is_sports(m) else "updown" if is_updown(x) else "other" if m else "unknown"
    split[k] += 1
print("new7 first buys by kind:", dict(split))
others = [x for x in new7 if meta.get(x["condition_id"]) and not is_sports(meta[x["condition_id"]]) and not is_updown(x)]
for x in others[:25]:
    print("  ", round(float(x["price"]) * float(x["size"])), "$ at", round(float(x["price"]), 3), "|",
          (x.get("title") or "")[:70])
