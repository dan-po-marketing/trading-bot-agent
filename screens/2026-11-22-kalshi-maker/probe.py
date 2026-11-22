"""Director probe, 2026-11-22 (data access only, no outcome scored): for family K on Kalshi, does the public API give,
keyless from a runner, (1) each series' fee type, (2) minute candlesticks with the best YES bid and ask, (3) live order
books, (4) enough settled markets in the busy series over the last 30 days?"""
from __future__ import annotations

import json
import time
from collections import Counter

from lab import common as c

K = "https://api.elections.kalshi.com/trade-api/v2"
SERIES = ["KXNBAGAME", "KXNHLGAME", "KXNCAAMBGAME", "KXNFLGAME", "KXNCAAFGAME", "KXEPLGAME", "KXHIGHNY", "KXBTCD"]


def main() -> None:
    now = int(time.time())
    for s in SERIES:
        try:
            ser = c.get(f"{K}/series/{s}").get("series", {})
            print(s, "series:", json.dumps({k: ser.get(k) for k in ("title", "category", "frequency", "fee_type",
                                                                      "fee_multiplier", "tags")})[:300])
        except Exception as e:  # noqa: BLE001
            print(s, "series failed:", repr(e)[:150])
            continue
        ms, cursor = [], None
        for _ in range(10):
            q = {"series_ticker": s, "status": "settled", "limit": 1000, "min_close_ts": now - 30 * 86400}
            if cursor:
                q["cursor"] = cursor
            r = c.get(f"{K}/markets", **q)
            ms += r.get("markets", [])
            cursor = r.get("cursor")
            if not cursor or not r.get("markets"):
                break
        vol = [m.get("volume") or 0 for m in ms]
        print(f"  settled in 30 d: {len(ms)} markets, events {len({m.get('event_ticker') for m in ms})}, "
              f"volume median {sorted(vol)[len(vol) // 2] if vol else None}, results {Counter(m.get('result') for m in ms)}")
        if not ms:
            continue
        print("  market keys:", sorted(ms[0].keys()))
        m = sorted(ms, key=lambda x: x.get("volume") or 0)[len(ms) // 2]
        print("  example:", json.dumps({k: m.get(k) for k in ("ticker", "event_ticker", "yes_sub_title", "open_time",
                                                             "close_time", "expected_expiration_time",
                                                             "result", "volume", "last_price", "settlement_value")}))
        ot, ct = int(c.parse(m["open_time"]).timestamp()), int(c.parse(m["close_time"]).timestamp())
        try:
            cs = c.get(f"{K}/series/{s}/markets/{m['ticker']}/candlesticks", start_ts=max(ot, ct - 3 * 86400),
                       end_ts=ct, period_interval=1)
            cl = cs.get("candlesticks", [])
            print(f"  candlesticks (1 min): {len(cl)}; first:", json.dumps(cl[0] if cl else None)[:600])
        except Exception as e:  # noqa: BLE001
            print("  candlesticks failed:", repr(e)[:200])
        n, cursor, sides = 0, None, Counter()
        for _ in range(30):
            q = {"ticker": m["ticker"], "limit": 1000}
            if cursor:
                q["cursor"] = cursor
            tr = c.get(f"{K}/markets/trades", **q)
            ts = tr.get("trades", [])
            n += len(ts)
            sides.update(t.get("taker_side") for t in ts)
            cursor = tr.get("cursor")
            if not cursor or not ts:
                break
        print(f"  trades: {n}, taker sides {dict(sides)}; one:", json.dumps(ts[0] if ts else None)[:400])
    try:
        r = c.get(f"{K}/markets", series_ticker="KXNBAGAME", status="open", limit=20)
        for m in r.get("markets", [])[:3]:
            ob = c.get(f"{K}/markets/{m['ticker']}/orderbook", depth=5)
            print("open book", m["ticker"], json.dumps(ob)[:500])
            print("  market quote fields:", {k: m.get(k) for k in ("yes_bid", "yes_ask", "no_bid", "no_ask",
                                                                   "yes_bid_dollars", "yes_ask_dollars", "volume")})
    except Exception as e:  # noqa: BLE001
        print("orderbook failed:", repr(e)[:200])


if __name__ == "__main__":
    main()
