"""Coverage probe for screen S = 46 (director, 2026-12-09): the rules and structure of Kalshi's KXCRYPTOLEAD15M.

Reads METADATA and RULES TEXT only: the series record (fee type and multiplier, settlement sources), and for three
settled events (one early, one middle, one late in the period) each market's ticker, titles, sub-titles, strike type,
custom strike, open/close/expiration times and both rules texts. Every price, bid, ask, volume, open interest, result
and settlement field is dropped here without being read. Output: work/probe_lead.json.

Run: .venv/bin/python -I lab/tick.py --run screens 2026-12-09-kalshi-15m-floor/probe_lead.py
"""
from __future__ import annotations

import json

from lab import common as c

HERE = c.ROOT / "screens" / "2026-12-09-kalshi-15m-floor"
K = "https://api.elections.kalshi.com/trade-api/v2"
# Kalshi basic tier: 20 reads a second published; listings drew 429s above about 4 a second (LEARNINGS, 2026-11-30).
c.set_rate("api.elections.kalshi.com", 3.5)
S = "KXCRYPTOLEAD15M"
KEEP = ("ticker", "event_ticker", "title", "subtitle", "yes_sub_title", "no_sub_title", "strike_type", "custom_strike",
        "open_time", "close_time", "expected_expiration_time", "expiration_time", "latest_expiration_time",
        "rules_primary", "rules_secondary", "market_type", "price_level_structure", "can_close_early",
        "settlement_timer_seconds")
WINDOWS = [("2026-10-05T12:00:00Z", "2026-10-05T12:20:00Z"), ("2026-11-05T12:00:00Z", "2026-11-05T12:20:00Z"),
           ("2026-12-07T12:00:00Z", "2026-12-07T12:20:00Z")]


def ts(s: str) -> int:
    return int(c.parse(s).timestamp())


def main() -> None:
    ser = c.get(f"{K}/series/{S}").get("series") or {}
    out = {"series": {k: ser.get(k) for k in ("ticker", "title", "frequency", "category", "fee_type", "fee_multiplier",
                                              "settlement_sources", "contract_url", "contract_terms_url", "tags")},
           "events": []}
    for a, b in WINDOWS:
        r = c.get(f"{K}/markets", series_ticker=S, status="settled", limit=100, min_close_ts=ts(a), max_close_ts=ts(b))
        ms = [{k: m.get(k) for k in KEEP} for m in (r.get("markets") or [])]   # metadata only, prices unread
        out["events"].append({"window": [a, b], "markets": ms})
        print(a, len(ms), [m.get("yes_sub_title") for m in ms])
    ev = out["events"][-1]["markets"][0]["event_ticker"] if out["events"][-1]["markets"] else None
    if ev:
        e = c.get(f"{K}/events/{ev}").get("event") or {}
        out["event_record"] = {k: e.get(k) for k in ("event_ticker", "series_ticker", "title", "sub_title",
                                                     "mutually_exclusive", "category", "strike_date", "strike_period")}
    (HERE / "work").mkdir(parents=True, exist_ok=True)
    (HERE / "work" / "probe_lead.json").write_text(json.dumps(out, indent=1))
    print(json.dumps(out["series"]))
    print(json.dumps(out.get("event_record")))
    m0 = out["events"][-1]["markets"][0] if out["events"][-1]["markets"] else {}
    print("rules_primary:", m0.get("rules_primary"))
    print("rules_secondary:", m0.get("rules_secondary"))
    try:  # environment check only: is numpy installed for the screen's model?
        import numpy  # noqa: F401
        print("numpy: True", numpy.__version__)
    except Exception:
        print("numpy: False")


if __name__ == "__main__":
    main()
