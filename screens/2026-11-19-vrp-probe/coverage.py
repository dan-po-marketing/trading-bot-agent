"""Why did the J replay keep only 99 of 364 days? Count cached next-day trades by month, show the delivery-price date
range, and list the expiry codes traded at 08:00-09:00 UTC on one early day. Development only."""
from __future__ import annotations

import json
from collections import Counter

from lab import common as c

HIST, LIVE = "https://history.deribit.com/api/v2/public", "https://www.deribit.com/api/v2/public"
CACHE = c.ROOT / "experiments" / "E2-endgame-favourites" / "cache" / "screen-2026-11-19-vrp"


def main() -> None:
    n, empty = Counter(), Counter()
    for f in sorted(CACHE.glob("trades-*.json")):
        m = f.name[7:14]
        n[m] += 1
        empty[m] += not json.loads(f.read_text())
    print("days cached / empty by month:", [(m, n[m], empty[m]) for m in sorted(n)])
    r = c.get(f"{LIVE}/get_delivery_prices", index_name="btc_usd", offset=0, count=1000)["result"]
    d = [x["date"] for x in r.get("data", [])]
    print("delivery prices:", len(d), "records_total", r.get("records_total"), "newest", d[:2], "oldest", d[-2:])
    c.set_rate("history.deribit.com", 5.0)
    t0 = c.parse("2026-03-10T08:00:00Z")
    q = c.get(f"{HIST}/get_last_trades_by_currency_and_time", currency="BTC", kind="option",
              start_timestamp=int(t0.timestamp() * 1000), end_timestamp=int(t0.timestamp() * 1000) + 3600000,
              count=1000, sorting="asc")["result"]
    tr = q.get("trades", [])
    print("2026-03-10 08:00-09:00:", len(tr), "trades; expiries", Counter(x["instrument_name"].split("-")[1] for x in tr).most_common(5))


if __name__ == "__main__":
    main()
