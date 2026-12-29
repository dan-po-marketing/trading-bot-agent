"""Screen 53 (2026-12-29): touch pricing on Polymarket's weekly stock "hit" ladders (PROTOCOL.md).

    .venv/bin/python -I lab/tick.py --run screens 2026-12-29-pm-stock-touch/screen.py yahoo
    .venv/bin/python -I lab/tick.py --run screens 2026-12-29-pm-stock-touch/screen.py outcomes
    .venv/bin/python -I lab/tick.py --run screens 2026-12-29-pm-stock-touch/screen.py sim

yahoo: Yahoo chart 5-minute regular-hours bars (60 days) and daily bars (6 months) per ticker -> work/yahoo/.
outcomes: Gamma /events/<id> for every event of the screen's tickers and weeks: per market closed, outcomePrices,
  umaResolutionStatus -> work/outcomes.json.
sim: the rules on the recorded books -> results.json (metrics) and work/positions.json."""
from __future__ import annotations

import json
import math
import sys
from collections import defaultdict
from datetime import date, datetime, timedelta, timezone

from lab import books
from lab import common as c

HERE = c.ROOT / "screens" / "2026-12-29-pm-stock-touch"
WORK = HERE / "work"
P = json.loads((HERE / "params.json").read_text())
Y = "https://query1.finance.yahoo.com/v8/finance/chart/"
GAMMA = "https://gamma-api.polymarket.com"
ET = timezone(timedelta(hours=P["et_offset_h"]))


# ---------- calendar ----------

def hm(s: str) -> tuple[int, int]:
    h, m = s.split(":")
    return int(h), int(m)


def et_ts(d: date, s: str) -> int:
    h, m = hm(s)
    return int(datetime(d.year, d.month, d.day, h, m, tzinfo=ET).timestamp())


def session(d: date):
    """(open_ts, close_ts) of the regular session on ET date d, or None."""
    if d.weekday() >= 5 or d.isoformat() in P["holidays"]:
        return None
    close = P["early_close"].get(d.isoformat(), P["rth_close"])
    return et_ts(d, P["rth_open"]), et_ts(d, close)


def et_date(ts: int) -> date:
    return datetime.fromtimestamp(ts, ET).date()


def rth_minutes(t0: int, t1: int) -> float:
    """Regular-session minutes in [t0, t1)."""
    if t1 <= t0:
        return 0.0
    tot = 0.0
    d = et_date(t0)
    while d <= et_date(t1):
        s = session(d)
        if s:
            a, b = max(t0, s[0]), min(t1, s[1])
            if b > a:
                tot += (b - a) / 60.0
        d += timedelta(days=1)
    return tot


def decision_ok(ts: int) -> bool:
    d = et_date(ts)
    s = session(d)
    if not s:
        return False
    lo = et_ts(d, P["decide_from"])
    hi = min(et_ts(d, P["decide_to"]), s[1] - 1800)
    return lo <= ts <= hi


# ---------- maths ----------

def phi(x: float) -> float:
    return 0.5 * (1.0 + math.erf(x / math.sqrt(2.0)))


def fee_per_share(p: float, sched) -> float:
    fs = (sched or {})
    if fs.get("feesEnabled") is False:
        return 0.0
    f = fs.get("feeSchedule") or {}
    rate = f.get("rate", P["fee_rate_default"])
    expo = f.get("exponent", P["fee_exponent_default"])
    return rate * (p * (1.0 - p)) ** expo


def mean_t(xs):
    n = len(xs)
    if n < 2:
        return (sum(xs) / n if n else None), None
    m = sum(xs) / n
    v = sum((x - m) ** 2 for x in xs) / (n - 1)
    if v <= 0:
        return m, (99.0 if m > 0 else None)
    return m, m / math.sqrt(v / n)


# ---------- phases ----------

