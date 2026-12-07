"""Notes, 2026-12-07 (director): the shape of the news-shock screen's sources (lead directive 7). Tests no rule.
Reads coverage only: file sizes, line counts, field layout, archive listings. Prints no headline text and no price.

    --run screens 2026-12-07-notes-news-shock-source/survey.py gdelt     # GKG file sizes, timing, field layout
    --run screens 2026-12-07-notes-news-shock-source/survey.py binance   # which perps have 1m archives, and from when
"""
from __future__ import annotations

import io
import json
import re
import sys
import time
import urllib.error
import urllib.request
import zipfile

from lab import common as c

GD = "http://data.gdeltproject.org/gdeltv2"
c.set_rate("data.gdeltproject.org", 20.0)   # GDELT publishes no limit for its static files; screen #22 ran 16 workers
S3H = "s3-ap-northeast-1.amazonaws.com"
S3 = f"https://{S3H}/data.binance.vision"
c.set_rate(S3H, 40.0)   # AWS S3 publishes >= 5,500 GET/HEAD a second per prefix; 40/s is under 1% of it


def head(url: str) -> tuple[int, int | None]:
    req = urllib.request.Request(url, method="HEAD", headers={"User-Agent": "paper-lab/1"})
    try:
        with urllib.request.urlopen(req, timeout=60) as r:
            return r.status, int(r.headers.get("Content-Length") or 0)
    except urllib.error.HTTPError as e:
        return e.code, None


def gdelt() -> None:
    out = {}
    for ts in ["20260701000000", "20260701120000", "20260815180000", "20260915060000", "20261015123000",
               "20261115180000", "20261203000000", "20261206120000"]:
        st, n = head(f"{GD}/{ts}.gkg.csv.zip")
        out[ts] = {"status": st, "bytes": n}
        print(ts, st, n, flush=True)
    ts = "20261015123000"
    t0 = time.monotonic()
    data = c._send(urllib.request.Request(f"{GD}/{ts}.gkg.csv.zip", headers={"User-Agent": "paper-lab/1"}))
    t1 = time.monotonic()
    raw = zipfile.ZipFile(io.BytesIO(data)).read(zipfile.ZipFile(io.BytesIO(data)).namelist()[0])
    t2 = time.monotonic()
    low = raw.lower()
    lines = raw.count(b"\n")
    hits = {}
    for kw in [b"bitcoin", b"crypto", b"ethereum", b"stablecoin", b"btc", b"page_title", b"page_precisepubtimestamp"]:
        hits[kw.decode()] = low.count(kw)
    t3 = time.monotonic()
    first = raw.split(b"\n", 1)[0].split(b"\t")
    layout = {"fields": len(first), "date_field_1": first[1].decode()[:20], "has_title": b"<PAGE_TITLE>" in first[-1]}
    out["timing"] = {"zip_bytes": len(data), "raw_bytes": len(raw), "download_s": round(t1 - t0, 2),
                     "unzip_s": round(t2 - t1, 2), "scan_s": round(t3 - t2, 2), "lines": lines,
                     "keyword_counts": hits, "layout": layout}
    print(json.dumps(out["timing"], indent=1), flush=True)
    c.write_json(c.ROOT / "screens/2026-12-07-notes-news-shock-source/work/gdelt_shape.json", out)


def binance() -> None:
    out = {}
    for sym in ["BTCUSDT", "ETHUSDT", "SPYUSDT", "QQQUSDT", "IWMUSDT", "XAUUSDT", "PAXGUSDT", "SOLUSDT"]:
        row = {}
        for ym in ["2025-12", "2026-03", "2026-06", "2026-07", "2026-11"]:
            st, n = head(f"{S3}/data/futures/um/monthly/klines/{sym}/1m/{sym}-1m-{ym}.zip")
            row[ym] = st
        for d in ["2026-12-01", "2026-12-06"]:
            st, n = head(f"{S3}/data/futures/um/daily/klines/{sym}/1m/{sym}-1m-{d}.zip")
            row[d] = st
        st, n = head(f"{S3}/data/futures/um/monthly/fundingRate/{sym}/{sym}-fundingRate-2026-11.zip")
        row["funding-2026-11"] = st
        out[sym] = row
        print(sym, row, flush=True)
    c.write_json(c.ROOT / "screens/2026-12-07-notes-news-shock-source/work/binance_cover.json", out)


if __name__ == "__main__":
    {"gdelt": gdelt, "binance": binance}[sys.argv[1]]()
