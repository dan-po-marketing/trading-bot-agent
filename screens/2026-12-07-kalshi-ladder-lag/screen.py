"""Development screen S = 41: do Kalshi's hourly price ladders lag the Binance perp by more than a minute?
Director, 2026-12-07. Rules: PROTOCOL.md; numbers: params.json; gates: gates.json. Never counts toward any bar.

    --run screens 2026-12-07-kalshi-ladder-lag/screen.py klines    # Binance 1m bars of the 10 perps (archives)
    --run screens 2026-12-07-kalshi-ladder-lag/screen.py list      # settled markets of the 10 Kalshi series
    --run screens 2026-12-07-kalshi-ladder-lag/screen.py candles   # 1-minute bid/ask candles of the strikes read (rule 2)
    --run screens 2026-12-07-kalshi-ladder-lag/screen.py sim       # rules 3-9, the placebo, the tape -> results.json

Bulky downloads go to logs/ (git-ignored); work/ keeps compact summaries and the positions. A download phase that
reaches its own deadline exits 3: rerun the same line.
"""
from __future__ import annotations

import bisect
import csv
import gzip
import io
import json
import math
import re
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

HERE = c.ROOT / "screens" / "2026-12-07-kalshi-ladder-lag"
WORK = HERE / "work"
LOGS = c.ROOT / "logs" / "screen-2026-12-07-kalshi-ladder-lag"
P = json.loads((HERE / "params.json").read_text())
K = "https://api.elections.kalshi.com/trade-api/v2"
KHOST = "api.elections.kalshi.com"
S3H = "s3-ap-northeast-1.amazonaws.com"
S3 = f"https://{S3H}/data.binance.vision"
BV = "https://data.binance.vision"
SER = P["series"]
UTC = timezone.utc
STARTED = time.monotonic()
DEADLINE_S = 17 * 60
NORM = statistics.NormalDist()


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


def phi(x: float) -> float:
    return 0.5 * math.erfc(-x / math.sqrt(2.0))


def fee(q: float) -> float:
    """Kalshi taker fee per order, rounded up to the cent (quadratic, multiplier 1)."""
    return math.ceil(round(float(P["fee_rate"]) * int(P["contracts"]) * q * (1 - q) * 100, 9)) / 100.0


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
    syms = sorted({v["perp"] for v in SER.values()})
    summary = {}
    for sym in syms:
        close = [None] * NMIN
        cnt = [0] * NMIN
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
                    close[i] = float(r[4])
                    cnt[i] = int(r[8])
        wgz(LOGS / "klines" / f"{sym}.json.gz", {"close": close, "count": cnt})
        summary[sym] = {"files": files, "missing_files": missing, "minutes": NMIN,
                        "absent": sum(1 for x in close if x is None),
                        "zero_trade": sum(1 for i in range(NMIN) if close[i] is not None and cnt[i] == 0)}
        print(sym, json.dumps(summary[sym]))
    c.write_json(WORK / "klines_summary.json", summary)
    return 0


class Perp:
    """One perp's minute grid: close (last trade) and trade count of the minute ending at t."""

    def __init__(self, sym: str):
        d = rgz(LOGS / "klines" / f"{sym}.json.gz")
        self.close = [math.nan if x is None else float(x) for x in d["close"]]
        self.count = d["count"]
        self.logc = [math.log(x) if x == x and x > 0 else math.nan for x in self.close]
        self._sig: dict = {}

    @staticmethod
    def i_end(t: int) -> int:
        return (t - 60 - KBASE) // 60

    def present(self, t: int) -> bool:
        i = self.i_end(t)
        return 0 <= i < NMIN and self.close[i] == self.close[i]

    def price(self, t: int):
        i = self.i_end(t)
        if not (0 <= i < NMIN) or self.close[i] != self.close[i]:
            return None
        return self.close[i]

    def logp(self, t: int):
        """Rule 4: the log close of the minute ending at t, only if that minute holds a trade."""
        i = self.i_end(t)
        if not (0 <= i < NMIN) or self.close[i] != self.close[i] or self.count[i] <= 0:
            return None
        return self.logc[i]

    def sigma(self, t: int):
        """Rules 2 and 4: sd of the 1-minute log returns over the window ending at t, floored."""
        if t in self._sig:
            return self._sig[t]
        w = int(P["sigma_window_min"])
        i1 = self.i_end(t)
        i0 = i1 - w
        out = None
        if i0 >= 0 and i1 < NMIN:
            rets = []
            for i in range(i0 + 1, i1 + 1):
                a, b = self.logc[i - 1], self.logc[i]
                if a == a and b == b:
                    rets.append(b - a)
            if len(rets) >= int(P["sigma_min_returns"]):
                m = sum(rets) / len(rets)
                v = sum((r - m) ** 2 for r in rets) / (len(rets) - 1)
                out = max(math.sqrt(v), float(P["sigma_floor"]))
        self._sig[t] = out
        return out


