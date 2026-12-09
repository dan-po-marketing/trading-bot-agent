"""Notes survey for screen S = 47 (director, 2026-12-09): which Kalshi series settle on a BARRIER (the highest or
lowest value an underlying reaches over a period: "how high", "max", "min", "hit"), how often they settle, and how
many settled events each holds on the live and historical routes.

Coverage only: series fields (ticker, title, category, frequency, fee settings, settlement sources) and counts of
settled events with their first and last close times, plus one market's rules text and strike fields' presence per
series. It reads no price, bid, ask, trade, volume, result or settlement value. Output: work/barrier.json.

Run: .venv/bin/python -I lab/tick.py --run screens 2026-12-09-notes-screen47-survey/probe_barrier.py
"""
from __future__ import annotations

import json
import re
import time
from collections import Counter

from lab import common as c

HERE = c.ROOT / "screens" / "2026-12-09-notes-screen47-survey"
API = "https://api.elections.kalshi.com/trade-api/v2"
# Kalshi basic tier publishes 20 reads a second; listings drew 429s above about 4 a second (LEARNINGS, 2026-11-30).
c.set_rate("api.elections.kalshi.com", 3.5)
KEEP_CATS = {"Crypto", "Financials", "Commodities", "Economics"}
PAT = re.compile(r"max|min\b|mini|minimum|high|low|hit|reach|all[- ]time|\bath\b|peak|bottom", re.I)
DEADLINE_S = 16 * 60
PAGE_CAP = 6
DROP = ("price", "bid", "ask", "volume", "result", "settlement", "liquidity", "open_interest", "value", "last")


def all_series() -> list[dict]:
    out, cur = [], None
    for _ in range(60):
        q = {"limit": 1000} if not cur else {"limit": 1000, "cursor": cur}
        j = c.get(f"{API}/series", **q)
        out += j.get("series") or []
        cur = j.get("cursor")
        if not cur:
            break
    return out


def settled(series: str) -> dict:
    """Distinct settled events (live route + /historical/), first and last close, one market's rules; pages capped."""
    evs, first, last, capped, rules, mpe = set(), None, None, False, None, Counter()
    per_event = Counter()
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
                ev = m.get("event_ticker")
                evs.add(ev)
                per_event[ev] += 1
                ct = m.get("close_time")
                if ct:
                    first = ct if first is None or ct < first else first
                    last = ct if last is None or ct > last else last
                if rules is None and m.get("rules_primary"):
                    rules = {"rules_primary": m.get("rules_primary"), "open_time": m.get("open_time"),
                             "close_time": m.get("close_time"), "strike_type": m.get("strike_type"),
                             "price_level_structure": m.get("price_level_structure"),
                             "fields": sorted(k for k in m.keys() if not any(d in k for d in DROP))}
            cur = j.get("cursor")
            if not cur or not ms:
                break
    for n in per_event.values():
        mpe[n] += 1
    return {"settled_events": len(evs), "first_close": first, "last_close": last, "capped": capped,
            "markets_per_event": dict(mpe.most_common(8)), "example": rules}


def main() -> None:
    t0 = time.monotonic()
    ss = all_series()
    print("series", len(ss))
    pick = [s for s in ss if s.get("category") in KEEP_CATS
            and PAT.search((s.get("title") or "") + " " + (s.get("ticker") or ""))]
    print("barrier-like series in", sorted(KEEP_CATS), ":", len(pick))
    for s in pick:
        print(f"  {s.get('ticker'):26s} {str(s.get('category')):12s} {str(s.get('frequency')):12s} "
              f"{(s.get('title') or '')[:70]}")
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
    print("--- settled events (live + historical routes) ---")
    for r in rows:
        if r["settled_events"]:
            print(f"  {r['ticker']:26s} {str(r['frequency']):10s} ev {r['settled_events']:5d}"
                  f"{'+' if r['capped'] else ' '} {(r['first_close'] or '')[:10]}..{(r['last_close'] or '')[:10]} "
                  f"mpe {json.dumps(r['markets_per_event'])[:40]:40s} {(r['title'] or '')[:50]}")
    (HERE / "work").mkdir(parents=True, exist_ok=True)
    (HERE / "work" / "barrier.json").write_text(json.dumps(rows, indent=1))
    print("counted", len(rows), "minutes", round((time.monotonic() - t0) / 60, 1))


if __name__ == "__main__":
    main()
