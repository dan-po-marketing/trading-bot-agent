"""Probe for screen 2026-11-24-sports-favourites: field meanings only, on games that ended before the screen's window
(10-19..10-21). Prints metadata, never outcome prices next to traded prices.
    --run screens 2026-11-24-sports-favourites/probe.py
"""
from __future__ import annotations

import json
import urllib.error

from lab import common as c

GAMMA, DATA = "https://gamma-api.polymarket.com", "https://data-api.polymarket.com/v2"
c.set_rate("data-api.polymarket.com", 12.0)   # /v2/trades: 300 req/10 s published; 12/s drew no 429 (screen 26)


def jl(x):
    try:
        return json.loads(x) if isinstance(x, str) else x
    except json.JSONDecodeError:
        return None


def main() -> None:
    try:
        sp = c.get(f"{GAMMA}/sports")
        print("sports:", len(sp), [(s.get("sport"), s.get("tags"), s.get("series")) for s in sp[:60]])
    except Exception as e:  # noqa: BLE001
        print("sports err", repr(e)[:200])
    evs = c.get(f"{GAMMA}/events", tag_slug="nba", closed="true", limit=3,
                end_date_min="2026-10-19T00:00:00Z", end_date_max="2026-10-22T00:00:00Z")
    print("nba events:", len(evs))
    skip = {"outcomePrices", "lastTradePrice", "bestBid", "bestAsk", "volume", "volumeNum", "liquidity",
            "liquidityNum", "umaResolutionStatuses", "description", "image", "icon", "volume24hr", "volume1wk",
            "volume1mo", "volume1yr", "oneDayPriceChange", "oneHourPriceChange", "oneWeekPriceChange",
            "oneMonthPriceChange", "volumeClob", "volume24hrClob", "volume1wkClob", "volume1moClob", "volume1yrClob",
            "liquidityClob", "spread", "competitive"}
    for e in evs[:2]:
        print("EVENT keys:", sorted(k for k in e.keys() if k not in skip and k != "markets"))
        print("EVENT:", {k: e.get(k) for k in ("slug", "title", "startDate", "endDate", "startTime", "eventDate",
                                                "seriesSlug", "gameId", "closedTime", "negRisk", "tags")
                         if k in e} | {"tags": [t.get("slug") for t in e.get("tags") or []]})
        for m in (e.get("markets") or [])[:6]:
            print("  MKT:", {k: m.get(k) for k in ("question", "slug", "sportsMarketType", "gameStartTime", "endDate",
                                                     "startDate", "closedTime", "outcomes", "groupItemTitle", "line",
                                                     "feeType", "feeSchedule", "feesEnabled", "negRisk",
                                                     "orderPriceMinTickSize", "umaResolutionStatus")})
        print("  market keys:", sorted(k for k in (e.get("markets") or [{}])[0].keys() if k not in skip))
    # soccer / tennis / esports shapes
    for tag in ("soccer", "epl", "tennis", "esports", "ncaab", "college-basketball", "cbb", "nhl", "nfl", "cfb"):
        try:
            ev = c.get(f"{GAMMA}/events", tag_slug=tag, closed="true", limit=2,
                       end_date_min="2026-10-19T00:00:00Z", end_date_max="2026-10-22T00:00:00Z")
        except Exception as ex:  # noqa: BLE001
            print(tag, "err", repr(ex)[:120])
            continue
        print(f"[{tag}] events {len(ev)}")
        for e in ev[:1]:
            print("   ", e.get("slug"), e.get("startTime"), e.get("endDate"), "markets", len(e.get("markets") or []))
            for m in (e.get("markets") or [])[:4]:
                print("     ", m.get("question"), "|", m.get("sportsMarketType"), "|", m.get("gameStartTime"), "|",
                      m.get("outcomes"), "|", m.get("endDate"), "|", m.get("closedTime"))
    # Data API v2 time filters on one moneyline market of the first NBA event
    m = next((m for e in evs for m in e.get("markets") or [] if m.get("sportsMarketType") == "moneyline"), None) \
        or (evs[0]["markets"][0] if evs and evs[0].get("markets") else None)
    if not m:
        print("no market to probe")
        return
    cid, toks = m["conditionId"], jl(m.get("clobTokenIds")) or []
    gs = m.get("gameStartTime") or m.get("endDate")
    t_start = int(c.parse(str(gs).replace(" ", "T").replace("+00", "+00:00") if "+00" in str(gs) and "+00:00" not in str(gs) else gs).timestamp())
    print("probe market", m.get("slug"), "start", gs, t_start)
    r = c.get(f"{DATA}/trades", condition=cid, taker_only="true", limit=1000)
    rows = r.get("data") or []
    ts = [int(x["timestamp"]) for x in rows]
    print("plain: rows", len(rows), "ts", min(ts) if ts else None, max(ts) if ts else None,
          "next", bool((r.get("pagination") or {}).get("next_cursor")), "row keys", sorted(rows[0].keys()) if rows else None)
    for params in ({"start": t_start - 26 * 3600, "end": t_start - 3600},
                   {"start_ts": t_start - 26 * 3600, "end_ts": t_start - 3600},
                   {"before": t_start - 3600}, {"after": t_start - 26 * 3600},
                   {"asset": toks[0] if toks else "", "start": t_start - 26 * 3600, "end": t_start - 3600},
                   {"token_id": toks[0] if toks else "", "start": t_start - 26 * 3600, "end": t_start - 3600}):
        q = {"taker_only": "true", "limit": 1000, **params}
        if "asset" not in params and "token_id" not in params:
            q["condition"] = cid
        try:
            rr = c.get(f"{DATA}/trades", **q)
            rw = rr.get("data") or []
            tt = [int(x["timestamp"]) for x in rw]
            print("params", params, "-> rows", len(rw), "ts", min(tt) if tt else None, max(tt) if tt else None,
                  "in window", sum(t_start - 26 * 3600 <= x <= t_start - 3600 for x in tt),
                  "next", bool((rr.get("pagination") or {}).get("next_cursor")))
        except urllib.error.HTTPError as ex:
            print("params", params, "-> HTTP", ex.code, ex.read()[:200])
    # tape size: walk the taker tape to the start of the pre-game window
    pages, n, cur, oldest = 0, 0, None, None
    while pages < 60:
        q = {"condition": cid, "taker_only": "true", "limit": 1000}
        if cur:
            q["cursor"] = cur
        rr = c.get(f"{DATA}/trades", **q)
        rw = rr.get("data") or []
        pages += 1
        n += len(rw)
        if rw:
            oldest = min(int(x["timestamp"]) for x in rw)
        cur = (rr.get("pagination") or {}).get("next_cursor")
        if not cur or not rw or oldest < t_start - 27 * 3600:
            break
    print("taker tape walk: pages", pages, "rows", n, "oldest", oldest, "hours before start",
          round((t_start - oldest) / 3600, 1) if oldest else None)


if __name__ == "__main__":
    main()
