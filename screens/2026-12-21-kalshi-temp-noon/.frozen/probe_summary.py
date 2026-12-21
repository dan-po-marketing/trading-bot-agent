"""Coverage probe (before any freeze), offline: summarises work/probe_listing.json.gz (listing fields only).

    .venv/bin/python -I lab/tick.py --run screens 2026-12-21-kalshi-temp-noon/probe_summary.py

Prints, by series: first and last close, events by close quarter, the close's minute of the hour and its UTC hour by
quarter, and markets per event. Reads only ticker, event, close time and settlement time: no price, quote, volume,
result or settlement value exists in the file."""
from __future__ import annotations

import gzip
import json
import time
from collections import Counter, defaultdict

from lab import common as c

HERE = c.ROOT / "screens" / "2026-12-21-kalshi-temp-noon"


def ts(s) -> int:
    return int(c.parse(s).timestamp())


def q(t: int) -> str:
    g = time.gmtime(t)
    return f"{g.tm_year}Q{(g.tm_mon - 1) // 3 + 1}"


def main() -> None:
    rows = json.loads(gzip.decompress((HERE / "work" / "probe_listing.json.gz").read_bytes()))
    tot = Counter()
    for s, ms in rows.items():
        ev = defaultdict(list)
        for m in ms:
            ev[m["event_ticker"]].append(m)
        quarters, minute, hour, mpe, multi = Counter(), Counter(), defaultdict(Counter), Counter(), 0
        closes = []
        for e, mm in ev.items():
            cl = Counter(ts(m["close_time"]) for m in mm if m.get("close_time"))
            if not cl:
                continue
            if len(cl) > 1:
                multi += 1
            close = cl.most_common(1)[0][0]
            closes.append(close)
            quarters[q(close)] += 1
            g = time.gmtime(close)
            minute[(g.tm_min, g.tm_sec)] += 1
            hour[q(close)][g.tm_hour] += 1
            mpe[len(mm)] += 1
        tot.update(quarters)
        print(f"{s}: events {len(ev)}, first {time.strftime('%Y-%m-%d', time.gmtime(min(closes)))}, last "
              f"{time.strftime('%Y-%m-%d', time.gmtime(max(closes)))}, events with >1 close {multi}, markets/event "
              f"{sorted(mpe.items())}")
        print(f"   (minute, second) of close: {sorted(minute.items())}")
        print(f"   by quarter: {sorted(quarters.items())}")
        print(f"   UTC close hour by quarter: {[(k, dict(sorted(v.items()))) for k, v in sorted(hour.items())]}")
    print("events by quarter, all series:", sorted(tot.items()))
    lag = defaultdict(list)   # hours from close to settlement time, by close quarter (listing times only)
    for s, ms in rows.items():
        for m in ms:
            if m.get("close_time") and m.get("settlement_ts"):
                lag[q(ts(m["close_time"]))].append((ts(m["settlement_ts"]) - ts(m["close_time"])) / 3600)
    for k, v in sorted(lag.items()):
        v.sort()
        print(f"settlement - close, hours, {k}: n {len(v)} p10 {v[len(v) // 10]:.1f} median {v[len(v) // 2]:.1f} "
              f"p90 {v[9 * len(v) // 10]:.1f} max {v[-1]:.1f}")


if __name__ == "__main__":
    main()
