"""Second, wider measurement of family Q at the recorded ask (lead directive 2, item 2). Rules: PROTOCOL.md; every
number in params.json. It reads the order-book record (lab/books.py, set pm-updown), its market list, and Binance's
1-minute archive. It never reads an outcome or a resolved price, and computes no profit: the money and power figures
are arithmetic on screen 25's recorded stress edge, applied to the stakes this measurement fills.

    --run screens 2026-12-03-stock-binaries-wide/measure.py selftest   # the rule's functions on synthetic data only
    --run screens 2026-12-03-stock-binaries-wide/measure.py            # waits for the window, then measures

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

HERE = c.ROOT / "screens" / "2026-12-03-stock-binaries-wide"
LOGS = c.ROOT / "logs" / "screen-2026-12-03-stock-binaries-wide"     # git-ignored download cache
P = json.loads((HERE / "params.json").read_text())
SET = P["set"]
REF = P["reference"]
CLUSTER = P["clusters"]
EXDIV = {k: set(v) for k, v in P["proxy_ex_dividend_days"].items()}
PW = P["power"]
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


def open_ts(D: date) -> int:
    return et_ts(D, *P["open_et"])


def decision_times(D: date) -> list[int]:
    """Every grid_step_s from C + grid_first_after_close_s while <= 09:25 ET on D, plus 09:25 ET on D (Rules A3)."""
    c_ts, last = close_ts(prev_trading(D)), et_ts(D, *P["grid_last_et"])
    out, t = set(), c_ts + P["grid_first_after_close_s"]
    while t <= last:
        out.add(t)
        t += P["grid_step_s"]
    out.add(last)
    return sorted(out)


def first_target_day() -> date:
    d = date.fromisoformat(P["first_target_day_min"])
    return d if trading(d) else next_trading(d)


def stage_trading_days() -> int:
    s = date.fromisoformat(PW["stage_start"])
    return sum(1 for i in range(PW["stage_days"]) if trading(s + timedelta(days=i)))


# ---------------------------------------------------------------- books

def side_asks(row: dict, k: int) -> list[list[float]]:
    """Asks of side k (0 Up, 1 Down), cheapest first, from the recorded Up book: Down asks = 1 - Up bids, same sizes."""
    if k == 0:
        lv = [[float(p), float(s)] for p, s in row["asks"]]
    else:
        lv = [[1.0 - float(p), float(s)] for p, s in row["bids"]]
    return sorted((x for x in lv if 0 < x[0] < 1 and x[1] > 0), key=lambda x: x[0])


def walk(levels: list[list[float]], usd: float) -> float | None:
    """Average price of buying `usd` dollars by walking the levels (cheapest first); None when they hold less."""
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


def stake_and_ask(levels: list[list[float]]) -> tuple[float, float] | None:
    """Rules A6: the stake is the dollars offered at prices within stake_band of the best ask, capped at stake_max_usd;
    below stake_min_usd the side cannot be bought. The ask is the average price of buying that stake."""
    if not levels:
        return None
    best = levels[0][0]
    usd = sum(p * s for p, s in levels if p <= best + P["stake_band"] + EPS)
    stake = min(usd, P["stake_max_usd"])
    if stake < P["stake_min_usd"] - EPS:
        return None
    a = walk(levels, stake)
    return None if a is None else (stake, a)


def best_bid_ask(row: dict) -> tuple[float | None, float | None]:
    a = side_asks(row, 0)
    b = sorted((float(p) for p, s in row["bids"] if 0 < float(p) < 1 and float(s) > 0), reverse=True)
    return (b[0] if b else None), (a[0][0] if a else None)


# ---------------------------------------------------------------- model (screen 25, rules 1 and 3)

def phi(x: float) -> float:
    return 0.5 * (1 + math.erf(x / math.sqrt(2)))


def p_up(m_t: float, m_c: float, sig: float, ts: int, c_ts: int, o_ts: int) -> float:
    h = (ts - c_ts) / 3600
    T = (o_ts - c_ts) / 3600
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

def perp_day(sym: str, d: date):
    """{bar end (unix s): close} for one UTC day of a Binance symbol, None when the archive has no file (404/403)."""
    path = LOGS / "perps" / f"{sym}-{d.isoformat()}.json.gz"
    if path.exists():
        return {int(k): v for k, v in json.loads(gzip.decompress(path.read_bytes())).items()}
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
    """Per Binance symbol: sorted bar-end keys and closes. Returns (keys, closes, missing). Raises SystemExit(WAIT)
    while a recent day's file is not published yet."""
    from concurrent.futures import ThreadPoolExecutor
    syms = sorted(set(REF.values()))
    jobs = [(s, d) for s in syms for d in days]
    with ThreadPoolExecutor(6) as ex:
        got = list(ex.map(lambda j: (j, perp_day(*j)), jobs))
    today = datetime.now(UTC).date()
    missing = [(s, d.isoformat()) for (s, d), v in got if v is None]
    recent = [m for m in missing if (today - date.fromisoformat(m[1])).days < P["archive_wait_days"]]
    if recent:
        print(f"waiting for Binance's archive: {len(recent)} recent day files not published yet, e.g. {recent[:3]}")
        raise SystemExit(WAIT)
    closes: dict[str, dict[int, float]] = defaultdict(dict)
    for (s, d), v in got:
        if v:
            closes[s].update(v)
    keys = {s: sorted(v) for s, v in closes.items()}
    return keys, dict(closes), missing


