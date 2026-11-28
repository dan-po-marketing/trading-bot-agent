"""Probe 2026-11-28 ~12:00 UTC (director, slot-free run). Map-level checks only; no strategy P&L is computed.

A. Family H's revive condition (map row H: "only when hedgeable liquid coins pay near 90% a year for weeks"):
   OKX funding-rate-history for E1's 25 frozen coins, the last ~30 days; per-coin sum of settled rates over the last
   7 and 30 days, in % a year. The same check the 11-25 map review ran on Sep-Oct archives, now on fresh data.
B. Polymarket Perps coverage: instruments without a Binance twin in screen 36's universe (pre-IPO, GPU rental,
   indices, oil, anything listed after 11-27): category, listing time, leverage, open interest and volume from the
   tickers route. The funding of those instruments is deliberately NOT printed, so that a later protocol can still be
   written blind to it. Coins' current funding is printed (part of A).
C. Lighter (Walt's venue) coverage: which public routes answer keyless, their fields, and the depth of funding
   history for one market. No funding level is printed here.

Run: .venv/bin/python -I lab/tick.py --run screens 2026-11-28-slot-probes/probe.py
"""
from __future__ import annotations

import json
import time
import urllib.error
from datetime import datetime, timezone
from pathlib import Path

from lab import common as c

OKX = "https://www.okx.com/api/v5/public"
PM = "https://api.perpetuals.polymarket.com/v1/info"
LT = "https://mainnet.zklighter.elliot.ai/api/v1"
# OKX publishes 10 requests per 2 s per IP for public/funding-rate-history; 90% of it is 4.5/s, 4/s used here.
c.set_rate("www.okx.com", 4.0)
# Polymarket Perps: no published limit for the public info routes (docs read 2026-11-27); 2/s as in screen 36's probe.
c.set_rate("api.perpetuals.polymarket.com", 2.0)
# Lighter: no published limit found for public REST routes; 1/s, a handful of requests.
c.set_rate("mainnet.zklighter.elliot.ai", 1.0)

ROOT = Path(__file__).resolve().parents[2]
NOW = datetime.now(timezone.utc)
NOW_MS = int(NOW.timestamp() * 1000)


def show(name, f):
    try:
        out = f()
        print(f"--- {name}: OK")
        return out
    except urllib.error.HTTPError as e:
        print(f"--- {name}: HTTP {e.code}")
    except Exception as e:  # noqa: BLE001 - a probe reports every failure
        print(f"--- {name}: {e!r}"[:300])
    return None


def rows_of(x, *keys):
    if isinstance(x, list):
        return x
    if isinstance(x, dict):
        for k in keys + ("data", "result", "items"):
            if isinstance(x.get(k), list):
                return x[k]
    return []


# ---------------------------------------------------------------- A: H regime on OKX
print("=" * 30, "A: OKX funding, E1's 25 coins", NOW.strftime("%Y-%m-%d %H:%M"))
coins = json.loads((ROOT / "experiments/E1-funding-carry/universe.json").read_text())["coins"]
res = []
for coin in coins:
    inst = f"{coin}-USDT-SWAP"
    got, after = [], None
    for _ in range(4):   # up to 400 settlements: 30 days even for hourly coins needs 720, so stop at 30 days or 4 pages
        q = {"instId": inst, "limit": 100}
        if after:
            q["after"] = after
        d = show(f"okx {inst}", lambda: c.get(f"{OKX}/funding-rate-history", **q))
        rs = rows_of(d)
        if not rs:
            break
        got += rs
        after = rs[-1]["fundingTime"]
        if NOW_MS - int(after) > 31 * 86400_000:
            break
    if not got:
        continue
    def ann(days):
        lo = NOW_MS - days * 86400_000
        xs = [float(r["realizedRate"] or r["fundingRate"]) for r in got if int(r["fundingTime"]) >= lo]
        span = (NOW_MS - max(lo, min(int(r["fundingTime"]) for r in got))) / 86400_000
        return (sum(xs) * 365 / span * 100) if xs and span > 0 else None, len(xs)
    a7, n7 = ann(7)
    a30, n30 = ann(30)
    res.append((coin, a7, a30, n7, n30))
res.sort(key=lambda r: -(r[2] or -1e9))
print(f"{'coin':8s} {'7d %/yr':>9s} {'30d %/yr':>9s} {'n7':>4s} {'n30':>4s}")
for coin, a7, a30, n7, n30 in res:
    print(f"{coin:8s} {a7 if a7 is not None else float('nan'):9.1f} {a30 if a30 is not None else float('nan'):9.1f} "
          f"{n7:4d} {n30:4d}")
