"""Coverage probe (before any freeze) for the weekly stock "hit" ladders in the book record `pm-stock-hit`.

    .venv/bin/python -I lab/tick.py --run screens 2026-12-29-pm-stock-touch/probe_coverage.py

Reads listing fields only (markets.json: ticker, week, direction, level, end time, first/last seen) and, from the
recorded snapshots, only which market ids a batch asked for and which had a book (presence; never a bid, ask, size or
last price). From Gamma it keeps only each event's rules text (`description`, `resolutionSource`). From Yahoo's chart
API it keeps only the HTTP status and the number of 5-minute bars (no price). Never reads an outcome.
Output: printed counts and work/probe_coverage.json."""
from __future__ import annotations

import json
from collections import Counter, defaultdict

from lab import books
from lab import common as c

HERE = c.ROOT / "screens" / "2026-12-29-pm-stock-touch"
WORK = HERE / "work"
GAMMA = "https://gamma-api.polymarket.com"


def main() -> None:
    WORK.mkdir(exist_ok=True)
    meta = books.markets("pm-stock-hit")
    print("markets", len(meta))
    by_week = defaultdict(lambda: Counter())
    tickers_week = defaultdict(set)
    events = {}
    for mid, m in meta.items():
        w = m.get("week_of")
        by_week[w][m.get("direction")] += 1
        tickers_week[w].add(m.get("ticker"))
        events.setdefault(m.get("event_id"), (m.get("ticker"), w, m.get("end_date"), m.get("event_start")))
    for w in sorted(by_week, key=str):
        print(w, dict(by_week[w]), "tickers", len(tickers_week[w]), sorted(tickers_week[w]))
    print("events", len(events))
    ends = Counter((v[1], v[2]) for v in events.values())
    print("week/end_date", sorted(ends.items(), key=str))
    starts = Counter((v[1], str(v[3])[:13]) for v in events.values())
    print("week/event_start", sorted(starts.items(), key=str))

    # presence only: how often each market was asked for and had a book
    asked = Counter()
    had = Counter()
    nsnap = 0
    for snap in books.snapshots("pm-stock-hit", "2026-12-03T00:00:00Z", "2026-12-29T06:00:00Z"):
        nsnap += 1
        ids = (snap.get("batch") or {}).get("ids") or []
        for i in ids:
            asked[str(i)] += 1
        for i in (snap.get("books") or {}):
            had[str(i)] += 1
    print("snapshots", nsnap)
    per_week_seen = defaultdict(list)
    for mid, m in meta.items():
        per_week_seen[m.get("week_of")].append(had.get(str(mid), 0))
    for w, xs in sorted(per_week_seen.items(), key=str):
        xs.sort()
        print("week", w, "markets", len(xs), "median books seen", xs[len(xs) // 2], "zero", sum(1 for x in xs if x == 0))

    # rules text, one event per ticker
    rules = {}
    seen_t = set()
    for eid, (tk, w, _e, _s) in sorted(events.items(), key=lambda kv: str(kv[1])):
        if tk in seen_t:
            continue
        seen_t.add(tk)
        try:
            ev = c.get(f"{GAMMA}/events/{eid}")
            rules[tk] = {"description": ev.get("description"), "resolutionSource": ev.get("resolutionSource")}
        except Exception as e:  # noqa: BLE001
            rules[tk] = {"error": repr(e)[:200]}
    for tk, r in list(rules.items())[:3]:
        print(tk, json.dumps(r)[:1500])
    # Yahoo reachability: status and bar count only
    yahoo = {}
    for tk in sorted(seen_t)[:3]:
        try:
            r = c.get(f"https://query1.finance.yahoo.com/v8/finance/chart/{tk}", interval="5m", range="60d",
                      includePrePost="true")
            q = r["chart"]["result"][0]
            yahoo[tk] = {"bars": len(q.get("timestamp") or []), "first": (q.get("timestamp") or [None])[0]}
        except Exception as e:  # noqa: BLE001
            yahoo[tk] = {"error": repr(e)[:200]}
    print("yahoo", yahoo)
    c.write_json(WORK / "probe_coverage.json", {
        "weeks": {str(w): dict(v) for w, v in by_week.items()},
        "tickers": {str(w): sorted(v) for w, v in tickers_week.items()},
        "rules": rules, "yahoo": yahoo, "snapshots": nsnap})


if __name__ == "__main__":
    main()
