"""Development screen S = 44: leveraged-ETF perps against their underlying's perp while the US exchange is shut.
Director, 2026-12-08. Rules: PROTOCOL.md; numbers: params.json; gates: gates.json. Never counts toward any bar.

    --run screens 2026-12-08-letf-perp-gap/screen.py klines   # 1m bars and funding of the 11 symbols (resumable)
    --run screens 2026-12-08-letf-perp-gap/screen.py sim      # strays, signals, the book -> results.json

Downloads are cached under logs/ (git-ignored). A phase that reaches its own deadline exits 3: rerun the same line.
"""
from __future__ import annotations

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
from collections import Counter, defaultdict
from concurrent.futures import ThreadPoolExecutor
from datetime import date, datetime, timedelta, timezone

from lab import common as c

HERE = c.ROOT / "screens" / "2026-12-08-letf-perp-gap"
WORK = HERE / "work"
LOGS = c.ROOT / "logs" / "screen-2026-12-08-letf-perp-gap"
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
MONTHS_N = P["period_calendar_days"] / P["month_days"]
PAIRS = {p["pair"]: p for p in P["pairs"]}


def iso(t_ms: int) -> str:
    return c.iso(t_ms / 1000)


def month_add(ym: str, k: int) -> str:
    m0 = int(ym[:4]) * 12 + int(ym[5:7]) - 1 + k
    return f"{m0 // 12:04d}-{m0 % 12 + 1:02d}"


def month_ms(ym: str) -> int:
    return int(datetime(int(ym[:4]), int(ym[5:7]), 1, tzinfo=UTC).timestamp() * 1000)


def months_between(a: str, b: str) -> list[str]:
    out, m = [], a
    while m <= b:
        out.append(m)
        m = month_add(m, 1)
    return out


def late() -> bool:
    return time.monotonic() - STARTED > DEADLINE_S


# ---------------------------------------------------------------- calendar (rules 2-3)

def et_offset_h(day: str) -> int:
    return 4 if P["edt_first_day"] <= day <= P["edt_last_day"] else 5


def hm_ms(hm: str) -> int:
    return (int(hm[:2]) * 60 + int(hm[3:5])) * MIN


def sessions() -> list[tuple[str, int, int]]:
    """Rule 2: (ET date, open, close) in ms UTC of every US trading day from first_month to period_last_day."""
    out, hol = [], set(P["nyse_holidays"])
    d, last = date.fromisoformat(P["first_month"] + "-01"), date.fromisoformat(P["period_last_day"])
    while d <= last:
        s = d.isoformat()
        if d.weekday() < 5 and s not in hol:
            mid = int(datetime(d.year, d.month, d.day, tzinfo=UTC).timestamp() * 1000) + et_offset_h(s) * HOUR
            close = P["nyse_early_closes"].get(s, P["session_close_et"])
            out.append((s, mid + hm_ms(P["session_open_et"]), mid + hm_ms(close)))
        d += timedelta(days=1)
    return out


def windows() -> list[tuple[str, int, int]]:
    """Rule 3: (night key = ET date of session k, close of k, open of k + 1) for key dates in the period."""
    s = sessions()
    return [(a[0], a[2], b[1]) for a, b in zip(s, s[1:])
            if P["period_first_day"] <= a[0] <= P["last_window_day"]]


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


def kpath(s: str, m: str) -> str:
    return f"data/futures/um/monthly/klines/{s}/1m/{s}-1m-{m}.zip"


def fpath(s: str, m: str) -> str:
    return f"data/futures/um/monthly/fundingRate/{s}/{s}-fundingRate-{m}.zip"


def pmap(fn, jobs, threads: int):
    with ThreadPoolExecutor(threads) as ex:
        return list(ex.map(fn, jobs))


def ms_time(r: list[str]) -> int:
    t = int(r[0])
    return t // 1000 if t > 10 ** 14 else t     # microseconds, if an archive ever switches


def wgz(path, obj) -> None:
    path.parent.mkdir(parents=True, exist_ok=True)
    tmp = path.with_name(path.name + ".part")
    tmp.write_bytes(gzip.compress(json.dumps(obj, separators=(",", ":")).encode(), 6))
    tmp.replace(path)


# ---------------------------------------------------------------- universe (rule 1)

def onboard() -> dict[str, str]:
    return {r["sym"]: r["onboard"] for r in json.loads(SNAP.read_text())}