a30s = sorted(r[2] for r in res if r[2] is not None)
a7s = sorted(r[1] for r in res if r[1] is not None)
if a30s:
    print(f"median 30d {a30s[len(a30s)//2]:.1f}%/yr; median 7d {a7s[len(a7s)//2]:.1f}%/yr; "
          f"coins >= 50%/yr over 30d: {sum(x >= 50 for x in a30s)}; >= 90%: {sum(x >= 90 for x in a30s)}; "
          f"over 7d >= 90%: {sum(x >= 90 for x in a7s)}")

# ---------------------------------------------------------------- B: PM Perps coverage
print("=" * 30, "B: Polymarket Perps instruments without a Binance twin")
uni = json.loads((ROOT / "screens/2026-11-27-pm-perps-carry/universe.json").read_text())
paired = {p["pm"] for p in uni["pairs"]}
inst = show("pm instruments", lambda: c.get(f"{PM}/instruments"))
irows = rows_of(inst, "instruments")
print("instruments now:", len(irows), "| paired in screen 36:", len(paired))
tk = show("pm tickers", lambda: c.get(f"{PM}/tickers"))
trows = rows_of(tk, "tickers")
if trows:
    print("ticker fields:", sorted(trows[0].keys()))
tmap = {}
for t in trows:
    k = t.get("instrument_id", t.get("id"))
    tmap[k] = t
coin_f = []
for r in irows:
    iid = r.get("instrument_id", r.get("id"))
    sym = r.get("symbol", r.get("name"))
    t = tmap.get(iid, {})
    cat = r.get("category")
    if sym not in paired:
        keep = {k: r.get(k) for k in ("symbol", "category", "base_asset", "max_leverage", "funding_interval")}
        live = r.get("ui_live_time")
        keep["ui_live"] = (datetime.fromtimestamp(int(live) / 1000, timezone.utc).strftime("%Y-%m-%d")
                           if live else None)
        for k in ("open_interest", "volume_24h", "quote_volume_24h", "turnover_24h", "index_price", "mark_price",
                  "long_count", "short_count"):
            if k in t:
                keep[k] = t[k]
        print("UNPAIRED", json.dumps(keep)[:400])
    elif cat == "crypto":
        fr = t.get("funding_rate", t.get("funding"))
        if fr is not None:
            coin_f.append((sym, float(fr) * 24 * 365 * 100))
if coin_f:
    coin_f.sort(key=lambda x: -x[1])
    vals = [v for _, v in coin_f]
    print(f"PM coins, current hourly funding in %/yr: n {len(vals)}, median {vals[len(vals)//2]:.1f}, "
          f"top 5 {[(s, round(v, 1)) for s, v in coin_f[:5]]}")

# ---------------------------------------------------------------- C: Lighter coverage
print("=" * 30, "C: Lighter public routes")
ob = show("lighter orderBooks", lambda: c.get(f"{LT}/orderBooks"))
obr = rows_of(ob, "order_books")
print("markets:", len(obr), "| fields:", sorted(obr[0].keys()) if obr else None)
if obr:
    print("first:", json.dumps(obr[0])[:500])
    kinds = {}
    for r in obr:
        kinds[r.get("market_type", r.get("type", "?"))] = kinds.get(r.get("market_type", r.get("type", "?")), 0) + 1
    print("market types:", kinds, "| statuses:", sorted({str(r.get("status")) for r in obr}))
det = show("lighter orderBookDetails", lambda: c.get(f"{LT}/orderBookDetails"))
if isinstance(det, dict):
    print("details keys:", list(det.keys())[:10])
    drows = rows_of(det, "order_book_details", "spot_order_book_details")
    if drows:
        print("detail fields:", sorted(drows[0].keys()))
fr = show("lighter funding-rates", lambda: c.get(f"{LT}/funding-rates"))
if fr is not None:
    frows = rows_of(fr, "funding_rates")
    print("funding-rates keys:", list(fr.keys())[:10] if isinstance(fr, dict) else type(fr).__name__,
          "| rows", len(frows), "| fields", sorted(frows[0].keys()) if frows else None,
          "| exchanges", sorted({str(x.get("exchange")) for x in frows})[:10] if frows else None)
mid = obr[0].get("market_id", 0) if obr else 0
start_s = int(time.time()) - 120 * 86400
fh = show("lighter fundings (history, one market)",
          lambda: c.get(f"{LT}/fundings", market_id=mid, resolution="1h", start_timestamp=start_s,
                        end_timestamp=int(time.time()), count_back=2000))
if fh is not None:
    hrows = rows_of(fh, "fundings")
    print("fundings keys:", list(fh.keys())[:10] if isinstance(fh, dict) else type(fh).__name__,
          "| rows", len(hrows), "| fields", sorted(hrows[0].keys()) if hrows else None)
    if hrows:
        ts = sorted(int(h.get("timestamp", 0)) for h in hrows)
        f = lambda x: datetime.fromtimestamp(x / (1000 if x > 1e11 else 1), timezone.utc).strftime("%Y-%m-%d %H:%M")
        print("history from", f(ts[0]), "to", f(ts[-1]))
