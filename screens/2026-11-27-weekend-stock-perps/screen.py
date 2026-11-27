"""Screen 2026-11-27 (family N): fading weekend moves of Binance stock perpetuals. Rules: PROTOCOL.md in this folder.

Phases (each appends PROTOCOL.md's sha256 to protocol-hashes.jsonl first; each is resumable):
    --run screens 2026-11-27-weekend-stock-perps/screen.py list      # universe.json, weekend calendar
    --run screens 2026-11-27-weekend-stock-perps/screen.py klines    # 1h klines -> logs/ (bulky), resumable
    --run screens 2026-11-27-weekend-stock-perps/screen.py books     # eligibility and books from pre-decision data
    --run screens 2026-11-27-weekend-stock-perps/screen.py funding   # funding for the traded names
    --run screens 2026-11-27-weekend-stock-perps/screen.py sim       # P&L, statistics, gates -> results.json
"""
from __future__ import annotations

import csv
import gzip
import hashlib
import io
import json
import math
import random
import statistics
import sys
import time
import urllib.error
import urllib.request
import zipfile
from concurrent.futures import ThreadPoolExecutor
from datetime import date, datetime, timedelta, timezone

from lab import common as c

HERE = c.ROOT / "screens" / "2026-11-27-weekend-stock-perps"
LOGS = c.ROOT / "logs" / "screen-2026-11-27-weekend-stock-perps"
SNAP = c.ROOT / "screens" / "2026-11-22-news-shorts" / "notes" / "binance_equity_perps_20261122.json"
BV = "https://data.binance.vision/data/futures/um"
H = 3_600_000

UNIVERSE = """TSLA INTC AMZN PLTR META NVDA GOOGL AAPL TSM MU SNDK MSFT AVGO BABA AMD QCOM USAR LITE ORCL DIS UBER CSCO HD MRVL
CRWV WMT JPM V BRKB FLNC RKLB NBIS WDC ARM BE COHR LLY NVO NOK ASTS DELL IBM NOW CRM ONDS BX HPE AMAT CRWD CRDO AAOI AXTI
NFLX COST HIMS EBAY ZM DKNG RIVN GME ADBE GLW ASML LRCX KLAC ALAB SMCI CIEN SONY CAT TXN FLEX TER TTWO GEV VRT SNOW APP
SOFI PANW PENG PYPL GS KO RDDT NET VST SHOP MRNA TEM MRK IONQ PDD DDOG TEAM MDB ZS GTLB GPRO PATH AMC ANET APLD OKLO
TWST CVNA RUM XOM CRML ACN MP UNH NKE VKTX MCD AKAM SNPS RDW CEG BAC IBKR MDT EQT STM ABBV SMR OXY AMGN PFE MELI NU
FRHC CCJ ETN JNJ NIO""".split()
EXCLUDED = {
    "etf": """EWY EWJ QQQ SPY SOXL EWT IWM URNM XLE EWZ UVXY KORU TQQQ SQQQ KSTR XBI MUU SOXS TZA TMF TBT BITO SMH GDX NVDL
TSLL BWET MSTU EIDO EWZS SOXX IGV ARTY IBIT AMDL SNXX""".split(),
    "crypto": "HOOD MSTR CRCL COIN IREN BMNR STRC BNC FWDI MARA HUT DJT ZCSH".split(),
    "pre_ipo": "OPENAI MOONSHOT OURA SPCX SPCXUSD1".split(),
    "non_us": ["SKHY"],
    "unidentified": """PAYP DRAM CBRS QNTX BBX STXX MVLL BSP BOT WEN INTW SHAZ LYTE SKUU SKDD RAM CYPH AGPU SECZ USDEX PREDICT
ANT""".split(),
}
HOLIDAYS = {date(2026, 5, 25), date(2026, 6, 19), date(2026, 7, 3), date(2026, 9, 7), date(2026, 11, 26)}
DST_END = datetime(2026, 11, 1, 6, tzinfo=timezone.utc)
FIRST_SUNDAY, LAST_SUNDAY = date(2026, 4, 19), date(2026, 11, 22)
MONTHS = ["2026-04", "2026-05", "2026-06", "2026-07", "2026-08", "2026-09", "2026-10"]
NOV_DAYS = [date(2026, 11, d) for d in range(1, 25)]
P = {"min_names": 20, "quintile": 5, "min_k": 4, "bank": 1000.0, "gross": 3.0, "min_listed_days": 28,
     "sigma_days": 20, "sigma_min": 15, "min_quote_vol": 1_000_000.0, "cost_primary": 0.0010, "cost_stress": 0.0020,
     "split_lo": 0.55, "split_hi": 1.8, "placebo_draws": 200, "seed": 20261127, "screen_bar": 2.43,
     "power_sharpe": 1.16}


