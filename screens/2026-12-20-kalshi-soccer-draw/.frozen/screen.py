"""Screen 50 (2026-12-20): buy the draw ("Tie") before kickoff in Kalshi's soccer game markets.
Rules: PROTOCOL.md (rules 1-12); numbers: params.json. Candle and fee code adapted from screen 49's screen.py
(2026-12-20-kalshi-temp-decided), which ran clean.

    --run screens 2026-12-20-kalshi-soccer-draw/screen.py list      # settled markets of the soccer series, two routes
    --run screens 2026-12-20-kalshi-soccer-draw/screen.py candles   # 1-minute Tie candles before each decision (resumable)
    --run screens 2026-12-20-kalshi-soccer-draw/screen.py sim       # signals, fills, bank, P&L -> results.json

`candles` stops itself after T_LIMIT_S and exits 0, printing "incomplete"; rerun it until it prints "complete".
`sim` exits 3 while the download is incomplete. Downloads go to work/ compressed, written atomically."""
from __future__ import annotations

import bisect
import gzip
import json
import math
import statistics as st
import sys
import time
import urllib.error
import urllib.parse
from collections import Counter, defaultdict

from lab import common as c

HERE = c.ROOT / "screens" / "2026-12-20-kalshi-soccer-draw"
WORK = HERE / "work"
K = "https://api.elections.kalshi.com/trade-api/v2"
KHOST = "api.elections.kalshi.com"
P = json.loads((HERE / "params.json").read_text())
T_LIMIT_S = 17 * 60          # each download run stops itself inside tick.py's 20-minute limit
EPS = 1e-9


def ts(s) -> int:
    return int(c.parse(s).timestamp())


def wgz(path, obj) -> None:
    path.parent.mkdir(parents=True, exist_ok=True)
    tmp = path.with_suffix(path.suffix + ".tmp")
    tmp.write_bytes(gzip.compress(json.dumps(obj, separators=(",", ":")).encode()))
    tmp.replace(path)


def rgz(path):
    return json.loads(gzip.decompress(path.read_bytes()))


def rate() -> None:
    # Kalshi basic tier: 20 reads a second published (docs.kalshi.com, rate limits); its listing and candle routes
    # drew HTTP 429 above about 4 a second (LEARNINGS, 2026-11-30), so params.json kalshi_rate_per_s (3.5).
    c.set_rate(KHOST, float(P["kalshi_rate_per_s"]))


def get_retry(url: str, tries: int = 6, **q):
    for k in range(tries):
        try:
            return c.get(url, **q)
        except urllib.error.HTTPError as e:
            if e.code in (400, 404) or k == tries - 1:
                raise
        except Exception:  # noqa: BLE001 - transient after the lab's own retries: retried in place
            if k == tries - 1:
                raise
        time.sleep(5 * (k + 1))


def dollars(d: dict | None, key: str = "close") -> float | None:
    """A candle side's close in dollars (rule 2). Live candles carry `close_dollars` (dollars). Historical candles
    carry `close`: an integer or integer-like string is cents; a decimal is dollars when at most 1, else cents."""
    if not d:
        return None
    s = d.get(f"{key}_dollars")
    if s not in (None, ""):
        return float(s)
    s = d.get(key)
    if s in (None, ""):
        return None
    if isinstance(s, int) or (isinstance(s, str) and "." not in s):
        return float(s) / 100.0
    v = float(s)
    return v if v <= 1.0 else v / 100.0


def load_parts(sub: str) -> dict:
    out = {}
    for p in sorted((WORK / sub).glob("part-*.json.gz")):
        out.update(rgz(p))
    return out


def save_part(sub: str, data: dict) -> None:
    if not data:
        return
    d = WORK / sub
    d.mkdir(parents=True, exist_ok=True)
    k = len(list(d.glob("part-*.json.gz")))
    wgz(d / f"part-{k:04d}.json.gz", data)


def failures() -> dict:
    p = WORK / "candles" / "failed.json"
    return json.loads(p.read_text()) if p.exists() else {}


def save_failures(f: dict) -> None:
    (WORK / "candles").mkdir(parents=True, exist_ok=True)
    (WORK / "candles" / "failed.json").write_text(json.dumps(f, indent=0))


# ---------- phase: list (rule 1) ----------

KEEP = ("ticker", "event_ticker", "yes_sub_title", "open_time", "close_time", "occurrence_datetime",
        "settlement_ts", "result", "settlement_value_dollars", "status")


