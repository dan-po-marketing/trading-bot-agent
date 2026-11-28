"""Director probe 8, 2026-11-28 (format only; no price): the fields of DefiLlama's unlock events (cliff and linear),
so the protocol can define an unlock's size against the schedule's supply exactly.
    --run screens 2026-11-28-dispute-discount/probe8.py
"""
from __future__ import annotations

import gzip
import json
from collections import Counter

from lab import common as c

WORK = c.ROOT / "logs" / "screen-2026-11-28-unlocks" / "emissions"
keys, types, desc = Counter(), Counter(), Counter()
for f in sorted(WORK.glob("*.json.gz")):
    r = json.loads(gzip.decompress(f.read_bytes()))
    for e in (r.get("metadata") or {}).get("events") or []:
        keys[tuple(sorted(e))] += 1
        types[e.get("unlockType")] += 1
        d = (e.get("description") or "")
        desc[d.split(" tokens")[0][:40]] += 1
print("event key sets:", keys.most_common(6))
print("unlock types:", types.most_common())
print("description starts:", desc.most_common(8))
for slug in ("arbitrum", "sei", "renzo"):
    f = WORK / f"{slug}.json.gz"
    if not f.exists():
        continue
    r = json.loads(gzip.decompress(f.read_bytes()))
    md = r.get("metadata") or {}
    print(f"\n{slug}: total {md.get('total')}, token {md.get('token')}, overrideMaxSupply {md.get('overrideMaxSupply')}, "
          f"categories {json.dumps(r.get('categories'))[:200]}")
    lin = [e for e in md.get("events") or [] if e.get("unlockType") == "linear"][:2]
    cl = [e for e in md.get("events") or [] if e.get("unlockType") == "cliff"][-2:]
    print(" linear:", json.dumps(lin)[:700])
    print(" cliff:", json.dumps(cl)[:500])
    uc = r.get("unlockUsdChart")
    print(" unlockUsdChart:", type(uc).__name__, (json.dumps(uc[:2]) if isinstance(uc, list) else "")[:200])