def first_decision_day(pr: dict, ob: dict) -> str:
    """Rule 1: 14 days after the later onboard date of the pair's two perps, and not before the period."""
    later = max(ob[pr["letf"]], ob[pr["under"]])
    return max(P["period_first_day"], (date.fromisoformat(later) + timedelta(days=P["min_days_listed"])).isoformat())


def sym_months(ob: dict) -> dict[str, list[str]]:
    """Rule 1: the months each symbol is read for: from the month of its pairs' first decision day to last_month."""
    need: dict = defaultdict(set)
    for pr in P["pairs"]:
        m0 = max(P["first_month"], first_decision_day(pr, ob)[:7])
        for s in (pr["letf"], pr["under"]):
            need[s].update(months_between(m0, P["last_month"]))
    return {s: sorted(v) for s, v in sorted(need.items())}


def phase_klines() -> None:
    ob = onboard()
    lost = [s for pr in P["pairs"] for s in (pr["letf"], pr["under"]) if s not in ob]
    if lost:
        raise SystemExit(f"symbols without an onboard date: {lost}")
    need = sym_months(ob)
    jobs = [kpath(s, m) for s, ms in need.items() for m in ms] + [fpath(s, m) for s, ms in need.items() for m in ms]
    todo = [p for p in jobs if not (LOGS / p).exists() and not (LOGS / (p + ".404")).exists()]
    print("symbols", len(need), "symbol-months", sum(len(v) for v in need.values()), "files", len(jobs),
          "to fetch", len(todo), flush=True)
    got = pmap(lambda p: None if late() else (fetch(p) is not None), todo, 8)
    if any(g is None for g in got):
        print("deadline reached while downloading; rerun `screen.py klines`")
        sys.exit(3)
    missing = [p for p in jobs if (LOGS / (p + ".404")).exists()]
    c.write_json(WORK / "klines.json", {"symbol_months": {s: v for s, v in need.items()}, "files": len(jobs),
                                        "missing": missing})
    print("done; missing", len(missing), missing)


# ---------------------------------------------------------------- bars

class Bars:
    """1-minute perp bars of one symbol over whole months (all 24 hours), indexed by minute from `base`."""

    def __init__(self, s: str, months: list[str]):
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
                t = ms_time(r)
                i = (t - base) // MIN
                if 0 <= i < n and t % MIN == 0:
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


# ---------------------------------------------------------------- strays and signals (rules 4-6)

def theta(L: int) -> float:
    return P["theta_scale"] * (1 + abs(L))


def side_u(L: int, s: int) -> int:
    """Rule 7: the hedge side on the underlying's perp for side s on the leveraged ETF's perp."""
    return -s if L > 0 else s


def stray(bl: Bars, bu: Bars, L: int, cL: float, cU: float, t: int) -> float:
    """Rule 4: the leveraged perp's close at bar t against L times the underlying perp's move since the reference."""
    i, j = bl.idx(t), bu.idx(t)
    if not (bl.ok(i) and bu.ok(j)):
        return NAN
    den = cL * (1 + L * (bu.C[j] / cU - 1))
    return bl.C[i] / den - 1 if den > 0 else NAN


def ref_bar(bl: Bars, bu: Bars, close_k: int) -> int | None:
    """Rule 4: the latest bar opening in [close - ref_search_min, close - 1 min] with a bar on both legs."""
    for k in range(1, P["ref_search_min"] + 1):
        t = close_k - k * MIN
        if bl.ok(bl.idx(t)) and bu.ok(bu.idx(t)):
            return t
    return None


def candidates(pr: dict, bl: Bars, bu: Bars, wins: list, first_day: str) -> tuple[list[dict], dict]:
    """Rules 5-6: every decision bar of one pair whose stray is beyond theta at its close and at the previous close."""
    L = pr["L"]
    th = theta(L)
    a0, b0 = P["decide_from_min_after_close"] * MIN, P["decide_until_min_before_open"] * MIN
    out, st = [], Counter()
    for day, cl, op in wins:
        if day < first_day:
            continue
        st["windows"] += 1
        ref = ref_bar(bl, bu, cl)
        if ref is None:
            st["windows_without_ref"] += 1
            continue
        cL, cU = bl.C[bl.idx(ref)], bu.C[bu.idx(ref)]
        prev = stray(bl, bu, L, cL, cU, cl + a0 - 2 * MIN)
        for t in range(cl + a0 - MIN, op - b0, MIN):      # decision at the close t + 1 min of bar t
            d = stray(bl, bu, L, cL, cU, t)
            st["decision_minutes"] += 1
            if d == d and prev == prev:
                st["with_both"] += 1
                s = 1 if (d <= -th and prev <= -th) else (-1 if (d >= th and prev >= th) else 0)
                if s:
                    st["beyond_two"] += 1
                    out.append({"pair": pr["pair"], "day": day, "t": t, "s": s, "d": d, "d1": prev, "ref": ref,
                                "cL": cL, "cU": cU, "cl": cl, "op": op})
            prev = d
    st["candidates"] = len(out)
    return out, dict(st)


