"""Development screen S = 40: price flows around funding settlements on liquid Binance perps. Director, 2026-12-07.
Rules: PROTOCOL.md; numbers: params.json; gates: gates.json. Never counts toward any bar.

    --run screens 2026-12-07-funding-settlement/screen.py universe   # 1d bars of every USDT perp -> monthly top 50
    --run screens 2026-12-07-funding-settlement/screen.py events     # settled funding of the universe -> events
    --run screens 2026-12-07-funding-settlement/screen.py klines     # 1m bars around every event (resumable)
    --run screens 2026-12-07-funding-settlement/screen.py trades     # each event's trade, placebo and drift
    --run screens 2026-12-07-funding-settlement/screen.py sim        # the book -> results.json

Downloads are cached under logs/ (git-ignored). A phase that reaches its own deadline exits 3: rerun the same line.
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

HERE = c.ROOT / "screens" / "2026-12-07-funding-settlement"
WORK = HERE / "work"
LOGS = c.ROOT / "logs" / "screen-2026-12-07-funding-settlement"
P = json.loads((HERE / "params.json").read_text())
S3H = "s3-ap-northeast-1.amazonaws.com"
S3 = f"https://{S3H}/data.binance.vision"
BV = "https://data.binance.vision"
c.set_rate(S3H, 40.0)   # AWS S3 publishes >= 5,500 GET requests a second per prefix; 40/s is under 1% of it
UTC = timezone.utc
MIN = 60_000
HOUR = 3_600_000
DAY = 86_400_000
NAN = float("nan")
STARTED = time.monotonic()
DEADLINE_S = 17 * 60


def ms(s: str) -> int:
    return int(c.parse(s).timestamp() * 1000)


T_FIRST, T_LAST, T_END = ms(P["period_first_T"]), ms(P["period_last_T"]), ms(P["period_end"])
MONTHS_N = P["period_days"] / P["month_days"]
TH = P["funding_threshold"]


def iso(t_ms: int) -> str:
    return c.iso(t_ms / 1000)


def month_add(ym: str, k: int) -> str:
    m0 = int(ym[:4]) * 12 + int(ym[5:7]) - 1 + k
    return f"{m0 // 12:04d}-{m0 % 12 + 1:02d}"


def month_ms(ym: str) -> int:
    return int(datetime(int(ym[:4]), int(ym[5:7]), 1, tzinfo=UTC).timestamp() * 1000)


def month_of(t_ms: int) -> str:
    return datetime.fromtimestamp(t_ms / 1000, UTC).strftime("%Y-%m")


def day_of(t_ms: int) -> str:
    return datetime.fromtimestamp(t_ms / 1000, UTC).strftime("%Y-%m-%d")


def months_between(a: str, b: str) -> list[str]:
    out, m = [], a
    while m <= b:
        out.append(m)
        m = month_add(m, 1)
    return out


TEST_MONTHS = months_between(P["first_month"], P["last_month"])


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
        data = None
        for attempt in range(4):
            try:   # symbol names may hold non-ASCII characters: percent-encode the path
                data = c._send(urllib.request.Request(f"{base}/{urllib.parse.quote(path, safe='/')}",
                                                      headers=c.HEADERS))
                break
            except urllib.error.HTTPError as e:
                if e.code == 404:
                    miss.parent.mkdir(parents=True, exist_ok=True)
                    miss.write_text("")
                    return None
                if e.code == 403 and base == S3:
                    break
                raise
            except c.Transient:
                if attempt == 3:
                    raise
                time.sleep(2 * (attempt + 1))
        if data is None:
            continue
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


def dpath(s: str, m: str) -> str:
    return f"data/futures/um/monthly/klines/{s}/1d/{s}-1d-{m}.zip"


def fpath(s: str, m: str) -> str:
    return f"data/futures/um/monthly/fundingRate/{s}/{s}-fundingRate-{m}.zip"


def wgz(name: str, obj) -> None:
    (WORK / name).parent.mkdir(parents=True, exist_ok=True)
    tmp = WORK / (name + ".part")
    tmp.write_bytes(gzip.compress(json.dumps(obj, separators=(",", ":")).encode(), 6))
    tmp.replace(WORK / name)


def rgz(name: str):
    return json.loads(gzip.decompress((WORK / name).read_bytes()))


def pmap(fn, jobs, threads: int):
    with ThreadPoolExecutor(threads) as ex:
        return list(ex.map(fn, jobs))


# ---------------------------------------------------------------- phase: universe (rule 1)

def phase_universe() -> None:
    syms = [s for s in s3_dirs("data/futures/um/monthly/klines/")
            if s.endswith("USDT") and "_" not in s and s not in P["exclude_symbols"]]
    rank_months = {m: month_add(m, -1) for m in TEST_MONTHS}
    jobs = [(s, m) for m in sorted(set(rank_months.values())) for s in syms]

    def one(j):
        s, m = j
        if late():
            return s, m, "late"
        d = fetch(dpath(s, m))
        if d is None:
            return s, m, None
        rows = csv_rows(d)
        return s, m, (sum(float(r[7]) for r in rows) if rows else None)

    got = pmap(one, jobs, 32)
    if any(v == "late" for _, _, v in got):
        print("deadline reached; rerun `screen.py universe`")
        sys.exit(3)
    vol: dict = defaultdict(dict)
    for s, m, v in got:
        if v is not None:
            vol[m][s] = v
    uni = {}
    for m, rm in rank_months.items():
        ranked = sorted(vol[rm].items(), key=lambda kv: (-kv[1], kv[0]))
        uni[m] = [{"symbol": s, "quote_volume_prev_month": round(v)} for s, v in ranked[:P["universe_size"]]]
    c.write_json(WORK / "universe.json", {"symbols_listed": len(syms), "rank_months": rank_months,
                                         "symbols_with_bar": {m: len(v) for m, v in sorted(vol.items())},
                                         "universe": uni})
    print("months", len(uni), "distinct symbols", len({e["symbol"] for m in uni for e in uni[m]}))


def universe() -> dict:
    return c.read_json(WORK / "universe.json")["universe"]


# ---------------------------------------------------------------- phase: events (rules 2-3)

def funding_rows(s: str, m: str) -> list[tuple[int, float, float]]:
    """(settlement time rounded to the minute, interval hours, rate) of one symbol-month."""
    d = fetch(fpath(s, m))
    out = []
    if d is None:
        return out
    for r in csv_rows(d):
        try:
            t = int(round(int(r[0]) / MIN)) * MIN
            out.append((t, float(r[1]), float(r[2])))
        except (ValueError, IndexError):
            continue
    return sorted(out)


def phase_events() -> None:
    uni = universe()
    jobs = [(e["symbol"], m) for m in TEST_MONTHS for e in uni[m]]
    # the funding of the month after too: a position's funding is summed over its hold (rule 9)
    extra = [(s, month_add(m, 1)) for s, m in jobs if month_add(m, 1) <= P["last_month"]]

    def one(j):
        if late():
            return j, "late"
        return j, funding_rows(*j)

    got = dict(pmap(one, sorted(set(jobs) | set(extra)), 32))
    if any(v == "late" for v in got.values()):
        print("deadline reached; rerun `screen.py events`")
        sys.exit(3)
    events, settlements, no_file = [], 0, 0
    for s, m in jobs:
        rows = got[(s, m)]
        if not rows:
            no_file += 1
        for t, h, f in rows:
            if not (T_FIRST <= t <= T_LAST) or month_of(t) != m:
                continue
            settlements += 1
            if abs(f) >= TH:
                events.append({"sym": s, "T": t, "f": f, "h": h})
    events.sort(key=lambda e: (e["T"], -abs(e["f"]), e["sym"]))
    fund = defaultdict(list)    # every settled rate of the symbols with an event, for funding during holds
    ev_syms = {e["sym"] for e in events}
    for (s, m), rows in got.items():
        if s in ev_syms:
            fund[s] += [[t, f] for t, h, f in rows]
    wgz("events.json.gz", {"events": events, "funding": {s: sorted(v) for s, v in fund.items()},
                           "universe_symbol_months": len(jobs), "symbol_months_without_funding_file": no_file,
                           "settlements_in_universe": settlements})
    print("universe symbol-months", len(jobs), "settlements", settlements, "events", len(events),
          "settlement times", len({e["T"] for e in events}), "dates", len({day_of(e["T"]) for e in events}))


# ---------------------------------------------------------------- phase: klines

def windows(e: dict) -> list[tuple[int, int]]:
    """Time spans (ms) whose bars one event needs: the drift, the trade with its exit search and the information
    exits, and the mid-interval placebo when the interval is long enough (rules 4-8, 12)."""
    T, h = e["T"], e["h"]
    last = max(P["exit_offset_min"] + P["exit_search_min"], max(P["info_exit_offsets_min"])) + 2
    out = [(T - (P["pre_window_min"] + 2) * MIN, T + last * MIN)]
    if h >= P["placebo_min_interval_h"]:
        Tp = T + int(h * HOUR / 2)
        out.append((Tp - 2 * MIN, Tp + (P["exit_offset_min"] + P["exit_search_min"] + 2) * MIN))
    return out


def needed_months(events: list[dict]) -> dict[str, set]:
    need: dict = defaultdict(set)
    for e in events:
        for a, b in windows(e):
            need[e["sym"]] |= {month_of(a), month_of(b)}
    return need


def phase_klines() -> None:
    events = rgz("events.json.gz")["events"]
    need = needed_months(events)
    jobs = sorted(kpath(s, m) for s, ms_ in need.items() for m in ms_ if m <= P["last_month"])
    todo = [p for p in jobs if not (LOGS / p).exists() and not (LOGS / (p + ".404")).exists()]
    print("files", len(jobs), "to fetch", len(todo), flush=True)

    def one(p):
        if late():
            return None
        return fetch(p) is not None

    got = pmap(one, todo, 12)
    if any(g is None for g in got):
        print("deadline reached; rerun `screen.py klines`")
        sys.exit(3)
    missing = [p for p in jobs if (LOGS / (p + ".404")).exists()]
    c.write_json(WORK / "klines.json", {"files": len(jobs), "missing": missing})
    print("done; missing", len(missing))


# ---------------------------------------------------------------- phase: trades (rules 4-11)

class Bars:
    """1-minute bars of one symbol over whole months, indexed by minute from `base`."""

    def __init__(self, s: str, months: list[str], load: set | None = None):
        """months: the span the arrays cover (sorted); load: the months actually read (all of them if None)."""
        self.base = month_ms(months[0])
        self.n = (month_ms(month_add(months[-1], 1)) - self.base) // MIN
        n = self.n
        self.O, self.H, self.L, self.C = (array("d", [NAN]) * n for _ in range(4))
        self.V, self.QV, self.TB, self.TQ = (array("d", [NAN]) * n for _ in range(4))
        self.months_found = 0
        for m in months:
            if load is not None and m not in load:
                continue
            d = fetch(kpath(s, m)) if m <= P["last_month"] else None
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

    def ok(self, i: int) -> bool:
        return 0 <= i < self.n and self.O[i] == self.O[i]

    def price(self, t_ms: int) -> float:
        """P(x): the close of the bar opening at x - 1 minute."""
        i = self.idx(t_ms) - 1
        return self.C[i] if 0 <= i < self.n else NAN

    def taker_quote(self, i: int, d: int) -> float:
        """Quote volume of the takers on side d in bar i: buyers (d = +1) or sellers (d = -1)."""
        if not self.ok(i):
            return NAN
        return self.TQ[i] if d > 0 else self.QV[i] - self.TQ[i]

    def vwap(self, i: int, d: int) -> float:
        """Average price paid by the takers on side d in bar i (NaN when that side has no takers)."""
        if not self.ok(i):
            return NAN
        if d > 0:
            v, q = self.TB[i], self.TQ[i]
        else:
            v, q = self.V[i] - self.TB[i], self.QV[i] - self.TQ[i]
        return q / v if v > 0 and q > 0 else NAN


def trade(b: Bars, T: int, d: int, fund: list) -> dict:
    """Rules 4-9 for a decision at T (the settlement minute, or the placebo's) on side d (+1 long, -1 short)."""
    i_dec = b.idx(T)
    i0 = b.idx(T + P["entry_offset_min"] * MIN)
    if not b.ok(i_dec) or not b.ok(i0):
        return {"status": "no_bar"}
    cap = P["max_share_of_minute"] * b.taker_quote(i_dec, d)
    notional = min(P["notional_max_usd"], cap) if cap == cap else 0.0
    if notional < P["min_notional_usd"]:
        return {"status": "thin", "cap_usd": round(cap, 2) if cap == cap else None}
    entry = b.vwap(i0, d)
    if entry != entry or entry <= 0:
        return {"status": "no_bar"}
    ix = None
    for k in range(P["exit_search_min"] + 1):
        i = b.idx(T + (P["exit_offset_min"] + k) * MIN)
        if b.ok(i):
            ix = i
            break
    if ix is None:
        return {"status": "unresolved", "notional": notional}
    x = b.vwap(ix, -d)
    if x != x or x <= 0:           # nobody took the exit side in that minute: the minute's worst trade price
        x = b.L[ix] if d > 0 else b.H[ix]
    entry_s = b.H[i0] if d > 0 else b.L[i0]
    exit_s = b.L[ix] if d > 0 else b.H[ix]
    E, X = b.base + i0 * MIN, b.base + ix * MIN
    lev, mm = P["leverage"], P["maint_margin"]

    def liq_level(e):
        return e * (1 - 1 / lev) / (1 - mm) if d > 0 else e * (1 + 1 / lev) / (1 + mm)

    path = range(i0 + 1, ix + 1)
    if d > 0:
        worst = min((b.L[i] for i in path if b.L[i] == b.L[i]), default=exit_s)
        liq_p, liq_s = worst <= liq_level(entry), worst <= liq_level(entry_s)
    else:
        worst = max((b.H[i] for i in path if b.H[i] == b.H[i]), default=exit_s)
        liq_p, liq_s = worst >= liq_level(entry), worst >= liq_level(entry_s)
    fsum = sum(f for t, f in fund if E < t <= X)
    out = {"status": "fill", "E": E, "X": X, "entry": entry, "exit": x, "entry_s": entry_s, "exit_s": exit_s,
           "entry_open": b.O[i0], "exit_open": b.O[ix], "liq_p": liq_p, "liq_s": liq_s,
           "mae": d * (worst / entry - 1), "funding": fsum, "notional": notional, "cap_usd": round(cap, 2),
           "spread": ((b.vwap(i0, 1) - b.vwap(i0, -1)) / b.C[i0]) if (b.vwap(i0, 1) == b.vwap(i0, 1)
                                                                       and b.vwap(i0, -1) == b.vwap(i0, -1)) else None}
    return out


def info_exit(b: Bars, T: int, d: int, entry: float, k_min: int) -> float | None:
    """Information only: the unlevered net return had the position exited in the bar opening at T + k minutes."""
    i = b.idx(T + k_min * MIN)
    if not b.ok(i):
        return None
    x = b.vwap(i, -d)
    if x != x or x <= 0:
        return None
    return ret_of(d, entry, x, 0.0)


def ret_of(d: int, e: float, x: float, fsum: float) -> float:
    """Rule 9: unlevered net return of a position on side d entered at e and exited at x."""
    fee = P["fee_side"] * (1 + x / e)
    return (x / e - 1 - fee - fsum) if d > 0 else (1 - x / e - fee + fsum)


def phase_trades() -> None:
    ev = rgz("events.json.gz")
    events, fund_all = ev["events"], ev["funding"]
    need = needed_months(events)
    by_sym: dict = defaultdict(list)
    for e in events:
        by_sym[e["sym"]].append(e)
    code = c.sha256(HERE / "screen.py")[:12]   # checkpoints written by another version of this script are not reused
    rows, coverage = [], {}
    for s in sorted(by_sym):
        ck = f"syms-{code}/{s}.json.gz"
        if (WORK / ck).exists():
            done = rgz(ck)
            rows += done["rows"]
            coverage[s] = done["coverage"]
            continue
        if late():
            print("deadline reached between symbols; rerun `screen.py trades`")
            sys.exit(3)
        months = months_between(min(need[s]), max(need[s]))
        b = Bars(s, months, load=need[s])
        fund = [(t, f) for t, f in fund_all.get(s, [])]
        s_rows = []
        for e in by_sym[s]:
            T, f, h = e["T"], e["f"], e["h"]
            d = 1 if f > 0 else -1
            r = {"sym": s, "T": T, "f": f, "h": h, "d": d, **trade(b, T, d, fund)}
            p1, p0 = b.price(T), b.price(T - P["pre_window_min"] * MIN)
            r["pre_drift"] = d * math.log(p1 / p0) if (p1 == p1 and p0 == p0 and p1 > 0 and p0 > 0) else None
            if r["status"] == "fill":
                r["info"] = {str(k): (info_exit(b, T, d, r["entry"], k)
                                      if not (k >= 60 and h < 2) else None) for k in P["info_exit_offsets_min"]}
            if h >= P["placebo_min_interval_h"]:
                Tp = T + int(h * HOUR / 2)
                pl = trade(b, Tp, d, fund)
                r["placebo"] = {k: pl.get(k) for k in ("status", "entry", "exit", "entry_s", "exit_s", "funding",
                                                       "entry_open", "exit_open", "notional")}
            s_rows.append(r)
        coverage[s] = {"events": len(by_sym[s]), "months": len(need[s]), "months_found": b.months_found,
                       "status": dict(Counter(r["status"] for r in s_rows))}
        wgz(ck, {"rows": s_rows, "coverage": coverage[s]})
        rows += s_rows
        print(s, coverage[s], "rows so far", len(rows), flush=True)
        del b
    wgz("trades.json.gz", {"rows": rows, "coverage": coverage})
    print("trades", len(rows), Counter(r["status"] for r in rows))


# ---------------------------------------------------------------- phase: sim (rules 10-17)

def mean_sd(xs: list[float]) -> tuple:
    n = len(xs)
    if n < 2:
        return (xs[0] if xs else None), None
    m = sum(xs) / n
    return m, math.sqrt(sum((x - m) ** 2 for x in xs) / (n - 1))


def band(x, edges: list[float], labels: list[str]) -> str:
    for e, lab in zip(edges, labels):
        if x < e:
            return lab
    return labels[-1]


def group(rows: list[dict], key) -> dict:
    g: dict = defaultdict(list)
    for r in rows:
        g[key(r)].append(r)
    out = {}
    for k in sorted(g, key=str):
        xs = [r["ret_p"] for r in g[k]]
        m, t = c.clustered_t(xs, [r["day"] for r in g[k]])
        out[str(k)] = {"n": len(xs), "mean_pct": round(100 * m, 4) if m is not None else None,
                       "t": round(t, 2) if t is not None else None,
                       "usd_book": round(sum(r.get("pnl_p", 0.0) for r in g[k]), 2),
                       "before_costs_mean_pct": round(100 * sum(r["gross"] for r in g[k]) / len(xs), 4)}
    return out


def phase_sim() -> None:
    data = rgz("trades.json.gz")
    rows = data["rows"]
    res = [r for r in rows if r["status"] == "fill"]
    for r in res:
        d = r["d"]
        r["ret_p"] = ret_of(d, r["entry"], r["exit"], r["funding"])
        r["ret_s"] = ret_of(d, r["entry_s"], r["exit_s"], r["funding"])
        r["gross"] = d * (r["exit_open"] / r["entry_open"] - 1)
        r["day"] = day_of(r["T"])
    # the book (rule 10): at each settlement time the filled events with the largest |rate|, at most `slots`
    by_T: dict = defaultdict(list)
    for r in res:
        by_T[r["T"]].append(r)
    book = []
    for T in sorted(by_T):
        book += sorted(by_T[T], key=lambda r: (-abs(r["f"]), r["sym"]))[:P["slots"]]
    bank, lev_p = P["bank_usd"], P["leverage"]
    rets = [r["ret_p"] for r in book]
    m_book, t_book = c.clustered_t(rets, [r["day"] for r in book]) if len(book) >= 2 else (None, None)
    m_simple, sd_book = mean_sd(rets)
    lev = lev_p if (m_book is not None and m_book > 0) else 1      # rule 13: unlevered first

    def pnl(r, which):
        margin = r["notional"] / lev_p
        if lev > 1 and r["liq_" + which]:
            return -margin
        return (r["notional"] if lev > 1 else margin) * r["ret_" + which]

    for r in book:
        r["pnl_p"], r["pnl_s"] = pnl(r, "p"), pnl(r, "s")
    tot_p, tot_s = sum(r["pnl_p"] for r in book), sum(r["pnl_s"] for r in book)
    by_day, by_sym = defaultdict(float), defaultdict(float)
    for r in book:
        by_day[r["day"]] += r["pnl_p"]
        by_sym[r["sym"]] += r["pnl_p"]
    best_day = max(by_day.items(), key=lambda kv: kv[1]) if by_day else (None, 0.0)
    best_sym = max(by_sym.items(), key=lambda kv: kv[1]) if by_sym else (None, 0.0)
    worst_day = min(by_day.items(), key=lambda kv: kv[1]) if by_day else (None, 0.0)
    wo = min(tot_p - max(0.0, best_day[1]), tot_p - max(0.0, best_sym[1]))
    pct = lambda usd: 100 * usd / bank / MONTHS_N   # noqa: E731
    # the placebo gate (rule 15): every filled event with a long interval and a filled placebo, uncapped
    pairs = [r for r in res if r.get("placebo") and r["placebo"]["status"] == "fill"]
    for r in pairs:
        pl = r["placebo"]
        r["ret_pl"] = ret_of(r["d"], pl["entry"], pl["exit"], pl["funding"])
    diffs = [r["ret_p"] - r["ret_pl"] for r in pairs]
    gap, gap_t = c.clustered_t(diffs, [r["day"] for r in pairs]) if len(pairs) >= 2 else (None, None)
    m_set, _ = mean_sd([r["ret_p"] for r in pairs])
    m_pl, _ = mean_sd([r["ret_pl"] for r in pairs])
    drifts = [r for r in rows if r.get("pre_drift") is not None]
    m_drift, t_drift = c.clustered_t([r["pre_drift"] for r in drifts], [day_of(r["T"]) for r in drifts]) \
        if len(drifts) >= 2 else (None, None)
    m_all, t_all = c.clustered_t([r["ret_p"] for r in res], [r["day"] for r in res]) if len(res) >= 2 else (None, None)
    units = len({r["day"] for r in book})
    metrics = {
        "units": units, "t": t_book if t_book is not None else 0.0,
        "pct_month": pct(tot_p), "stress_pct_month": pct(tot_s), "pct_month_without_best": pct(wo),
        "gap_vs_midinterval": gap if gap is not None else 0.0,
        "usd_month": tot_p / MONTHS_N, "stress_usd_month": tot_s / MONTHS_N, "bank_usd": bank,
        "leverage_used": lev, "book_positions": len(book),
        "book_mean_ret_pct": 100 * m_simple if m_simple is not None else None,
        "book_sd_ret_pct": 100 * sd_book if sd_book is not None else None,
        "book_before_costs_mean_pct": 100 * sum(r["gross"] for r in book) / len(book) if book else None,
        "book_stress_mean_ret_pct": 100 * sum(r["ret_s"] for r in book) / len(book) if book else None,
        "book_liquidations": sum(1 for r in book if r["liq_p"]),
        "book_notional_mean_usd": sum(r["notional"] for r in book) / len(book) if book else None,
        "all_events_filled": len(res), "all_events_mean_ret_pct": 100 * m_all if m_all is not None else None,
        "all_events_t": t_all,
        "placebo_pairs": len(pairs), "settlement_mean_ret_pct": 100 * m_set if m_set is not None else None,
        "placebo_mean_ret_pct": 100 * m_pl if m_pl is not None else None, "gap_t": gap_t,
        "pre_drift_mean_pct": 100 * m_drift if m_drift is not None else None, "pre_drift_t": t_drift,
        "pre_drift_events": len(drifts),
        "positions_a_month_book": len(book) / MONTHS_N, "events_a_month": len(rows) / MONTHS_N,
        "worst_position_usd": min((r["pnl_p"] for r in book), default=None),
        "worst_day_usd": worst_day[1], "best_day_usd": best_day[1], "best_symbol_usd": best_sym[1],
        "capacity_median_usd": sorted(r["cap_usd"] for r in book)[len(book) // 2] if book else None,
    }
    spreads = sorted(r["spread"] for r in book if r.get("spread") is not None)
    info = {
        "worst_day": worst_day[0], "best_day": best_day[0], "best_symbol": best_sym[0],
        "events_by_status": dict(Counter(r["status"] for r in rows)),
        "entry_spread_median_pct": 100 * spreads[len(spreads) // 2] if spreads else None,
        "costs_book_usd": {
            "fees": round(sum((r["notional"] if lev > 1 else r["notional"] / lev_p) * P["fee_side"]
                              * (1 + r["exit"] / r["entry"]) for r in book), 2),
            "funding": round(sum((r["notional"] if lev > 1 else r["notional"] / lev_p) * r["d"] * -r["funding"]
                                 for r in book), 2)},
        "info_exits_book_mean_pct": {}, "diagnosis": {},
    }
    for k in P["info_exit_offsets_min"]:
        xs = [r["info"][str(k)] for r in book if r.get("info", {}).get(str(k)) is not None]
        m, t = c.clustered_t(xs, [r["day"] for r in book if r.get("info", {}).get(str(k)) is not None]) \
            if len(xs) >= 2 else (None, None)
        info["info_exits_book_mean_pct"][str(k)] = {"n": len(xs), "mean_pct": 100 * m if m is not None else None,
                                                     "t": t}
    keys = {
        "year": lambda r: r["day"][:4],
        "interval_h": lambda r: str(int(r["h"])) if r["h"] == int(r["h"]) else str(r["h"]),
        "abs_rate": lambda r: band(abs(r["f"]), [0.002, 0.005, 9], ["0.10-0.20%", "0.20-0.50%", ">=0.50%"]),
        "side": lambda r: "long" if r["d"] > 0 else "short",
        "symbol": lambda r: r["sym"],
        "utc_hour": lambda r: f"{(r['T'] // HOUR) % 24:02d}",
        "liquidated": lambda r: bool(r["liq_p"]),
    }
    for name, arm in (("book", book), ("all_filled", res)):
        info["diagnosis"][name] = {k: group(arm, f) for k, f in keys.items()}
    cols = ["sym", "day", "T", "f", "h", "d", "entry", "exit", "notional", "ret_p", "ret_s", "gross", "funding",
            "liq_p", "pnl_p", "mae", "pre_drift"]
    srt = sorted(book, key=lambda r: r["pnl_p"])
    info["worst10"] = [{k: (iso(r[k]) if k == "T" else r.get(k)) for k in cols} for r in srt[:10]]
    info["best10"] = [{k: (iso(r[k]) if k == "T" else r.get(k)) for k in cols} for r in srt[::-1][:10]]
    wgz("book.json.gz", [{k: (iso(r[k]) if k == "T" else r.get(k)) for k in cols} for r in book])
    out = {"metrics": {k: (round(v, 6) if isinstance(v, float) else v) for k, v in metrics.items()},
           "info": info, "coverage": data["coverage"], "params_sha256": c.sha256(HERE / "params.json")}
    c.write_json(HERE / "results.json", out)
    print(json.dumps(out["metrics"], indent=1))


if __name__ == "__main__":
    {"universe": phase_universe, "events": phase_events, "klines": phase_klines, "trades": phase_trades,
     "sim": phase_sim}[sys.argv[1]]()
