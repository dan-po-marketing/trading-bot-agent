"""Development screen S = 38: forced selling on liquid crypto perps (lead directive 8). Director, 2026-12-07.
Rules: PROTOCOL.md; numbers: params.json; gates: gates.json. Never counts toward any bar.

    --run screens 2026-12-07-perp-forced-selling/screen.py universe   # 1mo bars of every USDT perp -> universe
    --run screens 2026-12-07-perp-forced-selling/screen.py klines     # 1m bars + funding of the universe (resumable)
    --run screens 2026-12-07-perp-forced-selling/screen.py signals    # falls, positions, open interest -> signals
    --run screens 2026-12-07-perp-forced-selling/screen.py sim        # the book, both arms -> results.json

Downloads are cached under logs/ (git-ignored) and a phase that hits its own deadline exits 3: rerun the same line.
Nothing at or after params.period_end (2025-11-01) is downloaded: those 13 months are held out.
"""
from __future__ import annotations

import csv
import gzip
import io
import json
import math
import re
import sys
import time
import urllib.error
import urllib.parse
import urllib.request
import zipfile
from array import array
from collections import Counter, defaultdict
from concurrent.futures import ThreadPoolExecutor
from datetime import datetime, timezone

from lab import common as c

HERE = c.ROOT / "screens" / "2026-12-07-perp-forced-selling"
WORK = HERE / "work"
LOGS = c.ROOT / "logs" / "screen-2026-12-07-forced-selling"
P = json.loads((HERE / "params.json").read_text())
S3H = "s3-ap-northeast-1.amazonaws.com"
S3 = f"https://{S3H}/data.binance.vision"
BV = "https://data.binance.vision"
c.set_rate(S3H, 40.0)   # AWS S3 publishes >= 5,500 GET/HEAD requests a second per prefix; 40/s is under 1% of it
UTC = timezone.utc
MIN = 60_000
NAN = float("nan")
STARTED = time.monotonic()
DEADLINE_S = 17 * 60


def ms(s: str) -> int:
    return int(c.parse(s).timestamp() * 1000)


T_FIRST, T_LAST, T_END = ms(P["period_first_T"]), ms(P["period_last_T"]), ms(P["period_end"])
GRID, WIN = P["grid_min"] * MIN, P["window_min"] * MIN
E_LAG = (P["oi_known_after_min"] + P["order_delay_min"]) * MIN
HOLD = P["hold_min"]
MONTHS = P["period_days"] / P["month_days"]


def iso(t_ms: int) -> str:
    return c.iso(t_ms / 1000)


def month_add(ym: str, k: int) -> str:
    m0 = int(ym[:4]) * 12 + int(ym[5:7]) - 1 + k
    return f"{m0 // 12:04d}-{m0 % 12 + 1:02d}"


def month_ms(ym: str) -> int:
    return int(datetime(int(ym[:4]), int(ym[5:7]), 1, tzinfo=UTC).timestamp() * 1000)


def late() -> bool:
    return time.monotonic() - STARTED > DEADLINE_S


# ---------------------------------------------------------------- archive access

def fetch(path: str) -> bytes | None:
    """An archive file (cached under logs/); None when the archive has no such file (HTTP 404)."""
    f = LOGS / path
    if f.exists():
        return f.read_bytes()
    miss = f.with_name(f.name + ".404")
    if miss.exists():
        return None
    for base in (S3, BV):
        try:   # symbol names may hold non-ASCII characters: percent-encode the path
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


def csv_rows(data: bytes) -> list[list[str]]:
    z = zipfile.ZipFile(io.BytesIO(data))
    txt = z.read(z.namelist()[0]).decode()
    rows = [r for r in csv.reader(io.StringIO(txt)) if r]
    if rows and not rows[0][0][:1].isdigit():
        rows = rows[1:]
    return rows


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


def kpath(s: str, m: str) -> str:
    return f"data/futures/um/monthly/klines/{s}/1m/{s}-1m-{m}.zip"


def fpath(s: str, m: str) -> str:
    return f"data/futures/um/monthly/fundingRate/{s}/{s}-fundingRate-{m}.zip"


def mpath(s: str, day: str) -> str:
    return f"data/futures/um/daily/metrics/{s}/{s}-metrics-{day}.zip"


