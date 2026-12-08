"""Development screen S = 43: does Kalshi's daily gas-price ladder price the trend of AAA's national average?
Director, 2026-12-08. Rules: PROTOCOL.md; numbers: params.json; gates: gates.json. Never counts toward any bar.

    --run screens 2026-12-08-gas-trend/screen.py list      # settled markets of KXAAAGASD (both routes), fee fields
    --run screens 2026-12-08-gas-trend/screen.py candles   # 1-minute bid/ask candles of every strike in the period
    --run screens 2026-12-08-gas-trend/screen.py sim       # rules 1-8, placebo, mechanism numbers, tape -> results.json

Bulky downloads (the listing, the candles) go to logs/ (git-ignored); work/ keeps the summaries and the positions. A download phase that
reaches its own deadline exits 3: rerun the same line.
"""
from __future__ import annotations

import bisect
import gzip
import json
import math
import re
import statistics
import sys
import time
import urllib.error
from collections import Counter, defaultdict
from concurrent.futures import ThreadPoolExecutor
from datetime import date, datetime, timedelta, timezone

from lab import common as c

HERE = c.ROOT / "screens" / "2026-12-08-gas-trend"
WORK = HERE / "work"
LOGS = c.ROOT / "logs" / "screen-2026-12-08-gas-trend"
CANDLE_DIR = LOGS / "candles-v1"
P = json.loads((HERE / "params.json").read_text())
K = "https://api.elections.kalshi.com/trade-api/v2"
KHOST = "api.elections.kalshi.com"
SER = P["series"]
UTC = timezone.utc
STARTED = time.monotonic()
DEADLINE_S = 17 * 60
N = int(P["contracts"])


def ts(s) -> int:
    return int(c.parse(s).timestamp())


def late() -> bool:
    return time.monotonic() - STARTED > DEADLINE_S


def rate() -> None:
    # Kalshi basic tier: 20 reads a second published (docs.kalshi.com, rate limits); its listing and candle routes drew
    # HTTP 429 above about 4 a second (LEARNINGS, 2026-11-30), so params.json kalshi_rate_per_s (4).
    c.set_rate(KHOST, float(P["kalshi_rate_per_s"]))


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


def num(x):
    try:
        v = float(x)
    except (TypeError, ValueError):
        return None
    return v if math.isfinite(v) else None


def value(x):
    """An event's `expiration_value` as dollars: the first number in it ("3.123", "$3.123"); a number above 20 is read
    as cents and divided by 100 (PROTOCOL, Data)."""
    v = num(x)
    if v is None and isinstance(x, str):
        mt = re.search(r"[-+]?\d+(?:\.\d+)?", x.replace(",", ""))
        v = num(mt.group(0)) if mt else None
    if v is not None and v > 20:
        v /= 100.0
    return v


def ev_date(event: str):
    """KXAAAGASD-26DEC07 -> date(2026, 12, 7); None if the ticker carries no date."""
    try:
        return datetime.strptime(event.split("-")[1], "%y%b%d").date()
    except (IndexError, ValueError, AttributeError):
        return None


def fee(q: float) -> float:
    """Kalshi taker fee per order of N contracts, rounded up to the cent (quadratic, multiplier 1)."""
    return math.ceil(round(float(P["fee_rate"]) * N * q * (1 - q) * 100, 9)) / 100.0


def pnl(won: bool, q: float) -> float:
    return N * (1.0 if won else 0.0) - N * q - fee(q)


# ---------------------------------------------------------------- phase: list

FIELDS = ("ticker", "event_ticker", "floor_strike", "strike_type", "result", "expiration_value", "open_time",
          "close_time", "expected_expiration_time")


def list_route(route: str) -> list:
    rows, cur = [], None
    for _ in range(200):
        q = {"series_ticker": SER, "limit": 1000}
        if route == "markets":
            q["status"] = "settled"
        if cur:
            q["cursor"] = cur
        r = get_retry(f"{K}/{route}", **q)
        ms = r.get("markets") or []
        for m in ms:
            rows.append({k: m.get(k) for k in FIELDS} | {"route": route})
        cur = r.get("cursor")
        if not cur or not ms:
            break
    else:
        raise RuntimeError("more than 200 pages")
    return rows


