"""Coverage probe (before any freeze): Kalshi's daily temperature series, listing fields only.

    .venv/bin/python -I lab/tick.py --run screens 2026-12-06-kalshi-temp-late/probe_listing.py [list|hist]

`list`: the series in category "Climate and Weather" (ticker, title, frequency, fee settings, settlement sources), and
for the daily highest-temperature series their settled markets closing 2026-10-06..2026-12-06 on the live route:
ticker, event, bracket label, strike type and bounds, open / close / expected-expiration / settlement times, and the
first 400 characters of the rules text. `hist`: the same series on the historical route (markets settled before the
live route's cutoff), counts by month only.

It never reads or stores a price, a quote, a volume, a result, a settlement or expiration value. It writes
work/probe_listing.json.gz and prints counts: series, events and markets by series and month, markets per event, the
close's local hour, close minus expected expiration, open-to-close life, and two rules texts."""
from __future__ import annotations

import gzip
import json
import re
import statistics as st
import sys
import time
from collections import Counter, defaultdict
from datetime import datetime, timedelta, timezone

from lab import common as c

HERE = c.ROOT / "screens" / "2026-12-06-kalshi-temp-late"
WORK = HERE / "work"
K = "https://api.elections.kalshi.com/trade-api/v2"
HOST = "api.elections.kalshi.com"
FROM, TO = "2026-10-06T00:00:00Z", "2026-12-06T00:00:00Z"
KEEP = ("ticker", "event_ticker", "yes_sub_title", "strike_type", "floor_strike", "cap_strike", "open_time",
        "close_time", "expected_expiration_time", "latest_expiration_time", "settlement_ts", "can_close_early",
        "status", "market_type")
SKEYS = ("ticker", "title", "frequency", "category", "fee_type", "fee_multiplier", "settlement_sources", "tags")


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


def series_list() -> list[dict]:
    out, cur = [], None
    for _ in range(50):
        q = {"category": "Climate and Weather", "limit": 1000}
        if cur:
            q["cursor"] = cur
        r = get_retry(f"{K}/series", **q)
        out += [{k: s.get(k) for k in SKEYS} for s in r.get("series", [])]
        cur = r.get("cursor")
        if not cur or not r.get("series"):
            break
    return out


def is_daily_high(s: dict) -> bool:
    t = (s.get("title") or "").lower()
    return ("high" in t and "temp" in t) or s["ticker"].startswith("KXHIGH")