# ---------------------------------------------------------------- phase: list (rule 1)

def strike_of(m: dict):
    if m.get("floor_strike") is not None:
        try:
            return float(m["floor_strike"])
        except (TypeError, ValueError):
            pass
    g = re.search(r"-T([0-9]+(?:\.[0-9]+)?)$", m.get("ticker") or "")
    return float(g.group(1)) if g else None


def slice_file(s: str, d0: int):
    return LOGS / "list" / s / f"{day_of(d0)}.json.gz"


def list_slice(job):
    s, d0 = job
    f = slice_file(s, d0)
    if f.exists():
        return job, "done"
    if late():
        return job, "late"
    rows, cur = [], None
    for _ in range(300):
        q = {"series_ticker": s, "status": "settled", "limit": 1000,
             "min_close_ts": d0 - 1, "max_close_ts": d0 + 86400 - 1}
        if cur:
            q["cursor"] = cur
        r = get_retry(f"{K}/markets", **q)
        ms = r.get("markets") or []
        for m in ms:
            rows.append([m.get("ticker"), m.get("event_ticker"), strike_of(m), m.get("strike_type"), m.get("result"),
                         ts(m["open_time"]) if m.get("open_time") else None,
                         ts(m["close_time"]) if m.get("close_time") else None])
        cur = r.get("cursor")
        if not cur or not ms:
            break
    else:
        raise RuntimeError("more than 300 pages")
    wgz(f, rows)
    return job, "new"


def build_events() -> tuple[list, dict]:
    keep = set(P["strike_types"])
    evs: dict = {}
    closes: dict = defaultdict(Counter)
    opens: dict = defaultdict(list)
    st_types, results, dropped = Counter(), Counter(), Counter()
    for s in SER:
        for d0 in DAYS:
            for tk, ev, k_, st, res, ot, ct in rgz(slice_file(s, d0)):
                if ct is None or not (d0 <= ct < d0 + 86400) or not ev:
                    continue
                st_types[f"{s} {st}"] += 1
                results[f"{s} {res}"] += 1
                e = evs.setdefault(ev, {"series": s, "event": ev, "strikes": []})
                closes[ev][ct] += 1
                if ot is not None:
                    opens[ev].append(ot)
                if st not in keep or k_ is None or k_ <= 0 or res not in ("yes", "no"):
                    dropped[f"{s} {st} {res}"] += 1
                    continue
                e["strikes"].append([tk, k_, res])
    out = []
    for ev, e in evs.items():
        if not e["strikes"] or not opens[ev]:
            continue
        e["close"] = closes[ev].most_common(1)[0][0]
        e["open"] = min(opens[ev])
        e["strikes"].sort(key=lambda x: x[1])
        out.append(e)
    out.sort(key=lambda e: (e["close"], e["series"]))
    open_min = Counter(f"{e['series']} {(e['close'] - e['open']) // 60}" for e in out)
    summ = {"events": len(out), "by_series": dict(Counter(e["series"] for e in out)),
            "open_minutes_by_series": dict(open_min.most_common(60)),
            "strikes": sum(len(e["strikes"]) for e in out), "strike_types": dict(st_types),
            "results": dict(results), "dropped": dict(dropped)}
    return out, summ


