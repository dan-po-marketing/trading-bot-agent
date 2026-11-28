"""Probe 2 (director, 2026-11-28 slot-free run): family I's revive condition on Walt's venue.

Map row I closes the family as "costs" with the revive "only if spreads between venues hold for weeks at >= 30% a
year". Its evidence covers OKX, Gate, Hyperliquid and Polymarket Perps against Binance; Lighter (Walt's venue) was
never checked. Lighter's public `funding-rates` route returns the current rate of every symbol on Lighter, Binance,
Bybit and Hyperliquid in one request. This probe:
1. infers the rate units from BTC and ETH (printed raw);
2. prints the distribution of |Lighter - Binance| in % a year over Lighter perps with >= $1M of daily volume, and
   the count >= 30% a year (a snapshot: a necessary condition for "spreads hold for weeks", not a sufficient one);
3. tries the `fundings` history route with a few parameter forms (coverage only).
No position or P&L is simulated.

Run: .venv/bin/python -I lab/tick.py --run screens 2026-11-28-slot-probes/probe2.py
"""
from __future__ import annotations

import json
import time
import urllib.error
from datetime import datetime, timezone

from lab import common as c

LT = "https://mainnet.zklighter.elliot.ai/api/v1"
c.set_rate("mainnet.zklighter.elliot.ai", 1.0)   # no published limit found for public REST routes


def show(name, f):
    try:
        out = f()
        print(f"--- {name}: OK")
        return out
    except urllib.error.HTTPError as e:
        body = ""
        try:
            body = e.read().decode()[:200]
        except Exception:  # noqa: BLE001
            pass
        print(f"--- {name}: HTTP {e.code} {body}")
    except Exception as e:  # noqa: BLE001
        print(f"--- {name}: {e!r}"[:300])
    return None


fr = show("funding-rates", lambda: c.get(f"{LT}/funding-rates")) or {}
rows = fr.get("funding_rates", [])
by = {}
for r in rows:
    by.setdefault(r["symbol"], {})[r["exchange"]] = float(r["rate"])
for s in ("BTC", "ETH", "SOL", "HYPE", "XRP"):
    print("raw", s, by.get(s))

det = show("orderBookDetails", lambda: c.get(f"{LT}/orderBookDetails")) or {}
vol, oi, mid_of = {}, {}, {}
for d in det.get("order_book_details", []):
    if d.get("market_type") == "perp" and d.get("status") == "active":
        vol[d["symbol"]] = float(d.get("daily_quote_token_volume") or 0)
        oi[d["symbol"]] = float(d.get("open_interest_usd") or 0) if d.get("open_interest_usd") else None
        mid_of[d["symbol"]] = d["market_id"]
print("active perps:", len(vol), "| with >= $1M daily volume:", sum(v >= 1e6 for v in vol.values()))

# units: the docs' default rate is 0.01% per 8 h on Binance. Print the median |rate| per exchange over shared symbols.
shared = [s for s in by if "lighter" in by[s] and "binance" in by[s]]
for ex in ("lighter", "binance", "bybit", "hyperliquid"):
    xs = sorted(abs(by[s][ex]) for s in shared if ex in by[s])
    if xs:
        print(f"median |rate| {ex}: {xs[len(xs)//2]:.3e} over {len(xs)} shared symbols")


def yearly(ex, x):
    """Assumed: every exchange's `rate` is per 8 h (checked against the medians printed above)."""
    return x * 3 * 365 * 100


liq = [s for s in shared if vol.get(s, 0) >= 1e6]
spreads = sorted(((yearly("lighter", by[s]["lighter"]) - yearly("binance", by[s]["binance"])), s) for s in liq)
absd = sorted(abs(d) for d, _ in spreads)
if absd:
    print(f"liquid shared perps: {len(absd)}; |Lighter - Binance| %/yr: median {absd[len(absd)//2]:.1f}, "
          f"p90 {absd[int(len(absd)*0.9)]:.1f}, >= 30%: {sum(x >= 30 for x in absd)}")
    big = [(round(d, 1), s, round(vol[s] / 1e6, 1)) for d, s in spreads if abs(d) >= 30]
    print("|spread| >= 30%/yr (spread, symbol, $M daily volume):", big[:15])

# history route forms (coverage only)
now = int(time.time())
mid = mid_of.get("BTC", 1)
forms = [
    dict(market_id=mid, resolution="1h", start_timestamp=now - 7 * 86400, end_timestamp=now, count_back=168),
    dict(market_id=mid, resolution="1h", start_timestamp=(now - 7 * 86400) * 1000, end_timestamp=now * 1000,
         count_back=168),
    dict(market_id=mid, resolution="1d", start_timestamp=now - 60 * 86400, end_timestamp=now, count_back=60),
]
for q in forms:
    h = show(f"fundings {q}", lambda: c.get(f"{LT}/fundings", **q))
    if isinstance(h, dict):
        hr = h.get("fundings") or []
        print("  keys", list(h.keys()), "rows", len(hr), "fields", sorted(hr[0].keys()) if hr else None)
        if hr:
            ts = sorted(int(x.get("timestamp", 0)) for x in hr)
            cv = lambda x: datetime.fromtimestamp(x / (1000 if x > 1e11 else 1), timezone.utc).strftime("%m-%d %H:%M")
            print("  from", cv(ts[0]), "to", cv(ts[-1]), "| first row", json.dumps(hr[0])[:200])
            break
