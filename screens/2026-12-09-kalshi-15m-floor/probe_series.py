"""Coverage probe for screen S = 46 (director, 2026-12-09): Kalshi's 15-minute crypto series.

Reads METADATA only: the series list (titles, frequency, fee settings, settlement sources), the historical cutoff, and
for each 15-minute crypto series the number of settled markets a UTC day on the live route, the markets per event,
open and close times, strike type, tick structure and one market's rules text. Every price, bid, ask, volume, result,
strike value and settlement field of the market objects is dropped here without being read (only whether
`floor_strike` is present is kept, never its value). Output: work/probe_series.json.

Run: .venv/bin/python -I lab/tick.py --run screens 2026-12-09-kalshi-15m-floor/probe_series.py
"""
from __future__ import annotations

import json
import time
from collections import Counter, defaultdict
from datetime import datetime, timezone

from lab import common as c

HERE = c.ROOT / "screens" / "2026-12-09-kalshi-15m-floor"
K = "https://api.elections.kalshi.com/trade-api/v2"
# Kalshi basic tier: 20 reads a second published; listings drew 429s above about 4 a second (LEARNINGS, 2026-11-30).
c.set_rate("api.elections.kalshi.com", 3.5)
META = ("tick_size", "price_level_structure", "price_ranges", "response_price_units", "strike_type",
        "fractional_trading_enabled", "can_close_early", "market_type")
UTC = timezone.utc
DAY0 = "2026-10-01T00:00:00Z"
DAY1 = "2026-12-09T00:00:00Z"


def ts(s: str) -> int:
    return int(c.parse(s).timestamp())


def day_of(t: int) -> str:
    return datetime.fromtimestamp(t, UTC).strftime("%Y-%m-%d")


def list_series() -> list:
    out, cur = [], None
    for _ in range(30):
        q = {"category": "Crypto", "limit": 1000}
        if cur:
            q["cursor"] = cur
        r = c.get(f"{K}/series", **q)
        got = r.get("series") or []
        out += got
        cur = r.get("cursor")
        if not cur or not got:
            break
    return out


def main() -> None:
    t_start = time.monotonic()
    out = {"cutoff": c.get(f"{K}/historical/cutoff"), "series": {}}
    print("cutoff", json.dumps(out["cutoff"]))
    allser = list_series()
    freq = Counter(s.get("frequency") for s in allser)
    out["crypto_series_count"] = len(allser)
    out["crypto_frequencies"] = dict(freq)
    fifteen = [s for s in allser if s.get("frequency") == "fifteen_min" or str(s.get("ticker", "")).endswith("15M")]
    out["fifteen_min_series"] = [{k: s.get(k) for k in ("ticker", "title", "frequency", "fee_type", "fee_multiplier",
                                                         "settlement_sources", "contract_url", "tags")}
                                 for s in fifteen]
    print("fifteen-minute crypto series:", [s.get("ticker") for s in fifteen])
    d0, d1 = ts(DAY0), ts(DAY1)
    for s in fifteen:
        tk = s.get("ticker")
        row = {"per_day": {}, "markets_per_event": Counter(), "window_minutes": Counter(), "meta": Counter(),
               "floor_strike_present": Counter(), "rules_primary_example": None, "first_close": None,
               "last_close": None}
        for day in range(d0, d1, 86400):
            ms, cur = [], None
            for _ in range(20):
                q = {"series_ticker": tk, "status": "settled", "limit": 1000, "min_close_ts": day,
                     "max_close_ts": day + 86400 - 1}
                if cur:
                    q["cursor"] = cur
                try:
                    r = c.get(f"{K}/markets", **q)
                except Exception as e:  # noqa: BLE001 - a probe: record and go on
                    row.setdefault("errors", []).append(f"{day_of(day)} {e!r}"[:200])
                    break
                got = r.get("markets") or []
                # metadata only; prices, quotes, volumes, results and strike values are dropped here, unread
                ms += [{"ticker": m.get("ticker"), "event_ticker": m.get("event_ticker"),
                        "open_time": m.get("open_time"), "close_time": m.get("close_time"),
                        "has_floor_strike": m.get("floor_strike") is not None,
                        "rules_primary": m.get("rules_primary"),
                        **{k: m.get(k) for k in META}} for m in got]
                cur = r.get("cursor")
                if not cur or not got:
                    break
            row["per_day"][day_of(day)] = len(ms)
            ev = defaultdict(int)
            for m in ms:
                ev[m["event_ticker"]] += 1
                if m.get("open_time") and m.get("close_time"):
                    row["window_minutes"][(ts(m["close_time"]) - ts(m["open_time"])) // 60] += 1
                    ct = ts(m["close_time"])
                    row["first_close"] = ct if row["first_close"] is None else min(row["first_close"], ct)
                    row["last_close"] = ct if row["last_close"] is None else max(row["last_close"], ct)
                for k in META:
                    row["meta"][f"{k}={json.dumps(m.get(k), sort_keys=True)}"] += 1
                row["floor_strike_present"][str(m["has_floor_strike"])] += 1
                if row["rules_primary_example"] is None and m.get("rules_primary"):
                    row["rules_primary_example"] = m["rules_primary"]
            for n in ev.values():
                row["markets_per_event"][n] += 1
        days = row["per_day"]
        row["days_with_markets"] = sum(1 for v in days.values() if v)
        row["markets_total"] = sum(days.values())
        row["first_close"] = day_of(row["first_close"]) if row["first_close"] else None
        row["last_close"] = day_of(row["last_close"]) if row["last_close"] else None
        for k in ("markets_per_event", "window_minutes", "meta", "floor_strike_present"):
            row[k] = dict(row[k].most_common(30))
        out["series"][tk] = row
        print(tk, json.dumps({k: row[k] for k in ("markets_total", "days_with_markets", "first_close", "last_close",
                                                    "markets_per_event", "window_minutes")}))
    out["seconds"] = round(time.monotonic() - t_start, 1)
    (HERE / "work").mkdir(parents=True, exist_ok=True)
    (HERE / "work" / "probe_series.json").write_text(json.dumps(out, indent=1))
    print("seconds", out["seconds"])


if __name__ == "__main__":
    main()
