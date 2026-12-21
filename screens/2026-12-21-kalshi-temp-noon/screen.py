"""Screen 52 (2026-12-21): the NO of the afternoon favourite in Kalshi's daily high-temperature markets.
Rules: PROTOCOL.md (rules 1-12); numbers: params.json. Adapted from screen 49's screen.py (2026-12-20-kalshi-temp-decided):
historical route only, a decision time on the local clock, a new signal band and a fill check.

    --run screens 2026-12-21-kalshi-temp-noon/screen.py list      # settled markets of the 20 series, historical route
    --run screens 2026-12-21-kalshi-temp-noon/screen.py candles   # 1-minute candles before each decision (resumable)
    --run screens 2026-12-21-kalshi-temp-noon/screen.py sim       # favourites, fills, bank, P&L -> results.json

`candles` stops itself after T_LIMIT_S and exits 0, printing "incomplete"; rerun it until it prints "complete".
`sim` exits 3 while the download is incomplete. Downloads go to work/ compressed, written atomically."""
from __future__ import annotations

import bisect
import calendar
import datetime as dt
import gzip
import json
import math
import re
import statistics as st
import sys
import time
import urllib.error
import urllib.parse
from collections import Counter, defaultdict

from lab import common as c

HERE = c.ROOT / "screens" / "2026-12-21-kalshi-temp-noon"
WORK = HERE / "work"
K = "https://api.elections.kalshi.com/trade-api/v2"
KHOST = "api.elections.kalshi.com"
P = json.loads((HERE / "params.json").read_text())
T_LIMIT_S = 17 * 60          # each download run stops itself inside tick.py's 20-minute limit
MON = {m: i + 1 for i, m in enumerate("JAN FEB MAR APR MAY JUN JUL AUG SEP OCT NOV DEC".split())}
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
    """A candle side's close in dollars (rule 2). `close_dollars` is dollars. `close`: an integer or integer-like
    string is cents; a decimal is dollars when at most 1, else cents."""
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


def ev_date(event_ticker: str) -> str | None:
    """Rule 1: the measured date, from the event ticker (KXHIGHAUS-26JAN04 -> 2026-01-04)."""
    m = re.match(r"^[A-Z]+-(\d\d)([A-Z]{3})(\d\d)$", event_ticker or "")
    if not m or m.group(2) not in MON:
        return None
    try:
        return dt.date(2000 + int(m.group(1)), MON[m.group(2)], int(m.group(3))).isoformat()
    except ValueError:
        return None


def nth_sunday(y: int, month: int, n: int) -> dt.date:
    d = dt.date(y, month, 1)
    first = 1 + (6 - d.weekday()) % 7
    return dt.date(y, month, first + 7 * (n - 1))


def us_dst(d: dt.date) -> bool:
    """US daylight time at 14:00 local on date d: from the second Sunday of March to the day before the first
    Sunday of November."""
    return nth_sunday(d.year, 3, 2) <= d < nth_sunday(d.year, 11, 1)


def decision_ts(series: str, date: str) -> int:
    """Rule 3: decide_local_hour:00 local clock time on the measured date, as a UTC timestamp."""
    std, observes = P["series"][series]
    d = dt.date.fromisoformat(date)
    off = int(std) + (1 if observes and us_dst(d) else 0)
    local = calendar.timegm((d.year, d.month, d.day, int(P["decide_local_hour"]), 0, 0))
    return local - off * 3600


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


def failures(sub: str) -> dict:
    p = WORK / sub / "failed.json"
    return json.loads(p.read_text()) if p.exists() else {}


def save_failures(sub: str, f: dict) -> None:
    (WORK / sub).mkdir(parents=True, exist_ok=True)
    (WORK / sub / "failed.json").write_text(json.dumps(f, indent=0))


# ---------- phase: list (rule 1) ----------