def phase_yahoo() -> None:
    out = WORK / "yahoo"
    out.mkdir(parents=True, exist_ok=True)
    ok = True
    for tk in P["tickers"]:
        for interval, rng, name in (("5m", "60d", "5m"), ("1d", "6mo", "1d")):
            f = out / f"{tk}_{name}.json"
            if f.exists():
                continue
            try:
                r = c.get(Y + tk, interval=interval, range=rng, includePrePost="false", events="split")
                q = r["chart"]["result"][0]
                qq = q["indicators"]["quote"][0]
                rows = []
                for i, t in enumerate(q.get("timestamp") or []):
                    h, lo, cl = qq["high"][i], qq["low"][i], qq["close"][i]
                    if h is None or lo is None or cl is None:
                        continue
                    rows.append([int(t), float(h), float(lo), float(cl)])
                splits = list(((q.get("events") or {}).get("splits") or {}).values())
                c.write_json(f, {"rows": rows, "splits": splits})
            except Exception as e:  # noqa: BLE001
                ok = False
                print("error", tk, interval, repr(e)[:200])
    print("complete" if ok else "incomplete")


def screen_markets():
    meta = books.markets(P["set"])
    return {mid: m for mid, m in meta.items()
            if m.get("ticker") in P["tickers"] and m.get("week_of") in P["weeks"]}


def phase_outcomes() -> None:
    mk = screen_markets()
    eids = sorted({m["event_id"] for m in mk.values()})
    f = WORK / "outcomes.json"
    have = c.read_json(f, {}) or {}
    ok = True
    for eid in eids:
        if str(eid) in have:
            continue
        try:
            ev = c.get(f"{GAMMA}/events/{eid}")
            rows = {}
            for m in ev.get("markets") or []:
                op = m.get("outcomePrices")
                if isinstance(op, str):
                    try:
                        op = json.loads(op)
                    except ValueError:
                        op = None
                rows[str(m.get("id"))] = {"closed": m.get("closed"), "outcomePrices": op,
                                          "uma": m.get("umaResolutionStatus")}
            have[str(eid)] = rows
        except Exception as e:  # noqa: BLE001
            ok = False
            print("error", eid, repr(e)[:200])
    c.write_json(f, have)
    print("events", len(have), "of", len(eids))
    print("complete" if ok and len(have) >= len(eids) else "incomplete")


def yes_payout(outc, eid, mid):
    r = ((outc.get(str(eid)) or {}).get(str(mid)))
    if not r or not r.get("closed"):
        return None
    op = r.get("outcomePrices")
    try:
        y = float(op[0])
    except (TypeError, ValueError, IndexError):
        return None
    if y in (0.0, 0.5, 1.0):
        return y
    return None


