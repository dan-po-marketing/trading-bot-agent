"""Coverage probe for screen S = 44 (leveraged-ETF perps against their underlying's perp at night). Director, 2026-12-08.

Reads listings only: the stored 11-22 exchangeInfo snapshot of Binance's TradFi perps (symbol, onboard date) and the
data.binance.vision S3 listing of which monthly files exist (klines 1m, funding) for the 11 symbols of the 6 pairs.
Never opens a file, so it reads no price, volume, trade or outcome.

    --run screens 2026-12-08-letf-perp-gap/probe_coverage.py
"""
from __future__ import annotations

import json
import re

from lab import common as c

HERE = c.ROOT / "screens" / "2026-12-08-letf-perp-gap"
SNAP = c.ROOT / "screens" / "2026-11-22-news-shorts" / "notes" / "binance_equity_perps_20261122.json"
P = json.loads((HERE / "params.json").read_text())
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
    ob = {r["sym"]: r["onboard"] for r in json.loads(SNAP.read_text())}
    syms = sorted({s for pr in P["pairs"] for s in (pr["letf"], pr["under"])})
    out = []
    for s in syms:
        kl = months_of(keys(f"data/futures/um/monthly/klines/{s}/1m/"))
        fr = months_of(keys(f"data/futures/um/monthly/fundingRate/{s}/"))
        out.append({"sym": s, "onboard": ob.get(s), "klines_1m": kl, "funding": fr})
        print(s, "onboard", ob.get(s), "klines 1m", kl[0] + ".." + kl[-1] if kl else "-", len(kl),
              "funding", fr[0] + ".." + fr[-1] if fr else "-", len(fr))
    (HERE / "work").mkdir(parents=True, exist_ok=True)
    c.write_json(HERE / "work" / "probe_coverage.json", out)
    lacking = [(e["sym"], m) for e in out for m in ("2026-07", "2026-08", "2026-09", "2026-10", "2026-11")
               if e["onboard"] and e["onboard"][:7] <= m and m not in e["klines_1m"]]
    print("symbols", len(out), "listed months without a 1m klines file:", lacking)


if __name__ == "__main__":
    main()
