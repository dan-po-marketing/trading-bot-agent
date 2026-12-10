"""Development screen S = 47: do Kalshi's 15-minute "at least" windows pay YES while the reference stands still?
Director, 2026-12-10. Rules: PROTOCOL.md; numbers: params.json; gates: gates.json. Never counts toward any bar.

    --run screens 2026-12-10-kalshi-15m-ties/screen.py list      # settled windows of the 19 series (rule 1, 2)
    --run screens 2026-12-10-kalshi-15m-ties/screen.py candles   # 1-minute bid/ask candles of windows after a tie
    --run screens 2026-12-10-kalshi-15m-ties/screen.py sim       # rules 3-7, costs, controls -> results.json

Bulky downloads go to logs/ (git-ignored); work/ keeps compact summaries and the positions. A download phase that
reaches its own deadline exits 3: rerun the same line. The download code is screen 46's (2026-12-09-kalshi-15m-floor).
"""
from __future__ import annotations

import bisect
import gzip
import json
import math
import statistics
import sys
import time
import urllib.error
from collections import Counter, defaultdict
from concurrent.futures import ThreadPoolExecutor
from datetime import datetime, timezone
from zoneinfo import ZoneInfo

from lab import common as c

HERE = c.ROOT / "screens" / "2026-12-10-kalshi-15m-ties"
WORK = HERE / "work"
LOGS = c.ROOT / "logs" / "screen-2026-12-10-kalshi-15m-ties"
P = json.loads((HERE / "params.json").read_text())
K = "https://api.elections.kalshi.com/trade-api/v2"
KHOST = "api.elections.kalshi.com"
SERIES = list(P["series"])
ENERGY = set(P["energy_series"])
UTC = timezone.utc
ET = ZoneInfo("America/New_York")
STARTED = time.monotonic()
DEADLINE_S = 17 * 60
TOL = 1e-9
N = int(P["contracts"])
W = int(P["window_s"])
RD = int(P["strike_round_decimals"])


def ts(s) -> int:
    return int(c.parse(s).timestamp())


T0, T1 = ts(P["close_from"]), ts(P["close_to"])
SLICE = int(P["list_slice_days"]) * 86400
SLICES = list(range(T0, T1, SLICE))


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


def day_of(t: int) -> str:
    return datetime.fromtimestamp(t, UTC).strftime("%Y-%m-%d")


def fee(q: float) -> float:
    """Kalshi taker fee per order of params.json contracts, rounded up to the cent (quadratic, multiplier 1)."""
    return math.ceil(round(float(P["fee_rate"]) * N * q * (1 - q) * 100, 9)) / 100.0


def in_pause(t: int) -> bool:
    """Rule 3: Kalshi's weekly trading pause, Thursday 03:00-05:00 ET."""
    d = datetime.fromtimestamp(t, ET)
    p = P["kalshi_pause_et"]
    return d.weekday() == int(p["weekday"]) and int(p["from_hour"]) <= d.hour < int(p["to_hour"])


def cme_shut(t_close: int) -> bool:
    """Information only: the window's last minute in CME Globex's energy closure (ET): Mon-Thu 17:00-18:00, Friday from
    17:00, Saturday, Sunday before 18:00. The rules do not use it."""
    d = datetime.fromtimestamp(t_close - 60, ET)
    h = d.hour + d.minute / 60.0
    wd = d.weekday()
    if wd <= 3:
        return 17.0 <= h < 18.0
    if wd == 4:
        return h >= 17.0
    if wd == 5:
        return True
    return h < 18.0


# ---------------------------------------------------------------- phase: list (rules 1-2)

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
    for _ in range(100):
        q = {"series_ticker": s, "status": "settled", "limit": 1000,
             "min_close_ts": d0, "max_close_ts": min(d0 + SLICE, T1) - 1}
        if cur:
            q["cursor"] = cur
        r = get_retry(f"{K}/markets", **q)
        ms = r.get("markets") or []
        for m in ms:
            rows.append([m.get("ticker"), ts(m["open_time"]) if m.get("open_time") else None,
                         ts(m["close_time"]) if m.get("close_time") else None, m.get("floor_strike"),
                         m.get("strike_type"), m.get("result"), m.get("expiration_value"),
                         m.get("price_level_structure")])
        cur = r.get("cursor")
        if not cur or not ms:
            break
    else:
        raise RuntimeError("more than 100 pages")
    wgz(f, rows)
    return job, "new"


