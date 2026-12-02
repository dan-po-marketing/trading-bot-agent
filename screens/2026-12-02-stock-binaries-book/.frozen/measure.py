"""Measurement of strategy 41 at the recorded ask (lead directive 2026-12-01, item 1). Rules: PROTOCOL.md; every number
in params.json. It reads the order-book record (lab/books.py, set pm-updown), its market list, and Binance's 1-minute
archive. It never reads an outcome or a resolved price, and computes no profit.

    --run screens 2026-12-02-stock-binaries-book/measure.py selftest   # the rule's functions on synthetic books only
    --run screens 2026-12-02-stock-binaries-book/measure.py            # waits for the window, then measures

Exit codes: 0 done (selftest passed, or results.json written); 3 waiting (window or archive not complete yet; nothing
written); 1 a failure.
"""
from __future__ import annotations

import csv
import gzip
import io
import json
import math
import statistics
import sys
import urllib.error
import urllib.request
import zipfile
from bisect import bisect_left, bisect_right
from collections import defaultdict
from datetime import date, datetime, timedelta, timezone

from lab import books
from lab import common as c

HERE = c.ROOT / "screens" / "2026-12-02-stock-binaries-book"
LOGS = c.ROOT / "logs" / "screen-2026-12-02-stock-binaries-book"     # git-ignored download cache
P = json.loads((HERE / "params.json").read_text())
SET = P["set"]
BV = "https://data.binance.vision/data/futures/um/daily/klines"
WAIT = 3
UTC = timezone.utc
EPS = P["float_eps"]

HOLIDAYS = {date.fromisoformat(x) for x in P["nyse_holidays"]}
EARLY = {date.fromisoformat(k): tuple(v) for k, v in P["early_closes_et"].items()}
DST = [(datetime(2026, 3, 8, 7, tzinfo=UTC), datetime(2026, 11, 1, 6, tzinfo=UTC)),
       (datetime(2027, 3, 14, 7, tzinfo=UTC), datetime(2027, 11, 7, 6, tzinfo=UTC))]


# ---------------------------------------------------------------- calendar (Eastern time, NYSE days)

def et_off(t: datetime) -> int:
    return 4 if any(a <= t < b for a, b in DST) else 5


def et_ts(d: date, hour: int, minute: int = 0) -> int:
    naive = datetime(d.year, d.month, d.day, hour, minute, tzinfo=UTC)
    return int((naive + timedelta(hours=et_off(naive + timedelta(hours=5)))).timestamp())


def et_dt(ts: int) -> datetime:
    t = datetime.fromtimestamp(ts, UTC)
    return t - timedelta(hours=et_off(t))


def trading(d: date) -> bool:
    return d.weekday() < 5 and d not in HOLIDAYS


def prev_trading(d: date) -> date:
    d -= timedelta(days=1)
    while not trading(d):
        d -= timedelta(days=1)
    return d


def next_trading(d: date) -> date:
    d += timedelta(days=1)
    while not trading(d):
        d += timedelta(days=1)
    return d


def close_ts(d: date) -> int:
    """The official close of trading day d: 16:00 ET, or 13:00 ET on an early-close day."""
    h, m = EARLY.get(d, (16, 0))
    return et_ts(d, h, m)


def decision_times(D: date) -> list[int]:
    """17, 21, 01, 05, 09 ET from C + 1 h through 09:00 ET on D (screen 25, rule 2)."""
    cday = prev_trading(D)
    c_ts, last = close_ts(cday), et_ts(D, 9)
    out, d = set(), cday
    while d <= D:
        for hr in P["decision_hours_et"]:
            t = et_ts(d, hr)
            if c_ts + 3600 <= t <= last:
                out.add(t)
        d += timedelta(days=1)
    return sorted(out)


# ---------------------------------------------------------------- books

def side_asks(row: dict, k: int) -> list[list[float]]:
    """Asks of side k (0 Up, 1 Down), best first, from the recorded Up book: Down asks = 1 - Up bids, same sizes."""
    if k == 0:
        lv = [[float(p), float(s)] for p, s in row["asks"]]
    else:
        lv = [[1.0 - float(p), float(s)] for p, s in row["bids"]]
    return sorted((x for x in lv if 0 < x[0] < 1 and x[1] > 0), key=lambda x: x[0])


