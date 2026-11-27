"""Probe 2026-11-27 (director): can a runner reach Polymarket Perps' public market data, and how deep is its history?

Field meanings and coverage only. It prints no price comparison between venues and no return, so it cannot inform a
later protocol's result. Run: .venv/bin/python -I lab/tick.py --run screens 2026-11-27-pm-perps-probe/probe.py
"""
from __future__ import annotations

import json
import urllib.error
from datetime import datetime, timezone

from lab import common as c

PM = "https://api.perpetuals.polymarket.com/v1/info"
# No published rate limit for the public info routes (docs.polymarket.com/perps/market-data, read 2026-11-27);
# 2 requests a second is a conservative cap until one is published.
c.set_rate("api.perpetuals.polymarket.com", 2.0)
# Lighter (Walt's venue): no published public limit either; one request only.
c.set_rate("mainnet.zklighter.elliot.ai", 1.0)


def ts(ms) -> str:
    return datetime.fromtimestamp(int(ms) / 1000, timezone.utc).strftime("%Y-%m-%d %H:%M")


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


inst = show("instruments", lambda: c.get(f"{PM}/instruments"))
rows = inst if isinstance(inst, list) else (inst or {}).get("instruments") or (inst or {}).get("data") or []
if isinstance(inst, dict) and not rows:
    print("instrument keys:", list(inst.keys())[:20])
print("instruments:", len(rows))
if rows:
    print("fields:", sorted(rows[0].keys()))
    print("first row:", json.dumps(rows[0])[:1500])
    for r in rows:
        keep = {k: r.get(k) for k in ("instrument_id", "id", "symbol", "name", "category", "asset_class", "tier",
                                        "status", "max_leverage", "created_at", "listed_at", "schedule",
                                        "funding_multiplier", "base_asset", "underlying")
                if k in r}
        print(json.dumps(keep)[:400])

# history depth for two instruments: the first equity-like and the first crypto-like row, by their own category field
def pick(word):
    for r in rows:
        blob = json.dumps(r).lower()
        if word in blob:
            return r
    return None


for word in ("equit", "crypto"):
    r = pick(word)
    if not r:
        print("no instrument mentions", word)
        continue
    iid = r.get("instrument_id", r.get("id"))
    sym = r.get("symbol", r.get("name"))
    print(f"=== {word}: {sym} id {iid}")
    start = int(datetime(2026, 5, 1, tzinfo=timezone.utc).timestamp() * 1000)
    k = show(f"klines 1h {sym}", lambda: c.get(f"{PM}/klines", instrument_id=iid, interval="1h", start_timestamp=start))
    ks = k if isinstance(k, list) else (k or {}).get("klines") or (k or {}).get("data") or []
    if isinstance(k, dict) and not ks:
        print("kline keys:", list(k.keys())[:20])
    if ks:
        print("kline rows:", len(ks), "fields/first:", json.dumps(ks[0])[:400])
        t0 = ks[0].get("t", ks[0].get("open_time", ks[0].get("timestamp"))) if isinstance(ks[0], dict) else ks[0][0]
        print("first candle at:", ts(t0) if t0 else "?")
    f = show(f"funding {sym}", lambda: c.get(f"{PM}/funding", instrument_id=iid, start_timestamp=start))
    fs = f if isinstance(f, list) else (f or {}).get("funding") or (f or {}).get("data") or []
    if isinstance(f, dict) and not fs:
        print("funding keys:", list(f.keys())[:20])
    if fs:
        print("funding rows:", len(fs), "fields:", sorted(fs[0].keys()) if isinstance(fs[0], dict) else "list")
    t = show(f"trades {sym}", lambda: c.get(f"{PM}/trades", instrument_id=iid))
    tr = t if isinstance(t, list) else (t or {}).get("trades") or (t or {}).get("data") or []
    if tr:
        print("trade fields:", sorted(tr[0].keys()) if isinstance(tr[0], dict) else "list")

tk = show("tickers", lambda: c.get(f"{PM}/tickers"))
tks = tk if isinstance(tk, list) else (tk or {}).get("tickers") or (tk or {}).get("data") or []
if tks:
    print("ticker fields:", sorted(tks[0].keys()) if isinstance(tks[0], dict) else "list", "count", len(tks))

lo = show("lighter orderBooks", lambda: c.get("https://mainnet.zklighter.elliot.ai/api/v1/orderBooks"))
if lo:
    print("lighter keys:", list(lo.keys())[:10])
