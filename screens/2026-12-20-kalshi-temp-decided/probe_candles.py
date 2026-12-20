"""Coverage probe (before any freeze): does Kalshi's historical candle route answer for the daily-high markets?

    .venv/bin/python -I lab/tick.py --run screens 2026-12-20-kalshi-temp-decided/probe_candles.py

For the 6 markets of 3 events (one per sample month, series KXHIGHAUS), it asks
`/historical/markets/{ticker}/candlesticks?period_interval=1` for the 6 hours before close - 4 h, and prints only the
number of candles returned, the HTTP outcome, the seconds a request took, and the field names of one candle (keys
only, nested keys too). It never prints or stores a price, a volume, or a result."""
from __future__ import annotations

import gzip
import json
import time
import urllib.parse

from lab import common as c

HERE = c.ROOT / "screens" / "2026-12-20-kalshi-temp-decided"
K = "https://api.elections.kalshi.com/trade-api/v2"


def keys(d, pre=""):
    out = []
    for k, v in (d or {}).items():
        out.append(pre + k)
        if isinstance(v, dict):
            out += keys(v, pre + k + ".")
    return out


def main() -> None:
    c.set_rate("api.elections.kalshi.com", 3.5)  # basic tier 20/s published; 429s above about 4/s (LEARNINGS 11-30)
    rows = json.loads(gzip.decompress((HERE / "work" / "probe_listing.json.gz").read_bytes()))["hist"]["KXHIGHAUS"]
    ev = {}
    for m in rows:
        ev.setdefault(m["event_ticker"], []).append(m)
    picks = []
    for month in ("2026-04", "2026-07", "2026-09"):
        cand = sorted(e for e, ms in ev.items() if (ms[0]["close_time"] or "").startswith(month))
        if cand:
            picks.append(cand[len(cand) // 2])
    lm = c.get(f"{K}/historical/markets", series_ticker="KXHIGHAUS", limit=1).get("markets") or [{}]
    print("historical market listing keys:", sorted(lm[0].keys()))
    shown = False
    for e in picks:
        for m in sorted(ev[e], key=lambda x: x["ticker"]):
            close = int(c.parse(m["close_time"]).timestamp())
            T = close - 14400
            t0 = time.monotonic()
            try:
                r = c.get(f"{K}/historical/markets/{urllib.parse.quote(m['ticker'], safe='')}/candlesticks",
                          start_ts=T - 21600, end_ts=T + 180, period_interval=1)
                cs = r.get("candlesticks") or []
                print(e, m["ticker"][-6:], "ok candles", len(cs), "secs", round(time.monotonic() - t0, 2),
                      "top keys", sorted(r.keys()))
                if cs and not shown:
                    print("candle keys:", sorted(keys(cs[0])))
                    shown = True
            except Exception as x:  # noqa: BLE001
                print(e, m["ticker"][-6:], "error", str(x)[:160])


if __name__ == "__main__":
    main()