def walk(levels: list[list[float]], usd: float) -> float | None:
    """Average price of buying `usd` dollars by walking the levels (best first); None when they hold less."""
    left, shares = usd, 0.0
    for p, s in levels:
        cost = p * s
        if left <= cost + 1e-12:
            shares += left / p
            left = 0.0
            break
        shares += s
        left -= cost
    if left > 1e-9 or shares <= 0:
        return None
    return usd / shares


def spread(row: dict) -> float | None:
    """Best ask - best bid of the Up book; the Down book's spread is the same (mirror)."""
    a = side_asks(row, 0)
    b = sorted((float(p) for p, s in row["bids"] if 0 < float(p) < 1 and float(s) > 0), reverse=True)
    return a[0][0] - b[0] if a and b else None


def best_ask_usd(row: dict, k: int) -> float | None:
    lv = side_asks(row, k)
    return lv[0][0] * lv[0][1] if lv else None


# ---------------------------------------------------------------- model (screen 25, rules 1 and 3)

def phi(x: float) -> float:
    return 0.5 * (1 + math.erf(x / math.sqrt(2)))


def p_up(m_t: float, m_c: float, sig: float, ts: int, c_ts: int, open_ts: int) -> float:
    h = (ts - c_ts) / 3600
    T = (open_ts - c_ts) / 3600
    f = (1 - P["w_closed"]) + P["w_closed"] * (1 - h / T)
    return phi(math.log(m_t / m_c) / (sig * math.sqrt(f)))


def m_at(keys: list[int], closes: dict[int, float], ts: int) -> float | None:
    """Close of the latest 1-minute bar that ended at or before ts, if it ended at most perp_max_age_s before ts."""
    i = bisect_right(keys, ts) - 1
    if i < 0 or ts - keys[i] > P["perp_max_age_s"]:
        return None
    return closes[keys[i]]


def sigma(keys: list[int], closes: dict[int, float], cday: date) -> float | None:
    """sd of log returns between consecutive trading-day closes, the 20 returns ending at C; >= 15 required."""
    cl, d = [], cday
    while len(cl) < P["sigma_n"] + 1:
        cl.append(m_at(keys, closes, close_ts(d)))
        d = prev_trading(d)
    rets = [math.log(a / b) for a, b in zip(cl[:-1], cl[1:]) if a and b]
    if len(rets) < P["sigma_min"]:
        return None
    s = statistics.stdev(rets)
    return s if s > 0 else None


# ---------------------------------------------------------------- perps (Binance 1-minute archive)

