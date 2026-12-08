"""Coverage probe for screen S = 43 (director, 2026-12-08): Kalshi's national daily AAA gas-price ladder KXAAAGASD.

Coverage only. It prints counts, dates, routes and the presence (never the content) of fields; it never prints or
stores a price, bid, ask, volume, result or settlement value.
- the settled events of KXAAAGASD by route (live / historical), their close dates and the runs of consecutive dates;
- for how many markets the fields `expiration_value` and `result` are present and non-empty (presence only);
- the historical cutoff;
- whether a 1-minute candle request answers for one old (historical-route) and one recent (live-route) market, and how
  many candles came back (a count only).
Output: work/coverage.json.

Run: .venv/bin/python -I lab/tick.py --run screens 2026-12-08-gas-trend/probe_coverage.py
"""
from __future__ import annotations

import datetime as dt
import json
from collections import Counter

from lab import common as c

HERE = c.ROOT / "screens" / "2026-12-08-gas-trend"
API = "https://api.elections.kalshi.com/trade-api/v2"
c.set_rate("api.elections.kalshi.com", 3.5)   # basic tier 20/s published; listings 429 above ~4/s (LEARNINGS)
SERIES = "KXAAAGASD"


def listing(route: str) -> list[dict]:
    out, cur = [], None
    for _ in range(60):
        q = {"series_ticker": SERIES, "limit": 1000}
        if route == "markets":
            q["status"] = "settled"
        if cur:
            q["cursor"] = cur
        j = c.get(f"{API}/{route}", **q)
        ms = j.get("markets") or []
        for m in ms:
            out.append({"ticker": m.get("ticker"), "event": m.get("event_ticker"), "close": m.get("close_time"),
                        "open": m.get("open_time"), "exp": m.get("expected_expiration_time"),
                        "has_ev": m.get("expiration_value") not in (None, ""),
                        "has_res": m.get("result") not in (None, ""), "route": route})
        cur = j.get("cursor")
        if not cur or not ms:
            break
    return out


def runs(dates: list[str]) -> list[list]:
    ds = sorted({dt.date.fromisoformat(d) for d in dates})
    out = []
    for d in ds:
        if out and (d - out[-1][1]).days == 1:
            out[-1][1] = d
            out[-1][2] += 1
        else:
            out.append([d, d, 1])
    return [[a.isoformat(), b.isoformat(), n] for a, b, n in out]


def main() -> None:
    cut = c.get(f"{API}/historical/cutoff")
    print("cutoff", json.dumps(cut)[:300])
    rows = listing("markets") + listing("historical/markets")
    seen = {}
    for r in rows:
        seen.setdefault(r["ticker"], r)
    rows = list(seen.values())
    by_route = Counter(r["route"] for r in rows)
    ev_dates = {}
    for r in rows:
        if r["close"]:
            d = (c.parse(r["close"]) - dt.timedelta(hours=5)).date().isoformat()   # the close's ET-ish calendar day
            ev_dates.setdefault(r["event"], d)
    # the event's own date is in its ticker (KXAAAGASD-26DEC07); keep the ticker date as the label
    tick_dates = {}
    for e in ev_dates:
        part = e.split("-")[1] if e and "-" in e else ""
        try:
            tick_dates[e] = dt.datetime.strptime(part, "%y%b%d").date().isoformat()
        except ValueError:
            tick_dates[e] = None
    print("markets", len(rows), "by route", dict(by_route), "events", len(ev_dates))
    print("expiration_value present:", sum(r["has_ev"] for r in rows), "of", len(rows),
          "| result present:", sum(r["has_res"] for r in rows))
    ev_route = Counter()
    for e in ev_dates:
        rs = {r["route"] for r in rows if r["event"] == e}
        ev_route["+".join(sorted(rs))] += 1
    print("events by route", dict(ev_route))
    good = [d for d in tick_dates.values() if d]
    print("ticker dates parsed", len(good), "of", len(tick_dates))
    for a, b, n in runs(good):
        print(f"  run {a} .. {b}  {n} days")
    per_ev = Counter(r["event"] for r in rows)
    print("markets per event", dict(Counter(per_ev.values()).most_common(10)))
    # one candle request per route (counts only)
    old = sorted((r for r in rows if r["route"] == "historical/markets"), key=lambda r: r["close"] or "")
    new = sorted((r for r in rows if r["route"] == "markets"), key=lambda r: r["close"] or "")
    for tag, r in (("historical", old[len(old) // 2] if old else None), ("live", new[len(new) // 2] if new else None)):
        if not r:
            continue
        a = int(c.parse(r["open"]).timestamp())
        b = int(c.parse(r["close"]).timestamp())
        try:
            if tag == "historical":
                j = c.get(f"{API}/historical/markets/{r['ticker']}/candlesticks", start_ts=a, end_ts=b,
                          period_interval=1)
                n = len(j.get("candlesticks") or [])
            else:
                j = c.get(f"{API}/markets/candlesticks", market_tickers=r["ticker"], start_ts=a, end_ts=b,
                          period_interval=1)
                n = sum(len(m.get("candlesticks") or []) for m in (j.get("markets") or []))
            print(f"candles {tag} {r['ticker']}: {n} one-minute candles over {(b - a) // 60} minutes")
        except Exception as e:  # noqa: BLE001
            print(f"candles {tag} {r['ticker']}: error {e!r}"[:200])
    (HERE / "work").mkdir(parents=True, exist_ok=True)
    (HERE / "work" / "coverage.json").write_text(json.dumps(
        {"markets": len(rows), "by_route": dict(by_route), "events": len(ev_dates), "runs": runs(good),
         "expiration_value_present": sum(r["has_ev"] for r in rows), "cutoff": cut}, indent=1))


if __name__ == "__main__":
    main()
