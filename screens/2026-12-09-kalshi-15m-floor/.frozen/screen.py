"""Development screen S = 46: is Kalshi's 15-minute coin race (KXCRYPTOLEAD15M) priced without the five coins' joint
law? Director, 2026-12-09. Rules: PROTOCOL.md; numbers: params.json; gates: gates.json. Never counts toward any bar.

    --run screens 2026-12-09-kalshi-15m-floor/screen.py klines    # Binance 1m bars of the 5 perps (archives)
    --run screens 2026-12-09-kalshi-15m-floor/screen.py list      # settled race markets (rule 1)
    --run screens 2026-12-09-kalshi-15m-floor/screen.py candles   # 1-minute bid/ask candles of every race market
    --run screens 2026-12-09-kalshi-15m-floor/screen.py sim       # rules 2-8 and the controls -> results.json

The folder's name comes from the first idea (the tick floor on Kalshi's 15-minute crypto markets), dropped before any
freeze when probe_series.py found their 0.1-cent grid near the extremes. Bulky downloads go to logs/ (git-ignored);
work/ keeps compact summaries and the positions. A download phase that reaches its own deadline exits 3: rerun the
same line. The download code is screen 45's (2026-12-09-kalshi-tick-floor).
"""
from __future__ import annotations

import bisect
import csv
import gzip
import io
import json
import math
import random
import statistics
import sys
import time
import urllib.error
import urllib.parse
import urllib.request
import zipfile
from collections import Counter, defaultdict
from concurrent.futures import ThreadPoolExecutor
from datetime import datetime, timezone

from lab import common as c

HERE = c.ROOT / "screens" / "2026-12-09-kalshi-15m-floor"
WORK = HERE / "work"
LOGS = c.ROOT / "logs" / "screen-2026-12-09-kalshi-15m-floor"
P = json.loads((HERE / "params.json").read_text())
K = "https://api.elections.kalshi.com/trade-api/v2"
KHOST = "api.elections.kalshi.com"
S3H = "s3-ap-northeast-1.amazonaws.com"
S3 = f"https://{S3H}/data.binance.vision"
BV = "https://data.binance.vision"
SERIES = P["series"]
COINS = list(P["coins"])          # fixed order: BTC, ETH, SOL, XRP, HYPE
PERP = dict(P["coins"])
UTC = timezone.utc
STARTED = time.monotonic()
DEADLINE_S = 17 * 60
TOL = 1e-9
N = int(P["contracts"])


def ts(s) -> int:
    return int(c.parse(s).timestamp())


T0, T1 = ts(P["close_from"]), ts(P["close_to"])
KBASE = ts(P["kline_from"])
NMIN = (T1 - KBASE) // 60
DAYS = list(range(T0, T1, 86400))


def late() -> bool:
    return time.monotonic() - STARTED > DEADLINE_S


def rate() -> None:
    # Kalshi basic tier: 20 reads a second published (docs.kalshi.com, rate limits); its listing and candle routes drew
    # HTTP 429 above about 4 a second (LEARNINGS, 2026-11-30), so params.json kalshi_rate_per_s (4).
    c.set_rate(KHOST, float(P["kalshi_rate_per_s"]))
    # AWS S3 publishes >= 5,500 GET requests a second per prefix; 20 a second is far under it.
    c.set_rate(S3H, 20.0)


def wgz(path, obj) -> None:
    path.parent.mkdir(parents=True, exist_ok=True)
    tmp = path.with_name(path.name + ".part")
    tmp.write_bytes(gzip.compress(json.dumps(obj, separators=(",", ":")).encode(), 6))
    tmp.replace(path)


def rgz(path):
    return json.loads(gzip.decompress(path.read_bytes()))


def get_retry(url: str, tries: int = 5, **q):
    for k in range(tries):
        try:
            return c.get(url, **q)
        except urllib.error.HTTPError as e:
            if e.code in (400, 404) or k == tries - 1:
                raise
        except Exception:  # noqa: BLE001 - transient after the lab's own retries: retried in place
            if k == tries - 1:
                raise
        time.sleep(4 * (k + 1))


def dollars(d, key: str = "close"):
    """A candle side's close in dollars: live candles carry `close_dollars`, older ones `close` (cents or dollars)."""
    if not d:
        return None
    s = d.get(f"{key}_dollars")
    if s in (None, ""):
        s = d.get(key)
    if s in (None, ""):
        return None
    s = str(s)
    return float(s) if "." in s else float(s) / 100.0


def day_of(t: int) -> str:
    return datetime.fromtimestamp(t, UTC).strftime("%Y-%m-%d")