def pages(url: str, q: dict) -> list:
    out, cur = [], None
    for _ in range(400):
        qq = dict(q)
        if cur:
            qq["cursor"] = cur
        r = get_retry(url, **qq)
        ms = r.get("markets", [])
        out += [{k: m.get(k) for k in KEEP} for m in ms]
        cur = r.get("cursor")
        if not cur or not ms:
            break
    return out


def cmd_list() -> int:
    rate()
    lo, hi = ts(P["close_from"]), ts(P["close_to"])
    mk, routes, errors = {}, defaultdict(set), Counter()
    for s in P["series"]:
        for route, url, q in (("hist", f"{K}/historical/markets", {"series_ticker": s, "limit": 1000}),
                              ("live", f"{K}/markets", {"series_ticker": s, "status": "settled", "limit": 1000,
                                                        "min_close_ts": lo, "max_close_ts": hi - 1})):
            try:
                ms = pages(url, q)
            except Exception:  # noqa: BLE001 - a series one route does not serve
                errors[route] += 1
                continue
            for m in ms:
                if not m.get("close_time") or not (lo <= ts(m["close_time"]) < hi):
                    continue
                mk[m["ticker"]] = {"series": s, **m}
                routes[m["ticker"]].add(route)
    ev = defaultdict(list)
    for tk, m in mk.items():
        ev[m["event_ticker"]].append(m)
    out, cnt = [], Counter()
    for e, ms in sorted(ev.items()):
        ties = [m for m in ms if (m.get("yes_sub_title") or "") == "Tie"]
        why = None
        if len(ms) != 3 or len(ties) != 1:
            why = "not_three_way_one_tie"
        else:
            tie = ties[0]
            if not tie.get("occurrence_datetime") or not tie.get("open_time"):
                why = "no_occurrence_or_open"
            else:
                occ, close = ts(tie["occurrence_datetime"]), ts(tie["close_time"])
                T = occ - int(P["decide_before_occurrence_s"])
                gap = close - occ
                if not (int(P["close_minus_occurrence_min_s"]) <= gap <= int(P["close_minus_occurrence_max_s"])):
                    why = "close_occurrence_gap"
                elif ts(tie["open_time"]) > T:
                    why = "listed_after_decision"
        cnt[why or "regular"] += 1
        if why:
            continue
        tie = ties[0]
        occ, close = ts(tie["occurrence_datetime"]), ts(tie["close_time"])
        T = occ - int(P["decide_before_occurrence_s"])
        out.append({"event": e, "series": tie["series"], "tie": tie["ticker"], "T": T, "occ": occ, "close": close,
                    "date": time.strftime("%Y-%m-%d", time.gmtime(T)),
                    "route": "hist" if "hist" in routes[tie["ticker"]] else "live",
                    "settle": ts(tie["settlement_ts"]) if tie.get("settlement_ts") else None,
                    "result": tie.get("result"), "sv": tie.get("settlement_value_dollars")})
    wgz(WORK / "events.json.gz", out)
    print(json.dumps({"phase": "list", "markets": len(mk), "events": len(ev), **cnt, "route_errors": dict(errors),
                      "dates": len({x["date"] for x in out}), "by_route": dict(Counter(x["route"] for x in out)),
                      "series_with_events": len({x["series"] for x in out})}))
    return 0


# ---------- phase: candles (rule 2) ----------

def parse_candles(cs: list) -> list:
    return [[int(cd["end_period_ts"]), dollars(cd.get("yes_bid")), dollars(cd.get("yes_ask"))]
            for cd in (cs or []) if cd.get("end_period_ts")]


def one_market(e: dict, a: int, b: int, first: str) -> list:
    """One market's candles: the route the listing named first, the other route on failure."""
    urls = {"hist": f"{K}/historical/markets/{urllib.parse.quote(e['tie'], safe='')}/candlesticks",
            "live": f"{K}/series/{e['series']}/markets/{urllib.parse.quote(e['tie'], safe='')}/candlesticks"}
    order = [first, "live" if first == "hist" else "hist"]
    err = None
    for r in order:
        try:
            rr = get_retry(urls[r], tries=3, start_ts=a, end_ts=b, period_interval=1)
            return parse_candles(rr.get("candlesticks"))
        except Exception as x:  # noqa: BLE001
            err = x
    raise err  # type: ignore[misc]


