"""Director probe 7, 2026-11-28 (coverage only: counts of unlock events and the schedule's format; no price, no
return). Downloads DefiLlama's public emission schedules (375 protocols), maps them to symbols (coins.llama.fi) and to
Binance USD-M perpetuals (data.binance.vision listing), and counts cliff unlocks a month, with their size against
the schedule's unlocked supply just before.
    --run screens 2026-11-28-dispute-discount/probe7.py
"""
from __future__ import annotations

import gzip
import json
import re
import urllib.error
from collections import Counter, defaultdict
from concurrent.futures import ThreadPoolExecutor
from datetime import datetime, timezone
from pathlib import Path

from lab import common as c

WORK = c.ROOT / "logs" / "screen-2026-11-28-unlocks"
WORK.mkdir(parents=True, exist_ok=True)
DS = "https://defillama-datasets.llama.fi"
c.set_rate("defillama-datasets.llama.fi", 4.0)   # public dataset host (static JSON); no published limit
c.set_rate("coins.llama.fi", 2.0)                # free API, published 500 requests a minute; far below


def emissions(slug):
    f = WORK / "emissions" / f"{slug}.json.gz"
    if f.exists():
        return json.loads(gzip.decompress(f.read_bytes()))
    try:
        r = c.get(f"{DS}/emissions/{slug}")
    except Exception as e:  # noqa: BLE001
        return {"_error": repr(e)[:120]}
    f.parent.mkdir(parents=True, exist_ok=True)
    f.write_bytes(gzip.compress(json.dumps(r).encode()))
    return r


lst = c.get(f"{DS}/emissionsProtocolsList")
with ThreadPoolExecutor(4) as ex:
    em = dict(zip(lst, ex.map(emissions, lst)))
err = [s for s, r in em.items() if "_error" in r]
print(f"{len(lst)} protocols, {len(err)} failed")
ex_ = em.get("arbitrum") or {}
dd = ex_.get("documentedData")
print("documentedData type", type(dd).__name__, "keys" if isinstance(dd, dict) else "", list(dd)[:10] if isinstance(dd, dict) else "")
if isinstance(dd, dict):
    d0 = dd.get("data")
    print(" documentedData.data:", type(d0).__name__, len(d0) if hasattr(d0, "__len__") else "",
          json.dumps(d0[0])[:400] if isinstance(d0, list) and d0 else "")
print("supplyMetrics:", json.dumps(ex_.get("supplyMetrics"))[:300])
print("unlockEvents sample:", json.dumps((ex_.get("metadata") or {}).get("unlockEvents", [])[:2])[:500])

# symbols via coins.llama.fi
gids = sorted({r.get("gecko_id") for r in em.values() if isinstance(r, dict) and r.get("gecko_id")})
sym = {}
for i in range(0, len(gids), 60):
    keys = ",".join(f"coingecko:{g}" for g in gids[i:i + 60])
    try:
        r = c.get(f"https://coins.llama.fi/prices/current/{keys}")
        for k, v in (r.get("coins") or {}).items():
            sym[k.split(":", 1)[1]] = (v.get("symbol") or "").upper()
    except Exception as e:  # noqa: BLE001
        print("coins batch", i, repr(e)[:100])
print(f"gecko ids {len(gids)}, symbols {len(sym)}")

# Binance USD-M perps that have monthly klines in 2026-10 (S3 listing)
perps = set()
marker = ""
while True:
    url = ("https://s3-ap-northeast-1.amazonaws.com/data.binance.vision?delimiter=/&prefix=data/futures/um/monthly/"
           f"klines/{'&marker=' + marker if marker else ''}")
    txt = c.get_text(url)
    ps = re.findall(r"<Prefix>data/futures/um/monthly/klines/([A-Z0-9]+)/</Prefix>", txt)
    perps |= set(ps)
    if "<IsTruncated>true</IsTruncated>" in txt and ps:
        marker = f"data/futures/um/monthly/klines/{ps[-1]}/"
    else:
        break
usdt = {p[:-4]: p for p in perps if p.endswith("USDT")}
print(f"Binance USD-M symbols with monthly klines: {len(perps)}; USDT: {len(usdt)}")


def perp_for(s):
    for k in (s, f"1000{s}", f"1000000{s}"):
        if k in usdt:
            return usdt[k]
    return None


t0, t1 = datetime(2025, 1, 1, tzinfo=timezone.utc).timestamp(), datetime(2026, 11, 20, tzinfo=timezone.utc).timestamp()
by_month, sizes, matched = Counter(), [], set()
cats = Counter()
per_token = Counter()
for slug, r in em.items():
    if not isinstance(r, dict) or "_error" in r:
        continue
    s = sym.get(r.get("gecko_id") or "")
    p = perp_for(s) if s else None
    if not p:
        continue
    matched.add(slug)
    evs = (r.get("metadata") or {}).get("events") or []
    # cumulative cliff + linear schedule is not reconstructed here: size against the schedule's total of events
    # before t (cliffs and linear starts counted at their full size) is a rough coverage proxy only
    cliff = defaultdict(float)
    for e in evs:
        if e.get("unlockType") != "cliff" or not e.get("timestamp"):
            continue
        cliff[int(e["timestamp"])] += sum(float(x) for x in (e.get("noOfTokens") or []) if x is not None)
    allev = sorted((int(e["timestamp"]), sum(float(x) for x in (e.get("noOfTokens") or []) if x is not None))
                   for e in evs if e.get("timestamp"))
    for ts, n in cliff.items():
        if not (t0 <= ts < t1):
            continue
        before = sum(v for t, v in allev if t < ts)
        frac = n / before if before > 0 else None
        if frac is None:
            continue
        sizes.append(frac)
        if frac >= 0.01:
            by_month[datetime.fromtimestamp(ts, timezone.utc).strftime("%Y-%m")] += 1
            per_token[p] += 1
            cats.update({(e.get("category") or "?") for e in evs if int(e.get("timestamp") or 0) == ts})
print(f"protocols matched to a Binance USDT perp: {len(matched)}")
sizes.sort()
if sizes:
    print("cliff size vs schedule total before (quantiles 10/25/50/75/90%):",
          [round(sizes[int(len(sizes) * f)], 4) for f in (0.1, 0.25, 0.5, 0.75, 0.9)], "n", len(sizes))
print("cliff unlocks >= 1% a month (Binance-perp tokens):", dict(sorted(by_month.items())))
print("tokens with such unlocks:", len(per_token), "; most:", per_token.most_common(10))
print("categories:", cats.most_common(10))
