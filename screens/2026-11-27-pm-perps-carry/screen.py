"""Screen 2026-11-27: Polymarket Perps (PM) against Binance (BN). Rules: PROTOCOL.md in this folder.

Phases (each appends PROTOCOL.md's sha256 to protocol-hashes.jsonl first; downloads are resumable):
    --run screens 2026-11-27-pm-perps-carry/screen.py list
    --run screens 2026-11-27-pm-perps-carry/screen.py pm
    --run screens 2026-11-27-pm-perps-carry/screen.py bn
    --run screens 2026-11-27-pm-perps-carry/screen.py sim
"""
from __future__ import annotations

import bisect
import csv
import gzip
import hashlib
import io
import json
import math
import re
import statistics
import sys
import time
import urllib.error
import urllib.request
import zipfile
from concurrent.futures import ThreadPoolExecutor
from datetime import date, datetime, timedelta, timezone

from lab import common as c

HERE = c.ROOT / "screens" / "2026-11-27-pm-perps-carry"
LOGS = c.ROOT / "logs" / "screen-2026-11-27-pm-perps-carry"
PM = "https://api.perpetuals.polymarket.com/v1/info"
BV = "https://data.binance.vision/data/futures/um"
S3 = "https://s3-ap-northeast-1.amazonaws.com/data.binance.vision"
H, DAYMS = 3_600_000, 86_400_000
# No published limit for the public info routes (docs.polymarket.com/perps/market-data, read 2026-11-27): 4/s.
c.set_rate("api.perpetuals.polymarket.com", 4.0)

MAP = {"KPEPE": "1000PEPEUSDT", "KSHIB": "1000SHIBUSDT", "GOLD": "XAUUSDT", "SILVER": "XAGUSDT"}
EXCLUDE = {"SP500", "NAS100", "ANT", "H100", "WTIOIL", "BRENTOIL"}
P = {"bank": 1000.0, "leg": 400.0, "k": 5, "enter": 0.25, "exit": 0.10, "lookback_d": 7, "pm_hours_min": 0.90,
     "fee": 0.0005, "slip": 0.0005, "slip_stress": 0.0015, "maint": 0.05, "liq_fee": 0.01,
     "b_min_gap": 0.006, "b_k": 5, "bar_a": 2.45, "bar_b": 2.47, "money": 0.05, "wo_best": 0.025,
     "power_weekly_sharpe": 1.16, "identity_max": 0.02}


def ms(d: datetime) -> int:
    return int(d.timestamp() * 1000)


def utc(y, m, d, h=0) -> int:
    return ms(datetime(y, m, d, h, tzinfo=timezone.utc))


PM_K0, PM_F0, END = utc(2026, 7, 25), utc(2026, 8, 1), utc(2026, 11, 25, 2)
FIRST_DEC, LAST_DEC = date(2026, 8, 8), date(2026, 11, 24)
BN_MONTHS = ["2026-08", "2026-09", "2026-10"]
BN_KDAYS = [(date(2026, 11, 1) + timedelta(days=i)).isoformat() for i in range(25)]     # 11-01..11-25
BN_PDAYS = BN_KDAYS[:24]                                                                  # 11-01..11-24
DST_END = utc(2026, 11, 1, 6)
HOLIDAYS = {date(2026, 9, 7), date(2026, 11, 26)}


def log_hash(phase: str) -> None:
    sha = hashlib.sha256((HERE / "PROTOCOL.md").read_bytes()).hexdigest()
    c.append_jsonl(HERE / "protocol-hashes.jsonl", {"phase": phase, "at": c.iso(c.now()), "sha256": sha})
    print("protocol sha256", sha, flush=True)


def gz_write(path, obj) -> None:
    path.parent.mkdir(parents=True, exist_ok=True)
    tmp = path.with_suffix(".tmp")
    tmp.write_bytes(gzip.compress(json.dumps(obj, separators=(",", ":")).encode()))
    tmp.replace(path)


def gz_read(path):
    return json.loads(gzip.decompress(path.read_bytes()))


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


def rows_of(x, key):
    if isinstance(x, list):
        return x
    if isinstance(x, dict):
        for k in (key, "data", "result", "items"):
            if isinstance(x.get(k), list):
                return x[k]
    return []


# ---------------------------------------------------------------- phase: list

