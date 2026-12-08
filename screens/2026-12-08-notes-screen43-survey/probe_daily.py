"""Notes survey for screen 43 (director, 2026-12-08): which Kalshi series settle DAILY (or faster) outside the
categories the lab has already screened or closed (sports, weather, mentions, crypto and metal ladders), and how many
settled events each holds. A stage needs about one independent unit a day, so weekly series cannot carry one.

Coverage only: series fields, titles, rules-free counts of settled events and their close times. It reads no price,
bid, ask, trade, volume or result. Output: work/daily.json.

Run: .venv/bin/python -I lab/tick.py --run screens 2026-12-08-notes-screen43-survey/probe_daily.py
"""
from __future__ import annotations

import json
import re
import time
from collections import Counter

from lab import common as c

HERE = c.ROOT / "screens" / "2026-12-08-notes-screen43-survey"
API = "https://api.elections.kalshi.com/trade-api/v2"
# Kalshi basic tier publishes 20 reads a second; listings drew 429s above about 4 a second (LEARNINGS, 2026-11-30).
c.set_rate("api.elections.kalshi.com", 3.5)
SKIP = {"Sports", "Climate and Weather", "Mentions", "Crypto"}
FREQS = {"daily", "hourly", "fifteen_min"}
KEYWORDS = re.compile(r"gas|gasoline|aaa|mortgage|fuel|diesel|egg|rent|home price|jobless|claims|cpi|inflation",
                      re.I)
DEADLINE_S = 15 * 60
PAGE_CAP = 4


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


def settled(series: str) -> dict:
    """Distinct settled event tickers (live route + /historical/), first and last close time seen; capped pages."""
    evs, first, last, capped = set(), None, None, False
    for route in ("markets", "historical/markets"):
        cur = None
        for page in range(PAGE_CAP + 1):
            if page == PAGE_CAP:
                capped = True
                break
            q = {"series_ticker": series, "limit": 1000}
            if route == "markets":
                q["status"] = "settled"
            if cur:
                q["cursor"] = cur
            try:
                j = c.get(f"{API}/{route}", **q)
            except Exception as e:  # noqa: BLE001  a refusing route is reported, not fatal
                print("  ", series, route, "error", repr(e)[:80])
                break
            ms = j.get("markets") or []
            for m in ms:
                evs.add(m.get("event_ticker"))
                ct = m.get("close_time")
                if ct:
                    first = ct if first is None or ct < first else first
                    last = ct if last is None or ct > last else last
            cur = j.get("cursor")
            if not cur or not ms:
                break
    return {"settled_events": len(evs), "first_close": first, "last_close": last, "capped": capped}


def main() -> None:
    t0 = time.monotonic()
    ss = all_series()
    print("series", len(ss))
    tab = Counter((s.get("category"), (s.get("frequency") or "").lower()) for s in ss)
    for (cat, fr), n in sorted(tab.items(), key=lambda kv: (str(kv[0][0]), str(kv[0][1]))):
        if fr in FREQS:
            print(f"  {str(cat):26s} {fr:12s} {n}")
    kw = [s for s in ss if KEYWORDS.search((s.get("title") or "") + " " + (s.get("ticker") or ""))]
    print("keyword series (any frequency):", len(kw))
    for s in kw:
        print(f"  KW {s.get('ticker'):28s} {str(s.get('category')):22s} {str(s.get('frequency')):12s} "
              f"{(s.get('title') or '')[:80]}")
    pick = [s for s in ss if (s.get("frequency") or "").lower() in FREQS and s.get("category") not in SKIP]
    pick += [s for s in kw if s not in pick]
    print("series to count:", len(pick))
    rows = []
    for s in pick:
        if time.monotonic() - t0 > DEADLINE_S:
            print("deadline: stopped before", s.get("ticker"))
            break
        r = settled(s.get("ticker"))
        r.update({"ticker": s.get("ticker"), "category": s.get("category"), "frequency": s.get("frequency"),
                  "title": s.get("title"), "fee_type": s.get("fee_type"), "fee_multiplier": s.get("fee_multiplier"),
                  "settlement_sources": [x.get("name") for x in (s.get("settlement_sources") or [])]})
        rows.append(r)
    rows.sort(key=lambda r: -r["settled_events"])
    for r in rows:
        if r["settled_events"] >= 60:
            print(f"  {r['ticker']:28s} {str(r['category']):22s} {str(r['frequency']):10s} "
                  f"ev {r['settled_events']:5d}{'+' if r['capped'] else ' '} "
                  f"{(r['first_close'] or '')[:10]}..{(r['last_close'] or '')[:10]} "
                  f"src {','.join(x for x in r['settlement_sources'] if x)[:30]:30s} {(r['title'] or '')[:60]}")
    (HERE / "work").mkdir(parents=True, exist_ok=True)
    (HERE / "work" / "daily.json").write_text(json.dumps(rows, indent=1))
    print("counted", len(rows), "minutes", round((time.monotonic() - t0) / 60, 1))


if __name__ == "__main__":
    main()
