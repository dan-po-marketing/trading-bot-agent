"""Screen 49 (2026-12-20): the NO of a decided favourite in Kalshi's daily high-temperature markets.
Rules: PROTOCOL.md (rules 1-12); numbers: params.json. Adapted from screen 34's screen.py (2026-12-06-kalshi-temp-late).

    --run screens 2026-12-20-kalshi-temp-decided/screen.py list      # settled markets of the 24 series, two routes
    --run screens 2026-12-20-kalshi-temp-decided/screen.py candles   # 1-minute candles before each decision (resumable)
    --run screens 2026-12-20-kalshi-temp-decided/screen.py sim       # favourites, fills, bank, P&L -> results.json

`candles` stops itself after T_LIMIT_S and exits 0, printing "incomplete"; rerun it until it prints "complete".
`sim` exits 3 while the download is incomplete. Downloads go to work/ compressed, written atomically."""
from __future__ import annotations

import bisect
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

HERE = c.ROOT / "screens" / "2026-12-20-kalshi-temp-decided"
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


def ev_date(event_ticker: str) -> str | None:
    """Rule 1: the measured date, from the event ticker (KXHIGHAUS-26DEC04 -> 2026-12-04)."""
    m = re.match(r"^[A-Z]+-(\d\d)([A-Z]{3})(\d\d)$", event_ticker or "")
    if not m or m.group(2) not in MON:
        return None
    return f"20{m.group(1)}-{MON[m.group(2)]:02d}-{m.group(3)}"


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
    hlo, hhi = ts(P["hist_close_from"]), ts(P["hist_close_to"])
    llo, lhi = ts(P["live_close_from"]), ts(P["live_close_to"])
    for s in P["series"]:
        for m in pages(f"{K}/historical/markets", {"series_ticker": s, "limit": 1000}):
            if m.get("close_time") and hlo <= ts(m["close_time"]) < hhi:
                rows.append({"series": s, "route": "hist", **m})
        for m in pages(f"{K}/markets", {"series_ticker": s, "status": "settled", "limit": 1000,
                                        "min_close_ts": llo, "max_close_ts": lhi - 1}):
            if m.get("close_time") and llo <= ts(m["close_time"]) < lhi:
                rows.append({"series": s, "route": "live", **m})
    ev = defaultdict(dict)
    for m in rows:
        ev[m["event_ticker"]][m["ticker"]] = m          # one row a ticker, whichever route listed it last
    out, cnt = [], Counter()
    for e, mm in sorted(ev.items()):
        ms = list(mm.values())
        closes = Counter(ts(m["close_time"]) for m in ms)
        close = closes.most_common(1)[0][0]
        routes = {m["route"] for m in ms}
        regular = len(closes) == 1 and close % 3600 == 0 and ev_date(e) is not None and len(routes) == 1
        cnt["regular" if regular else "irregular"] += 1
        T = close - int(P["decide_before_close_s"])
        out.append({"event": e, "series": ms[0]["series"], "date": ev_date(e), "close": close, "T": T,
                    "route": sorted(routes)[0], "regular": regular, "n_markets": len(ms),
                    "markets": {m["ticker"]: {"label": m.get("yes_sub_title"), "strike_type": m.get("strike_type"),
                                              "floor": m.get("floor_strike"), "cap": m.get("cap_strike"),
                                              "close": ts(m["close_time"]),
                                              "settle": ts(m["settlement_ts"]) if m.get("settlement_ts") else None,
                                              "result": m.get("result"), "sv": m.get("settlement_value_dollars"),
                                              "pls": m.get("price_level_structure")}
                                for m in ms}})
    wgz(WORK / "events.json.gz", out)
    print(json.dumps({"phase": "list", "markets": len(rows), "events": len(out), **cnt,
                      "dates": len({x["date"] for x in out}),
                      "by_route": dict(Counter(x["route"] for x in out)),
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


MAX_TICKER_MINUTES = 10000   # the batch candle route's cap a request (screen 34's PROTOCOL.md, Data)


def all_candles() -> dict:
    """Historical events from `candles`; live events only from `candles_live` (the batch route, fix 2026-12-20)."""
    evs = {e["event"]: e for e in rgz(WORK / "events.json.gz")}
    out = {k: v for k, v in load_parts("candles").items() if evs.get(k, {}).get("route") == "hist"}
    out.update({k: v for k, v in load_parts("candles_live").items() if evs.get(k, {}).get("route") == "live"})
    return out


def chunks(es: list) -> list:
    """Batches of at most events_per_request events whose ticker-minutes fit MAX_TICKER_MINUTES."""
    minutes = (int(P["candle_before_s"]) + int(P["candle_after_s"])) // 60 + 1
    out, cur = [], []
    for e in es:
        if cur and (len(cur) >= int(P["events_per_request"])
                    or (sum(len(x["markets"]) for x in cur) + len(e["markets"])) * minutes > MAX_TICKER_MINUTES):
            out.append(cur)
            cur = []
        cur.append(e)
    if cur:
        out.append(cur)
    return out


def cmd_candles() -> int:
    rate()
    t0 = time.monotonic()
    evs = [e for e in rgz(WORK / "events.json.gz") if e["regular"]]
    done, fail = all_candles(), failures("candles")
    todo = [e for e in evs if e["event"] not in done and fail.get(e["event"], 0) < 2]
    buf, stopped, hist, fallback = {}, False, 0, 0

    def window(e):
        return e["T"] - int(P["candle_before_s"]), e["T"] + int(P["candle_after_s"])

    # live route: batches of events sharing one decision time
    groups = defaultdict(list)
    for e in todo:
        if e["route"] == "live":
            groups[e["T"]].append(e)
    for T in sorted(groups):
        for chunk in chunks(groups[T]):
            if time.monotonic() - t0 > T_LIMIT_S:
                stopped = True
                break
            a, b = window(chunk[0])
            tks = sorted(tk for e in chunk for tk in e["markets"])
            try:
                r = get_retry(f"{K}/markets/candlesticks", tries=4, market_tickers=",".join(tks), start_ts=a,
                              end_ts=b, period_interval=1)
                got = {m["market_ticker"]: parse_candles(m.get("candlesticks")) for m in r.get("markets", [])}
                for e in chunk:
                    buf[e["event"]] = {tk: got.get(tk, []) for tk in e["markets"]}
            except Exception:  # noqa: BLE001 - past the live route's cutoff: the historical route
                for e in chunk:
                    try:
                        buf[e["event"]] = hist_event(e, *window(e))
                        fallback += 1
                    except Exception:  # noqa: BLE001
                        fail[e["event"]] = fail.get(e["event"], 0) + 1
                save_failures("candles", fail)
            if len(buf) >= 100:
                save_part("candles_live", buf)
                buf = {}
        if stopped:
            break
    save_part("candles_live", buf)
    buf = {}
    # historical route: one request a market
    if not stopped:
        for e in sorted((e for e in todo if e["route"] == "hist"), key=lambda x: (x["T"], x["event"])):
            if time.monotonic() - t0 > T_LIMIT_S:
                stopped = True
                break
            try:
                buf[e["event"]] = hist_event(e, *window(e))
                hist += 1
            except Exception:  # noqa: BLE001
                fail[e["event"]] = fail.get(e["event"], 0) + 1
                save_failures("candles", fail)
            if len(buf) >= 100:
                save_part("candles", buf)
                buf = {}
    save_part("candles", buf)
    done = all_candles()
    left = [e for e in evs if e["event"] not in done and fail.get(e["event"], 0) < 2]
    route = {e["event"]: e["route"] for e in evs}
    cover = Counter()
    for k, v in done.items():   # coverage only: how many events came back with no candle rows at all
        cover[f"{route.get(k)}_{'empty' if not any(v.values()) else 'with_rows'}"] += 1
    print(json.dumps({"phase": "candles", "status": "complete" if not left else "incomplete", "done": len(done),
                      "left": len(left), "historical_route_events_this_run": hist,
                      "live_events_by_fallback_this_run": fallback, "coverage": dict(cover),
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
    cds, fail = all_candles(), failures("candles")
    regular = [e for e in evs if e["regular"]]
    left = [e for e in regular if e["event"] not in cds and fail.get(e["event"], 0) < 2]
    if left:
        print(json.dumps({"phase": "sim", "refused": "candles incomplete", "left": len(left)}))
        return 3
    C = int(P["contracts"])
    cnt, ps, calib = Counter(), [], []
    open_until = []
    unresolved = 0
    for e in sorted(evs, key=lambda x: (x["T"], x["event"])):
        cnt["events"] += 1
        if not e["regular"]:
            cnt["close_irregular"] += 1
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
        if py is not None:
            calib.append({"bid": b0, "pay": py})
        if not (float(P["fav_bid_min"]) - EPS <= b0 <= float(P["fav_bid_max"]) + EPS):
            cnt["fav_bid_out_of_band"] += 1
            continue
        if m["close"] <= f:
            cnt["closed_before_fill"] += 1
            continue
        q1 = qs[tk].at(f)
        if not q1 or not valid(q1[0]):
            cnt["no_bid_at_fill"] += 1
            continue
        qn = round(1.0 - q1[0], 6)
        if not (float(P["no_ask_min"]) - EPS <= qn <= float(P["no_ask_max"]) + EPS):
            cnt["no_ask_out_of_band_at_fill"] += 1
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
        ps.append({"event": e["event"], "series": e["series"], "date": e["date"], "route": e["route"], "ticker": tk,
                   "label": m.get("label"), "T": T, "q": qn, "fee": fee(qn), "cost": C * qn + fee(qn),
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
    _, t_date = c.mean_t([by_date[d] for d in days])
    _, t_pos = c.mean_t([p["pnl"] for p in ps])
    _, t_cl = c.clustered_t([p["pnl"] for p in ps], [p["date"] for p in ps]) if n >= 2 else (None, None)
    best = max([0.0, max((p["pnl"] for p in ps), default=0.0), max(by_date.values(), default=0.0),
                max(by_series.values(), default=0.0)])
    regular_n = len(regular)
    wins = sum(1 for p in ps if p["pay_no"] == 1.0)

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
                           "no_win_rate": round(sum(1 for x in v if x["pay_no"] == 1.0) / len(v), 5),
                           "mean_no_fill": round(st.mean(x["q"] for x in v), 5),
                           "mid_cents_per_contract": round(st.mean(mids) / C * 100, 3) if mids else None}
        return res

    def band(q):
        return "<=1c" if q < 0.0105 else ("1-2c" if q < 0.0205 else ("2-4c" if q < 0.0405 else "4-10c"))

    cal_bins = defaultdict(list)
    for x in calib:
        cal_bins["%.2f" % (math.floor(x["bid"] * 100 + EPS) / 100) if x["bid"] >= 0.9 else "<0.90"].append(x)
    calibration = {k: {"n": len(v), "mean_bid": round(st.mean(x["bid"] for x in v), 4),
                       "loss_rate": round(1 - st.mean(x["pay"] for x in v), 5)} for k, v in sorted(cal_bins.items())}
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
    }
    out = {"metrics": metrics,
           "counts": dict(cnt),
           "information": {
               "at_fill_midpoint_no_fee": cents([p["pnl_mid"] for p in ps if p["pnl_mid"] is not None]),
               "favourite_loss_rate_at_decision_by_bid": calibration,
               "by_no_ask_band": grp(lambda p: band(p["q"])),
               "by_route": grp(lambda p: p["route"]),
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