def s3_dirs(prefix: str) -> list[str]:
    out, marker = [], ""
    while True:
        q = {"delimiter": "/", "prefix": prefix, **({"marker": marker} if marker else {})}
        xml = c.get_text(S3, **q)
        got = re.findall(rf"<Prefix>{re.escape(prefix)}([A-Z0-9_]+)/</Prefix>", xml)
        out += got
        if "<IsTruncated>true</IsTruncated>" not in xml or not got:
            return sorted(set(out))
        marker = f"{prefix}{got[-1]}/"


def phase_list() -> None:
    log_hash("list")
    inst = rows_of(c.get(f"{PM}/instruments"), "instruments")
    bn = set(s3_dirs("data/futures/um/daily/klines/"))
    print("PM instruments", len(inst), "| BN daily-kline symbols", len(bn))
    uni, skipped = [], []
    for r in inst:
        base = r["base_asset"]
        if base in EXCLUDE:
            skipped.append((base, "excluded before data"))
            continue
        sym = MAP.get(base, f"{base}USDT")
        if sym not in bn:
            skipped.append((base, f"{sym} not on BN"))
            continue
        uni.append({"pm_id": r["instrument_id"], "pm": r["symbol"], "base": base, "bn": sym,
                    "category": r["category"], "ui_live": int(r.get("ui_live_time") or 0),
                    "pm_max_lev": r.get("max_leverage")})
    c.write_json(HERE / "universe.json", {"params": P, "pairs": uni, "skipped": skipped})
    print("pairs", len(uni), {k: sum(1 for u in uni if u["category"] == k) for k in {u["category"] for u in uni}})
    print("skipped", skipped)


# ---------------------------------------------------------------- phase: pm

def fetch_pm(u: dict) -> str:
    out = LOGS / "pm" / f"{u['pm_id']}.json.gz"
    if out.exists():
        return "cached"
    k0 = max(PM_K0, u["ui_live"] - 2 * DAYMS) if u["ui_live"] else PM_K0
    kl: dict[int, list] = {}
    s = k0
    while s < END:
        e = min(s + 999 * H, END)
        for x in rows_of(c.get(f"{PM}/klines", instrument_id=u["pm_id"], interval="1h", start_timestamp=s,
                               end_timestamp=e), "klines"):
            if isinstance(x, dict):
                x = [x.get("t") or x.get("open_time") or x.get("timestamp"), x.get("o") or x.get("open"),
                     x.get("h") or x.get("high"), x.get("l") or x.get("low"), x.get("c") or x.get("close"),
                     x.get("v") or x.get("volume"), x.get("n") or x.get("trades") or 0]
            kl[int(x[0])] = [float(x[1]), float(x[2]), float(x[3]), float(x[4]), float(x[5]), int(x[6] or 0)]
        s = e
    f0 = max(PM_F0, u["ui_live"] - 2 * DAYMS) if u["ui_live"] else PM_F0
    fu: dict[int, float] = {}
    s = f0
    while s < END:
        e = min(s + 99 * H, END)
        for x in rows_of(c.get(f"{PM}/funding", instrument_id=u["pm_id"], start_timestamp=s, end_timestamp=e - 1),
                         "funding"):
            t = int(float(x["timestamp"]) * (1000 if float(x["timestamp"]) < 1e12 else 1))
            fu[t] = float(x["funding_rate"])
        s = e
    kt, ft = sorted(kl), sorted(fu)
    gz_write(out, {"k": [[t] + kl[t] for t in kt], "f": [[t, fu[t]] for t in ft]})
    span = f"{c.iso(kt[0] / 1000)}..{c.iso(kt[-1] / 1000)}" if kt else "-"
    fspan = f"{c.iso(ft[0] / 1000)}..{c.iso(ft[-1] / 1000)}" if ft else "-"
    return f"{len(kt)} candles {span}; {len(ft)} funding rows {fspan}"


def run_jobs(items, fn, threads: int, guard_s: float = 17 * 60) -> None:
    t0 = time.monotonic()

    def one(x):
        if time.monotonic() - t0 > guard_s:
            return x, "deferred"
        try:
            return x, fn(x)
        except Exception as e:  # noqa: BLE001 (logged; a rerun retries)
            return x, f"ERROR {e!r}"[:240]

    with ThreadPoolExecutor(threads) as ex:
        for x, msg in ex.map(one, items):
            if msg not in ("deferred", "cached"):
                print(x.get("pm", x.get("bn")) if isinstance(x, dict) else x, msg, flush=True)


def phase_pm() -> None:
    log_hash("pm")
    uni = c.read_json(HERE / "universe.json")["pairs"]
    run_jobs(uni, fetch_pm, 6)
    left = [u["pm"] for u in uni if not (LOGS / "pm" / f"{u['pm_id']}.json.gz").exists()]
    print("PM left", len(left), left)


