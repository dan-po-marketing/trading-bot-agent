"""E6 (family Q): the forward experiment of lead directive 3, item 2. Rule A of
screens/2026-12-03-stock-binaries-wide/PROTOCOL.md, unchanged, applied to the order-book record (lab/books.py, set
pm-updown) from registration on, plus a cap on each target day's total stake (the bank). Rules: protocol.md; every
number in params.json.

Each tick, for every target day D of the stage whose decision window the record has passed and whose Binance 1-minute
archives are published, apply rule A at every decision time after registration (decision snapshot, perp model, stake
and ask from the book, 8-cent edge, fill at a snapshot 5-15 minutes later), and record the fills. Then read each filled
market's result from Polymarket's CLOB. Decisions are computed in arrears but point in time: a decision at t uses the
first snapshot at or after t and perp bars that closed before that snapshot; the fill uses a later snapshot.

The rule's functions are copied from the frozen measure.py (not imported, so a later fix there cannot change this
experiment); `init` sets their parameters from this experiment's params.json."""
from __future__ import annotations

import csv
import gzip
import io
import json
import math
import statistics
import urllib.error
import urllib.request
import zipfile
from bisect import bisect_left, bisect_right
from collections import Counter, defaultdict
from concurrent.futures import ThreadPoolExecutor
from datetime import date, datetime, timedelta, timezone

from lab import books

UTC = timezone.utc
BV = "https://data.binance.vision/data/futures/um/daily/klines"
CLOB = "https://clob.polymarket.com"
DST = [(datetime(2026, 3, 8, 7, tzinfo=UTC), datetime(2026, 11, 1, 6, tzinfo=UTC)),
       (datetime(2027, 3, 14, 7, tzinfo=UTC), datetime(2027, 11, 7, 6, tzinfo=UTC))]

P: dict = {}
HOLIDAYS: set = set()
EARLY: dict = {}
EPS = 1e-9


def init(params: dict) -> None:
    global P, HOLIDAYS, EARLY, EPS
    P = params
    HOLIDAYS = {date.fromisoformat(x) for x in P["nyse_holidays"]}
    EARLY = {date.fromisoformat(k): tuple(v) for k, v in P["early_closes_et"].items()}
    EPS = P["float_eps"]


# ---------------------------------------------------------------- calendar (measure.py, unchanged)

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
    """Every grid_step_s from C + grid_first_after_close_s while <= 09:25 ET on D, plus 09:25 ET on D (rule A4)."""
    c_ts, last = close_ts(prev_trading(D)), et_ts(D, *P["grid_last_et"])
    out, t = set(), c_ts + P["grid_first_after_close_s"]
    while t <= last:
        out.add(t)
        t += P["grid_step_s"]
    out.add(last)
    return sorted(out)


# ---------------------------------------------------------------- books (measure.py, unchanged)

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
    """Rule A7: the stake is the dollars offered at prices within stake_band of the best ask, capped at stake_max_usd;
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


def first_in(ts_list: list[int], lo: int, hi: int) -> int | None:
    i = bisect_left(ts_list, lo)
    return ts_list[i] if i < len(ts_list) and ts_list[i] <= hi else None


def decision_snapshot(ts_list: list[int], t: int, D: date) -> int | None:
    """Rule A5: the first snapshot with t <= ts <= t + 10 minutes and before the open of D."""
    return first_in(ts_list, t, min(t + P["decision_snapshot_max_lag_s"], open_ts(D) - 1))


# ---------------------------------------------------------------- model (measure.py, unchanged)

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


def sigma_from(closes: list) -> float | None:
    """Rule A2: sd of log returns between consecutive trading-day closes; `closes` are M at the official closes of
    the sigma_n + 1 trading days ending at C, newest first (None where missing; a return needs both closes)."""
    rets = [math.log(a / b) for a, b in zip(closes[:-1], closes[1:]) if a and b]
    if len(rets) < P["sigma_min"]:
        return None
    s = statistics.stdev(rets)
    return s if s > 0 else None


def evaluate(row: dict, pu: float) -> tuple | None:
    """Rule A8: (side, edge, ask, p_side, stake) of the side with the larger edge >= theta, else None."""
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
    """Rule A9: at the fill snapshot, ('fill', price) if the decision's stake can be bought there at an average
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


