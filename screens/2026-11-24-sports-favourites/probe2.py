"""Probe 2 for screen 2026-11-24-sports-favourites: listing shape and fee schedules only. Uses one day before the
window (10-20) and currently open games. No outcome is compared with any price.
    --run screens 2026-11-24-sports-favourites/probe2.py
"""
from __future__ import annotations

import json
from collections import Counter

from lab import common as c

GAMMA = "https://gamma-api.polymarket.com"


def listing(tag: str, closed: str, a: str, b: str) -> list[dict]:
    out, off = [], 0
    while off <= 2000:
        r = c.get(f"{GAMMA}/events", tag_slug=tag, closed=closed, limit=100, offset=off, end_date_min=a,
                  end_date_max=b)
        out += r
        if len(r) < 100:
            break
        off += 100
    return out


def main() -> None:
    for tag in ("games", "sports"):
        evs = listing(tag, "true", "2026-10-20T00:00:00Z", "2026-10-21T00:00:00Z")
        g = [e for e in evs if e.get("gameId")]
        print(f"[{tag}] closed events ending 10-20: {len(evs)}, with gameId {len(g)}")
        print("  sport:", Counter(str(e.get("sport")) for e in g).most_common(40))
        print("  seriesSlug:", Counter(str(e.get("seriesSlug")) for e in g).most_common(15))
        ml = Counter()
        for e in g:
            k = [m for m in e.get("markets") or [] if m.get("sportsMarketType") == "moneyline"]
            ml[(len(k), tuple(sorted({len(json.loads(m.get('outcomes') or '[]')) for m in k})))] += 1
        print("  moneyline markets per game event (count, outcome counts):", ml.most_common(10))
        print("  no-gameId sample:", [e.get("slug") for e in evs if not e.get("gameId")][:8])
        print("  fee types (moneyline):", Counter((m.get("feeType"), json.dumps(m.get("feeSchedule"), sort_keys=True))
                                                for e in g for m in e.get("markets") or []
                                                if m.get("sportsMarketType") == "moneyline").most_common(6))
        print("  game teams sample:", [(e.get("slug"), e.get("startTime"), [t.get("name") if isinstance(t, dict) else t
                                       for t in (e.get("teams") or [])][:2]) for e in g[:5]])
    # forward costs: fee schedules of games open now
    op = listing("games", "false", "2026-11-24T12:00:00Z", "2026-11-26T00:00:00Z")
    og = [e for e in op if e.get("gameId")]
    print(f"open game events (start 11-24 12:00 .. 11-26): {len(op)}, with gameId {len(og)}")
    print("  open fee types (moneyline):", Counter((str(e.get("sport")), m.get("feeType"),
                                                    json.dumps(m.get("feeSchedule"), sort_keys=True))
                                                   for e in og for m in e.get("markets") or []
                                                   if m.get("sportsMarketType") == "moneyline").most_common(12))
    print("  open sports:", Counter(str(e.get("sport")) for e in og).most_common(30))


if __name__ == "__main__":
    main()