# ---------------------------------------------------------------- phase: bn

def fetch_bn(sym: str) -> str:
    out = LOGS / "bn" / f"{sym}.json.gz"
    if out.exists():
        return "cached"
    kl, fu, prem, prem_oct, miss = {}, {}, {}, {}, []
    for mo in BN_MONTHS:
        r = zip_rows(f"{BV}/monthly/klines/{sym}/1h/{sym}-1h-{mo}.zip")
        if r is None:
            miss.append(f"k{mo}")
        for x in r or []:
            kl[int(x[0])] = [float(x[1]), float(x[2]), float(x[3]), float(x[4]), float(x[5])]
        r = zip_rows(f"{BV}/monthly/fundingRate/{sym}/{sym}-fundingRate-{mo}.zip")
        if r is None:
            miss.append(f"f{mo}")
        for x in r or []:
            fu[int(x[0])] = [float(x[2]), int(float(x[1]))]
    for d in BN_KDAYS:
        r = zip_rows(f"{BV}/daily/klines/{sym}/1h/{sym}-1h-{d}.zip")
        if r is None:
            miss.append(f"k{d}")
        for x in r or []:
            kl[int(x[0])] = [float(x[1]), float(x[2]), float(x[3]), float(x[4]), float(x[5])]
    for d in BN_PDAYS:
        r = zip_rows(f"{BV}/daily/premiumIndexKlines/{sym}/1h/{sym}-1h-{d}.zip")
        if r is None:
            miss.append(f"p{d}")
        for x in r or []:
            prem[int(x[0])] = float(x[4])
    r = zip_rows(f"{BV}/monthly/premiumIndexKlines/{sym}/1h/{sym}-1h-2026-10.zip")
    for x in r or []:
        prem_oct[int(x[0])] = float(x[4])
    if r is None:
        miss.append("p2026-10")
    kt = sorted(kl)
    gz_write(out, {"k": [[t] + kl[t] for t in kt], "f": sorted([t] + v for t, v in fu.items()),
                   "p": sorted(prem.items()), "p_oct": sorted(prem_oct.items()), "missing": miss})
    return f"{len(kt)} candles, {len(fu)} settlements, {len(prem)} premium hours, missing {len(miss)}: {miss[:6]}"


def phase_bn() -> None:
    log_hash("bn")
    uni = c.read_json(HERE / "universe.json")["pairs"]
    syms = sorted({u["bn"] for u in uni})
    run_jobs(syms, fetch_bn, 8)
    left = [s for s in syms if not (LOGS / "bn" / f"{s}.json.gz").exists()]
    print("BN left", len(left), left)


# ---------------------------------------------------------------- phase: sim

class Series:
    """Hourly candles keyed by open time (ms): o, h, l, c, v[, n]."""

    def __init__(self, rows):
        self.d = {int(r[0]): r[1:] for r in rows}

    def bar(self, t):
        return self.d.get(t)

    def close_at(self, t):
        b = self.d.get(t)
        return b[3] if b else None

    def last_close(self, t, back=24 * 30):
        for i in range(back + 1):
            b = self.d.get(t - i * H)
            if b:
                return b[3]
        return None


def is_tradfi(cat: str) -> bool:
    return cat != "crypto"


def bn_settlements(f: dict, cat: str, interval_default=8) -> tuple[list, dict]:
    """Archived settlements (Aug-Oct) plus November settlements estimated from premium-index hours."""
    rows = [(int(r[0]), float(r[1]), "archive") for r in f["f"]]
    last_int = int(f["f"][-1][2]) if f["f"] else interval_default
    po = {int(t): v for t, v in f["p_oct"]}
    prem = {**po, **{int(t): v for t, v in f["p"]}}
    archived = {r[0] for r in rows}
    est, miss = [], 0
    h = last_int
    t = utc(2026, 11, 1, 0)
    while t <= utc(2026, 11, 25, 0):
        if t not in archived:
            hrs = [prem.get(t - (h - i) * H) for i in range(h)]
            if any(x is None for x in hrs):
                miss += 1
            else:
                est.append((t, estimate(hrs, cat, h), "estimated"))
        t += h * H
    # October check: same estimator against the archive
    errs = []
    for (ts, rate, _) in rows:
        if utc(2026, 10, 1, 8) <= ts < utc(2026, 11, 1):
            hrs = [po.get(ts - (h - i) * H) for i in range(h)]
            if all(x is not None for x in hrs):
                errs.append(estimate(hrs, cat, h) - rate)
    return sorted(rows + est), {"interval": h, "estimated": len(est), "est_missing": miss,
                                "oct_err": errs, "oct_n": len(errs)}


