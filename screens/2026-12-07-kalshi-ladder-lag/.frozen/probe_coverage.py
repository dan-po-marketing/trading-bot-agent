"""Coverage probe for screen S = 41 (Kalshi hourly price ladders against the Binance perp). Director, 2026-12-07.

Reads coverage only: Kalshi's historical cutoff, the hourly series of the Crypto and Commodities categories (ticker,
title, fee), counts of settled events in one sample day, and for one event per series the market count, strike type,
strike spacing, open/close times and the response size; the Binance archive's symbol directories. It never reads a
price, a quote, a trade or an outcome (no bid, ask, last price, volume, result or settlement field is touched).

    --run screens 2026-12-07-kalshi-ladder-lag/probe_coverage.py
"""
from __future__ import annotations

import json
import re
import time
import urllib.error
import urllib.request
from collections import Counter

from lab import common as c

HERE = c.ROOT / "screens" / "2026-12-07-kalshi-ladder-lag"
WORK = HERE / "work"
K = "https://api.elections.kalshi.com/trade-api/v2"
KHOST = "api.elections.kalshi.com"
S3H = "s3-ap-northeast-1.amazonaws.com"
S3 = f"https://{S3H}/data.binance.vision"
# Kalshi basic tier: 20 reads a second published (docs.kalshi.com, rate limits); listing routes drew HTTP 429 above
# about 4 a second (LEARNINGS, 2026-11-30), so 3.5 a second here.
c.set_rate(KHOST, 3.5)
c.set_rate(S3H, 10.0)   # AWS S3 publishes >= 5,500 GET requests a second per prefix


def ts(s) -> int:
    return int(c.parse(s).timestamp())


def get(url, **q):
    for k in range(5):
        try:
            return c.get(url, **q)
        except urllib.error.HTTPError as e:
            if e.code in (400, 404) or k == 4:
                raise
        except Exception:  # noqa: BLE001
            if k == 4:
                raise
        time.sleep(3 * (k + 1))


def main() -> None:
    out: dict = {}
    out["cutoff"] = get(f"{K}/historical/cutoff")
    print("historical cutoff:", out["cutoff"])

    series = []
    for cat in ("Crypto", "Commodities", "Financials"):
        r = get(f"{K}/series", category=cat, limit=1000)
        for s in r.get("series") or []:
            if s.get("frequency") == "hourly":
                series.append({"ticker": s.get("ticker"), "title": s.get("title"), "category": cat,
                               "fee_type": s.get("fee_type"), "fee_multiplier": s.get("fee_multiplier")})
    out["hourly_series"] = series
    print(f"hourly series: {len(series)}")
    for s in series:
        print(f"  {s['category']:12s} {s['ticker']:16s} {s['fee_type']} x{s['fee_multiplier']}  {s['title']}")

    lo, hi = ts("2026-12-05T00:00:00Z"), ts("2026-12-06T00:00:00Z")
    rows = []
    for s in series:
        t = s["ticker"]
        try:
            r = get(f"{K}/events", series_ticker=t, status="settled", min_close_ts=lo, max_close_ts=hi - 1, limit=200)
        except Exception as e:  # noqa: BLE001
            print(f"  {t}: events error {e!r}")
            continue
        evs = r.get("events") or []
        row = {"series": t, "events_settled_1205": len(evs)}
        if evs:
            e0 = sorted(evs, key=lambda e: e.get("event_ticker") or "")[len(evs) // 2]
            et = e0.get("event_ticker")
            raw = c._send(urllib.request.Request(
                f"{K}/markets?event_ticker={et}&limit=1000", headers=c.HEADERS))
            ms = json.loads(raw).get("markets") or []
            fl = sorted(float(m["floor_strike"]) for m in ms if m.get("floor_strike") is not None)
            gaps = Counter(round(b - a, 6) for a, b in zip(fl, fl[1:]))
            row.update({
                "sample_event": et, "markets": len(ms), "bytes": len(raw),
                "bytes_per_market": round(len(raw) / max(1, len(ms))),
                "strike_types": dict(Counter(m.get("strike_type") for m in ms)),
                "strike_gap_top": gaps.most_common(3),
                "strike_min": fl[0] if fl else None, "strike_max": fl[-1] if fl else None,
                "open_time": sorted({m.get("open_time") for m in ms})[:2],
                "close_time": sorted({m.get("close_time") for m in ms})[:2],
                "ticker_example": ms[0].get("ticker") if ms else None,
                "rules_example": (ms[0].get("rules_primary") or "")[:240] if ms else None,
            })
        rows.append(row)
        print(json.dumps(row))
    out["series_sample"] = rows

    want = ["BTCUSDT", "ETHUSDT", "SOLUSDT", "XRPUSDT", "DOGEUSDT", "BNBUSDT", "HYPEUSDT", "XAUUSDT", "XAGUSDT",
            "CLUSDT", "BZUSDT", "NATGASUSDT", "COPPERUSDT", "XPTUSDT", "XPDUSDT"]
    have = {}
    for sym in want:
        xml = c.get_text(S3, delimiter="/", prefix=f"data/futures/um/monthly/klines/{sym}/1m/")
        months = sorted(set(re.findall(rf"{sym}-1m-(\d{{4}}-\d\d)\.zip<", xml)))
        have[sym] = {"monthly_1m_files": len(months), "first": months[0] if months else None,
                     "last": months[-1] if months else None}
        print(f"  binance {sym}: {have[sym]}")
    out["binance"] = have
    c.write_json(WORK / "probe_coverage.json", out)


if __name__ == "__main__":
    main()
