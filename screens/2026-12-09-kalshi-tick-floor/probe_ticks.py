"""Coverage probe for screen S = 45 (director, 2026-12-09): the tick structure of Kalshi's hourly crypto ladders.

Reads market METADATA only: tick size, price-level structure and price ranges, strike type, strikes per event, the
spacing of neighbouring strikes, open and close times, and the historical cutoff. It drops every price, bid, ask,
volume, result and settlement field of the market objects without reading them. Output: work/probe_ticks.json.

Run: .venv/bin/python -I lab/tick.py --run screens 2026-12-09-kalshi-tick-floor/probe_ticks.py
"""
from __future__ import annotations

import json
import re
import statistics
from collections import Counter, defaultdict

from lab import common as c

HERE = c.ROOT / "screens" / "2026-12-09-kalshi-tick-floor"
K = "https://api.elections.kalshi.com/trade-api/v2"
# Kalshi basic tier: 20 reads a second published; listings drew 429s above about 4 a second (LEARNINGS, 2026-11-30).
c.set_rate("api.elections.kalshi.com", 3.5)
SERIES = ["KXBTCD", "KXETHD", "KXSOLD", "KXXRPD", "KXDOGED", "KXBNBD", "KXHYPED"]
META = ("tick_size", "price_level_structure", "price_ranges", "response_price_units", "strike_type",
        "fractional_trading_enabled", "risk_limit_cents", "notional_value", "notional_value_dollars")
# Two sample windows of settled markets: one early in the period, one late (UTC).
WINDOWS = [("2026-10-09T00:00:00Z", "2026-10-09T03:00:00Z"), ("2026-12-07T00:00:00Z", "2026-12-07T03:00:00Z")]


def ts(s: str) -> int:
    return int(c.parse(s).timestamp())


def strike_of(m: dict):
    if m.get("floor_strike") is not None:
        try:
            return float(m["floor_strike"])
        except (TypeError, ValueError):
            pass
    g = re.search(r"-T([0-9]+(?:\.[0-9]+)?)$", m.get("ticker") or "")
    return float(g.group(1)) if g else None


def main() -> None:
    out = {"cutoff": c.get(f"{K}/historical/cutoff"), "series": {}}
    print("cutoff", json.dumps(out["cutoff"]))
    for s in SERIES:
        ser = c.get(f"{K}/series/{s}").get("series") or {}
        row = {"fee_type": ser.get("fee_type"), "fee_multiplier": ser.get("fee_multiplier"),
               "frequency": ser.get("frequency"), "windows": []}
        for a, b in WINDOWS:
            ms, cur = [], None
            for _ in range(20):
                q = {"series_ticker": s, "status": "settled", "limit": 1000, "min_close_ts": ts(a), "max_close_ts": ts(b)}
                if cur:
                    q["cursor"] = cur
                r = c.get(f"{K}/markets", **q)
                got = r.get("markets") or []
                # keep metadata only; prices, quotes, volumes and results are dropped here, unread
                ms += [{k: m.get(k) for k in ("ticker", "event_ticker", "open_time", "close_time", "floor_strike")
                        + META} for m in got]
                cur = r.get("cursor")
                if not cur or not got:
                    break
            by_ev = defaultdict(list)
            for m in ms:
                by_ev[m["event_ticker"]].append(m)
            spacing, nstrikes, window_min = [], [], Counter()
            for ev, lst in by_ev.items():
                ks = sorted(k for k in (strike_of(m) for m in lst) if k)
                nstrikes.append(len(ks))
                if len(ks) > 2:
                    mid = ks[len(ks) // 2]
                    diffs = [y - x for x, y in zip(ks, ks[1:]) if y > x]
                    if diffs and mid:
                        spacing.append(statistics.median(diffs) / mid)
                w = (ts(lst[0]["close_time"]) - ts(lst[0]["open_time"])) // 60
                window_min[w] += 1
            meta = Counter()
            for m in ms:
                for k in META:
                    meta[f"{k}={json.dumps(m.get(k), sort_keys=True)}"] += 1
            row["windows"].append({
                "from": a, "to": b, "markets": len(ms), "events": len(by_ev),
                "strikes_per_event": {"min": min(nstrikes, default=None), "median": statistics.median(nstrikes) if nstrikes else None,
                                      "max": max(nstrikes, default=None)},
                "median_relative_strike_spacing": statistics.median(spacing) if spacing else None,
                "window_minutes": dict(window_min),
                "metadata_values": dict(meta.most_common(40)),
            })
        out["series"][s] = row
        print(s, json.dumps(row)[:1500])
    (HERE / "work").mkdir(parents=True, exist_ok=True)
    (HERE / "work" / "probe_ticks.json").write_text(json.dumps(out, indent=1))


if __name__ == "__main__":
    main()
