"""Coverage probe for family R (partly published outcomes; lead directive 2026-12-01, item 2): Kalshi's weekly series,
their titles (rules text), and how many settled weeks each holds in the archive (live listing plus /historical/).

Coverage only: series fields, titles and counts of settled events. It reads no price, bid, ask, trade or result.
Output: work/probe.json.

Run: .venv/bin/python -I lab/tick.py --run screens 2026-12-02-partly-published/probe.py
"""
from __future__ import annotations

import json
import time
from collections import Counter

from lab import common as c

HERE = c.ROOT / "screens" / "2026-12-02-partly-published"
API = "https://api.elections.kalshi.com/trade-api/v2"
# Kalshi basic tier: 20 reads a second published (docs.kalshi.com rate limits); listings drew 429s above about 4 a
# second (LEARNINGS, 2026-11-30), so 3.5 a second here.
c.set_rate("api.elections.kalshi.com", 3.5)
SKIP_CATS = {"Sports"}          # weekly sports series are games, not sums of published numbers


def all_series() -> list[dict]:
    out, cur = [], None
    for _ in range(50):
        q = {"limit": 1000} if not cur else {"limit": 1000, "cursor": cur}
        j = c.get(f"{API}/series", **q)
        out += j.get("series") or []
        cur = j.get("cursor")
        if not cur:
            break
    return out


def settled_events(series: str) -> tuple[int, str | None, str | None]:
    """Distinct settled event tickers of a series in the live listing and under /historical/, with the first and last
    close times seen (times only)."""
    evs, first, last = set(), None, None
    for route in ("markets", "historical/markets"):
        cur = None
        for _ in range(30):
            q = {"series_ticker": series, "limit": 1000}
            if route == "markets":
                q["status"] = "settled"
            if cur:
                q["cursor"] = cur
            try:
                j = c.get(f"{API}/{route}", **q)
            except Exception as e:  # noqa: BLE001  a route that refuses is reported, not fatal
                print("  ", series, route, "error", repr(e)[:80])
                break
            for m in j.get("markets") or []:
                evs.add(m.get("event_ticker"))
                ct = m.get("close_time")
                if ct:
                    first = ct if first is None or ct < first else first
                    last = ct if last is None or ct > last else last
            cur = j.get("cursor")
            if not cur or not j.get("markets"):
                break
    return len(evs), first, last


def main() -> None:
    t0 = time.monotonic()
    ss = all_series()
    freq = Counter(s.get("frequency") for s in ss)
    print("series", len(ss), "frequency", dict(freq.most_common()))
    wk = [s for s in ss if (s.get("frequency") or "").lower() == "weekly" and s.get("category") not in SKIP_CATS]
    print("weekly series outside sports", len(wk), "by category", dict(Counter(s.get("category") for s in wk)))
    rows = []
    for s in wk:
        if time.monotonic() - t0 > 15 * 60:
            print("time limit: stopped before", s.get("ticker"))
            break
        n, first, last = settled_events(s.get("ticker"))
        rows.append({"ticker": s.get("ticker"), "category": s.get("category"), "title": s.get("title"),
                     "settled_events": n, "first_close": first, "last_close": last})
    rows.sort(key=lambda r: -r["settled_events"])
    for r in rows:
        if r["settled_events"] >= 20:
            print(f"  {r['ticker']:24s} {r['category'] or '?':22s} weeks {r['settled_events']:4d} "
                  f"{(r['first_close'] or '')[:10]}..{(r['last_close'] or '')[:10]}  {(r['title'] or '')[:70]}")
    print("weekly series with >= 40 settled events:", sum(r["settled_events"] >= 40 for r in rows), "of", len(rows))
    (HERE / "work").mkdir(parents=True, exist_ok=True)
    (HERE / "work" / "probe.json").write_text(json.dumps(rows, indent=1))
    print("minutes", round((time.monotonic() - t0) / 60, 1))


if __name__ == "__main__":
    main()
