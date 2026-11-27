"""Probe for screen 2026-11-27 (family N): field meanings and file availability only.

It answers, before any protocol exists:
1. which data.binance.vision archives exist for Binance stock perpetuals (TRADIFI_PERPETUAL): monthly and daily
   klines, mark, index and premium-index klines, monthly funding; how far the daily files reach (publication lag);
2. the column layout of each file type;
3. the mechanics of one weekend for two symbols: when the index price stops changing on Friday and when it starts
   again, whether the perp trades on Saturday and Sunday, and at what hours funding settles (times and interval
   column only; funding rates are NOT printed).
It computes no return of any trading rule and prints no funding rate.

    .venv/bin/python -I lab/tick.py --run screens 2026-11-27-weekend-stock-perps/probe.py
"""
from __future__ import annotations

import csv
import io
import json
import re
import urllib.error
import urllib.request
import zipfile
from datetime import datetime, timezone

from lab import common as c

HERE = c.ROOT / "screens" / "2026-11-27-weekend-stock-perps"
UNIVERSE = c.ROOT / "screens" / "2026-11-22-news-shorts" / "notes" / "binance_equity_perps_20261122.json"
BV = "https://data.binance.vision/data/futures/um"
S3 = "https://s3-ap-northeast-1.amazonaws.com/data.binance.vision"


def raw(url: str) -> bytes | None:
    try:
        return c._send(urllib.request.Request(url, headers=c.HEADERS))
    except urllib.error.HTTPError as e:
        if e.code in (403, 404):
            return None
        raise


def zip_rows(url: str) -> list[list[str]] | None:
    b = raw(url)
    if b is None:
        return None
    z = zipfile.ZipFile(io.BytesIO(b))
    return list(csv.reader(io.StringIO(z.read(z.namelist()[0]).decode())))


def ts(ms) -> str:
    return datetime.fromtimestamp(int(ms) / 1000, timezone.utc).strftime("%Y-%m-%d %H:%M %a")


def s3_keys(prefix: str) -> list[str]:
    out, marker = [], ""
    while True:
        q = f"{S3}?delimiter=/&prefix={prefix}" + (f"&marker={marker}" if marker else "")
        txt = raw(q)
        if txt is None:
            return out
        t = txt.decode()
        keys = re.findall(r"<Key>([^<]+)</Key>", t) + re.findall(r"<Prefix>([^<]+)</Prefix>", t)[1:]
        out += keys
        if "<IsTruncated>true</IsTruncated>" not in t or not keys:
            return out
        marker = keys[-1]