def cmd_list() -> int:
    rate()
    jobs = [(s, d0) for s in SER for d0 in DAYS]
    errs = Counter()

    def one(j):
        try:
            return list_slice(j)
        except Exception as e:  # noqa: BLE001
            return j, f"fail {e!r}"[:300]

    for _ in range(3):
        todo = [j for j in jobs if not slice_file(*j).exists()]
        if not todo or late():
            break
        with ThreadPoolExecutor(4) as ex:
            for j, st in ex.map(one, todo):
                if st.startswith("fail"):
                    errs[f"{j[0]} {day_of(j[1])}"] += 1
                    print(j[0], day_of(j[1]), st)
    left = [j for j in jobs if not slice_file(*j).exists()]
    if left:
        print(json.dumps({"phase": "list", "status": "incomplete", "left": len(left), "errors": len(errs)}))
        c.write_json(WORK / "list_summary.json", {"complete": False, "left": len(left), "errors": dict(errs)})
        return 3
    events, summ = build_events()
    wgz(LOGS / "events.json.gz", events)
    summ.update({"complete": True, "slices": len(jobs), "errors_retried": dict(errs)})
    c.write_json(WORK / "list_summary.json", summ)
    print(json.dumps({"phase": "list", "status": "complete", "events": summ["events"], "strikes": summ["strikes"],
                      "by_series": summ["by_series"]}))
    return 0


# ---------------------------------------------------------------- phase: candles (rule 2)

def select(e: dict, perp: Perp):
    """Rule 2: the strikes read for an event, fixed from the perp 56 minutes before the close."""
    r = e["close"] - int(P["ref_offset_min"]) * 60
    s_r, sg = perp.price(r), perp.sigma(r)
    if s_r is None or sg is None or s_r <= 0:
        return None
    h = float(P["download_sigma_hours"]) * sg * math.sqrt(60)
    dist = {x[0]: abs(math.log(x[1] / s_r)) for x in e["strikes"]}
    within = [x for x in e["strikes"] if dist[x[0]] <= h]
    n = int(P["download_min_each_side"])
    above = sorted([x for x in e["strikes"] if x[1] > s_r], key=lambda x: x[1])[:n]
    below = sorted([x for x in e["strikes"] if x[1] <= s_r], key=lambda x: -x[1])[:n]
    pick = {x[0]: x for x in within + above + below}
    return sorted(pick.values(), key=lambda x: (dist[x[0]], x[1]))[:int(P["download_max_strikes"])]


def gkey(e: dict) -> str:
    """Candle request group: events of one kind sharing a close and an open minute (one window for all)."""
    return f"{SER[e['series']]['kind']}-{e['close']}-{e['open'] - e['open'] % 60}"


def plan_candles():
    events = rgz(LOGS / "events.json.gz")
    perps = {sym: Perp(sym) for sym in sorted({v["perp"] for v in SER.values()})}
    sel, groups, no_ref = {}, defaultdict(list), Counter()
    for e in events:
        pick = select(e, perps[SER[e["series"]]["perp"]])
        if pick is None:
            no_ref[e["series"]] += 1
            continue
        sel[e["event"]] = pick
        groups[gkey(e)].append(e)
    jobs = []
    for key in sorted(groups):
        es = groups[key]
        a = int(key.split("-")[2])
        b = es[0]["close"] - int(P["candle_end_offset_min"]) * 60
        tks = sorted(x[0] for e in es for x in sel[e["event"]])
        for j, (part, ca, cb) in enumerate(chunk_plan(a, b, tks)):
            jobs.append([key, j, part, ca, cb])
    return events, sel, jobs, no_ref