def fee_of(price: float, shares: float) -> float:
    """Rule A10 / Costs: the taker fee, shares x fee_rate x p x (1 - p)."""
    return shares * P["fee_rate"] * price * (1 - price)


# ---------------------------------------------------------------- perps (Binance 1-minute archive)

def perp_day(c, cache, sym: str, d: date):
    """{bar end (unix s): close} for one UTC day of a Binance symbol, None when the archive has no file (403/404)."""
    path = cache / "perps" / f"{sym}-{d.isoformat()}.json.gz"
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


def load_bars(c, cache, syms: list[str], days: list[date], today: date) -> tuple[dict, dict, list, bool]:
    """(keys, closes, missing, wait) for the symbols over the UTC days. wait: a missing file is younger than
    archive_wait_days (not published yet); an older missing file counts as missing bars."""
    jobs = [(s, d) for s in syms for d in days]
    with ThreadPoolExecutor(6) as ex:
        got = list(ex.map(lambda j: (j, perp_day(c, cache, *j)), jobs))
    missing = [(s, d.isoformat()) for (s, d), v in got if v is None]
    wait = any((today - date.fromisoformat(m[1])).days < P["archive_wait_days"] for m in missing)
    closes: dict[str, dict[int, float]] = defaultdict(dict)
    for (s, d), v in got:
        if v:
            closes[s].update(v)
    return {s: sorted(v) for s, v in closes.items()}, dict(closes), missing, wait


def official_closes(c, cache, st: dict, syms: list[str], days: list[date], today: date) -> bool:
    """Store st[sym][day] = M at the official close of each trading day (rule A2's inputs). False: wait."""
    for d in days:
        need = [s for s in syms if d.isoformat() not in st.get(s, {})]
        if not need:
            continue
        keys, closes, _, wait = load_bars(c, cache, need, [d], today)
        if wait:
            return False
        for s in need:
            st.setdefault(s, {})[d.isoformat()] = m_at(keys[s], closes[s], close_ts(d)) if s in keys else None
    return True


# ---------------------------------------------------------------- stage

def stage_window(ctx) -> tuple[datetime, datetime]:
    """[start, end): registration (or `confirm_start` for a confirming stage) + forward_days. In test mode the start
    is the run's own time, never persisted, so a test never reads a book recorded before it ran."""
    c = ctx.c
    if ctx.registered_at is None:
        start = ctx.now
    else:
        reg = c.read_json(c.LAB / "registry.json", {"experiments": []})
        e = next((x for x in reg.get("experiments", []) if x["id"] == ctx.id), {})
        start = c.parse(e["confirm_start"]) if e.get("confirm_start") else ctx.registered_at
    return start, start + timedelta(days=P["forward_days"])


def stage_days(start: datetime, end: datetime) -> list[date]:
    """Target days of the stage: trading days with a decision time after the start and a close at or before the end."""
    s, e = int(start.timestamp()), int(end.timestamp())
    D = et_dt(s).date()
    if not trading(D):
        D = next_trading(D)
    while decision_times(D)[-1] <= s:
        D = next_trading(D)
    out = []
    while close_ts(D) <= e:
        out.append(D)
        D = next_trading(D)
    return out


# ---------------------------------------------------------------- one target day