def perp_day(tk: str, d: date):
    """{bar end (unix s): close} for one UTC day, None when the archive has no file (404/403)."""
    path = LOGS / "perps" / f"{tk}-{d.isoformat()}.json.gz"
    if path.exists():
        return {int(k): v for k, v in json.loads(gzip.decompress(path.read_bytes())).items()}
    sym = f"{tk}USDT"
    try:
        b = c._send(urllib.request.Request(f"{BV}/{sym}/1m/{sym}-1m-{d.isoformat()}.zip", headers=c.HEADERS))
    except urllib.error.HTTPError as e:
        if e.code in (403, 404):
            return None
        raise
    z = zipfile.ZipFile(io.BytesIO(b))
    out = {}
    for r in csv.reader(io.StringIO(z.read(z.namelist()[0]).decode())):
        if not r or not r[0][:1].isdigit():
            continue
        ot = int(r[0])
        ot = ot // 1000 if ot > 10 ** 14 else ot          # microseconds in some newer archives
        out[(ot + 60_000) // 1000] = float(r[4])
    path.parent.mkdir(parents=True, exist_ok=True)
    tmp = path.with_suffix(".tmp")
    tmp.write_bytes(gzip.compress(json.dumps(out, separators=(",", ":")).encode()))
    tmp.replace(path)
    return out


def load_perps(days: list[date]) -> tuple[dict, dict, list]:
    """Per ticker: sorted bar-end keys and closes. Returns (keys, closes, missing). Raises SystemExit(WAIT) while a
    recent day's file is not published yet."""
    from concurrent.futures import ThreadPoolExecutor
    jobs = [(tk, d) for tk in P["universe"] for d in days]
    with ThreadPoolExecutor(6) as ex:
        got = list(ex.map(lambda j: (j, perp_day(*j)), jobs))
    today = datetime.now(UTC).date()
    missing = [(tk, d.isoformat()) for (tk, d), v in got if v is None]
    recent = [m for m in missing if (today - date.fromisoformat(m[1])).days < P["archive_wait_days"]]
    if recent:
        print(f"waiting for Binance's archive: {len(recent)} recent day files not published yet, e.g. {recent[:3]}")
        raise SystemExit(WAIT)
    closes: dict[str, dict[int, float]] = defaultdict(dict)
    for (tk, d), v in got:
        if v:
            closes[tk].update(v)
    keys = {tk: sorted(v) for tk, v in closes.items()}
    return keys, dict(closes), missing


# ---------------------------------------------------------------- the record

def snapshot_ts(start: int, end: int) -> list[int]:
    return [s["ts"] for s in books.raw(SET, start, end)]


def first_in(ts_list: list[int], lo: int, hi: int) -> int | None:
    i = bisect_left(ts_list, lo)
    return ts_list[i] if i < len(ts_list) and ts_list[i] <= hi else None


def window(ts_list: list[int], last: int) -> dict:
    """Judge target days from first_target_day in order. A day is judged once the record reaches its last decision time
    + the snapshot lags + record_margin_s. Qualifying: >= day_coverage_min of its decision times have a decision
    snapshot. Done at days_needed qualifying days, or after max_trading_days judged days (then void)."""
    D = date.fromisoformat(P["first_target_day"])
    D = D if trading(D) else next_trading(D)
    judged, qual = [], []
    while len(judged) < P["max_trading_days"] and len(qual) < P["days_needed"]:
        dts = decision_times(D)
        need = dts[-1] + P["decision_snapshot_max_lag_s"] + P["fill_snapshot_max_lag_s"] + P["record_margin_s"]
        if last < need:
            return {"done": False, "judged": judged, "qualifying": qual, "next": D.isoformat()}
        have = [t for t in dts if first_in(ts_list, t, t + P["decision_snapshot_max_lag_s"]) is not None]
        cov = len(have) / len(dts)
        row = {"D": D.isoformat(), "decision_times": len(dts), "with_snapshot": len(have), "coverage": round(cov, 4)}
        judged.append(row)
        if cov >= P["day_coverage_min"] - EPS:
            qual.append(row)
        D = next_trading(D)
    return {"done": True, "judged": judged, "qualifying": qual, "next": None}


# ---------------------------------------------------------------- the forward rule, applied to recorded books

def evaluate(row: dict, pu: float) -> tuple | None:
    """The signal at a decision snapshot: (side, edge, ask, p_side) of the side with the larger edge >= theta, else None.
    The ask is the average price of buying stake_usd by walking that side's recorded levels."""
    best = None
    for k in (0, 1):
        a = walk(side_asks(row, k), P["stake_usd"])
        if a is None or not 0 < a < 1:
            continue
        p_side = pu if k == 0 else 1 - pu
        e = p_side - a
        if e >= P["theta"] - EPS and (best is None or e > best[1]):
            best = (k, e, a, p_side)
    return best


def try_fill(snap_rows: dict | None, mid: int, k: int, ask_d: float) -> tuple[str, float | None]:
    """At the fill snapshot: ('fill', price) if stake_usd can be bought at an average price <= ask_d + fill_tolerance."""
    if snap_rows is None:
        return "no_fill_snapshot", None
    row = snap_rows.get(mid)
    if row is None:
        return "absent_at_fill", None
    a = walk(side_asks(row, k), P["stake_usd"])
    if a is None:
        return "depth_at_fill", None
    if a <= ask_d + P["fill_tolerance"] + EPS:
        return "fill", a
    return "moved", a


def measure(ts_list: list[int], qual: list[dict]) -> dict:
    meta = books.markets(SET)
    if not meta:
        raise SystemExit("no market list for set pm-updown (lab/bookdata/pm-updown/markets.json): cannot measure")
    days = [date.fromisoformat(r["D"]) for r in qual]
    # the record's rows around each decision time (decision, fill and survival snapshots)
    spans = []
    for D in days:
        for t in decision_times(D):
            spans.append((t, t + P["decision_snapshot_max_lag_s"] + P["fill_snapshot_max_lag_s"]
                          + P["survival_horizon_s"]))
    rows_at: dict[int, dict] = {}
    lo, hi = min(a for a, _ in spans), max(b for _, b in spans)
    for s in books.raw(SET, lo, hi):
        if any(a <= s["ts"] <= b for a, b in spans):
            rows_at[s["ts"]] = {int(r[0]): {"bids": r[2], "asks": r[3]} for r in s["rows"]}
    # perps: every UTC day from the first sigma close to the last decision time
    first_c = prev_trading(days[0])
    d0 = first_c
    for _ in range(P["sigma_n"] + 1):
        d0 = prev_trading(d0)
    perp_days = [d0 + timedelta(days=i) for i in range((days[-1] - d0).days + 1)]
    keys, closes, missing = load_perps(perp_days)

    by_day_markets = defaultdict(list)
    for mid, m in meta.items():
        if m.get("ticker") in P["universe"] and m.get("end_ts"):
            D = et_dt(int(m["end_ts"])).date()
            if D in days:
                by_day_markets[D].append(mid)

    units, signals, fills = 0, [], []
    skips = defaultdict(int)
    fill_reasons = defaultdict(int)
    by_hour = defaultdict(lambda: {"decision_times": 0, "signals": 0, "fills": 0})
    by_tk = defaultdict(lambda: {"markets": 0, "market_decisions": 0, "signals": 0, "fills": 0})
    spreads, spreads_by_hour, usd_best = [], defaultdict(list), {0: [], 1: []}
    can_buy = {0: [0, 0], 1: [0, 0]}
    per_day = []
    for D in days:
        cday = prev_trading(D)
        c_ts, open_ts = close_ts(cday), et_ts(D, 9, 30)
        mids = sorted(by_day_markets.get(D, []))
        tk_of = {mid: meta[mid]["ticker"] for mid in mids}
        for mid in mids:
            by_tk[tk_of[mid]]["markets"] += 1
        sig, m_c = {}, {}
        for tk in set(tk_of.values()):
            if tk in keys:
                sig[tk] = sigma(keys[tk], closes[tk], cday)
                m_c[tk] = m_at(keys[tk], closes[tk], c_ts)
        held = set()
        d_signals = d_fills = d_units = 0
        for t in decision_times(D):
            ts_d = first_in(ts_list, t, t + P["decision_snapshot_max_lag_s"])
            if ts_d is None:
                continue
            units += 1
            d_units += 1
            hr = et_dt(t).hour
            by_hour[hr]["decision_times"] += 1
            snap = rows_at.get(ts_d, {})
            ts_f = first_in(ts_list, ts_d + P["fill_snapshot_min_lag_s"], ts_d + P["fill_snapshot_max_lag_s"])
            for mid in mids:
                tk = tk_of[mid]
                if mid in held:
                    continue
                row = snap.get(mid)
                if row is None:
                    skips["absent_from_decision_snapshot"] += 1
                    continue
                by_tk[tk]["market_decisions"] += 1
                sp = spread(row)
                if sp is not None:
                    spreads.append(sp)
                    spreads_by_hour[hr].append(sp)
                for k in (0, 1):
                    u = best_ask_usd(row, k)
                    if u is not None:
                        usd_best[k].append(u)
                    can_buy[k][1] += 1
                    if walk(side_asks(row, k), P["stake_usd"]) is not None:
                        can_buy[k][0] += 1
                if tk not in keys or sig.get(tk) is None or m_c.get(tk) is None:
                    skips["no_sigma_or_close"] += 1
                    continue
                m_t = m_at(keys[tk], closes[tk], ts_d)
                if m_t is None:
                    skips["no_perp_bar"] += 1
                    continue
                pu = p_up(m_t, m_c[tk], sig[tk], ts_d, c_ts, open_ts)
                best = evaluate(row, pu)
                if best is None:
                    continue
                k, e, a_d, p_side = best
                status, a_f = try_fill(rows_at.get(ts_f) if ts_f is not None else None, mid, k, a_d)
                fill_reasons[status] += 1
                # survival (information): consecutive later snapshots within the horizon whose stake_usd price for
                # this side stays <= the decision ask + fill_tolerance
                surv = 0
                j = bisect_right(ts_list, ts_d)
                while j < len(ts_list) and ts_list[j] <= ts_d + P["survival_horizon_s"]:
                    r2 = rows_at.get(ts_list[j], {}).get(mid)
                    a2 = walk(side_asks(r2, k), P["stake_usd"]) if r2 else None
                    if a2 is None or a2 > a_d + P["fill_tolerance"] + EPS:
                        break
                    surv += 1
                    j += 1
                rec = {"D": D.isoformat(), "tk": tk, "market": mid, "t": t, "ts_d": ts_d, "ts_f": ts_f, "hour_et": hr,
                       "side": "Up" if k == 0 else "Down", "p": round(p_side, 4), "ask_d": round(a_d, 4),
                       "edge": round(e, 4), "ask_f": None if a_f is None else round(a_f, 4), "status": status,
                       "survived_snapshots": surv}
                signals.append(rec)
                d_signals += 1
                by_hour[hr]["signals"] += 1
                by_tk[tk]["signals"] += 1
                if status == "fill":
                    held.add(mid)
                    fills.append(rec)
                    d_fills += 1
                    by_hour[hr]["fills"] += 1
                    by_tk[tk]["fills"] += 1
        per_day.append({"D": D.isoformat(), "markets": len(mids), "units": d_units, "signals": d_signals,
                        "fills": d_fills})

    def q(xs):
        if not xs:
            return None
        xs = sorted(xs)
        return {"n": len(xs), "p25": xs[len(xs) // 4], "median": statistics.median(xs), "p75": xs[3 * len(xs) // 4]}

    nd = len(days)
    metrics = {"units": units, "qualifying_days": nd, "signals": len(signals), "fills": len(fills),
               "signals_per_day": len(signals) / nd if nd else 0.0, "fills_per_day": len(fills) / nd if nd else 0.0,
               "fill_share": len(fills) / len(signals) if signals else 0.0,
               "markets_in_universe": sum(len(v) for v in by_day_markets.values())}
    info = {"skips": dict(skips), "fill_status": dict(fill_reasons), "per_day": per_day,
            "by_hour_et": {str(h): v for h, v in sorted(by_hour.items())},
            "by_ticker": {k: v for k, v in sorted(by_tk.items())},
            "spread": q(spreads), "spread_by_hour_et": {str(h): q(v) for h, v in sorted(spreads_by_hour.items())},
            "usd_at_best_ask": {"Up": q(usd_best[0]), "Down": q(usd_best[1])},
            "share_stake_buyable": {"Up": can_buy[0][0] / can_buy[0][1] if can_buy[0][1] else None,
                                    "Down": can_buy[1][0] / can_buy[1][1] if can_buy[1][1] else None},
            "survived_snapshots": q([s["survived_snapshots"] for s in signals]),
            "edge_at_signal": q([s["edge"] for s in signals]),
            "perp_files_missing": missing}
    return {"metrics": metrics, "info": info, "signals": signals}


# ---------------------------------------------------------------- selftest (synthetic books only)

def selftest() -> None:
    lv = [[0.50, 30.0], [0.52, 100.0]]
    a = walk(lv, 25.0)
    assert abs(a - 25.0 / (30 + 10 / 0.52)) < 1e-12, a
    assert walk([[0.5, 10.0]], 25.0) is None
    assert abs(walk([[0.4, 62.5]], 25.0) - 0.4) < 1e-12
    row = {"bids": [[0.47, 100.0], [0.46, 50.0]], "asks": [[0.49, 40.0], [0.50, 200.0]]}
    assert side_asks(row, 1) == sorted([[1 - 0.47, 100.0], [1 - 0.46, 50.0]])
    assert abs(spread(row) - 0.02) < 1e-12
    assert abs(best_ask_usd(row, 0) - 0.49 * 40) < 1e-12
    assert abs(p_up(100.0, 100.0, 0.02, 1000, 0, 7200) - 0.5) < 1e-12
    assert p_up(101.0, 100.0, 0.02, 1000, 0, 7200) > 0.5 > p_up(99.0, 100.0, 0.02, 1000, 0, 7200)
    # calendar: Thursday 12-03 has 5 decision times from 12-02 17:00 ET (22:00 UTC); Monday 12-07 has 15
    d3 = decision_times(date(2026, 12, 3))
    assert len(d3) == 5 and d3[0] == int(datetime(2026, 12, 2, 22, tzinfo=UTC).timestamp()), d3
    assert d3[-1] == int(datetime(2026, 12, 3, 14, tzinfo=UTC).timestamp())
    assert len(decision_times(date(2026, 12, 7))) == 15
    assert close_ts(date(2026, 12, 24)) == int(datetime(2026, 12, 24, 18, tzinfo=UTC).timestamp())
    assert prev_trading(date(2026, 12, 28)) == date(2026, 12, 24) and not trading(date(2026, 12, 25))
    assert close_ts(date(2026, 12, 2)) == int(datetime(2026, 12, 2, 21, tzinfo=UTC).timestamp())
    # signal: model 0.62 for Up; Up asks walk to 0.53 -> edge 0.09 >= 0.08; Down side 0.38 - 0.48 < 0
    row = {"bids": [[0.52, 500.0]], "asks": [[0.53, 500.0]]}
    s = evaluate(row, 0.62)
    assert s is not None and s[0] == 0 and abs(s[2] - 0.53) < 1e-12, s
    assert evaluate(row, 0.60) is None                       # edge 0.07
    s2 = evaluate(row, 0.38)                                  # Down: p 0.62, ask 1 - 0.52 = 0.48 -> edge 0.14
    assert s2 is not None and s2[0] == 1 and abs(s2[2] - 0.48) < 1e-12, s2
    thin = {"bids": [[0.52, 5.0]], "asks": [[0.53, 5.0]]}    # $2.65 at the ask: a $25 stake cannot be bought
    assert evaluate(thin, 0.9) is None
    # fill: the next snapshot's walk must be <= decision ask + 1 cent
    ok = {7: {"bids": [[0.53, 500.0]], "asks": [[0.54, 500.0]]}}
    st, px = try_fill(ok, 7, 0, 0.53)
    assert st == "fill" and abs(px - 0.54) < 1e-12, (st, px)
    moved = {7: {"bids": [[0.53, 500.0]], "asks": [[0.545, 500.0]]}}
    assert try_fill(moved, 7, 0, 0.53)[0] == "moved"
    assert try_fill(ok, 8, 0, 0.53)[0] == "absent_at_fill"
    assert try_fill(None, 7, 0, 0.53)[0] == "no_fill_snapshot"
    assert try_fill({7: thin}, 7, 0, 0.53)[0] == "depth_at_fill"
    # Down fill reads the mirrored Up bids
    st, px = try_fill({7: {"bids": [[0.515, 500.0]], "asks": [[0.6, 1.0]]}}, 7, 1, 0.48)
    assert st == "fill" and abs(px - 0.485) < 1e-12, (st, px)
    assert try_fill({7: {"bids": [[0.505, 500.0]], "asks": [[0.6, 1.0]]}}, 7, 1, 0.48)[0] == "moved"   # 0.495
    # first snapshot inside a window
    tl = [100, 400, 700, 1000]
    assert first_in(tl, 401, 1000) == 700 and first_in(tl, 1001, 2000) is None and first_in(tl, 100, 100) == 100
    keys, closes = [60, 120, 780], {60: 1.0, 120: 2.0, 780: 3.0}
    assert m_at(keys, closes, 119) == 1.0 and m_at(keys, closes, 120) == 2.0 and m_at(keys, closes, 721) is None
    print("selftest ok")


# ---------------------------------------------------------------- main

def main() -> None:
    if sys.argv[1:] == ["selftest"]:
        selftest()
        return
    if sys.argv[1:]:
        raise SystemExit(f"unknown arguments {sys.argv[1:]}")
    last = books.last_ts(SET)
    if not last:
        print("no order-book record yet")
        raise SystemExit(WAIT)
    first = date.fromisoformat(P["first_target_day"])
    start = decision_times(first if trading(first) else next_trading(first))[0]
    ts_list = snapshot_ts(start, last)
    w = window(ts_list, last)
    print(f"record through {books.iso(last)}; days judged {len(w['judged'])}, qualifying {len(w['qualifying'])} "
          f"of {P['days_needed']}")
    for r in w["judged"]:
        print(f"  {r['D']}: {r['with_snapshot']}/{r['decision_times']} decision times with a snapshot "
              f"({r['coverage']:.0%}){'' if r in w['qualifying'] else ' - not qualifying'}")
    if not w["done"]:
        print(f"waiting: next day to judge {w['next']} (the window needs {P['days_needed']} qualifying trading days)")
        raise SystemExit(WAIT)
    if len(w["qualifying"]) < P["days_needed"]:
        res = {"metrics": {"units": sum(r["with_snapshot"] for r in w["qualifying"]),
                           "qualifying_days": len(w["qualifying"]), "fills_per_day": 0.0},
               "note": f"only {len(w['qualifying'])} qualifying days in {P['max_trading_days']} judged trading days: "
                       "void by protocol; no signal was computed", "judged": w["judged"]}
    else:
        res = measure(ts_list, w["qualifying"])
        res["judged"] = w["judged"]
    res["record_through"] = books.iso(last)
    res["computed_at"] = c.iso(c.now())
    c.write_json(HERE / "results.json", res)
    print(json.dumps(res["metrics"], indent=1))
    if "info" in res:
        print(json.dumps({k: res["info"][k] for k in ("fill_status", "by_hour_et", "spread", "usd_at_best_ask",
                                                       "share_stake_buyable", "survived_snapshots")}, indent=1))


if __name__ == "__main__":
    main()