def chunk_plan(a: int, b: int, tks: list) -> list:
    """Requests for candles of `tks` with period ends from a to b. Daily and weekly events open 25 h and 7 days before
    their close (list phase), so one ticker's window can exceed the cap of ticker-minutes a request: the window is split
    into consecutive time chunks, choosing the chunking with the fewest requests (one chunk whenever the whole window
    fits, as for the hourly events)."""
    cap_p, cap_t = int(P["candle_max_periods"]), int(P["candle_max_tickers"])
    minutes = (b - a) // 60 + 1
    best = None
    for kc in range(1, 1000):
        span = -(-minutes // kc)
        n = min(cap_t, cap_p // span)
        if n >= 1:
            cost = -(-len(tks) // n) * kc
            if best is None or cost < best[0]:
                best = (cost, kc, span, n)
        if span <= 1:
            break
    _, kc, span, n = best
    out = []
    for ci in range(kc):
        ca = a + ci * span * 60
        if ca > b:
            break
        cb = min(b, ca + (span - 1) * 60)
        for k in range(0, len(tks), n):
            out.append((tks[k:k + n], ca, cb))
    return out


def cand_file(key: str, k: int):
    return LOGS / "candles" / f"{key}-{k}.json.gz"


def candle_job(job):
    key, k, tks, a, b = job
    f = cand_file(key, k)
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
        meta = c.read_json(WORK / "candles_plan.json")
    else:
        events, sel, jobs, no_ref = plan_candles()
        wgz(LOGS / "selection.json.gz", sel)
        wgz(LOGS / "candle_jobs.json.gz", jobs)
        per_series = Counter()
        for ev, pick in sel.items():
            per_series[ev.split("-")[0]] += len(pick)
        meta = {"events": len(events), "events_selected": len(sel), "no_ref": dict(no_ref), "requests": len(jobs),
                "strikes_read": sum(len(p) for p in sel.values()), "strikes_read_by_series": dict(per_series)}
        c.write_json(WORK / "candles_plan.json", meta)
        print(json.dumps(meta))
    errs = Counter()

    def one(j):
        try:
            return candle_job(j)
        except Exception as e:  # noqa: BLE001
            return j, f"fail {e!r}"[:300]

    for _ in range(3):
        todo = [j for j in jobs if not cand_file(j[0], j[1]).exists()]
        if not todo or late():
            break
        with ThreadPoolExecutor(4) as ex:
            for j, st in ex.map(one, todo):
                if st.startswith("fail"):
                    errs[f"{j[0]}-{j[1]}"] += 1
                    if sum(errs.values()) <= 20:
                        print(j[0], j[1], st)
    left = [j for j in jobs if not cand_file(j[0], j[1]).exists()]
    c.write_json(WORK / "candles_summary.json", {"requests": len(jobs), "left": len(left),
                                                 "errors_this_run": sum(errs.values()), **meta})
    status = "complete" if not left else ("incomplete" if late() else "failed_some")
    print(json.dumps({"phase": "candles", "status": status, "requests": len(jobs), "left": len(left)}))
    return 3 if (left and late()) else 0


# ---------------------------------------------------------------- phase: sim (rules 3-9)

GRID_FROM_MIN = 56   # grid of standing quotes: from C - 56 minutes ...
GRID_TO_MIN = 3      # ... to C - 3 minutes


def quote_grid(rows: list, close: int) -> list:
    """The quote standing at each whole minute from C - 56 to C - 3 minutes: (bid, ask) of the last candle ending at
    or before it, or None before the first candle."""
    rows = sorted(rows, key=lambda r: r[0])
    ends = [r[0] for r in rows]
    out = []
    for t in range(close - GRID_FROM_MIN * 60, close - GRID_TO_MIN * 60 + 1, 60):
        i = bisect.bisect_right(ends, t) - 1
        out.append((rows[i][1], rows[i][2]) if i >= 0 else None)
    return out


def two_sided(q) -> bool:
    return q is not None and q[0] is not None and q[1] is not None and 0 < q[0] < q[1] < 1


def scan(e: dict, strikes: list, grids: dict, perp, arm: str, counts: Counter):
    """Rules 3-8 for one event and one arm ('rule' or 'placebo'). Returns the position or None."""
    C = e["close"]
    kind = SER[e["series"]]["kind"]
    adj = float(P["settle_adjust_min"][kind])
    L = int(P["anchor_lag_min"])
    g0 = C - GRID_FROM_MIN * 60
    maxsp, mid_lo, mid_hi = float(P["anchor_max_spread"]), float(P["anchor_mid_min"]), float(P["anchor_mid_max"])
    pmin, pmax, emin, slip = float(P["price_min"]), float(P["price_max"]), float(P["edge_min"]), float(P["fill_slip_max"])
    for tau in range(int(P["decision_tau_max"]), int(P["decision_tau_min"]) - 1, -1):
        t = C - tau * 60
        a = t - L * 60
        counts[f"{arm}_decision_minutes"] += 1
        if not (perp.present(t) and perp.present(a)):
            counts[f"{arm}_perp_absent"] += 1
            continue
        xt, xa = perp.logp(t), perp.logp(a)
        if xt is None or xa is None:
            counts[f"{arm}_perp_no_trade"] += 1
            continue
        sg = perp.sigma(t)
        if sg is None:
            counts[f"{arm}_no_sigma"] += 1
            continue
        tt, ta = tau - adj, tau + L - adj
        ja, jt = (a - g0) // 60, (t - g0) // 60
        best = None
        for tk, kk, res in strikes:
            gq = grids.get(tk)
            if gq is None:
                continue
            qa = gq[ja]
            if not two_sided(qa) or qa[1] - qa[0] > maxsp + 1e-9:
                continue
            ma = (qa[0] + qa[1]) / 2
            if not (mid_lo - 1e-9 <= ma <= mid_hi + 1e-9):
                continue
            da = NORM.inv_cdf(ma)
            if arm == "rule":
                pm = phi((da * sg * math.sqrt(ta) + (xt - xa)) / (sg * math.sqrt(tt)))
            else:
                pm = phi(da * math.sqrt(ta / tt))
            qt = gq[jt]
            if qt is None:
                continue
            bt, at_ = qt
            if at_ is not None and 0 < at_ < 1 and pmin - 1e-9 <= at_ <= pmax + 1e-9:
                ed = pm - at_
                if best is None or ed > best[0] + 1e-12:
                    best = (ed, tk, kk, res, "yes", at_, pm, bt, at_)
            if bt is not None and 0 < bt < 1 and pmin - 1e-9 <= bt <= pmax + 1e-9:
                ed = bt - pm
                if best is None or ed > best[0] + 1e-12:
                    best = (ed, tk, kk, res, "no", 1 - bt, pm, bt, at_)
        if best is None or best[0] < emin - 1e-12:
            continue
        counts[f"{arm}_signals"] += 1
        ed, tk, kk, res, side, dprice, pm, bt, at_ = best
        qf = grids[tk][jt + 1]
        f = None
        if qf is not None:
            if side == "yes" and qf[1] is not None and 0 < qf[1] < 1:
                f = qf[1]
            if side == "no" and qf[0] is not None and 0 < qf[0] < 1:
                f = 1 - qf[0]
        if f is None or f > dprice + slip + 1e-9:
            counts[f"{arm}_missed"] += 1
            continue
        f = round(f, 6)
        win = 1.0 if (res == "yes") == (side == "yes") else 0.0
        n = int(P["contracts"])
        fs = min(round(f + float(P["stress_add"]), 6), 0.99)
        lag = None
        q1, q6 = grids[tk][jt + 1], grids[tk][jt + 1 + int(P["lag_check_min"])]
        if two_sided(q1) and two_sided(q6):
            mv = (q6[0] + q6[1]) / 2 - (q1[0] + q1[1]) / 2
            lag = round(100 * (mv if side == "yes" else -mv), 4)
        return {"arm": arm, "series": e["series"], "kind": kind, "event": e["event"], "ticker": tk, "strike": kk,
                "side": side, "date": day_of(C), "close": C, "t": t, "fill_ts": t + 60, "tau": tau,
                "edge": round(ed, 5), "p": round(pm, 5), "dprice": round(dprice, 4), "fill": f,
                "bid_t": bt, "ask_t": at_, "dx": round(xt - xa, 7), "sigma": sg, "win": win,
                "fee": fee(f), "pnl": round(n * (win - f) - fee(f), 4),
                "pnl_stress": round(n * (win - fs) - fee(fs), 4), "lag_c": lag}
    return None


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
    days, ser = defaultdict(float), defaultdict(float)
    for p in pos:
        days[p["date"]] += p["pnl"]
        ser[p["series"]] += p["pnl"]
    bd = max(days, key=days.get) if days else None
    bs = max(ser, key=ser.get) if ser else None
    a = (total - days[bd]) * scale if bd else 0.0
    b = (total - ser[bs]) * scale if bs else 0.0
    return {"best_date": bd, "best_date_usd": days.get(bd), "pct_month_without_best_date": a,
            "best_series": bs, "best_series_usd": ser.get(bs), "pct_month_without_best_series": b,
            "pct_month_without_best": min(a, b)}


def split(pos: list, keyf) -> dict:
    g = defaultdict(list)
    for p in pos:
        g[keyf(p)].append(p)
    out = {}
    for k in sorted(g, key=str):
        ps = g[k]
        per = [p["pnl"] / int(P["contracts"]) for p in ps]
        m, t = c.mean_t(per)
        lags = [p["lag_c"] for p in ps if p["lag_c"] is not None]
        out[str(k)] = {"n": len(ps), "usd": round(sum(p["pnl"] for p in ps), 2),
                       "c_per_contract": None if m is None else round(100 * m, 3), "t": None if t is None else round(t, 2),
                       "win": round(sum(p["win"] for p in ps) / len(ps), 4),
                       "mean_fill": round(sum(p["fill"] for p in ps) / len(ps), 4),
                       "mean_p_side": round(sum((p["p"] if p["side"] == "yes" else 1 - p["p"]) for p in ps) / len(ps), 4),
                       "lag_c": None if not lags else round(sum(lags) / len(lags), 3)}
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
            if px is not None and px <= p["fill"] + 1e-9:
                n += cnt
        got.append(n)
    got.sort()
    need = int(P["contracts"])
    return {"read": len(got), "failed": fails, "sampled": len(sample),
            "share_at_least_stake": (sum(1 for x in got if x >= need) / len(got)) if got else None,
            "median_contracts": (got[len(got) // 2] if got else None)}


def cmd_sim() -> int:
    rate()
    events = {e["event"]: e for e in rgz(LOGS / "events.json.gz")}
    sel = rgz(LOGS / "selection.json.gz")
    jobs = rgz(LOGS / "candle_jobs.json.gz")
    perps = {sym: Perp(sym) for sym in sorted({v["perp"] for v in SER.values()})}
    files_by_key = defaultdict(list)
    lost = defaultdict(set)   # tickers with a missing time chunk: dropped, so no standing quote is read from a gap
    for key, k, tks, a, b in jobs:
        files_by_key[key].append(k)
        if not cand_file(key, k).exists():
            lost[key].update(tks)
    events_by_key = defaultdict(list)
    for ev in sel:
        events_by_key[gkey(events[ev])].append(ev)
    failed_req = sum(1 for key, k, *_ in jobs if not cand_file(key, k).exists())
    counts = Counter()
    # Void check: perp minutes of every listed event's decision window (t and t - 5 minutes) absent from the archive.
    L = int(P["anchor_lag_min"])
    for e in events.values():
        perp = perps[SER[e["series"]]["perp"]]
        for tau in range(int(P["decision_tau_min"]), int(P["decision_tau_max"]) + 1):
            t = e["close"] - tau * 60
            for x in (t, t - L * 60):
                counts["window_perp_minutes"] += 1
                if not perp.present(x):
                    counts["window_perp_absent"] += 1
    pos = {"rule": [], "placebo": []}
    for key in sorted(files_by_key, key=lambda s: (int(s.split("-")[1]), s)):
        if not events_by_key[key]:
            continue
        raw = {}
        for k in files_by_key[key]:
            f = cand_file(key, k)
            if f.exists():
                for tk, rows in rgz(f).items():
                    raw.setdefault(tk, []).extend(rows)
        for tk in lost[key]:
            raw.pop(tk, None)
        counts["tickers_dropped_missing_chunk"] += len(lost[key])
        for ev in sorted(events_by_key[key]):
            e = events[ev]
            strikes = sel[ev]
            grids = {x[0]: quote_grid(raw[x[0]], e["close"]) for x in strikes if x[0] in raw}
            counts["events_scanned"] += 1
            perp = perps[SER[e["series"]]["perp"]]
            for arm in ("rule", "placebo"):
                p = scan(e, strikes, grids, perp, arm, counts)
                if p:
                    pos[arm].append(p)
    rule, plac = pos["rule"], pos["placebo"]
    bk, bks, wb = book(rule), book(rule, "pnl_stress"), without_best(rule)
    pb = book(plac)
    lags = [p["lag_c"] for p in rule if p["lag_c"] is not None]
    lag_mean, lag_t = c.mean_t(lags) if lags else (None, None)
    per_rule = [p["pnl"] / int(P["contracts"]) for p in rule]
    per_plac = [p["pnl"] / int(P["contracts"]) for p in plac]
    mr, tr_ = c.mean_t(per_rule) if per_rule else (None, None)
    mp, tp_ = c.mean_t(per_plac) if per_plac else (None, None)
    dm = counts["rule_decision_minutes"]
    tape = tape_check(rule)
    metrics = {
        "units": bk["units"],
        "t": bk["t"] if bk["t"] is not None else 0.0,
        "pct_month": bk["pct_month"],
        "stress_pct_month": bks["pct_month"],
        "pct_month_without_best": wb["pct_month_without_best"],
        "lag_move_c": lag_mean if lag_mean is not None else 0.0,
        "usd_month": bk["usd_month"],
        "stress_usd_month": bks["usd_month"],
        "bank_usd": float(P["bank_usd"]),
        "positions": len(rule),
        "signals": counts["rule_signals"],
        "fill_rate": (len(rule) / counts["rule_signals"]) if counts["rule_signals"] else 0.0,
        "c_per_contract": 100 * mr if mr is not None else 0.0,
        "t_per_position": tr_ if tr_ is not None else 0.0,
        "lag_t": lag_t if lag_t is not None else 0.0,
        "lag_n": len(lags),
        "placebo_positions": len(plac),
        "placebo_c_per_contract": 100 * mp if mp is not None else 0.0,
        "placebo_pct_month": pb["pct_month"],
        "placebo_t": pb["t"] if pb["t"] is not None else 0.0,
        "list_failed_slices": sum(1 for s in SER for d0 in DAYS if not slice_file(s, d0).exists()),
        "candles_failed_share": failed_req / len(jobs) if jobs else 1.0,
        "perp_absent_share": (counts["window_perp_absent"] / counts["window_perp_minutes"]
                              if counts["window_perp_minutes"] else 1.0),
        "rule_decision_minutes": dm,
    }
    for k, v in list(metrics.items()):
        if isinstance(v, float) and not math.isfinite(v):
            metrics[k] = 0.0
    res = {
        "metrics": metrics,
        "rule": {"book": {k: v for k, v in bk.items() if k != "days"}, "stress": {k: v for k, v in bks.items() if k != "days"},
                 "without_best": wb, "days": bk["days"],
                 "by_series": split(rule, lambda p: p["series"]), "by_kind": split(rule, lambda p: p["kind"]),
                 "by_side": split(rule, lambda p: p["side"]),
                 "by_tau": split(rule, lambda p: f"{(p['tau'] - 10) // 10 * 10 + 10:02d}-{(p['tau'] - 10) // 10 * 10 + 19:02d}"),
                 "by_edge": split(rule, lambda p: "08-12c" if p["edge"] < 0.12 else ("12-20c" if p["edge"] < 0.20 else "20c+")),
                 "by_fill": split(rule, lambda p: f"{int(p['fill'] * 10) * 10:02d}-{int(p['fill'] * 10) * 10 + 9:02d}c"),
                 "by_hour_utc": split(rule, lambda p: datetime.fromtimestamp(p["close"], UTC).hour),
                 "by_month": split(rule, lambda p: p["date"][:7])},
        "placebo": {"book": {k: v for k, v in pb.items() if k != "days"}, "by_series": split(plac, lambda p: p["series"])},
        "tape": tape,
        "counts": dict(counts),
        "candle_requests": len(jobs), "candle_requests_failed": failed_req,
        "events_listed": len(events), "events_selected": len(sel),
    }
    wgz(WORK / "positions.json.gz", {"rule": rule, "placebo": plac})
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
