"""Coverage probe for the linked-contracts candidate (family F; lead directive 2026-12-01, item 2): which Kalshi events hold
markets whose rules make one outcome imply another (nested "above X" or "below X" strikes in one event), how many settle
a day, in which series and categories.

Coverage only: counts, strike structure and listing fields. It reads no price, bid, ask, trade or result, and prints
none. Output: work/probe.json.

Run: .venv/bin/python -I lab/tick.py --run screens 2026-12-02-linked-contracts/probe.py
"""
from __future__ import annotations

import json
import time
from collections import Counter, defaultdict

from lab import common as c

HERE = c.ROOT / "screens" / "2026-12-02-linked-contracts"
API = "https://api.elections.kalshi.com/trade-api/v2"
# Kalshi basic tier: 20 reads a second published (docs.kalshi.com rate limits); the market listing drew 429s above
# about 4 a second (LEARNINGS, 2026-11-30), so 3.5 a second here.
c.set_rate("api.elections.kalshi.com", 3.5)
NESTED_UP = {"greater", "greater_or_equal"}
NESTED_DOWN = {"less", "less_or_equal"}


def series_categories() -> dict[str, str]:
    out, cur = {}, None
    for _ in range(50):
        q = {"limit": 1000} if not cur else {"limit": 1000, "cursor": cur}
        j = c.get(f"{API}/series", **q)
        for s in j.get("series") or []:
            out[s.get("ticker")] = s.get("category")
        cur = j.get("cursor")
        if not cur:
            break
    return out


def settled_markets(t0: int, t1: int) -> list[dict]:
    rows, cur = [], None
    for _ in range(400):
        q = {"status": "settled", "mve_filter": "exclude", "min_close_ts": t0, "max_close_ts": t1, "limit": 1000}
        if cur:
            q["cursor"] = cur
        j = c.get(f"{API}/markets", **q)
        for m in j.get("markets") or []:
            rows.append({"t": m.get("ticker"), "e": m.get("event_ticker"), "st": m.get("strike_type"),
                         "fl": m.get("floor_strike"), "cap": m.get("cap_strike"), "close": m.get("close_time")})
        cur = j.get("cursor")
        if not cur or not j.get("markets"):
            break
    return rows


def main() -> None:
    t_start = time.monotonic()
    cats = series_categories()
    print("series listed", len(cats), "categories", dict(Counter(cats.values()).most_common(14)), flush=True)
    now = int(time.time())
    t1 = now - 86400
    t0 = t1 - 86400
    ms = settled_markets(t0, t1)
    print("settled markets in one day (no parlays)", len(ms), "minutes", round((time.monotonic() - t_start) / 60, 1))
    by_ev = defaultdict(list)
    for m in ms:
        by_ev[m["e"]].append(m)
    st = Counter(m["st"] for m in ms)
    print("strike types", dict(st.most_common()))
    lad = defaultdict(lambda: {"events": 0, "markets": 0, "kind": Counter()})
    for e, xs in by_ev.items():
        up = {m["fl"] for m in xs if m["st"] in NESTED_UP and m["fl"] is not None}
        dn = {m["cap"] for m in xs if m["st"] in NESTED_DOWN and m["cap"] is not None}
        if len(up) >= 2 or len(dn) >= 2:
            s = (e or "").split("-")[0]
            lad[s]["events"] += 1
            lad[s]["markets"] += sum(1 for m in xs if m["st"] in NESTED_UP | NESTED_DOWN)
            lad[s]["kind"]["up" if len(up) >= 2 else "down"] += 1
    by_cat = Counter()
    for s, v in lad.items():
        by_cat[cats.get(s, "?")] += v["events"]
    top = sorted(lad.items(), key=lambda kv: -kv[1]["events"])[:40]
    print("events with a nested ladder:", sum(v["events"] for v in lad.values()), "in", len(lad), "series")
    print("by category:", dict(by_cat.most_common()))
    for s, v in top:
        print(f"  {s:28s} {cats.get(s, '?'):24s} events {v['events']:5d} markets {v['markets']:6d} {dict(v['kind'])}")
    out = {"window_close_ts": [t0, t1], "settled_markets": len(ms), "strike_types": dict(st),
           "ladder_series": {s: {"category": cats.get(s), "events": v["events"], "markets": v["markets"]}
                             for s, v in lad.items()}, "by_category": dict(by_cat)}
    (HERE / "work").mkdir(parents=True, exist_ok=True)
    (HERE / "work" / "probe.json").write_text(json.dumps(out, indent=1))
    print("minutes", round((time.monotonic() - t_start) / 60, 1))


if __name__ == "__main__":
    main()
