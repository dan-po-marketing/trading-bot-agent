"""Screen 51 (2026-12-20): buy the under (NO of the "Over X" line nearest even) before the start of Kalshi game totals.
Rules: PROTOCOL.md (rules 1-12); numbers: params.json. Candle, quote and fee code adapted from screen 50's screen.py
(2026-12-20-kalshi-soccer-draw), which ran clean.

    --run screens 2026-12-20-kalshi-totals-under/screen.py list      # settled markets of the total series (live route)
    --run screens 2026-12-20-kalshi-totals-under/screen.py candles   # 1-minute candles around each decision (resumable)
    --run screens 2026-12-20-kalshi-totals-under/screen.py sim       # line choice, fills, bank, P&L -> results.json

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

HERE = c.ROOT / "screens" / "2026-12-20-kalshi-totals-under"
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

KEEP = ("ticker", "event_ticker", "yes_sub_title", "floor_strike", "open_time", "close_time", "occurrence_datetime",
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


def offset_of(series: str) -> int:
    if series in P["series_4h"]:
        return int(P["decide_before_occurrence_4h_s"])
    return int(P["decide_before_occurrence_5h_s"])


def cmd_list() -> int:
    rate()
    lo, hi = ts(P["list_close_from"]), ts(P["list_close_to"])
    d_lo, d_hi = ts(P["decide_from"]), ts(P["decide_to"])
    mk, errors = {}, Counter()
    for s in list(P["series_4h"]) + list(P["series_5h"]):
        try:
            ms = pages(f"{K}/markets", {"series_ticker": s, "status": "settled", "limit": 1000,
                                        "min_close_ts": lo, "max_close_ts": hi - 1})
        except Exception:  # noqa: BLE001
            errors["live"] += 1
            continue
        for m in ms:
            if not m.get("close_time") or not (lo <= ts(m["close_time"]) < hi):
                continue
            mk[m["ticker"]] = {"series": s, **m}
    ev = defaultdict(list)
    for tk, m in mk.items():
        ev[m["event_ticker"]].append(m)
    out, cnt = [], Counter()
    for e, ms in sorted(ev.items()):
        s = ms[0]["series"]
        occs = {m.get("occurrence_datetime") for m in ms}
        why = None
        if not all((m.get("yes_sub_title") or "").startswith("Over") for m in ms):
            why = "not_all_over"
        elif len(occs) != 1 or None in occs or "" in occs:
            why = "no_single_occurrence"
        else:
            T = ts(ms[0]["occurrence_datetime"]) - offset_of(s)
            if not (d_lo <= T < d_hi):
                why = "decision_outside_window"
            else:
                live = [m for m in ms if m.get("open_time") and ts(m["open_time"]) <= T and ts(m["close_time"]) > T]
                if not live:
                    why = "no_market_open_at_decision"
        cnt[why or "regular"] += 1
        if why:
            continue
        T = ts(ms[0]["occurrence_datetime"]) - offset_of(s)
        live = [m for m in ms if m.get("open_time") and ts(m["open_time"]) <= T and ts(m["close_time"]) > T]
        out.append({"event": e, "series": s, "T": T, "date": time.strftime("%Y-%m-%d", time.gmtime(T)),
                    "markets": [{"ticker": m["ticker"], "strike": m.get("floor_strike"), "close": ts(m["close_time"]),
                                 "settle": ts(m["settlement_ts"]) if m.get("settlement_ts") else None,
                                 "result": m.get("result"), "sv": m.get("settlement_value_dollars")}
                                for m in sorted(live, key=lambda x: (float(x.get("floor_strike") or 0), x["ticker"]))]})
    wgz(WORK / "events.json.gz", out)
    print(json.dumps({"phase": "list", "markets": len(mk), "events": len(ev), **cnt, "route_errors": dict(errors),
                      "dates": len({x["date"] for x in out}), "markets_open_at_decision":
                      sum(len(x["markets"]) for x in out),
                      "series_with_events": len({x["series"] for x in out})}))
    return 0


# ---------- phase: candles (rule 2) ----------

def parse_candles(cs: list) -> list:
    return [[int(cd["end_period_ts"]), dollars(cd.get("yes_bid")), dollars(cd.get("yes_ask"))]
            for cd in (cs or []) if cd.get("end_period_ts")]


def keep_two(rows: list, T: int, f: int) -> dict:
    """Only the candles rule 2 can use: the last one ending at or before T and the last at or before f."""
    rows = sorted(rows)
    end = [r[0] for r in rows]
    i0 = bisect.bisect_right(end, T) - 1
    i1 = bisect.bisect_right(end, f) - 1
    return {"q0": rows[i0] if i0 >= 0 else None, "q1": rows[i1] if i1 >= 0 else None}


def one_market(series: str, ticker: str, a: int, b: int) -> list:
    """One market's candles: the live series route, then the historical route on failure."""
    tq = urllib.parse.quote(ticker, safe="")
    err = None
    for url in (f"{K}/series/{series}/markets/{tq}/candlesticks", f"{K}/historical/markets/{tq}/candlesticks"):
        try:
            rr = get_retry(url, tries=3, start_ts=a, end_ts=b, period_interval=1)
            return parse_candles(rr.get("candlesticks"))
        except Exception as x:  # noqa: BLE001
            err = x
    raise err  # type: ignore[misc]


