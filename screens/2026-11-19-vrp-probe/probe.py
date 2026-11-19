"""Director probe, 2026-11-19 (development only): can family J (volatility premium on 1-day crypto options) be screened
on history from a GitHub runner? Checks that Deribit's history host answers with trades of EXPIRED daily options, with
implied volatility, mark price and index price per trade, and that the 1-hour DVOL series is available."""
from __future__ import annotations

from collections import Counter
from datetime import timedelta

from lab import common as c

HIST, LIVE = "https://history.deribit.com/api/v2/public", "https://www.deribit.com/api/v2/public"


def main() -> None:
    c.set_rate("history.deribit.com", 5.0)    # unpublished separately; stay far below www.deribit.com's ~20/s
    t = c.parse("2026-10-20T08:00:00Z")      # a month back: the dailies traded then have all expired
    a, b = int(t.timestamp() * 1000), int((t + timedelta(hours=1)).timestamp() * 1000)
    r = c.get(f"{HIST}/get_last_trades_by_currency_and_time", currency="BTC", kind="option", start_timestamp=a,
              end_timestamp=b, count=1000, sorting="asc").get("result", {})
    tr = r.get("trades", [])
    print(f"BTC option trades 2026-10-20 08:00-09:00 UTC: {len(tr)} (has_more={r.get('has_more')})")
    if tr:
        print("fields:", sorted(tr[0].keys()))
        exp = Counter(x["instrument_name"].split("-")[1] for x in tr)
        print("expiries traded:", exp.most_common(6))
        d1 = [x for x in tr if x["instrument_name"].split("-")[1] == "21OCT26"]
        for x in d1[:6]:
            print("  ", x["instrument_name"], "price", x.get("price"), "mark", x.get("mark_price"), "iv", x.get("iv"),
                  "index", x.get("index_price"), "dir", x.get("direction"), "amount", x.get("amount"))
    v = c.get(f"{LIVE}/get_volatility_index_data", currency="BTC", start_timestamp=a - 7 * 86400000, end_timestamp=a,
              resolution="3600").get("result", {})
    d = v.get("data", [])
    print(f"DVOL hourly points over the 7 days before: {len(d)}; last {d[-1] if d else None}")


if __name__ == "__main__":
    main()