# ---------------------------------------------------------------- the record

def snapshot_ts(start: int, end: int) -> list[int]:
    return [s["ts"] for s in books.raw(SET, start, end)]


def first_in(ts_list: list[int], lo: int, hi: int) -> int | None:
    i = bisect_left(ts_list, lo)
    return ts_list[i] if i < len(ts_list) and ts_list[i] <= hi else None


def decision_snapshot(ts_list: list[int], t: int, D: date) -> int | None:
    """Rules A4: the first snapshot with t <= ts <= t + 10 minutes and before the open of D."""
    return first_in(ts_list, t, min(t + P["decision_snapshot_max_lag_s"], open_ts(D) - 1))


def window(ts_list: list[int], last: int) -> dict:
    """Judge target days from the first trading day >= first_target_day_min, in order. A day is judged once the record
    reaches its last decision time + the snapshot lags + record_margin_s. Qualifying: >= day_coverage_min of its
    decision times have a decision snapshot. Done at days_needed qualifying days, or after max_trading_days judged."""
    D = first_target_day()
    judged, qual = [], []
    while len(judged) < P["max_trading_days"] and len(qual) < P["days_needed"]:
        dts = decision_times(D)
        need = dts[-1] + P["decision_snapshot_max_lag_s"] + P["fill_snapshot_max_lag_s"] + P["record_margin_s"]
        if last < need:
            return {"done": False, "judged": judged, "qualifying": qual, "next": D.isoformat()}
        have = [t for t in dts if decision_snapshot(ts_list, t, D) is not None]
        cov = len(have) / len(dts)
        row = {"D": D.isoformat(), "decision_times": len(dts), "with_snapshot": len(have), "coverage": round(cov, 4)}
        judged.append(row)
        if cov >= P["day_coverage_min"] - EPS:
            qual.append(row)
        D = next_trading(D)
    return {"done": True, "judged": judged, "qualifying": qual, "next": None}


# ---------------------------------------------------------------- the forward rule, applied to recorded books

def evaluate(row: dict, pu: float) -> tuple | None:
    """Rules A7: (side, edge, ask, p_side, stake) of the side with the larger edge >= theta, else None."""
    best = None
    for k in (0, 1):
        sa = stake_and_ask(side_asks(row, k))
        if sa is None:
            continue
        stake, a = sa
        if not 0 < a < 1:
            continue
        p_side = pu if k == 0 else 1 - pu
        e = p_side - a
        if e >= P["theta"] - EPS and (best is None or e > best[1]):
            best = (k, e, a, p_side, stake)
    return best


