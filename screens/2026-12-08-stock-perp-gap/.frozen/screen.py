"""Development screen S = 42: Binance stock perps against their own stock during US hours. Director, 2026-12-08.
Rules: PROTOCOL.md; numbers: params.json; gates: gates.json. Never counts toward any bar.

    --run screens 2026-12-08-stock-perp-gap/screen.py premium   # 1m premium index of every symbol -> signals (resumable)
    --run screens 2026-12-08-stock-perp-gap/screen.py klines    # 1m bars and funding of the symbol-months with a signal
    --run screens 2026-12-08-stock-perp-gap/screen.py trades    # each signal's trade (resumable)
    --run screens 2026-12-08-stock-perp-gap/screen.py sim       # the book -> results.json

Downloads are cached under logs/ (git-ignored). A phase that reaches its own deadline exits 3: rerun the same line.
"""
from __future__ import annotations

import bisect
import csv
import gzip
import io
import json
import math
import sys
import time
import urllib.error
import urllib.parse
import urllib.request
import zipfile
from array import array
from collections import Counter, defaultdict, deque
from concurrent.futures import ThreadPoolExecutor
from datetime import date, datetime, timedelta, timezone

from lab import common as c

HERE = c.ROOT / "screens" / "2026-12-08-stock-perp-gap"
WORK = HERE / "work"
LOGS = c.ROOT / "logs" / "screen-2026-12-08-stock-perp-gap"
SNAP = c.ROOT / "screens" / "2026-11-22-news-shorts" / "notes" / "binance_equity_perps_20261122.json"
P = json.loads((HERE / "params.json").read_text())
S3H = "s3-ap-northeast-1.amazonaws.com"
S3 = f"https://{S3H}/data.binance.vision"
BV = "https://data.binance.vision"
c.set_rate(S3H, 40.0)   # AWS S3 publishes >= 5,500 GET requests a second per prefix; 40/s is under 1% of it
UTC = timezone.utc
MIN = 60_000
HOUR = 3_600_000
NAN = float("nan")
STARTED = time.monotonic()
DEADLINE_S = 17 * 60
TH = P["theta"]
MONTHS_N = P["period_calendar_days"] / P["month_days"]
KEEP_FROM, KEEP_TO = 12 * 60, 22 * 60   # UTC minutes of the day kept from the 1-minute bars (sessions: 13:30-21:00)


def iso(t_ms: int) -> str:
    return c.iso(t_ms / 1000)


def month_add(ym: str, k: int) -> str:
    m0 = int(ym[:4]) * 12 + int(ym[5:7]) - 1 + k
    return f"{m0 // 12:04d}-{m0 % 12 + 1:02d}"


def month_ms(ym: str) -> int:
    return int(datetime(int(ym[:4]), int(ym[5:7]), 1, tzinfo=UTC).timestamp() * 1000)


def month_of(t_ms: int) -> str:
    return datetime.fromtimestamp(t_ms / 1000, UTC).strftime("%Y-%m")


def months_between(a: str, b: str) -> list[str]:
    out, m = [], a
    while m <= b:
        out.append(m)
        m = month_add(m, 1)
    return out


def late() -> bool:
    return time.monotonic() - STARTED > DEADLINE_S


# ---------------------------------------------------------------- calendar (rule 2)

def et_offset_h(day: str) -> int:
    return 4 if P["edt_first_day"] <= day <= P["edt_last_day"] else 5


def hm_ms(hm: str) -> int:
    return (int(hm[:2]) * 60 + int(hm[3:5])) * MIN


