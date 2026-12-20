"""Coverage probe (before any freeze): the 24 Kalshi daily-high series of screen 34, on dates screen 34 did not read.

    .venv/bin/python -I lab/tick.py --run screens 2026-12-20-kalshi-temp-decided/probe_listing.py

Counts settled markets and events by series and close month on two routes:
- the historical route (`/historical/markets`, markets settled before the live route's cutoff), all close months;
- the live route (`/markets?status=settled`) for closes 2026-12-06..2026-12-20 12:00 UTC.
It keeps listing fields only: ticker, event, strike type, close time, settlement time. It never reads or stores a
price, a quote, a volume, a result, or a settlement value. Output: counts printed, and work/probe_listing.json.gz."""
from __future__ import annotations

import gzip
import json
import time
from collections import Counter, defaultdict

from lab import common as c

HERE = c.ROOT / "screens" / "2026-12-20-kalshi-temp-decided"
WORK = HERE / "work"
K = "https://api.elections.kalshi.com/trade-api/v2"
HOST = "api.elections.kalshi.com"
SERIES = ["KXHIGHAUS", "KXHIGHCHI", "KXHIGHDEN", "KXHIGHLAX", "KXHIGHMIA", "KXHIGHNY", "KXHIGHPHIL",
          "KXHIGHTATL", "KXHIGHTBOS", "KXHIGHTDAL", "KXHIGHTDC", "KXHIGHTEWR", "KXHIGHTHOU", "KXHIGHTLV",
          "KXHIGHTMIN", "KXHIGHTNOLA", "KXHIGHTOKC", "KXHIGHTPHX", "KXHIGHTSAN", "KXHIGHTSATX", "KXHIGHTSDF",
          "KXHIGHTSEA", "KXHIGHTSFO", "KXHIGHTTTN"]
KEEP = ("ticker", "event_ticker", "strike_type", "close_time", "settlement_ts")
LIVE_FROM, LIVE_TO = "2026-12-06T00:00:00Z", "2026-12-20T12:00:00Z"


def ts(s) -> int:
    return int(c.parse(s).timestamp())


def get_retry(url, **q):
    for k in range(6):
        try:
            return c.get(url, **q)
        except Exception:  # noqa: BLE001
            if k == 5:
                raise
            time.sleep(5 * (k + 1))


def pages(url, q):
    out, cur = [], None
    for _ in range(400):
        qq = dict(q)
        if cur:
            qq["cursor"] = cur
        r = get_retry(url, **qq)
        ms = r.get("markets", [])
        out += [{k: m.get(k) for k in KEEP} for m in ms]
        cur = r.get("cursor")
        if not cur or not ms:
            break
    return out


def main() -> None:
    # Kalshi basic tier: 20 reads a second published; listings drew 429 above about 4 a second (LEARNINGS 11-30).
    c.set_rate(HOST, 3.5)
    print("historical cutoff:", get_retry(f"{K}/historical/cutoff"))
    rows = {"hist": {}, "live": {}}
    for s in SERIES:
        try:
            rows["hist"][s] = pages(f"{K}/historical/markets", {"series_ticker": s, "limit": 1000})
        except Exception as e:  # noqa: BLE001
            print("hist error", s, str(e)[:160])
            rows["hist"][s] = []
        rows["live"][s] = pages(f"{K}/markets", {"series_ticker": s, "status": "settled", "limit": 1000,
                                                 "min_close_ts": ts(LIVE_FROM), "max_close_ts": ts(LIVE_TO)})
    WORK.mkdir(parents=True, exist_ok=True)
    (WORK / "probe_listing.json.gz").write_bytes(gzip.compress(json.dumps(rows).encode()))
    tot_m = Counter()
    for route in ("hist", "live"):
        allm = Counter()
        for s in SERIES:
            ms = rows[route][s]
            ev = defaultdict(list)
            for m in ms:
                ev[m["event_ticker"]].append(m)
            months = Counter((ms_[0]["close_time"] or "")[:7] for ms_ in ev.values())
            allm.update(months)
            mpe = Counter(len(v) for v in ev.values())
            first = min((m["close_time"] for m in ms if m.get("close_time")), default=None)
            print(f"{route} {s:<12} markets {len(ms):>5} events {len(ev):>4} first close {first} "
                  f"markets/event {sorted(mpe.items())[:4]} by month {sorted(months.items())}")
        print(f"{route} events by close month, all series: {sorted(allm.items())}")
        tot_m.update({route: sum(allm.values())})
    print("events:", dict(tot_m))


if __name__ == "__main__":
    main()