def run_day(c, cache, D: date, start_ts: int, meta: dict, st_closes: dict, today: date) -> tuple[str, dict | None, list]:
    """Rule A over the decision times of D after start_ts. ('wait', None, []) until the archives are published, else
    ('done', day_row, fills)."""
    cday = prev_trading(D)
    c_ts, o_ts = close_ts(cday), open_ts(D)
    dts = [t for t in decision_times(D) if t > start_ts]
    ref, cluster = P["reference"], P["clusters"]
    exdiv = {k: set(v) for k, v in P["proxy_ex_dividend_days"].items()}
    mids = sorted(mid for mid, m in meta.items() if m.get("ticker") in ref and m.get("end_ts")
                  and et_dt(int(m["end_ts"])).date() == D)
    tk_of = {mid: meta[mid]["ticker"] for mid in mids}
    syms = sorted({ref[tk] for tk in tk_of.values()})
    sig_days = [cday]
    while len(sig_days) < P["sigma_n"] + 1:
        sig_days.append(prev_trading(sig_days[-1]))
    if syms and not official_closes(c, cache, st_closes, syms, sig_days, today):
        return "wait", None, []
    keys, closes, missing = {}, {}, []
    if syms and dts:
        lo = datetime.fromtimestamp(dts[0] - P["perp_max_age_s"], UTC).date()
        hi = datetime.fromtimestamp(dts[-1] + P["decision_snapshot_max_lag_s"], UTC).date()
        days = [lo + timedelta(days=i) for i in range((hi - lo).days + 1)]
        keys, closes, missing, wait = load_bars(c, cache, syms, days, today)
        if wait:
            return "wait", None, []
    rows_at: dict[int, dict] = {}
    if dts:
        span_hi = dts[-1] + P["decision_snapshot_max_lag_s"] + P["fill_snapshot_max_lag_s"]
        for s in books.raw(P["set"], dts[0], span_hi):
            rows_at[s["ts"]] = {int(r[0]): {"bids": r[2], "asks": r[3]} for r in s["rows"]}
    ts_list = sorted(rows_at)
    sig, m_c = {}, {}
    for tk in set(tk_of.values()):
        closes_tk = [st_closes.get(ref[tk], {}).get(d.isoformat()) for d in sig_days]
        sig[tk] = sigma_from(closes_tk)
        m_c[tk] = closes_tk[0]
    held, used = set(), 0.0
    fills, n_snap, n_sig = [], 0, 0
    status_n, skips = Counter(), Counter()
    for t in dts:
        ts_d = decision_snapshot(ts_list, t, D)
        if ts_d is None:
            continue
        n_snap += 1
        snap = rows_at.get(ts_d, {})
        ts_f = first_in(ts_list, ts_d + P["fill_snapshot_min_lag_s"], ts_d + P["fill_snapshot_max_lag_s"])
        for mid in mids:
            tk = tk_of[mid]
            if mid in held:
                continue
            if D.isoformat() in exdiv.get(tk, set()):
                skips["proxy_ex_dividend"] += 1
                continue
            row = snap.get(mid)
            if row is None:
                skips["absent_from_decision_snapshot"] += 1
                continue
            sym = ref[tk]
            if sym not in keys or sig.get(tk) is None or not m_c.get(tk):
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
            n_sig += 1
            if used + stake > P["day_cap_usd"] + EPS:
                status_n["cap"] += 1                  # the bank: a signal that does not fit under the cap is skipped
                continue
            status, a_f = try_fill(rows_at.get(ts_f) if ts_f is not None else None, mid, k, a_d, stake)
            status_n[status] += 1
            if status != "fill":
                continue
            bb, ba = best_bid_ask(row)
            mid_px = (bb + ba) / 2 if bb is not None and ba is not None else None
            shares = stake / a_f
            held.add(mid)
            used += stake
            fills.append({"key": f"{D.isoformat()}|{mid}", "D": D.isoformat(), "tk": tk,
                          "cluster": cluster.get(tk, tk), "market": mid, "cid": meta[mid].get("condition_id"),
                          "side": "Up" if k == 0 else "Down",
                          "token": meta[mid].get("up_token" if k == 0 else "down_token"),
                          "t": t, "ts_d": ts_d, "ts_f": ts_f,
                          "p": round(p_side, 6), "ask_d": round(a_d, 6), "edge": round(e, 6),
                          "mid_d": None if mid_px is None else round(mid_px if k == 0 else 1 - mid_px, 6),
                          "price": round(a_f, 6), "stake": round(stake, 6), "shares": round(shares, 6),
                          "fee": round(fee_of(a_f, shares), 6), "end_ts": int(meta[mid]["end_ts"])})
    day = {"key": D.isoformat(), "D": D.isoformat(), "decision_times": len(dts), "with_snapshot": n_snap,
           "coverage": round(n_snap / len(dts), 4) if dts else None, "markets": len(mids), "signals": n_sig,
           "fills": len(fills), "stake_usd": round(used, 2), "fill_status": dict(status_n), "skips": dict(skips),
           "perp_files_missing": len(missing)}
    return "done", day, fills