def estimate(hrs, cat, h) -> float:
    pbar = sum((i + 1) * x for i, x in enumerate(hrs)) / sum(range(1, len(hrs) + 1))
    i_rate = 0.0 if is_tradfi(cat) else 0.0001 * h / 8
    fr = pbar + max(-0.0005, min(0.0005, i_rate - pbar))
    return max(-0.02, min(0.02, fr))


def tstat(xs):
    n = len(xs)
    if n < 2:
        return (xs[0] if xs else 0.0), 0.0, None
    m = sum(xs) / n
    sd = statistics.stdev(xs)
    return m, sd, (m / (sd / math.sqrt(n)) if sd > 0 else None)


def week_of(d: date) -> str:
    y, w, _ = d.isocalendar()
    return f"{y}-W{w:02d}"


def load_all():
    U = c.read_json(HERE / "universe.json")
    pairs = U["pairs"]
    pm, bn, notes = {}, {}, {}
    for u in pairs:
        p = LOGS / "pm" / f"{u['pm_id']}.json.gz"
        b = LOGS / "bn" / f"{u['bn']}.json.gz"
        if not p.exists() or not b.exists():
            raise SystemExit(f"missing download for {u['pm']} / {u['bn']}")
        x = gz_read(p)
        f = sorted((int(t), float(r)) for t, r in x["f"])
        pm[u["pm"]] = {"k": Series(x["k"]), "f": f, "ft": [r[0] for r in f]}
        y = gz_read(b)
        st, note = bn_settlements(y, u["category"])
        bn[u["pm"]] = {"k": Series(y["k"]), "f": st, "ft": [r[0] for r in st], "missing": y["missing"]}
        notes[u["pm"]] = note
    return pairs, pm, bn, notes


def rates_between(rows, ts, a, b):
    """Rows stamped in (a, b]; ts holds the rows' times, sorted."""
    return rows[bisect.bisect_right(ts, a):bisect.bisect_right(ts, b)]


def rates_window(rows, ts, a, b):
    """Rows stamped in [a, b)."""
    return rows[bisect.bisect_left(ts, a):bisect.bisect_left(ts, b)]


def phase_sim() -> None:
    log_hash("sim")
    pairs, pm, bn, notes = load_all()
    res = {"params": P, "pairs_mapped": len(pairs)}

    # PM funding units (fixed in the protocol)
    crypto_rates = [r for u in pairs if u["category"] == "crypto" for _, r in pm[u["pm"]]["f"]]
    med = statistics.median(crypto_rates) if crypto_rates else 0.0
    scale = 1 / 8 if 5e-5 <= med <= 2e-4 else 1.0
    if scale != 1.0:
        for u in pairs:
            pm[u["pm"]]["f"] = [(t, r * scale) for t, r in pm[u["pm"]]["f"]]
    res["pm_units"] = {"median_crypto_rate": med, "divided_by_8": scale != 1.0}
    print("PM median crypto hourly rate", med, "divided by 8:", scale != 1.0)

    # identity check
    ident = {}
    for u in pairs:
        a, b = pm[u["pm"]]["k"], bn[u["pm"]]["k"]
        start = max(utc(2026, 8, 1), u["ui_live"] or 0)
        start -= start % H
        gaps, t = [], start
        while len(gaps) < 48 and t < END:
            x, y = a.close_at(t), b.close_at(t)
            if x and y and x > 0 and y > 0:
                gaps.append(abs(math.log(x / y)))
            t += H
        m = statistics.median(gaps) if len(gaps) >= 24 else None
        ident[u["pm"]] = {"n": len(gaps), "median_abs_gap": m, "ok": m is not None and m < P["identity_max"]}
    ok_pairs = [u for u in pairs if ident[u["pm"]]["ok"]]
    res["identity"] = {"passed": len(ok_pairs), "failed": {k: v for k, v in ident.items() if not v["ok"]}}
    print("identity passed", len(ok_pairs), "of", len(pairs), "failed:",
          {k: (v["n"], v["median_abs_gap"]) for k, v in ident.items() if not v["ok"]})

    # estimator check (October)
    errs = [e for u in ok_pairs for e in notes[u["pm"]]["oct_err"]]
    yearly = lambda e, h: e * (24 / h) * 365  # noqa: E731
    mae = statistics.mean(abs(yearly(e, notes[u["pm"]]["interval"])) for u in ok_pairs
                          for e in notes[u["pm"]]["oct_err"]) if errs else None
    res["estimator_oct"] = {"settlements": len(errs), "mae_pct_year": mae}
    res["bn_estimated_settlements"] = sum(notes[u["pm"]]["estimated"] for u in ok_pairs)
    res["bn_estimate_missing"] = sum(notes[u["pm"]]["est_missing"] for u in ok_pairs)
    print("estimator Oct MAE % a year:", mae, "| November estimated settlements", res["bn_estimated_settlements"],
          "missing", res["bn_estimate_missing"])

    res["A"] = {}
    for label, slip in (("primary", P["slip"]), ("stress", P["slip_stress"])):
        res["A"][label] = sim_a(ok_pairs, pm, bn, P["fee"] + slip, record=(label == "primary"))
    res["A"]["gates"] = gates_a(res["A"], len(ok_pairs))
    res["B"] = {}
    for label, slip in (("primary", P["slip"]), ("stress", P["slip_stress"])):
        res["B"][label] = sim_b(ok_pairs, pm, bn, P["fee"] + slip)
    res["B"]["gates"] = gates_b(res["B"])
    c.write_json(HERE / "results.json", res)
    print(json.dumps({k: res[k]["gates"] for k in ("A", "B")}, indent=1))
    for k in ("A", "B"):
        pr = res[k]["primary"]
        print(k, "primary:", {x: pr.get(x) for x in ("units", "total_usd", "monthly_pct", "t", "t_week",
                                                     "sharpe_week", "positions", "liquidations",
                                                     "monthly_wo_best_pct", "best", "second_half_usd")})
        print(k, "stress total:", res[k]["stress"].get("total_usd"))