def sessions() -> list[tuple[str, int, int]]:
    """(ET date, open, close) in ms UTC of every US trading day from the lookback month's first day to the period's
    last day."""
    out, hol = [], set(P["nyse_holidays"])
    d, last = date.fromisoformat(P["lookback_month"] + "-01"), date.fromisoformat(P["period_last_day"])
    while d <= last:
        s = d.isoformat()
        if d.weekday() < 5 and s not in hol:
            mid = int(datetime(d.year, d.month, d.day, tzinfo=UTC).timestamp() * 1000) + et_offset_h(s) * HOUR
            close = P["nyse_early_closes"].get(s, P["session_close_et"])
            out.append((s, mid + hm_ms(P["session_open_et"]), mid + hm_ms(close)))
        d += timedelta(days=1)
    return out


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
            try:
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


def ppath(s: str, m: str) -> str:
    return f"data/futures/um/monthly/premiumIndexKlines/{s}/1m/{s}-1m-{m}.zip"


def kpath(s: str, m: str) -> str:
    return f"data/futures/um/monthly/klines/{s}/1m/{s}-1m-{m}.zip"


def fpath(s: str, m: str) -> str:
    return f"data/futures/um/monthly/fundingRate/{s}/{s}-fundingRate-{m}.zip"


CK = LOGS / "work"   # the large intermediate files (signals, trades, checkpoints): git-ignored; work/ keeps small ones


def wgz(name: str, obj, base=None) -> None:
    base = base or CK
    (base / name).parent.mkdir(parents=True, exist_ok=True)
    tmp = base / (name + ".part")
    tmp.write_bytes(gzip.compress(json.dumps(obj, separators=(",", ":")).encode(), 6))
    tmp.replace(base / name)


def rgz(name: str, base=None):
    return json.loads(gzip.decompress(((base or CK) / name).read_bytes()))


def pmap(fn, jobs, threads: int):
    with ThreadPoolExecutor(threads) as ex:
        return list(ex.map(fn, jobs))


def ms_time(r: list[str]) -> int:
    t = int(r[0])
    return t // 1000 if t > 10 ** 14 else t     # microseconds, if an archive ever switches


# ---------------------------------------------------------------- phase: premium (rules 1-5, 8)

def onboard() -> dict[str, str]:
    return {r["sym"]: r["onboard"] for r in json.loads(SNAP.read_text())}


def sym_months(ob: str) -> list[str]:
    """Rule 1: from the later of the onboard month and the lookback month, never before the onboard month."""
    return months_between(max(P["lookback_month"], ob[:7]), P["last_month"])


def first_decision_day(ob: str) -> str:
    return max(P["period_first_day"], (date.fromisoformat(ob) + timedelta(days=P["min_days_listed"])).isoformat())