# ---------------------------------------------------------------- helpers

def log_hash(phase: str) -> None:
    sha = hashlib.sha256((HERE / "PROTOCOL.md").read_bytes()).hexdigest()
    c.append_jsonl(HERE / "protocol-hashes.jsonl", {"phase": phase, "at": c.iso(c.now()), "sha256": sha})
    print("protocol sha256", sha)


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
    rows = csv.reader(io.StringIO(z.read(z.namelist()[0]).decode()))
    return [r for r in rows if r and r[0][:1].isdigit()]


def gz_write(path, obj) -> None:
    path.parent.mkdir(parents=True, exist_ok=True)
    tmp = path.with_suffix(".tmp")
    tmp.write_bytes(gzip.compress(json.dumps(obj, separators=(",", ":")).encode()))
    tmp.replace(path)


def gz_read(path):
    return json.loads(gzip.decompress(path.read_bytes()))


def ms(d: datetime) -> int:
    return int(d.timestamp() * 1000)


def et_offset(at: datetime) -> int:
    """Hours to add to Eastern local time to get UTC, for the 2026 window (EDT until 11-01 06:00 UTC)."""
    return 4 if at < DST_END else 5


def et_to_utc(day: date, hour: int) -> datetime:
    naive = datetime(day.year, day.month, day.day, hour, tzinfo=timezone.utc)
    off = 4 if naive + timedelta(hours=4) < DST_END else 5
    return naive + timedelta(hours=off)


def trading_day(d: date) -> bool:
    return d.weekday() < 5 and d not in HOLIDAYS


def weekends() -> list[dict]:
    out, d = [], FIRST_SUNDAY
    while d <= LAST_SUNDAY:
        last = d - timedelta(days=1)
        while not trading_day(last):
            last -= timedelta(days=1)
        nxt = d + timedelta(days=1)
        while not trading_day(nxt):
            nxt += timedelta(days=1)
        ref = et_to_utc(last, 19)                                   # 19:00-20:00 ET on the last session
        sig = datetime(d.year, d.month, d.day, 19, tzinfo=timezone.utc)
        exe = sig + timedelta(hours=1)
        ext = et_to_utc(nxt, 10)                                    # 10:00-11:00 ET on the next session
        out.append({"sunday": d.isoformat(), "last": last.isoformat(), "next": nxt.isoformat(),
                    "ref": ms(ref), "sig": ms(sig), "exe": ms(exe), "exit": ms(ext)})
        d += timedelta(days=7)
    return out


# ---------------------------------------------------------------- phase: list

def phase_list() -> None:
    log_hash("list")
    snap = json.loads(SNAP.read_text())
    syms = {u["sym"][:-4] if u["sym"].endswith("USDT") else u["sym"]: u for u in snap}
    syms = {k: v for k, v in syms.items()}
    allowed = set(UNIVERSE) | {s for v in EXCLUDED.values() for s in v}
    names_in_snap = {u["sym"].removesuffix("USDT") if u["sym"].endswith("USDT") else u["sym"] for u in snap}
    missing = sorted(names_in_snap - allowed)
    extra = sorted(allowed - names_in_snap)
    dup = sorted(s for s in UNIVERSE if UNIVERSE.count(s) > 1)
    overlap = sorted(set(UNIVERSE) & {s for v in EXCLUDED.values() for s in v})
    print("snapshot", len(snap), "universe", len(UNIVERSE), "excluded", sum(len(v) for v in EXCLUDED.values()))
    print("in snapshot but unclassified:", missing, "| classified but absent:", extra, "| dup:", dup,
          "| overlap:", overlap)
    uni = []
    for s in UNIVERSE:
        u = next(x for x in snap if x["sym"] == f"{s}USDT")
        uni.append({"sym": u["sym"], "onboard": u["onboard"], "type": u["type"], "ct": u["ct"]})
    c.write_json(HERE / "universe.json", {"params": P, "universe": uni, "excluded": EXCLUDED,
                                          "weekends": weekends()})
    print("weekends", len(weekends()), weekends()[0], weekends()[-1])


