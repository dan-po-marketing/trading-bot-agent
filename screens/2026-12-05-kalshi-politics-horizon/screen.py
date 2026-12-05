"""Screen 31 (2026-12-05): Kalshi politics and elections favourites bought two weeks before the expected expiration.
Rules: PROTOCOL.md (numbered rules 1-11); numbers: params.json.

    --run screens 2026-12-05-kalshi-politics-horizon/screen.py data   # listings, then hourly candles; exit 3 until done
    --run screens 2026-12-05-kalshi-politics-horizon/screen.py sim    # quotes, choices, fills, P&L -> results.json

Downloads go to work/ (compressed, written atomically: one file per series, one per event), so a cut run resumes
where it stopped. `data` prints counts only; only `sim` reads quotes against results."""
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
from concurrent.futures import ThreadPoolExecutor
from datetime import datetime, timezone

from lab import common as c

HERE = c.ROOT / "screens" / "2026-12-05-kalshi-politics-horizon"
WORK = HERE / "work"
K = "https://api.elections.kalshi.com/trade-api/v2"
HOST = "api.elections.kalshi.com"
H, D = 3600, 86400
P = json.loads((HERE / "params.json").read_text())
CATS = set(P["categories"])
C = int(P["contracts"])
BANK = float(P["bank_usd"])
LO, HI = (float(x) for x in P["band"])
MAXSPREAD = float(P["max_spread"])
FILL = int(P["fill_delay_s"])
TOL = float(P["fill_tolerance"])
LOOKBACK = int(P["quote_lookback_days"]) * D
T_LIMIT_S = 8 * 60      # each run stops itself well inside tick.py's 20-minute limit and a 10-minute shell call
KEEP = ("ticker", "event_ticker", "market_type", "open_time", "close_time", "expected_expiration_time", "result",
        "settlement_value_dollars", "settlement_value", "settlement_ts", "status")


def ts(s) -> int:
    return int(c.parse(s).timestamp())


E0, E1 = ts(P["expiry_from"]), ts(P["expiry_to"])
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
    """The route refused the market (HTTP 404 or 400): try the other route."""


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


# ---------- universe (listing fields only) ----------

def series() -> list[dict]:
    """Rule 1: every series whose category is in params.json `categories`, with its fee multiplier. The list read on
    2026-12-05 (the probe's work/series.json.gz) is used when present, else it is read again."""
    p = WORK / "series.json.gz"
    if not p.exists():
        out, cur = [], None
        for _ in range(100):
            q = {"limit": 1000}
            if cur:
                q["cursor"] = cur
            r = get_retry(f"{K}/series", **q)
            out += [{"t": s["ticker"], "cat": s.get("category") or "", "freq": s.get("frequency") or "",
                     "fm": s.get("fee_multiplier"), "ft": s.get("fee_type") or ""} for s in r.get("series", [])]
            cur = r.get("cursor")
            if not cur or not r.get("series"):
                break
        wgz(p, out)
    return sorted((s for s in rgz(p) if s["cat"] in CATS), key=lambda s: s["t"])


def list_series(s: str) -> str:
    """Rule 1: the series' settled markets on both routes."""
    p = WORK / "mk" / f"{safe(s)}.json.gz"
    if p.exists():
        return "skip"
    rows: dict[str, dict] = {}
    for route, extra in (("historical/markets", {}), ("markets", {"status": "settled"})):
        cur = None
        for _ in range(500):
            q = {"series_ticker": s, "limit": 1000, **extra}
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


