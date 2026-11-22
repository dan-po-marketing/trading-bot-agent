"""Director probe 3, 2026-11-22 (listing behaviour only, no outcome scored): does `/markets` without a status filter
return open, closed and settled markets together when `min_close_ts` is set? Two requests."""
from __future__ import annotations

import time
from collections import Counter

from lab import common as c

K = "https://api.elections.kalshi.com/trade-api/v2"

now = int(time.time())
r = c.get(f"{K}/markets", series_ticker="KXNBAGAME", limit=1000, min_close_ts=now - 2 * 86400)
ms = r.get("markets", [])
print("no status filter:", len(ms), "markets; statuses", Counter(m.get("status") for m in ms), "cursor",
      bool(r.get("cursor")))
print("close range", min(m["close_time"] for m in ms), max(m["close_time"] for m in ms))
print("occurrence range", min(m["occurrence_datetime"] for m in ms), max(m["occurrence_datetime"] for m in ms))
op = [m for m in ms if m.get("status") in ("active", "open")]
if op:
    m = op[0]
    print("open example:", {k: m.get(k) for k in ("ticker", "status", "open_time", "close_time", "occurrence_datetime",
                                                  "yes_bid_dollars", "yes_ask_dollars", "no_bid_dollars", "result")})
one = c.get(f"{K}/markets/{ms[0]['ticker']}").get("market", {})
print("single market keys ok:", {k: one.get(k) for k in ("ticker", "status", "result", "settlement_value_dollars",
                                                       "yes_bid_dollars", "no_bid_dollars")})