def wgz(name: str, obj) -> None:
    (WORK / name).parent.mkdir(parents=True, exist_ok=True)
    tmp = WORK / (name + ".part")
    tmp.write_bytes(gzip.compress(json.dumps(obj, separators=(",", ":")).encode(), 6))
    tmp.replace(WORK / name)


def rgz(name: str):
    return json.loads(gzip.decompress((WORK / name).read_bytes()))


# ---------------------------------------------------------------- phase: universe (rule 1)

def phase_universe() -> None:
    syms = [s for s in s3_dirs("data/futures/um/monthly/klines/")
            if s.endswith("USDT") and "_" not in s and s not in P["exclude_symbols"]]
    rank_months = {q: month_add(q[:7], -1) for q in P["quarter_starts"]}
    jobs = [(s, m) for m in sorted(set(rank_months.values())) for s in syms]

    def one(j):
        s, m = j
        if late():
            return s, m, "late"
        d = fetch(f"data/futures/um/monthly/klines/{s}/1mo/{s}-1mo-{m}.zip")
        if d is None:
            # The archive's 1mo files stop in mid-2023 (probe_files.py); the month's quote volume is then the sum of
            # the same month's daily bars, which aggregate the same trades.
            d = fetch(f"data/futures/um/monthly/klines/{s}/1d/{s}-1d-{m}.zip")
            if d is None:
                return s, m, None
        rows = csv_rows(d)
        return s, m, (sum(float(r[7]) for r in rows) if rows else None)

    vol: dict = defaultdict(dict)
    with ThreadPoolExecutor(32) as ex:
        got = list(ex.map(one, jobs))
    if any(v == "late" for _, _, v in got):
        print("deadline reached; rerun `screen.py universe`")
        sys.exit(3)
    for s, m, v in got:
        if v is not None:
            vol[m][s] = v
    uni = {}
    for q, m in rank_months.items():
        ranked = sorted(vol[m].items(), key=lambda kv: -kv[1])
        uni[q] = [{"symbol": s, "quote_volume_prev_month": round(v)} for s, v in ranked[:P["universe_size"]]]
    c.write_json(WORK / "universe.json", {"symbols_listed": len(syms), "rank_months": rank_months,
                                         "symbols_with_bar": {m: len(v) for m, v in sorted(vol.items())},
                                         "universe": uni})
    for q in P["quarter_starts"]:
        print(q, " ".join(e["symbol"] for e in uni[q]))
    print("distinct symbols", len({e["symbol"] for q in uni for e in uni[q]}))


def universe() -> dict:
    return c.read_json(WORK / "universe.json")["universe"]


def kline_months(q: str) -> list[str]:
    return [m for m in (month_add(q[:7], k) for k in (-1, 0, 1, 2, 3)) if month_ms(m) < T_END]


def funding_months(q: str) -> list[str]:
    return [m for m in (month_add(q[:7], k) for k in (0, 1, 2, 3)) if month_ms(m) < T_END]


# ---------------------------------------------------------------- phase: klines

def phase_klines() -> None:
    jobs = set()
    for q, lst in universe().items():
        for e in lst:
            s = e["symbol"]
            jobs |= {kpath(s, m) for m in kline_months(q)} | {fpath(s, m) for m in funding_months(q)}
    jobs = sorted(jobs)
    todo = [p for p in jobs if not (LOGS / p).exists() and not (LOGS / (p + ".404")).exists()]
    print("files", len(jobs), "to fetch", len(todo))

    def one(p):
        if late():
            return None
        return fetch(p) is not None

    with ThreadPoolExecutor(12) as ex:
        got = list(ex.map(one, todo))
    if any(g is None for g in got):
        print("deadline reached; rerun `screen.py klines`")
        sys.exit(3)
    missing = [p for p in jobs if (LOGS / (p + ".404")).exists()]
    c.write_json(WORK / "klines.json", {"files": len(jobs), "missing": missing})
    print("done; missing", len(missing))


# ---------------------------------------------------------------- phase: signals (rules 2-10)

