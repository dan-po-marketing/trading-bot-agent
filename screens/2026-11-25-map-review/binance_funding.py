"""Map review 2026-11-25 (director), family H: would E1's OKX result transfer to Binance funding?
Zero tokens, point-in-time public data only; a feasibility check for the map, not a screen (no strategies row).

1. E1's 25 coins (experiments/E1-funding-carry/universe.json): settled funding on Binance USDT-M (data.binance.vision
   monthly archives) and on OKX (public funding-rate-history), 2026-09-01..10-31, per coin in % a year.
2. E1's selection rule (k 5, keep rank 10, 72 h score >= 0.03%) run on each venue's own funding: gross funding a year
   on notional, before fees, slippage and price P&L. It shows whether the carry's raw fuel differs by venue.
3. Every Binance USDT-M perpetual in October 2026: how many averaged >= 30% and >= 90% a year (the money bar needs
   about 90% on notional at 1.5 capital per notional), with their median daily turnover.

    --run screens 2026-11-25-map-review/binance_funding.py
"""
from __future__ import annotations

import csv
import io
import json
import re
import statistics
import urllib.error
import urllib.request
import zipfile
from collections import defaultdict
from concurrent.futures import ThreadPoolExecutor
from datetime import datetime, timezone

from lab import common as c

HERE = c.ROOT / "screens" / "2026-11-25-map-review"
BV = "https://data.binance.vision/data/futures/um/monthly"
S3 = "https://s3-ap-northeast-1.amazonaws.com/data.binance.vision"
OKX = "https://www.okx.com/api/v5"
A = int(datetime(2026, 9, 1, tzinfo=timezone.utc).timestamp() * 1000)
B = int(datetime(2026, 11, 1, tzinfo=timezone.utc).timestamp() * 1000)
DAY = 86_400_000
YEAR_DAYS = 365.0
P = {"k": 5, "keep_rank": 10, "lookback_h": 72, "min_score": 0.0003}   # E1's params.json


def zip_rows(url: str) -> list[list[str]] | None:
    try:
        raw = c._send(urllib.request.Request(url, headers=c.HEADERS))
    except urllib.error.HTTPError as e:
        if e.code in (403, 404):
            return None
        raise
    z = zipfile.ZipFile(io.BytesIO(raw))
    rows = list(csv.reader(io.StringIO(z.read(z.namelist()[0]).decode())))
    return [r for r in rows if r and r[0][:1].isdigit()]          # drop the header line if there is one


def binance_funding(sym: str, months=("2026-09", "2026-10")) -> list[tuple[int, float]] | None:
    out = []
    for mo in months:
        rows = zip_rows(f"{BV}/fundingRate/{sym}/{sym}-fundingRate-{mo}.zip")
        if rows is None:
            return None
        out += [(int(r[0]), float(r[2])) for r in rows]           # calc_time, funding_interval_hours, last_funding_rate
    return sorted(out)


def okx_funding(coin: str) -> list[tuple[int, float]] | None:
    out, after = [], None
    try:
        while True:
            q = {"instId": f"{coin}-USDT-SWAP", "limit": 100, **({"after": after} if after else {})}
            rows = c.get(f"{OKX}/public/funding-rate-history", **q)["data"]
            for r in rows:
                rate = r.get("realizedRate") or r.get("fundingRate")
                out.append((int(r["fundingTime"]), float(rate)))
            if not rows:
                break
            after = min(int(r["fundingTime"]) for r in rows)
            if after <= A or len(rows) < 100:
                break
    except urllib.error.HTTPError:
        return None
    return sorted(x for x in out if A - 4 * DAY <= x[0] < B)


def apr(ev: list[tuple[int, float]]) -> float:
    s = sum(r for t, r in ev if A <= t < B)
    return s * YEAR_DAYS / ((B - A) / DAY) * 100