# ---------------------------------------------------------------- phase: klines

def fetch_klines(sym: str, onboard: str) -> str:
    out = LOGS / "klines" / f"{sym}.json.gz"
    if out.exists():
        return "cached"
    rows, missing = {}, []
    ob = date.fromisoformat(onboard)
    for mo in MONTHS:
        y, m = map(int, mo.split("-"))
        if date(y, m, 1) + timedelta(days=31) < ob:
            continue
        r = zip_rows(f"{BV}/monthly/klines/{sym}/1h/{sym}-1h-{mo}.zip")
        if r is None:
            if date(y, m, 28) >= ob:
                missing.append(mo)
            continue
        for x in r:
            rows[int(x[0])] = (float(x[4]), float(x[5]), float(x[7]))
    for d in NOV_DAYS:
        if d < ob:
            continue
        r = zip_rows(f"{BV}/daily/klines/{sym}/1h/{sym}-1h-{d.isoformat()}.zip")
        if r is None:
            missing.append(d.isoformat())
            continue
        for x in r:
            rows[int(x[0])] = (float(x[4]), float(x[5]), float(x[7]))
    ts = sorted(rows)
    gz_write(out, {"t": ts, "c": [rows[t][0] for t in ts], "v": [rows[t][1] for t in ts],
                   "q": [rows[t][2] for t in ts], "missing": missing})
    return f"{len(ts)} h, missing {missing}"


def phase_klines() -> None:
    log_hash("klines")
    uni = c.read_json(HERE / "universe.json")["universe"] + [
        {"sym": "SPYUSDT", "onboard": "2026-04-06"}]               # information only (beta)
    t0 = time.monotonic()
    todo = [u for u in uni if not (LOGS / "klines" / f"{u['sym']}.json.gz").exists()]
    print("to fetch", len(todo), "of", len(uni))

    def one(u):
        if time.monotonic() - t0 > 17 * 60:                         # stay inside the 20-minute run limit
            return u["sym"], "deferred"
        try:
            return u["sym"], fetch_klines(u["sym"], u["onboard"])
        except Exception as e:                                       # noqa: BLE001  (logged, retried on rerun)
            return u["sym"], f"ERROR {e!r}"[:200]

    with ThreadPoolExecutor(8) as ex:
        for sym, msg in ex.map(one, todo):
            if msg != "deferred":
                print(sym, msg, flush=True)
    left = [u["sym"] for u in uni if not (LOGS / "klines" / f"{u['sym']}.json.gz").exists()]
    print("left", len(left), left[:20])


# ---------------------------------------------------------------- phase: books

def load_series(sym: str) -> dict | None:
    p = LOGS / "klines" / f"{sym}.json.gz"
    if not p.exists():
        return None
    s = gz_read(p)
    return {t: (cl, v, q) for t, cl, v, q in zip(s["t"], s["c"], s["v"], s["q"])}


def vwap(bar) -> float:
    cl, v, q = bar
    return q / v if v > 0 else cl


