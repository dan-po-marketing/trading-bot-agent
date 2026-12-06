"""Screen 35 (2026-12-06): NO on mid-priced words in Kalshi's Mentions markets, in the first hours after listing.
Rules: PROTOCOL.md (numbered rules 1-12); numbers: params.json.

    --run screens 2026-12-06-kalshi-mentions-no/screen.py data   # listings, then hourly candles; exit 3 until done
    --run screens 2026-12-06-kalshi-mentions-no/screen.py sim    # quotes, decisions, fills, P&L -> results.json

Downloads go to work/ (compressed, written atomically: one file per series, one per event), so a cut run resumes
where it stopped. `data` prints counts only; only `sim` reads quotes against results."""
from __future__ import annotations

import bisect
import gzip
import hashlib
import json
import math
import re
import statistics as st
import sys
import time
import urllib.error
import urllib.parse
from collections import Counter, defaultdict
from concurrent.futures import ThreadPoolExecutor
from datetime import datetime, timezone

from lab import common as c

HERE = c.ROOT / "screens" / "2026-12-06-kalshi-mentions-no"
WORK = HERE / "work"
K = "https://api.elections.kalshi.com/trade-api/v2"
HOST = "api.elections.kalshi.com"
H, D = 3600, 86400
P = json.loads((HERE / "params.json").read_text())
C = int(P["contracts"])
BANK = float(P["bank_usd"])
LO, HI = (float(x) for x in P["yes_bid_band"])
MAXSPREAD = float(P["max_spread"])
FILL = int(P["fill_delay_s"])
TOL = float(P["fill_tolerance"])
NDEC = int(P["decision_hours"])
FIRST = int(P["first_decision_after_open_s"])
EXCL = [w.lower() for w in P["exclude_title_words"]]
T_LIMIT_S = 8 * 60      # each run stops itself well inside tick.py's 20-minute limit and a 10-minute shell call
KEEP = ("ticker", "event_ticker", "market_type", "open_time", "close_time", "result",
        "settlement_value_dollars", "settlement_value", "settlement_ts", "status")


def ts(s) -> int:
    return int(c.parse(s).timestamp())


CL0, CL1 = ts(P["close_from"]), ts(P["close_to"])
OP0, OP1 = ts(P["open_from"]), ts(P["open_to"])
MONTHS = (ts(P["months_to"]) - ts(P["months_from"])) / D / float(P["month_days"])


# ---------- helpers ----------

def wgz(path, obj) -> None:
    path.parent.mkdir(parents=True, exist_ok=True)
    tmp = path.with_suffix(path.suffix + ".tmp")
    tmp.write_bytes(gzip.compress(json.dumps(obj, separators=(",", ":")).encode()))
    tmp.replace(path)


def rgz(path):
    return json.loads(gzip.decompress(path.read_bytes()))


def rate() -> None:
    # Kalshi basic tier: 20 reads a second published (docs.kalshi.com, rate limits); its listing and candle routes
    # drew HTTP 429 above about 4 a second (LEARNINGS, 2026-11-30), so params.json rate_per_s.
    c.set_rate(HOST, float(P["rate_per_s"]))


def get_retry(url: str, **q):
    for k in range(6):
        try:
            return c.get(url, **q)
        except Exception:  # noqa: BLE001 - retried in place; a final failure is reported, never cached
            if k == 5:
                raise
            time.sleep(5 * (k + 1))


class NotFound(Exception):
    """The route refused the request (HTTP 404 or 400): try another route."""


def get_route(url: str, **q):
    for k in range(6):
        try:
            return c.get(url, **q)
        except urllib.error.HTTPError as e:
            if e.code in (400, 404):
                raise NotFound(url) from e
            if k == 5:
                raise
        except Exception:  # noqa: BLE001 - transient after the lab's own retries: retried in place
            if k == 5:
                raise
        time.sleep(5 * (k + 1))


def safe(k: str) -> str:
    return re.sub(r"[^A-Za-z0-9._-]", "_", k)


def price(d: dict | None) -> float | None:
    """A candle side's close in dollars; historical candles carry `close` strings, live ones `close_dollars`."""
    if not d:
        return None
    s = d.get("close_dollars")
    if s in (None, ""):
        s = d.get("close")
    if s in (None, ""):
        return None
    s = str(s)
    return float(s) if "." in s else float(s) / 100.0


