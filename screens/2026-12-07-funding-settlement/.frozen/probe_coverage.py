"""Coverage probe for screen S = 40 (funding-settlement flows). Director, 2026-12-07. Reads NO price, trade or outcome:
archive listings, which monthly files exist, and COUNTS of settled funding rows whose |rate| >= the threshold fixed in
PROTOCOL.md from the mechanism (0.10% a settlement = a taker round trip) before this probe ran. Funding rates are the
rule's signal, not prices; only counts are printed. Downloads are cached under logs/ (git-ignored) for the screen.

    --run screens 2026-12-07-funding-settlement/probe_coverage.py
"""
from __future__ import annotations

import csv
import io
import json
import re
import time
import urllib.error
import urllib.parse
import urllib.request
import zipfile
from collections import Counter, defaultdict
from concurrent.futures import ThreadPoolExecutor
from datetime import datetime, timezone

from lab import common as c

HERE = c.ROOT / "screens" / "2026-12-07-funding-settlement"
WORK = HERE / "work"
LOGS = c.ROOT / "logs" / "screen-2026-12-07-funding-settlement"
S3H = "s3-ap-northeast-1.amazonaws.com"
S3 = f"https://{S3H}/data.binance.vision"
BV = "https://data.binance.vision"
c.set_rate(S3H, 40.0)   # AWS S3 publishes >= 5,500 GET requests a second per prefix; 40/s is under 1% of it
THRESH = 0.001
MONTHS = [f"{y}-{m:02d}" for y in (2023, 2024, 2025, 2026) for m in range(1, 13)]
MONTHS = [m for m in MONTHS if "2023-12" <= m <= "2026-11"]
STARTED = time.monotonic()
DEADLINE_S = 17 * 60


def fetch(path: str) -> bytes | None:
    f = LOGS / path
    if f.exists():
        return f.read_bytes()
    miss = f.with_name(f.name + ".404")
    if miss.exists():
        return None
    for base in (S3, BV):
        try:
            data = c._send(urllib.request.Request(f"{base}/{urllib.parse.quote(path, safe='/')}", headers=c.HEADERS))
        except urllib.error.HTTPError as e:
            if e.code == 404:
                miss.parent.mkdir(parents=True, exist_ok=True)
                miss.write_text("")
                return None
            if e.code == 403 and base == S3:
                continue
            raise
        f.parent.mkdir(parents=True, exist_ok=True)
        tmp = f.with_name(f.name + ".part")
        tmp.write_bytes(data)
        tmp.replace(f)
        return data
    return None


def s3_dirs(prefix: str) -> list[str]:
    out, marker = [], ""
    while True:
        q = {"delimiter": "/", "prefix": prefix, **({"marker": marker} if marker else {})}
        xml = c.get_text(S3, **q)
        got = re.findall(rf"<Prefix>{re.escape(prefix)}([^<]+)/</Prefix>", xml)
        out += got
        if "<IsTruncated>true</IsTruncated>" not in xml or not got:
            return sorted(set(out))
        marker = f"{prefix}{got[-1]}/"


def s3_keys(prefix: str) -> list[str]:
    xml = c.get_text(S3, prefix=prefix)
    return re.findall(r"<Key>([^<]+)</Key>", xml)


def main() -> None:
    fund_syms = [s for s in s3_dirs("data/futures/um/monthly/fundingRate/") if s.endswith("USDT") and "_" not in s]
    k1m_syms = set(s3_dirs("data/futures/um/monthly/klines/"))
    print("fundingRate USDT symbols", len(fund_syms), "| monthly klines symbols", len(k1m_syms))
    for s in ("BTCUSDT", "ETHUSDT", "SOLUSDT"):
        keys = s3_keys(f"data/futures/um/monthly/klines/{s}/1m/{s}-1m-2026-1")
        keys += s3_keys(f"data/futures/um/monthly/fundingRate/{s}/{s}-fundingRate-2026-1")
        keys += s3_keys(f"data/futures/um/monthly/klines/{s}/1d/{s}-1d-2026-1")
        print(s, "2026-1x files:", sorted(k.rsplit("/", 1)[-1] for k in keys if k.endswith(".zip")))
    jobs = [(s, m) for s in fund_syms for m in MONTHS]

    def one(j):
        s, m = j
        if time.monotonic() - STARTED > DEADLINE_S:
            return s, m, "late"
        d = fetch(f"data/futures/um/monthly/fundingRate/{s}/{s}-fundingRate-{m}.zip")
        if d is None:
            return s, m, None
        z = zipfile.ZipFile(io.BytesIO(d))
        rows = [r for r in csv.reader(io.StringIO(z.read(z.namelist()[0]).decode())) if r]
        header = rows[0] if rows and not rows[0][0][:1].isdigit() else None
        if header:
            rows = rows[1:]
        return s, m, (header, rows)

    with ThreadPoolExecutor(32) as ex:
        got = list(ex.map(one, jobs))
    late = sum(1 for g in got if g[2] == "late")
    files = sum(1 for g in got if g[2] not in (None, "late"))
    headers = Counter(tuple(g[2][0]) for g in got if g[2] not in (None, "late") and g[2][0])
    rows_n, ev_n, by_year, by_int, by_T, by_date, sym_months = 0, 0, Counter(), Counter(), set(), set(), set()
    ev_by_int_year = Counter()
    for s, m, v in got:
        if v in (None, "late"):
            continue
        for r in v[1]:
            try:
                t, h, f = int(r[0]), r[1], float(r[2])
            except (ValueError, IndexError):
                continue
            rows_n += 1
            if t < 1704067200000:      # 2024-01-01: December 2023 rows are only for the universe's lead-in
                continue
            by_int[h] += 1
            if abs(f) >= THRESH:
                ev_n += 1
                T = round(t / 60000) * 60000
                yr = datetime.fromtimestamp(T / 1000, timezone.utc).strftime("%Y")
                by_year[yr] += 1
                ev_by_int_year[f"{h}h {yr}"] += 1
                by_T.add(T)
                by_date.add(datetime.fromtimestamp(T / 1000, timezone.utc).strftime("%Y-%m-%d"))
                sym_months.add((s, m))
    out = {"fund_symbols": len(fund_syms), "files": files, "late": late, "headers": [list(h) for h in headers],
           "rows": rows_n, "rows_by_interval_2024on": dict(by_int), "events_all_symbols_2024on": ev_n,
           "events_by_year": dict(by_year), "events_by_interval_year": dict(ev_by_int_year),
           "settlement_times_with_event": len(by_T), "dates_with_event": len(by_date),
           "symbol_months_with_event": len(sym_months)}
    WORK.mkdir(parents=True, exist_ok=True)
    c.write_json(WORK / "probe_coverage.json", out)
    print(json.dumps(out, indent=1))


if __name__ == "__main__":
    main()