KEEP = ("ticker", "event_ticker", "yes_sub_title", "strike_type", "floor_strike", "cap_strike", "close_time",
        "settlement_ts", "result", "settlement_value_dollars", "status", "price_level_structure")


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
    rows = []
    for s in P["series"]:
        for m in pages(f"{K}/historical/markets", {"series_ticker": s, "limit": 1000}):
            d = ev_date(m.get("event_ticker"))
            if d and P["date_from"] <= d <= P["date_to"]:
                rows.append({"series": s, **m})
    ev = defaultdict(dict)
    for m in rows:
        ev[m["event_ticker"]][m["ticker"]] = m
    out, cnt = [], Counter()
    for e, mm in sorted(ev.items()):
        ms = list(mm.values())
        s = ms[0]["series"]
        d = ev_date(e)
        closes = Counter(ts(m["close_time"]) for m in ms if m.get("close_time"))
        close = closes.most_common(1)[0][0] if closes else None
        T = decision_ts(s, d)
        regular = (len(closes) == 1 and len(ms) == sum(closes.values()) and close is not None
                   and T <= close - int(P["min_before_close_s"]))
        cnt["regular" if regular else "irregular"] += 1
        out.append({"event": e, "series": s, "date": d, "close": close, "T": T, "regular": regular,
                    "n_markets": len(ms),
                    "markets": {m["ticker"]: {"label": m.get("yes_sub_title"), "strike_type": m.get("strike_type"),
                                              "floor": m.get("floor_strike"), "cap": m.get("cap_strike"),
                                              "close": ts(m["close_time"]) if m.get("close_time") else None,
                                              "settle": ts(m["settlement_ts"]) if m.get("settlement_ts") else None,
                                              "result": m.get("result"), "sv": m.get("settlement_value_dollars"),
                                              "pls": m.get("price_level_structure")}
                                for m in ms}})
    wgz(WORK / "events.json.gz", out)
    print(json.dumps({"phase": "list", "markets": len(rows), "events": len(out), **cnt,
                      "dates": len({x["date"] for x in out}),
                      "by_series": dict(Counter(x["series"] for x in out))}))
    return 0


# ---------- phase: candles (rule 2) ----------

def parse_candles(cs: list) -> list:
    return [[int(cd["end_period_ts"]), dollars(cd.get("yes_bid")), dollars(cd.get("yes_ask"))]
            for cd in (cs or []) if cd.get("end_period_ts")]


def hist_event(e: dict, a: int, b: int) -> dict:
    got = {}
    for tk in sorted(e["markets"]):
        rr = get_retry(f"{K}/historical/markets/{urllib.parse.quote(tk, safe='')}/candlesticks",
                       tries=3, start_ts=a, end_ts=b, period_interval=1)
        got[tk] = parse_candles(rr.get("candlesticks"))
    return got


def cmd_candles() -> int:
    rate()
    t0 = time.monotonic()
    evs = [e for e in rgz(WORK / "events.json.gz") if e["regular"]]
    done, fail = load_parts("candles"), failures("candles")
    todo = [e for e in evs if e["event"] not in done and fail.get(e["event"], 0) < 2]
    buf, stopped, n = {}, False, 0
    for e in sorted(todo, key=lambda x: (x["T"], x["event"])):
        if time.monotonic() - t0 > T_LIMIT_S:
            stopped = True
            break
        try:
            buf[e["event"]] = hist_event(e, e["T"] - int(P["candle_before_s"]), e["T"] + int(P["candle_after_s"]))
            n += 1
        except Exception:  # noqa: BLE001
            fail[e["event"]] = fail.get(e["event"], 0) + 1
            save_failures("candles", fail)
        if len(buf) >= 100:
            save_part("candles", buf)
            buf = {}
    save_part("candles", buf)
    done = load_parts("candles")
    left = [e for e in evs if e["event"] not in done and fail.get(e["event"], 0) < 2]
    cover = Counter("empty" if not any(v.values()) else "with_rows" for v in done.values())
    print(json.dumps({"phase": "candles", "status": "complete" if not left else "incomplete", "done": len(done),
                      "left": len(left), "events_this_run": n, "stopped_on_time": stopped,
                      "coverage": dict(cover), "failed_twice": sum(1 for v in fail.values() if v >= 2)}))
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


def favourite(e: dict, qs: dict, t: int):
    """Rule 4: the market with the highest valid yes bid at t (ties: higher valid ask, then ticker)."""
    best = None
    for tk in sorted(e["markets"]):
        q = qs[tk].at(t)
        if not q or not valid(q[0]):
            continue
        key = (q[0], q[1] if valid(q[1]) else 0.0)
        if best is None or key > best[0]:
            best = (key, tk, q)
    return None if best is None else (best[1], best[2])