def cmd_candles() -> int:
    rate()
    t0 = time.monotonic()
    evs = rgz(WORK / "events.json.gz")
    done, fail = load_parts("candles"), failures()
    fd = int(P["fill_delay_s"])
    before, after = int(P["candle_before_s"]), int(P["candle_after_s"])
    jobs = []   # (hour, T, series, ticker)
    for e in evs:
        for m in e["markets"]:
            if m["ticker"] not in done and fail.get(m["ticker"], 0) < 2:
                jobs.append((e["T"] // 3600 * 3600, e["T"], e["series"], m["ticker"]))
    groups = defaultdict(list)
    for j in jobs:
        groups[j[0]].append(j)
    minutes = (before + 3600 + after) // 60 + 1
    per = max(1, min(100, int(P["live_batch_max_ticker_minutes"]) // minutes))
    buf, stopped, n_batch, n_single = {}, False, 0, 0
    for h in sorted(groups):
        js = groups[h]
        for i in range(0, len(js), per):
            if time.monotonic() - t0 > T_LIMIT_S:
                stopped = True
                break
            chunk = js[i:i + per]
            a, b = h - before, h + 3600 + after
            try:
                r = get_retry(f"{K}/markets/candlesticks", tries=4, market_tickers=",".join(x[3] for x in chunk),
                              start_ts=a, end_ts=b, period_interval=1)
                got = {m["market_ticker"]: parse_candles(m.get("candlesticks")) for m in r.get("markets", [])}
                for (_, T, s, tk) in chunk:
                    if tk in got:
                        buf[tk] = keep_two(got[tk], T, T + fd)
                    else:
                        try:
                            buf[tk] = keep_two(one_market(s, tk, T - before, T + after), T, T + fd)
                            n_single += 1
                        except Exception:  # noqa: BLE001
                            fail[tk] = fail.get(tk, 0) + 1
                n_batch += 1
            except Exception:  # noqa: BLE001 - one market at a time, then the other route
                for (_, T, s, tk) in chunk:
                    try:
                        buf[tk] = keep_two(one_market(s, tk, T - before, T + after), T, T + fd)
                        n_single += 1
                    except Exception:  # noqa: BLE001
                        fail[tk] = fail.get(tk, 0) + 1
                save_failures(fail)
            if len(buf) >= 5000:
                save_part("candles", buf)
                buf = {}
        if stopped:
            break
    save_part("candles", buf)
    save_failures(fail)
    done = load_parts("candles")
    left = [m["ticker"] for e in evs for m in e["markets"] if m["ticker"] not in done and fail.get(m["ticker"], 0) < 2]
    print(json.dumps({"phase": "candles", "status": "complete" if not left else "incomplete", "done": len(done),
                      "left": len(left), "batches_this_run": n_batch, "single_this_run": n_single,
                      "no_candle_at_decision": sum(1 for v in done.values() if not v.get("q0")),
                      "failed_twice": sum(1 for v in fail.values() if v >= 2)}))
    return 0


# ---------- phase: sim (rules 3-12) ----------

def quote(row, t: int):
    """Rule 2: a stored candle ending at or before t and after t - quote_max_age_s: (bid, ask) or None."""
    if not row or row[0] > t or row[0] <= t - int(P["quote_max_age_s"]):
        return None
    return row[1], row[2]


def valid(x) -> bool:
    return x is not None and 0 < x < 1


def fee(q: float) -> float:
    """Kalshi's taker fee per order, rounded up to the cent (rule 9)."""
    return math.ceil(round(float(P["fee_rate"]) * int(P["contracts"]) * q * (1 - q) * 100, 9)) / 100.0


def payout_yes(m: dict) -> float | None:
    if m.get("result") == "yes":
        return 1.0
    if m.get("result") == "no":
        return 0.0
    try:
        v = float(m.get("sv"))
        return v if 0 <= v <= 1 else None
    except (TypeError, ValueError):
        return None


def cmd_sim() -> int:
    evs = rgz(WORK / "events.json.gz")
    cds, fail = load_parts("candles"), failures()
    left = [m["ticker"] for e in evs for m in e["markets"] if m["ticker"] not in cds and fail.get(m["ticker"], 0) < 2]
    if left:
        print(json.dumps({"phase": "sim", "refused": "candles incomplete", "left": len(left)}))
        return 3
    C = int(P["contracts"])
    wmax = float(P["max_quote_width"])
    lo_m, hi_m = float(P["line_mid_min"]), float(P["line_mid_max"])
    lo_n, hi_n = float(P["no_fill_min"]), float(P["no_fill_max"])
    cnt, ps, calib = Counter(), [], []
    open_until: list = []
    unresolved = 0
    ev_failed = 0
    for e in sorted(evs, key=lambda x: (x["T"], x["event"])):
        cnt["events"] += 1
        if any(m["ticker"] not in cds for m in e["markets"]):
            ev_failed += 1
            cnt["candles_failed"] += 1
            continue
        T = int(e["T"])
        f = T + int(P["fill_delay_s"])
        best = None
        for m in e["markets"]:                       # rule 4: the line nearest even at T
            q0 = quote(cds[m["ticker"]].get("q0"), T)
            if not q0 or not valid(q0[0]) or not valid(q0[1]) or q0[1] - q0[0] > wmax + EPS or q0[1] < q0[0]:
                continue
            mid = (q0[0] + q0[1]) / 2
            key = (abs(mid - 0.5), float(m.get("strike") or 0), m["ticker"])
            if best is None or key < best[0]:
                best = (key, m, q0, mid)
        if best is None:
            cnt["no_quoted_line_at_decision"] += 1
            continue
        _, m, (b0, a0), mid0 = best
        py = payout_yes(m)
        if not (lo_m - EPS <= mid0 <= hi_m + EPS):
            cnt["line_mid_out_of_band"] += 1
            continue
        if py is not None:
            calib.append({"mid": mid0, "pay": py, "series": e["series"]})
        na0 = 1 - b0                                  # NO ask at T
        if m["close"] <= f:
            cnt["closed_before_fill"] += 1
            continue
        q1 = quote(cds[m["ticker"]].get("q1"), f)
        if not q1 or not valid(q1[0]):
            cnt["no_bid_at_fill"] += 1
            continue
        na1 = 1 - q1[0]                               # rule 5: NO ask at f = 1 - YES bid at f
        if not (lo_n - EPS <= na1 <= hi_n + EPS) or na1 > na0 + float(P["max_fill_slip"]) + EPS:
            cnt["fill_moved"] += 1
            continue
        open_until = [u for u in open_until if u > T]
        if (len(open_until) + 1) * float(P["slot_usd"]) > float(P["bank_usd"]) + EPS:
            cnt["cap"] += 1
            continue
        open_until.append(m["settle"] or (m["close"] + int(P["settle_fallback_s"])))
        cnt["filled"] += 1
        if py is None:
            unresolved += 1
            continue
        pn = 1 - py
        qs_ = na1 + float(P["stress_add"])
        mid_f = (q1[0] + q1[1]) / 2 if valid(q1[1]) and q1[1] >= q1[0] else None
        ya1 = q1[1] if valid(q1[1]) else None
        ps.append({"event": e["event"], "series": e["series"], "date": e["date"], "T": T, "strike": m.get("strike"),
                   "ticker": m["ticker"], "q": na1, "fee": fee(na1), "cost": C * na1 + fee(na1), "pay": pn,
                   "pnl": C * (pn - na1) - fee(na1), "pnl_s": C * (pn - qs_) - fee(qs_),
                   "bid0": b0, "ask0": a0, "bid_f": q1[0], "ask_f": q1[1],
                   "pnl_mid": None if mid_f is None else C * (pn - (1 - mid_f)),
                   "over_at_ask": None if ya1 is None else C * (py - ya1) - fee(ya1)})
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
    best_rm = max([0.0, max((p["pnl"] for p in ps), default=0.0), max(by_date.values(), default=0.0),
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
                           "under_win_rate": round(sum(1 for x in v if x["pay"] == 1.0) / len(v), 5),
                           "mean_fill": round(st.mean(x["q"] for x in v), 5),
                           "mid_cents_per_contract": round(st.mean(mids) / C * 100, 3) if mids else None}
        return res

    def sport(s):
        if s in ("KXNBATOTAL",):
            return "NBA"
        if s in ("KXNCAAMBTOTAL", "KXNCAAWBTOTAL"):
            return "college basketball"
        if s in ("KXNFLTOTAL", "KXNCAAFTOTAL"):
            return "football"
        if s == "KXNHLTOTAL":
            return "NHL"
        return "other basketball" if s in P["series_4h"] else "soccer"

    allx = [1 - x["pay"] - (1 - x["mid"]) for x in calib]     # under rate minus under midpoint
    m_all, t_all = c.mean_t(allx)
    cal_s = defaultdict(list)
    for x in calib:
        cal_s[sport(x["series"])].append(1 - x["pay"] - (1 - x["mid"]))
    calib_by_sport = {k: {"n": len(v), "under_minus_mid_cents": round(st.mean(v) * 100, 3),
                          "t": round(c.mean_t(v)[1], 3) if len(v) > 2 and c.mean_t(v)[1] is not None else None}
                      for k, v in sorted(cal_s.items())}
    filled_n = n + unresolved
    metrics = {
        "units": len(days), "t": round(t_date, 4) if t_date is not None else 0.0,
        "pct_month": round(pct(tot), 4), "stress_pct_month": round(pct(tot_s), 4),
        "pct_month_without_best": round(pct(tot - best_rm), 4),
        "candle_fail_share": round(ev_failed / len(evs), 5) if evs else 1.0,
        "unresolved_share": round(unresolved / filled_n, 5) if filled_n else 0.0,
        "usd_month": round(tot / months, 2), "bank_usd": bank,
        "positions": n, "t_by_position": round(t_pos, 4) if t_pos is not None else None,
        "t_position_clustered_by_date": round(t_cl, 4) if t_cl is not None else None,
        "under_win_rate": round(wins / n, 5) if n else None,
        "mean_fill": round(st.mean(p["q"] for p in ps), 5) if n else None,
        "win_minus_fill_cents": round((wins / n - st.mean(p["q"] for p in ps)) * 100, 3) if n else None,
        "under_minus_mid_cents_all_quoted": round(m_all * 100, 3) if m_all is not None else None,
        "under_minus_mid_t_all_quoted": round(t_all, 3) if t_all is not None else None,
        "fee_cents_per_contract": round(st.mean(p["fee"] for p in ps) / C * 100, 3) if n else None,
        "per_dollar": round(tot / sum(p["cost"] for p in ps), 5) if n else None,
        "pnl_usd": round(tot, 2), "pnl_stress_usd": round(tot_s, 2), "months": round(months, 4),
        "positions_per_day": round(n / float(P["window_days"]), 3), "best_removed_usd": round(best_rm, 2),
        "largest_cost_usd": round(max((p["cost"] for p in ps), default=0.0), 2),
        "mean_cost_usd": round(st.mean(p["cost"] for p in ps), 2) if n else None,
    }
    out = {"metrics": metrics,
           "counts": dict(cnt),
           "information": {
               "at_fill_midpoint_no_fee": cents([p["pnl_mid"] for p in ps if p["pnl_mid"] is not None]),
               "over_at_ask_same_positions": cents([p["over_at_ask"] for p in ps if p["over_at_ask"] is not None]),
               "under_calibration_by_sport": calib_by_sport,
               "by_sport": grp(lambda p: sport(p["series"])),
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