def rkey(x):
    v = num(x)
    return None if v is None else round(v, RD)


def build_windows() -> tuple[dict, dict]:
    """Rule 1 (windows) and rule 2 (qualifying: the two windows before tied) per series, in open order."""
    out, drop, pls = {}, Counter(), Counter()
    for s in SERIES:
        seen = {}
        for d0 in SLICES:
            for tk, ot, ct, fs, st, res, ev, pl in rgz(slice_file(s, d0)):
                if not tk or tk in seen:
                    continue
                seen[tk] = (tk, ot, ct, fs, st, res, ev, pl)
        ws = []
        for tk, ot, ct, fs, st, res, ev, pl in seen.values():
            pls[str(pl)] += 1
            if ot is None or ct is None or not (T0 <= ct < T1):
                drop["outside_or_no_time"] += 1
                continue
            if st != P["strike_type"]:
                drop["strike_type"] += 1
                continue
            if ct - ot != W:
                drop["window_length"] += 1
                continue
            if res not in ("yes", "no"):
                drop["result"] += 1
                continue
            k = rkey(fs)
            if k is None:
                drop["no_strike"] += 1
                continue
            ws.append({"series": s, "ticker": tk, "open": ot, "close": ct, "strike": k, "result": res,
                       "exp": rkey(ev)})
        ws.sort(key=lambda w: w["open"])
        by_close = {w["close"]: w for w in ws}
        for w in ws:
            a = by_close.get(w["open"])                       # k - 1
            b = by_close.get(a["open"]) if a else None        # k - 2
            w["prev1_tie"] = bool(a and a["strike"] == w["strike"])
            w["prev2_tie"] = bool(a and b and a["strike"] == w["strike"] and b["strike"] == a["strike"])
            nxt = by_close.get(w["close"] + W)                # information: did this window tie itself?
            nk = next((x for x in [None] if False), None)
            nx = None
            for cand in (ws_by_open := None,):
                pass
            w["next_strike"] = None
        opens = {w["open"]: w for w in ws}
        for w in ws:
            n = opens.get(w["close"])
            w["next_strike"] = n["strike"] if n else None
        out[s] = ws
    return out, {"dropped": dict(drop), "price_level_structure": dict(pls)}


def cmd_list() -> int:
    rate()
    jobs = [(s, d0) for s in SERIES for d0 in SLICES]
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
    wins, summ = build_windows()
    wgz(LOGS / "windows.json.gz", wins)
    per = {s: {"windows": len(ws), "prev1_tie": sum(w["prev1_tie"] for w in ws),
               "prev2_tie": sum(w["prev2_tie"] for w in ws)} for s, ws in wins.items()}
    summ.update({"complete": True, "slices": len(jobs), "errors_retried": dict(errs), "per_series": per,
                 "windows": sum(v["windows"] for v in per.values()),
                 "qualifying": sum(v["prev2_tie"] for v in per.values()),
                 "one_tie_windows": sum(v["prev1_tie"] for v in per.values())})
    c.write_json(WORK / "list_summary.json", summ)
    print(json.dumps({"phase": "list", "status": "complete", "windows": summ["windows"],
                      "qualifying": summ["qualifying"], "one_tie_windows": summ["one_tie_windows"]}))
    return 0


# ---------------------------------------------------------------- phase: candles