def phase_sim() -> None:
    mk = screen_markets()
    outc = c.read_json(WORK / "outcomes.json", {}) or {}
    bars5, closes1d = {}, {}
    for tk in P["tickers"]:
        a = c.read_json(WORK / "yahoo" / f"{tk}_5m.json")
        b = c.read_json(WORK / "yahoo" / f"{tk}_1d.json")
        if not a or not b:
            print("missing yahoo", tk)
            sys.exit(1)
        bars5[tk] = a["rows"]
        closes1d[tk] = [(et_date(r[0]), r[3]) for r in b["rows"]]
    events = defaultdict(list)
    for mid, m in mk.items():
        events[m["event_id"]].append(mid)
    ev_info = {}
    for eid, mids in events.items():
        m0 = mk[mids[0]]
        levels = [float(mk[x]["level"]) for x in mids]
        wk = date.fromisoformat(m0["week_of"])
        ev_info[eid] = {"ticker": m0["ticker"], "week": m0["week_of"], "end": int(m0["end_ts"]),
                        "start": et_ts(wk, P["rth_open"]), "lo": min(levels), "hi": max(levels),
                        "ok": None, "n_pos": 0}
    # bar index helpers
    bar_end = {tk: [r[0] + P["bar_s"] + P["bar_publish_lag_s"] for r in rows] for tk, rows in bars5.items()}

    import bisect

    ext_cache = {}

    def extreme(tk, wk_start, i):
        """(max high, min low) of the ticker's bars with start >= wk_start up to index i."""
        key = (tk, wk_start, i)
        if key not in ext_cache:
            rows = bars5[tk]
            if i < 0 or rows[i][0] < wk_start:
                ext_cache[key] = (-1e18, 1e18)
            else:
                h, lo = extreme(tk, wk_start, i - 1) if i - 1 >= 0 and rows[i - 1][0] >= wk_start else (-1e18, 1e18)
                ext_cache[key] = (max(h, rows[i][1]), min(lo, rows[i][2]))
        return ext_cache[key]

    def ref(tk, ts, wk_start):
        """(last close, week's running high, running low) from bars complete and published before ts."""
        rows, ends = bars5[tk], bar_end[tk]
        i = bisect.bisect_right(ends, ts) - 1
        if i < 0:
            return None
        if ts - (rows[i][0] + P["bar_s"]) > P["bar_max_age_s"]:
            return None
        hi, lo = extreme(tk, wk_start, i)
        return rows[i][3], hi, lo

    vol_cache = {}

    def sigma_d(tk, d):
        key = (tk, d)
        if key in vol_cache:
            return vol_cache[key]
        cl = [x for x in closes1d[tk] if x[0] < d]
        cl = cl[-(P["vol_sessions"] + 1):]
        s = None
        if len(cl) == P["vol_sessions"] + 1:
            rets = [math.log(cl[i + 1][1] / cl[i][1]) for i in range(len(cl) - 1)]
            s = math.sqrt(sum(r * r for r in rets) / len(rets))
        vol_cache[key] = s
        return s

    t_first = min(e["start"] for e in ev_info.values())
    t_last = max(e["end"] for e in ev_info.values())
    pending = {}          # mid -> signal
    has_pos = set()
    positions = []
    info_rows = []        # first decision row per market and ET date
    info_seen = set()
    n_dec = 0
    n_gap = 0
    status = defaultdict(int)
    first_decision = None
    for snap in books.snapshots(P["set"], t_first - 86400 * 3, t_last):
        ts = books.to_ts(snap["ts"])
        ids = (snap.get("batch") or {}).get("ids") or []
        bk = snap["books"]
        for mid in ids:
            mid = int(mid)
            if mid not in mk:
                continue
            m = mk[mid]
            eid = m["event_id"]
            ev = ev_info[eid]
            # 1. a pending signal resolves at the next snapshot that asked for the market
            if mid in pending:
                sg = pending.pop(mid)
                book = bk.get(mid)
                if ts - sg["ts"] > P["fill_max_lag_s"] or ts >= ev["end"] or book is None:
                    status["gone_at_fill"] += 1
                    continue
                if sg["side"] == "YES":
                    lv = [(float(p), float(s)) for p, s in book["asks"]]
                else:
                    lv = [(1.0 - float(p), float(s)) for p, s in book["bids"]]
                lv = sorted(x for x in lv if 0 < x[0] < 1 and x[0] <= sg["ask"] + P["fill_limit_add"] + 1e-9)
                open_cost = sum(q["cost"] for q in positions if q["release"] > ts)
                budget = min(P["stake_usd"], P["bank_usd"] - open_cost)
                shares, cost, scost, gross = 0, 0.0, 0.0, 0.0
                for p, s in lv:
                    unit = p + fee_per_share(p, m.get("fee_schedule"))
                    n = int(min(s, (budget - cost) / unit)) if budget - cost > 0 else 0
                    if n <= 0:
                        break
                    ps = min(p + P["stress_add"], 0.999)
                    shares += n
                    cost += n * unit
                    gross += n * p
                    scost += n * (ps + fee_per_share(ps, m.get("fee_schedule")))
                if shares < P["min_shares"]:
                    status["cap" if budget < P["stake_usd"] else "gone_at_fill"] += 1
                    continue
                has_pos.add(mid)
                ev["n_pos"] += 1
                positions.append({"mid": mid, "event": eid, "ticker": ev["ticker"], "week": ev["week"],
                                  "direction": m["direction"], "level": float(m["level"]), "side": sg["side"],
                                  "decision_ts": sg["ts"], "fill_ts": ts, "dec_ask": sg["ask"], "dec_mid": sg["mid"],
                                  "p_touch": sg["p"], "edge": sg["edge"], "shares": shares, "cost": cost,
                                  "gross": gross, "stress_cost": scost,
                                  "release": ev["end"] + P["release_after_end_s"]})
                status["filled"] += 1
                continue
            # 2. a new decision
            if mid in has_pos or not decision_ok(ts) or ts >= ev["end"] or ts < ev["start"]:
                continue
            book = bk.get(mid)
            if book is None:
                continue
            r = ref(ev["ticker"], ts, ev["start"])
            if r is None:
                continue
            S, run_hi, run_lo = r
            if ev["ok"] is None:
                ev["ok"] = ev["lo"] <= S <= ev["hi"]
            if not ev["ok"]:
                continue
            L = float(m["level"])
            if m["direction"] == "up":
                if run_hi >= L:
                    continue
                x = math.log(L / S)
            else:
                if run_lo <= L:
                    continue
                x = math.log(S / L)
            if x <= 0:
                continue
            sd = sigma_d(ev["ticker"], et_date(ts))
            R = rth_minutes(ts, ev["end"])
            if sd is None or R <= 0:
                continue
            V = sd * sd * R / P["rth_minutes_per_day"]
            z = x / math.sqrt(V)
            p_touch = min(1.0, 2.0 * (1.0 - phi(z)))
            p_close = 1.0 - phi(z)
            bids, asks = book["bids"], book["asks"]
            a_yes = float(asks[0][0]) if asks else None
            b_yes = float(bids[0][0]) if bids else None
            a_no = (1.0 - b_yes) if b_yes is not None else None
            n_dec += 1
            if first_decision is None:
                first_decision = ts
            midp = (a_yes + b_yes) / 2.0 if (a_yes is not None and b_yes is not None) else None
            if midp is not None:
                if abs(p_touch - midp) >= P["signal_edge_min"]:
                    n_gap += 1
                key = (mid, et_date(ts).isoformat())
                if key not in info_seen:
                    info_seen.add(key)
                    info_rows.append({"mid": mid, "event": eid, "week": ev["week"], "midp": midp,
                                      "p_touch": p_touch, "p_close": p_close})
            if ev["n_pos"] + sum(1 for q in pending.values() if q["event"] == eid) >= P["max_positions_per_event"]:
                continue
            best = None
            for side, a in (("YES", a_yes), ("NO", a_no)):
                if a is None or not (P["band_lo"] <= a <= P["band_hi"]):
                    continue
                pw = p_touch if side == "YES" else 1.0 - p_touch
                edge = pw - a - fee_per_share(a, m.get("fee_schedule"))
                if edge >= P["signal_edge_min"] and (best is None or edge > best["edge"]):
                    best = {"side": side, "ask": a, "edge": edge}
            if best:
                status["signals"] += 1
                pending[mid] = {"ts": ts, "event": eid, "mid": midp, "p": p_touch, **best}
    # settlement
    unresolved = 0
    ev_pnl = defaultdict(float)
    ev_spnl = defaultdict(float)
    ev_week = {}
    nf_pnl = 0.0
    signed = []
    signed_ev = defaultdict(list)
    for q in positions:
        y = yes_payout(outc, q["event"], q["mid"])
        if y is None:
            unresolved += 1
            q["payout"] = None
            continue
        pay = y if q["side"] == "YES" else 1.0 - y
        q["payout"] = pay
        q["pnl"] = q["shares"] * pay - q["cost"]
        q["stress_pnl"] = q["shares"] * pay - q["stress_cost"]
        ev_pnl[q["event"]] += q["pnl"]
        ev_spnl[q["event"]] += q["stress_pnl"]
        ev_week[q["event"]] = q["week"]
        nf_pnl += q["shares"] * pay - q["gross"]
        if q["dec_mid"] is not None:
            side_mid = q["dec_mid"] if q["side"] == "YES" else 1.0 - q["dec_mid"]
            signed_ev[q["event"]].append(pay - side_mid)
            signed.append(pay - side_mid)
    evs = sorted(ev_pnl)
    xs = [ev_pnl[e] for e in evs]
    m_ev, t_ev = mean_t(xs)
    tot = sum(xs)
    stot = sum(ev_spnl[e] for e in evs)
    days = ((t_last - first_decision) / 86400.0) if first_decision else 1.0
    bank = P["bank_usd"]

    def pct(v):
        return 100.0 * v * (P["month_days"] / days) / bank

    wk_pnl = defaultdict(float)
    for e in evs:
        wk_pnl[ev_week[e]] += ev_pnl[e]
    best_cut = max([0.0] + xs + list(wk_pnl.values()))
    try:
        t_wk = c.clustered_t(xs, [ev_week[e] for e in evs])[1]
    except Exception:  # noqa: BLE001
        t_wk = None
    # information: calibration of the midpoint against outcomes, and touch vs close fit
    cal = defaultdict(list)
    mae_t, mae_c, n_info = 0.0, 0.0, 0
    for r in info_rows:
        y = yes_payout(outc, r["event"], r["mid"])
        mae_t += abs(r["midp"] - r["p_touch"])
        mae_c += abs(r["midp"] - r["p_close"])
        n_info += 1
        if y is None:
            continue
        gap = r["p_touch"] - r["midp"]
        band = "model_above_8c" if gap >= 0.08 else ("model_below_8c" if gap <= -0.08 else "within_8c")
        cal[band].append(y - r["midp"])
    cal_out = {k: {"n": len(v), "mean_outcome_minus_mid": (sum(v) / len(v)) if v else None,
                   "t": mean_t(v)[1]} for k, v in cal.items()}
    signed_ev_means = [sum(v) / len(v) for v in signed_ev.values() if v]
    by_side = defaultdict(float)
    by_dir = defaultdict(float)
    for q in positions:
        if q.get("payout") is not None:
            by_side[q["side"]] += q["pnl"]
            by_dir[q["direction"]] += q["pnl"]
    max_open = 0.0
    for q in positions:
        o = sum(z["cost"] for z in positions if z["fill_ts"] <= q["fill_ts"] < z["release"])
        max_open = max(max_open, o)
    metrics = {
        "units": len(evs),
        "t": round(t_ev, 4) if t_ev is not None else 0.0,
        "pct_month": round(pct(tot), 4),
        "stress_pct_month": round(pct(stot), 4),
        "pct_month_without_best": round(pct(tot - best_cut), 4),
        "unresolved_positions": unresolved,
        "usd_month": round(tot * P["month_days"] / days, 2),
        "bank_usd": bank,
        "net_usd": round(tot, 2),
        "stress_net_usd": round(stot, 2),
        "net_before_fees_usd": round(nf_pnl, 2),
        "positions": sum(1 for q in positions if q.get("payout") is not None),
        "days": round(days, 3),
        "mean_event_pnl_usd": round(m_ev, 4) if m_ev is not None else None,
        "t_clustered_by_week": round(t_wk, 4) if t_wk is not None else None,
        "staked_usd": round(sum(q["cost"] for q in positions), 2),
        "max_open_usd": round(max_open, 2),
        "decisions": n_dec,
        "gap_share_8c": round(n_gap / max(1, n_dec), 4),
        "side_signed_outcome_minus_mid": round(sum(signed) / len(signed), 4) if signed else None,
        "side_signed_t_by_event": mean_t(signed_ev_means)[1],
        "mae_mid_vs_touch_model": round(mae_t / max(1, n_info), 4),
        "mae_mid_vs_close_model": round(mae_c / max(1, n_info), 4),
    }
    res = {"metrics": metrics, "status": dict(status), "calibration": cal_out,
           "pnl_by_week": {k: round(v, 2) for k, v in wk_pnl.items()},
           "pnl_by_side": {k: round(v, 2) for k, v in by_side.items()},
           "pnl_by_direction": {k: round(v, 2) for k, v in by_dir.items()},
           "events_excluded_range": sorted(str(e) for e, v in ev_info.items() if v["ok"] is False),
           "events_total": len(ev_info)}
    c.write_json(WORK / "positions.json", positions)
    c.write_json(HERE / "results.json", res)
    print(json.dumps(res, indent=1))


if __name__ == "__main__":
    {"yahoo": phase_yahoo, "outcomes": phase_outcomes, "sim": phase_sim}[sys.argv[1]]()