def sim_a(pairs, pm, bn, cost, record=False) -> dict:
    bank, leg, k = P["bank"], P["leg"], P["k"]
    days = [FIRST_DEC + timedelta(days=i) for i in range((LAST_DEC - FIRST_DEC).days + 1)]
    held: dict[str, dict] = {}
    realized = 0.0
    by_pair: dict[str, float] = {}
    pos_n = liq_n = 0
    eq_before: list[float] = []
    info_abs_s, info_n_big, info_n = [], 0, 0
    sig_log = []
    fu_missing_hours = 0
    held_hours = held_hours_nofund = 0

    def add(name, x):
        nonlocal realized
        realized += x
        by_pair[name] = by_pair.get(name, 0.0) + x

    def unreal(marks):
        tot = 0.0
        for name, h in held.items():
            for v in ("pm", "bn"):
                px = marks.get((name, v))
                if px is not None:
                    tot += h[v]["side"] * h[v]["qty"] * (px - h[v]["px"])
        return tot

    def mark_at(name, v, t):
        s = pm[name]["k"] if v == "pm" else bn[name]["k"]
        px = s.last_close(t)
        return px if px is not None else (held[name][v]["px"] if name in held else None)

    prev_fill = None
    ref = {}   # liquidation reference per leg: price at last margin reset
    margin = {"pm": bank / 2, "bn": bank / 2}
    fund_since = {"pm": 0.0, "bn": 0.0}
    for D in days + [LAST_DEC + timedelta(days=1)]:
        t_dec = utc(D.year, D.month, D.day)
        fill = t_dec + H
        # 1. hold from prev_fill to fill: hourly liquidation checks, then settlements
        if prev_fill is not None and held:
            for o in range(prev_fill, fill, H):
                for v in ("pm", "bn"):
                    legs = [(n, h) for n, h in held.items()]
                    if not legs:
                        break
                    worst = 0.0
                    notional = 0.0
                    for n, h in legs:
                        s = pm[n]["k"] if v == "pm" else bn[n]["k"]
                        b = s.bar(o)
                        px = ((b[1] if h[v]["side"] < 0 else b[2]) if b else s.last_close(o)) or ref[(n, v)]
                        worst += h[v]["side"] * h[v]["qty"] * (px - ref[(n, v)])
                        notional += h[v]["qty"] * (px or 0)
                    if margin[v] + fund_since[v] + worst < P["maint"] * notional:
                        other = "bn" if v == "pm" else "pm"
                        for n, h in legs:
                            s = pm[n]["k"] if v == "pm" else bn[n]["k"]
                            b = s.bar(o)
                            px = (b[1] if h[v]["side"] < 0 else b[2]) if b else s.last_close(o)
                            add(n, h[v]["side"] * h[v]["qty"] * (px - h[v]["px"]) - P["liq_fee"] * h[v]["qty"] * px)
                            so = pm[n]["k"] if other == "pm" else bn[n]["k"]
                            px2 = so.close_at(o) or so.last_close(o)
                            add(n, h[other]["side"] * h[other]["qty"] * (px2 - h[other]["px"])
                                - cost * h[other]["qty"] * px2)
                            liq_n += 1
                        held.clear()
                        break
                if not held:
                    break
                for n, h in held.items():
                    held_hours += 1
                    for v in ("pm", "bn"):
                        F = pm[n] if v == "pm" else bn[n]
                        got = rates_between(F["f"], F["ft"], o, o + H)
                        if v == "pm" and not got:
                            held_hours_nofund += 1
                        for r in got:
                            px = mark_at(n, v, r[0] - H) or h[v]["px"]
                            x = -h[v]["side"] * r[1] * h[v]["qty"] * px
                            add(n, x)
                            fund_since[v] += x
        # equity before trades at this fill
        marks = {(n, v): mark_at(n, v, t_dec) for n in held for v in ("pm", "bn")}
        eq_before.append(bank + realized + unreal(marks))
        if D > LAST_DEC:
            for n, h in list(held.items()):
                for v in ("pm", "bn"):
                    px = marks[(n, v)]
                    add(n, h[v]["side"] * h[v]["qty"] * (px - h[v]["px"]) - cost * h[v]["qty"] * px)
            held.clear()
            eq_before.append(bank + realized)
            break
        # 2. signals at t_dec
        sig = {}
        for u in pairs:
            n = u["pm"]
            if D < max(FIRST_DEC, (datetime.fromtimestamp(u["ui_live"] / 1000, timezone.utc).date()
                                   + timedelta(days=P["lookback_d"])) if u["ui_live"] else FIRST_DEC):
                continue
            a = t_dec - P["lookback_d"] * DAYMS
            pmh = sum(1 for o in range(a, t_dec, H) if pm[n]["k"].bar(o))
            if pmh < P["pm_hours_min"] * 24 * P["lookback_d"]:
                continue
            bnr = rates_window(bn[n]["f"], bn[n]["ft"], a, t_dec)
            if not bnr or not bn[n]["k"].bar(t_dec - H):
                continue
            if not pm[n]["k"].bar(t_dec) or not bn[n]["k"].bar(t_dec):
                continue
            pmr = rates_window(pm[n]["f"], pm[n]["ft"], a, t_dec)
            if len(pmr) < 0.95 * 24 * P["lookback_d"]:
                fu_missing_hours += 24 * P["lookback_d"] - len(pmr)
            s_ = 365 / P["lookback_d"] * (sum(r[1] for r in pmr) - sum(r[1] for r in bnr))
            sig[n] = s_
            info_abs_s.append(abs(s_))
            info_n += 1
            info_n_big += abs(s_) >= P["enter"]
        # 3. exits
        for n in list(held):
            h = held[n]
            s_ = sig.get(n)
            if s_ is None or abs(s_) < P["exit"] or (s_ > 0) != (h["dir"] > 0):
                for v in ("pm", "bn"):
                    s = pm[n]["k"] if v == "pm" else bn[n]["k"]
                    px = s.close_at(t_dec) or s.last_close(t_dec)
                    add(n, h[v]["side"] * h[v]["qty"] * (px - h[v]["px"]) - cost * h[v]["qty"] * px)
                del held[n]
        # 4. entries
        for n, s_ in sorted(sig.items(), key=lambda kv: (-abs(kv[1]), kv[0])):
            if len(held) >= k or abs(s_) < P["enter"]:
                break
            if n in held:
                continue
            ppx, bpx = pm[n]["k"].close_at(t_dec), bn[n]["k"].close_at(t_dec)
            d = 1 if s_ > 0 else -1          # +1: short PM, long BN
            held[n] = {"dir": d, "entry": D.isoformat(),
                       "pm": {"side": -d, "qty": leg / ppx, "px": ppx},
                       "bn": {"side": d, "qty": leg / bpx, "px": bpx}}
            add(n, -cost * leg * 2)
            pos_n += 1
            if record:
                sig_log.append({"d": D.isoformat(), "pair": n, "s": round(s_, 4)})
        # 5. margin reset at this fill
        for n, h in held.items():
            for v in ("pm", "bn"):
                s = pm[n]["k"] if v == "pm" else bn[n]["k"]
                ref[(n, v)] = s.close_at(t_dec) or s.last_close(t_dec)
        # each venue holds half of total equity; within the day its equity moves with its own legs (vs ref) and funding
        eqv = bank + realized + unreal({(n, v): ref[(n, v)] for n in held for v in ("pm", "bn")})
        margin = {v: eqv / 2 for v in ("pm", "bn")}
        fund_since = {"pm": 0.0, "bn": 0.0}
        prev_fill = fill
    units = [b - a for a, b in zip(eq_before[:-1], eq_before[1:])]
    # the final element pair (exit) folds into the last day's unit
    if len(units) > len(days):
        units[len(days) - 1] += sum(units[len(days):])
        units = units[:len(days)]
    weeks = [week_of(d) for d in days]
    m, sd, t = tstat(units)
    _, tw = c.clustered_t(units, weeks)
    wk: dict[str, float] = {}
    for x, w in zip(units, weeks):
        wk[w] = wk.get(w, 0.0) + x
    wm, wsd, _ = tstat(list(wk.values()))
    total = sum(units)
    months = len(days) / 30.44
    best = max(by_pair, key=by_pair.get) if by_pair else None
    half = [x for x, d in zip(units, days) if d >= date(2026, 10, 2)]
    aug_oct = [x for x, d in zip(units, days) if d < date(2026, 11, 1)]
    cats: dict[str, float] = {}
    catmap = {u["pm"]: u["category"] for u in pairs}
    for n, x in by_pair.items():
        cats[catmap[n]] = cats.get(catmap[n], 0.0) + x
    bymonth: dict[str, float] = {}
    for x, d in zip(units, days):
        bymonth[d.strftime("%Y-%m")] = bymonth.get(d.strftime("%Y-%m"), 0.0) + x
    out = {"units": len(units), "total_usd": total, "monthly_pct": total / P["bank"] / months,
           "mean_usd": m, "sd_usd": sd, "t": t, "t_week": tw, "weeks": len(wk),
           "sharpe_day": (m / sd if sd else None), "sharpe_week": (wm / wsd if wsd else None),
           "positions": pos_n, "liquidations": liq_n, "best": best,
           "best_usd": by_pair.get(best) if best else None,
           "monthly_wo_best_pct": ((total - by_pair.get(best, 0.0)) / P["bank"] / months) if best else None,
           "second_half_usd": sum(half), "aug_oct_usd": sum(aug_oct),
           "aug_oct_monthly_pct": sum(aug_oct) / P["bank"] / (len(aug_oct) / 30.44) if aug_oct else None,
           "by_category_usd": cats, "by_month_usd": bymonth,
           "by_pair_usd": dict(sorted(by_pair.items(), key=lambda kv: -kv[1])),
           "pm_funding_hours_missing_in_signals": fu_missing_hours,
           "held_pair_hours": held_hours, "held_pair_hours_without_pm_funding": held_hours_nofund,
           "void_funding_share": (held_hours_nofund / held_hours) if held_hours else 0.0,
           "info_mean_abs_s": statistics.mean(info_abs_s) if info_abs_s else None,
           "info_share_abs_s_ge_enter": info_n_big / info_n if info_n else None,
           "info_pair_days": info_n}
    if record:
        out["entries"] = sig_log
        out["units_usd"] = [round(x, 4) for x in units]
    return out


