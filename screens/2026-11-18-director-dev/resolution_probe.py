"""Director probe, 2026-11-18: which public signal marks a Polymarket market as finally resolved? Compares gamma
(closed, outcomePrices, umaResolutionStatuses) with the CLOB market (closed, tokens[].winner) for markets that closed
1-3 days ago and 8-12 days ago. Development only."""
from __future__ import annotations

from datetime import timedelta

from lab import common as c

GAMMA, CLOB = "https://gamma-api.polymarket.com", "https://clob.polymarket.com"


def main() -> None:
    now = c.now()
    for lo, hi in ((3, 1), (12, 8)):
        rows = c.get(f"{GAMMA}/markets", closed="true", limit=8, volume_num_min=5000,
                     end_date_min=c.iso(now - timedelta(days=lo)), end_date_max=c.iso(now - timedelta(days=hi)))
        print(f"--- markets that ended {hi}-{lo} days ago")
        for m in rows:
            cm = c.get(f"{CLOB}/markets/{m['conditionId']}")
            toks = [(t.get("outcome"), t.get("price"), t.get("winner")) for t in cm.get("tokens", [])]
            print(f"{m['slug'][:45]:45s} gamma closed={m.get('closed')} prices={m.get('outcomePrices')} "
                  f"uma={m.get('umaResolutionStatuses')} closedTime={m.get('closedTime')} | clob closed={cm.get('closed')} "
                  f"accepting={cm.get('accepting_orders')} tokens={toks}")


if __name__ == "__main__":
    main()