def cmd_list() -> int:
    rate()
    failed, rows = [], []
    for route in ("markets", "historical/markets"):
        try:
            rows += list_route(route)
        except Exception as e:  # noqa: BLE001
            failed.append(f"{route}: {e!r}"[:200])
    try:
        s = get_retry(f"{K}/series/{SER}").get("series") or {}
        fee_info = {"fee_type": s.get("fee_type"), "fee_multiplier": s.get("fee_multiplier")}
    except Exception as e:  # noqa: BLE001
        fee_info = {"fee_type": None, "fee_multiplier": None, "error": repr(e)[:120]}
    seen = {}
    for r in rows:   # a market on both routes is kept once (the live row)
        seen.setdefault(r["ticker"], r)
    rows = sorted(seen.values(), key=lambda r: (r.get("event_ticker") or "", num(r.get("floor_strike")) or 0))
    wgz(LOGS / "listing.json.gz", rows)
    summ = {"markets": len(rows), "events": len({r["event_ticker"] for r in rows}), "failed_routes": failed,
            "by_route": dict(Counter(r["route"] for r in rows)), **fee_info}
    c.write_json(WORK / "list_summary.json", summ)
    print(json.dumps({"phase": "list", **summ}))
    return 3 if failed else 0


# ---------------------------------------------------------------- events and the published series

def build_events(rows: list) -> tuple[list, dict]:
    d0, d1 = date.fromisoformat(P["date_from"]), date.fromisoformat(P["date_to"])
    keep = set(P["strike_types"])
    evs: dict = {}
    cnt = Counter()
    for m in rows:
        ev = m.get("event_ticker")
        dd = ev_date(ev) if ev else None
        if dd is None or not (d0 <= dd <= d1):
            continue
        e = evs.setdefault(ev, {"event": ev, "date": dd.isoformat(), "strikes": [], "values": [], "opens": [],
                                "closes": Counter(), "exps": [], "routes": Counter()})
        v = value(m.get("expiration_value"))
        if v is not None:
            e["values"].append(v)
        if m.get("open_time"):
            e["opens"].append(ts(m["open_time"]))
        if m.get("close_time"):
            e["closes"][ts(m["close_time"])] += 1
        if m.get("expected_expiration_time"):
            e["exps"].append(ts(m["expected_expiration_time"]))
        k_ = num(m.get("floor_strike"))
        res = m.get("result")
        if m.get("strike_type") not in keep or k_ is None or res not in ("yes", "no"):
            cnt["markets_dropped"] += 1
            continue
        e["strikes"].append([m["ticker"], k_, res, m["route"]])
        e["routes"][m["route"]] += 1
    out = []
    for e in evs.values():
        if not e["opens"] or not e["closes"] or not e["exps"]:
            cnt["events_no_times"] += 1
            continue
        vals = sorted(e["values"])
        a = statistics.median(vals) if vals else None
        if vals and any(abs(x - a) > 1e-9 for x in vals):
            cnt["events_values_disagree"] += 1
        out.append({"event": e["event"], "date": e["date"], "A": a, "open": min(e["opens"]),
                    "close": e["closes"].most_common(1)[0][0], "exp": max(e["exps"]),
                    "strikes": sorted(e["strikes"], key=lambda x: x[1])})
    out.sort(key=lambda e: e["date"])
    cnt["events"] = len(out)
    cnt["events_value_missing"] = sum(1 for e in out if e["A"] is None)
    return out, dict(cnt)


def all_dates() -> list:
    d0, d1 = date.fromisoformat(P["date_from"]), date.fromisoformat(P["date_to"])
    return [(d0 + timedelta(days=i)).isoformat() for i in range((d1 - d0).days + 1)]