def plan_candles(wins: dict) -> list:
    """Requests of windows after one or more ties (the rule's windows and the one-tie information set), consecutive by
    open, each at most candle_max_periods ticker-minutes and candle_max_tickers tickers."""
    span = 60 * int(P["candle_minutes_after_open"])
    ws = sorted((w for s in SERIES for w in wins[s] if w["prev1_tie"]), key=lambda w: (w["open"], w["series"]))
    cap_p, cap_t = int(P["candle_max_periods"]), int(P["candle_max_tickers"])

    def cost(g):
        return len(g) * ((g[-1]["open"] + span - g[0]["open"] - 60) // 60 + 1)

    groups, cur = [], []
    for w in ws:
        trial = cur + [w]
        if cur and (cost(trial) > cap_p or len(trial) > cap_t):
            groups.append(cur)
            cur = [w]
        else:
            cur = trial
    if cur:
        groups.append(cur)
    return [[k, [w["ticker"] for w in g], g[0]["open"] + 60, g[-1]["open"] + span] for k, g in enumerate(groups)]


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
        jobs = plan_candles(rgz(LOGS / "windows.json.gz"))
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


# ---------------------------------------------------------------- phase: sim (rules 3-7)

def quote_grid(rows: list, t_open: int) -> list:
    """The quote standing at each whole minute t_open + 60 j, j = 1..candle_minutes_after_open: (bid, ask) of the last
    candle ending at or before it (and after the open), or None before the first candle."""
    rows = sorted((r for r in rows if r[0] > t_open), key=lambda r: r[0])
    ends = [r[0] for r in rows]
    out = []
    for j in range(1, int(P["candle_minutes_after_open"]) + 1):
        i = bisect.bisect_right(ends, t_open + 60 * j) - 1
        out.append((rows[i][1], rows[i][2]) if i >= 0 else None)
    return out


def yes_ask(q):
    if q is None:
        return None
    a = q[1]
    return a if (a is not None and 0 < a < 1) else None


def no_ask(q):
    if q is None:
        return None
    b = q[0]
    return round(1.0 - b, 6) if (b is not None and 0 < b < 1) else None


def mid_yes(q):
    if q is None or q[0] is None or q[1] is None or not (0 < q[0] < q[1] <= 1):
        return None
    return (q[0] + q[1]) / 2.0


def in_band(a) -> bool:
    return a is not None and float(P["price_min"]) - TOL <= a <= float(P["price_max"]) + TOL


def scan(w: dict, g: list, counts: Counter, tag: str):
    """Rules 3-5 for one window: the signal minute and the fill, or None."""
    slip = float(P["fill_slip_max"])
    for j in P["decision_minutes"]:
        j = int(j)
        t = w["open"] + 60 * j
        if in_pause(t) or in_pause(t + 60):
            counts[f"{tag}pause_minutes"] += 1
            continue
        a = yes_ask(g[j - 1])
        if not in_band(a):
            continue
        counts[f"{tag}signals"] += 1
        f = yes_ask(g[j]) if j < len(g) else None
        if f is None or not in_band(f) or f > a + slip + TOL:
            counts[f"{tag}missed"] += 1
            continue
        return {"minute": j, "t": t, "fill_ts": t + 60, "dprice": a, "fill": round(f, 6), "q_fill": g[j]}
    return None


def make_pos(w: dict, hit: dict) -> dict:
    f = hit["fill"]
    pay = 1.0 if w["result"] == "yes" else 0.0
    fs = round(f + float(P["stress_add"]), 6)
    mf = mid_yes(hit["q_fill"])
    na = no_ask(hit["q_fill"])
    tied = None
    if w["exp"] is not None:
        tied = w["exp"] == w["strike"]
    elif w["next_strike"] is not None:
        tied = w["next_strike"] == w["strike"]
    return {"series": w["series"], "ticker": w["ticker"], "side": "yes", "date": day_of(w["close"]),
            "open": w["open"], "close": w["close"], "t": hit["t"], "fill_ts": hit["fill_ts"], "minute": hit["minute"],
            "dprice": hit["dprice"], "fill": f, "fee": fee(f), "payout": pay,
            "pnl": round(N * (pay - f) - fee(f), 4),
            "pnl_stress": round(N * (pay - fs) - fee(fs), 4),
            "mid_fill": None if mf is None else round(mf, 5),
            "pnl_mid": None if mf is None else round(N * (pay - mf), 4),
            "mirror_no_fill": na if in_band(na) else None,
            "mirror_no_pnl": (round(N * ((1.0 - pay) - na) - fee(na), 4) if in_band(na) else None),
            "tied": tied, "cme_shut": cme_shut(w["close"])}


def run_rule(wins: list, grids: dict, counts: Counter, tag: str, key: str) -> list:
    """Rules 3-7 over the windows whose `key` flag holds, with the bank cap (rule 7)."""
    hits = []
    order = {s: i for i, s in enumerate(SERIES)}
    for w in wins:
        if not w[key]:
            continue
        counts[f"{tag}qualifying"] += 1
        g = grids.get(w["ticker"])
        if g is None:
            counts[f"{tag}no_candles"] += 1
            continue
        h = scan(w, g, counts, tag)
        if h is None:
            counts[f"{tag}no_fill"] += 1
            continue
        hits.append((h["fill_ts"], order[w["series"]], w, h))
    hits.sort(key=lambda x: (x[0], x[1]))
    pos, open_closes = [], []
    cap = int(P["max_open_positions"])
    for fts, _, w, h in hits:
        open_closes = [cl for cl in open_closes if cl > fts]
        if len(open_closes) >= cap:
            counts[f"{tag}skipped_bank"] += 1
            continue
        open_closes.append(w["close"])
        pos.append(make_pos(w, h))
    return pos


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
        per = [p["pnl"] / N for p in ps]
        m, t = c.mean_t(per)
        mids = [p for p in ps if p["pnl_mid"] is not None]
        ties = [p for p in ps if p["tied"] is not None]
        mir = [p for p in ps if p["mirror_no_pnl"] is not None]
        out[str(k)] = {"n": len(ps), "usd": round(sum(p["pnl"] for p in ps), 2),
                       "usd_stress": round(sum(p["pnl_stress"] for p in ps), 2),
                       "usd_before_costs": round(sum(p["pnl_mid"] for p in mids), 2),
                       "c_per_contract": None if m is None else round(100 * m, 3), "t": None if t is None else round(t, 2),
                       "won_share": round(sum(p["payout"] for p in ps) / len(ps), 4),
                       "tie_share": round(sum(1 for p in ties if p["tied"]) / len(ties), 4) if ties else None,
                       "mean_fill": round(sum(p["fill"] for p in ps) / len(ps), 4),
                       "mirror_no_usd": round(sum(p["mirror_no_pnl"] for p in mir), 2), "mirror_no_n": len(mir)}
    return out


def tape_check(pos: list) -> dict:
    """Information: contracts takers bought YES at or under the position's fill price within 60 s of the fill minute
    (Kalshi's public trade tape)."""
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
        wsec = int(P["tape_window_s"])
        try:
            r = get_retry(f"{K}/markets/trades", tries=3, ticker=p["ticker"], min_ts=p["fill_ts"] - 60 - wsec,
                          max_ts=p["fill_ts"] + wsec, limit=1000)
        except Exception:  # noqa: BLE001
            fails += 1
            continue
        n = 0.0
        for tr in r.get("trades") or []:
            if tr.get("taker_side") != "yes":
                continue
            px = num(tr.get("yes_price_dollars"))
            cnt = num(tr.get("count_fp") or tr.get("count") or 0) or 0.0
            if px is not None and px <= p["fill"] + TOL:
                n += cnt
        got.append(n)
    got.sort()
    return {"read": len(got), "failed": fails, "sampled": len(sample),
            "share_at_least_stake": (sum(1 for x in got if x >= N) / len(got)) if got else None,
            "share_any": (sum(1 for x in got if x > 0) / len(got)) if got else None,
            "median_contracts": (got[len(got) // 2] if got else None)}


def summary(pos: list) -> dict:
    bks, bkst, wb = book(pos), book(pos, "pnl_stress"), without_best(pos)
    return {"units": bks["units"], "t": bks["t"], "pct_month": bks["pct_month"], "usd_month": bks["usd_month"],
            "stress_pct_month": bkst["pct_month"], "pct_month_without_best": wb["pct_month_without_best"],
            "positions": len(pos), "total_usd": bks["total_usd"]}


def cmd_sim() -> int:
    rate()
    wins = rgz(LOGS / "windows.json.gz")
    jobs = rgz(LOGS / "candle_jobs.json.gz")
    failed_req, raw = 0, {}
    for k, tks, a, b in jobs:
        f = cand_file(k)
        if not f.exists():
            failed_req += 1
            continue
        raw.update(rgz(f))
    allw = sorted((w for s in SERIES for w in wins[s]), key=lambda w: (w["open"], w["series"]))
    grids = {}
    for w in allw:
        if w["prev1_tie"] and w["ticker"] in raw:
            grids[w["ticker"]] = quote_grid(raw[w["ticker"]] or [], w["open"])
    counts = Counter()
    pos = run_rule(allw, grids, counts, "", "prev2_tie")
    info1 = run_rule(allw, grids, counts, "one_tie_", "prev1_tie")
    bks, bkst, wb = book(pos), book(pos, "pnl_stress"), without_best(pos)
    per = [p["pnl"] / N for p in pos]
    mr, tr_ = c.mean_t(per) if per else (None, None)
    with_mid = [p for p in pos if p["pnl_mid"] is not None]
    before = sum(p["pnl_mid"] for p in with_mid)
    half_quote = sum(N * (p["fill"] - p["mid_fill"]) for p in with_mid)
    fees = sum(p["fee"] for p in pos)
    q = [w for w in allw if w["prev2_tie"]]
    q_tied = [w for w in q if (w["exp"] is not None) or (w["next_strike"] is not None)]
    tie_q = sum(1 for w in q_tied if ((w["exp"] == w["strike"]) if w["exp"] is not None
                                       else (w["next_strike"] == w["strike"])))
    allw_t = [w for w in allw if w["exp"] is not None]
    tie_all = sum(1 for w in allw_t if w["exp"] == w["strike"])
    mir = [p for p in pos if p["mirror_no_pnl"] is not None]
    nq = counts["qualifying"]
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
        "qualifying_windows": nq,
        "offered_share": (len(pos) + counts["skipped_bank"]) / nq if nq else 0.0,
        "tie_rate": tie_q / len(q_tied) if q_tied else 0.0,
        "tie_rate_all_windows": tie_all / len(allw_t) if allw_t else 0.0,
        "won_share": (sum(p["payout"] for p in pos) / len(pos)) if pos else 0.0,
        "mean_fill": (sum(p["fill"] for p in pos) / len(pos)) if pos else 0.0,
        "c_per_contract": 100 * mr if mr is not None else 0.0,
        "t_per_position": tr_ if tr_ is not None else 0.0,
        "before_costs_usd": before,
        "half_quote_usd": half_quote,
        "fees_usd": fees,
        "mirror_no_usd": sum(p["mirror_no_pnl"] for p in mir),
        "mirror_no_positions": len(mir),
        "windows": len(allw),
        "list_failed_slices": sum(1 for s in SERIES for d0 in SLICES if not slice_file(s, d0).exists()),
        "candles_failed_share": failed_req / len(jobs) if jobs else 0.0,
    }
    for k, v in list(metrics.items()):
        if isinstance(v, float) and not math.isfinite(v):
            metrics[k] = 0.0
    tape = tape_check(pos)
    res = {
        "metrics": metrics,
        "book": {k: v for k, v in bks.items() if k != "days"}, "stress": {k: v for k, v in bkst.items() if k != "days"},
        "without_best": wb, "days": bks["days"],
        "by_series": split(pos, lambda p: p["series"]),
        "by_cme_shut": split(pos, lambda p: "shut" if p["cme_shut"] else "open"),
        "by_energy": split(pos, lambda p: "energy" if p["series"] in ENERGY else "other"),
        "by_fill": split(pos, lambda p: "02-50c" if p["fill"] < 0.5 else ("50-90c" if p["fill"] < 0.9 else "90-98c")),
        "by_hour_utc": split(pos, lambda p: f"{datetime.fromtimestamp(p['open'], UTC).hour:02d}"),
        "by_weekday_utc": split(pos, lambda p: datetime.fromtimestamp(p["open"], UTC).strftime("%a")),
        "by_month": split(pos, lambda p: p["date"][:7]),
        "by_minute": split(pos, lambda p: p["minute"]),
        "by_tied": split(pos, lambda p: str(p["tied"])),
        "one_tie_information": {"summary": summary(info1), "by_series": split(info1, lambda p: p["series"]),
                                "by_cme_shut": split(info1, lambda p: "shut" if p["cme_shut"] else "open")},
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
    fn = {"list": cmd_list, "candles": cmd_candles, "sim": cmd_sim}.get(cmd)
    if fn is None:
        print(__doc__)
        return 2
    return fn()


if __name__ == "__main__":
    sys.exit(main())