def fee(q: float) -> float:
    """Kalshi taker fee per order of params.json contracts, rounded up to the cent (quadratic, multiplier 1)."""
    return math.ceil(round(float(P["fee_rate"]) * N * q * (1 - q) * 100, 9)) / 100.0


# ---------------------------------------------------------------- Binance archives

def fetch(path: str) -> bytes | None:
    """An archive file (cached under logs/); None when the archive has no such file (HTTP 404)."""
    f = LOGS / "bv" / path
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


def kline_paths(sym: str) -> list[str]:
    out = [f"data/futures/um/monthly/klines/{sym}/1m/{sym}-1m-{m}.zip" for m in P["kline_months"]]
    out += [f"data/futures/um/daily/klines/{sym}/1m/{sym}-1m-{d}.zip" for d in P["kline_days"]]
    return out


def cmd_klines() -> int:
    rate()
    summary = {}
    for coin, sym in PERP.items():
        o, h, lo, cl, cnt = [None] * NMIN, [None] * NMIN, [None] * NMIN, [None] * NMIN, [0] * NMIN
        files, missing = 0, []
        for p in kline_paths(sym):
            d = fetch(p)
            if d is None:
                missing.append(p)
                continue
            files += 1
            for r in csv_rows(d):
                ot = int(r[0])
                if ot > 10 ** 14:   # microseconds
                    ot //= 1000
                i = (ot // 1000 - KBASE) // 60
                if 0 <= i < NMIN:
                    o[i], h[i], lo[i], cl[i] = float(r[1]), float(r[2]), float(r[3]), float(r[4])
                    cnt[i] = int(r[8])
        wgz(LOGS / "klines" / f"{sym}.json.gz", {"open": o, "high": h, "low": lo, "close": cl, "count": cnt})
        summary[sym] = {"files": files, "missing_files": missing, "minutes": NMIN,
                        "absent": sum(1 for x in cl if x is None),
                        "zero_trade": sum(1 for i in range(NMIN) if cl[i] is not None and cnt[i] == 0)}
        print(sym, json.dumps(summary[sym]))
    c.write_json(WORK / "klines_summary.json", summary)
    return 0


class Book5:
    """The five perps' minute grids (index i = the minute opening at KBASE + 60 i, ending at KBASE + 60 (i + 1)), with
    prefix sums of the synchronous 1-minute log returns and their cross products, so that rule 3's covariance costs
    O(1) per decision."""

    def __init__(self, data: dict | None = None, base: int | None = None):
        if data is None:
            data = {coin: rgz(LOGS / "klines" / f"{PERP[coin]}.json.gz") for coin in COINS}
        self.base = KBASE if base is None else base
        self.d = [data[coin] for coin in COINS]
        self.n = len(self.d[0]["close"])
        self.logc = [[math.log(x) if (x is not None and x > 0) else None for x in dd["close"]] for dd in self.d]
        self.pairs = [(i, j) for i in range(5) for j in range(i, 5)]
        n = self.n
        cn = [0] * (n + 1)
        cs = [[0.0] * (n + 1) for _ in range(5)]
        cq = [[0.0] * (n + 1) for _ in self.pairs]
        for k in range(n):
            rr = None
            if k >= 1:
                rr = []
                for ci in range(5):
                    a, b = self.logc[ci][k - 1], self.logc[ci][k]
                    if a is None or b is None:
                        rr = None
                        break
                    rr.append(b - a)
            cn[k + 1] = cn[k] + (1 if rr else 0)
            for ci in range(5):
                cs[ci][k + 1] = cs[ci][k] + (rr[ci] if rr else 0.0)
            for pi, (i, j) in enumerate(self.pairs):
                cq[pi][k + 1] = cq[pi][k] + (rr[i] * rr[j] if rr else 0.0)
        self.cn, self.cs, self.cq = cn, cs, cq

    def i_end(self, t: int) -> int:
        """Index of the minute ending at t."""
        return (t - 60 - self.base) // 60

    def logp(self, ci: int, t: int):
        """Rule 2: the log close of the minute ending at t, only if that minute holds a trade."""
        i = self.i_end(t)
        if not (0 <= i < self.n) or self.logc[ci][i] is None or int(self.d[ci]["count"][i] or 0) <= 0:
            return None
        return self.logc[ci][i]

    def start_ref(self, ci: int, t_open: int):
        """Rule 2: the proxy for the 60-second average before the window's start, (open + high + low + close) / 4 of the
        minute ending at the start; None if that minute is absent or holds no trade."""
        i = self.i_end(t_open)
        if not (0 <= i < self.n):
            return None
        dd = self.d[ci]
        v = [dd["open"][i], dd["high"][i], dd["low"][i], dd["close"][i]]
        if any(x is None or x <= 0 for x in v) or int(dd["count"][i] or 0) <= 0:
            return None
        return sum(v) / 4.0

    def cov(self, t: int):
        """Rule 3: the sample covariance (per minute) of the synchronous 1-minute log returns of the cov_window_min
        minutes ending at t; None under cov_min_returns returns."""
        hi = self.i_end(t)
        w = int(P["cov_window_min"])
        if not (0 <= hi < self.n):
            return None
        lo = max(1, hi - w + 1)
        n = self.cn[hi + 1] - self.cn[lo]
        if n < max(3, int(P["cov_min_returns"])):
            return None
        mu = [(self.cs[ci][hi + 1] - self.cs[ci][lo]) / n for ci in range(5)]
        A = [[0.0] * 5 for _ in range(5)]
        for pi, (i, j) in enumerate(self.pairs):
            v = (self.cq[pi][hi + 1] - self.cq[pi][lo] - n * mu[i] * mu[j]) / (n - 1)
            A[i][j] = A[j][i] = v
        return A


def chol(A):
    """Lower Cholesky factor of a 5x5 covariance; None if it is not positive definite."""
    n = len(A)
    L = [[0.0] * n for _ in range(n)]
    for i in range(n):
        for j in range(i + 1):
            s = A[i][j] - sum(L[i][k] * L[j][k] for k in range(j))
            if i == j:
                if not s > 0:
                    return None
                L[i][i] = math.sqrt(s)
            else:
                L[i][j] = s / L[j][j]
    return L


def make_draws(pairs: int, seed: int) -> list:
    """Rule 3: fixed standard normal 5-vectors (seeded) and their negatives (antithetic pairs), used for every event."""
    rng = random.Random(seed)
    base = [tuple(rng.gauss(0.0, 1.0) for _ in range(5)) for _ in range(pairs)]
    return base + [tuple(-z for z in b) for b in base]


def race_probs(x: list, L: list, s: float, Z: list) -> list:
    """Rule 3: P(coin i ends the window with the highest return) when the final log moves are x + s L z."""
    x0, x1, x2, x3, x4 = x
    a00 = L[0][0] * s
    a10, a11 = L[1][0] * s, L[1][1] * s
    a20, a21, a22 = L[2][0] * s, L[2][1] * s, L[2][2] * s
    a30, a31, a32, a33 = L[3][0] * s, L[3][1] * s, L[3][2] * s, L[3][3] * s
    a40, a41, a42, a43, a44 = L[4][0] * s, L[4][1] * s, L[4][2] * s, L[4][3] * s, L[4][4] * s
    w = [0, 0, 0, 0, 0]
    for z0, z1, z2, z3, z4 in Z:
        m = x0 + a00 * z0
        k = 0
        y = x1 + a10 * z0 + a11 * z1
        if y > m:
            m, k = y, 1
        y = x2 + a20 * z0 + a21 * z1 + a22 * z2
        if y > m:
            m, k = y, 2
        y = x3 + a30 * z0 + a31 * z1 + a32 * z2 + a33 * z3
        if y > m:
            m, k = y, 3
        y = x4 + a40 * z0 + a41 * z1 + a42 * z2 + a43 * z3 + a44 * z4
        if y > m:
            k = 4
        w[k] += 1
    n = float(len(Z))
    return [v / n for v in w]


# ---------------------------------------------------------------- phase: list (rule 1)

def slice_file(d0: int):
    return LOGS / "list" / f"{day_of(d0)}.json.gz"


def list_slice(d0: int):
    f = slice_file(d0)
    if f.exists():
        return d0, "done"
    if late():
        return d0, "late"
    rows, cur = [], None
    for _ in range(100):
        q = {"series_ticker": SERIES, "status": "settled", "limit": 1000,
             "min_close_ts": d0 - 1, "max_close_ts": d0 + 86400 - 1}
        if cur:
            q["cursor"] = cur
        r = get_retry(f"{K}/markets", **q)
        ms = r.get("markets") or []
        for m in ms:
            rows.append([m.get("ticker"), m.get("event_ticker"), m.get("result"),
                         ts(m["open_time"]) if m.get("open_time") else None,
                         ts(m["close_time"]) if m.get("close_time") else None])
        cur = r.get("cursor")
        if not cur or not ms:
            break
    else:
        raise RuntimeError("more than 100 pages")
    wgz(f, rows)
    return d0, "new"


def build_events() -> tuple[list, dict]:
    """Rule 1: events with exactly the five coins, one open and one close 15 minutes apart, closing in the period,
    and one or more coins settled yes. A coin settled yes pays $1 divided by the number of coins settled yes, rounded
    down to the cent (the rules' tie clause); a coin settled no pays 0."""
    evs: dict = defaultdict(list)
    for d0 in DAYS:
        for tk, ev, res, ot, ct in rgz(slice_file(d0)):
            if ct is None or not (d0 <= ct < d0 + 86400) or not ev or not tk:
                continue
            evs[ev].append((tk, tk.rsplit("-", 1)[-1], res, ot, ct))
    out, dropped = [], Counter()
    for ev, ms in evs.items():
        coins = sorted(m[1] for m in ms)
        if coins != sorted(COINS):
            dropped["coin_set"] += 1
            continue
        if len({m[3] for m in ms}) != 1 or len({m[4] for m in ms}) != 1 or ms[0][3] is None:
            dropped["times"] += 1
            continue
        if ms[0][4] - ms[0][3] != int(P["window_s"]):
            dropped["window"] += 1
            continue
        res = {m[1]: m[2] for m in ms}
        if any(r not in ("yes", "no") for r in res.values()):
            dropped["result"] += 1
            continue
        ny = sum(1 for r in res.values() if r == "yes")
        if ny == 0:
            dropped["no_yes"] += 1
            continue
        pay = math.floor(100 / ny) / 100.0
        out.append({"event": ev, "open": ms[0][3], "close": ms[0][4],
                    "markets": {m[1]: m[0] for m in ms},
                    "yes_pay": {coin: (pay if res[coin] == "yes" else 0.0) for coin in COINS},
                    "ties": ny})
    out.sort(key=lambda e: e["open"])
    summ = {"events": len(out), "events_listed": len(evs), "dropped": dict(dropped),
            "ties": dict(Counter(e["ties"] for e in out)),
            "wins_by_coin": dict(Counter(coin for e in out for coin in COINS if e["yes_pay"][coin] > 0)),
            "dates": len({day_of(e["close"]) for e in out})}
    return out, summ


def cmd_list() -> int:
    rate()
    errs = Counter()

    def one(d0):
        try:
            return list_slice(d0)
        except Exception as e:  # noqa: BLE001
            return d0, f"fail {e!r}"[:300]

    for _ in range(3):
        todo = [d0 for d0 in DAYS if not slice_file(d0).exists()]
        if not todo or late():
            break
        with ThreadPoolExecutor(4) as ex:
            for d0, st in ex.map(one, todo):
                if st.startswith("fail"):
                    errs[day_of(d0)] += 1
                    print(day_of(d0), st)
    left = [d0 for d0 in DAYS if not slice_file(d0).exists()]
    if left:
        print(json.dumps({"phase": "list", "status": "incomplete", "left": len(left), "errors": len(errs)}))
        c.write_json(WORK / "list_summary.json", {"complete": False, "left": len(left), "errors": dict(errs)})
        return 3
    events, summ = build_events()
    wgz(LOGS / "events.json.gz", events)
    summ.update({"complete": True, "slices": len(DAYS), "errors_retried": dict(errs)})
    c.write_json(WORK / "list_summary.json", summ)
    print(json.dumps({"phase": "list", "status": "complete", **{k: summ[k] for k in ("events", "events_listed",
                                                                                      "dropped", "ties", "dates")}}))
    return 0


# ---------------------------------------------------------------- phase: candles

def plan_candles(events: list) -> list:
    """Requests of consecutive events (by open), each at most candle_max_periods ticker-minutes and
    candle_max_tickers tickers: period ends from the first event's open + 60 s to the last event's close."""
    cap_p, cap_t = int(P["candle_max_periods"]), int(P["candle_max_tickers"])

    def cost(es):
        return 5 * len(es) * ((es[-1]["close"] - es[0]["open"] - 60) // 60 + 1)

    groups, cur = [], []
    for e in events:
        trial = cur + [e]
        if cur and (cost(trial) > cap_p or 5 * len(trial) > cap_t):
            groups.append(cur)
            cur = [e]
        else:
            cur = trial
    if cur:
        groups.append(cur)
    return [[k, [e["markets"][coin] for e in es for coin in COINS], es[0]["open"] + 60, es[-1]["close"]]
            for k, es in enumerate(groups)]


def cand_file(k: int):
    return LOGS / "candles" / f"{k:05d}.json.gz"


def candle_job(job):
    k, tks, a, b = job
    f = cand_file(k)
    if f.exists():
        return job, "done"
    if late():
        return job, "late"
    r = get_retry(f"{K}/markets/candlesticks", market_tickers=",".join(tks), start_ts=a, end_ts=b, period_interval=1)
    got = {tk: [] for tk in tks}
    for m in r.get("markets") or []:
        got[m.get("market_ticker")] = [[int(cd["end_period_ts"]), dollars(cd.get("yes_bid")), dollars(cd.get("yes_ask"))]
                                       for cd in (m.get("candlesticks") or []) if cd.get("end_period_ts")]
    wgz(f, got)
    return job, "new"


def cmd_candles() -> int:
    rate()
    if (LOGS / "candle_jobs.json.gz").exists():
        jobs = rgz(LOGS / "candle_jobs.json.gz")
    else:
        jobs = plan_candles(rgz(LOGS / "events.json.gz"))
        wgz(LOGS / "candle_jobs.json.gz", jobs)
    errs = Counter()

    def one(j):
        try:
            return candle_job(j)
        except Exception as e:  # noqa: BLE001
            return j, f"fail {e!r}"[:300]

    for _ in range(3):
        todo = [j for j in jobs if not cand_file(j[0]).exists()]
        if not todo or late():
            break
        with ThreadPoolExecutor(4) as ex:
            for j, st in ex.map(one, todo):
                if st.startswith("fail"):
                    errs[str(j[0])] += 1
                    if sum(errs.values()) <= 20:
                        print(j[0], st)
    left = [j for j in jobs if not cand_file(j[0]).exists()]
    c.write_json(WORK / "candles_summary.json", {"requests": len(jobs), "left": len(left),
                                                 "errors_this_run": sum(errs.values()),
                                                 "tickers": sum(len(j[1]) for j in jobs)})
    status = "complete" if not left else ("incomplete" if late() else "failed_some")
    print(json.dumps({"phase": "candles", "status": status, "requests": len(jobs), "left": len(left)}))
    return 3 if (left and late()) else 0


# ---------------------------------------------------------------- phase: sim (rules 2-8)

def quote_grid(rows: list, t_open: int) -> list:
    """The quote standing at each whole minute t_open + 60 j, j = 1..15: (bid, ask) of the last candle ending at or
    before it (and after the open), or None before the first candle."""
    rows = sorted((r for r in rows if r[0] > t_open), key=lambda r: r[0])
    ends = [r[0] for r in rows]
    out = []
    for j in range(1, int(P["window_s"]) // 60 + 1):
        i = bisect.bisect_right(ends, t_open + 60 * j) - 1
        out.append((rows[i][1], rows[i][2]) if i >= 0 else None)
    return out


def side_price(q, side: str):
    """Rule 5: the price at which a side is offered: YES at the yes ask, NO at 1 - the yes bid; None if not offered."""
    if q is None:
        return None
    if side == "yes":
        a = q[1]
        return a if (a is not None and 0 < a < 1) else None
    b = q[0]
    return round(1.0 - b, 6) if (b is not None and 0 < b < 1) else None


def mid_yes(q):
    if q is None or q[0] is None or q[1] is None or not (0 < q[0] < q[1] <= 1):
        return None
    return (q[0] + q[1]) / 2.0


def in_band(a) -> bool:
    return a is not None and float(P["price_min"]) - TOL <= a <= float(P["price_max"]) + TOL


def book(pos: list, key: str = "pnl") -> dict:
    days = defaultdict(float)
    for p in pos:
        days[p["date"]] += p[key]
    xs = [days[d] for d in sorted(days)]
    m, t = c.mean_t(xs)
    total = sum(xs)
    scale = float(P["month_days"]) / float(P["period_days"]) / float(P["bank_usd"]) * 100
    return {"units": len(xs), "t": t, "mean_day_usd": m, "sd_day_usd": (statistics.stdev(xs) if len(xs) > 1 else None),
            "total_usd": round(total, 4), "pct_month": total * scale,
            "usd_month": total * float(P["month_days"]) / float(P["period_days"]), "days": dict(days)}


def without_best(pos: list) -> dict:
    scale = float(P["month_days"]) / float(P["period_days"]) / float(P["bank_usd"]) * 100
    total = sum(p["pnl"] for p in pos)
    days, coin = defaultdict(float), defaultdict(float)
    for p in pos:
        days[p["date"]] += p["pnl"]
        coin[p["coin"]] += p["pnl"]
    bd = max(days, key=days.get) if days else None
    bc = max(coin, key=coin.get) if coin else None
    a = (total - days[bd]) * scale if bd else 0.0
    b = (total - coin[bc]) * scale if bc else 0.0
    return {"best_date": bd, "best_date_usd": days.get(bd), "pct_month_without_best_date": a,
            "best_coin": bc, "best_coin_usd": coin.get(bc), "pct_month_without_best_coin": b,
            "pct_month_without_best": min(a, b)}


def split(pos: list, keyf) -> dict:
    g = defaultdict(list)
    for p in pos:
        g[keyf(p)].append(p)
    out = {}
    for k in sorted(g, key=str):
        ps = g[k]
        per = [p["pnl"] / N for p in ps]
        m, t = c.mean_t(per)
        mids = [p for p in ps if p["pnl_mid"] is not None]
        out[str(k)] = {"n": len(ps), "usd": round(sum(p["pnl"] for p in ps), 2),
                       "usd_stress": round(sum(p["pnl_stress"] for p in ps), 2),
                       "usd_before_costs": round(sum(p["pnl_mid"] for p in mids), 2),
                       "c_per_contract": None if m is None else round(100 * m, 3), "t": None if t is None else round(t, 2),
                       "won_share": round(sum(p["payout"] for p in ps) / len(ps), 4),
                       "model_share": round(sum(p["model_p"] for p in ps) / len(ps), 4),
                       "mean_fill": round(sum(p["fill"] for p in ps) / len(ps), 4)}
    return out


def tape_check(pos: list) -> dict:
    """Information: contracts takers bought on the position's side at or under its fill price within 60 s of the fill
    minute (Kalshi's public trade tape)."""
    if not pos:
        return {"read": 0}
    n_max = int(P["tape_max_positions"])
    step = max(1, len(pos) // n_max)
    sample = pos[::step][:n_max]
    t0 = time.monotonic()
    got, fails = [], 0
    for p in sample:
        if time.monotonic() - t0 > float(P["tape_time_limit_s"]):
            break
        w = int(P["tape_window_s"])
        try:
            r = get_retry(f"{K}/markets/trades", tries=3, ticker=p["ticker"], min_ts=p["fill_ts"] - 60 - w,
                          max_ts=p["fill_ts"] + w, limit=1000)
        except Exception:  # noqa: BLE001
            fails += 1
            continue
        n = 0.0
        for tr in r.get("trades") or []:
            if tr.get("taker_side") != p["side"]:
                continue
            px = tr.get(f"{p['side']}_price_dollars")
            try:
                px = float(px) if px is not None else None
                cnt = float(tr.get("count_fp") or tr.get("count") or 0)
            except (TypeError, ValueError):
                continue
            if px is not None and px <= p["fill"] + TOL:
                n += cnt
        got.append(n)
    got.sort()
    return {"read": len(got), "failed": fails, "sampled": len(sample),
            "share_at_least_stake": (sum(1 for x in got if x >= N) / len(got)) if got else None,
            "share_any": (sum(1 for x in got if x > 0) / len(got)) if got else None,
            "median_contracts": (got[len(got) // 2] if got else None)}


def scan(e: dict, grids: dict, bk: Book5, Z: list, counts: Counter, diag: dict) -> list:
    """Rules 2-7 for one event: at most one position per coin."""
    t_open, C = e["open"], e["close"]
    edge_min, slip = float(P["edge_min"]), float(P["fill_slip_max"])
    lagm = int(P["lag_minutes"])
    refs = [bk.start_ref(ci, t_open) for ci in range(5)]
    held: dict = {}
    out = []
    date = day_of(C)
    for m in P["decision_minutes"]:
        t = t_open + 60 * int(m)
        counts["decision_minutes"] += 1
        lp = [bk.logp(ci, t) for ci in range(5)]
        if any(r is None for r in refs) or any(v is None for v in lp):
            counts["perp_absent"] += 1
            continue
        A = bk.cov(t)
        if A is None:
            counts["no_cov"] += 1
            continue
        L = chol(A)
        if L is None:
            counts["not_pos_def"] += 1
            continue
        tau = (C - t) / 60.0
        v = tau - float(P["settle_adjust_min"]) + float(P["ref_noise_min"])
        x = [lp[ci] - math.log(refs[ci]) for ci in range(5)]
        pr = race_probs(x, L, math.sqrt(v), Z)
        counts["decision_minutes_ok"] += 1
        j = int(m) - 1
        asks_all, mids_all = [], []
        for ci, coin in enumerate(COINS):
            tk = e["markets"][coin]
            g = grids.get(tk)
            q = g[j] if g else None
            y = e["yes_pay"][coin]
            mid = mid_yes(q)
            if mid is not None:   # control: Brier of the model against the standing midpoint
                diag["brier"][date][0] += (pr[ci] - y) ** 2 - (mid - y) ** 2
                diag["brier"][date][1] += 1
                if int(m) == 1:
                    cs = diag["coin_m1"][coin]
                    cs[0] += 1
                    cs[1] += pr[ci]
                    cs[2] += mid
                    cs[3] += y
            asks_all.append(side_price(q, "yes"))
            mids_all.append(mid)
            if coin in held or not g:
                continue
            best = None
            for side in ("yes", "no"):
                a = side_price(q, side)
                if not in_band(a):
                    continue
                pm = pr[ci] if side == "yes" else 1.0 - pr[ci]
                edge = pm - a - fee(a) / N
                if edge >= edge_min - TOL and (best is None or edge > best[0]):
                    best = (edge, side, a, pm)
            if best is None:
                continue
            edge, side, a, pm = best
            counts["signals"] += 1
            if j + 1 >= len(g):
                counts["missed_no_next_minute"] += 1
                continue
            f = side_price(g[j + 1], side)
            if f is None or not in_band(f) or f > a + slip + TOL:
                counts["missed"] += 1
                continue
            f = round(f, 6)
            held[coin] = True
            pay = y if side == "yes" else round(1.0 - y, 6)
            fs = round(f + float(P["stress_add"]), 6)
            mf = mid_yes(g[j + 1])
            mside = None if mf is None else (mf if side == "yes" else 1.0 - mf)
            ja = min(len(g) - 1, j + 1 + lagm)
            ma = mid_yes(g[ja])
            mafter = None if ma is None else (ma if side == "yes" else 1.0 - ma)
            out.append({"event": e["event"], "coin": coin, "ticker": tk, "side": side, "date": date, "close": C,
                        "t": t, "fill_ts": t + 60, "minute": int(m), "tau": tau, "model_p": round(pm, 5),
                        "edge": round(edge, 5), "dprice": a, "fill": f, "fee": fee(f), "payout": pay,
                        "pnl": round(N * (pay - f) - fee(f), 4),
                        "pnl_stress": round(N * (pay - fs) - fee(fs), 4),
                        "mid_fill": None if mside is None else round(mside, 5),
                        "pnl_mid": None if mside is None else round(N * (pay - mside), 4),
                        "mid_after": None if mafter is None else round(mafter, 5)})
        if int(m) == 1 and all(a is not None for a in asks_all):
            diag["overround_ask"].append(sum(asks_all) - 1.0)
        if int(m) == 1 and all(v is not None for v in mids_all):
            diag["overround_mid"].append(sum(mids_all) - 1.0)
    return out


def cmd_sim() -> int:
    rate()
    events = rgz(LOGS / "events.json.gz")
    jobs = rgz(LOGS / "candle_jobs.json.gz")
    bk = Book5()
    Z = make_draws(int(P["mc_pairs"]), int(P["mc_seed"]))
    counts = Counter()
    diag = {"brier": defaultdict(lambda: [0.0, 0]), "coin_m1": defaultdict(lambda: [0, 0.0, 0.0, 0.0]),
            "overround_ask": [], "overround_mid": []}
    ev_by_tk = {}
    for e in events:
        for coin in COINS:
            ev_by_tk[e["markets"][coin]] = e["event"]
    failed_req = 0
    pos = []
    by_ev = {e["event"]: e for e in events}
    for k, tks, a, b in jobs:
        f = cand_file(k)
        if not f.exists():
            failed_req += 1
            counts["events_lost_missing_request"] += len({ev_by_tk[tk] for tk in tks})
            continue
        raw = rgz(f)
        evs = []
        for tk in tks:
            ev = ev_by_tk[tk]
            if not evs or evs[-1] != ev:
                evs.append(ev)
        for ev in evs:
            e = by_ev[ev]
            grids = {e["markets"][coin]: quote_grid(raw.get(e["markets"][coin]) or [], e["open"]) for coin in COINS}
            counts["events_scanned"] += 1
            pos.extend(scan(e, grids, bk, Z, counts, diag))
    pos.sort(key=lambda p: (p["close"], p["coin"]))
    bks, bkst, wb = book(pos), book(pos, "pnl_stress"), without_best(pos)
    per = [p["pnl"] / N for p in pos]
    mr, tr_ = c.mean_t(per) if per else (None, None)
    with_mid = [p for p in pos if p["pnl_mid"] is not None]
    before = sum(p["pnl_mid"] for p in with_mid)
    half_quote = sum(N * (p["fill"] - p["mid_fill"]) for p in with_mid)
    fees = sum(p["fee"] for p in pos)
    lag = [(p["mid_after"] - p["mid_fill"]) for p in pos if p["mid_after"] is not None and p["mid_fill"] is not None]
    lm, lt = c.mean_t(lag) if lag else (None, None)
    bd = sorted(diag["brier"])
    bx = [diag["brier"][d][0] / diag["brier"][d][1] for d in bd if diag["brier"][d][1]]
    bm, bt = c.mean_t(bx) if bx else (None, None)
    days_before = defaultdict(float)
    for p in with_mid:
        days_before[p["date"]] += p["pnl_mid"]
    xb = [days_before[d] for d in sorted(days_before)]
    bfm, bft = c.mean_t(xb) if xb else (None, None)
    dm = counts["decision_minutes"]
    tape = tape_check(pos)
    metrics = {
        "units": bks["units"],
        "t": bks["t"] if bks["t"] is not None else 0.0,
        "pct_month": bks["pct_month"],
        "stress_pct_month": bkst["pct_month"],
        "pct_month_without_best": wb["pct_month_without_best"],
        "usd_month": bks["usd_month"],
        "stress_usd_month": bkst["usd_month"],
        "bank_usd": float(P["bank_usd"]),
        "positions": len(pos),
        "positions_yes": sum(1 for p in pos if p["side"] == "yes"),
        "positions_no": sum(1 for p in pos if p["side"] == "no"),
        "signals": counts["signals"],
        "fill_rate": (len(pos) / counts["signals"]) if counts["signals"] else 0.0,
        "c_per_contract": 100 * mr if mr is not None else 0.0,
        "t_per_position": tr_ if tr_ is not None else 0.0,
        "mean_fill": (sum(p["fill"] for p in pos) / len(pos)) if pos else 0.0,
        "won_share": (sum(p["payout"] for p in pos) / len(pos)) if pos else 0.0,
        "model_share": (sum(p["model_p"] for p in pos) / len(pos)) if pos else 0.0,
        "before_costs_usd": before,
        "before_costs_t_by_date": bft if bft is not None else 0.0,
        "half_quote_usd": half_quote,
        "fees_usd": fees,
        "brier_model_minus_mid": bm if bm is not None else 0.0,
        "brier_t_by_date": bt if bt is not None else 0.0,
        "mid_move_after_fill_c": 100 * lm if lm is not None else 0.0,
        "mid_move_after_fill_t": lt if lt is not None else 0.0,
        "events": len(events),
        "decision_minutes": dm,
        "list_failed_slices": sum(1 for d0 in DAYS if not slice_file(d0).exists()),
        "candles_failed_share": failed_req / len(jobs) if jobs else 1.0,
        "perp_absent_share": (counts["perp_absent"] / dm) if dm else 1.0,
    }
    for k, v in list(metrics.items()):
        if isinstance(v, float) and not math.isfinite(v):
            metrics[k] = 0.0
    coin_m1 = {coin: {"n": v[0], "model": round(v[1] / v[0], 4), "mid": round(v[2] / v[0], 4),
                      "won": round(v[3] / v[0], 4)} for coin, v in sorted(diag["coin_m1"].items()) if v[0]}
    ora, orm = diag["overround_ask"], diag["overround_mid"]
    res = {
        "metrics": metrics,
        "book": {k: v for k, v in bks.items() if k != "days"}, "stress": {k: v for k, v in bkst.items() if k != "days"},
        "without_best": wb, "days": bks["days"],
        "by_coin": split(pos, lambda p: p["coin"]),
        "by_side": split(pos, lambda p: p["side"]),
        "by_coin_side": split(pos, lambda p: f"{p['coin']} {p['side']}"),
        "by_minute": split(pos, lambda p: p["minute"]),
        "by_month": split(pos, lambda p: p["date"][:7]),
        "by_hour_utc": split(pos, lambda p: f"{datetime.fromtimestamp(p['close'], UTC).hour:02d}"),
        "by_fill": split(pos, lambda p: f"{min(9, int(p['fill'] * 10))}x10c"),
        "by_edge": split(pos, lambda p: "05-08c" if p["edge"] < 0.08 else ("08-15c" if p["edge"] < 0.15 else "15c+")),
        "calibration_minute1_by_coin": coin_m1,
        "overround_minute1": {"ask_sum_minus_1_mean": (sum(ora) / len(ora)) if ora else None, "n_ask": len(ora),
                              "mid_sum_minus_1_mean": (sum(orm) / len(orm)) if orm else None, "n_mid": len(orm)},
        "tape": tape,
        "counts": dict(counts),
        "candle_requests": len(jobs), "candle_requests_failed": failed_req,
    }
    wgz(WORK / "positions.json.gz", pos)
    c.write_json(HERE / "results.json", res)
    print(json.dumps(metrics, indent=1))
    return 0


def main() -> int:
    cmd = sys.argv[1] if len(sys.argv) > 1 else ""
    fn = {"klines": cmd_klines, "list": cmd_list, "candles": cmd_candles, "sim": cmd_sim}.get(cmd)
    if fn is None:
        print(__doc__)
        return 2
    return fn()


if __name__ == "__main__":
    sys.exit(main())