# ---------------------------------------------------------------- results

def payout_side(cm: dict | None, side: str, token: str | None = None) -> float | None:
    """$ per share of the side once the market has resolved: 1 or 0 from the winner flag, 0.5 for a 50-50 result.
    The position's token is found by its token id (the record's up_token / down_token), else by its outcome name
    ("Up" / "Down"); a position whose token cannot be found stays unresolved rather than being scored as lost."""
    if not cm or not cm.get("closed"):
        return None
    toks = cm.get("tokens") or []
    mine = [t for t in toks if token is not None and str(t.get("token_id")) == str(token)]
    if not mine:
        mine = [t for t in toks if str(t.get("outcome", "")).strip().lower() == side.lower()]
    if len(mine) != 1:
        return None
    if any(t.get("winner") for t in toks):
        return 1.0 if mine[0].get("winner") else 0.0
    px = [float(t.get("price") or 0) for t in toks]
    if len(px) == 2 and all(abs(x - 0.5) < 0.01 for x in px) and not cm.get("accepting_orders"):
        return 0.5
    return None


def clob_market(c, cid: str) -> dict | None:
    try:
        return c.get(f"{CLOB}/markets/{cid}")
    except Exception:  # noqa: BLE001 - a failed read is retried at the next tick
        return None


# ---------------------------------------------------------------- the experiment

def first_by_key(rows: list[dict]) -> dict:
    out: dict = {}
    for r in rows:
        out.setdefault(r["key"], r)
    return out


