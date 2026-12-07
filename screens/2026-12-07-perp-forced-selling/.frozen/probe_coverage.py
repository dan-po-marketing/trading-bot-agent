"""Coverage probe for screen S = 38 (forced selling on liquid crypto perps). Director, 2026-12-07.

Reads file LISTINGS of data.binance.vision (names and dates) and the column names (first line) and row counts of two
archive files. It never reads a price, an open-interest value, a trade, a liquidation size or any other value.

    --run screens 2026-12-07-perp-forced-selling/probe_coverage.py

Output: work/probe_coverage.json
"""
from __future__ import annotations

import io
import json
import re
import urllib.request
import zipfile

from lab import common as c

HERE = c.ROOT / "screens" / "2026-12-07-perp-forced-selling"
S3 = "https://s3-ap-northeast-1.amazonaws.com/data.binance.vision"
BV = "https://data.binance.vision"


def keys(prefix: str, limit_pages: int = 50) -> list[str]:
    out, marker = [], ""
    for _ in range(limit_pages):
        q = {"prefix": prefix, **({"marker": marker} if marker else {})}
        xml = c.get_text(S3, **q)
        got = re.findall(r"<Key>([^<]+)</Key>", xml)
        out += got
        if "<IsTruncated>true</IsTruncated>" not in xml or not got:
            break
        marker = got[-1]
    return out


def dirs(prefix: str) -> list[str]:
    out, marker = [], ""
    while True:
        q = {"delimiter": "/", "prefix": prefix, **({"marker": marker} if marker else {})}
        xml = c.get_text(S3, **q)
        got = re.findall(rf"<Prefix>{re.escape(prefix)}([^<]+)/</Prefix>", xml)
        out += got
        if "<IsTruncated>true</IsTruncated>" not in xml or not got:
            return sorted(set(out))
        marker = f"{prefix}{got[-1]}/"


def span(prefix: str) -> dict:
    ks = [k for k in keys(prefix) if k.endswith(".zip")]
    dates = sorted(re.findall(r"(\d{4}-\d{2}(?:-\d{2})?)\.zip$", k)[0] for k in ks if re.search(r"\d{4}-\d{2}(-\d{2})?\.zip$", k))
    return {"files": len(dates), "first": dates[0] if dates else None, "last": dates[-1] if dates else None}


def header(url: str) -> dict:
    raw = c._send(urllib.request.Request(url, headers=c.HEADERS))
    z = zipfile.ZipFile(io.BytesIO(raw))
    lines = z.read(z.namelist()[0]).decode().splitlines()
    first = lines[0] if lines else ""
    has_header = not first[:1].isdigit()
    return {"columns": first.split(",") if has_header else f"no header; {len(first.split(','))} fields",
            "rows": len(lines) - (1 if has_header else 0)}


def main() -> None:
    res: dict = {}
    res["daily_types"] = dirs("data/futures/um/daily/")
    res["monthly_types"] = dirs("data/futures/um/monthly/")
    met = dirs("data/futures/um/daily/metrics/")
    res["metrics_symbols"] = len(met)
    liq = dirs("data/futures/um/daily/liquidationSnapshot/") if "liquidationSnapshot" in res["daily_types"] else []
    res["liquidation_symbols"] = len(liq)
    probe_syms = ["BTCUSDT", "ETHUSDT", "SOLUSDT", "DOGEUSDT", "XRPUSDT", "1000PEPEUSDT", "FTTUSDT", "LUNA2USDT",
                  "LUNAUSDT", "APEUSDT"]
    res["metrics_span"] = {s: span(f"data/futures/um/daily/metrics/{s}/") for s in probe_syms if s in met}
    res["metrics_missing_probe_syms"] = [s for s in probe_syms if s not in met]
    if liq:
        res["liquidation_span"] = {s: span(f"data/futures/um/daily/liquidationSnapshot/{s}/")
                                   for s in ("BTCUSDT", "ETHUSDT", "SOLUSDT") if s in liq}
    res["btc_monthly_kline_intervals"] = dirs("data/futures/um/monthly/klines/BTCUSDT/")
    res["btc_1m_monthly_span"] = span("data/futures/um/monthly/klines/BTCUSDT/1m/")
    res["btc_funding_monthly_span"] = span("data/futures/um/monthly/fundingRate/BTCUSDT/")
    if "bookDepth" in res["daily_types"]:
        res["btc_bookdepth_span"] = span("data/futures/um/daily/bookDepth/BTCUSDT/")
    kl = dirs("data/futures/um/monthly/klines/")
    res["monthly_kline_symbols"] = len(kl)
    res["monthly_kline_symbols_usdt_perp"] = len([s for s in kl if s.endswith("USDT") and "_" not in s])
    # column names and row counts only (format), one file each
    res["metrics_format"] = header(f"{BV}/data/futures/um/daily/metrics/BTCUSDT/BTCUSDT-metrics-2022-11-01.zip")
    res["kline_1m_format"] = header(f"{BV}/data/futures/um/monthly/klines/BTCUSDT/1m/BTCUSDT-1m-2022-11.zip")
    if liq and res.get("liquidation_span", {}).get("BTCUSDT", {}).get("last"):
        d = res["liquidation_span"]["BTCUSDT"]["last"]
        res["liquidation_format"] = header(
            f"{BV}/data/futures/um/daily/liquidationSnapshot/BTCUSDT/BTCUSDT-liquidationSnapshot-{d}.zip")
    (HERE / "work").mkdir(exist_ok=True)
    c.write_json(HERE / "work" / "probe_coverage.json", res)
    print(json.dumps(res, indent=1))


if __name__ == "__main__":
    main()
