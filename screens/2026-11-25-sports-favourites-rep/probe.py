"""Director probe, 2026-11-25 (development only, never counts toward any bar).

Before the protocol of screen S = 14 is fixed: do games from July 2026 (before the planned window, 08-01..11-08)
still have the fields, 1-minute midpoint histories and taker tapes that screen #28's method needs? Prints counts,
spacing and fee schedules only. No outcome is read or compared with any price.

    --run screens 2026-11-25-sports-favourites-rep/probe.py
"""
from __future__ import annotations

import json
import statistics
from collections import Counter

from lab import common as c

GAMMA, CLOB, DATA = "https://gamma-api.polymarket.com", "https://clob.polymarket.com", "https://data-api.polymarket.com/v2"
c.set_rate("data-api.polymarket.com", 12.0)   # /v2/trades: 300 per 10 s published; 12/s drew no 429s (screen 26)


def jl(x):
    return json.loads(x) if isinstance(x, str) else x


def pt(s):
    if not s:
        return None
    s = str(s).strip().replace(" ", "T")
    if s.endswith("+00"):
        s += ":00"
    return int(c.parse(s).timestamp())


def main() -> None:
    for a, b in (("2026-07-28T00:00:00Z", "2026-07-28T05:59:59Z"), ("2026-07-30T12:00:00Z", "2026-07-30T17:59:59Z")):
        ev = c.get(f"{GAMMA}/events", tag_slug="sports", closed="true", limit=100, end_date_min=a, end_date_max=b)
        games = [e for e in ev if e.get("gameId")]
        sports = Counter((e.get("sport") or {}).get("sport") if isinstance(e.get("sport"), dict) else e.get("sport")
                         for e in games)
        ml = [(e, m) for e in games for m in e.get("markets") or [] if m.get("sportsMarketType") == "moneyline"]
        print(f"{a}: {len(ev)} events, {len(games)} with gameId, {len(ml)} moneyline markets; sports {dict(sports)}")
        print("  moneyline with gameStartTime:", sum(1 for _, m in ml if m.get("gameStartTime")),
              "fee schedules:", Counter(json.dumps(jl(m.get("feeSchedule")), sort_keys=True) for _, m in ml).most_common(3))
        for e, m in ml[:4]:
            s = pt(m.get("gameStartTime"))
            tok = jl(m.get("clobTokenIds"))[0]
            h = c.get(f"{CLOB}/prices-history", market=tok, startTs=s - 27 * 3600, endTs=s - 3600, fidelity=1)
            ts = sorted(int(q["t"]) for q in h.get("history", []))
            gaps = [y - x for x, y in zip(ts, ts[1:])]
            pages, rows, inwin, cur = 0, 0, 0, None
            while pages < 30:
                q = {"condition": m["conditionId"], "taker_only": "true", "limit": 1000}
                if cur:
                    q["cursor"] = cur
                j = c.get(f"{DATA}/trades", **q)
                d = j.get("data") or []
                pages += 1
                rows += len(d)
                inwin += sum(1 for r in d if s - 27 * 3600 <= int(r["timestamp"]) <= s - 2 * 3600)
                cur = (j.get("pagination") or {}).get("next_cursor")
                if not cur or not d or min(int(r["timestamp"]) for r in d) < s - 27 * 3600:
                    break
            print(f"  {e.get('slug')}: history points {len(ts)}, median gap {statistics.median(gaps) if gaps else None}s;"
                  f" tape pages {pages}, rows {rows}, in S-27h..S-2h {inwin}; endDate {m.get('endDate')}")


if __name__ == "__main__":
    main()