def rule_gross(fund: dict[str, list[tuple[int, float]]]) -> dict:
    """E1's selection on one venue's funding: gross funding on notional, % a year; slots without a coin earn 0."""
    held: list[str] = []
    total, slot_days = 0.0, 0
    for d in range(A, B, DAY):
        sc = {k: sum(r for t, r in v if d - P["lookback_h"] * 3_600_000 <= t < d) for k, v in fund.items()}
        rank = sorted(sc, key=lambda k: -sc[k])
        held = [k for k in held if k in rank[:P["keep_rank"]] and sc[k] > 0]
        for k in rank:
            if len(held) >= P["k"]:
                break
            if k not in held and sc[k] >= P["min_score"]:
                held.append(k)
        total += sum(sum(r for t, r in fund[k] if d < t <= d + DAY) for k in held)
        slot_days += P["k"]
    return {"gross_pct_a_year_on_notional": round(total / slot_days * YEAR_DAYS * 100, 2),
            "days": (B - A) // DAY}


def s3_symbols() -> list[str]:
    out, marker = [], ""
    while True:
        q = {"delimiter": "/", "prefix": "data/futures/um/monthly/fundingRate/", **({"marker": marker} if marker else {})}
        xml = c.get_text(S3, **q)
        got = re.findall(r"<Prefix>data/futures/um/monthly/fundingRate/([A-Z0-9_]+)/</Prefix>", xml)
        out += got
        if "<IsTruncated>true</IsTruncated>" not in xml or not got:
            return sorted(set(out))
        marker = f"data/futures/um/monthly/fundingRate/{got[-1]}/"


def main() -> None:
    coins = c.read_json(c.ROOT / "experiments" / "E1-funding-carry" / "universe.json")["coins"]
    res = {"window": "2026-09-01..2026-10-31", "e1_coins": {}}
    bin_f, okx_f = {}, {}

    def both(coin):
        sym = next((s for s in (f"{coin}USDT", f"1000{coin}USDT") if binance_funding(s, ("2026-10",)) is not None), None)
        return coin, sym, (binance_funding(sym) if sym else None), okx_funding(coin)

    with ThreadPoolExecutor(4) as ex:
        for coin, sym, bf, of in ex.map(both, coins):
            row = {"binance_symbol": sym}
            if bf:
                bin_f[coin] = bf
                row["binance_pct_a_year"] = round(apr(bf), 2)
            if of:
                okx_f[coin] = of
                row["okx_pct_a_year"] = round(apr(of), 2)
            res["e1_coins"][coin] = row
    shared = sorted(set(bin_f) & set(okx_f))
    diffs = [res["e1_coins"][k]["binance_pct_a_year"] - res["e1_coins"][k]["okx_pct_a_year"] for k in shared]
    res["shared_coins"] = len(shared)
    res["mean_binance_pct_a_year"] = round(statistics.mean(apr(bin_f[k]) for k in shared), 2) if shared else None
    res["mean_okx_pct_a_year"] = round(statistics.mean(apr(okx_f[k]) for k in shared), 2) if shared else None
    res["mean_diff_binance_minus_okx"] = round(statistics.mean(diffs), 2) if diffs else None
    res["e1_rule_on_binance"] = rule_gross({k: bin_f[k] for k in shared}) if shared else None
    res["e1_rule_on_okx"] = rule_gross({k: okx_f[k] for k in shared}) if shared else None

    # 3. every Binance USDT-M perpetual, October 2026
    try:
        syms = [s for s in s3_symbols() if s.endswith("USDT")]
    except Exception as ex:  # noqa: BLE001
        syms, res["scan_error"] = [], repr(ex)[:200]
    oct_a = int(datetime(2026, 10, 1, tzinfo=timezone.utc).timestamp() * 1000)

    def oct_apr(sym):
        try:
            f = binance_funding(sym, ("2026-10",))
        except Exception:  # noqa: BLE001
            return sym, None
        if not f:
            return sym, None
        return sym, sum(r for _, r in f) * YEAR_DAYS / ((B - oct_a) / DAY) * 100

    with ThreadPoolExecutor(6) as ex:
        scan = {s: v for s, v in ex.map(oct_apr, syms) if v is not None}
    hi = {s: v for s, v in scan.items() if v >= 30}

    def turnover(sym):
        rows = zip_rows(f"{BV}/klines/{sym}/1d/{sym}-1d-2026-10.zip")
        return sym, (statistics.median(float(r[7]) for r in rows) if rows else None)   # quote volume, USDT

    with ThreadPoolExecutor(4) as ex:
        tv = dict(ex.map(turnover, sorted(hi)))
    vals = sorted(scan.values())
    res["scan_october"] = {
        "symbols_listed": len(syms), "with_october_funding": len(scan),
        "median_pct_a_year": round(statistics.median(vals), 2) if vals else None,
        "share_at_baseline_10_95": round(sum(1 for v in vals if 10.0 <= v <= 11.5) / len(vals), 3) if vals else None,
        "n_ge_30": len(hi), "n_ge_90": sum(1 for v in hi.values() if v >= 90),
        "ge_30": {s: {"pct_a_year": round(v, 1), "median_daily_turnover_musd":
                      round(tv[s] / 1e6, 1) if tv.get(s) else None} for s, v in sorted(hi.items(), key=lambda x: -x[1])},
    }
    (HERE / "binance_funding.json").write_text(json.dumps(res, indent=1))
    print(json.dumps({k: v for k, v in res.items() if k != "e1_coins"}, indent=1))
    print(json.dumps(res["e1_coins"]))


if __name__ == "__main__":
    main()
