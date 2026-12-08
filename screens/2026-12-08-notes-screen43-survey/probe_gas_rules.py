"""Notes survey for screen 43 (director, 2026-12-08): the shape of Kalshi's AAA gas-price series (national daily
KXAAAGASD, weekly KXAAAGASW, state daily series, daily diesel KXDIESELD): rules text, strike layout, open and close
times, and how many events close on each date.

Coverage only: it prints rules text, strike fields, times and counts. It never prints or stores a price, bid, ask,
volume, result or settlement value (those fields are dropped from every row before anything is printed or saved).
Output: work/gas_rules.json.

Run: .venv/bin/python -I lab/tick.py --run screens 2026-12-08-notes-screen43-survey/probe_gas_rules.py
"""
from __future__ import annotations

import json
from collections import Counter

from lab import common as c

HERE = c.ROOT / "screens" / "2026-12-08-notes-screen43-survey"
API = "https://api.elections.kalshi.com/trade-api/v2"
c.set_rate("api.elections.kalshi.com", 3.5)   # basic tier 20/s published; listings 429 above ~4/s (LEARNINGS)
SERIES = ["KXAAAGASD", "KXAAAGASW", "KXAAAGASDCA", "KXAAAGASDTX", "KXDIESELD"]
KEEP = ("ticker", "event_ticker", "strike_type", "floor_strike", "cap_strike", "open_time", "close_time",
        "expected_expiration_time", "expiration_time", "latest_expiration_time", "can_close_early", "status",
        "rules_primary", "rules_secondary", "yes_sub_title", "no_sub_title", "subtitle", "title", "functional_strike",
        "custom_strike", "tick_size", "price_level_structure", "settlement_timer_seconds")


def markets(series: str) -> list[dict]:
    out = []
    for route in ("markets", "historical/markets"):
        cur = None
        for _ in range(40):
            q = {"series_ticker": series, "limit": 1000}
            if route == "markets":
                q["status"] = "settled"
            if cur:
                q["cursor"] = cur
            try:
                j = c.get(f"{API}/{route}", **q)
            except Exception as e:  # noqa: BLE001
                print(series, route, "error", repr(e)[:100])
                break
            ms = j.get("markets") or []
            for m in ms:
                out.append({k: m.get(k) for k in KEEP if k in m} | {"_route": route})
            cur = j.get("cursor")
            if not cur or not ms:
                break
    return out


def main() -> None:
    allrows = {}
    for s in SERIES:
        try:
            ser = c.get(f"{API}/series/{s}").get("series") or {}
        except Exception as e:  # noqa: BLE001
            ser = {"error": repr(e)[:100]}
        info = {k: ser.get(k) for k in ("ticker", "title", "category", "frequency", "fee_type", "fee_multiplier",
                                         "settlement_sources", "contract_url", "contract_terms_url", "tags")}
        ms = markets(s)
        by_ev = Counter(m.get("event_ticker") for m in ms)
        closes = sorted({(m.get("close_time") or "")[:10] for m in ms if m.get("close_time")})
        per_day = Counter((m.get("close_time") or "")[:10] for m in ms)
        ev_per_day = Counter()
        seen = set()
        for m in ms:
            e = m.get("event_ticker")
            if e in seen:
                continue
            seen.add(e)
            ev_per_day[(m.get("close_time") or "")[:10]] += 1
        st = Counter(m.get("strike_type") for m in ms)
        ct_hours = Counter((m.get("close_time") or "")[11:16] for m in ms)
        ot_hours = Counter((m.get("open_time") or "")[11:16] for m in ms)
        life_h = Counter()
        for m in ms:
            if m.get("open_time") and m.get("close_time"):
                life_h[round((c.parse(m["close_time"]) - c.parse(m["open_time"])).total_seconds() / 3600)] += 1
        print("=" * 100)
        print(s, json.dumps(info)[:600])
        print(" markets", len(ms), "events", len(by_ev), "markets/event", dict(Counter(by_ev.values()).most_common(8)))
        print(" close dates", len(closes), closes[:3], "...", closes[-3:])
        print(" events per close date", dict(Counter(ev_per_day.values()).most_common(6)))
        print(" strike types", dict(st), "close HH:MM", dict(ct_hours.most_common(6)), "open HH:MM",
              dict(ot_hours.most_common(6)), "life h", dict(life_h.most_common(6)))
        # gaps in the daily calendar of close dates
        import datetime as dt
        ds = [dt.date.fromisoformat(d) for d in closes if d]
        gaps = Counter((b - a).days for a, b in zip(ds, ds[1:]))
        print(" gaps between close dates (days: count)", dict(sorted(gaps.items())))
        wd = Counter(d.strftime("%a") for d in ds)
        print(" close weekdays", dict(wd))
        evs = sorted(by_ev, key=lambda e: min((m.get("close_time") or "") for m in ms if m.get("event_ticker") == e))
        for e in (evs[:1] + evs[len(evs) // 2:len(evs) // 2 + 1] + evs[-1:]):
            rows = [m for m in ms if m.get("event_ticker") == e]
            print(" -- event", e, "markets", len(rows))
            for m in sorted(rows, key=lambda r: (r.get("floor_strike") or 0, r.get("ticker")))[:6]:
                print("    ", m.get("ticker"), m.get("strike_type"), m.get("floor_strike"), m.get("cap_strike"),
                      "open", m.get("open_time"), "close", m.get("close_time"), "exp", m.get("expected_expiration_time"),
                      "| yes:", (m.get("yes_sub_title") or "")[:40])
            r0 = rows[0]
            print("     rules:", (r0.get("rules_primary") or "")[:500])
            print("     rules2:", (r0.get("rules_secondary") or "")[:400])
        allrows[s] = {"info": info, "markets": len(ms), "events": len(by_ev), "close_dates": closes}
    (HERE / "work").mkdir(parents=True, exist_ok=True)
    (HERE / "work" / "gas_rules.json").write_text(json.dumps(allrows, indent=1))


if __name__ == "__main__":
    main()