def main() -> None:
    # Kalshi basic tier: 20 reads a second published; listings drew 429 above about 4 a second (LEARNINGS 11-30).
    c.set_rate(HOST, 3.5)
    mode = sys.argv[1] if len(sys.argv) > 1 else "list"
    ser = series_list()
    print("climate and weather series:", len(ser))
    print("frequency:", dict(Counter(s.get("frequency") for s in ser)))
    highs = [s for s in ser if is_daily_high(s)]
    print("daily-high candidates:", len(highs))
    for s in sorted(highs, key=lambda s: s["ticker"]):
        src = [x.get("name") or x.get("url") for x in (s.get("settlement_sources") or [])]
        print(f"  {s['ticker']:<16} {s.get('frequency'):<8} fee {s.get('fee_type')} x{s.get('fee_multiplier')} | "
              f"{s.get('title')} | {src}")
    lows = [s["ticker"] for s in ser if "low" in (s.get("title") or "").lower() and "temp" in (s.get("title") or "").lower()]
    print("daily-low candidates:", len(lows), sorted(lows)[:40])
    if mode == "hist":
        cut = get_retry(f"{K}/historical/cutoff")
        print("historical cutoff:", cut)
        for s in sorted(highs, key=lambda s: s["ticker"]):
            months, cur, n = Counter(), None, 0
            for _ in range(200):
                q = {"series_ticker": s["ticker"], "limit": 1000}
                if cur:
                    q["cursor"] = cur
                try:
                    r = get_retry(f"{K}/historical/markets", **q)
                except Exception as e:  # noqa: BLE001
                    print("  hist error", s["ticker"], str(e)[:120])
                    break
                for m in r.get("markets", []):
                    if m.get("close_time"):
                        months[m["close_time"][:7]] += 1
                        n += 1
                cur = r.get("cursor")
                if not cur or not r.get("markets"):
                    break
            print(f"  {s['ticker']:<16} historical markets {n}; by close month {sorted(months.items())}")
        return
    rows = []
    for s in sorted(highs, key=lambda s: s["ticker"]):
        cur = None
        for _ in range(200):
            q = {"series_ticker": s["ticker"], "status": "settled", "limit": 1000,
                 "min_close_ts": ts(FROM), "max_close_ts": ts(TO)}
            if cur:
                q["cursor"] = cur
            r = get_retry(f"{K}/markets", **q)
            for m in r.get("markets", []):
                row = {"series": s["ticker"], **{k: m.get(k) for k in KEEP}}
                row["rules"] = re.sub(r"\s+", " ", (m.get("rules_primary") or ""))[:400]
                rows.append(row)
            cur = r.get("cursor")
            if not cur or not r.get("markets"):
                break
    WORK.mkdir(parents=True, exist_ok=True)
    (WORK / "probe_listing.json.gz").write_bytes(gzip.compress(json.dumps({"series": ser, "markets": rows}).encode()))
    print("settled daily-high markets closing", FROM[:10], "..", TO[:10], ":", len(rows))
    ev = defaultdict(list)
    for m in rows:
        ev[m["event_ticker"]].append(m)
    print("events:", len(ev))
    per = Counter(ms[0]["series"] for ms in ev.values())
    print("events by series:", sorted(per.items()))
    mpe = Counter(len(v) for v in ev.values())
    print("markets per event:", sorted(mpe.items()))
    print("strike types:", dict(Counter(m.get("strike_type") for m in rows)))
    print("can_close_early:", dict(Counter(m.get("can_close_early") for m in rows)))
    # timing (UTC hours and gaps); local hour uses US Eastern standard/daylight only as a rough guide
    ch, gap, life, sett = Counter(), [], [], []
    for e, ms in ev.items():
        m = ms[0]
        ct = ts(m["close_time"]) if m.get("close_time") else None
        if ct is None:
            continue
        ch[datetime.fromtimestamp(ct, timezone.utc).strftime("%H:%M")] += 1
        if m.get("expected_expiration_time"):
            gap.append((ts(m["expected_expiration_time"]) - ct) / 3600)
        if m.get("open_time"):
            life.append((ct - ts(m["open_time"])) / 3600)
        if m.get("settlement_ts"):
            sett.append((ts(m["settlement_ts"]) - ct) / 3600)
    q = lambda xs, p: round(sorted(xs)[int(p * (len(xs) - 1))], 2) if xs else None  # noqa: E731
    print("close time of day (UTC), top 12:", ch.most_common(12))
    print("expected expiration - close (h) p10/p50/p90:", q(gap, .1), q(gap, .5), q(gap, .9))
    print("open - close life (h) p10/p50/p90:", q(life, .1), q(life, .5), q(life, .9))
    print("settlement - close (h) p10/p50/p90:", q(sett, .1), q(sett, .5), q(sett, .9))
    # same close minute within a series? (is the close scheduled)
    for s in sorted(per)[:40]:
        mins = Counter(datetime.fromtimestamp(ts(ms[0]["close_time"]), timezone.utc).strftime("%H:%M")
                       for ms in ev.values() if ms[0]["series"] == s and ms[0].get("close_time"))
        print(f"  {s:<16} close minute (UTC) top 3 {mins.most_common(3)}")
    days = Counter(ms[0]["close_time"][:10] for ms in ev.values() if ms[0].get("close_time"))
    print("events per close date: min", min(days.values()) if days else None, "median",
          st.median(days.values()) if days else None, "max", max(days.values()) if days else None, "dates", len(days))
    seen = set()
    for m in rows:
        if m["series"] in seen or len(seen) >= 3:
            continue
        seen.add(m["series"])
        print("--", m["series"], m["event_ticker"], "|", m.get("yes_sub_title"), "|", m.get("strike_type"),
              m.get("floor_strike"), m.get("cap_strike"), "| open", m.get("open_time"), "| close", m.get("close_time"),
              "| exp", m.get("expected_expiration_time"))
        print("   rules:", m["rules"][:400])


if __name__ == "__main__":
    main()
