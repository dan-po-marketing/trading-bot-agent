"""Director probe 6, 2026-11-28 (coverage only; no price is read): is a token-unlock calendar reachable keyless from a
runner (DefiLlama's public dataset host, which its website's Unlocks page loads)? Prints status, keys and counts.
    --run screens 2026-11-28-dispute-discount/probe6.py
"""
from __future__ import annotations

import json
import urllib.error
from collections import Counter

from lab import common as c

c.set_rate("defillama-datasets.llama.fi", 2.0)   # public dataset host; no published limit; a handful of requests
c.set_rate("api.llama.fi", 2.0)                   # free API: published 500 requests a minute; far below
URLS = ["https://defillama-datasets.llama.fi/emissionsProtocolsList",
        "https://api.llama.fi/emissions",
        "https://defillama-datasets.llama.fi/emissions/arbitrum",
        "https://api.llama.fi/emission/arbitrum"]
lst = None
for u in URLS:
    try:
        r = c.get(u)
    except urllib.error.HTTPError as e:
        print(u, "HTTP", e.code)
        continue
    except Exception as e:  # noqa: BLE001
        print(u, repr(e)[:150])
        continue
    if isinstance(r, list):
        print(u, f"list of {len(r)}; first:", json.dumps(r[0])[:300] if r else None)
        if u.endswith("emissionsProtocolsList"):
            lst = r
    elif isinstance(r, dict):
        print(u, "dict keys:", list(r)[:30])
        body = r.get("body")
        if isinstance(body, str):
            try:
                b = json.loads(body)
                print("  body keys:", list(b)[:30])
                md = b.get("metadata") or {}
                print("  metadata keys:", list(md)[:20])
                ev = md.get("events") or []
                print(f"  events: {len(ev)}; first two:", json.dumps(ev[:2])[:600])
            except json.JSONDecodeError:
                print("  body not json")
        else:
            md = r.get("metadata") or {}
            print("  metadata keys:", list(md)[:20])
            ev = md.get("events") or []
            print(f"  events: {len(ev)}; first two:", json.dumps(ev[:2])[:600])
    else:
        print(u, type(r))
if lst:
    print("protocols listed:", len(lst), "; sample:", lst[:10])