def hour_ceil(t: int) -> int:
    return -(-t // H) * H


def check_series_file() -> None:
    """The universe's series list is the probe's file of 2026-12-06, pinned by params.json `series_file_sha256`."""
    got = hashlib.sha256((WORK / "series.json.gz").read_bytes()).hexdigest()
    if got != P["series_file_sha256"]:
        print("work/series.json.gz differs from the pinned file:", got)
        sys.exit(2)


def group(title: str) -> str:
    """Information only: the probe's grouping by series title."""
    t = (title or "").lower()
    for g, keys in (("earnings", ("earnings", "call")), ("press", ("press", "briefing", "leavitt", "secretary")),
                    ("fed", ("powell", "fed", "fomc")),
                    ("politicians", ("say", "mention", "speech", "rally", "debate", "interview"))):
        if any(k in t for k in keys):
            return g
    return "other"


# ---------- universe (listing fields) ----------

def series() -> list[dict]:
    """Rule 1: every series whose category is Mentions and whose title holds none of the excluded words."""
    out = []
    for s in rgz(WORK / "series.json.gz"):
        if s.get("category") != P["category"]:
            continue
        t = (s.get("title") or "").lower()
        if any(w in t for w in EXCL):
            continue
        out.append({"t": s["ticker"], "title": s.get("title") or "", "fm": s.get("fee_multiplier")})
    return sorted(out, key=lambda s: s["t"])


def list_series(s: str) -> str:
    """Rule 1: the series' settled markets on both routes with a close in the window."""
    p = WORK / "mk" / f"{safe(s)}.json.gz"
    if p.exists():
        return "skip"
    rows: dict[str, dict] = {}
    for route, extra in (("historical/markets", {}), ("markets", {"status": "settled"})):
        cur = None
        for _ in range(500):
            q = {"series_ticker": s, "limit": 1000, "min_close_ts": CL0, "max_close_ts": CL1, **extra}
            if cur:
                q["cursor"] = cur
            r = get_retry(f"{K}/{route}", **q)
            for m in r.get("markets") or []:
                rows.setdefault(m["ticker"], {**{k: m.get(k) for k in KEEP}, "route": route})
            cur = r.get("cursor")
            if not cur or not r.get("markets"):
                break
    wgz(p, list(rows.values()))
    return "done"


def universe(ser: list[dict]):
    """Rules 1-2: the kept markets, by event, with their first decision hour H1."""
    cnt, ev = Counter(), defaultdict(list)
    for s in ser:
        p = WORK / "mk" / f"{safe(s['t'])}.json.gz"
        if not p.exists():
            cnt["series_not_listed"] += 1
            continue
        for m in rgz(p):
            cnt["markets_listed"] += 1
            if (m.get("market_type") or "binary") != "binary":
                cnt["not_binary"] += 1
                continue
            if not (m.get("open_time") and m.get("close_time")):
                cnt["missing_times"] += 1
                continue
            op, cl = ts(m["open_time"]), ts(m["close_time"])
            if not (CL0 <= cl < CL1):
                cnt["close_outside_window"] += 1
                continue
            if not (OP0 <= op < OP1):
                cnt["open_outside_window"] += 1
                continue
            cnt["kept_markets"] += 1
            ev[m["event_ticker"]].append({
                "ticker": m["ticker"], "event": m["event_ticker"], "series": s["t"], "title": s["title"],
                "fm": s["fm"], "route": m["route"], "open": op, "close": cl, "H1": hour_ceil(op + FIRST),
                "settle": ts(m["settlement_ts"]) if m.get("settlement_ts") else None, "m": m})
    cnt["events"] = len(ev)
    return dict(ev), cnt


# ---------- data ----------

def parse_c(cs) -> list:
    return sorted(([int(cd["end_period_ts"]), price(cd.get("yes_bid")), price(cd.get("yes_ask"))]
                   for cd in (cs or []) if cd.get("end_period_ts")), key=lambda r: r[0])


def fetch_event(k: str, ms: list[dict]) -> str:
    """Rule 3: hourly candles of the event's markets from one hour before its first open to its last fill hour."""
    p = WORK / "cd" / f"{safe(k)}.json.gz"
    if p.exists():
        return "skip"
    a = min(x["open"] for x in ms) - H
    b = max(x["H1"] for x in ms) + NDEC * H          # last decision hour H1 + (NDEC - 1) h, plus its fill hour
    out, missing = {}, []
    live = [x for x in ms if x["route"] == "markets"]
    per = [x for x in ms if x["route"] != "markets"]
    if live:
        try:
            r = get_route(f"{K}/markets/candlesticks", market_tickers=",".join(x["ticker"] for x in live),
                          start_ts=a, end_ts=b, period_interval=60)
            got = {m.get("market_ticker"): m.get("candlesticks") for m in (r.get("markets") or [])}
            for x in live:
                if x["ticker"] in got:
                    out[x["ticker"]] = parse_c(got[x["ticker"]])
                else:
                    per.append(x)          # not in the batch answer: the per-market routes below
        except NotFound:
            per += live
    for x in per:
        tq = urllib.parse.quote(x["ticker"], safe="")
        urls = [f"{K}/historical/markets/{tq}/candlesticks", f"{K}/series/{x['series']}/markets/{tq}/candlesticks"]
        if x["route"] == "markets":
            urls.reverse()
        j = None
        for u in urls:
            try:
                j = get_route(u, start_ts=a, end_ts=b, period_interval=60)
                break
            except NotFound:
                continue
        if j is None:
            missing.append(x["ticker"])
            continue
        out[x["ticker"]] = parse_c(j.get("candlesticks"))
    wgz(p, {"q": out, "missing": missing})
    return "done"


def run_pool(fn, items, t0) -> tuple[Counter, bool]:
    res, stopped = Counter(), False
    with ThreadPoolExecutor(max_workers=int(P["workers"])) as ex:
        futs = [ex.submit(fn, *it) for it in items]
        for f in futs:
            if time.monotonic() - t0 > T_LIMIT_S:
                stopped = True
                for g in futs:
                    g.cancel()
                break
            try:
                res[f.result()] += 1
            except Exception as e:  # noqa: BLE001 - reported; nothing is written, so a rerun fetches it again
                res["error"] += 1
                if res["error"] <= 5:
                    print("error", repr(e)[:160])
    return res, stopped


def cmd_data() -> int:
    check_series_file()
    rate()
    t0 = time.monotonic()
    ser = series()
    todo = [(s["t"],) for s in ser if not (WORK / "mk" / f"{safe(s['t'])}.json.gz").exists()]
    print("series kept", len(ser), "| to list at the start", len(todo))
    if todo:
        res, _ = run_pool(list_series, todo, t0)
        left = sum(1 for s in ser if not (WORK / "mk" / f"{safe(s['t'])}.json.gz").exists())
        print("listing:", dict(res), "| series still to list", left, "| minutes", round((time.monotonic() - t0) / 60, 1))
        if left:
            return 3
    ev, cnt = universe(ser)
    print("universe", dict(cnt), "| by route", dict(Counter(x["route"] for v in ev.values() for x in v)))
    todo = [(k, ev[k]) for k in sorted(ev) if not (WORK / "cd" / f"{safe(k)}.json.gz").exists()]
    print("events to fetch at the start", len(todo))
    if todo:
        res, _ = run_pool(fetch_event, todo, t0)
        print("candles:", dict(res), "| minutes", round((time.monotonic() - t0) / 60, 1))
    have = sum(1 for k in ev if (WORK / "cd" / f"{safe(k)}.json.gz").exists())
    print("events with candles", have, "of", len(ev))
    if have < len(ev):
        return 3
    empty = refused = 0                                # counts only: no price is read here
    for k in ev:
        d = rgz(WORK / "cd" / f"{safe(k)}.json.gz")
        refused += len(d["missing"])
        empty += sum(1 for v in d["q"].values() if not v)
    print("markets refused by every route", refused, "| markets with no candle in their window", empty,
          "| markets", sum(len(v) for v in ev.values()))
    return 0


# ---------- sim ----------

def fee(q: float, fm) -> float:
    """Kalshi's taker fee for one order of C contracts at price q, rounded up to the cent (Costs)."""
    m = 0.0 if fm in (None, "") else float(fm)
    if m <= 0:
        return 0.0
    return math.ceil(float(P["taker_fee_rate"]) * m * C * q * (1 - q) * 100 - 1e-9) / 100


def standing(rows: list, t: int):
    """Rule 4: the last candle ending at or before t: [end, bid, ask], else None."""
    i = bisect.bisect_right([r[0] for r in rows], t) - 1
    return rows[i] if i >= 0 else None


def two_sided(q) -> bool:
    return q is not None and q[1] is not None and q[2] is not None and 0.0 < q[1] < q[2] < 1.0


def payoff_no(m: dict):
    """Rule 10: what one NO contract paid in dollars; None for a refund."""
    r = str(m.get("result") or "").lower()
    if r == "yes":
        return 0.0, "result"
    if r == "no":
        return 1.0, "result"
    v = m.get("settlement_value_dollars")
    if v not in (None, ""):
        v = float(v)
        if 0.0 <= v <= 1.0:
            return 1.0 - v, "value"
    return None, "refund"


def week(t: int) -> str:
    y, w, _ = datetime.fromtimestamp(t, timezone.utc).isocalendar()
    return f"{y}-W{w:02d}"


def position(x: dict, k: int, h: int, q: list, qfill: float, qf, status: str) -> dict:
    """Rules 8 and 10: one filled NO position of C contracts at qfill; qf is the fill-hour quote (None if closed)."""
    pay, how = payoff_no(x["m"])
    fm = x["fm"]
    cost = C * qfill + fee(qfill, fm)
    qs = min(qfill + float(P["stress_add"]), float(P["stress_cap"]))
    ref = qf if qf is not None else q
    mid_no = 1.0 - (ref[1] + ref[2]) / 2
    yes_mid_dec = (q[1] + q[2]) / 2
    mirror = mirror_cost = None
    if qf is not None and pay is not None:
        am = qf[2]                                    # the mirror: YES at its own ask at the fill hour
        mirror = C * (1.0 - pay) - C * am - fee(am, fm)
        mirror_cost = C * am + fee(am, fm)
    return {"event": x["event"], "ticker": x["ticker"], "series": x["series"], "group": group(x["title"]),
            "route": x["route"], "k": k + 1, "h": h, "f": h + FILL, "a": round(1.0 - q[1], 6), "q": qfill,
            "spread": round(q[2] - q[1], 6), "yes_mid_dec": yes_mid_dec, "status": status, "pay": pay, "how": how,
            "cost": cost, "release": x["settle"] or x["close"],
            "pnl": 0.0 if pay is None else C * pay - cost,
            "pnl_stress": 0.0 if pay is None else C * pay - C * qs - fee(qs, fm),
            "gross_mid": 0.0 if pay is None else C * (pay - mid_no),
            "mirror": mirror, "mirror_cost": mirror_cost}


def decide(x: dict, rows: list, cnt: Counter):
    """Rules 4-8 for one market: its position, or None with the reason counted."""
    for k in range(NDEC):
        h = x["H1"] + k * H
        if h >= x["close"]:
            cnt["closed_before_a_qualifying_hour"] += 1
            return None
        q = standing(rows, h)
        if not two_sided(q) or q[2] - q[1] > MAXSPREAD + 1e-9 or not (LO - 1e-9 <= q[1] <= HI + 1e-9):
            continue
        a = round(1.0 - q[1], 6)
        f = h + FILL
        if x["close"] <= f:
            if str(x["m"].get("result") or "").lower() == "yes":
                cnt["closed_before_fill_yes_counted_at_decision_ask"] += 1
                return position(x, k, h, q, a, None, "closed_yes")
            cnt["closed_before_fill_not_yes_no_position"] += 1
            return None
        qf = standing(rows, f)
        if not two_sided(qf):
            cnt["fill_quote_not_two_sided"] += 1
            return None
        af = round(1.0 - qf[1], 6)
        if af > a + TOL + 1e-9:
            cnt["fill_price_moved"] += 1
            return None
        cnt["filled"] += 1
        return position(x, k, h, q, max(a, af), qf, "filled")
    cnt["no_qualifying_hour"] += 1
    return None


def admit(ps: list[dict]):
    """Rule 9: the bank's cap on the cost of open positions, in order of fill time, then ticker."""
    open_, at_work, taken, skipped, peak = [], 0.0, [], 0, 0.0
    for p in sorted(ps, key=lambda p: (p["f"], p["ticker"])):
        keep = []
        for r, cst in open_:
            if r <= p["f"]:
                at_work -= cst
            else:
                keep.append((r, cst))
        open_ = keep
        if at_work + p["cost"] <= BANK + 1e-9:
            taken.append(p)
            open_.append((max(p["release"], p["f"]), p["cost"]))
            at_work += p["cost"]
            peak = max(peak, at_work)
        else:
            skipped += 1
    return taken, skipped, peak


def by_event(ps: list[dict], key: str, cost_key: str):
    ev: dict[str, dict] = {}
    for p in ps:
        e = ev.setdefault(p["event"], {"v": 0.0, "cost": 0.0, "series": p["series"], "t": p["f"]})
        e["v"] += p[key]
        e["cost"] += p[cost_key]
        e["t"] = min(e["t"], p["f"])
    return ev


def summarize(ps: list[dict], key: str = "pnl", cost_key: str = "cost") -> dict:
    """Rule 11 and Bar: totals, t-statistics and the money metrics over events (the unit)."""
    ev = by_event(ps, key, cost_key)
    vals = [e["v"] for e in ev.values()]
    tot = sum(vals)
    _, t_ev = c.mean_t(vals)
    _, t_ser = c.clustered_t(vals, [e["series"] for e in ev.values()])
    byw, bys = defaultdict(float), defaultdict(float)
    for e in ev.values():
        byw[week(e["t"])] += e["v"]
        bys[e["series"]] += e["v"]
    _, t_wk = c.mean_t(list(byw.values()))
    tl = (t_ev, t_ser, t_wk)
    t = min(tl) if all(v is not None for v in tl) else None
    best = {"event": max(((k, e["v"]) for k, e in ev.items()), key=lambda z: z[1]) if ev else (None, 0.0),
            "series": max(bys.items(), key=lambda z: z[1]) if bys else (None, 0.0),
            "week": max(byw.items(), key=lambda z: z[1]) if byw else (None, 0.0)}
    cost = sum(e["cost"] for e in ev.values())
    return {"units": len(ev), "positions": len(ps), "total_usd": round(tot, 2),
            "per_usd": (tot / cost) if cost else None, "cost_usd": round(cost, 2),
            "t": t, "t_by_event": t_ev, "t_by_series": t_ser, "t_by_week": t_wk, "series": len(bys), "weeks": len(byw),
            "pct_month": tot / BANK / MONTHS * 100, "usd_month": tot / MONTHS,
            "pct_month_without_best": min((tot - v[1]) / BANK / MONTHS * 100 for v in best.values()) if ev else 0.0,
            "best": {k: [v[0], round(v[1], 2)] for k, v in best.items()},
            "mean_event_usd": (tot / len(ev)) if ev else None, "sd_event_usd": st.stdev(vals) if len(ev) >= 2 else None}


def split(ps: list[dict], fn) -> dict:
    g = defaultdict(list)
    for p in ps:
        g[fn(p)].append(p)
    out = {}
    for k, v in sorted(g.items()):
        paid = [p for p in v if p["pay"] is not None]
        out[str(k)] = {"n": len(v), "events": len({p["event"] for p in v}), "pnl": round(sum(p["pnl"] for p in v), 2),
                       "per_usd": round(sum(p["pnl"] for p in v) / sum(p["cost"] for p in v), 4),
                       "no_win_minus_fill_cents": round(100 * st.mean([p["pay"] - p["q"] for p in paid]), 2)
                       if paid else None,
                       "gross_mid_cents": round(100 * st.mean([p["gross_mid"] / C for p in paid]), 2) if paid else None}
    return out


def band(q: float) -> str:
    return "0.20-0.40" if q < 0.40 else "0.40-0.60" if q < 0.60 else "0.60-0.81"


def cmd_sim() -> int:
    check_series_file()
    ser = series()
    ev, cnt = universe(ser)
    cds = {}
    for k in ev:
        p = WORK / "cd" / f"{safe(k)}.json.gz"
        if not p.exists():
            print("missing candles for", k, "- run `data` first")
            return 3
        cds[k] = rgz(p)
    n_missing = sum(len(v["missing"]) for v in cds.values())
    n_markets = sum(len(v) for v in ev.values())
    dcnt, allpos = Counter(), []
    for k in sorted(ev):
        for x in sorted(ev[k], key=lambda x: x["ticker"]):
            rows = cds[k]["q"].get(x["ticker"])
            if rows is None:
                dcnt["market_refused_by_all_routes"] += 1
                continue
            if not rows:
                dcnt["market_without_candles_in_window"] += 1
                continue
            p = decide(x, rows, dcnt)
            if p is not None:
                allpos.append(p)
    taken, skipped, peak = admit(allpos)
    prim = summarize(taken)
    strs = summarize(taken, "pnl_stress")
    mid = summarize(taken, "gross_mid")
    mir = [p for p in taken if p["mirror"] is not None]
    mirror = summarize(mir, "mirror", "mirror_cost")
    nocap = summarize(allpos)
    paid = [p for p in taken if p["pay"] is not None]
    m_s, sd_s = strs["mean_event_usd"], strs["sd_event_usd"]
    need = (lambda bar: ((bar * sd_s / m_s) ** 2) if (m_s and sd_s and m_s > 0) else None)
    mon = lambda p: datetime.fromtimestamp(p["h"], timezone.utc).strftime("%Y-%m")  # noqa: E731
    ev_month = Counter()
    for e in by_event(taken, "pnl", "cost").values():
        ev_month[datetime.fromtimestamp(e["t"], timezone.utc).strftime("%Y-%m")] += 1
    res = {
        "metrics": {"units": prim["units"], "t": prim["t"] if prim["t"] is not None else 0.0,
                    "pct_month": prim["pct_month"], "stress_pct_month": strs["pct_month"],
                    "pct_month_without_best": prim["pct_month_without_best"],
                    "missing_share": n_missing / max(1, n_markets),
                    "usd_month": prim["usd_month"], "bank_usd": BANK},
        "t_defined": prim["t"] is not None,
        "months": MONTHS,
        "universe": dict(cnt), "decisions": dict(dcnt), "markets_refused_by_all_routes": n_missing,
        "filled_before_bank": len(allpos), "skipped_by_bank": skipped, "peak_at_work_usd": round(peak, 2),
        "primary": prim, "stress": strs,
        "info_midpoint_no_fee": mid, "info_mirror_yes_at_ask": mirror, "info_all_filled_without_bank": nocap,
        "who_pays": {
            "yes_mid_minus_yes_win_cents": round(100 * st.mean([p["yes_mid_dec"] - (1.0 - p["pay"]) for p in paid]), 2)
            if paid else None,
            "no_win_minus_fill_cents": round(100 * st.mean([p["pay"] - p["q"] for p in paid]), 2) if paid else None,
            "no_win_rate": (sum(p["pay"] for p in paid) / len(paid)) if paid else None,
            "mean_no_fill": (sum(p["q"] for p in paid) / len(paid)) if paid else None},
        "by_status": split(taken, lambda p: p["status"]),
        "by_group": split(taken, lambda p: p["group"]),
        "by_no_fill_band": split(taken, lambda p: band(p["q"])),
        "by_spread_cents": split(taken, lambda p: int(round(p["spread"] * 100))),
        "by_decision_hour_after_open": split(taken, lambda p: p["k"]),
        "by_month_of_decision": split(taken, mon),
        "by_route": split(taken, lambda p: p["route"]),
        "events_with_position_by_month": dict(sorted(ev_month.items())),
        "forward_power": {"mean_event_stress_usd": m_s, "sd_event_stress_usd": sd_s,
                          "units_needed_bar_2": need(2.0 + float(P["power_z"])),
                          "units_needed_bar_2_67": need(float(P["luck_bar"]) + float(P["power_z"]))},
        "capacity": "not measured: hourly candles carry no sizes; each position is 10 contracts",
    }
    wgz(HERE / "positions.json.gz", taken)
    (HERE / "results.json").write_text(json.dumps(res, indent=1, default=str))
    print(json.dumps(res["metrics"]))
    return 0


if __name__ == "__main__":
    cmd = sys.argv[1] if len(sys.argv) > 1 else ""
    if cmd == "data":
        sys.exit(cmd_data())
    if cmd == "sim":
        sys.exit(cmd_sim())
    print(__doc__)
    sys.exit(2)