def inputs(A: dict, D: str, trend_on: bool = True):
    """Rules 2-3 for event date D: (F, mu, errors) or a reason string. A maps ISO dates to published values."""
    def fc(d: date):
        back = [A.get((d - timedelta(days=k)).isoformat()) for k in range(1, int(P["trend_days"]) + 2)]
        if any(x is None for x in back):
            return None
        mu = (back[0] - back[-1]) / float(P["trend_days"]) if trend_on else 0.0
        return back[0] + mu, mu
    dd = date.fromisoformat(D)
    f = fc(dd)
    if f is None:
        return "no_trend_inputs"
    errs = []
    d = dd - timedelta(days=1)
    lo = date.fromisoformat(P["date_from"])
    while d >= lo and len(errs) < int(P["error_window_days"]):
        a = A.get(d.isoformat())
        g = fc(d)
        if a is not None and g is not None:
            errs.append(a - g[0])
        d -= timedelta(days=1)
    if len(errs) < int(P["error_min_count"]):
        return "few_errors"
    return f[0], f[1], errs


def prob(F: float, errs: list, k: float) -> float:
    """Rule 3: P(A(D) > k) from the empirical errors, with half a count of smoothing."""
    n_above = sum(1 for e in errs if F + e > k + 1e-12)
    return (n_above + 0.5) / (len(errs) + 1.0)


# ---------------------------------------------------------------- phase: candles

def chunk_plan(a: int, b: int, tks: list) -> list:
    """Batch requests for live-route candles of `tks` from a to b (at most candle_max_periods ticker-minutes and
    candle_max_tickers tickers a request): split by tickers, and by time when one ticker's window is too long."""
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


def plan_jobs(events: list) -> list:
    jobs = []
    for e in events:
        a, b = e["open"], e["close"]
        hist = sorted(x[0] for x in e["strikes"] if x[3] == "historical/markets")
        live = sorted(x[0] for x in e["strikes"] if x[3] == "markets")
        for tk in hist:
            jobs.append(["h", e["event"], [tk], a, b, f"{e['event']}-h-{tk.split('-')[-1]}"])
        for j, (tks, ca, cb) in enumerate(chunk_plan(a, b, live) if live else []):
            jobs.append(["l", e["event"], list(tks), ca, cb, f"{e['event']}-l-{j}"])
    return jobs


def cand_file(name: str):
    return CANDLE_DIR / f"{name}.json.gz"


def rows_of(candles: list) -> list:
    return [[int(cd["end_period_ts"]), dollars(cd.get("yes_bid")), dollars(cd.get("yes_ask"))]
            for cd in (candles or []) if cd.get("end_period_ts")]


def candle_job(job):
    kind, ev, tks, a, b, name = job
    f = cand_file(name)
    if f.exists():
        return job, "done"
    if late():
        return job, "late"
    if kind == "h":
        r = get_retry(f"{K}/historical/markets/{tks[0]}/candlesticks", start_ts=a, end_ts=b, period_interval=1)
        got = {tks[0]: rows_of(r.get("candlesticks"))}
    else:
        r = get_retry(f"{K}/markets/candlesticks", market_tickers=",".join(tks), start_ts=a, end_ts=b,
                      period_interval=1)
        got = {tk: [] for tk in tks}
        for m in r.get("markets") or []:
            got[m.get("market_ticker")] = rows_of(m.get("candlesticks"))
    wgz(f, got)
    return job, "new"


def cmd_candles() -> int:
    rate()
    events, _ = build_events(rgz(LOGS / "listing.json.gz"))
    jobs = plan_jobs(events)
    errs = Counter()

    def one(j):
        try:
            return candle_job(j)
        except Exception as e:  # noqa: BLE001
            return j, f"fail {e!r}"[:300]

    for _ in range(3):
        todo = [j for j in jobs if not cand_file(j[5]).exists()]
        if not todo or late():
            break
        with ThreadPoolExecutor(4) as ex:
            for j, st in ex.map(one, todo):
                if st.startswith("fail"):
                    errs[j[5]] += 1
                    if sum(errs.values()) <= 20:
                        print(j[5], st)
                if late():
                    break
    left = [j for j in jobs if not cand_file(j[5]).exists()]
    summ = {"requests": len(jobs), "left": len(left), "failed_names": sorted({j[5] for j in left})[:50],
            "by_kind": dict(Counter(j[0] for j in jobs)), "errors_this_run": sum(errs.values()),
            "complete": not left}
    c.write_json(WORK / "candles_summary.json", summ)
    status = "complete" if not left else ("incomplete" if late() else "failed_some")
    print(json.dumps({"phase": "candles", "status": status, "requests": len(jobs), "left": len(left)}))
    return 3 if (left and late()) else 0


