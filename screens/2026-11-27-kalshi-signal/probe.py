"""Director probe, 2026-11-27 (field meanings, coverage and live books only; no historical price is compared with any
outcome, and no settled market's result or price is printed). For family G, one-legged: can Polymarket sports games be
matched to Kalshi's game markets, which leagues overlap, and how wide are live heavy-favourite books on both venues?"""
from __future__ import annotations

import json
import time
from collections import Counter
from datetime import datetime, timezone

from lab import common as c

K = "https://api.elections.kalshi.com/trade-api/v2"
GAMMA, CLOB = "https://gamma-api.polymarket.com", "https://clob.polymarket.com"
W0 = int(datetime(2026, 8, 1, tzinfo=timezone.utc).timestamp())
W1 = int(datetime(2026, 11, 26, tzinfo=timezone.utc).timestamp())
NO_PRICE = ("result", "last_price", "last_price_dollars", "settlement_value", "settlement_value_dollars", "yes_bid",
            "yes_ask", "no_bid", "no_ask", "yes_bid_dollars", "yes_ask_dollars", "no_bid_dollars", "no_ask_dollars",
            "previous_price", "previous_price_dollars", "previous_yes_bid", "previous_yes_ask",
            "previous_yes_bid_dollars", "previous_yes_ask_dollars", "expiration_value", "volume", "volume_24h",
            "open_interest", "liquidity", "liquidity_dollars", "dollar_volume", "dollar_open_interest",
            "notional_value", "notional_value_dollars", "volume_fp", "volume_24h_fp", "open_interest_fp")


def jl(x):
    return json.loads(x) if isinstance(x, str) else x


def kalshi_series() -> list[str]:
    r = c.get(f"{K}/series", category="Sports")
    ss = r.get("series", [])
    print(f"Kalshi Sports series: {len(ss)}")
    game = [s for s in ss if any(w in (s.get("ticker") or "") for w in ("GAME", "MATCH", "FIGHT"))]
    print(f"  with GAME/MATCH/FIGHT in the ticker: {len(game)}")
    for s in sorted(game, key=lambda s: s["ticker"]):
        print("   ", s["ticker"], "|", (s.get("title") or "")[:60], "|", s.get("fee_type"), s.get("fee_multiplier"))
    return [s["ticker"] for s in game]


