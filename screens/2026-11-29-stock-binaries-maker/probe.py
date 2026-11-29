"""Screen 26 coverage probe (2026-11-29): counts and availability only. No price, midpoint, trade price or outcome.

- tickers in screen 25's listing (work/list-probe2.json.gz of 2026-11-28-stock-binaries) and their market counts;
- which candidate proxy perps exist in the 11-22 Binance snapshot and in data.binance.vision (S3 listing only);
- whether screen 25's git-ignored downloads survive on this runner;
- listing fields (tick sizes) of one market.
"""
from __future__ import annotations

import collections
import gzip
import json

from lab import common as c

SRC = c.ROOT / "screens" / "2026-11-28-stock-binaries"
SNAP = c.ROOT / "screens" / "2026-11-22-news-shorts" / "notes" / "binance_equity_perps_20261122.json"
S3 = "https://s3-ap-northeast-1.amazonaws.com/data.binance.vision"

rows = json.loads(gzip.decompress((SRC / "work" / "list-probe2.json.gz").read_bytes()))
print("listing rows", len(rows))
print("fields", sorted(rows[0].keys()))
print("one row (no prices):", {k: v for k, v in rows[0].items() if k not in ("tokens",)})
cnt = collections.Counter(r["ticker"] for r in rows)
print("tickers", cnt.most_common())
outs = collections.Counter(tuple(r.get("outcomes") or []) for r in rows)
print("outcomes", outs.most_common(5))

snap = {u["sym"]: u for u in json.loads(SNAP.read_text())}
want = ["DIA", "IWM", "ABNB", "OPEN", "SPCX", "SPY", "QQQ", "EWY", "XAU", "XAG", "GLD", "SLV", "USO", "UNG", "UUP",
        "EWJ", "EWG", "EWU", "FXI", "EWH", "VTI", "VOO", "IVV", "DJI", "NDX", "SPX", "RUT"]
for t in want:
    u = snap.get(f"{t}USDT")
    print("snapshot", t, None if not u else {k: u.get(k) for k in ("sym", "onboard", "underlying", "type", "name")})
print("snapshot symbols", len(snap))
print("ETF-like names in snapshot:", sorted(s for s in snap if s[:-4] in set(want)))

for t in ["DIA", "IWM", "ABNB", "OPEN", "SPCX", "XAU", "XAG"]:
    try:
        txt = c.get_text(S3, delimiter="/", prefix=f"data/futures/um/monthly/klines/{t}USDT/1m/")
        n = txt.count("<Key>")
        first = txt.split("<Key>")[1].split("</Key>")[0] if n else None
        print("archive", t, "monthly 1m files", n, "first", first)
    except Exception as e:  # noqa: BLE001
        print("archive", t, "ERROR", repr(e)[:120])

logs = c.ROOT / "logs" / "screen-2026-11-28-stock-binaries"
print("screen 25 logs present:", logs.exists(), [p.name for p in logs.iterdir()] if logs.exists() else None)