def step(ctx) -> dict:
    c = ctx.c
    init(ctx.params)
    start, end = stage_window(ctx)
    start_ts = int(start.timestamp())
    cache = ctx.dir / "cache"
    today = ctx.now.date()
    pos = first_by_key(c.read_jsonl(ctx.state / "positions.jsonl"))
    done = first_by_key(c.read_jsonl(ctx.state / "days.jsonl"))
    res = first_by_key(c.read_jsonl(ctx.state / "resolved.jsonl"))
    st_closes = c.read_json(ctx.state / "closes.json", {})
    n: Counter = Counter()
    out: dict = {}
    last = books.last_ts(P["set"])
    meta = books.markets(P["set"])
    for D in stage_days(start, end):
        if D.isoformat() in done:
            continue
        dts = decision_times(D)
        need = dts[-1] + P["decision_snapshot_max_lag_s"] + P["fill_snapshot_max_lag_s"] + P["record_margin_s"]
        if not last or last < need or int(ctx.now.timestamp()) < need:
            n["days_waiting_record"] += 1
            break
        status, day, fills = run_day(c, cache, D, start_ts, meta, st_closes, today)
        c.write_json(ctx.state / "closes.json", st_closes)
        if status == "wait":
            n["days_waiting_archive"] += 1
            break
        new = [f for f in fills if f["key"] not in pos]
        if new:
            c.append_jsonl(ctx.state / "positions.jsonl", new)
            pos.update({f["key"]: f for f in new})
        c.append_jsonl(ctx.state / "days.jsonl", {**day, "processed_at": c.iso(ctx.now)})
        done[day["key"]] = day
        n["days_processed"] += 1
        n["fills_new"] += len(new)
    now_ts = int(ctx.now.timestamp())
    todo = [x for x in pos.values() if x["key"] not in res and now_ts >= x["end_ts"] + P["resolve_after_end_s"]
            and x.get("cid")][:P["resolve_max_per_tick"]]
    if todo:
        with ThreadPoolExecutor(8) as ex:
            cms = list(ex.map(lambda x: clob_market(c, x["cid"]), todo))
        rows = []
        for x, cm in zip(todo, cms):
            pay = payout_side(cm, x["side"], x.get("token"))
            if pay is not None:
                rows.append({"key": x["key"], "payout": pay, "at": c.iso(ctx.now)})
        if rows:
            c.append_jsonl(ctx.state / "resolved.jsonl", rows)
            res.update({r["key"]: r for r in rows})
        n["resolved_new"] += len(rows)
    cp = checkpoint(ctx, start, end, pos, res, done)
    if cp:
        out["checkpoint"] = cp
    c.append_jsonl(ctx.state / "ticks.jsonl", {"at": c.iso(ctx.now), **n})
    return {**out, **n, "record_through": books.iso(last) if last else None}


# ---------------------------------------------------------------- the book

def book(ctx, start, end, pos: dict, res: dict, done: dict) -> dict:
    """Per-position and per-day P&L at primary and stress costs. Positions of a target day whose results are all known
    make that day a unit; an unresolved position counts at its cost (P&L = minus its fee) in the net."""
    mine = [x for x in pos.values() if int(start.timestamp()) < x["t"] < int(end.timestamp())]
    by_day: dict = defaultdict(list)
    pnl, stress, by_cluster, by_side = 0.0, 0.0, Counter(), Counter()
    brier = []
    open_n = 0
    for x in mine:
        r = res.get(x["key"])
        if r is None:
            v, vs = -x["fee"], -x["fee"]
            open_n += 1
        else:
            v = x["shares"] * r["payout"] - x["stake"] - x["fee"]
            ps = min(x["price"] + P["stress_add"], 0.999999)
            sh_s = x["stake"] / ps
            vs = sh_s * r["payout"] - x["stake"] - fee_of(ps, sh_s)
            if x.get("mid_d") is not None and r["payout"] in (0.0, 1.0):
                brier.append((x["p"] - r["payout"]) ** 2 - (x["mid_d"] - r["payout"]) ** 2)
        by_day[x["D"]].append((v, vs, r is not None))
        pnl += v
        stress += vs
        by_cluster[x["cluster"]] += v
        by_side[x["side"]] += v
    units = {d: sum(v for v, _, _ in xs) for d, xs in by_day.items() if all(ok for _, _, ok in xs)}
    return {"mine": mine, "pnl": pnl, "stress": stress, "by_day": {d: sum(v for v, _, _ in xs) for d, xs in by_day.items()},
            "units": units, "by_cluster": dict(by_cluster), "by_side": dict(by_side), "open": open_n, "brier": brier}


