"""Director probe, 2026-11-19 (development only, never counts toward any bar).

Before replaying E2's rule (end-game favourites) on history, answer three questions about the public endpoints:
A. Can gamma list every closed market ending in a window (deep offsets, volume filters)?
B. What time resolution does CLOB /prices-history give for a market that has closed?
C. Is a /prices-history point the book midpoint or the last trade? (Compared with the live book for open markets.)
"""
from __future__ import annotations

import json
import urllib.error
from collections import Counter
from datetime import timedelta

from lab import common as c

GAMMA, CLOB = "https://gamma-api.polymarket.com", "https://clob.polymarket.com"


def jl(x):
    return json.loads(x) if isinstance(x, str) else (x or [])


def page_all(q: dict, max_pages: int = 80):
    rows, err = [], None
    for page in range(max_pages):
        try:
            r = c.get(f"{GAMMA}/markets", offset=page * 100, limit=100, **q)
        except urllib.error.HTTPError as e:
            err = f"HTTP {e.code} at offset {page * 100}"
            break
        rows += r
        if len(r) < 100:
            break
    return rows, err


def main() -> None:
    a, b = "2026-11-10T00:00:00Z", "2026-11-11T00:00:00Z"
    print("=== A. closed markets ending", a, "..", b)
    for vmin in (None, 1, 1000):
        q = {"closed": "true", "end_date_min": a, "end_date_max": b}
        if vmin is not None:
            q["volume_num_min"] = vmin
        rows, err = page_all(q)
        ids = {r["id"] for r in rows}
        pre = Counter("-".join(str(r.get("slug", "")).split("-")[:2]) for r in rows).most_common(12)
        print(f"volume_num_min={vmin}: rows {len(rows)}, unique {len(ids)}, stopped: {err}; top slug prefixes {pre}")
        if vmin == 1:
            keep = rows
    binary = [r for r in keep if len(jl(r.get("outcomes"))) == 2]
    print("binary:", len(binary), "feeType:", Counter(str(r.get("feeType")) for r in binary).most_common(8))
    print("outcomePrices of closed binaries:", Counter(tuple(jl(r.get("outcomePrices"))) for r in binary).most_common(6))
    dur = Counter()
    for r in binary:
        try:
            d = (c.parse(r["endDate"]) - c.parse(r.get("startDate") or r.get("createdAt"))).total_seconds() / 3600
            dur["<1h" if d < 1 else "1-24h" if d < 24 else "1-7d" if d < 168 else ">7d"] += 1
        except Exception:  # noqa: BLE001
            dur["?"] += 1
    print("duration (start->end):", dur)
    vols = sorted(float(r.get("volumeNum") or 0) for r in binary)
    print("final volume quantiles:", [round(vols[int(q * (len(vols) - 1))]) for q in (0.1, 0.25, 0.5, 0.75, 0.9)])
    print("sample fields:", sorted(binary[0].keys())[:80] if binary else None)

    print("\n=== B. prices-history for closed markets")
    sample = [r for r in binary if float(r.get("volumeNum") or 0) > 20000
              and not str(r.get("slug", "")).startswith(("btc-", "eth-", "sol-", "xrp-"))][:3]
    sample += [r for r in binary if str(r.get("slug", "")).startswith(("btc-updown-15m", "eth-updown-15m"))][:1]
    for r in sample:
        tok = jl(r.get("clobTokenIds"))[0]
        end = c.parse(r["endDate"])
        print(f"- {r['slug'][:60]} end {r['endDate']} closedTime {r.get('closedTime')} start {r.get('startDate')} "
              f"vol {float(r.get('volumeNum') or 0):,.0f} prices {r.get('outcomePrices')}")
        for params in ({"interval": "max", "fidelity": 60},
                       {"startTs": int((end - timedelta(days=3)).timestamp()), "endTs": int(end.timestamp()), "fidelity": 60},
                       {"startTs": int((end - timedelta(hours=12)).timestamp()), "endTs": int(end.timestamp()), "fidelity": 1}):
            try:
                h = c.get(f"{CLOB}/prices-history", market=tok, **params).get("history", [])
            except Exception as e:  # noqa: BLE001
                print("   ", params, "->", repr(e)[:150])
                continue
            gaps = [h[i + 1]["t"] - h[i]["t"] for i in range(len(h) - 1)]
            print(f"    {params}: {len(h)} points; first {c.iso(h[0]['t']) if h else None} last {c.iso(h[-1]['t']) if h else None}; "
                  f"median gap {sorted(gaps)[len(gaps) // 2] if gaps else None}s; head {h[:3]} tail {h[-3:]}")

    print("\n=== C. history point vs live book (open markets)")
    now = c.now()
    live = c.get(f"{GAMMA}/markets", closed="false", limit=100, volume_num_min=20000, end_date_min=c.iso(now),
                 end_date_max=c.iso(now + timedelta(days=3)))
    live = [m for m in live if len(jl(m.get("outcomes"))) == 2 and m.get("enableOrderBook")][:8]
    for m in live:
        tok = jl(m.get("clobTokenIds"))[0]
        bk = c.get(f"{CLOB}/book", token_id=tok)
        asks = sorted(float(x["price"]) for x in bk.get("asks") or [])
        bids = sorted((float(x["price"]) for x in bk.get("bids") or []), reverse=True)
        mid = c.get(f"{CLOB}/midpoint", token_id=tok).get("mid")
        ltp = c.get(f"{CLOB}/last-trade-price", token_id=tok)
        h = c.get(f"{CLOB}/prices-history", market=tok, startTs=int((now - timedelta(hours=3)).timestamp()),
                  endTs=int(now.timestamp()), fidelity=1).get("history", [])
        print(f"- {m['slug'][:50]:50s} bid {bids[0] if bids else None} ask {asks[0] if asks else None} mid {mid} "
              f"last trade {ltp} | history tail {[(c.iso(x['t'])[11:16], x['p']) for x in h[-4:]]} | gamma {m.get('outcomePrices')}")


if __name__ == "__main__":
    main()