def load_grids(events: list) -> dict:
    """ticker -> (ends, quotes) sorted by candle end; quotes are (bid, ask)."""
    out = {}
    for j in plan_jobs(events):
        f = cand_file(j[5])
        if not f.exists():
            continue
        for tk, rows in rgz(f).items():
            rows = sorted(rows, key=lambda r: r[0])
            out[tk] = ([r[0] for r in rows], [(r[1], r[2]) for r in rows])
    return out


def standing(grid, t: int):
    """The quote standing at t: the close of the last candle ending at or before t, or None."""
    if grid is None:
        return None
    ends, qs = grid
    i = bisect.bisect_right(ends, t) - 1
    return qs[i] if i >= 0 else None


# ---------------------------------------------------------------- phase: sim (rules 4-8)

def decision_hours(e: dict, prev: dict | None) -> list:
    if prev is None:
        return []
    start = max(e["open"] + int(P["first_decision_after_open_min"]) * 60,
                prev["exp"] + int(P["after_prev_expiration_min"]) * 60)
    start = -(-start // 3600) * 3600
    end = e["close"] - int(P["last_decision_before_close_min"]) * 60
    return list(range(start, end + 1, 3600))


def sides_at(strikes: list, grids: dict, t: int, F: float, errs: list, counts: Counter):
    """All (edge, side, ticker, strike, price, result, p_model, mid) available at t (rule 5)."""
    lo, hi = float(P["price_min"]), float(P["price_max"])
    out = []
    for tk, k_, res, _route in strikes:
        q = standing(grids.get(tk), t)
        if q is None:
            continue
        bid, ask = q
        if bid is not None and ask is not None and 0 < ask <= bid < 1:
            counts["crossed_quote"] += 1
            continue
        p = prob(F, errs, k_)
        mid = (bid + ask) / 2 if (bid is not None and ask is not None and 0 < bid < ask < 1) else None
        if ask is not None and lo <= ask <= hi:
            out.append((p - ask, "yes", tk, k_, ask, res, p, mid))
        if bid is not None and lo <= 1 - bid <= hi:
            out.append((bid - p, "no", tk, k_, 1 - bid, res, p, mid))
    return out


def scan(e: dict, prev: dict | None, grids: dict, inp, counts: Counter, arm: str):
    """Rules 4-7 for one event and one arm: the position (dict) or None."""
    if isinstance(inp, str):
        counts[f"skip_{inp}"] += 1
        return None
    F, mu, errs = inp
    hours = decision_hours(e, prev)
    if not hours:
        counts["skip_no_decision_hour"] += 1
        return None
    counts["events_scanned"] += 1
    for t in hours:
        cands = sides_at(e["strikes"], grids, t, F, errs, counts)
        if not cands:
            counts["hours_no_quote"] += 1
            continue
        best = max(cands, key=lambda x: (x[0], -abs(x[3] - F)))
        if best[0] < float(P["edge_min"]) - 1e-12:
            continue
        counts["signals"] += 1
        edge, side, tk, k_, price, res, p, mid = best
        q2 = standing(grids.get(tk), t + int(P["fill_delay_min"]) * 60)
        fill = None
        if q2 is not None:
            b2, a2 = q2
            fill = a2 if side == "yes" else (None if b2 is None else 1 - b2)
        if fill is None or not (float(P["price_min"]) <= fill <= float(P["price_max"])) or \
                fill > price + float(P["fill_slack"]) + 1e-9:
            counts["missed"] += 1
            continue
        won = (res == "yes") if side == "yes" else (res == "no")
        q_s = fill + float(P["stress_add"])
        return {"arm": arm, "event": e["event"], "date": e["date"], "t": t, "side": side, "ticker": tk, "strike": k_,
                "decision_price": round(price, 4), "fill": round(fill, 4), "edge": round(edge, 4),
                "p_model_yes": round(p, 4), "mid_yes": None if mid is None else round(mid, 4),
                "F": round(F, 5), "mu": round(mu, 5), "A_prev": None, "won": won, "result": res,
                "pnl": round(pnl(won, fill), 4), "pnl_stress": round(pnl(won, q_s), 4), "fee": fee(fill)}
    return None


def book(pos: list, months: float, key: str = "pnl") -> dict:
    by_date = defaultdict(float)
    for p in pos:
        by_date[p["date"]] += p[key]
    xs = [by_date[d] for d in sorted(by_date)]
    m, t = c.mean_t(xs)
    tot = sum(xs)
    bank = float(P["bank_usd"])
    best = max(xs) if xs else 0.0
    return {"positions": len(pos), "dates": len(xs), "usd": round(tot, 4), "mean_date_usd": m,
            "sd_date_usd": statistics.stdev(xs) if len(xs) > 1 else None, "t": t,
            "pct_month": (tot / bank / months * 100) if months > 0 else 0.0,
            "pct_month_without_best": ((tot - best) / bank / months * 100) if months > 0 else 0.0,
            "usd_month": (tot / months) if months > 0 else 0.0, "best_date_usd": best,
            "won": sum(1 for p in pos if p["won"]),
            "mean_fill": statistics.mean([p["fill"] for p in pos]) if pos else None,
            "mean_pnl_per_contract_c": (tot / len(pos) / N * 100) if pos else None}


def split(pos: list, keyf) -> dict:
    g = defaultdict(list)
    for p in pos:
        g[keyf(p)].append(p)
    out = {}
    for k_, ps in sorted(g.items(), key=lambda kv: str(kv[0])):
        xs = [p["pnl"] for p in ps]
        m, t = c.mean_t(xs)
        out[str(k_)] = {"n": len(ps), "usd": round(sum(xs), 2), "won": sum(p["won"] for p in ps),
                        "mean_fill": round(statistics.mean([p["fill"] for p in ps]), 4), "t": t}
    return out


def corr(xs: list, ys: list):
    if len(xs) < 3:
        return None
    mx, my = statistics.mean(xs), statistics.mean(ys)
    sxx = sum((x - mx) ** 2 for x in xs)
    syy = sum((y - my) ** 2 for y in ys)
    sxy = sum((x - mx) * (y - my) for x, y in zip(xs, ys))
    return sxy / math.sqrt(sxx * syy) if sxx > 0 and syy > 0 else None


def slope(xs: list, ys: list):
    if len(xs) < 3:
        return None
    mx, my = statistics.mean(xs), statistics.mean(ys)
    sxx = sum((x - mx) ** 2 for x in xs)
    return sum((x - mx) * (y - my) for x, y in zip(xs, ys)) / sxx if sxx > 0 else None


def implied_median(strikes: list, grids: dict, t: int):
    """The strike where the YES midpoint (two-sided quotes) first falls through 50¢, interpolated; None if none."""
    pts = []
    for tk, k_, _res, _r in strikes:
        q = standing(grids.get(tk), t)
        if q is None or q[0] is None or q[1] is None or not (0 < q[0] < q[1] < 1):
            continue
        pts.append((k_, (q[0] + q[1]) / 2))
    pts.sort()
    for (k1, m1), (k2, m2) in zip(pts, pts[1:]):
        if m1 >= 0.5 > m2:
            return k1 + (m1 - 0.5) / (m1 - m2) * (k2 - k1)
    return None


def tape_check(pos: list) -> dict:
    """Information: contracts that takers bought on the position's side at or under its fill within 60 s after the
    fill minute, for up to tape_reads_max positions spread over the sample."""
    rate()
    if not pos:
        return {"read": 0}
    step = max(1, len(pos) // int(P["tape_reads_max"]))
    pick = pos[::step][:int(P["tape_reads_max"])]
    got, errors, routes = [], 0, Counter()
    for p in pick:
        a = p["t"] + int(P["fill_delay_min"]) * 60
        b = a + int(P["tape_window_s"])
        tr = None
        for route in ("markets/trades", "historical/trades"):
            try:
                r = get_retry(f"{K}/{route}", ticker=p["ticker"], min_ts=a, max_ts=b, limit=1000)
                tr = r.get("trades") or []
                routes[route] += 1
                if tr:
                    break
            except Exception:  # noqa: BLE001
                continue
        if tr is None:
            errors += 1
            continue
        n_ = 0.0
        for x in tr:
            if x.get("taker_side") != p["side"]:
                continue
            pr = num(x.get(f"{p['side']}_price_dollars"))
            if pr is None:
                pr = num(x.get(f"{p['side']}_price"))
                pr = None if pr is None else pr / 100.0
            cnt = num(x.get("count_fp"))
            if cnt is None:
                cnt = num(x.get("count")) or 0.0
            if pr is not None and pr <= p["fill"] + 1e-9:
                n_ += cnt
        got.append(n_)
    return {"read": len(pick), "errors": errors, "routes": dict(routes),
            "share_at_least_stake": (sum(1 for x in got if x >= N) / len(got)) if got else None,
            "median_contracts": statistics.median(got) if got else None}


def cmd_sim() -> int:
    rows = rgz(LOGS / "listing.json.gz")
    lsum = c.read_json(WORK / "list_summary.json") or {}
    csum = c.read_json(WORK / "candles_summary.json") or {}
    events, ecnt = build_events(rows)
    by_date = {e["date"]: e for e in events}
    A = {e["date"]: e["A"] for e in events if e["A"] is not None}
    counts = {"rule": Counter(), "placebo": Counter()}
    pos = {"rule": [], "placebo": []}
    eligible, mech_x, mech_y, imp_x, imp_y, chg_x, chg_y = [], [], [], [], [], [], []
    for d in all_dates():
        e = by_date.get(d)
        if e is None:
            counts["rule"]["date_not_listed"] += 1
            continue
        grids = load_grids([e])   # one event's candles at a time
        prev = by_date.get((date.fromisoformat(d) - timedelta(days=1)).isoformat())
        inp = inputs(A, d, True)
        if not isinstance(inp, str):
            eligible.append(d)
            if e["A"] is not None:
                chg_x.append(inp[1])
                chg_y.append(e["A"] - A[(date.fromisoformat(d) - timedelta(days=1)).isoformat()])
            hrs = decision_hours(e, prev)
            if hrs:
                km = implied_median(e["strikes"], grids, hrs[0])
                if km is not None:
                    a_prev = A[(date.fromisoformat(d) - timedelta(days=1)).isoformat()]
                    imp_x.append(inp[1])
                    imp_y.append(km - a_prev)
        for arm, on in (("rule", True), ("placebo", False)):
            inp_arm = inp if (on or isinstance(inp, str)) else inputs(A, d, False)
            p = scan(e, prev, grids, inp_arm, counts[arm], arm)
            if p is not None:
                p["A_prev"] = A.get((date.fromisoformat(d) - timedelta(days=1)).isoformat())
                pos[arm].append(p)
    months = len(eligible) / float(P["days_per_month"])
    res = {arm: book(pos[arm], months) for arm in pos}
    stress = book(pos["rule"], months, "pnl_stress")
    rp = pos["rule"]
    # mechanism numbers (information)
    br_model, br_mid, br_dates = [], [], []
    for p in rp:
        if p["mid_yes"] is None:
            continue
        y = 1.0 if p["result"] == "yes" else 0.0
        br_model.append((p["p_model_yes"] - y) ** 2)
        br_mid.append((p["mid_yes"] - y) ** 2)
        br_dates.append(p["date"])
    bdiff = [b - a for a, b in zip(br_model, br_mid)]
    bm, bt = c.mean_t(bdiff)
    fill_dev = [(p["fill"] - p["decision_price"]) * 100 for p in rp]
    tape = tape_check(rp)
    n_listed = sum(1 for d in all_dates() if d in by_date)
    value_missing = sum(1 for d in all_dates() if d in by_date and by_date[d]["A"] is None)
    jobs_total = int(csum.get("requests") or 0)
    rule = res["rule"]
    metrics = {
        "units": rule["dates"],
        "t": rule["t"] if rule["t"] is not None else 0.0,
        "pct_month": rule["pct_month"],
        "stress_pct_month": stress["pct_month"],
        "pct_month_without_best": rule["pct_month_without_best"],
        "usd_month": rule["usd_month"],
        "bank_usd": float(P["bank_usd"]),
        "positions": rule["positions"],
        "list_failed_routes": len(lsum.get("failed_routes") or []) if lsum else 1,
        "candles_failed_share": (int(csum.get("left") or 0) / jobs_total) if jobs_total else 1.0,
        "value_missing_share": (value_missing / n_listed) if n_listed else 1.0,
        "eligible_dates": len(eligible),
        "placebo_pct_month": res["placebo"]["pct_month"],
        "placebo_t": res["placebo"]["t"] if res["placebo"]["t"] is not None else 0.0,
        "trend_corr": corr(chg_x, chg_y) if chg_x else 0.0,
        "price_trend_slope": slope(imp_x, imp_y) if imp_x else 0.0,
        "brier_gain_vs_mid": bm if bm is not None else 0.0,
        "brier_gain_t": bt if bt is not None else 0.0,
        "fill_vs_decision_c": statistics.mean(fill_dev) if fill_dev else 0.0,
    }
    metrics = {k_: (0.0 if v is None else float(v)) for k_, v in metrics.items()}
    out = {
        "metrics": metrics,
        "rule": rule, "stress": stress, "placebo": res["placebo"],
        "counts": {arm: dict(counts[arm]) for arm in counts}, "events": ecnt,
        "listed_dates": n_listed, "value_missing": value_missing, "months": months,
        "fee_type": lsum.get("fee_type"), "fee_multiplier": lsum.get("fee_multiplier"),
        "by_month": split(rp, lambda p: p["date"][:7]),
        "by_side": split(rp, lambda p: p["side"]),
        "by_fill_band": split(rp, lambda p: "05-35" if p["fill"] < 0.35 else ("35-65" if p["fill"] < 0.65 else
                                                                               "65-95")),
        "by_edge": split(rp, lambda p: "08-12" if p["edge"] < 0.12 else ("12-20" if p["edge"] < 0.20 else "20+")),
        "by_hour_utc": split(rp, lambda p: datetime.fromtimestamp(p["t"], UTC).strftime("%H")),
        "placebo_by_side": split(pos["placebo"], lambda p: p["side"]),
        "mechanism": {"trend_corr_n": len(chg_x), "implied_n": len(imp_x),
                      "implied_move_mean_c": statistics.mean(imp_y) * 100 if imp_y else None,
                      "trend_mean_c": statistics.mean(imp_x) * 100 if imp_x else None,
                      "implied_minus_trend_mean_c": (statistics.mean([y - x for x, y in zip(imp_x, imp_y)]) * 100
                                                     if imp_x else None),
                      "abs_trend_mean_c": statistics.mean([abs(x) for x in chg_x]) * 100 if chg_x else None,
                      "brier_n": len(bdiff)},
        "tape": tape,
    }
    c.write_json(HERE / "results.json", out)
    wgz(WORK / "positions.json.gz", pos)
    print(json.dumps({"phase": "sim", **{k_: (round(v, 4) if isinstance(v, float) else v)
                                          for k_, v in metrics.items()}}))
    return 0


def main() -> int:
    cmd = sys.argv[1] if len(sys.argv) > 1 else ""
    if cmd == "list":
        return cmd_list()
    if cmd == "candles":
        return cmd_candles()
    if cmd == "sim":
        return cmd_sim()
    print(__doc__)
    return 2


if __name__ == "__main__":
    sys.exit(main())
