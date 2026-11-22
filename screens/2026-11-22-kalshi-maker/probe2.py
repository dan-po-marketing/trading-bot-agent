"""Director probe 2, 2026-11-22 (timing fields only, no outcome scored): is `occurrence_datetime` the game's start
(in-play volume begins there)? How many 1-minute candles does one request return? Do trades filter by min_ts/max_ts?
What tick size do sports markets use?"""
from __future__ import annotations

import json
import time
from collections import Counter

from lab import common as c

K = "https://api.elections.kalshi.com/trade-api/v2"


def main() -> None:
    now = int(time.time())
    for s in ("KXNBAGAME", "KXNCAAMBGAME", "KXNFLGAME"):
        r = c.get(f"{K}/markets", series_ticker=s, status="settled", limit=40, min_close_ts=now - 10 * 86400)
        ms = r.get("markets", [])[:3]
        for m in ms:
            occ = m.get("occurrence_datetime")
            print(s, m["ticker"], "occ", occ, "open", m["open_time"], "close", m["close_time"], "exp",
                  m.get("expected_expiration_time"), "| ranges", json.dumps(m.get("price_ranges"))[:160],
                  m.get("price_level_structure"))
            if not occ:
                continue
            o = int(c.parse(occ).timestamp())
            # trades in 30-minute bins from 6 h before occurrence to the close
            tr, cursor = [], None
            for _ in range(40):
                q = {"ticker": m["ticker"], "limit": 1000, "min_ts": o - 6 * 3600,
                     "max_ts": int(c.parse(m["close_time"]).timestamp())}
                if cursor:
                    q["cursor"] = cursor
                x = c.get(f"{K}/markets/trades", **q)
                tr += x.get("trades", [])
                cursor = x.get("cursor")
                if not cursor or not x.get("trades"):
                    break
            bins = Counter()
            for t in tr:
                dt = (c.parse(t["created_time"]).timestamp() - o) / 3600
                bins[round(dt * 2) / 2] += float(t["count_fp"])
            print("   contracts by half-hour from occurrence:",
                  {k: round(v) for k, v in sorted(bins.items())})
            cs = c.get(f"{K}/series/{s}/markets/{m['ticker']}/candlesticks", start_ts=o - 30 * 3600, end_ts=o,
                       period_interval=1).get("candlesticks", [])
            print("   candles asked 30 h at 1 min:", len(cs), "first", cs[0]["end_period_ts"] - (o - 30 * 3600) if cs else None,
                  "last", (cs[-1]["end_period_ts"] - o) if cs else None)


if __name__ == "__main__":
    main()