def decision_hour(op: int, e: int, cl: int) -> int | None:
    """Rule 2: the first full hour at or after max(open + 24 h, E - 14 d), kept if <= E - 7 d and before the close."""
    base = max(op + int(P["min_hours_after_open"]) * H, e - int(P["days_before_expiry"]) * D)
    t = -(-base // H) * H
    return t if (t <= e - int(P["min_days_before_expiry"]) * D and t < cl) else None


def candidates(ser: list[dict]):
    """Rules 1-3: per event, its decision hour T and the markets whose own decision hour is T."""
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
            if not (m.get("open_time") and m.get("close_time") and m.get("expected_expiration_time")):
                cnt["missing_times"] += 1
                continue
            e = ts(m["expected_expiration_time"])
            if not (E0 <= e < E1):
                cnt["expiry_outside_window"] += 1
                continue
            op, cl = ts(m["open_time"]), ts(m["close_time"])
            t = decision_hour(op, e, cl)
            if t is None:
                cnt["no_decision_hour"] += 1
                continue
            cnt["kept_markets"] += 1
            ev[m["event_ticker"]].append({
                "ticker": m["ticker"], "event": m["event_ticker"], "series": s["t"], "cat": s["cat"], "fm": s["fm"],
                "route": m["route"], "T": t, "open": op, "close": cl, "E": e,
                "settle": ts(m["settlement_ts"]) if m.get("settlement_ts") else None, "m": m})
    out = {}
    for k, ms in ev.items():
        t0 = min(x["T"] for x in ms)
        out[k] = sorted((x for x in ms if x["T"] == t0), key=lambda x: x["ticker"])
    cnt["events"] = len(out)
    cnt["candidate_markets"] = sum(len(v) for v in out.values())
    return out, cnt


# ---------- data ----------

def fetch_event(k: str, ms: list[dict]) -> str:
    """Hourly candles of the event's candidate markets from T - 7 d to T + 1 h (rule 4)."""
    p = WORK / "cd" / f"{safe(k)}.json.gz"
    if p.exists():
        return "skip"
    t0 = ms[0]["T"]
    a, b = t0 - LOOKBACK, t0 + FILL
    out, missing = {}, []
    for x in ms:
        tq = urllib.parse.quote(x["ticker"], safe="")
        hist = f"{K}/historical/markets/{tq}/candlesticks"
        live = f"{K}/series/{x['series']}/markets/{tq}/candlesticks"
        urls = [hist, live] if x["route"] == "historical/markets" else [live, hist]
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
        out[x["ticker"]] = sorted(([int(cd["end_period_ts"]), price(cd.get("yes_bid")), price(cd.get("yes_ask"))]
                                   for cd in (j.get("candlesticks") or []) if cd.get("end_period_ts")),
                                  key=lambda r: r[0])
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
    rate()
    t0 = time.monotonic()
    ser = series()
    todo = [(s["t"],) for s in ser if not (WORK / "mk" / f"{safe(s['t'])}.json.gz").exists()]
    print("series in the categories", len(ser), "| to list at the start", len(todo))
    if todo:
        res, stopped = run_pool(list_series, todo, t0)
        left = sum(1 for s in ser if not (WORK / "mk" / f"{safe(s['t'])}.json.gz").exists())
        print("listing:", dict(res), "| series still to list", left, "| minutes", round((time.monotonic() - t0) / 60, 1))
        if left:
            return 3
    ev, cnt = candidates(ser)
    print("universe", dict(cnt), "| by route", dict(Counter(x["route"] for v in ev.values() for x in v)))
    todo = [(k, ev[k]) for k in sorted(ev) if not (WORK / "cd" / f"{safe(k)}.json.gz").exists()]
    print("events to fetch at the start", len(todo))
    if todo:
        res, stopped = run_pool(fetch_event, todo, t0)
        print("candles:", dict(res), "| minutes", round((time.monotonic() - t0) / 60, 1))
    have = sum(1 for k in ev if (WORK / "cd" / f"{safe(k)}.json.gz").exists())
    miss = sum(len(rgz(WORK / "cd" / f"{safe(k)}.json.gz")["missing"]) for k in ev
               if (WORK / "cd" / f"{safe(k)}.json.gz").exists()) if have == len(ev) else None
    print("events with candles", have, "of", len(ev), "| markets refused by both routes", miss)
    return 0 if have == len(ev) else 3


# ---------- sim ----------

def fee(q: float, fm) -> float:
    """Kalshi's taker fee for one order of C contracts at price q, rounded up to the cent (Costs)."""
    m = 0.0 if fm in (None, "") else float(fm)
    if m <= 0:
        return 0.0
    return math.ceil(float(P["taker_fee_rate"]) * m * C * q * (1 - q) * 100 - 1e-9) / 100


def standing(rows: list, t: int):
    """Rule 4: the last candle ending at or before t and after t - 7 d: [end, bid, ask], else None."""
    i = bisect.bisect_right([r[0] for r in rows], t) - 1
    if i < 0 or rows[i][0] <= t - LOOKBACK:
        return None
    return rows[i]


def two_sided(q) -> bool:
    return q is not None and q[1] is not None and q[2] is not None and 0.0 < q[1] < q[2] < 1.0


def payoff_yes(m: dict):
    """Rule 10: what one YES contract paid in dollars; None for a refund."""
    r = str(m.get("result") or "").lower()
    if r == "yes":
        return 1.0, "result"
    if r == "no":
        return 0.0, "result"
    v = m.get("settlement_value_dollars")
    if v not in (None, ""):
        v = float(v)
        if 0.0 <= v <= 1.0:
            return v, "value"
    return None, "refund"


def week(t: int) -> str:
    y, w, _ = datetime.fromtimestamp(t, timezone.utc).isocalendar()
    return f"{y}-W{w:02d}"


def choose(ev: dict, cds: dict):
    """Rules 4-8 and 10 for every event in order of T: the filled position, or the reason for none."""
    out, cnt, ages = [], Counter(), []
    for k in sorted(ev, key=lambda k: (ev[k][0]["T"], k)):
        ms = ev[k]
        t0 = ms[0]["T"]
        f = cds[k]
        quals = []
        for x in ms:
            rows = f["q"].get(x["ticker"])
            if rows is None:
                cnt["market_refused_by_both_routes"] += 1
                continue
            q = standing(rows, t0)
            if q is None:
                cnt["market_no_quote_in_7_days"] += 1
                continue
            if not two_sided(q) or q[2] - q[1] > MAXSPREAD + 1e-9:
                cnt["market_not_two_sided_or_wide"] += 1
                continue
            a_yes, a_no = q[2], round(1 - q[1], 6)
            if LO - 1e-9 <= a_yes <= HI + 1e-9:
                side, a = "yes", a_yes
            elif LO - 1e-9 <= a_no <= HI + 1e-9:
                side, a = "no", a_no
            else:
                cnt["market_outside_band"] += 1
                continue
            quals.append((round(q[2] - q[1], 6), -a, x["ticker"], side, a, x, q))
        if not quals:
            cnt["event_no_qualifying_market"] += 1
            continue
        cnt["event_qualifying"] += 1
        _, _, tk, side, a, x, q = min(quals, key=lambda z: z[:3])
        ages.append((t0 - q[0]) / H)
        tf = t0 + FILL
        if not tf < x["close"]:
            cnt["event_closed_before_fill"] += 1
            continue
        qf = standing(f["q"][tk], tf)
        if not two_sided(qf):
            cnt["event_fill_quote_not_two_sided"] += 1
            continue
        af = qf[2] if side == "yes" else round(1 - qf[1], 6)
        if af > a + TOL + 1e-9:
            cnt["event_fill_price_moved"] += 1
            continue
        cnt["event_filled"] += 1
        py, how = payoff_yes(x["m"])
        cnt["payout_" + how] += 1
        pay = None if py is None else (py if side == "yes" else 1.0 - py)
        fm = x["fm"]
        cost = C * af + fee(af, fm)
        qs = min(af + float(P["stress_add"]), float(P["stress_cap"]))
        mid = (qf[1] + qf[2]) / 2
        mid_side = mid if side == "yes" else 1.0 - mid
        am = round(1 - qf[1], 6) if side == "yes" else qf[2]          # the mirror: the other side at its own ask
        rel = x["settle"] or max(x["close"], x["E"])
        out.append({
            "event": k, "ticker": tk, "series": x["series"], "cat": x["cat"], "side": side, "T": t0, "t_fill": tf,
            "a_decision": a, "q": af, "spread": round(q[2] - q[1], 6), "pay": pay, "cost": cost, "release": rel,
            "week": week(rel),
            "pnl": 0.0 if pay is None else C * pay - cost,
            "pnl_stress": 0.0 if pay is None else C * pay - C * qs - fee(qs, fm),
            "gross_mid": 0.0 if pay is None else C * (pay - mid_side),
            "mirror": 0.0 if pay is None else C * (1.0 - pay) - C * am - fee(am, fm),
            "mirror_cost": C * am + fee(am, fm)})
    return out, cnt, ages


def admit(ps: list[dict]):
    """Rule 9: the $80 cap on the cost of open positions, in order of T, then event."""
    open_, at_work, taken, skipped, peak = [], 0.0, [], 0, 0.0
    for p in ps:
        keep = []
        for r, cst in open_:
            if r <= p["t_fill"]:
                at_work -= cst
            else:
                keep.append((r, cst))
        open_ = keep
        if at_work + p["cost"] <= BANK + 1e-9:
            taken.append(p)
            open_.append((p["release"], p["cost"]))
            at_work += p["cost"]
            peak = max(peak, at_work)
        else:
            skipped += 1
    return taken, skipped, peak


def summarize(ps: list[dict], key: str = "pnl", cost_key: str = "cost") -> dict:
    vals = [p[key] for p in ps]
    tot = sum(vals)
    _, t_ev = c.mean_t(vals)
    _, t_ser = c.clustered_t(vals, [p["series"] for p in ps])
    byw, bys, bye = defaultdict(float), defaultdict(float), {}
    for p in ps:
        byw[p["week"]] += p[key]
        bys[p["series"]] += p[key]
        bye[p["event"]] = p[key]
    _, t_wk = c.mean_t(list(byw.values()))
    tl = (t_ev, t_ser, t_wk)
    t = min(tl) if all(v is not None for v in tl) else None
    best = {"event": max(bye.items(), key=lambda z: z[1]) if bye else (None, 0.0),
            "series": max(bys.items(), key=lambda z: z[1]) if bys else (None, 0.0),
            "week": max(byw.items(), key=lambda z: z[1]) if byw else (None, 0.0)}
    cost = sum(p[cost_key] for p in ps)
    return {"units": len(ps), "total_usd": round(tot, 2), "per_usd": (tot / cost) if cost else None,
            "cost_usd": round(cost, 2), "t": t, "t_by_event": t_ev, "t_by_series": t_ser, "t_by_week": t_wk,
            "series": len(bys), "weeks": len(byw),
            "pct_month": tot / BANK / MONTHS * 100, "usd_month": tot / MONTHS,
            "pct_month_without_best": min((tot - v[1]) / BANK / MONTHS * 100 for v in best.values()) if ps else 0.0,
            "best": {k: [v[0], round(v[1], 2)] for k, v in best.items()},
            "mean_usd": (tot / len(ps)) if ps else None, "sd_usd": st.stdev(vals) if len(ps) >= 2 else None}


def split(ps: list[dict], fn) -> dict:
    g = defaultdict(list)
    for p in ps:
        g[fn(p)].append(p)
    return {k: {"n": len(v), "pnl": round(sum(p["pnl"] for p in v), 2),
                "per_usd": round(sum(p["pnl"] for p in v) / sum(p["cost"] for p in v), 4),
                "win_minus_ask_cents": round(100 * st.mean([(p["pay"] or 0.0) - p["q"] for p in v if p["pay"] is not None]), 2)
                if any(p["pay"] is not None for p in v) else None}
            for k, v in sorted(g.items())}


def half(t: int) -> str:
    d = datetime.fromtimestamp(t, timezone.utc)
    return f"{d.year}H{1 if d.month <= 6 else 2}"


def band(q: float) -> str:
    return "0.60-0.70" if q < 0.70 else "0.70-0.80" if q < 0.80 else "0.80+"


def cmd_sim() -> int:
    ser = series()
    ev, cnt = candidates(ser)
    cds = {}
    for k in ev:
        p = WORK / "cd" / f"{safe(k)}.json.gz"
        if not p.exists():
            print("missing candles for", k, "- run `data` first")
            return 3
        cds[k] = rgz(p)
    n_missing = sum(len(v["missing"]) for v in cds.values())
    allpos, ccnt, ages = choose(ev, cds)
    taken, skipped, peak = admit(allpos)
    prim = summarize(taken)
    strs = summarize(taken, "pnl_stress")
    mid = summarize(taken, "gross_mid")
    mirror = summarize(taken, "mirror", "mirror_cost")
    nocap = summarize(allpos)
    paid = [p for p in taken if p["pay"] is not None]
    win = (sum(p["pay"] for p in paid) / len(paid)) if paid else None
    mq = (sum(p["q"] for p in paid) / len(paid)) if paid else None
    m_s, sd_s = strs["mean_usd"], strs["sd_usd"]
    zb = float(P["luck_bar"]) + float(P["power_z"])
    need = (lambda bar: ((bar * sd_s / m_s) ** 2) if (m_s and sd_s and m_s > 0) else None)
    sup = Counter(datetime.fromtimestamp(p["T"], timezone.utc).strftime("%Y-%m") for p in allpos)
    tk_m = Counter(datetime.fromtimestamp(p["T"], timezone.utc).strftime("%Y-%m") for p in taken)
    res = {
        "metrics": {"units": prim["units"], "t": prim["t"] if prim["t"] is not None else 0.0,
                    "pct_month": prim["pct_month"], "stress_pct_month": strs["pct_month"],
                    "pct_month_without_best": prim["pct_month_without_best"],
                    "missing_share": n_missing / max(1, cnt["candidate_markets"]),
                    "usd_month": prim["usd_month"], "bank_usd": BANK},
        "t_defined": prim["t"] is not None,
        "months": MONTHS,
        "universe": dict(cnt), "choice": dict(ccnt), "markets_refused_by_both_routes": n_missing,
        "filled_before_bank": len(allpos), "skipped_by_bank": skipped, "peak_at_work_usd": round(peak, 2),
        "primary": prim, "stress": strs,
        "info_midpoint_no_fee": mid, "info_mirror_placebo": mirror, "info_all_filled_without_bank": nocap,
        "wins": win, "mean_fill": mq, "win_minus_ask_cents": (100 * (win - mq)) if paid else None,
        "by_side": split(taken, lambda p: p["side"]),
        "by_half_year_of_T": split(taken, lambda p: half(p["T"])),
        "by_category": split(taken, lambda p: p["cat"]),
        "by_fill_band": split(taken, lambda p: band(p["q"])),
        "by_december_decision": split(taken, lambda p: "december" if datetime.fromtimestamp(
            p["T"], timezone.utc).month == 12 else "other"),
        "all_filled_by_fill_band": split(allpos, lambda p: band(p["q"])),
        "quote_age_h": {"median": st.median(ages) if ages else None,
                        "share_over_24h": (sum(a > 24 for a in ages) / len(ages)) if ages else None},
        "supply_filled_by_month": dict(sorted(sup.items())), "taken_by_month": dict(sorted(tk_m.items())),
        "forward_power": {"mean_stress_usd": m_s, "sd_stress_usd": sd_s,
                          "units_needed_bar_2": need(2.0 + float(P["power_z"])), "units_needed_bar_2_63": need(zb)},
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