def assess(ctx, start, end, pos: dict, res: dict, done: dict) -> dict:
    """protocol.md, Early stop. early_pass: every pass condition holds pro-rated to the days elapsed, with the luck bar
    raised by early_pass_t_add. futile: the mean daily P&L plus futility_se_mult standard errors, earned on every
    stage target day still to come at the share of days with a position so far, leaves the bank below the money bar."""
    c = ctx.c
    B = book(ctx, start, end, pos, res, done)
    bank = P["bank_usd"]
    el = max((min(ctx.now, end) - start).total_seconds() / 86400, 1e-9)
    xs = list(B["units"].values())
    m, t = c.mean_t(xs)
    n_reg = len(c.read_json(c.LAB / "registry.json", {"experiments": []}).get("experiments", []))
    t_bar = c.luck_bar(max(n_reg, 1)) + P["early_pass_t_add"]
    net = B["pnl"] / bank
    best_day = max(B["by_day"].values()) if B["by_day"] else 0.0
    best_cl = max(B["by_cluster"].values()) if B["by_cluster"] else 0.0
    wo_best = min(B["pnl"] - best_day, B["pnl"] - best_cl) / bank
    early = bool(len(xs) >= P["min_days_for_flags"] and t is not None and t >= t_bar
                 and net >= P["money_bar_monthly"] * el / 30 and wo_best >= P["one_bet_bar_monthly"] * el / 30)
    all_days = stage_days(start, end)
    processed = [d for d in all_days if d.isoformat() in done]
    left = len(all_days) - len(processed)
    share = (sum(1 for d in processed if done[d.isoformat()].get("fills")) / len(processed)) if processed else 0.0
    e_hi = proj = None
    futile = False
    if m is not None and t and len(xs) >= P["min_days_for_flags"]:
        e_hi = m + P["futility_se_mult"] * (m / t)
        proj = (B["pnl"] + e_hi * left * share) / bank
        futile = proj < P["money_bar_monthly"] * P["forward_days"] / 30
    return {"elapsed_days": round(el, 3), "net_pct": net, "net_wo_best_pct": wo_best, "t": t, "t_bar_early": t_bar,
            "units": len(xs), "mean_day_usd": m, "optimistic_day_usd": e_hi, "days_left": left,
            "share_days_with_fill": share, "projected_end_net_pct": proj, "early_pass": early, "futile": futile}


def checkpoint(ctx, start, end, pos: dict, res: dict, done: dict) -> dict | None:
    """Record the early-stop tests once per checkpoint day of this stage (keys: stage start, day)."""
    c = ctx.c
    el = (ctx.now - start).total_seconds() / 86400
    f = ctx.state / "checkpoints.jsonl"
    have = {(r.get("stage"), r.get("day")) for r in c.read_jsonl(f)}
    due = [k for k in P["checkpoint_days"] if el >= k and (c.iso(start), k) not in have]
    if not due:
        return None
    a = assess(ctx, start, end, pos, res, done)
    c.append_jsonl(f, [{"stage": c.iso(start), "day": k, "at": c.iso(ctx.now), **a} for k in due])
    return {"days": due, "early_pass": a["early_pass"], "futile": a["futile"]}