# ---------------------------------------------------------------- one position (rules 7-12)

def exit_bar(x: dict, bl: Bars, bu: Bars) -> tuple[int, str]:
    """Rule 9: the bar to exit in, and why."""
    L, s = PAIRS[x["pair"]]["L"], x["s"]
    last = x["op"] + P["closure_until_min_after_open"] * MIN
    u = x["t"] + MIN
    while u <= last:
        d = stray(bl, bu, L, x["cL"], x["cU"], u)
        if d == d and -s * d <= P["closure_band"]:
            return u + P["fill_delay_bars"] * MIN, "closed"
        u += MIN
    return x["op"] + P["exit_min_after_open"] * MIN, "open"


def mean0(xs: list[float]) -> float:
    return sum(q if q == q else 0.0 for q in xs) / len(xs)


def pnl_of(s: int, su: int, N: float, h: float, eL: float, xL: float, eU: float, xU: float,
           FL: float, FU: float) -> float:
    """Rule 11: dollars of one pair position (both legs, taker fees on four fills, funding on both legs)."""
    fee = P["fee_side"]
    return (s * N * (xL / eL - 1) + su * h * (xU / eU - 1)
            - fee * (N * (1 + xL / eL) + h * (1 + xU / eU))
            - (s * N * FL + su * h * FU))


def trade(x: dict, bl: Bars, bu: Bars, fl: list, fu: list) -> dict:
    """Rules 7-12 for one signal x (decision on the bar opening at x["t"], side x["s"] on the leveraged perp)."""
    L, s = PAIRS[x["pair"]]["L"], x["s"]
    su = side_u(L, s)
    t = x["t"]
    it, jt = bl.idx(t), bu.idx(t)
    lam = abs(L) * (bu.C[jt] / x["cU"]) * (x["cL"] / bl.C[it])
    k, share = P["cap_lookback_bars"], P["max_share_of_minute"]
    capL = share * mean0([bl.taker_quote(it - q, s) for q in range(k)])
    capU = share * mean0([bu.taker_quote(jt - q, su) for q in range(k)]) / lam
    N = min(P["notional_max_usd"], capL, capU)
    info = {"lam": lam, "capL": round(capL, 2), "capU": round(capU, 2)}
    if not N >= P["min_notional_usd"]:
        return {"status": "thin", **info}
    E = t + P["fill_delay_bars"] * MIN
    iE, jE = bl.idx(E), bu.idx(E)
    eL, eU = bl.vwap(iE, s), bu.vwap(jE, su)
    if not (eL > 0 and eU > 0):
        return {"status": "no_bar", **info}
    xb, how = exit_bar(x, bl, bu)
    X = None
    for q in range(P["exit_search_min"] + 1):
        u = xb + q * MIN
        if bl.ok(bl.idx(u)) and bu.ok(bu.idx(u)):
            X = u
            break
    if X is None:
        return {"status": "unresolved", **info}
    iX, jX = bl.idx(X), bu.idx(X)
    xL = bl.vwap(iX, -s)
    if not xL > 0:                     # nobody took the exit side in that minute: the minute's worst price
        xL = bl.L[iX] if s > 0 else bl.H[iX]
    xU = bu.vwap(jX, -su)
    if not xU > 0:
        xU = bu.L[jX] if su > 0 else bu.H[jX]
    h = lam * N
    FL = sum(f for tf, f in fl if E < tf <= X)
    FU = sum(f for tf, f in fu if E < tf <= X)
    sl = P["stress_slip_side"]
    pnl = pnl_of(s, su, N, h, eL, xL, eU, xU, FL, FU)
    pnl_s = pnl_of(s, su, N, h, eL * (1 + s * sl), xL * (1 - s * sl), eU * (1 + su * sl), xU * (1 - su * sl), FL, FU)
    worst = 0.0                         # rule 12: the worst combined minute of the hold
    for u in range(E + MIN, X + MIN, MIN):
        i, j = bl.idx(u), bu.idx(u)
        if not (bl.ok(i) and bu.ok(j)):
            continue
        aL = bl.L[i] if s > 0 else bl.H[i]
        aU = bu.L[j] if su > 0 else bu.H[j]
        v = s * N * (aL / eL - 1) + su * h * (aU / eU - 1)
        if v < worst:
            worst = v
    gross_notional = N + h
    liq = -worst >= gross_notional / P["leverage"] - P["maint_margin"] * gross_notional
    dx = stray(bl, bu, L, x["cL"], x["cU"], X - MIN)
    cLt, cLx = bl.C[it], (bl.C[bl.idx(X - MIN)] if bl.ok(bl.idx(X - MIN)) else NAN)
    fee = P["fee_side"]
    return {"status": "fill", **info, "E": E, "X": X, "xb": xb, "how": how, "N": N, "h": h, "su": su,
            "eL": eL, "xL": xL, "eU": eU, "xU": xU, "FL": FL, "FU": FU, "pnl": pnl, "pnl_s": pnl_s,
            "gross": s * N * (bl.O[iX] / bl.O[iE] - 1) + su * h * (bu.O[jX] / bu.O[jE] - 1),
            "fills_move": s * N * (xL / eL - 1) + su * h * (xU / eU - 1),
            "fees": fee * (N * (1 + xL / eL) + h * (1 + xU / eU)),
            "funding_usd": -(s * N * FL + su * h * FU),
            "letf_alone": s * N * (xL / eL - 1) - fee * N * (1 + xL / eL) - s * N * FL,
            "liq": liq, "worst": worst, "dx": dx if dx == dx else None,
            "letf_part": s * math.log(cLx / cLt) if (cLx == cLx and cLx > 0 and cLt > 0) else None,
            "stray_part": s * math.log((1 + dx) / (1 + x["d"])) if dx == dx else None}