def phase_books() -> None:
    log_hash("books")
    U = c.read_json(HERE / "universe.json")
    uni, wks = U["universe"], U["weekends"]
    series = {u["sym"]: load_series(u["sym"]) for u in uni}
    absent = [s for s, v in series.items() if v is None]
    if absent:
        raise SystemExit(f"klines missing for {absent}")
    books, panel = [], []
    started = False
    for w in wks:
        last = date.fromisoformat(w["last"])
        tdays = []
        d = last - timedelta(days=1)
        while len(tdays) < P["sigma_days"] + 1:
            if trading_day(d):
                tdays.append(d)
            d -= timedelta(days=1)
        tdays.reverse()
        elig, why = [], {"listed": 0, "sigma": 0, "hours": 0, "volume": 0}
        for u in uni:
            s = series[u["sym"]]
            if date.fromisoformat(u["onboard"]) > last - timedelta(days=P["min_listed_days"]):
                why["listed"] += 1
                continue
            closes = [s.get(ms(datetime(x.year, x.month, x.day, 19, tzinfo=timezone.utc))) for x in tdays]
            rets = [math.log(b[0] / a[0]) for a, b in zip(closes, closes[1:]) if a and b and a[0] > 0 and b[0] > 0]
            if len(rets) < P["sigma_min"]:
                why["sigma"] += 1
                continue
            bars = [s.get(w[k]) for k in ("ref", "sig", "exe", "exit")]
            if any(b is None for b in bars):
                why["hours"] += 1
                continue
            qv = sum(s[t][2] for t in range(w["ref"], w["sig"] + H, H) if t in s)
            if qv < P["min_quote_vol"]:
                why["volume"] += 1
                continue
            sigma = statistics.stdev(rets)
            m = math.log(vwap(bars[1]) / vwap(bars[0]))
            elig.append({"sym": u["sym"], "m": m, "sigma": sigma, "qv": qv})
        n = len(elig)
        rec = {"sunday": w["sunday"], "eligible": n, "dropped": why, "long": [], "short": []}
        if n >= P["min_names"] and sigma_ok(elig):
            med = statistics.median(e["m"] for e in elig)
            for e in elig:
                e["z"] = (e["m"] - med) / e["sigma"]
                e["zraw"] = e["m"] - med
            k = max(P["min_k"], n // P["quintile"])
            order = sorted(elig, key=lambda e: (e["z"], e["sym"]))
            rec["long"] = [e["sym"] for e in order[:k]]
            rec["short"] = [e["sym"] for e in order[-k:]]
            order_raw = sorted(elig, key=lambda e: (e["zraw"], e["sym"]))
            rec["long_raw"] = [e["sym"] for e in order_raw[:k]]
            rec["short_raw"] = [e["sym"] for e in order_raw[-k:]]
            rec["k"] = k
            started = True
        rec["counted"] = started
        rec["names"] = [{k2: (round(v, 8) if isinstance(v, float) else v) for k2, v in e.items()} for e in elig]
        books.append(rec)
        print(w["sunday"], "eligible", n, "dropped", why, "k", rec.get("k"), "counted", started, flush=True)
    c.write_json(HERE / "books.json", books)
    print("books written:", sum(1 for b in books if b["long"]), "weekends with a book")


def sigma_ok(elig) -> bool:
    return all(e["sigma"] > 0 for e in elig)


# ---------------------------------------------------------------- phase: funding

def fetch_funding(sym: str, months: list[str], days: list[str]) -> str:
    out = LOGS / "funding" / f"{sym}.json.gz"
    if out.exists():
        return "cached"
    rates, prem, missing = {}, {}, []
    for mo in months:
        r = zip_rows(f"{BV}/monthly/fundingRate/{sym}/{sym}-fundingRate-{mo}.zip")
        if r is None:
            missing.append(mo)
            continue
        for x in r:
            rates[int(x[0])] = float(x[2])
    for d in days:
        r = zip_rows(f"{BV}/daily/premiumIndexKlines/{sym}/1h/{sym}-1h-{d}.zip")
        if r is None:
            missing.append(d)
            continue
        for x in r:
            prem[int(x[0])] = float(x[4])
    gz_write(out, {"rates": sorted(rates.items()), "prem": sorted(prem.items()), "missing": missing})
    return f"{len(rates)} rates, {len(prem)} premium hours, missing {missing}"


def phase_funding() -> None:
    log_hash("funding")
    books = c.read_json(HERE / "books.json")
    need: dict[str, set] = {}
    for b in books:
        if not b["long"]:
            continue
        d = date.fromisoformat(b["sunday"])
        for sym in set(b["long"]) | set(b["short"]) | set(b.get("long_raw", [])) | set(b.get("short_raw", [])):
            need.setdefault(sym, set()).add(d)
    jobs = []
    for sym, ds in sorted(need.items()):
        months = sorted({f"{x:%Y-%m}" for x in ds if x < date(2026, 11, 1)} |
                        {f"{x + timedelta(days=2):%Y-%m}" for x in ds if x + timedelta(days=2) < date(2026, 11, 1)})
        days = sorted({y.isoformat() for x in ds if x >= date(2026, 11, 1) for y in (x, x + timedelta(days=1))})
        jobs.append((sym, months, days))
    print("symbols", len(jobs))
    t0 = time.monotonic()

    def one(j):
        if time.monotonic() - t0 > 17 * 60:
            return j[0], "deferred"
        try:
            return j[0], fetch_funding(*j)
        except Exception as e:                                       # noqa: BLE001
            return j[0], f"ERROR {e!r}"[:200]

    with ThreadPoolExecutor(8) as ex:
        for sym, msg in ex.map(one, jobs):
            if msg not in ("deferred", "cached"):
                print(sym, msg, flush=True)
    left = [j[0] for j in jobs if not (LOGS / "funding" / f"{j[0]}.json.gz").exists()]
    print("left", len(left), left[:20])


# ---------------------------------------------------------------- phase: sim

def settlements(exe: int, ext: int) -> list[int]:
    """Funding times after the execution hour starts and before the exit hour ends (every 8 h from 00 UTC)."""
    first = (exe // (8 * H) + 1) * 8 * H
    return list(range(first, ext + H, 8 * H))


def funding_rate(f: dict, t: int) -> tuple[float, str]:
    if t in f["rates"]:
        return f["rates"][t], "archive"
    hrs = [f["prem"].get(t - (8 - i) * H) for i in range(8)]       # hours opening t-8h .. t-1h
    if any(x is None for x in hrs):
        return 0.0, "missing"
    pbar = sum((i + 1) * x for i, x in enumerate(hrs)) / sum(range(1, 9))
    fr = pbar + max(-0.0005, min(0.0005, -pbar))
    return max(-0.02, min(0.02, fr)), "estimated"


def tstat(xs: list[float]) -> tuple[float, float, float | None]:
    n = len(xs)
    m = sum(xs) / n
    sd = statistics.stdev(xs) if n > 1 else 0.0
    return m, sd, (m / (sd / math.sqrt(n)) if sd > 0 else None)


def phase_sim() -> None:
    log_hash("sim")
    books = c.read_json(HERE / "books.json")
    U = c.read_json(HERE / "universe.json")
    wk = {w["sunday"]: w for w in U["weekends"]}
    series = {}
    fund = {}

    def ser(sym):
        if sym not in series:
            series[sym] = load_series(sym)
        return series[sym]

    def fnd(sym):
        if sym not in fund:
            p = LOGS / "funding" / f"{sym}.json.gz"
            g = gz_read(p) if p.exists() else {"rates": [], "prem": []}
            # settlement times rounded to the hour (archive calc_time can carry a few milliseconds)
            fund[sym] = {"rates": {round(int(t) / H) * H: r for t, r in g["rates"]},
                         "prem": {int(t): r for t, r in g["prem"]}}
        return fund[sym]

    fsrc = {"archive": 0, "estimated": 0, "missing": 0}
    splits = []

    def leg_pnl(w, sym, side, notional, cost, count=False):
        s = ser(sym)
        e, x = vwap(s[w["exe"]]), vwap(s[w["exit"]])
        ratio = x / e
        if not (P["split_lo"] <= ratio <= P["split_hi"]):
            return None
        fsum = 0.0
        f = fnd(sym)
        nov = ms(datetime(2026, 11, 1, tzinfo=timezone.utc))
        # every archived settlement inside the holding window (intervals can be shorter than 8 h), plus the 8 h grid
        times = sorted(set(settlements(w["exe"], w["exit"])) |
                       {t for t in f["rates"] if w["exe"] <= t < w["exit"] + H})
        for t in times:
            if t < nov:
                r, src = (f["rates"][t], "archive") if t in f["rates"] else (0.0, "missing")
            else:
                r, src = funding_rate(f, t)
            fsum += r
            if count:
                fsrc[src] += 1
        price = side * (ratio - 1)
        return {"price": notional * price, "cost": notional * 2 * cost, "funding": -notional * side * fsum,
                "pnl": notional * (price - 2 * cost - side * fsum)}

    def run(cost, key_long="long", key_short="short", record=False):
        out = []
        for b in books:
            if not b["counted"]:
                continue
            w = wk[b["sunday"]]
            if not b.get(key_long):
                out.append({"sunday": b["sunday"], "pnl": 0.0, "legs": [], "gross_usd": 0.0})
                continue
            k = len(b[key_long])
            notional = P["bank"] * P["gross"] / 2 / k
            legs = []
            for side, syms in ((1, b[key_long]), (-1, b[key_short])):
                for sym in syms:
                    r = leg_pnl(w, sym, side, notional, cost, count=record)
                    if r is None:
                        if record:
                            splits.append({"sunday": b["sunday"], "sym": sym})
                        continue
                    legs.append({"sym": sym, "side": side, **r})
            out.append({"sunday": b["sunday"], "pnl": sum(x["pnl"] for x in legs), "legs": legs,
                        "gross_usd": notional * len(legs)})
        return out

    prim = run(P["cost_primary"], record=True)
    stress = run(P["cost_stress"])
    rawbook = run(P["cost_primary"], "long_raw", "short_raw")
    per_month = 365.25 / 12 / 7

    def summary(rows):
        xs = [r["pnl"] for r in rows]
        m, sd, t = tstat(xs)
        gross = sum(r["gross_usd"] for r in rows)
        legs = [x for r in rows for x in r["legs"]]
        return {"weekends": len(rows), "with_book": sum(1 for r in rows if r["legs"]), "positions": len(legs),
                "mean_usd": m, "sd_usd": sd, "t": t, "sharpe_weekend": (m / sd if sd > 0 else None),
                "net_per_gross_dollar": (sum(xs) / gross if gross else None),
                "monthly_pct": m * per_month / P["bank"],
                "total_usd": sum(xs), "price_usd": sum(x["price"] for x in legs),
                "cost_usd": sum(x["cost"] for x in legs), "funding_usd": sum(x["funding"] for x in legs),
                "long_leg_usd": sum(x["pnl"] for x in legs if x["side"] == 1),
                "short_leg_usd": sum(x["pnl"] for x in legs if x["side"] == -1)}

    res = {"params": P, "primary": summary(prim), "stress": summary(stress), "unscaled_info": summary(rawbook)}
    xs = [r["pnl"] for r in prim]
    best_w = max(range(len(xs)), key=lambda i: xs[i])
    wo = xs[:best_w] + xs[best_w + 1:]
    res["primary"]["best_weekend"] = prim[best_w]["sunday"]
    res["primary"]["monthly_wo_best_weekend_pct"] = (sum(wo) / len(wo)) * per_month / P["bank"]
    by_name: dict[str, float] = {}
    for r in prim:
        for x in r["legs"]:
            by_name[x["sym"]] = by_name.get(x["sym"], 0.0) + x["pnl"]
    best_name = max(by_name, key=by_name.get)
    res["primary"]["best_name"] = best_name
    res["primary"]["best_name_usd"] = by_name[best_name]
    xs_wo_name = [r["pnl"] - sum(x["pnl"] for x in r["legs"] if x["sym"] == best_name) for r in prim]
    res["primary"]["monthly_wo_best_name_pct"] = (sum(xs_wo_name) / len(xs_wo_name)) * per_month / P["bank"]
    half = len(prim) // 2
    res["primary"]["halves_monthly_pct"] = [tstat([r["pnl"] for r in prim[:half]])[0] * per_month / P["bank"],
                                            tstat([r["pnl"] for r in prim[half:]])[0] * per_month / P["bank"]]
    res["primary"]["by_weekend"] = [{"sunday": r["sunday"], "pnl": round(r["pnl"], 2), "n": len(r["legs"])}
                                    for r in prim]
    res["funding_sources"] = fsrc
    res["splits_dropped"] = splits

    # information: pooled slope of the exit-vs-execution move on the demeaned weekend move, clustered by weekend
    num, den, clus = 0.0, 0.0, {}
    obs = []
    for b in books:
        if not b["counted"] or not b["long"]:
            continue
        w = wk[b["sunday"]]
        pts = []
        for e in b["names"]:
            s = ser(e["sym"])
            ratio = vwap(s[w["exit"]]) / vwap(s[w["exe"]])
            if not (P["split_lo"] <= ratio <= P["split_hi"]):
                continue
            pts.append((e["m"], math.log(ratio)))
        mx = sum(p[0] for p in pts) / len(pts)
        my = sum(p[1] for p in pts) / len(pts)
        pts = [(x - mx, y - my) for x, y in pts]
        obs.append((b["sunday"], pts))
        for x, y in pts:
            num += x * y
            den += x * x
    slope = num / den
    se2 = 0.0
    for _, pts in obs:
        g = sum(x * (y - slope * x) for x, y in pts)
        se2 += g * g
    res["slope_info"] = {"slope": slope, "t_clustered": slope / (math.sqrt(se2) / den) if se2 > 0 else None,
                         "points": sum(len(p) for _, p in obs), "weekends": len(obs)}

    # information: placebo (random books) and beta to SPYUSDT
    rng = random.Random(P["seed"])
    plac = []
    for b in books:
        if not b["counted"] or not b["long"]:
            continue
        w = wk[b["sunday"]]
        k = len(b["long"])
        notional = P["bank"] * P["gross"] / 2 / k
        syms = [e["sym"] for e in b["names"]]
        rets = {}
        for sym in syms:
            s = ser(sym)
            ratio = vwap(s[w["exit"]]) / vwap(s[w["exe"]])
            if P["split_lo"] <= ratio <= P["split_hi"]:
                rets[sym] = ratio - 1
        pool = sorted(rets)
        draws = []
        for _ in range(P["placebo_draws"]):
            pick = rng.sample(pool, 2 * k) if len(pool) >= 2 * k else pool
            lo, sh = pick[:k], pick[k:]
            draws.append(notional * (sum(rets[x] for x in lo) - sum(rets[x] for x in sh)) -
                         notional * len(pick) * 2 * P["cost_primary"])
        plac.append(sum(draws) / len(draws))
    res["placebo_info"] = {"mean_usd": sum(plac) / len(plac), "monthly_pct": sum(plac) / len(plac) * per_month /
                           P["bank"]}
    spy = load_series("SPYUSDT")
    pairs = []
    for r in prim:
        w = wk[r["sunday"]]
        if spy and w["exe"] in spy and w["exit"] in spy and r["legs"]:
            pairs.append((vwap(spy[w["exit"]]) / vwap(spy[w["exe"]]) - 1, r["pnl"] / P["bank"]))
    if len(pairs) > 2:
        mx = sum(p[0] for p in pairs) / len(pairs)
        my = sum(p[1] for p in pairs) / len(pairs)
        cov = sum((x - mx) * (y - my) for x, y in pairs)
        var = sum((x - mx) ** 2 for x, _ in pairs)
        sy = math.sqrt(sum((y - my) ** 2 for _, y in pairs))
        res["spy_info"] = {"beta_bank": cov / var if var else None,
                           "corr": cov / math.sqrt(var) / sy if var and sy else None, "weekends": len(pairs)}

    pr, st = res["primary"], res["stress"]
    gates = {
        "1_luck": bool(pr["net_per_gross_dollar"] and pr["net_per_gross_dollar"] > 0 and pr["t"] is not None
                       and pr["t"] >= P["screen_bar"]),
        "2_stress": st["mean_usd"] > 0,
        "3_money": pr["monthly_pct"] >= 0.05 and pr["monthly_wo_best_weekend_pct"] >= 0.025
        and pr["monthly_wo_best_name_pct"] >= 0.025,
        "4_not_exposure": bool(pr["net_per_gross_dollar"] and pr["net_per_gross_dollar"] > 0 and pr["t"] is not None
                               and pr["t"] >= P["screen_bar"]),
    }
    wb = sum(1 for b in books if b["counted"] and b["long"])
    n_uni = len(U["universe"])
    tested = sum(n_uni - b["dropped"]["listed"] for b in books if b["counted"])
    lacking = sum(b["dropped"]["hours"] for b in books if b["counted"])
    res["hours_lacking_share"] = lacking / tested if tested else None
    void = wb < 20 or (tested and lacking / tested > 0.10)
    res["gates"] = gates
    res["weekends_with_book"] = wb
    res["verdict"] = "VOID" if void else ("PASS-SCREEN" if all(gates.values()) else "FAIL")
    res["registration_power"] = {"sharpe_weekend": pr["sharpe_weekend"], "needed": P["power_sharpe"],
                                 "meets": bool(pr["sharpe_weekend"] and pr["sharpe_weekend"] >= P["power_sharpe"])}
    c.write_json(HERE / "results.json", res)
    show = {k: v for k, v in res.items() if k != "primary"}
    print(json.dumps({"primary": {k: v for k, v in pr.items() if k != "by_weekend"}}, indent=1, default=str))
    print(json.dumps(show, indent=1, default=str)[:6000])
    print("by weekend", pr["by_weekend"])


if __name__ == "__main__":
    {"list": phase_list, "klines": phase_klines, "books": phase_books, "funding": phase_funding,
     "sim": phase_sim}[sys.argv[1]]()