def cmd_sim() -> int:
    evs = rgz(WORK / "events.json.gz")
    cds, fail = load_parts("candles"), failures("candles")
    regular = [e for e in evs if e["regular"]]
    left = [e for e in regular if e["event"] not in cds and fail.get(e["event"], 0) < 2]
    if left:
        print(json.dumps({"phase": "sim", "refused": "candles incomplete", "left": len(left)}))
        return 3
    C = int(P["contracts"])
    cnt, ps, calib, mirror = Counter(), [], [], []
    open_until = []
    unresolved = 0
    for e in sorted(evs, key=lambda x: (x["T"], x["event"])):
        cnt["events"] += 1
        if not e["regular"]:
            cnt["irregular"] += 1
            continue
        cd = cds.get(e["event"])
        if cd is None:
            cnt["candles_failed"] += 1
            continue
        T = int(e["T"])
        f = T + int(P["fill_delay_s"])
        qs = {tk: Quotes(cd.get(tk) or []) for tk in e["markets"]}
        fav = favourite(e, qs, T)
        if fav is None:
            cnt["no_bid_at_decision"] += 1
            continue
        tk, (b0, a0) = fav
        m = e["markets"][tk]
        py = payout_yes(m)
        in_band = float(P["fav_bid_min"]) - EPS <= b0 <= float(P["fav_bid_max"]) + EPS
        two_sided = valid(a0) and a0 - b0 <= float(P["fav_width_max"]) + EPS
        if py is not None and in_band and two_sided:
            calib.append({"date": e["date"], "bid": b0, "mid": (a0 + b0) / 2, "pay": py})
        if not in_band:
            cnt["fav_bid_out_of_band"] += 1
            continue
        if not two_sided:
            cnt["fav_quote_not_two_sided_or_wide"] += 1
            continue
        if m["close"] is None or m["close"] <= f:
            cnt["closed_before_fill"] += 1
            continue
        q0 = round(1.0 - b0, 6)
        q1 = qs[tk].at(f)
        if not q1 or not valid(q1[0]):
            cnt["no_bid_at_fill"] += 1
            continue
        qn = round(1.0 - q1[0], 6)
        if not (float(P["no_ask_min"]) - EPS <= qn <= float(P["no_ask_max"]) + EPS):
            cnt["no_ask_out_of_band_at_fill"] += 1
            continue
        if qn > q0 + float(P["worse_max"]) + EPS:
            cnt["moved_against_at_fill"] += 1
            continue
        open_until = [u for u in open_until if u > T]
        if len(open_until) * float(P["slot_usd"]) >= float(P["bank_usd"]) - EPS:
            cnt["cap"] += 1
            continue
        settle = m["settle"] or (m["close"] + int(P["settle_fallback_s"]))
        open_until.append(settle)
        cnt["filled"] += 1
        if py is None:
            unresolved += 1
            continue
        pn = 1.0 - py
        qs_ = qn + float(P["stress_add"])
        mid_f = (q1[0] + q1[1]) / 2 if valid(q1[1]) else None
        if valid(q1[1]):   # information: the favourite's YES at its ask at the fill minute, same events
            mirror.append(C * (py - q1[1]) - math.ceil(round(float(P["fee_rate"]) * C * q1[1] * (1 - q1[1]) * 100,
                                                               9)) / 100.0)
        ps.append({"event": e["event"], "series": e["series"], "date": e["date"], "ticker": tk,
                   "label": m.get("label"), "T": T, "q": qn, "q0": q0, "fee": fee(qn), "cost": C * qn + fee(qn),
                   "pay_no": pn, "pnl": C * (pn - qn) - fee(qn), "pnl_s": C * (pn - qs_) - fee(qs_),
                   "bid0": b0, "ask0": a0, "bid_f": q1[0], "ask_f": q1[1], "pls": m.get("pls"),
                   "pnl_mid": None if mid_f is None else C * (pn - (1.0 - mid_f))})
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
    _, t_date = c.mean_t([by_date[d] for d in days]) if len(days) >= 2 else (None, None)
    _, t_pos = c.mean_t([p["pnl"] for p in ps]) if n >= 2 else (None, None)
    _, t_cl = c.clustered_t([p["pnl"] for p in ps], [p["date"] for p in ps]) if n >= 2 else (None, None)
    best = max([0.0, max((p["pnl"] for p in ps), default=0.0), max(by_date.values(), default=0.0),
                max(by_series.values(), default=0.0)])
    regular_n = len(regular)
    wins = sum(p["pay_no"] for p in ps)

    def cents(xs):
        if len(xs) < 2:
            return {"n": len(xs)}
        mm, tt = c.mean_t(xs)
        return {"n": len(xs), "cents_per_contract": round(mm / C * 100, 3) if mm is not None else None,
                "t": round(tt, 3) if tt is not None else None}

    def grp(key):
        d = defaultdict(list)
        for p in ps:
            d[key(p)].append(p)
        res = {}
        for k, v in sorted(d.items()):
            tt = c.mean_t([x["pnl"] for x in v])[1] if len(v) >= 2 else None
            mids = [x["pnl_mid"] for x in v if x["pnl_mid"] is not None]
            res[str(k)] = {"n": len(v), "usd": round(sum(x["pnl"] for x in v), 2),
                           "per_dollar": round(sum(x["pnl"] for x in v) / sum(x["cost"] for x in v), 5),
                           "t": round(tt, 3) if tt is not None else None,
                           "no_win_rate": round(sum(x["pay_no"] for x in v) / len(v), 5),
                           "mean_no_fill": round(st.mean(x["q"] for x in v), 5),
                           "mid_cents_per_contract": round(st.mean(mids) / C * 100, 3) if mids else None}
        return res

    def band(q):
        return "04-10c" if q < 0.1005 else ("10-20c" if q < 0.2005 else "20-30c")

    # the mechanism's number: favourite's win rate minus its decision midpoint, all qualifying events, t by date
    cal_date = defaultdict(list)
    for x in calib:
        cal_date[x["date"]].append(x["pay"] - x["mid"])
    cal_days = [st.mean(v) for v in cal_date.values()]
    cal_m, cal_t = c.mean_t(cal_days) if len(cal_days) >= 2 else (None, None)
    cal_bins = defaultdict(list)
    for x in calib:
        cal_bins["%.2f-%.2f" % (math.floor(x["mid"] * 20) / 20, math.floor(x["mid"] * 20) / 20 + 0.05)].append(x)
    calibration = {k: {"n": len(v), "mean_mid": round(st.mean(x["mid"] for x in v), 4),
                       "win_rate": round(st.mean(x["pay"] for x in v), 5)} for k, v in sorted(cal_bins.items())}
    filled_n = n + unresolved
    metrics = {
        "units": len(days), "t": round(t_date, 4) if t_date is not None else 0.0,
        "pct_month": round(pct(tot), 4), "stress_pct_month": round(pct(tot_s), 4),
        "pct_month_without_best": round(pct(tot - best), 4),
        "candle_fail_share": round(sum(1 for e in regular if e["event"] not in cds) / regular_n, 5) if regular_n else 1.0,
        "unresolved_share": round(unresolved / filled_n, 5) if filled_n else 0.0,
        "usd_month": round(tot / months, 2), "bank_usd": bank,
        "positions": n, "t_by_position": round(t_pos, 4) if t_pos is not None else None,
        "t_position_clustered_by_date": round(t_cl, 4) if t_cl is not None else None,
        "no_win_rate": round(wins / n, 5) if n else None,
        "mean_no_fill": round(st.mean(p["q"] for p in ps), 5) if n else None,
        "win_minus_fill_cents": round((wins / n - st.mean(p["q"] for p in ps)) * 100, 3) if n else None,
        "fee_cents_per_contract": round(st.mean(p["fee"] for p in ps) / C * 100, 3) if n else None,
        "per_dollar": round(tot / sum(p["cost"] for p in ps), 5) if n else None,
        "pnl_usd": round(tot, 2), "pnl_stress_usd": round(tot_s, 2), "months": round(months, 4),
        "positions_per_day": round(n / float(P["window_days"]), 3), "best_removed_usd": round(best, 2),
        "largest_cost_usd": round(max((p["cost"] for p in ps), default=0.0), 2),
        "mean_cost_usd": round(st.mean(p["cost"] for p in ps), 2) if n else None,
        "fav_win_minus_mid_cents": round(cal_m * 100, 3) if cal_m is not None else None,
        "fav_win_minus_mid_t_by_date": round(cal_t, 3) if cal_t is not None else None,
        "fav_events": len(calib),
    }
    out = {"metrics": metrics,
           "counts": dict(cnt),
           "information": {
               "at_fill_midpoint_no_fee": cents([p["pnl_mid"] for p in ps if p["pnl_mid"] is not None]),
               "favourite_yes_at_fill_ask_same_events": cents(mirror),
               "favourite_win_rate_by_decision_mid": calibration,
               "by_no_ask_band": grp(lambda p: band(p["q"])),
               "by_year": grp(lambda p: p["date"][:4]),
               "by_series": grp(lambda p: p["series"]),
               "by_month": grp(lambda p: p["date"][:7]),
               "by_price_level_structure": grp(lambda p: p["pls"]),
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