def metrics(ctx) -> dict:
    c = ctx.c
    init(ctx.params)
    start, end = stage_window(ctx)
    pos_rows = c.read_jsonl(ctx.state / "positions.jsonl")
    day_rows = c.read_jsonl(ctx.state / "days.jsonl")
    res_rows = c.read_jsonl(ctx.state / "resolved.jsonl")
    pos, done, res = first_by_key(pos_rows), first_by_key(day_rows), first_by_key(res_rows)
    B = book(ctx, start, end, pos, res, done)
    bank = P["bank_usd"]
    el = (min(ctx.now, end) - start).total_seconds() / 86400
    day = max(0, int(el))
    xs = list(B["units"].values())
    m, t = c.mean_t(xs)
    net = B["pnl"] / bank if B["mine"] else None
    best_day = max(B["by_day"], key=B["by_day"].get) if B["by_day"] else None
    best_cl = max(B["by_cluster"], key=B["by_cluster"].get) if B["by_cluster"] else None
    wo_day = (B["pnl"] - B["by_day"][best_day]) / bank if best_day else None
    wo_cl = (B["pnl"] - B["by_cluster"][best_cl]) / bank if best_cl else None
    all_days = stage_days(start, end)
    processed = [d.isoformat() for d in all_days if d.isoformat() in done]
    fill_days = sum(1 for d in processed if done[d].get("fills"))
    flags = []
    if len(processed) >= P["falsifier_flow_days"] and fill_days < P["falsifier_flow_min_fill_days"]:
        flags.append("falsified")
    elif len(xs) >= P["falsifier_money_min_days"] and t is not None and t <= P["falsifier_money_t"]:
        flags.append("falsified")
    cps = [r for r in c.read_jsonl(ctx.state / "checkpoints.jsonl") if r.get("stage") == c.iso(start)]
    last_cp = max(cps, key=lambda r: r["day"]) if cps else None
    if last_cp and last_cp.get("early_pass"):
        flags.append("early_pass")
    if last_cp and last_cp.get("futile"):
        flags.append("futile")
    if ctx.now >= end:
        flags.append("end")
    if len(pos_rows) != len(pos) or len(day_rows) != len(done) or len(res_rows) != len(res):
        flags.append("duplicate_rows")
    usd_month = B["pnl"] * 30 / el if (B["mine"] and el >= 1) else None
    if B["mine"]:
        head = (f"{net:+.2%} ({B['pnl']:+.0f} $) за {day}/{P['forward_days']} дн; дней со ставками {len(xs)}, "
                f"ставок {len(B['mine'])}")
    else:
        head = f"старт {c.iso(start)[:10]}; разобрано дней {len(processed)}, ставок пока нет"
    n_reg = len(c.read_json(c.LAB / "registry.json", {"experiments": []}).get("experiments", []))
    bm, bt = c.mean_t(B["brier"])
    statuses = Counter()
    for d in processed:
        statuses.update(done[d].get("fill_status") or {})
    dts_all = sum(done[d].get("decision_times") or 0 for d in processed)
    snap_all = sum(done[d].get("with_snapshot") or 0 for d in processed)
    return {"headline": head[:70], "day": day, "days": P["forward_days"], "units": len(xs),
            "net_pct": net, "monthly_pct": (net * 30 / el) if (net is not None and el >= 1) else None,
            "bank_usd": bank, "net_usd": round(B["pnl"], 2) if B["mine"] else None,
            "usd_month": round(usd_month, 2) if usd_month is not None else None,
            "net_stress_usd": round(B["stress"], 2) if B["mine"] else None,
            "net_stress_pct": B["stress"] / bank if B["mine"] else None,
            "money_bar_usd": round(bank * P["money_bar_monthly"] * P["forward_days"] / 30, 2),
            "control_net_pct": 0.0, "t": t, "luck_bar_now": c.luck_bar(max(n_reg, 1)),
            "mean_day_usd": m, "net_wo_best_pct": min(wo_day, wo_cl) if best_day else None,
            "net_wo_best_day_pct": wo_day, "best_day": best_day, "net_wo_best_cluster_pct": wo_cl,
            "best_cluster": best_cl, "pnl_by_side": {k: round(v, 2) for k, v in B["by_side"].items()},
            "pnl_by_cluster": {k: round(v, 2) for k, v in sorted(B["by_cluster"].items())},
            "positions": len(B["mine"]), "open_positions": B["open"],
            "largest_stake_usd": max((x["stake"] for x in B["mine"]), default=None),
            "largest_day_stake_usd": max((done[d].get("stake_usd") or 0 for d in processed), default=None),
            "target_days": len(all_days), "target_days_processed": len(processed), "days_with_fill": fill_days,
            "fills_per_day": (sum(done[d].get("fills") or 0 for d in processed) / len(processed)) if processed else None,
            "signals": sum(done[d].get("signals") or 0 for d in processed), "fill_status": dict(statuses),
            "decision_coverage": (snap_all / dts_all) if dts_all else None,
            "brier_vs_mid": {"positions": len(B["brier"]), "mean_diff": bm, "t": bt},
            "checkpoint": last_cp, "stage_start": c.iso(start), "stage_end": c.iso(end), "flags": flags}
