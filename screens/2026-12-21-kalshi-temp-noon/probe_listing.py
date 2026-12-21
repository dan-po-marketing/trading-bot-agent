"""Coverage probe (before any freeze): the 24 Kalshi daily-high series on the historical route, all close months.

    .venv/bin/python -I lab/tick.py --run screens 2026-12-21-kalshi-temp-noon/probe_listing.py

Keeps listing fields only: ticker, event, strike type, close time, settlement time. It never reads or stores a price,
a quote, a volume, a result or a settlement value. Prints, by series and close month: events, markets per event,
the close's minute of the hour and its UTC hour. Then, for 2 events a month (first series with events that month),
it counts the 1-minute candles the historical candle route returns for the 6 hours before close - 12 h (row counts
only; no field of a candle is read except its count). Output: counts printed, work/probe_listing.json.gz."""
from __future__ import annotations

import gzip
import json
import time
import urllib.parse
from collections import Counter, defaultdict

from lab import common as c

HERE = c.ROOT / "screens" / "2026-12-21-kalshi-temp-noon"
WORK = HERE / "work"
K = "https://api.elections.kalshi.com/trade-api/v2"
HOST = "api.elections.kalshi.com"
SERIES = ["KXHIGHAUS", "KXHIGHCHI", "KXHIGHDEN", "KXHIGHLAX", "KXHIGHMIA", "KXHIGHNY", "KXHIGHPHIL",
          "KXHIGHTATL", "KXHIGHTBOS", "KXHIGHTDAL", "KXHIGHTDC", "KXHIGHTEWR", "KXHIGHTHOU", "KXHIGHTLV",
          "KXHIGHTMIN", "KXHIGHTNOLA", "KXHIGHTOKC", "KXHIGHTPHX", "KXHIGHTSAN", "KXHIGHTSATX", "KXHIGHTSDF",
          "KXHIGHTSEA", "KXHIGHTSFO", "KXHIGHTTTN"]
KEEP = ("ticker", "event_ticker", "strike_type", "close_time", "settlement_ts")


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
    rows = {}
    for s in SERIES:
        try:
            rows[s] = pages(f"{K}/historical/markets", {"series_ticker": s, "limit": 1000})
        except Exception as e:  # noqa: BLE001
            print("hist error", s, str(e)[:160])
            rows[s] = []
    WORK.mkdir(parents=True, exist_ok=True)
    (WORK / "probe_listing.json.gz").write_bytes(gzip.compress(json.dumps(rows).encode()))
    allm = Counter()
    sample = defaultdict(list)   # month -> [(series, event, tickers, close)]
    for s in SERIES:
        ev = defaultdict(list)
        for m in rows[s]:
            ev[m["event_ticker"]].append(m)
        months, minute, hour = Counter(), Counter(), defaultdict(Counter)
        for e, ms in ev.items():
            cl = Counter(ts(m["close_time"]) for m in ms if m.get("close_time"))
            if not cl:
                continue
            close = cl.most_common(1)[0][0]
            mon = time.strftime("%Y-%m", time.gmtime(close))
            months[mon] += 1
            minute[time.gmtime(close).tm_min] += 1
            hour[mon][time.gmtime(close).tm_hour] += 1
            if len(sample[mon]) < 2 and (not sample[mon] or sample[mon][-1][0] != s):
                sample[mon].append((s, e, sorted(m["ticker"] for m in ms), close))
        allm.update(months)
        mpe = Counter(len(v) for v in ev.values())
        print(f"{s:<12} events {len(ev):>4} markets/event {sorted(mpe.items())[:5]} close minute "
              f"{sorted(minute.items())} months {sorted(months.items())}")
        print(f"   close UTC hour by month: {[(k, dict(v)) for k, v in sorted(hour.items())]}")
    print("events by close month, all series:", sorted(allm.items()))
    print("candle counts (rows only) in the 6 h before close - 12 h, 2 events a month:")
    for mon in sorted(sample):
        for s, e, tks, close in sample[mon]:
            T = close - 43200
            n = []
            for tk in tks:
                try:
                    r = get_retry(f"{K}/historical/markets/{urllib.parse.quote(tk, safe='')}/candlesticks",
                                  start_ts=T - 21600, end_ts=T + 180, period_interval=1)
                    n.append(len(r.get("candlesticks") or []))
                except Exception as ex:  # noqa: BLE001
                    n.append(f"err {str(ex)[:40]}")
            print(f"  {mon} {e} markets {len(tks)} candle rows {n}")


if __name__ == "__main__":
    main()