# ---------------------------------------------------------------- the book and the metrics (rules 13-15)

def take_book(cands: list[dict], bars: dict, fund: dict) -> tuple[list[dict], Counter]:
    """Rule 13: signals in time order (largest |stray| first within a minute, then pair name), one position a pair,
    `slots` positions at once; a position holds its slot from its decision until its exit bar closes."""
    book, held, status = [], [], Counter()
    for x in sorted(cands, key=lambda r: (r["t"], -abs(r["d"]), r["pair"])):
        tau = x["t"] + MIN
        held = [(e, p) for e, p in held if e > tau]
        if any(p == x["pair"] for _, p in held):
            status["pair_held"] += 1
            continue
        if len(held) >= P["slots"]:
            status["slots_full"] += 1
            continue
        pr = PAIRS[x["pair"]]
        r = trade(x, bars[pr["letf"]], bars[pr["under"]], fund[pr["letf"]], fund[pr["under"]])
        status[r["status"]] += 1
        if r["status"] != "fill":
            continue
        book.append({**x, **r})
        held.append((r["X"] + MIN, x["pair"]))
    return book, status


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
        xs = [r["r"] for r in g[k]]
        m, t = c.clustered_t(xs, [r["day"] for r in g[k]]) if len(xs) >= 2 else ((xs[0] if xs else None), None)
        out[str(k)] = {"n": len(xs), "nights": len({r["day"] for r in g[k]}),
                       "mean_pct": round(100 * m, 4) if m is not None else None,
                       "t": round(t, 2) if t is not None else None,
                       "usd_book": round(sum(r["usd"] for r in g[k]), 2),
                       "before_costs_mean_pct": round(100 * sum(r["gross"] / r["N"] for r in g[k]) / len(xs), 4),
                       "at_fills_mean_pct": round(100 * sum(r["fills_move"] / r["N"] for r in g[k]) / len(xs), 4),
                       "won": sum(1 for r in g[k] if r["pnl"] > 0)}
    return out


def et_hour(r: dict) -> str:
    return f"{((r['t'] + MIN - et_offset_h(r['day']) * HOUR) // HOUR) % 24:02d}"


