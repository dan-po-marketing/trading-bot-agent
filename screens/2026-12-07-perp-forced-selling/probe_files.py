"""Coverage probe (added after the freeze, through --fix): which monthly `1mo` and `1d` kline files the archive lists for
a few symbols, and the HTTP status of one GET on each host. Names and status codes only; no file content is read.
Director, 2026-12-07.

    --run screens 2026-12-07-perp-forced-selling/probe_files.py
"""
from __future__ import annotations

import json
import re
import urllib.error
import urllib.request

from lab import common as c

HERE = c.ROOT / "screens" / "2026-12-07-perp-forced-selling"
S3 = "https://s3-ap-northeast-1.amazonaws.com/data.binance.vision"
BV = "https://data.binance.vision"


def keys(prefix: str) -> list[str]:
    out, marker = [], ""
    for _ in range(20):
        q = {"prefix": prefix, **({"marker": marker} if marker else {})}
        xml = c.get_text(S3, **q)
        got = re.findall(r"<Key>([^<]+)</Key>", xml)
        out += got
        if "<IsTruncated>true</IsTruncated>" not in xml or not got:
            break
        marker = got[-1]
    return [k.rsplit("/", 1)[-1] for k in out if k.endswith(".zip")]


def status(url: str) -> int:
    try:
        req = urllib.request.Request(url, headers=c.HEADERS, method="HEAD")
        with urllib.request.urlopen(req, timeout=60, context=c.CTX) as r:
            return r.status
    except urllib.error.HTTPError as e:
        return e.code


def main() -> None:
    res = {}
    for s in ("BTCUSDT", "ETHUSDT", "SOLUSDT"):
        res[f"{s} 1mo"] = keys(f"data/futures/um/monthly/klines/{s}/1mo/")
    res["ETHUSDT 1d (names)"] = keys("data/futures/um/monthly/klines/ETHUSDT/1d/")[-30:]
    p = "data/futures/um/monthly/klines/ETHUSDT/1mo/ETHUSDT-1mo-2023-07.zip"
    q = "data/futures/um/monthly/klines/ETHUSDT/1d/ETHUSDT-1d-2024-07.zip"
    res["status"] = {f"S3 {p}": status(f"{S3}/{p}"), f"BV {p}": status(f"{BV}/{p}"),
                     f"S3 {q}": status(f"{S3}/{q}"), f"BV {q}": status(f"{BV}/{q}")}
    (HERE / "work").mkdir(exist_ok=True)
    c.write_json(HERE / "work" / "probe_files.json", res)
    print(json.dumps(res, indent=1))


if __name__ == "__main__":
    main()