def try_fill(snap_rows: dict | None, mid: int, k: int, ask_d: float, stake: float) -> tuple[str, float | None]:
    """Rules A8: at the fill snapshot, ('fill', price) if the decision's stake can be bought there at an average
    price <= ask_d + fill_tolerance."""
    if snap_rows is None:
        return "no_fill_snapshot", None
    row = snap_rows.get(mid)
    if row is None:
        return "absent_at_fill", None
    a = walk(side_asks(row, k), stake)
    if a is None:
        return "depth_at_fill", None
    if a <= ask_d + P["fill_tolerance"] + EPS:
        return "fill", a
    return "moved", a


# ---------------------------------------------------------------- arithmetic on the fills (Bar and Power)

INDEX_LIKE = ("SPX", "SPY", "NDX", "QQQ", "RUT")


def day_sums(fills: list[dict], cluster: dict | None = None) -> dict:
    """Per target day: W = total stake filled, C = sum over clusters of (cluster stake)^2 (index twins one cluster)."""
    cluster = CLUSTER if cluster is None else cluster
    by_d: dict = defaultdict(lambda: defaultdict(float))
    for f in fills:
        by_d[f["D"]][cluster.get(f["tk"], f["tk"])] += f["stake"]
    return {d: {"W": sum(cl.values()), "C": sum(v * v for v in cl.values())} for d, cl in by_d.items()}


def power_ratio(sums: dict, n_days: int, d_stage: int) -> dict:
    """PROTOCOL.md, Power: the units a stage needs against those it holds, at screen 25's stress edge.
    Over days with a position: m = mu E[W]; V = sd^2 (E[C] + rho (E[W^2] - E[C])) + mu^2 var(W);
    needed = ((luck + z) sqrt(V) / m)^2; available = d_stage x (share of days with a position)."""
    mu, sd, rho = PW["mu_per_usd"], PW["sd_per_usd"], PW["rho"]
    ws = [v["W"] for v in sums.values() if v["W"] > 0]
    cs = [v["C"] for d, v in sums.items() if v["W"] > 0]
    if not ws or not n_days:
        return {"power_ratio": 0.0, "units_needed": None, "units_available": 0.0, "share_days_with_fill": 0.0}
    ew, ew2, ec = statistics.fmean(ws), statistics.fmean([w * w for w in ws]), statistics.fmean(cs)
    var_w = max(ew2 - ew * ew, 0.0)
    m = mu * ew
    v = sd * sd * (ec + rho * (ew2 - ec)) + mu * mu * var_w
    needed = ((PW["luck_bar"] + PW["z_power"]) * math.sqrt(v) / m) ** 2
    share = len(ws) / n_days
    avail = d_stage * share
    return {"power_ratio": avail / needed, "units_needed": needed, "units_available": avail,
            "share_days_with_fill": share, "mean_stake_per_fill_day": ew, "date_pnl_mean_stress_usd": m,
            "date_pnl_sd_stress_usd": math.sqrt(v)}


def money_ceiling(sums: dict, n_days: int, d_stage: int) -> dict:
    """Bar: the bank is the peak capital at work (the largest day's total stake: one target day's positions are all
    open from the last fill to its close, and never overlap the next day's); the profit a month is screen 25's stress
    edge on the average daily stake, over the trading days of a 30-day month (d_stage / (stage_days / 30))."""
    if not sums or not n_days:
        return {"money_ceiling_pct_month": 0.0, "bank_usd": 0.0, "usd_month_at_screen_edge": 0.0}
    bank = max(v["W"] for v in sums.values())
    per_day = sum(v["W"] for v in sums.values()) / n_days
    td_month = d_stage / (PW["stage_days"] / 30)
    usd_month = PW["mu_per_usd"] * per_day * td_month
    return {"money_ceiling_pct_month": 100 * usd_month / bank if bank > 0 else 0.0, "bank_usd": bank,
            "usd_month_at_screen_edge": usd_month, "stake_per_trading_day": per_day,
            "trading_days_per_month": td_month}