def phase_sim() -> None:
    ob = onboard()
    need = sym_months(ob)
    wins = windows()
    bars, fund, cover = {}, {}, {}
    for s, ms in need.items():
        if late():
            print("deadline reached while loading; rerun `screen.py sim`")
            sys.exit(3)
        b = Bars(s, months_between(ms[0], ms[-1]))
        fr, no_fund = [], 0
        for m in ms:
            f = funding_rows(s, m)
            if f is None:
                no_fund += 1
            else:
                fr += f
        bars[s], fund[s] = b, sorted(fr)
        cover[s] = {"months": len(ms), "months_found": b.months_found, "months_without_funding": no_fund,
                    "minutes_with_bars": sum(1 for v in b.O if v == v), "minutes": b.n,
                    "minutes_with_trades": sum(1 for v in b.V if v == v and v > 0), "funding_rows": len(fr)}
        print(s, cover[s], flush=True)
    cands, stats = [], {}
    for pr in P["pairs"]:
        fd = first_decision_day(pr, ob)
        cs, st = candidates(pr, bars[pr["letf"]], bars[pr["under"]], wins, fd)
        st["first_decision_day"], st["theta_pct"] = fd, 100 * theta(pr["L"])
        st["sell_candidates"] = sum(1 for x in cs if x["s"] < 0)
        cands += cs
        stats[pr["pair"]] = st
        print(pr["pair"], st, flush=True)
    book, status = take_book(cands, bars, fund)
    print("book", len(book), dict(status), flush=True)
    bank, lev_p = P["bank_usd"], P["leverage"]
    for r in book:
        r["r"], r["r_s"] = r["pnl"] / r["N"], r["pnl_s"] / r["N"]
    rets = [r["r"] for r in book]
    m_book, t_book = c.clustered_t(rets, [r["day"] for r in book]) if len(book) >= 2 else (None, None)
    lev = lev_p if (m_book is not None and m_book > 0) else 1          # rule 12: unlevered first
    for r in book:
        margin = (r["N"] + r["h"]) / lev_p
        if lev > 1:
            r["usd"], r["usd_s"] = (-margin, -margin) if r["liq"] else (r["pnl"], r["pnl_s"])
        else:
            r["usd"], r["usd_s"] = r["pnl"] / lev_p, r["pnl_s"] / lev_p
    tot_p, tot_s = sum(r["usd"] for r in book), sum(r["usd_s"] for r in book)
    by_day, by_pair = defaultdict(float), defaultdict(float)
    for r in book:
        by_day[r["day"]] += r["usd"]
        by_pair[r["pair"]] += r["usd"]
    best_day = max(by_day.items(), key=lambda kv: kv[1]) if by_day else (None, 0.0)
    best_pair = max(by_pair.items(), key=lambda kv: kv[1]) if by_pair else (None, 0.0)
    worst_day = min(by_day.items(), key=lambda kv: kv[1]) if by_day else (None, 0.0)
    wo = min(tot_p - max(0.0, best_day[1]), tot_p - max(0.0, best_pair[1]))
    pct = lambda usd: 100 * usd / bank / MONTHS_N   # noqa: E731
    cl_moves = [r["s"] * (r["dx"] - r["d"]) for r in book if r["dx"] is not None]
    closure = 100 * sum(cl_moves) / len(cl_moves) if cl_moves else 0.0
    sp = [r for r in book if r["letf_part"] is not None and r["stray_part"] is not None]
    sp_sum = sum(r["stray_part"] for r in sp)
    alone = [r["letf_alone"] / r["N"] for r in book]
    m_alone, t_alone = c.clustered_t(alone, [r["day"] for r in book]) if len(book) >= 2 else (None, None)
    tot = Counter()
    for st in stats.values():
        tot.update({k: v for k, v in st.items() if isinstance(v, int)})
    nights = len({r["day"] for r in book})
    n = len(book)
    metrics = {
        "units": nights, "t": t_book if t_book is not None else 0.0,
        "pct_month": pct(tot_p), "stress_pct_month": pct(tot_s), "pct_month_without_best": pct(wo),
        "closure_pct": closure,
        "usd_month": tot_p / MONTHS_N, "stress_usd_month": tot_s / MONTHS_N, "bank_usd": bank,
        "leverage_used": lev, "book_positions": n, "nights_in_period": len(wins),
        "book_mean_ret_pct": 100 * m_book if m_book is not None else None,
        "book_stress_mean_ret_pct": 100 * sum(r["r_s"] for r in book) / n if n else None,
        "book_before_costs_mean_pct": 100 * sum(r["gross"] / r["N"] for r in book) / n if n else None,
        "book_at_fills_mean_pct": 100 * sum(r["fills_move"] / r["N"] for r in book) / n if n else None,
        "book_fees_mean_pct": 100 * sum(r["fees"] / r["N"] for r in book) / n if n else None,
        "book_funding_mean_pct": 100 * sum(r["funding_usd"] / r["N"] for r in book) / n if n else None,
        "letf_alone_mean_pct": 100 * m_alone if m_alone is not None else None, "letf_alone_t": t_alone,
        "letf_share_of_closure": sum(r["letf_part"] for r in sp) / sp_sum if sp and sp_sum != 0 else None,
        "book_liquidations": sum(1 for r in book if r["liq"]),
        "book_notional_mean_usd": sum(r["N"] for r in book) / n if n else None,
        "book_hedge_mean_usd": sum(r["h"] for r in book) / n if n else None,
        "book_closed_share_pct": 100 * sum(1 for r in book if r["how"] == "closed") / n if n else None,
        "book_won": sum(1 for r in book if r["pnl"] > 0),
        "book_won_before_costs": sum(1 for r in book if r["gross"] > 0),
        "book_won_at_fills": sum(1 for r in book if r["fills_move"] > 0),
        "positions_a_night": n / nights if nights else None,
        "worst_position_usd": min((r["usd"] for r in book), default=None),
        "worst_night_usd": worst_day[1], "best_night_usd": best_day[1], "best_pair_usd": best_pair[1],
        "decision_minutes": tot["decision_minutes"], "minutes_with_both_strays": tot["with_both"],
        "beyond_two_minutes": tot["beyond_two"],
        "beyond_two_share_pct": 100 * tot["beyond_two"] / tot["with_both"] if tot["with_both"] else None,
    }
    info = {
        "worst_night": worst_day[0], "best_night": best_day[0], "best_pair": best_pair[0],
        "signals_by_status": dict(status), "who_pays_totals": dict(tot), "pairs": stats, "coverage": cover,
        "costs_book_usd_position_scale": {
            "before_costs_open_to_open": round(sum(r["gross"] for r in book), 2),
            "at_fills_before_fees": round(sum(r["fills_move"] for r in book), 2),
            "fees": round(sum(r["fees"] for r in book), 2),
            "funding": round(sum(r["funding_usd"] for r in book), 2),
            "net": round(sum(r["pnl"] for r in book), 2),
            "note": "dollars at the positions' own size; the book's dollars are these divided by the leverage "
                    "when the book is unlevered (rule 12)"},
        "diagnosis": {},
    }
    keys = {
        "pair": lambda r: r["pair"],
        "month": lambda r: r["day"][:7],
        "side": lambda r: "buy_letf" if r["s"] > 0 else "sell_letf",
        "stray_over_theta": lambda r: band(abs(r["d"]) / theta(PAIRS[r["pair"]]["L"]), [1.5, 3, 1e18],
                                           ["1-1.5", "1.5-3", ">=3"]),
        "exit": lambda r: r["how"],
        "night": lambda r: "weeknight" if r["op"] - r["cl"] < 20 * HOUR else "weekend_or_holiday",
        "et_hour": et_hour,
        "notional": lambda r: band(r["N"], [250, 500, 1000, 1e18], ["100-249", "250-499", "500-999", "1000"]),
        "liquidated": lambda r: bool(r["liq"]),
    }
    info["diagnosis"] = {k: group(book, f) for k, f in keys.items()}
    cols = ["pair", "day", "t", "s", "d", "d1", "dx", "how", "N", "h", "lam", "eL", "xL", "eU", "xU", "FL", "FU",
            "pnl", "pnl_s", "gross", "fills_move", "fees", "funding_usd", "letf_alone", "liq", "worst", "usd"]

    def row(r):
        return {k: (iso(r[k]) if k == "t" else r.get(k)) for k in cols}

    srt = sorted(book, key=lambda r: r["usd"])
    info["worst10"] = [row(r) for r in srt[:10]]
    info["best10"] = [row(r) for r in srt[::-1][:10]]
    wgz(WORK / "book.json.gz", [row(r) for r in book])
    out = {"metrics": {k: (round(v, 6) if isinstance(v, float) else v) for k, v in metrics.items()},
           "info": info, "params_sha256": c.sha256(HERE / "params.json")}
    c.write_json(HERE / "results.json", out)
    print(json.dumps(out["metrics"], indent=1))


if __name__ == "__main__":
    {"klines": phase_klines, "sim": phase_sim}[sys.argv[1]]()