def kalshi_supply(series: list[str]) -> None:
    print("\nSettled Kalshi markets with close in 08-01..11-26 (counts only):")
    shown = 0
    for s in series:
        ms, cursor = [], None
        for _ in range(40):
            q = {"series_ticker": s, "status": "settled", "limit": 1000, "min_close_ts": W0, "max_close_ts": W1}
            if cursor:
                q["cursor"] = cursor
            r = c.get(f"{K}/markets", **q)
            ms += r.get("markets", [])
            cursor = r.get("cursor")
            if not cursor or not r.get("markets"):
                break
        if not ms:
            continue
        ev = {m.get("event_ticker") for m in ms}
        per_ev = Counter(Counter(m.get("event_ticker") for m in ms).values())
        first = min(m.get("close_time") or "" for m in ms)
        print(f"  {s:22s} markets {len(ms):6d} events {len(ev):5d} markets/event {dict(per_ev)} first close {first}")
        if shown < 6 and s in ("KXNBAGAME", "KXNCAAMBGAME", "KXEPLGAME", "KXNFLGAME", "KXNHLGAME", "KXNCAAFGAME"):
            shown += 1
            m = ms[len(ms) // 2]
            print("    keys:", sorted(k for k in m.keys() if k not in NO_PRICE))
            print("    example:", json.dumps({k: m.get(k) for k in (
                "ticker", "event_ticker", "title", "subtitle", "yes_sub_title", "no_sub_title", "open_time",
                "close_time", "occurrence_datetime", "expected_expiration_time", "custom_strike", "status",
                "market_type", "strike_type")})[:900])
            try:
                e = c.get(f"{K}/events/{m['event_ticker']}").get("event", {})
                print("    event:", json.dumps({k: e.get(k) for k in ("event_ticker", "title", "sub_title",
                                                                     "strike_date", "strike_period", "category",
                                                                     "product_metadata")})[:600])
            except Exception as ex:  # noqa: BLE001
                print("    event failed", repr(ex)[:120])
            ot, ct = int(c.parse(m["open_time"]).timestamp()), int(c.parse(m["close_time"]).timestamp())
            a = max(ot, ct - 30 * 3600)
            cs = c.get(f"{K}/series/{s}/markets/{m['ticker']}/candlesticks", start_ts=a, end_ts=ct,
                       period_interval=1).get("candlesticks", [])
            gaps = [cs[i + 1]["end_period_ts"] - cs[i]["end_period_ts"] for i in range(len(cs) - 1)]
            print(f"    candles over {(ct - a) / 3600:.1f} h: {len(cs)}; max gap {max(gaps) / 60 if gaps else None} min;"
                  f" candle keys {sorted(cs[0].keys()) if cs else None}")


def pm_fields() -> None:
    print("\nPolymarket game events ending 2026-11-20 (fields, no prices):")
    r = c.get(f"{GAMMA}/events", tag_slug="sports", closed="true", limit=100, offset=0,
              end_date_min="2026-11-20T00:00:00Z", end_date_max="2026-11-20T05:59:59Z")
    sports = Counter()
    shown = Counter()
    for e in r:
        if not e.get("gameId"):
            continue
        sp = e.get("sport")
        code = sp.get("sport") if isinstance(sp, dict) else sp
        sports[code] += 1
        if shown[code] >= 1 or code not in ("nba", "cbb", "nhl", "epl", "nfl", "cfb", "ncaab", "mlb"):
            continue
        shown[code] += 1
        print("  sport", code, "| title", e.get("title"), "| startTime", e.get("startTime"), "| slug", e.get("slug"))
        print("    teams:", json.dumps(e.get("teams"))[:700])
        for m in e.get("markets") or []:
            if m.get("sportsMarketType") == "moneyline":
                print("    moneyline:", m.get("question"), "| outcomes", m.get("outcomes"), "| gameStartTime",
                      m.get("gameStartTime"), "| feeSchedule", m.get("feeSchedule"))
    print("  sport codes in that slice:", dict(sports))


def live_books() -> None:
    print("\nLive heavy-favourite books (now):")
    now = datetime.now(timezone.utc)
    r = []
    for off in (0, 100, 200):
        r += c.get(f"{GAMMA}/events", tag_slug="sports", closed="false", limit=100, offset=off,
                   end_date_min=c.iso(now), end_date_max=c.iso(datetime.fromtimestamp(now.timestamp() + 2 * 86400,
                                                                                    timezone.utc)))
    favs = []
    for e in r:
        if not e.get("gameId"):
            continue
        sp = e.get("sport")
        code = sp.get("sport") if isinstance(sp, dict) else sp
        for m in e.get("markets") or []:
            if m.get("sportsMarketType") != "moneyline":
                continue
            px, tok = jl(m.get("outcomePrices")) or [], jl(m.get("clobTokenIds")) or []
            if len(px) != 2 or len(tok) != 2:
                continue
            for i in (0, 1):
                if 0.85 <= float(px[i]) <= 0.97:
                    favs.append((code, tok[i]))
    print(f"  open game events listed {len(r)}, favourite tokens at 0.85-0.97: {len(favs)}")
    spreads, depth, by = [], [], Counter()
    for code, tok in favs[:80]:
        try:
            b = c.get(f"{CLOB}/book", token_id=tok)
        except Exception:  # noqa: BLE001
            continue
        bids = sorted((float(x["price"]), float(x["size"])) for x in b.get("bids", []))
        asks = sorted((float(x["price"]), float(x["size"])) for x in b.get("asks", []))
        if not bids or not asks:
            by["one-sided"] += 1
            continue
        bb, ba = bids[-1][0], asks[0][0]
        spreads.append(round(ba - bb, 4))
        depth.append(sum(p * s for p, s in asks if p <= ba + 0.01 + 1e-9))
        by[code] += 1
    if spreads:
        ss = sorted(spreads)
        dd = sorted(depth)
        print(f"  PM books read {len(ss)}: spread median {ss[len(ss) // 2]}, p75 {ss[3 * len(ss) // 4]}, "
              f"share <= 1c {sum(x <= 0.0101 for x in ss) / len(ss):.2f}; ask $ within 1c median {dd[len(dd) // 2]:.0f}, "
              f"p25 {dd[len(dd) // 4]:.0f}; leagues {dict(by)}")
    for s in ("KXNBAGAME", "KXNCAAMBGAME", "KXNHLGAME", "KXNFLGAME", "KXEPLGAME"):
        try:
            ms = c.get(f"{K}/markets", series_ticker=s, status="open", limit=200).get("markets", [])
        except Exception:  # noqa: BLE001
            continue
        sp = []
        for m in ms:
            yb, ya = m.get("yes_bid_dollars"), m.get("yes_ask_dollars")
            if yb is None or ya is None:
                continue
            yb, ya = float(yb), float(ya)
            if 0.85 <= (yb + ya) / 2 <= 0.97:
                sp.append(round(ya - yb, 4))
        sp.sort()
        if sp:
            print(f"  Kalshi {s}: open heavy favourites {len(sp)}, spread median {sp[len(sp) // 2]}, "
                  f"max {sp[-1]}")


if __name__ == "__main__":
    t0 = time.monotonic()
    ser = kalshi_series()
    kalshi_supply(ser)
    pm_fields()
    live_books()
    print(f"\nprobe took {time.monotonic() - t0:.0f}s")