def main() -> None:
    uni = json.loads(UNIVERSE.read_text())
    print("universe:", len(uni), "symbols;", sum(u["type"] == "EQUITY" for u in uni), "EQUITY")

    # 1. which archive types exist, for symbols listed early, mid-year and late
    for sym in ("TSLAUSDT", "NVDAUSDT", "SPYUSDT"):
        for kind, url in [
            ("monthly klines 1h 2026-10", f"{BV}/monthly/klines/{sym}/1h/{sym}-1h-2026-10.zip"),
            ("monthly klines 5m 2026-10", f"{BV}/monthly/klines/{sym}/5m/{sym}-5m-2026-10.zip"),
            ("monthly markPriceKlines 1h 2026-10", f"{BV}/monthly/markPriceKlines/{sym}/1h/{sym}-1h-2026-10.zip"),
            ("monthly indexPriceKlines 1h 2026-10", f"{BV}/monthly/indexPriceKlines/{sym}/1h/{sym}-1h-2026-10.zip"),
            ("monthly premiumIndexKlines 1h 2026-10",
             f"{BV}/monthly/premiumIndexKlines/{sym}/1h/{sym}-1h-2026-10.zip"),
            ("monthly fundingRate 2026-10", f"{BV}/monthly/fundingRate/{sym}/{sym}-fundingRate-2026-10.zip"),
            ("daily klines 1h 2026-11-25", f"{BV}/daily/klines/{sym}/1h/{sym}-1h-2026-11-25.zip"),
            ("daily indexPriceKlines 1h 2026-11-25", f"{BV}/daily/indexPriceKlines/{sym}/1h/{sym}-1h-2026-11-25.zip"),
            ("daily premiumIndexKlines 1h 2026-11-25",
             f"{BV}/daily/premiumIndexKlines/{sym}/1h/{sym}-1h-2026-11-25.zip"),
        ]:
            rows = zip_rows(url)
            if rows is None:
                print(f"{sym:9} {kind:40} MISSING")
                continue
            head = rows[0] if rows and not rows[0][0][:1].isdigit() else None
            data = [r for r in rows if r and r[0][:1].isdigit()]
            print(f"{sym:9} {kind:40} rows {len(data):5}  first {ts(data[0][0]) if data else '-'}  "
                  f"last {ts(data[-1][0]) if data else '-'}  columns {len(data[0]) if data else 0}  header {head}")

    # how far the daily files reach (publication lag)
    keys = s3_keys("data/futures/um/daily/klines/TSLAUSDT/1h/")
    zips = sorted(k for k in keys if k.endswith(".zip"))
    print("daily 1h klines TSLAUSDT:", len(zips), "files, first", zips[:1], "last", zips[-1:])
    keys = s3_keys("data/futures/um/monthly/fundingRate/TSLAUSDT/")
    print("monthly fundingRate TSLAUSDT:", sorted(k.rsplit("/", 1)[-1] for k in keys if k.endswith(".zip")))

    # 3. mechanics of one weekend (2026-10-24/25): index stop and restart, perp trading, funding times
    for sym in ("NVDAUSDT", "TSLAUSDT"):
        idx = [r for r in zip_rows(f"{BV}/monthly/indexPriceKlines/{sym}/1m/{sym}-1m-2026-10.zip") or []
               if r and r[0][:1].isdigit()]
        kl = [r for r in zip_rows(f"{BV}/monthly/klines/{sym}/1m/{sym}-1m-2026-10.zip") or []
              if r and r[0][:1].isdigit()]
        if not idx or not kl:
            print(sym, "1m files missing", len(idx), len(kl))
            continue
        lo = int(datetime(2026, 10, 23, 18, tzinfo=timezone.utc).timestamp() * 1000)
        hi = int(datetime(2026, 10, 27, 0, tzinfo=timezone.utc).timestamp() * 1000)
        w = [r for r in idx if lo <= int(r[0]) < hi]
        changes = [w[i][0] for i in range(1, len(w)) if w[i][4] != w[i - 1][4]]
        # longest run without an index change, i.e. the frozen period
        best, start = (0, None, None), None
        for i in range(1, len(w)):
            if w[i][4] == w[i - 1][4]:
                start = start or w[i - 1][0]
                run = int(w[i][0]) - int(start)
                if run > best[0]:
                    best = (run, start, w[i][0])
            else:
                start = None
        print(f"{sym} index 1m rows {len(w)}, minutes with a change {len(changes)}; longest frozen run "
              f"{best[0] / 3.6e6:.1f} h from {ts(best[1]) if best[1] else '-'} to {ts(best[2]) if best[2] else '-'}")
        kw = [r for r in kl if lo <= int(r[0]) < hi]
        by_day: dict[str, list[int]] = {}
        for r in kw:
            d = ts(r[0])[:14]
            by_day.setdefault(d, [0, 0])
            by_day[d][0] += 1
            by_day[d][1] += int(r[8])            # trade count column
        print(f"{sym} perp 1m bars and trades by day:", {d: tuple(v) for d, v in by_day.items()})
        fr = zip_rows(f"{BV}/monthly/fundingRate/{sym}/{sym}-fundingRate-2026-10.zip") or []
        fr = [r for r in fr if r and r[0][:1].isdigit()]
        print(f"{sym} funding settlement times around the weekend (interval column only):",
              [(ts(r[0]), r[1]) for r in fr if lo <= int(r[0]) < hi])


if __name__ == "__main__":
    main()
