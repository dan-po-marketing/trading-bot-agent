"""Coverage probe (before any freeze): Kalshi's 15-minute "up or down" series outside crypto.

Reads listing fields and rules text only: the wording of the settlement rule ("at least" or "above"), the number of
decimals the strike carries, fee type, the live route's historical cutoff, and the UTC hours at which windows open.
It never reads a quote, a trade, a result or a settlement value: those keys are dropped before anything is kept,
and the strikes themselves are not saved, only their decimal counts.

    --run screens 2026-12-10-kalshi-15m-ties/probe_rules.py
Output: work/rules.json
"""
from __future__ import annotations

import json
import re
from collections import Counter
from datetime import datetime, timezone

from lab import common as c

HERE = c.ROOT / "screens" / "2026-12-10-kalshi-15m-ties"
K = "https://api.elections.kalshi.com/trade-api/v2"
# Kalshi basic tier: its listing routes drew HTTP 429 above about 4 a second (LEARNINGS, 2026-11-30).
c.set_rate("api.elections.kalshi.com", 4.0)

SERIES = ["KXWTI15M", "KXGOLD15M", "KXSILVER15M", "KXNATGAS15M", "KXCOPPER15M", "KXPLATINUM15M", "KXPALLADIUM15M",
          "KXBRENT15M", "KXGBPUSD15M", "KXEURUSD15M", "KXUSDJPY15M", "KXAUDUSD15M", "KXUSDCAD15M", "KXUSDMXN15M",
          "KX2YRRATE15M", "KX5YRRATE15M", "KX10YRRATE15M", "KX30YRRATE15M", "KXINX15M"]
DROP = {"result", "expiration_value", "settlement_value", "settlement_value_dollars", "last_price", "last_price_dollars",
        "yes_bid", "yes_ask", "no_bid", "no_ask", "yes_bid_dollars", "yes_ask_dollars", "no_bid_dollars",
        "no_ask_dollars", "previous_price", "previous_price_dollars", "previous_yes_bid", "previous_yes_ask",
        "previous_yes_bid_dollars", "previous_yes_ask_dollars", "volume", "volume_fp", "volume_24h", "volume_24h_fp",
        "open_interest", "open_interest_fp", "liquidity", "liquidity_dollars", "yes_bid_size_fp", "yes_ask_size_fp",
        "notional_value", "notional_value_dollars", "floor_strike", "cap_strike", "functional_strike", "custom_strike"}
NUM = re.compile(r"\d[\d,]*\.?\d*")


def decimals(x) -> int | None:
    if x is None:
        return None
    s = repr(float(x)) if not isinstance(x, str) else x
    s = s.rstrip("0") if "." in s else s
    return len(s.split(".")[1]) if "." in s and s.split(".")[1] else 0


def main() -> int:
    out = {"cutoff": c.get(f"{K}/historical/cutoff"), "series": {}}
    for s in SERIES:
        row: dict = {}
        try:
            sr = (c.get(f"{K}/series/{s}") or {}).get("series") or {}
            row["fee_type"], row["fee_multiplier"] = sr.get("fee_type"), sr.get("fee_multiplier")
            row["frequency"] = sr.get("frequency")
            row["settlement_sources"] = [x.get("name") for x in (sr.get("settlement_sources") or [])]
            r = c.get(f"{K}/markets", series_ticker=s, status="settled", limit=1000)
            ms = r.get("markets") or []
            row["sample_markets"] = len(ms)
            if ms:
                m = ms[0]
                row["strike_type"] = m.get("strike_type")
                row["strike_decimals"] = dict(Counter(decimals(x.get("floor_strike")) for x in ms))
                row["rules_primary_masked"] = NUM.sub("#", m.get("rules_primary") or "")
                row["rules_secondary_masked"] = NUM.sub("#", m.get("rules_secondary") or "")[:600]
                row["has_at_least"] = sum(1 for x in ms if "at least" in (x.get("rules_primary") or ""))
                row["has_above"] = sum(1 for x in ms if " above " in (x.get("rules_primary") or ""))
                row["market_keys_kept"] = sorted(k for k in m.keys() if k not in DROP)
                hours = Counter(datetime.fromtimestamp(int(c.parse(x["open_time"]).timestamp()), timezone.utc).hour
                                for x in ms if x.get("open_time"))
                row["open_hour_utc_counts"] = {str(h): hours[h] for h in sorted(hours)}
                wd = Counter(datetime.fromtimestamp(int(c.parse(x["open_time"]).timestamp()), timezone.utc).weekday()
                             for x in ms if x.get("open_time"))
                row["open_weekday_counts"] = {str(d): wd[d] for d in sorted(wd)}
                life = Counter(int(c.parse(x["close_time"]).timestamp() - c.parse(x["open_time"]).timestamp())
                               for x in ms if x.get("open_time") and x.get("close_time"))
                row["life_s_counts"] = {str(k): v for k, v in life.most_common(5)}
                row["oldest_open_in_sample"] = min(x["open_time"] for x in ms if x.get("open_time"))
                row["newest_open_in_sample"] = max(x["open_time"] for x in ms if x.get("open_time"))
        except Exception as e:  # noqa: BLE001
            row["error"] = repr(e)[:300]
        out["series"][s] = row
        print(s, json.dumps({k: row.get(k) for k in ("fee_type", "fee_multiplier", "strike_decimals", "has_at_least",
                                                      "has_above", "sample_markets", "error")}))
    c.write_json(HERE / "work" / "rules.json", out)
    return 0


if __name__ == "__main__":
    raise SystemExit(main())
