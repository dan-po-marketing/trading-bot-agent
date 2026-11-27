"""Director probe 2, 2026-11-27 (coverage only; no price or result printed): does Kalshi keep settled game markets older
than about 09-19 under a historical route, and how many settled game events do the main overlapping leagues have?"""
from __future__ import annotations

import json
from collections import Counter
from datetime import datetime, timezone

from lab import common as c

K = "https://api.elections.kalshi.com/trade-api/v2"
MAIN = ["KXNBAGAME", "KXNHLGAME", "KXNFLGAME", "KXNCAAFGAME", "KXNCAAMBGAME", "KXNCAAWBGAME", "KXEPLGAME",
        "KXMLBGAME", "KXWNBAGAME", "KXMLSGAME", "KXUCLGAME", "KXLALIGAGAME", "KXSERIEAGAME", "KXBUNDESLIGAGAME",
        "KXLIGUE1GAME", "KXATPMATCH", "KXWTAMATCH", "KXUFCFIGHT", "KXCS2GAME"]
W0 = int(datetime(2026, 7, 1, tzinfo=timezone.utc).timestamp())
W1 = int(datetime(2026, 11, 27, tzinfo=timezone.utc).timestamp())


def tryget(path, **q):
    try:
        r = c.get(f"{K}{path}", **q)
        return r, None
    except Exception as e:  # noqa: BLE001
        return None, repr(e)[:160]


def main() -> None:
    for path in ("/historical/cutoff", "/historical/markets", "/markets/historical"):
        r, err = tryget(path, series_ticker="KXNBAGAME", limit=5)
        print(path, "->", err or json.dumps(r)[:300].replace("\"result\"", "\"(r)\""))
    print("\nSettled events by week of close (live route), main series:")
    for s in MAIN:
        ms, cursor = [], None
        for _ in range(40):
            q = {"series_ticker": s, "status": "settled", "limit": 1000, "min_close_ts": W0, "max_close_ts": W1}
            if cursor:
                q["cursor"] = cursor
            r, err = tryget("/markets", **q)
            if err:
                print(s, err)
                break
            ms += r.get("markets", [])
            cursor = r.get("cursor")
            if not cursor or not r.get("markets"):
                break
        if not ms:
            print(f"  {s:16s} none")
            continue
        ev = {}
        for m in ms:
            ev.setdefault(m["event_ticker"], m.get("close_time") or "")
        first = min(ev.values())
        days = (W1 - int(c.parse(first).timestamp())) / 86400 if first else 0
        print(f"  {s:16s} events {len(ev):5d} first close {first[:10]} ({days:.0f} d) -> {len(ev) / max(days, 1):.1f}/day;"
              f" markets/event {dict(Counter(Counter(m['event_ticker'] for m in ms).values()))}")


if __name__ == "__main__":
    main()