def median(xs: list[float]) -> float:
    n = len(xs)
    return xs[n // 2] if n % 2 else (xs[n // 2 - 1] + xs[n // 2]) / 2


def exit_bar(closes: dict, t: int, d: int, L: float) -> tuple[int, str]:
    """Rule 8: the bar to exit in, and why."""
    for k in range(1, P["exit_horizon_min"] + 1):
        u = t + k * MIN
        pu = closes.get(u, NAN)
        if pu == pu and d * (pu - L) >= 0:
            return u + P["fill_delay_bars"] * MIN, "closed"
    return t + (P["fill_delay_bars"] + P["exit_horizon_min"]) * MIN, "horizon"


def find_signals(closes: dict, sess: list, first_day: str) -> tuple[list[dict], dict]:
    """Rules 4-5 and 8 on one symbol's premium closes {bar open ms: close}, walking every US-hours slot in order."""
    win: list[float] = []            # sorted closes present in the window
    q: deque = deque()               # the window's slots in order (NaN where the archive has no bar)
    a0, b0 = P["decide_from_min_after_open"] * MIN, P["decide_until_min_before_close"] * MIN
    sigs, st = [], Counter()
    for day, op, cl in sess:
        for t in range(op, cl, MIN):
            p = closes.get(t, NAN)
            tau = t + MIN
            if day >= first_day and op + a0 <= tau <= cl - b0:
                st["decision_minutes"] += 1
                p1 = closes.get(t - MIN, NAN)
                if p == p and p1 == p1:
                    st["with_both_closes"] += 1
                    if (p <= -TH and p1 <= -TH) or (p >= TH and p1 >= TH):
                        st["beyond_two"] += 1
                        if len(win) >= P["trailing_min_valid"]:
                            L = median(win)
                            d = 1 if p < 0 else -1
                            g = p - L
                            if d * g <= -TH:
                                xb, how = exit_bar(closes, t, d, L)
                                px = closes.get(xb - MIN, NAN)
                                sigs.append({"t": t, "day": day, "d": d, "p": p, "p1": p1, "L": L, "g": g,
                                             "xb": xb, "how": how, "px": px if px == px else None})
                        else:
                            st["beyond_two_without_level"] += 1
            q.append(p)                      # slot t joins the window only after its own decision
            if p == p:
                bisect.insort(win, p)
            if len(q) > P["trailing_minutes"]:
                old = q.popleft()
                if old == old:
                    del win[bisect.bisect_left(win, old)]
    st["signals"] = len(sigs)
    return sigs, dict(st)


def phase_premium() -> None:
    ob = onboard()
    syms = P["symbols"]
    lost = [s for s in syms if s not in ob]
    if lost:
        raise SystemExit(f"symbols without an onboard date: {lost}")
    sess = sessions()
    print("symbols", len(syms), "sessions", len(sess), "in the period", sum(1 for s in sess
                                                                          if s[0] >= P["period_first_day"]))
    jobs = [ppath(s, m) for s in syms for m in sym_months(ob[s])]
    todo = [p for p in jobs if not (LOGS / p).exists() and not (LOGS / (p + ".404")).exists()]
    print("premium files", len(jobs), "to fetch", len(todo), flush=True)
    got = pmap(lambda p: None if late() else (fetch(p) is not None), todo, 16)
    if any(g is None for g in got):
        print("deadline reached while downloading; rerun `screen.py premium`")
        sys.exit(3)
    slots = {t for _, op, cl in sess for t in range(op, cl, MIN)}
    code = c.sha256(HERE / "screen.py")[:12]   # checkpoints written by another version of this script are not reused
    out, stats = {}, {}
    for s in syms:
        ck = f"sig-{code}/{s}.json.gz"
        if (CK / ck).exists():
            done = rgz(ck)
            out[s], stats[s] = done["signals"], done["stats"]
            continue
        if late():
            print("deadline reached between symbols; rerun `screen.py premium`")
            sys.exit(3)
        closes, found = {}, []
        for m in sym_months(ob[s]):
            d = fetch(ppath(s, m))
            if d is None:
                continue
            found.append(m)
            for r in csv_rows(d):
                t = ms_time(r)
                if t in slots:
                    closes[t] = float(r[4])
        sigs, st = find_signals(closes, sess, first_decision_day(ob[s]))
        st.update({"onboard": ob[s], "months": len(sym_months(ob[s])), "months_found": len(found),
                   "us_hours_closes": len(closes)})
        wgz(ck, {"signals": sigs, "stats": st})
        out[s], stats[s] = sigs, st
        print(s, st, flush=True)
    wgz("signals.json.gz", {"signals": out, "stats": stats})
    tot = Counter()
    for st in stats.values():
        tot.update({k: v for k, v in st.items() if isinstance(v, int)})
    print("totals", dict(tot))


# ---------------------------------------------------------------- phase: klines

def signal_months() -> list[tuple[str, str]]:
    sg = rgz("signals.json.gz")["signals"]
    return sorted({(s, month_of(x["t"])) for s, xs in sg.items() for x in xs})


def phase_klines() -> None:
    need = signal_months()
    jobs = [kpath(s, m) for s, m in need] + [fpath(s, m) for s, m in need]
    todo = [p for p in jobs if not (LOGS / p).exists() and not (LOGS / (p + ".404")).exists()]
    print("symbol-months", len(need), "files", len(jobs), "to fetch", len(todo), flush=True)
    got = pmap(lambda p: None if late() else (fetch(p) is not None), todo, 16)
    if any(g is None for g in got):
        print("deadline reached; rerun `screen.py klines`")
        sys.exit(3)
    missing = [p for p in jobs if (LOGS / (p + ".404")).exists()]
    c.write_json(WORK / "klines.json", {"symbol_months": len(need), "files": len(jobs), "missing": missing})
    print("done; missing", len(missing))


# ---------------------------------------------------------------- phase: trades (rules 6-11)

class Bars:
    """1-minute perp bars of one symbol over whole months, indexed by minute from `base` (12:00-22:00 UTC kept)."""

    def __init__(self, s: str, months: list[str], load: set | None = None):
        self.base = month_ms(months[0])
        self.n = (month_ms(month_add(months[-1], 1)) - self.base) // MIN
        n = self.n
        self.O, self.H, self.L, self.C = (array("d", [NAN]) * n for _ in range(4))
        self.V, self.QV, self.TB, self.TQ = (array("d", [NAN]) * n for _ in range(4))
        self.months_found = 0
        for m in months:
            if load is not None and m not in load:
                continue
            d = fetch(kpath(s, m))
            if d is None:
                continue
            self.months_found += 1
            O, H, L, C, V, QV, TB, TQ = self.O, self.H, self.L, self.C, self.V, self.QV, self.TB, self.TQ
            base = self.base
            for r in csv_rows(d):
                t = ms_time(r)
                if not (KEEP_FROM <= (t // MIN) % 1440 < KEEP_TO):
                    continue
                i = (t - base) // MIN
                if 0 <= i < n:
                    O[i], H[i], L[i], C[i] = float(r[1]), float(r[2]), float(r[3]), float(r[4])
                    V[i], QV[i], TB[i], TQ[i] = float(r[5]), float(r[7]), float(r[9]), float(r[10])

    def idx(self, t_ms: int) -> int:
        return (t_ms - self.base) // MIN

    def ok(self, i: int) -> bool:
        return 0 <= i < self.n and self.O[i] == self.O[i]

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


def ret_of(d: int, e: float, x: float, fsum: float) -> float:
    """Rule 11: unlevered net return of a position on side d entered at e and exited at x."""
    fee = P["fee_side"] * (1 + x / e)
    return (x / e - 1 - fee - fsum) if d > 0 else (1 - x / e - fee + fsum)


def trade(b: Bars, x: dict, fund: list) -> dict:
    """Rules 6-10 for one signal x (decision on the bar opening at x["t"], side x["d"], exit bar x["xb"])."""
    t, d = x["t"], x["d"]
    i_t = b.idx(t)
    qs = [b.taker_quote(i_t - k, d) for k in range(P["cap_lookback_bars"])]
    cap = P["max_share_of_minute"] * sum(q if q == q else 0.0 for q in qs) / len(qs)
    notional = min(P["notional_max_usd"], cap)
    if notional < P["min_notional_usd"]:
        return {"status": "thin", "cap_usd": round(cap, 2)}
    i0 = b.idx(t + P["fill_delay_bars"] * MIN)
    entry = b.vwap(i0, d)
    if entry != entry or entry <= 0:
        return {"status": "no_bar", "cap_usd": round(cap, 2)}
    ix = None
    for k in range(P["exit_search_min"] + 1):
        i = b.idx(x["xb"] + k * MIN)
        if b.ok(i):
            ix = i
            break
    if ix is None:
        return {"status": "unresolved", "notional": notional, "cap_usd": round(cap, 2)}
    xp = b.vwap(ix, -d)
    if xp != xp or xp <= 0:           # nobody took the exit side in that minute: the minute's worst trade price
        xp = b.L[ix] if d > 0 else b.H[ix]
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
    fsum = sum(f for tf, f in fund if E < tf <= X)
    c_t = b.C[i_t] if b.ok(i_t) else NAN
    vb, vs = b.vwap(i0, 1), b.vwap(i0, -1)
    info = {}
    for k in P["info_exit_min"]:
        i = b.idx(E + k * MIN)
        xk = b.vwap(i, -d) if b.ok(i) else NAN
        info[str(k)] = ret_of(d, entry, xk, 0.0) if (xk == xk and xk > 0) else None
    return {"status": "fill", "E": E, "X": X, "entry": entry, "exit": xp, "entry_s": entry_s, "exit_s": exit_s,
            "entry_open": b.O[i0], "exit_open": b.O[ix], "liq_p": liq_p, "liq_s": liq_s,
            "mae": d * (worst / entry - 1), "funding": fsum, "notional": notional, "cap_usd": round(cap, 2),
            "perp_move": d * math.log(b.O[ix] / c_t) if (c_t == c_t and c_t > 0 and b.O[ix] > 0) else None,
            "spread": (vb - vs) / b.C[i0] if (vb == vb and vs == vs) else None, "info": info}


def funding_rows(s: str, m: str) -> list[tuple[int, float]] | None:
    """(settlement time rounded to the minute, rate) of one symbol-month; None when the archive has no file."""
    d = fetch(fpath(s, m))
    if d is None:
        return None
    out = []
    for r in csv_rows(d):
        try:
            out.append((int(round(ms_time(r) / MIN)) * MIN, float(r[2])))
        except (ValueError, IndexError):
            continue
    return sorted(out)


def phase_trades() -> None:
    sg = rgz("signals.json.gz")["signals"]
    code = c.sha256(HERE / "screen.py")[:12]
    rows, coverage = [], {}
    for s in sorted(sg):
        xs = sg[s]
        if not xs:
            continue
        ck = f"trades-{code}/{s}.json.gz"
        if (CK / ck).exists():
            done = rgz(ck)
            rows += done["rows"]
            coverage[s] = done["coverage"]
            continue
        if late():
            print("deadline reached between symbols; rerun `screen.py trades`")
            sys.exit(3)
        months = sorted({month_of(x["t"]) for x in xs})
        b = Bars(s, months_between(months[0], months[-1]), load=set(months))
        fund, no_fund = [], 0
        for m in months:
            fr = funding_rows(s, m)
            if fr is None:
                no_fund += 1
            else:
                fund += fr
        s_rows = [{"sym": s, **x, **trade(b, x, fund)} for x in xs]
        coverage[s] = {"signals": len(xs), "months": len(months), "months_found": b.months_found,
                       "months_without_funding": no_fund, "status": dict(Counter(r["status"] for r in s_rows))}
        wgz(ck, {"rows": s_rows, "coverage": coverage[s]})
        rows += s_rows
        print(s, coverage[s], "rows so far", len(rows), flush=True)
        del b
    wgz("trades.json.gz", {"rows": rows, "coverage": coverage})
    print("trades", len(rows), Counter(r["status"] for r in rows))


# ---------------------------------------------------------------- phase: sim (rules 12-17)

def take_book(res: list[dict]) -> list[dict]:
    """Rule 12: resolved signals in time order (largest |g| first within a minute), one position a symbol, 5 slots;
    a position holds its slot from the decision to the close of its exit bar."""
    book, held = [], []          # held: (the minute the slot frees, symbol)
    for r in sorted(res, key=lambda r: (r["t"], -abs(r["g"]), r["sym"])):
        tau = r["t"] + MIN
        held = [(e, s) for e, s in held if e > tau]
        if len(held) >= P["slots"] or any(s == r["sym"] for _, s in held):
            continue
        book.append(r)
        held.append((r["X"] + MIN, r["sym"]))
    return book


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
        m, t = c.clustered_t(xs, [r["day"] for r in g[k]]) if len(xs) >= 2 else ((xs[0] if xs else None), None)
        out[str(k)] = {"n": len(xs), "mean_pct": round(100 * m, 4) if m is not None else None,
                       "t": round(t, 2) if t is not None else None,
                       "usd_book": round(sum(r.get("pnl_p", 0.0) for r in g[k]), 2),
                       "before_costs_mean_pct": round(100 * sum(r["gross"] for r in g[k]) / len(xs), 4)}
    return out


def et_hour(r: dict) -> str:
    return f"{((r['t'] + MIN - et_offset_h(r['day']) * HOUR) // HOUR) % 24:02d}"


def phase_sim() -> None:
    data = rgz("trades.json.gz")
    stats = rgz("signals.json.gz")["stats"]
    rows = data["rows"]
    res = [r for r in rows if r["status"] == "fill"]
    for r in res:
        d = r["d"]
        r["ret_p"] = ret_of(d, r["entry"], r["exit"], r["funding"])
        r["ret_s"] = ret_of(d, r["entry_s"], r["exit_s"], r["funding"])
        r["gross"] = d * (r["exit_open"] / r["entry_open"] - 1)
    book = take_book(res)
    bank, lev_p = P["bank_usd"], P["leverage"]
    rets = [r["ret_p"] for r in book]
    m_book, t_book = c.clustered_t(rets, [r["day"] for r in book]) if len(book) >= 2 else (None, None)
    m_simple, sd_book = mean_sd(rets)
    lev = lev_p if (m_book is not None and m_book > 0) else 1      # rule 14: unlevered first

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
    pm = [r["perp_move"] for r in book if r.get("perp_move") is not None]
    closure = 100 * sum(pm) / len(pm) if pm else 0.0
    pr = [r for r in book if r.get("perp_move") is not None and r.get("px") is not None]
    prem_move = [r["d"] * (r["px"] - r["p"]) for r in pr]
    m_all, t_all = c.clustered_t([r["ret_p"] for r in res], [r["day"] for r in res]) if len(res) >= 2 else (None, None)
    tot = Counter()
    for st in stats.values():
        tot.update({k: v for k, v in st.items() if isinstance(v, int) and k not in ("months", "months_found")})
    days_traded = len({r["day"] for r in book})
    metrics = {
        "units": days_traded, "t": t_book if t_book is not None else 0.0,
        "pct_month": pct(tot_p), "stress_pct_month": pct(tot_s), "pct_month_without_best": pct(wo),
        "closure_pct": closure,
        "usd_month": tot_p / MONTHS_N, "stress_usd_month": tot_s / MONTHS_N, "bank_usd": bank,
        "leverage_used": lev, "book_positions": len(book),
        "book_mean_ret_pct": 100 * m_simple if m_simple is not None else None,
        "book_sd_ret_pct": 100 * sd_book if sd_book is not None else None,
        "book_before_costs_mean_pct": 100 * sum(r["gross"] for r in book) / len(book) if book else None,
        "book_stress_mean_ret_pct": 100 * sum(r["ret_s"] for r in book) / len(book) if book else None,
        "book_liquidations": sum(1 for r in book if r["liq_p"]),
        "book_notional_mean_usd": sum(r["notional"] for r in book) / len(book) if book else None,
        "book_closed_share_pct": 100 * sum(1 for r in book if r["how"] == "closed") / len(book) if book else None,
        "premium_move_mean_pct": 100 * sum(prem_move) / len(prem_move) if prem_move else None,
        "perp_share_of_closure": (sum(r["perp_move"] for r in pr) / sum(prem_move))
        if prem_move and sum(prem_move) != 0 else None,
        "signals": len(rows), "signals_filled": len(res),
        "all_filled_mean_ret_pct": 100 * m_all if m_all is not None else None, "all_filled_t": t_all,
        "decision_minutes": tot["decision_minutes"], "minutes_with_both_closes": tot["with_both_closes"],
        "beyond_two_minutes": tot["beyond_two"],
        "beyond_two_share_pct": 100 * tot["beyond_two"] / tot["with_both_closes"] if tot["with_both_closes"] else None,
        "positions_a_day": len(book) / days_traded if days_traded else None,
        "worst_position_usd": min((r["pnl_p"] for r in book), default=None),
        "worst_day_usd": worst_day[1], "best_day_usd": best_day[1], "best_symbol_usd": best_sym[1],
        "capacity_median_usd": sorted(r["cap_usd"] for r in book)[len(book) // 2] if book else None,
    }
    spreads = sorted(r["spread"] for r in book if r.get("spread") is not None)
    info = {
        "worst_day": worst_day[0], "best_day": best_day[0], "best_symbol": best_sym[0],
        "signals_by_status": dict(Counter(r["status"] for r in rows)),
        "entry_spread_median_pct": 100 * spreads[len(spreads) // 2] if spreads else None,
        "costs_book_usd": {
            "fees": round(sum((r["notional"] if lev > 1 else r["notional"] / lev_p) * P["fee_side"]
                              * (1 + r["exit"] / r["entry"]) for r in book), 2),
            "funding": round(sum((r["notional"] if lev > 1 else r["notional"] / lev_p) * r["d"] * -r["funding"]
                                 for r in book), 2)},
        "info_exits_book_mean_pct": {}, "diagnosis": {}, "who_pays_totals": dict(tot),
    }
    for k in P["info_exit_min"]:
        got = [r for r in book if r["info"].get(str(k)) is not None]
        m, t = c.clustered_t([r["info"][str(k)] for r in got], [r["day"] for r in got]) \
            if len(got) >= 2 else (None, None)
        info["info_exits_book_mean_pct"][str(k)] = {"n": len(got), "mean_pct": 100 * m if m is not None else None,
                                                    "t": t}
    keys = {
        "month": lambda r: r["day"][:7],
        "side": lambda r: "buy" if r["d"] > 0 else "sell",
        "abs_gap": lambda r: band(abs(r["g"]), [0.005, 0.01, 9], ["0.30-0.50%", "0.50-1.00%", ">=1.00%"]),
        "exit": lambda r: r["how"],
        "et_hour": et_hour,
        "notional": lambda r: band(r["notional"], [500, 1000, 1e18], ["<500", "500-999", "1000"]),
        "symbol": lambda r: r["sym"],
        "liquidated": lambda r: bool(r["liq_p"]),
    }
    for name, arm in (("book", book), ("all_filled", res)):
        info["diagnosis"][name] = {k: group(arm, f) for k, f in keys.items()}
    cols = ["sym", "day", "t", "d", "p", "L", "g", "how", "entry", "exit", "notional", "ret_p", "ret_s", "gross",
            "funding", "perp_move", "px", "liq_p", "pnl_p", "mae"]
    srt = sorted(book, key=lambda r: r["pnl_p"])
    info["worst10"] = [{k: (iso(r[k]) if k == "t" else r.get(k)) for k in cols} for r in srt[:10]]
    info["best10"] = [{k: (iso(r[k]) if k == "t" else r.get(k)) for k in cols} for r in srt[::-1][:10]]
    wgz("book.json.gz", [{k: (iso(r[k]) if k == "t" else r.get(k)) for k in cols} for r in book], WORK)
    out = {"metrics": {k: (round(v, 6) if isinstance(v, float) else v) for k, v in metrics.items()},
           "info": info, "coverage": {"trades": data["coverage"], "premium": stats},
           "params_sha256": c.sha256(HERE / "params.json")}
    c.write_json(HERE / "results.json", out)
    print(json.dumps(out["metrics"], indent=1))


if __name__ == "__main__":
    {"premium": phase_premium, "klines": phase_klines, "trades": phase_trades, "sim": phase_sim}[sys.argv[1]]()