def cmd_candles() -> int:
    rate()
    t0 = time.monotonic()
    evs = rgz(WORK / "events.json.gz")
    done, fail = load_parts("candles"), failures()
    todo = [e for e in evs if e["event"] not in done and fail.get(e["event"], 0) < 2]
    buf, stopped, n_batch, n_single = {}, False, 0, 0
    before, after = int(P["candle_before_s"]), int(P["candle_after_s"])

    # live route: batches of Tie markets whose decision falls in one clock hour
    groups = defaultdict(list)
    for e in todo:
        if e["route"] == "live":
            groups[e["T"] // 3600 * 3600].append(e)
    minutes = (before + 3600 + after) // 60 + 1
    per = max(1, int(P["live_batch_max_ticker_minutes"]) // minutes)
    for h in sorted(groups):
        es = groups[h]
        for i in range(0, len(es), per):
            if time.monotonic() - t0 > T_LIMIT_S:
                stopped = True
                break
            chunk = es[i:i + per]
            a, b = h - before, h + 3600 + after
            try:
                r = get_retry(f"{K}/markets/candlesticks", tries=4, market_tickers=",".join(x["tie"] for x in chunk),
                              start_ts=a, end_ts=b, period_interval=1)
                got = {m["market_ticker"]: parse_candles(m.get("candlesticks")) for m in r.get("markets", [])}
                for e in chunk:
                    if e["tie"] in got:
                        buf[e["event"]] = got[e["tie"]]
                    else:
                        buf[e["event"]] = one_market(e, e["T"] - before, e["T"] + after, "live")
                        n_single += 1
                n_batch += 1
            except Exception:  # noqa: BLE001 - one market at a time, then the other route
                for e in chunk:
                    try:
                        buf[e["event"]] = one_market(e, e["T"] - before, e["T"] + after, "live")
                        n_single += 1
                    except Exception:  # noqa: BLE001
                        fail[e["event"]] = fail.get(e["event"], 0) + 1
                save_failures(fail)
            if len(buf) >= 300:
                save_part("candles", buf)
                buf = {}
        if stopped:
            break
    save_part("candles", buf)
    buf = {}
    # historical route: one request a market
    if not stopped:
        for e in sorted((e for e in todo if e["route"] == "hist"), key=lambda x: (x["T"], x["event"])):
            if time.monotonic() - t0 > T_LIMIT_S:
                stopped = True
                break
            try:
                buf[e["event"]] = one_market(e, e["T"] - before, e["T"] + after, "hist")
                n_single += 1
            except Exception:  # noqa: BLE001
                fail[e["event"]] = fail.get(e["event"], 0) + 1
                save_failures(fail)
            if len(buf) >= 300:
                save_part("candles", buf)
                buf = {}
    save_part("candles", buf)
    save_failures(fail)
    done = load_parts("candles")
    left = [e for e in evs if e["event"] not in done and fail.get(e["event"], 0) < 2]
    print(json.dumps({"phase": "candles", "status": "complete" if not left else "incomplete", "done": len(done),
                      "left": len(left), "batches_this_run": n_batch, "single_this_run": n_single,
                      "empty": sum(1 for v in done.values() if not v),
                      "failed_twice": sum(1 for v in fail.values() if v >= 2)}))
    return 0


# ---------- phase: sim (rules 3-12) ----------

class Quotes:
    def __init__(self, rows: list):
        rows = sorted(rows)
        self.end = [r[0] for r in rows]
        self.rows = rows

    def at(self, t: int):
        """Rule 2: the last candle ending at or before t and after t - quote_max_age_s: (bid, ask) or None."""
        i = bisect.bisect_right(self.end, t) - 1
        if i < 0 or self.end[i] <= t - int(P["quote_max_age_s"]):
            return None
        return self.rows[i][1], self.rows[i][2]


def valid(x) -> bool:
    return x is not None and 0 < x < 1


def fee(q: float) -> float:
    """Kalshi's taker fee per order, rounded up to the cent (rule 10)."""
    return math.ceil(round(float(P["fee_rate"]) * int(P["contracts"]) * q * (1 - q) * 100, 9)) / 100.0


def payout_yes(e: dict) -> float | None:
    if e.get("result") == "yes":
        return 1.0
    if e.get("result") == "no":
        return 0.0
    try:
        v = float(e.get("sv"))
        return v if 0 <= v <= 1 else None
    except (TypeError, ValueError):
        return None


def cmd_sim() -> int:
    evs = rgz(WORK / "events.json.gz")
    cds, fail = load_parts("candles"), failures()
    left = [e for e in evs if e["event"] not in cds and fail.get(e["event"], 0) < 2]
    if left:
        print(json.dumps({"phase": "sim", "refused": "candles incomplete", "left": len(left)}))
        return 3
    C = int(P["contracts"])
    lo_a, hi_a, wmax = float(P["tie_ask_min"]), float(P["tie_ask_max"]), float(P["max_quote_width"])
    cnt, ps, calib = Counter(), [], []
    open_until: list = []
    unresolved = 0
    for e in sorted(evs, key=lambda x: (x["T"], x["event"])):
        cnt["events"] += 1
        cd = cds.get(e["event"])
        if cd is None:
            cnt["candles_failed"] += 1
            continue
        T = int(e["T"])
        f = T + int(P["fill_delay_s"])
        qs = Quotes(cd)
        q0 = qs.at(T)
        if not q0 or not valid(q0[0]) or not valid(q0[1]):
            cnt["no_two_sided_quote_at_decision"] += 1
            continue
        b0, a0 = q0
        py = payout_yes(e)
        if a0 - b0 > wmax + EPS:
            cnt["quote_too_wide"] += 1
            continue
        if py is not None:
            calib.append({"mid": (a0 + b0) / 2, "pay": py, "ask": a0})
        if not (lo_a - EPS <= a0 <= hi_a + EPS):
            cnt["ask_out_of_band"] += 1
            continue
        if e["close"] <= f:
            cnt["closed_before_fill"] += 1
            continue
        q1 = qs.at(f)
        if not q1 or not valid(q1[1]):
            cnt["no_ask_at_fill"] += 1
            continue
        qa = q1[1]
        if not (lo_a - EPS <= qa <= hi_a + EPS) or qa > a0 + float(P["max_fill_slip"]) + EPS:
            cnt["fill_ask_moved"] += 1
            continue
        open_until = [u for u in open_until if u > T]
        if (len(open_until) + 1) * float(P["slot_usd"]) > float(P["bank_usd"]) + EPS:
            cnt["cap"] += 1
            continue
        open_until.append(e["settle"] or (e["close"] + int(P["settle_fallback_s"])))
        cnt["filled"] += 1
        if py is None:
            unresolved += 1
            continue
        qs_ = qa + float(P["stress_add"])
        mid_f = (q1[0] + q1[1]) / 2 if valid(q1[0]) else None
        ps.append({"event": e["event"], "series": e["series"], "date": e["date"], "route": e["route"], "T": T,
                   "q": qa, "fee": fee(qa), "cost": C * qa + fee(qa), "pay": py,
                   "pnl": C * (py - qa) - fee(qa), "pnl_s": C * (py - qs_) - fee(qs_),
                   "bid0": b0, "ask0": a0, "bid_f": q1[0], "ask_f": qa,
                   "pnl_mid": None if mid_f is None else C * (py - mid_f)})
    n = len(ps)
    months = float(P["window_days"]) / float(P["month_days"])
    bank = float(P["bank_usd"])
    pct = lambda usd: usd / bank / months * 100.0  # noqa: E731
    tot, tot_s = sum(p["pnl"] for p in ps), sum(p["pnl_s"] for p in ps)
    by_date, by_series = defaultdict(float), defaultdict(float)
    for p in ps:
        by_date[p["date"]] += p["pnl"]
        by_series[p["series"]] += p["pnl"]
    days = sorted(by_date)
    _, t_date = c.mean_t([by_date[d] for d in days])
    _, t_pos = c.mean_t([p["pnl"] for p in ps])
    _, t_cl = c.clustered_t([p["pnl"] for p in ps], [p["date"] for p in ps]) if n >= 2 else (None, None)
    best = max([0.0, max((p["pnl"] for p in ps), default=0.0), max(by_date.values(), default=0.0),
                max(by_series.values(), default=0.0)])
    wins = sum(1 for p in ps if p["pay"] == 1.0)

    def cents(xs):
        mm, tt = c.mean_t(xs)
        return {"n": len(xs), "cents_per_contract": round(mm / C * 100, 3) if mm is not None else None,
                "t": round(tt, 3) if tt is not None else None}

    def grp(key):
        d = defaultdict(list)
        for p in ps:
            d[key(p)].append(p)
        res = {}
        for k, v in sorted(d.items()):
            mm, tt = c.mean_t([x["pnl"] for x in v])
            mids = [x["pnl_mid"] for x in v if x["pnl_mid"] is not None]
            res[str(k)] = {"n": len(v), "usd": round(sum(x["pnl"] for x in v), 2),
                           "per_dollar": round(sum(x["pnl"] for x in v) / sum(x["cost"] for x in v), 5),
                           "t": round(tt, 3) if tt is not None else None,
                           "tie_win_rate": round(sum(1 for x in v if x["pay"] == 1.0) / len(v), 5),
                           "mean_fill": round(st.mean(x["q"] for x in v), 5),
                           "mid_cents_per_contract": round(st.mean(mids) / C * 100, 3) if mids else None}
        return res

    def band(q):
        return "%.2f-%.2f" % (math.floor(q * 20 + EPS) / 20, math.floor(q * 20 + EPS) / 20 + 0.05)

    cal_bins = defaultdict(list)
    for x in calib:
        cal_bins[band(x["mid"])].append(x)
    calibration = {k: {"n": len(v), "mean_mid": round(st.mean(x["mid"] for x in v), 4),
                       "tie_rate": round(st.mean(x["pay"] for x in v), 4),
                       "tie_minus_mid_cents": round((st.mean(x["pay"] for x in v) - st.mean(x["mid"] for x in v)) * 100,
                                                    3)} for k, v in sorted(cal_bins.items())}
    allx = [x["pay"] - x["mid"] for x in calib]
    m_all, t_all = c.mean_t(allx)
    filled_n = n + unresolved
    metrics = {
        "units": len(days), "t": round(t_date, 4) if t_date is not None else 0.0,
        "pct_month": round(pct(tot), 4), "stress_pct_month": round(pct(tot_s), 4),
        "pct_month_without_best": round(pct(tot - best), 4),
        "candle_fail_share": round(sum(1 for e in evs if e["event"] not in cds) / len(evs), 5) if evs else 1.0,
        "unresolved_share": round(unresolved / filled_n, 5) if filled_n else 0.0,
        "usd_month": round(tot / months, 2), "bank_usd": bank,
        "positions": n, "t_by_position": round(t_pos, 4) if t_pos is not None else None,
        "t_position_clustered_by_date": round(t_cl, 4) if t_cl is not None else None,
        "tie_win_rate": round(wins / n, 5) if n else None,
        "mean_fill": round(st.mean(p["q"] for p in ps), 5) if n else None,
        "win_minus_fill_cents": round((wins / n - st.mean(p["q"] for p in ps)) * 100, 3) if n else None,
        "tie_minus_mid_cents_all_quoted": round(m_all * 100, 3) if m_all is not None else None,
        "tie_minus_mid_t_all_quoted": round(t_all, 3) if t_all is not None else None,
        "fee_cents_per_contract": round(st.mean(p["fee"] for p in ps) / C * 100, 3) if n else None,
        "per_dollar": round(tot / sum(p["cost"] for p in ps), 5) if n else None,
        "pnl_usd": round(tot, 2), "pnl_stress_usd": round(tot_s, 2), "months": round(months, 4),
        "positions_per_day": round(n / float(P["window_days"]), 3), "best_removed_usd": round(best, 2),
        "largest_cost_usd": round(max((p["cost"] for p in ps), default=0.0), 2),
        "mean_cost_usd": round(st.mean(p["cost"] for p in ps), 2) if n else None,
    }
    out = {"metrics": metrics,
           "counts": dict(cnt),
           "information": {
               "at_fill_midpoint_no_fee": cents([p["pnl_mid"] for p in ps if p["pnl_mid"] is not None]),
               "tie_calibration_at_decision_by_mid": calibration,
               "by_fill_band": grp(lambda p: band(p["q"])),
               "by_route": grp(lambda p: p["route"]),
               "by_series": grp(lambda p: p["series"]),
               "by_month": grp(lambda p: p["date"][:7]),
               "best_date": max(by_date, key=by_date.get) if by_date else None,
               "best_series": max(by_series, key=by_series.get) if by_series else None,
               "daily_usd": {d: round(by_date[d], 2) for d in days},
           },
           "positions": [{k: (round(v, 4) if isinstance(v, float) else v) for k, v in p.items()} for p in ps]}
    (HERE / "results.json").write_text(json.dumps(out, indent=1))
    print(json.dumps({"metrics": metrics, "counts": dict(cnt)}, indent=1))
    return 0


def main() -> int:
    cmd = sys.argv[1] if len(sys.argv) > 1 else ""
    return {"list": cmd_list, "candles": cmd_candles, "sim": cmd_sim}.get(cmd, lambda: 2)()


if __name__ == "__main__":
    sys.exit(main())
