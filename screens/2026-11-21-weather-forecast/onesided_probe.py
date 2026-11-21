"""Probe for the next run (no outcomes): how does CLOB /prices-history report a book that is one-sided or wide, for
the YES and the NO token of one market? If YES and NO midpoints stop summing to 1 on such books, a replay can drop
them, which E2's 11-19 screen could not. Compares live books with the latest history point of both tokens."""
from __future__ import annotations

import json
import time

from lab import common as c

GAMMA, CLOB = "https://gamma-api.polymarket.com", "https://clob.polymarket.com"


def top(tok):
    b = c.get(f"{CLOB}/book", token_id=tok)
    bids = sorted((float(x["price"]) for x in b.get("bids") or []), reverse=True)
    asks = sorted(float(x["price"]) for x in b.get("asks") or [])
    return (bids[0] if bids else None), (asks[0] if asks else None)


def last_mid(tok):
    now = int(time.time())
    h = c.get(f"{CLOB}/prices-history", market=tok, startTs=now - 3 * 3600, endTs=now, fidelity=1).get("history", [])
    return (h[-1]["p"], now - h[-1]["t"]) if h else (None, None)


def main() -> None:
    rows, kinds = [], {"one_sided": 0, "wide": 0, "tight": 0}
    for tag in ("highest-temperature", "sports"):
        evs = c.get(f"{GAMMA}/events", tag_slug=tag, closed="false", limit=40, order="volume", ascending="false")
        for e in evs:
            for m in (e.get("markets") or [])[:12]:
                toks = json.loads(m["clobTokenIds"]) if isinstance(m.get("clobTokenIds"), str) else m.get("clobTokenIds")
                if not toks or len(toks) != 2 or m.get("closed"):
                    continue
                try:
                    yb, ya = top(toks[0])
                except Exception:  # noqa: BLE001
                    continue
                k = "one_sided" if (yb is None or ya is None) else "wide" if ya - yb > 0.05 else "tight"
                if kinds[k] >= 12:
                    continue
                kinds[k] += 1
                try:
                    nb, na = top(toks[1])
                    m0, a0 = last_mid(toks[0])
                    m1, a1 = last_mid(toks[1])
                except Exception:  # noqa: BLE001
                    continue
                rows.append({"kind": k, "tag": tag, "yes_bid": yb, "yes_ask": ya, "no_bid": nb, "no_ask": na,
                             "hist_yes": m0, "hist_no": m1, "age_s": [a0, a1],
                             "sum": round(m0 + m1, 4) if m0 is not None and m1 is not None else None,
                             "q": (m.get("groupItemTitle") or m.get("question") or "")[:40]})
            if all(v >= 12 for v in kinds.values()):
                break
    for r in rows:
        print(json.dumps(r))
    print("counts:", kinds)


if __name__ == "__main__":
    main()
