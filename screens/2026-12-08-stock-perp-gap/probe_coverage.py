"""Coverage probe for screen S = 42 (Binance stock perps against their stock during US hours). Director, 2026-12-08.

Reads listings only: the stored 11-22 exchangeInfo snapshot of Binance's TradFi perps (symbol, type, onboard date) and
the data.binance.vision S3 listing of which monthly files exist (premium-index klines 1m, klines 1m, funding) for each
symbol. Never opens a file, so it reads no price, volume, trade or outcome.

    --run screens 2026-12-08-stock-perp-gap/probe_coverage.py
"""
from __future__ import annotations

import json
import re
from collections import Counter

from lab import common as c

HERE = c.ROOT / "screens" / "2026-12-08-stock-perp-gap"
SNAP = c.ROOT / "screens" / "2026-11-22-news-shorts" / "notes" / "binance_equity_perps_20261122.json"
S3H = "s3-ap-northeast-1.amazonaws.com"
S3 = f"https://{S3H}/data.binance.vision"
c.set_rate(S3H, 40.0)   # AWS S3 publishes >= 5,500 GET requests a second per prefix; 40/s is under 1% of it


def keys(prefix: str) -> list[str]:
    out, marker = [], ""
    while True:
        q = {"prefix": prefix, **({"marker": marker} if marker else {})}
        xml = c.get_text(S3, **q)
        got = re.findall(r"<Key>([^<]+)</Key>", xml)
        out += got
        if "<IsTruncated>true</IsTruncated>" not in xml or not got:
            return out
        marker = got[-1]


def months_of(ks: list[str]) -> list[str]:
    return sorted({m.group(1) for k in ks for m in [re.search(r"-(\d{4}-\d{2})\.zip$", k)] if m})


def main() -> None:
    snap = json.loads(SNAP.read_text())
    print("snapshot rows", len(snap), Counter(r["type"] for r in snap))
    out = []
    for r in snap:
        s = r["sym"]
        pi = months_of(keys(f"data/futures/um/monthly/premiumIndexKlines/{s}/1m/"))
        kl = months_of(keys(f"data/futures/um/monthly/klines/{s}/1m/"))
        fr = months_of(keys(f"data/futures/um/monthly/fundingRate/{s}/"))
        out.append({"sym": s, "type": r["type"], "onboard": r["onboard"], "premium_1m": pi, "klines_1m": kl,
                    "funding": fr})
    (HERE / "work").mkdir(parents=True, exist_ok=True)
    c.write_json(HERE / "work" / "probe_coverage.json", out)
    by_month = Counter(m for e in out for m in e["premium_1m"])
    print("symbols", len(out), "with premium 1m files", sum(1 for e in out if e["premium_1m"]))
    print("premium 1m symbol-months by month", dict(sorted(by_month.items())))
    print("klines 1m symbol-months", sum(len(e["klines_1m"]) for e in out),
          "funding symbol-months", sum(len(e["funding"]) for e in out))
    for e in out:
        print(e["sym"], e["type"], e["onboard"], "pi", len(e["premium_1m"]),
              (e["premium_1m"][0] + ".." + e["premium_1m"][-1]) if e["premium_1m"] else "-",
              "kl", len(e["klines_1m"]), "fr", len(e["funding"]))


if __name__ == "__main__":
    main()