class Bars:
    """1-minute bars of one symbol over whole months, indexed by minute from `base`."""

    def __init__(self, s: str, months: list[str]):
        """months: the months to load (sorted); the arrays span from the first to the last, NaN elsewhere."""
        self.base = month_ms(months[0])
        self.n = (month_ms(month_add(months[-1], 1)) - self.base) // MIN
        n = self.n
        self.O, self.H, self.L, self.C = (array("d", [NAN]) * n for _ in range(4))
        self.V, self.QV, self.TB, self.TQ = (array("d", [NAN]) * n for _ in range(4))
        self.months_found = 0
        for m in months:
            d = fetch(kpath(s, m))
            if d is None:
                continue
            self.months_found += 1
            O, H, L, C, V, QV, TB, TQ = self.O, self.H, self.L, self.C, self.V, self.QV, self.TB, self.TQ
            base = self.base
            for r in csv_rows(d):
                t = int(r[0])
                if t > 10 ** 14:           # microseconds, if an archive ever switches
                    t //= 1000
                i = (t - base) // MIN
                if 0 <= i < n:
                    O[i], H[i], L[i], C[i] = float(r[1]), float(r[2]), float(r[3]), float(r[4])
                    V[i], QV[i], TB[i], TQ[i] = float(r[5]), float(r[7]), float(r[9]), float(r[10])

    def idx(self, t_ms: int) -> int:
        return (t_ms - self.base) // MIN

    def price(self, t_ms: int) -> float:
        """P(x): the close of the bar opening at x - 1 minute (rule 2)."""
        i = self.idx(t_ms) - 1
        return self.C[i] if 0 <= i < self.n else NAN

    def buy_vwap(self, i: int) -> float:
        tb = self.TB[i]
        return self.TQ[i] / tb if tb == tb and tb > 0 else NAN

    def sell_vwap(self, i: int) -> float:
        sv, sq = self.V[i] - self.TB[i], self.QV[i] - self.TQ[i]
        return sq / sv if sv == sv and sv > 0 and sq > 0 else self.L[i]