def gates_a(r, n_identity=None) -> dict:
    p, s = r["primary"], r["stress"]
    if (n_identity is not None and n_identity < 10) or p["void_funding_share"] > 0.05:
        return {"void": True, "pass": False, "identity_passed": n_identity,
                "void_funding_share": p["void_funding_share"]}
    g = {"luck": (p["t_week"] or 0) >= P["bar_a"], "stress": s["total_usd"] > 0,
         "money": p["monthly_pct"] >= P["money"],
         "not_one_bet": (p["monthly_wo_best_pct"] or -1) >= P["wo_best"],
         "stability": p["second_half_usd"] > 0}
    g["pass"] = all(g.values())
    g["power_for_registration"] = (p["sharpe_week"] or 0) >= P["power_weekly_sharpe"]
    return g


def next_session(d: date) -> date:
    x = d + timedelta(days=1)
    while x.weekday() >= 5 or x in HOLIDAYS:
        x += timedelta(days=1)
    return x


def sim_b(pairs, pm, bn, cost) -> dict:
    leg = P["leg"]
    sundays = [date(2026, 8, 9) + timedelta(days=7 * i) for i in range(16)]
    units, by_pair, pos_n, info_g, rows = [], {}, 0, [], []
    for su in sundays:
        t_sig = utc(su.year, su.month, su.day, 19)
        t_exe = t_sig + H
        nx = next_session(su)
        t_exit = utc(nx.year, nx.month, nx.day, 14) + (H if utc(nx.year, nx.month, nx.day, 14) >= DST_END else 0)
        cand, n_elig = [], 0
        for u in pairs:
            if u["category"] not in ("equity", "index"):
                continue
            n = u["pm"]
            if u["ui_live"] and su < (datetime.fromtimestamp(u["ui_live"] / 1000, timezone.utc).date()
                                      + timedelta(days=P["lookback_d"])):
                continue
            a, b = pm[n]["k"].bar(t_sig), bn[n]["k"].bar(t_sig)
            if not a or not b or (a[5] if len(a) > 5 else 1) < 1 or b[4] <= 0:
                continue
            g = math.log(a[3] / b[3])
            info_g.append(abs(g))
            n_elig += 1
            if abs(g) >= P["b_min_gap"]:
                cand.append((abs(g), n, g))
        pnl, npos = 0.0, 0
        for _, n, g in sorted(cand, reverse=True)[:P["b_k"]]:
            pa, pb = pm[n]["k"].close_at(t_exe), bn[n]["k"].close_at(t_exe)
            if not pa or not pb:
                continue
            d = 1 if g > 0 else -1          # +1: PM dearer -> short PM, long BN
            legs = {"pm": (-d, leg / pa, pa), "bn": (d, leg / pb, pb)}
            x = 0.0
            for v, (side, qty, px0) in legs.items():
                s = pm[n]["k"] if v == "pm" else bn[n]["k"]
                px1 = s.close_at(t_exit) or s.last_close(t_exit)
                x += side * qty * (px1 - px0) - cost * qty * px0 - cost * qty * px1
                rows_f = pm[n]["f"] if v == "pm" else bn[n]["f"]
                for r in rows_f:
                    if t_exe + H < r[0] <= t_exit + H:
                        x += -side * r[1] * qty * (s.last_close(r[0] - H) or px0)
            pnl += x
            npos += 1
            by_pair[n] = by_pair.get(n, 0.0) + x
        pos_n += npos
        units.append(pnl)
        rows.append({"sunday": su.isoformat(), "eligible": n_elig, "positions": npos, "pnl": round(pnl, 3)})
    with_pos = sum(1 for r in rows if r["positions"])
    m, sd, t = tstat(units)
    total = sum(units)
    months = (utc(2026, 11, 23, 16) - utc(2026, 8, 9, 21)) / DAYMS / 30.44
    best = max(by_pair, key=by_pair.get) if by_pair else None
    return {"units": len(units), "weekends_with_positions": with_pos, "positions": pos_n, "total_usd": total,
            "monthly_pct": total / P["bank"] / months, "mean_usd": m, "sd_usd": sd, "t": t,
            "sharpe_week": (m / sd if sd else None), "best": best, "best_usd": by_pair.get(best) if best else None,
            "monthly_wo_best_pct": ((total - by_pair.get(best, 0.0)) / P["bank"] / months) if best else None,
            "second_half_usd": sum(units[8:]), "by_weekend": rows,
            "info_mean_abs_g": statistics.mean(info_g) if info_g else None, "info_names_weekends": len(info_g),
            "by_pair_usd": dict(sorted(by_pair.items(), key=lambda kv: -kv[1]))}


def gates_b(r) -> dict:
    p, s = r["primary"], r["stress"]
    if p["weekends_with_positions"] < 10:
        return {"void": True, "pass": False, "weekends_with_positions": p["weekends_with_positions"]}
    g = {"luck": (p["t"] or 0) >= P["bar_b"], "stress": s["total_usd"] > 0, "money": p["monthly_pct"] >= P["money"],
         "not_one_bet": (p["monthly_wo_best_pct"] or -1) >= P["wo_best"], "stability": p["second_half_usd"] > 0}
    g["pass"] = all(g.values())
    g["power_for_registration"] = (p["sharpe_week"] or 0) >= P["power_weekly_sharpe"]
    return g


if __name__ == "__main__":
    {"list": phase_list, "pm": phase_pm, "bn": phase_bn, "sim": phase_sim}[sys.argv[1]]()
