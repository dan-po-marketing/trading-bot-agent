"""Notes survey for screen S = 48 (director, 2026-12-16): which Kalshi series settle on a company's quarterly report
(earnings per share, revenue, "beat" against a consensus, guidance), how often they settle, and how many settled
events and markets each holds on the live and historical routes; plus how many Polymarket "beat quarterly earnings"
markets have closed, by month.

Coverage only: series fields (ticker, title, category, frequency, fee settings, settlement sources), counts of settled
events and markets with first and last close times, and one market's rules text, open and close times and strike
fields per series. Polymarket: gamma listing fields (question, dates, tags) only. It reads no price, bid, ask, trade,
volume, result or settlement value. Output: work/earnings.json.

Run: .venv/bin/python -I lab/tick.py --run screens 2026-12-16-notes-screen48-survey/probe_earnings.py
"""
from __future__ import annotations

import json
import re
import time
from collections import Counter

from lab import common as c

HERE = c.ROOT / "screens" / "2026-12-16-notes-screen48-survey"
API = "https://api.elections.kalshi.com/trade-api/v2"
GAMMA = "https://gamma-api.polymarket.com"
# Kalshi basic tier publishes 20 reads a second; listings drew 429s above about 4 a second (LEARNINGS, 2026-11-30).
c.set_rate("api.elections.kalshi.com", 3.5)
c.set_rate("gamma-api.polymarket.com", 4)
PAT = re.compile(r"earning|\beps\b|revenue|quarterly|beat|guidance|\bq[1-4]\b", re.I)
DEADLINE_S = 15 * 60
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
    evs, first, last, capped, rules, mpe, n_m = set(), None, None, False, None, Counter(), 0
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
                n_m += 1
                ev = m.get("event_ticker")
                evs.add(ev)
                per_event[ev] += 1
                ct = m.get("close_time")
                if ct:
                    first = ct if first is None or ct < first else first
                    last = ct if last is None or ct > last else last
                if rules is None and m.get("rules_primary"):
                    rules = {"rules_primary": m.get("rules_primary"), "rules_secondary": (m.get("rules_secondary") or "")[:600],
                             "title": m.get("title"), "yes_sub_title": m.get("yes_sub_title"),
                             "open_time": m.get("open_time"), "close_time": m.get("close_time"),
                             "expected_expiration_time": m.get("expected_expiration_time"),
                             "strike_type": m.get("strike_type"),
                             "price_level_structure": m.get("price_level_structure"),
                             "fields": sorted(k for k in m.keys() if not any(d in k for d in DROP))}
            cur = j.get("cursor")
            if not cur or not ms:
                break
    for n in per_event.values():
        mpe[n] += 1
    return {"settled_events": len(evs), "settled_markets": n_m, "first_close": first, "last_close": last,
            "capped": capped, "markets_per_event": dict(mpe.most_common(8)), "example": rules}


def polymarket() -> dict:
    """Closed gamma markets tagged earnings, by end month; question texts sampled. Listing fields only."""
    by_month, beat, sample, n = Counter(), Counter(), [], 0
    for tag in ("earnings",):
        off = 0
        while off < 20000:
            try:
                rows = c.get(f"{GAMMA}/markets", tag_slug=tag, closed="true", limit=100, offset=off,
                             order="endDate", ascending="false")
            except Exception as e:  # noqa: BLE001
                print("gamma error", repr(e)[:80], "offset", off)
                break
            if not rows:
                break
            for m in rows:
                n += 1
                q = m.get("question") or ""
                mon = (m.get("endDate") or "")[:7]
                by_month[mon] += 1
                if re.search(r"beat", q, re.I):
                    beat[mon] += 1
                if len(sample) < 25 and n % 7 == 1:
                    sample.append({"q": q, "end": m.get("endDate"), "start": m.get("startDate"),
                                   "created": m.get("createdAt")})
            off += 100
    return {"closed_tagged": n, "by_end_month": dict(sorted(by_month.items())),
            "beat_by_end_month": dict(sorted(beat.items())), "sample": sample}


def main() -> None:
    t0 = time.monotonic()
    ss = all_series()
    print("series", len(ss))
    cats = Counter(s.get("category") for s in ss)
    print("categories", cats.most_common(25))
    pick = [s for s in ss if PAT.search((s.get("title") or "") + " " + (s.get("ticker") or ""))
            and s.get("category") not in ("Sports",)]
    print("earnings-like series:", len(pick))
    for s in pick[:400]:
        print(f"  {s.get('ticker'):28s} {str(s.get('category')):22s} {str(s.get('frequency')):10s} "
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
            print(f"  {r['ticker']:28s} {str(r['frequency']):10s} ev {r['settled_events']:5d} mk {r['settled_markets']:6d}"
                  f"{'+' if r['capped'] else ' '} {(r['first_close'] or '')[:10]}..{(r['last_close'] or '')[:10]} "
                  f"{(r['title'] or '')[:50]}")
    pm = polymarket()
    print("polymarket closed earnings-tagged:", pm["closed_tagged"])
    print(" by end month", pm["by_end_month"])
    print(" beat by end month", pm["beat_by_end_month"])
    (HERE / "work").mkdir(parents=True, exist_ok=True)
    (HERE / "work" / "earnings.json").write_text(json.dumps({"kalshi": rows, "polymarket": pm}, indent=1))
    print("minutes", round((time.monotonic() - t0) / 60, 1))


if __name__ == "__main__":
    main()