def measure(ts_list: list[int], qual: list[dict]) -> dict:
    meta = books.markets(SET)
    if not meta:
        raise SystemExit("no market list for set pm-updown (lab/bookdata/pm-updown/markets.json): cannot measure")
    days = [date.fromisoformat(r["D"]) for r in qual]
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
    first_c = prev_trading(days[0])
    d0 = first_c
    for _ in range(P["sigma_n"] + 1):
        d0 = prev_trading(d0)
    perp_days = [d0 + timedelta(days=i) for i in range((days[-1] - d0).days + 1)]
    keys, closes, missing = load_perps(perp_days)

    by_day_markets = defaultdict(list)
    for mid, m in meta.items():
        if m.get("ticker") in REF and m.get("end_ts"):
            D = et_dt(int(m["end_ts"])).date()
            if D in days:
                by_day_markets[D].append(mid)

    units, signals, fills = 0, [], []
    skips = defaultdict(int)
    fill_reasons = defaultdict(int)
    by_hour = defaultdict(lambda: {"decision_times": 0, "signals": 0, "fills": 0})
    by_tk = defaultdict(lambda: {"markets": 0, "market_decisions": 0, "signals": 0, "fills": 0, "stake_usd": 0.0})
    spreads, usd_best, stakes_offered = [], {0: [], 1: []}, {0: [], 1: []}
    can_buy = {0: [0, 0], 1: [0, 0]}
    near_mid = [0, 0]                     # side-decisions whose stake's ask is within 1 cent of the midpoint
    per_day = []
    for D in days:
        cday = prev_trading(D)
        c_ts, o_ts = close_ts(cday), open_ts(D)
        mids = sorted(by_day_markets.get(D, []))
        tk_of = {mid: meta[mid]["ticker"] for mid in mids}
        for mid in mids:
            by_tk[tk_of[mid]]["markets"] += 1
        sig, m_c = {}, {}
        for tk in set(tk_of.values()):
            sym = REF[tk]
            if sym in keys:
                sig[tk] = sigma(keys[sym], closes[sym], cday)
                m_c[tk] = m_at(keys[sym], closes[sym], c_ts)
        held = set()
        d_signals = d_fills = d_units = 0
        for t in decision_times(D):
            ts_d = decision_snapshot(ts_list, t, D)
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
                if D.isoformat() in EXDIV.get(tk, set()):
                    skips["proxy_ex_dividend"] += 1
                    continue
                row = snap.get(mid)
                if row is None:
                    skips["absent_from_decision_snapshot"] += 1
                    continue
                by_tk[tk]["market_decisions"] += 1
                bb, ba = best_bid_ask(row)
                mid_px = (bb + ba) / 2 if bb is not None and ba is not None else None
                if bb is not None and ba is not None:
                    spreads.append(ba - bb)
                for k in (0, 1):
                    lv = side_asks(row, k)
                    if lv:
                        usd_best[k].append(lv[0][0] * lv[0][1])
                    can_buy[k][1] += 1
                    sa = stake_and_ask(lv)
                    if sa is not None:
                        can_buy[k][0] += 1
                        stakes_offered[k].append(sa[0])
                        if mid_px is not None:
                            side_mid = mid_px if k == 0 else 1 - mid_px
                            near_mid[1] += 1
                            if sa[1] - side_mid <= 0.01 + EPS:
                                near_mid[0] += 1
                sym = REF[tk]
                if sym not in keys or sig.get(tk) is None or m_c.get(tk) is None:
                    skips["no_sigma_or_close"] += 1
                    continue
                m_t = m_at(keys[sym], closes[sym], ts_d)
                if m_t is None:
                    skips["no_perp_bar"] += 1
                    continue
                pu = p_up(m_t, m_c[tk], sig[tk], ts_d, c_ts, o_ts)
                best = evaluate(row, pu)
                if best is None:
                    continue
                k, e, a_d, p_side, stake = best
                status, a_f = try_fill(rows_at.get(ts_f) if ts_f is not None else None, mid, k, a_d, stake)
                fill_reasons[status] += 1
                surv = 0
                j = bisect_right(ts_list, ts_d)
                while j < len(ts_list) and ts_list[j] <= ts_d + P["survival_horizon_s"]:
                    r2 = rows_at.get(ts_list[j], {}).get(mid)
                    a2 = walk(side_asks(r2, k), stake) if r2 else None
                    if a2 is None or a2 > a_d + P["fill_tolerance"] + EPS:
                        break
                    surv += 1
                    j += 1
                rec = {"D": D.isoformat(), "tk": tk, "market": mid, "t": t, "ts_d": ts_d, "ts_f": ts_f, "hour_et": hr,
                       "side": "Up" if k == 0 else "Down", "p": round(p_side, 4), "ask_d": round(a_d, 4),
                       "edge": round(e, 4), "stake": round(stake, 2), "ask_f": None if a_f is None else round(a_f, 4),
                       "mid_d": None if mid_px is None else round(mid_px if k == 0 else 1 - mid_px, 4),
                       "status": status, "survived_snapshots": surv}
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
                    by_tk[tk]["stake_usd"] += stake
        per_day.append({"D": D.isoformat(), "markets": len(mids), "units": d_units, "signals": d_signals,
                        "fills": d_fills, "stake_usd": round(sum(f["stake"] for f in fills if f["D"] == D.isoformat()), 2)})

    def q(xs):
        if not xs:
            return None
        xs = sorted(xs)
        return {"n": len(xs), "p25": xs[len(xs) // 4], "median": statistics.median(xs), "p75": xs[3 * len(xs) // 4]}

    nd = len(days)
    d_stage = stage_trading_days()
    sums = day_sums(fills)
    pw = power_ratio(sums, nd, d_stage)
    mo = money_ceiling(sums, nd, d_stage)
    metrics = {"units": units, "qualifying_days": nd, "signals": len(signals), "fills": len(fills),
               "fills_per_day": len(fills) / nd if nd else 0.0,
               "fill_share": len(fills) / len(signals) if signals else 0.0,
               "power_ratio": pw["power_ratio"], "money_ceiling_pct_month": mo["money_ceiling_pct_month"],
               "bank_usd": mo["bank_usd"], "usd_month": mo["usd_month_at_screen_edge"],
               "markets_in_universe": sum(len(v) for v in by_day_markets.values())}
    one_index = {tk: "US index" for tk in INDEX_LIKE}
    stake_all = sum(f["stake"] for f in fills)
    info = {"power": pw, "money": mo, "stage_trading_days": d_stage, "day_sums": sums,
            "power_ratio_if_all_index_products_one_cluster":
                power_ratio(day_sums(fills, one_index), nd, d_stage)["power_ratio"],
            "index_products_share_of_filled_stake":
                sum(f["stake"] for f in fills if f["tk"] in INDEX_LIKE) / stake_all if stake_all else None,
            "skips": dict(skips), "fill_status": dict(fill_reasons), "per_day": per_day,
            "by_hour_et": {str(h): v for h, v in sorted(by_hour.items())},
            "by_ticker": {k: v for k, v in sorted(by_tk.items())},
            "spread": q(spreads), "usd_at_best_ask": {"Up": q(usd_best[0]), "Down": q(usd_best[1])},
            "stake_offered": {"Up": q(stakes_offered[0]), "Down": q(stakes_offered[1])},
            "stake_filled": q([f["stake"] for f in fills]),
            "share_stake_buyable": {"Up": can_buy[0][0] / can_buy[0][1] if can_buy[0][1] else None,
                                    "Down": can_buy[1][0] / can_buy[1][1] if can_buy[1][1] else None},
            "share_ask_within_1c_of_mid": near_mid[0] / near_mid[1] if near_mid[1] else None,
            "survived_snapshots": q([s["survived_snapshots"] for s in signals]),
            "edge_at_signal": q([s["edge"] for s in signals]),
            "perp_files_missing": missing}
    return {"metrics": metrics, "info": info, "signals": signals}


# ---------------------------------------------------------------- selftest (synthetic data only)

def selftest() -> None:
    assert abs(walk([[0.50, 30.0], [0.52, 100.0]], 25.0) - 25.0 / (30 + 10 / 0.52)) < 1e-12
    assert walk([[0.5, 10.0]], 25.0) is None
    # stake: dollars within 1 cent of the best ask, capped at $100, at least $5
    lv = [[0.50, 40.0], [0.505, 20.0], [0.51, 10.0], [0.52, 1000.0]]
    st, a = stake_and_ask(lv)                                  # 20 + 10.1 + 5.1 = 35.2 (0.52 is outside the band)
    assert abs(st - (0.50 * 40 + 0.505 * 20 + 0.51 * 10)) < 1e-9, st
    assert abs(a - st / 70.0) < 1e-12, a
    st, a = stake_and_ask([[0.40, 1000.0]])
    assert st == 100.0 and abs(a - 0.40) < 1e-12
    assert stake_and_ask([[0.40, 10.0], [0.42, 1000.0]]) is None   # $4 within the band: below $5
    assert stake_and_ask([]) is None
    row = {"bids": [[0.47, 100.0], [0.46, 50.0]], "asks": [[0.49, 40.0], [0.50, 200.0]]}
    assert side_asks(row, 1) == sorted([[1 - 0.47, 100.0], [1 - 0.46, 50.0]])
    assert best_bid_ask(row) == (0.47, 0.49)
    # calendar: Thursday 12-10 has 33 grid times 17:00..09:00 ET plus 09:25 ET; Monday 12-07 has 129 + 1
    d10 = decision_times(date(2026, 12, 10))
    assert len(d10) == 34 and d10[0] == int(datetime(2026, 12, 9, 22, tzinfo=UTC).timestamp()), (len(d10), d10[0])
    assert d10[-2] == int(datetime(2026, 12, 10, 14, tzinfo=UTC).timestamp())
    assert d10[-1] == int(datetime(2026, 12, 10, 14, 25, tzinfo=UTC).timestamp())
    assert len(decision_times(date(2026, 12, 7))) == 130
    # Monday 12-28: previous close Thursday 12-24 13:00 ET (early close; 12-25 a holiday); 14:00 ET Thu .. 09:00 ET
    # Mon is 91 hours = 183 grid times, plus 09:25 ET
    assert len(decision_times(date(2026, 12, 28))) == 2 * 91 + 1 + 1
    assert first_target_day() == date(2026, 12, 7)
    assert stage_trading_days() == 122, stage_trading_days()
    # decision snapshot: never at or after the open
    tl = [int(datetime(2026, 12, 10, 14, 27, tzinfo=UTC).timestamp()),
          int(datetime(2026, 12, 10, 14, 31, tzinfo=UTC).timestamp())]
    assert decision_snapshot(tl, d10[-1], date(2026, 12, 10)) == tl[0]
    assert decision_snapshot(tl[1:], d10[-1], date(2026, 12, 10)) is None
    # model
    assert abs(p_up(100.0, 100.0, 0.02, 1000, 0, 7200) - 0.5) < 1e-12
    assert p_up(101.0, 100.0, 0.02, 1000, 0, 7200) > 0.5 > p_up(99.0, 100.0, 0.02, 1000, 0, 7200)
    # signal: model 0.62 for Up; Up's book 0.53 x 500 -> stake $100 at 0.53, edge 0.09
    row = {"bids": [[0.52, 500.0]], "asks": [[0.53, 500.0]]}
    s = evaluate(row, 0.62)
    assert s is not None and s[0] == 0 and abs(s[2] - 0.53) < 1e-12 and s[4] == 100.0, s
    assert evaluate(row, 0.60) is None
    s2 = evaluate(row, 0.38)
    assert s2 is not None and s2[0] == 1 and abs(s2[2] - 0.48) < 1e-12, s2
    assert evaluate({"bids": [[0.52, 5.0]], "asks": [[0.53, 5.0]]}, 0.9) is None   # $2.65 offered: below $5
    # fill: the decision's stake at the next snapshot, average <= decision ask + 1 cent
    ok = {7: {"bids": [[0.53, 500.0]], "asks": [[0.54, 500.0]]}}
    st_, px = try_fill(ok, 7, 0, 0.53, 100.0)
    assert st_ == "fill" and abs(px - 0.54) < 1e-12
    assert try_fill({7: {"bids": [[0.53, 500.0]], "asks": [[0.545, 500.0]]}}, 7, 0, 0.53, 100.0)[0] == "moved"
    assert try_fill({7: {"bids": [[0.53, 1.0]], "asks": [[0.53, 100.0]]}}, 7, 0, 0.53, 100.0)[0] == "depth_at_fill"
    assert try_fill(ok, 8, 0, 0.53, 100.0)[0] == "absent_at_fill"
    assert try_fill(None, 7, 0, 0.53, 100.0)[0] == "no_fill_snapshot"
    # arithmetic: equal $25 stakes, independent tickers, reproduce the first measurement's Model B formula
    fills = [{"D": "a", "tk": "AAPL", "stake": 25.0}, {"D": "a", "tk": "MSFT", "stake": 25.0},
             {"D": "b", "tk": "NVDA", "stake": 25.0}]
    sums = day_sums(fills)
    pw = power_ratio(sums, 4, 122)
    mu, sd, rho = PW["mu_per_usd"] * 25, PW["sd_per_usd"] * 25, PW["rho"]
    en, enn1, varn = 1.5, 1.0, 0.25          # N in {2, 1} on the two days with a position
    v = sd * sd * en + rho * sd * sd * enn1 + mu * mu * varn
    need = (2.84 * math.sqrt(v) / (mu * en)) ** 2
    assert abs(pw["units_needed"] - need) < 1e-6 and abs(pw["units_available"] - 61.0) < 1e-9, pw
    # scale invariance, and index twins as one cluster
    pw2 = power_ratio(day_sums([{**f, "stake": 4 * f["stake"]} for f in fills]), 4, 122)
    assert abs(pw2["power_ratio"] - pw["power_ratio"]) < 1e-9
    tw = power_ratio(day_sums([{"D": "a", "tk": "SPX", "stake": 25.0}, {"D": "a", "tk": "SPY", "stake": 25.0}]), 1, 122)
    ind = power_ratio(day_sums([{"D": "a", "tk": "SPX", "stake": 25.0}, {"D": "a", "tk": "AAPL", "stake": 25.0}]), 1, 122)
    assert tw["power_ratio"] < ind["power_ratio"]
    two = [{"D": "a", "tk": "SPY", "stake": 25.0}, {"D": "a", "tk": "QQQ", "stake": 25.0}]
    one = {tk: "US index" for tk in INDEX_LIKE}
    assert power_ratio(day_sums(two, one), 1, 122)["power_ratio"] < power_ratio(day_sums(two), 1, 122)["power_ratio"]
    mo = money_ceiling(sums, 4, 122)
    assert mo["bank_usd"] == 50.0 and abs(mo["stake_per_trading_day"] - 75.0 / 4) < 1e-12
    assert abs(mo["usd_month_at_screen_edge"] - PW["mu_per_usd"] * 75.0 / 4 * 122 / 6) < 1e-9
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
    start = decision_times(first_target_day())[0]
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
                           "qualifying_days": len(w["qualifying"]), "power_ratio": 0.0,
                           "money_ceiling_pct_month": 0.0},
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
        print(json.dumps({k: res["info"][k] for k in ("power", "money", "fill_status", "spread", "stake_filled",
                                                       "share_stake_buyable", "share_ask_within_1c_of_mid")},
                         indent=1))


if __name__ == "__main__":
    main()
