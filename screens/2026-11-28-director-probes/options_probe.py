"""Probe 2026-11-28 (director): can a runner reach Binance option data (family J's blocker)?

Coverage only: which option archives data.binance.vision holds, how recent the newest file is, its column names,
and whether Binance's live options API (eapi) answers from a US runner. It prints no volatility, price or return, so
it cannot inform a later protocol's result.

    .venv/bin/python -I lab/tick.py --run screens 2026-11-28-director-probes/options_probe.py
"""
from __future__ import annotations

import csv
import io
import re
import urllib.error
import urllib.request
import zipfile

from lab import common as c

S3 = "https://s3-ap-northeast-1.amazonaws.com/data.binance.vision"
# Amazon S3 serves thousands of GETs a second per prefix; 5/s is far below any published S3 limit.
c.set_rate("s3-ap-northeast-1.amazonaws.com", 5.0)
c.set_rate("eapi.binance.com", 1.0)        # one request only (Binance options REST: 400 weight/min per IP)


def s3_list(prefix: str, marker: str = "") -> tuple[list[str], list[str], bool]:
    q = f"{S3}?delimiter=/&prefix={prefix}" + (f"&marker={marker}" if marker else "")
    xml = c._send(urllib.request.Request(q, headers=c.HEADERS)).decode()
    dirs = re.findall(r"<CommonPrefixes><Prefix>([^<]+)</Prefix></CommonPrefixes>", xml)
    keys = re.findall(r"<Key>([^<]+)</Key>", xml)
    trunc = "<IsTruncated>true</IsTruncated>" in xml
    return dirs, keys, trunc


def all_keys(prefix: str) -> list[str]:
    out, marker = [], ""
    while True:
        _, keys, trunc = s3_list(prefix, marker)
        out += keys
        if not trunc or not keys:
            return out
        marker = keys[-1]


for top in ("data/option/", "data/option/daily/", "data/option/monthly/"):
    try:
        d, k, _ = s3_list(top)
        print(top, "dirs:", d[:30], "keys:", k[:5])
    except Exception as e:  # noqa: BLE001 - a probe reports every failure
        print(top, "error", repr(e)[:200])

for kind in ("BVOLIndex", "EOHSummary"):
    pre = f"data/option/daily/{kind}/"
    try:
        syms, _, _ = s3_list(pre)
    except Exception as e:  # noqa: BLE001
        print(kind, "error", repr(e)[:200])
        continue
    print(f"=== {kind}: {len(syms)} symbols: {[s.split('/')[-2] for s in syms][:40]}")
    for s in syms[:8]:
        keys = [k for k in all_keys(s) if k.endswith(".zip")]
        dates = sorted(re.findall(r"(\d{4}-\d{2}-\d{2})\.zip$", " ".join(keys)) or
                       [m for k in keys for m in re.findall(r"(\d{4}-\d{2}-\d{2})", k)])
        print(f"  {s.split('/')[-2]}: {len(keys)} files, first {dates[:1]}, last {dates[-1:]}")
    if syms:
        keys = sorted(k for k in all_keys(syms[0]) if k.endswith(".zip"))
        if keys:
            raw = c._send(urllib.request.Request(f"https://data.binance.vision/{keys[-1]}", headers=c.HEADERS))
            z = zipfile.ZipFile(io.BytesIO(raw))
            rows = list(csv.reader(io.StringIO(z.read(z.namelist()[0]).decode())))
            print("  newest file:", keys[-1], "rows", len(rows), "header:", rows[0][:30])

try:
    r = c.get("https://eapi.binance.com/eapi/v1/exchangeInfo")
    print("eapi exchangeInfo: OK, option symbols:", len(r.get("optionSymbols", [])))
except urllib.error.HTTPError as e:
    print("eapi exchangeInfo: HTTP", e.code)
except Exception as e:  # noqa: BLE001
    print("eapi exchangeInfo:", repr(e)[:200])
