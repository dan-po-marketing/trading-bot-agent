"""Probe 3 (director, 2026-11-28 slot-free run): does Predict.fun (the prediction-market venue inside Binance Wallet
since 2026-04) serve market data keyless? Hard rule 2 allows only keyless public data. No key is sent.
Prints HTTP status, top-level fields and counts only; no price is compared with any other venue.

Run: .venv/bin/python -I lab/tick.py --run screens 2026-11-28-slot-probes/probe3.py
"""
from __future__ import annotations

import json
import urllib.error

from lab import common as c

# Third-party guide (May 2026) gives 240 requests a minute as the default limit; a handful of requests at 1/s here.
c.set_rate("api.predict.fun", 1.0)
c.set_rate("predict.fun", 1.0)


def show(name, url, **q):
    try:
        out = c.get(url, **q)
        print(f"--- {name}: OK")
        return out
    except urllib.error.HTTPError as e:
        body = ""
        try:
            body = e.read().decode()[:300]
        except Exception:  # noqa: BLE001
            pass
        print(f"--- {name}: HTTP {e.code} {body}")
    except Exception as e:  # noqa: BLE001
        print(f"--- {name}: {e!r}"[:300])
    return None


for name, url, q in [
    ("markets (no key)", "https://api.predict.fun/v1/markets", {"first": 5}),
    ("markets (no params)", "https://api.predict.fun/v1/markets", {}),
    ("categories", "https://api.predict.fun/v1/categories", {"first": 5}),
    ("testnet markets", "https://api-testnet.predict.fun/v1/markets", {"first": 2}),
]:
    out = show(name, url, **q)
    if isinstance(out, dict):
        print("  keys:", list(out.keys())[:10])
        data = out.get("data")
        if isinstance(data, list) and data:
            print("  rows:", len(data), "| fields:", sorted(data[0].keys())[:40])
            print("  first title:", str(data[0].get("title") or data[0].get("question"))[:120])
        elif isinstance(data, dict):
            print("  data keys:", list(data.keys())[:20])