def sigma_by_day(b: Bars, days: list[int]) -> dict:
    """Rule 3: sd of hourly log returns over the 30 days before each UTC day."""
    first_h = (b.base // 3_600_000 + 1) * 3_600_000
    hr = {}
    h = first_h + 3_600_000
    while h <= b.base + b.n * MIN:
        p1, p0 = b.price(h), b.price(h - 3_600_000)
        if p1 == p1 and p0 == p0 and p1 > 0 and p0 > 0:
            hr[h] = math.log(p1 / p0)
        h += 3_600_000
    out = {}
    span = P["sigma_days"] * 86_400_000
    for d in days:
        # whole hours h in [d - 30 days, d): stamps d - span, d - span + 1h, ..., d - 1h
        xs = [hr[h] for h in range(d - span, d, 3_600_000) if h in hr]
        if len(xs) >= P["sigma_min_hours"]:
            m = sum(xs) / len(xs)
            sd = math.sqrt(sum((x - m) ** 2 for x in xs) / (len(xs) - 1))
            out[d] = sd if sd > 0 else None    # a price frozen for 30 days (a halted contract) has no σ
        else:
            out[d] = None
    return out


def position(b: Bars, E: int, sig: float) -> dict:
    """Rules 7-10 and 12 for an entry in the bar opening at E (ms)."""
    i0 = b.idx(E)
    if not (0 <= i0 < b.n):
        return {"status": "no_bar"}
    entry = b.buy_vwap(i0)
    if entry != entry or entry <= 0:
        return {"status": "no_bar"}
    cap = P["max_share_of_minute"] * b.TQ[i0]
    if P["notional_usd"] > cap:
        return {"status": "thin", "cap_usd": round(cap, 2)}
    stop = entry * math.exp(-P["stop_sigmas"] * sig)
    kind, ix = None, None
    for k in range(1, HOLD + P["exit_search_min"] + 1):
        i = i0 + k
        if i >= b.n:
            break
        lo = b.L[i]
        if lo != lo:
            continue
        if lo <= stop:
            kind, ix = "stop", i
            break
        if k >= HOLD:
            kind, ix = "horizon", i
            break
    if ix is None:
        return {"status": "fill", "exit_kind": "unresolved", "entry": entry}
    if kind == "stop":
        sv = b.sell_vwap(ix)
        exit_p = min(stop, b.O[ix], sv if sv == sv else stop)
        exit_raw = stop
    else:
        exit_p = b.sell_vwap(ix)
        exit_raw = b.O[ix]
    entry_s, exit_s = b.H[i0], b.L[ix]
    lev, mm = P["leverage"], P["maint_margin"]
    liq_p = entry * (1 - 1 / lev) / (1 - mm)
    liq_s = entry_s * (1 - 1 / lev) / (1 - mm)
    lows = [b.L[i] for i in range(i0 + 1, ix + 1) if b.L[i] == b.L[i]]
    low_min = min(lows) if lows else exit_s
    sv0 = b.sell_vwap(i0)
    return {"status": "fill", "exit_kind": kind, "E": E, "X": b.base + ix * MIN,
            "entry": entry, "entry_s": entry_s, "entry_open": b.O[i0], "stop": stop,
            "exit": exit_p, "exit_s": exit_s, "exit_raw": exit_raw,
            "liq_p": low_min <= liq_p, "liq_s": low_min <= liq_s, "mae": low_min / entry - 1,
            "spread": (entry - sv0) / b.C[i0] if sv0 == sv0 and b.C[i0] > 0 else None,
            "cap_usd": round(cap, 2)}


def funding_rows(s: str, months: list[str]) -> list[tuple[int, float]]:
    out = []
    for m in months:
        d = fetch(fpath(s, m))
        if d is None:
            continue
        for r in csv_rows(d):
            try:
                out.append((int(r[0]), float(r[2])))
            except (ValueError, IndexError):
                continue
    return sorted(out)


def phase_signals() -> None:
    uni = universe()
    by_sym: dict = defaultdict(list)
    for q in P["quarter_starts"]:
        for e in uni[q]:
            by_sym[e["symbol"]].append(q)
    q_end = {q: (month_ms(P["quarter_starts"][k + 1][:7]) if k + 1 < len(P["quarter_starts"]) else T_END)
             for k, q in enumerate(P["quarter_starts"])}
    sigs, breadth, expo = [], Counter(), {"n": 0, "sum": 0.0}
    coverage = {}
    code = c.sha256(HERE / "screen.py")[:12]   # checkpoints written by another version of this script are not reused
    for s in sorted(by_sym):
        ck = f"syms-{code}/{s}.json.gz"
        if (WORK / ck).exists():      # this symbol was finished by an earlier run of this phase
            done = rgz(ck)
            sigs += done["signals"]
            breadth.update(done["falls"])
            expo["n"] += done["expo_n"]
            expo["sum"] += done["expo_sum"]
            coverage[s] = done["coverage"]
            continue
        if late():
            print("deadline reached between symbols; rerun `screen.py signals`")
            sys.exit(3)
        qs = by_sym[s]
        months = sorted({m for q in qs for m in kline_months(q)})
        b = Bars(s, months)
        fund = funding_rows(s, sorted({m for q in qs for m in funding_months(q)}))
        days = sorted({d for q in qs for d in range(max(month_ms(q[:7]), T_FIRST), q_end[q], 86_400_000)})
        sig_d = sigma_by_day(b, days)
        last_exit, reset_ok = -1, True
        n_grid = n_fall = 0
        s_sigs, s_falls, s_n, s_sum = [], [], 0, 0.0
        for q in qs:
            T = max(month_ms(q[:7]), T_FIRST)
            while T < q_end[q] and T <= T_LAST:
                d = T - T % 86_400_000
                sg = sig_d.get(d)
                p1, p0 = b.price(T), b.price(T - WIN)
                if sg is None or not (p1 == p1 and p0 == p0 and p1 > 0 and p0 > 0):
                    T += GRID
                    continue
                n_grid += 1
                ie = b.idx(T + E_LAG)
                if 0 <= ie and ie + HOLD < b.n and b.O[ie] == b.O[ie] and b.O[ie + HOLD] == b.O[ie + HOLD]:
                    s_n += 1
                    s_sum += b.O[ie + HOLD] / b.O[ie] - 1
                r = math.log(p1 / p0)
                fall = r <= -P["fall_sigmas"] * sg
                if fall:
                    n_fall += 1
                    s_falls.append(T)
                    if reset_ok and T + E_LAG > last_exit:
                        pos = position(b, T + E_LAG, sg)
                        row = {"sym": s, "q": q, "T": T, "r": r, "sig": sg, "z": r / sg, **pos}
                        if pos["status"] == "fill" and pos.get("exit_kind") in ("stop", "horizon"):
                            row["funding"] = sum(rate for t, rate in fund if pos["E"] < t <= pos["X"])
                            last_exit = pos["X"]
                        elif pos["status"] == "fill":
                            last_exit = T + E_LAG + (HOLD + P["exit_search_min"]) * MIN
                        s_sigs.append(row)
                        reset_ok = False
                else:
                    reset_ok = True
                T += GRID
        coverage[s] = {"quarters": len(qs), "months_found": b.months_found, "months": len(months),
                       "grid_times": n_grid, "fall_times": n_fall, "funding_rows": len(fund)}
        wgz(ck, {"signals": s_sigs, "falls": s_falls, "expo_n": s_n, "expo_sum": s_sum, "coverage": coverage[s]})
        sigs += s_sigs
        breadth.update(s_falls)
        expo["n"] += s_n
        expo["sum"] += s_sum
        print(s, coverage[s], "signals so far", len(sigs), flush=True)
        del b
    # open interest at T and T - 60 min (rule 6)
    need = sorted({(r["sym"], datetime.fromtimestamp(t / 1000, UTC).strftime("%Y-%m-%d"))
                   for r in sigs for t in (r["T"], r["T"] - WIN)})
    print("metrics files", len(need), flush=True)

    def one(j):
        s, day = j
        d = fetch(mpath(s, day))
        out = {}
        if d is None:
            return j, out
        for r in csv_rows(d):
            try:
                t = int(round(c.parse(r[0]).timestamp() / 60.0)) * MIN
                out[t] = float(r[2])
            except (ValueError, IndexError):
                continue
        return j, out

    oi: dict = defaultdict(dict)
    with ThreadPoolExecutor(16) as ex:
        for (s, day), vals in ex.map(one, need):
            oi[s].update(vals)
    for r in sigs:
        a, b0 = oi[r["sym"]].get(r["T"]), oi[r["sym"]].get(r["T"] - WIN)
        r["breadth"] = breadth[r["T"]]
        if a is None or b0 is None or b0 <= 0:
            r["arm"], r["oi_chg"] = "unclassified", None
        else:
            r["oi_chg"] = a / b0 - 1
            r["arm"] = "cascade" if a <= (1 - P["oi_fall"]) * b0 else "reversal"
    wgz("signals.json.gz", {"signals": sigs, "coverage": coverage,
                            "exposure": {"n": expo["n"], "mean": expo["sum"] / expo["n"] if expo["n"] else None},
                            "metrics_files": len(need)})
    print("signals", len(sigs), Counter(r["arm"] for r in sigs), Counter(r["status"] for r in sigs))


# ---------------------------------------------------------------- phase: sim (rules 10-17)

def ret(r: dict, which: str) -> float:
    e = r["entry"] if which == "p" else r["entry_s"]
    x = r["exit"] if which == "p" else r["exit_s"]
    return x / e - 1 - P["fee_side"] * (1 + x / e) - r.get("funding", 0.0)


def gross(r: dict) -> float:
    return r["exit_raw"] / r["entry_open"] - 1


def mean_sd(xs: list[float]) -> tuple:
    n = len(xs)
    if n < 2:
        return (xs[0] if xs else None), None
    m = sum(xs) / n
    return m, math.sqrt(sum((x - m) ** 2 for x in xs) / (n - 1))


def welch(a: list[float], b: list[float]):
    ma, sa = mean_sd(a)
    mb, sb = mean_sd(b)
    if sa is None or sb is None:
        return None
    se = math.sqrt(sa * sa / len(a) + sb * sb / len(b))
    return (ma - mb) / se if se > 0 else None


def day_of(t: int) -> str:
    return datetime.fromtimestamp(t / 1000, UTC).strftime("%Y-%m-%d")


def group(rows: list[dict], key, notional: float) -> dict:
    g: dict = defaultdict(list)
    for r in rows:
        g[key(r)].append(r)
    out = {}
    for k in sorted(g, key=str):
        xs = [r["ret_p"] for r in g[k]]
        m, t = c.mean_t(xs)
        out[str(k)] = {"n": len(xs), "mean_pct": round(100 * m, 3) if m is not None else None,
                       "t": round(t, 2) if t is not None else None,
                       "usd_at_notional": round(notional * sum(xs), 2),
                       "before_costs_mean_pct": round(100 * sum(r["gross"] for r in g[k]) / len(xs), 3)}
    return out


def band(x, edges: list[float], labels: list[str]) -> str:
    for e, lab in zip(edges, labels):
        if x < e:
            return lab
    return labels[-1]


def phase_sim() -> None:
    data = rgz("signals.json.gz")
    sigs = data["signals"]
    filled = [r for r in sigs if r["status"] == "fill" and r.get("exit_kind") in ("stop", "horizon")]
    for r in filled:
        r["ret_p"], r["ret_s"], r["gross"] = ret(r, "p"), ret(r, "s"), gross(r)
        r["day"] = day_of(r["E"])
    casc = sorted([r for r in filled if r["arm"] == "cascade"], key=lambda r: (r["E"], r["oi_chg"]))
    rev = [r for r in filled if r["arm"] == "reversal"]
    book, last_x = [], -1
    for r in casc:
        if r["E"] > last_x:
            book.append(r)
            last_x = r["X"]
    bank, notional = P["bank_usd"], P["notional_usd"]
    rets = [r["ret_p"] for r in book]
    m_book, t_book = c.clustered_t(rets, [r["day"] for r in book]) if len(book) >= 2 else (None, None)
    m_simple, sd_book = mean_sd(rets)
    lev = P["leverage"] if (m_book is not None and m_book > 0) else 1

    def pnl(r, which):
        if lev > 1 and r["liq_" + which]:
            return -bank
        return lev * bank * r["ret_" + which]

    for r in book:
        r["pnl_p"], r["pnl_s"] = pnl(r, "p"), pnl(r, "s")
    tot_p, tot_s = sum(r["pnl_p"] for r in book), sum(r["pnl_s"] for r in book)
    by_day, by_sym = defaultdict(float), defaultdict(float)
    for r in book:
        by_day[r["day"]] += r["pnl_p"]
        by_sym[r["sym"]] += r["pnl_p"]
    best_day = max(by_day.items(), key=lambda kv: kv[1]) if by_day else (None, 0.0)
    best_sym = max(by_sym.items(), key=lambda kv: kv[1]) if by_sym else (None, 0.0)
    wo = min(tot_p - max(0.0, best_day[1]), tot_p - max(0.0, best_sym[1]))
    mc, _ = mean_sd([r["ret_p"] for r in casc])
    mr, _ = mean_sd([r["ret_p"] for r in rev])
    gap = (mc - mr) if (mc is not None and mr is not None) else 0.0
    units = len({r["day"] for r in book})
    pct = lambda usd: 100 * usd / bank / MONTHS   # noqa: E731
    worst_day = min(by_day.items(), key=lambda kv: kv[1]) if by_day else (None, 0.0)
    metrics = {
        "units": units, "t": t_book if t_book is not None else 0.0,
        "pct_month": pct(tot_p), "stress_pct_month": pct(tot_s), "pct_month_without_best": pct(wo),
        "gap_vs_reversal": gap,
        "usd_month": tot_p / MONTHS, "stress_usd_month": tot_s / MONTHS, "bank_usd": bank,
        "leverage_used": lev, "book_positions": len(book),
        "book_mean_ret_pct": 100 * m_simple if m_simple is not None else None,
        "book_sd_ret_pct": 100 * sd_book if sd_book is not None else None,
        "book_before_costs_mean_pct": 100 * sum(r["gross"] for r in book) / len(book) if book else None,
        "book_stress_mean_ret_pct": 100 * sum(r["ret_s"] for r in book) / len(book) if book else None,
        "book_liquidations": sum(1 for r in book if r["liq_p"]),
        "book_stops": sum(1 for r in book if r["exit_kind"] == "stop"),
        "cascade_positions": len(casc), "reversal_positions": len(rev),
        "cascade_mean_ret_pct": 100 * mc if mc is not None else None,
        "reversal_mean_ret_pct": 100 * mr if mr is not None else None,
        "welch_t_cascade_vs_reversal": welch([r["ret_p"] for r in casc], [r["ret_p"] for r in rev]),
        "events_a_month_book": len(book) / MONTHS, "events_a_month_cascade": len(casc) / MONTHS,
        "dates_a_month_cascade": len({r["day"] for r in casc}) / MONTHS,
        "worst_position_usd": min((r["pnl_p"] for r in book), default=None),
        "worst_day_usd": worst_day[1], "best_day_usd": best_day[1], "best_symbol_usd": best_sym[1],
        "capacity_median_usd": sorted(r["cap_usd"] for r in book)[len(book) // 2] if book else None,
        "exposure_mean_4h_pct": 100 * data["exposure"]["mean"] if data["exposure"]["mean"] is not None else None,
    }
    spreads = sorted(r["spread"] for r in casc if r.get("spread") is not None)
    info = {
        "worst_day": worst_day[0], "best_day": best_day[0], "best_symbol": best_sym[0],
        "signals_by_status": dict(Counter(r["status"] for r in sigs)),
        "signals_by_arm": dict(Counter(r["arm"] for r in sigs)),
        "filled_by_arm": dict(Counter(r["arm"] for r in filled)),
        "unresolved": sum(1 for r in sigs if r.get("exit_kind") == "unresolved"),
        "entry_spread_median_pct": 100 * spreads[len(spreads) // 2] if spreads else None,
        "costs_book_usd_at_leverage": {
            "fees": round(lev * bank * P["fee_side"] * sum(1 + r["exit"] / r["entry"] for r in book), 2),
            "funding": round(lev * bank * sum(r.get("funding", 0.0) for r in book), 2),
            "slippage_vs_open": round(lev * bank * sum((r["entry"] / r["entry_open"] - 1)
                                                       + (r["exit_raw"] - r["exit"]) / r["entry"] for r in book), 2)},
        "book_usd_by_year": {}, "diagnosis": {},
    }
    yr = lambda r: f"{int(r['day'][:4]) - (1 if int(r['day'][5:7]) < 11 else 0)}-11..{int(r['day'][:4]) + (0 if int(r['day'][5:7]) < 11 else 1)}-10"  # noqa: E501,E731
    for r in book:
        info["book_usd_by_year"][yr(r)] = round(info["book_usd_by_year"].get(yr(r), 0.0) + r["pnl_p"], 2)
    keys = {
        "symbol": lambda r: r["sym"], "year": yr,
        "utc_hours": lambda r: band((r["T"] // 3_600_000) % 24, [8, 16, 24], ["00-08", "08-16", "16-24"]),
        "fall_sigmas": lambda r: band(-r["z"], [5, 6, 8, 1e9], ["4-5", "5-6", "6-8", ">=8"]),
        "oi_fall": lambda r: band(-(r["oi_chg"] or 0), [0.0, 0.02, 0.04, 0.08, 9], ["oi_up", "0-2%", "2-4%", "4-8%", ">=8%"]),
        "exit": lambda r: ("liquidated" if r["liq_p"] else r["exit_kind"]),
        "breadth": lambda r: band(r["breadth"], [2, 5, 1e9], ["1", "2-4", ">=5"]),
    }
    for name, arm in (("book", book), ("cascade", casc), ("reversal", rev)):
        info["diagnosis"][name] = {k: group(arm, f, notional) for k, f in keys.items()}
    cols = ["sym", "day", "T", "z", "oi_chg", "exit_kind", "entry", "exit", "ret_p", "ret_s", "gross", "funding",
            "liq_p", "pnl_p", "breadth", "mae"]
    srt = sorted(book, key=lambda r: r["pnl_p"])
    info["worst10"] = [{k: (iso(r[k]) if k == "T" else r.get(k)) for k in cols} for r in srt[:10]]
    info["best10"] = [{k: (iso(r[k]) if k == "T" else r.get(k)) for k in cols} for r in srt[::-1][:10]]
    wgz("book.json.gz", [{k: (iso(r[k]) if k == "T" else r.get(k)) for k in cols} for r in book])
    out = {"metrics": {k: (round(v, 6) if isinstance(v, float) else v) for k, v in metrics.items()},
           "info": info, "coverage": data["coverage"], "params_sha256": c.sha256(HERE / "params.json")}
    c.write_json(HERE / "results.json", out)
    print(json.dumps(out["metrics"], indent=1))


if __name__ == "__main__":
    {"universe": phase_universe, "klines": phase_klines, "signals": phase_signals, "sim": phase_sim}[sys.argv[1]]()
