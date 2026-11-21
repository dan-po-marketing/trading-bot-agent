"""Director probe, 2026-11-21 (data access only, no outcomes scored): does Kalshi's public API give, keyless from a
runner, (1) settled markets of a recurring series, (2) their full trade history with prices and times, (3) live order
books? This decides whether family G (Polymarket vs Kalshi) can be screened and family K (maker fills) simulated."""
from __future__ import annotations

import json
from collections import Counter

from lab import common as c

K = "https://api.elections.kalshi.com/trade-api/v2"


def main() -> None:
    try:
        t = c.get(f"{K}/markets/trades", limit=5)
        print("recent trades:", json.dumps(t.get("trades", [])[:2])[:600])
    except Exception as e:  # noqa: BLE001
        print("trades failed:", repr(e)[:200])
    for series in ("KXNBAGAME", "KXNFLGAME", "KXHIGHNY", "KXFED"):
        try:
            r = c.get(f"{K}/markets", series_ticker=series, status="settled", limit=200)
        except Exception as e:  # noqa: BLE001
            print(series, "markets failed:", repr(e)[:150])
            continue
        ms = r.get("markets", [])
        print(f"{series}: {len(ms)} settled markets in the first page; close times "
              f"{min((m.get('close_time') or '') for m in ms) if ms else None} .. "
              f"{max((m.get('close_time') or '') for m in ms) if ms else None}; results {Counter(m.get('result') for m in ms)}")
        if not ms:
            continue
        m = sorted(ms, key=lambda x: x.get("close_time") or "")[len(ms) // 2]
        print("  example:", {k: m.get(k) for k in ("ticker", "event_ticker", "title", "yes_sub_title", "open_time",
                                                   "close_time", "result", "volume", "last_price")})
        n, cursor, first, last = 0, None, None, None
        for _ in range(20):
            q = {"ticker": m["ticker"], "limit": 1000}
            if cursor:
                q["cursor"] = cursor
            tr = c.get(f"{K}/markets/trades", **q)
            ts = tr.get("trades", [])
            n += len(ts)
            if ts:
                last = last or ts[0].get("created_time")
                first = ts[-1].get("created_time")
            cursor = tr.get("cursor")
            if not cursor or not ts:
                break
        print(f"  trades for {m['ticker']}: {n}, from {first} to {last}; fields "
              f"{sorted((ts or [{}])[0].keys()) if ts else None}")
    try:
        r = c.get(f"{K}/markets", series_ticker="KXNBAGAME", status="open", limit=5)
        ms = r.get("markets", [])
        if ms:
            ob = c.get(f"{K}/markets/{ms[0]['ticker']}/orderbook")
            print("open orderbook keys:", list((ob.get("orderbook") or {}).keys()),
                  json.dumps(ob.get("orderbook"))[:300])
    except Exception as e:  # noqa: BLE001
        print("orderbook failed:", repr(e)[:200])


if __name__ == "__main__":
    main()
