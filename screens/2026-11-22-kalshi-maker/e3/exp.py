"""E3: Kalshi sports games, the favourite side as a maker (family K). Every full hour before a game, a paper bid rests
on the expensive side of each game market. It fills only when a later public trade prints strictly through it (a
taker selling that side below the bid), and the position is held to the result. Rules: protocol.md.

Everything is replayed from Kalshi's public tape, so ticks 2-10 h apart catch up every hour since the last one: the
quote at decision hour t is the last 1-minute candle ending at or before t, and fills come only from trades in
(t, t + 1 h]. An hour is processed once its fill window has closed and `process_lag_minutes` have passed."""
from __future__ import annotations

import math
from collections import Counter
from datetime import timedelta

K = "https://api.elections.kalshi.com/trade-api/v2"
H = 3600
EPS = 1e-9


def ts(c, s) -> int:
    return int(c.parse(s).timestamp())


def first_by_key(rows: list[dict]) -> dict:
    out: dict = {}
    for r in rows:
        out.setdefault(r["key"], r)
    return out


# ---------- data (Kalshi public API, keyless; probes in screens/2026-11-22-kalshi-maker/) ----------

def list_markets(c, series: str, min_close: int) -> list[dict]:
    """Every market of a series whose close time is at or after min_close, in any status."""
    out, cursor = [], None
    for _ in range(50):
        q = {"series_ticker": series, "limit": 1000, "min_close_ts": min_close}
        if cursor:
            q["cursor"] = cursor
        r = c.get(f"{K}/markets", **q)
        ms = r.get("markets", [])
        out += ms
        cursor = r.get("cursor")
        if not cursor or not ms:
            break
    return out


def get_candles(c, series: str, ticker: str, a: int, b: int) -> list[list]:
    """1-minute candles ending in [a, b]: [end_ts, yes_bid_close, yes_ask_close], oldest first."""
    if b < a:
        return []
    cs = c.get(f"{K}/series/{series}/markets/{ticker}/candlesticks", start_ts=a, end_ts=b,
               period_interval=1).get("candlesticks", [])
    return sorted([x["end_period_ts"], (x.get("yes_bid") or {}).get("close_dollars"),
                   (x.get("yes_ask") or {}).get("close_dollars")] for x in cs)


def get_trades(c, ticker: str, a: int, b: int, max_pages: int) -> list[list]:
    """Non-block trades with a ≤ time ≤ b: [ts, taker_side, yes_price, contracts], oldest first."""
    out, cursor = [], None
    for _ in range(max_pages):
        q = {"ticker": ticker, "limit": 1000, "min_ts": a, "max_ts": b}
        if cursor:
            q["cursor"] = cursor
        r = c.get(f"{K}/markets/trades", **q)
        for t in r.get("trades", []):
            if not t.get("is_block_trade"):
                out.append([ts(c, t["created_time"]), t["taker_side"], float(t["yes_price_dollars"]),
                            float(t["count_fp"])])
        cursor = r.get("cursor")
        if not cursor or not r.get("trades"):
            return sorted(out)
    raise RuntimeError(f"{ticker}: more than {max_pages} pages of trades in one window")


# ---------- the rule (protocol.md, Rules) ----------

def quote_at(candles: list, t: int):
    """YES bid and ask from the last candle ending at or before t; None if missing or not a two-sided book."""
    best = None
    lo, hi = 0, len(candles) - 1
    while lo <= hi:
        mid = (lo + hi) // 2
        if candles[mid][0] <= t:
            best, lo = mid, mid + 1
        else:
            hi = mid - 1
    if best is None or candles[best][1] is None or candles[best][2] is None:
        return None
    yb, ya = float(candles[best][1]), float(candles[best][2])
    if yb <= 0 or ya >= 1 or ya <= yb:
        return None
    return yb, ya


def side_quote(yb: float, ya: float):
    if (yb + ya) / 2 >= 0.5:
        return "yes", yb, ya
    return "no", round(1 - ya, 4), round(1 - yb, 4)


def decision_hours(e: int, p: dict) -> range:
    """Full hours t with E − first_h < t ≤ E − cutoff_h (E = the market's occurrence_datetime, the game's expected end)."""
    return range(((e - p["first_decision_hours"] * H) // H + 1) * H, e - p["cutoff_hours"] * H + 1, H)


def try_fill(d: dict, t: int, p: dict):
    """The order at decision hour t in one market, and its trade-through fill in (t, min(t + 1 h, E − cutoff)]."""
    m, e = d["m"], d["e"]
    if t < d["open"] or t > d["close"]:
        return None, None
    q = quote_at(d["candles"], t)
    if not q:
        return None, None
    s, bs, as_ = side_quote(*q)
    if not (p["band_lo"] - EPS <= bs <= p["band_hi"] + EPS):
        return None, None
    b = round(min(bs + p["improve"], as_ - p["improve"]), 4)
    order = {"t": t, "ticker": m["ticker"], "side": s, "bid": b, "best_bid": bs, "ask": as_}
    need, got, first = p["stake_usd"] / b, 0.0, None
    stop = min(t + H, e - p["cutoff_hours"] * H)
    for tt, tside, yp, cnt in d["trades"]:
        if tt <= t:
            continue
        if tt > stop:
            break
        sp = yp if s == "yes" else round(1 - yp, 4)
        if tside != s and sp < b - EPS:
            got += cnt
            first = first or tt
            if got >= need - EPS:
                break
    if got <= 0:
        return order, None
    return order, {"first": first, "n": min(got, need)}


# ---------- stage ----------

def stage_window(ctx):
    """[start, end) of the current stage: registration, or `confirm_start` in the registry for a confirming stage.
    Test mode simulates the forward start `test_hours_back` hours before the first test run, so the code path runs."""
    c, p = ctx.c, ctx.params
    if ctx.registered_at is None:
        meta = c.read_json(ctx.state / "stage.json")
        if not meta.get("start"):
            meta = {"start": c.iso(ctx.now - timedelta(hours=p["test_hours_back"]))}
            c.write_json(ctx.state / "stage.json", meta)
        start = c.parse(meta["start"])
    else:
        reg = c.read_json(c.LAB / "registry.json", {"experiments": []})
        e = next((x for x in reg.get("experiments", []) if x["id"] == ctx.id), {})
        start = c.parse(e["confirm_start"]) if e.get("confirm_start") else ctx.registered_at
    return start, start + timedelta(days=p["forward_days"])


def close_path(ctx, start):
    return ctx.state / f"close-{ctx.c.iso(start).replace(':', '')}.json"


def fee_of(rate: float, n: float, px: float) -> float:
    return rate * n * px * (1 - px)


def payout_yes(m: dict) -> float | None:
    """$ per YES contract once Kalshi has a result; None while undetermined."""
    r = m.get("result")
    if r == "yes":
        return 1.0
    if r == "no":
        return 0.0
    if m.get("status") in ("settled", "finalized") and m.get("settlement_value_dollars") not in (None, ""):
        return float(m["settlement_value_dollars"])
    return None


# ---------- the experiment ----------

def step(ctx) -> dict:
    c, p, now = ctx.c, ctx.params, ctx.now
    start, end = stage_window(ctx)
    pos = first_by_key(c.read_jsonl(ctx.state / "positions.jsonl"))
    done = first_by_key(c.read_jsonl(ctx.state / "settled.jsonl"))
    marks = c.read_json(ctx.state / "marks.json", {})
    out: dict = {}
    # 1) settle or mark every open position (a stage's result is frozen at its close)
    new = []
    for k, x in pos.items():
        if k in done:
            continue
        m = c.get(f"{K}/markets/{x['ticker']}").get("market", {})
        py = payout_yes(m)
        if py is not None:
            pay = py if x["side"] == "yes" else 1 - py
            row = {"key": k, "at": c.iso(now), "payout_per_contract": pay}
            new.append(row)
            done[k] = row
        else:
            bid = m.get("yes_bid_dollars") if x["side"] == "yes" else m.get("no_bid_dollars")
            if bid not in (None, ""):
                marks[k] = {"bid": float(bid), "at": c.iso(now)}
    if new:
        c.append_jsonl(ctx.state / "settled.jsonl", new)
    c.write_json(ctx.state / "marks.json", marks)
    out["settled"] = len(new)
    # 2) the stage closes once, at the first tick at or after its end
    if now >= end:
        if not close_path(ctx, start).exists():
            c.write_json(close_path(ctx, start), {"at": c.iso(now), "marks": marks})
            out["closed_stage"] = c.iso(start)
        return {**out, "note": "stage over: settling only"}
    # 3) the weekly early-stop tests, once per checkpoint day (protocol.md, Early stop)
    cp = checkpoint(ctx, start, end, pos, done, marks)
    if cp:
        out["checkpoint"] = cp
    # 4) catch up every decision hour whose fill window has closed
    cur = c.read_json(ctx.state / "cursor.json")
    first_h = (int(start.timestamp()) // H + 1) * H
    nxt = int(cur["next"]) if cur.get("stage") == c.iso(start) else first_h
    last = (int(now.timestamp()) - H - p["process_lag_minutes"] * 60) // H * H
    last = min(last, (int(end.timestamp()) - 1) // H * H)
    if last < nxt:
        return {**out, "processed_hours": 0, "note": "no complete hour yet"}
    last = min(last, nxt + (p["max_catchup_hours"] - 1) * H)     # ops guard: a long backlog is caught up oldest
    hours = list(range(nxt, last + 1, H))                         # first over several ticks; no hour is skipped
    lo, hi = hours[0], hours[-1]
    have_ev = {x["event"] for x in pos.values()}
    markets, n = [], Counter()
    for s in p["series"]:
        for m in list_markets(c, s, lo - p["cutoff_hours"] * H):
            if not m.get("occurrence_datetime") or not m.get("open_time") or not m.get("close_time"):
                continue
            e = ts(c, m["occurrence_datetime"])
            a = max(lo, ts(c, m["open_time"]), e - p["first_decision_hours"] * H + 1)
            b = min(hi, ts(c, m["close_time"]), e - p["cutoff_hours"] * H)
            if a <= b and m["event_ticker"] not in have_ev:
                markets.append({"m": m, "series": s, "e": e, "open": ts(c, m["open_time"]),
                                "close": ts(c, m["close_time"])})
    n["markets"] = len(markets)
    by_ev: dict[str, list] = {}
    for d in markets:
        e = d["e"]
        d["candles"] = get_candles(c, d["series"], d["m"]["ticker"], max(d["open"], e - p["data_from_hours"] * H),
                                   min(hi, e - p["cutoff_hours"] * H))
        d["trades"] = get_trades(c, d["m"]["ticker"], lo, min(hi + H, e - p["cutoff_hours"] * H), p["max_trade_pages"])
        by_ev.setdefault(d["m"]["event_ticker"], []).append(d)
    rows = []
    for t in hours:
        for ev in sorted(by_ev):
            if ev in have_ev:
                continue
            best = None
            for d in sorted(by_ev[ev], key=lambda x: x["m"]["ticker"]):
                if t not in decision_hours(d["e"], p):
                    continue
                order, fill = try_fill(d, t, p)
                if order:
                    n["orders"] += 1
                if fill and (best is None or fill["first"] < best[2]["first"]):
                    best = (d, order, fill)
            if not best:
                continue
            d, o, f = best
            nb, b = f["n"], o["bid"]
            nc = p["stake_usd"] / o["ask"]
            rows.append({"key": ev, "event": ev, "at": c.iso(f["first"]), "decided": c.iso(t), "ticker": o["ticker"],
                         "series": d["series"], "side": o["side"], "price": b, "contracts": round(nb, 6),
                         "cost": round(nb * b, 6), "fee": round(fee_of(p["maker_fee_rate"], nb, b), 6),
                         "best_bid": o["best_bid"], "ask": o["ask"], "end": c.iso(d["e"]),
                         "ctrl_contracts": round(nc, 6), "ctrl_cost": round(nc * o["ask"], 6),
                         "ctrl_fee": round(fee_of(p["taker_fee_rate"], nc, o["ask"]), 6)})
            have_ev.add(ev)
            marks[ev] = {"bid": o["best_bid"], "at": c.iso(now)}
            n["filled"] += 1
    if rows:
        c.append_jsonl(ctx.state / "positions.jsonl", rows)
    c.write_json(ctx.state / "marks.json", marks)
    c.write_json(ctx.state / "cursor.json", {"stage": c.iso(start), "next": hi + H, "at": c.iso(now)})
    c.append_jsonl(ctx.state / "ticks.jsonl", {"at": c.iso(now), "hours": [c.iso(lo), c.iso(hi)], **n,
                                               "settled": len(new)})
    return {**out, "processed_hours": len(hours), "through": c.iso(hi), **n}


# ---------- the book ----------

def stress_fee(x: dict, p: dict) -> float:
    """Stress cost: the maker fee rounded up to the whole cent, plus 1¢ a contract."""
    return math.ceil(x["fee"] * 100 - 1e-9) / 100 + p["stress_extra_per_contract"] * x["contracts"]


def tally(c, p: dict, mine: list[dict], done: dict, marks: dict, cut) -> dict:
    T = {"pnl": {}, "ctrl": 0.0, "stress": 0.0, "res_r": [], "res_ctrl_r": [], "wins": [], "fills": [],
         "by_series": Counter(), "n_res": 0, "open_cost": 0.0, "realized": 0.0, "staked": 0.0}
    for x in mine:
        s = done.get(x["key"])
        T["staked"] += x["cost"] + x["fee"]
        if s and (cut is None or c.parse(s["at"]) <= cut):
            pay = s["payout_per_contract"]
            T["n_res"] += 1
            T["res_r"].append((x["contracts"] * pay - x["cost"] - x["fee"]) / (x["cost"] + x["fee"]))
            T["res_ctrl_r"].append((x["ctrl_contracts"] * pay - x["ctrl_cost"] - x["ctrl_fee"])
                                   / (x["ctrl_cost"] + x["ctrl_fee"]))
            T["wins"].append(pay)
            T["fills"].append(x["price"])
            T["realized"] += x["contracts"] * pay - x["cost"] - x["fee"]
        else:
            pay = float((marks.get(x["key"]) or {}).get("bid", x["best_bid"]))
            T["open_cost"] += x["cost"] + x["fee"]
        v = x["contracts"] * pay - x["cost"] - x["fee"]
        T["pnl"][x["key"]] = v
        T["ctrl"] += x["ctrl_contracts"] * pay - x["ctrl_cost"] - x["ctrl_fee"]
        T["by_series"][x["series"]] += v
        T["stress"] += x["contracts"] * pay - x["cost"] - stress_fee(x, p)
    return T


def assess(ctx, start, end, pos: dict, done: dict, marks: dict) -> dict:
    """protocol.md, Early stop. early_pass: every pass condition holds pro-rated to the days elapsed, with the luck
    bar raised by 1.0. futile: the resolved per-dollar mean plus 1.3 standard errors, earned on the open stakes and
    on new stakes at the pace so far for the rest of the stage, still leaves the bank below the stage's money bar."""
    c, p, now = ctx.c, ctx.params, ctx.now
    mine = [x for x in pos.values() if start <= c.parse(x["at"]) < end]
    T = tally(c, p, mine, done, marks, None)
    bank, pnl = p["bank"], T["pnl"]
    el = max((min(now, end) - start).total_seconds() / 86400, 1e-9)
    rem = max((end - now).total_seconds() / 86400, 0.0)
    total = sum(pnl.values())
    best = max(pnl, key=pnl.get) if pnl else None
    net = total / bank
    wo_best = (total - pnl[best]) / bank if best else 0.0
    m, t = c.mean_t(T["res_r"])
    se = (m / t) if (m is not None and t) else None
    n_reg = len(c.read_json(c.LAB / "registry.json", {"experiments": []}).get("experiments", []))
    t_bar = c.luck_bar(n_reg) + p["early_pass_luck_add"]
    money_now = p["money_bar_month"] * el / 30
    early = bool(t is not None and t >= t_bar and net >= money_now and wo_best >= p["wo_best_bar_month"] * el / 30
                 and total > T["ctrl"])
    e_hi = proj = pace = None
    futile = False
    if m is not None and se is not None and T["n_res"] >= p["futility_min_resolved"]:
        e_hi = m + p["futility_z"] * se
        pace = T["staked"] / el
        proj = (T["realized"] + e_hi * (T["open_cost"] + pace * rem)) / bank
        futile = proj < p["money_bar_month"] * p["forward_days"] / 30
    return {"elapsed_days": round(el, 3), "net_pct": net, "net_wo_best_pct": wo_best, "control_net_pct": T["ctrl"] / bank,
            "t": t, "t_bar_early": t_bar, "money_bar_now": money_now, "resolved": T["n_res"],
            "mean_per_usd": m, "se_per_usd": se, "optimistic_per_usd": e_hi, "staked_per_day": pace,
            "projected_end_net_pct": proj, "early_pass": early, "futile": futile}


def checkpoint(ctx, start, end, pos: dict, done: dict, marks: dict) -> dict | None:
    """Record the early-stop tests once per checkpoint day of this stage (keys: stage start, day)."""
    c, p = ctx.c, ctx.params
    el = (ctx.now - start).total_seconds() / 86400
    f = ctx.state / "checkpoints.jsonl"
    have = {(r.get("stage"), r.get("day")) for r in c.read_jsonl(f)}
    due = [k for k in p["checkpoint_days"] if el >= k and (c.iso(start), k) not in have]
    if not due:
        return None
    a = assess(ctx, start, end, pos, done, marks)
    c.append_jsonl(f, [{"stage": c.iso(start), "day": k, "at": c.iso(ctx.now), **a} for k in due])
    return {"days": due, "early_pass": a["early_pass"], "futile": a["futile"]}


def metrics(ctx) -> dict:
    c, p, now = ctx.c, ctx.params, ctx.now
    start, end = stage_window(ctx)
    pos = first_by_key(c.read_jsonl(ctx.state / "positions.jsonl"))
    done = first_by_key(c.read_jsonl(ctx.state / "settled.jsonl"))
    close = c.read_json(close_path(ctx, start))
    cut = c.parse(close["at"]) if close.get("at") else None
    marks = close.get("marks") if close.get("at") else c.read_json(ctx.state / "marks.json", {})
    mine = [x for x in pos.values() if start <= c.parse(x["at"]) < end]
    T = tally(c, p, mine, done, marks, cut)
    bank, pnl = p["bank"], T["pnl"]
    total = sum(pnl.values())
    net = total / bank if mine else None
    best = max(pnl, key=pnl.get) if pnl else None
    _, t = c.mean_t(T["res_r"])
    _, t_ctrl = c.mean_t(T["res_ctrl_r"])
    _, t_diff = c.mean_t([a - b for a, b in zip(T["res_r"], T["res_ctrl_r"])])
    el = (min(now, cut or now, end) - start).total_seconds() / 86400
    day = max(0, int(el))
    win = sum(T["wins"]) / len(T["wins"]) if T["wins"] else None
    fill = sum(T["fills"]) / len(T["fills"]) if T["fills"] else None
    flags = []
    if day >= p["falsifier_day"] and T["n_res"] >= p["falsifier_min_resolved"] and net is not None and net < 0 \
            and win is not None and win < fill:
        flags.append("falsified")
    cps = [r for r in c.read_jsonl(ctx.state / "checkpoints.jsonl") if r.get("stage") == c.iso(start)]
    last_cp = max(cps, key=lambda r: r["day"]) if cps else None
    if last_cp and last_cp.get("early_pass"):
        flags.append("early_pass")
    if last_cp and last_cp.get("futile"):
        flags.append("futile")
    if now >= end:
        flags.append("end")
    if len(c.read_jsonl(ctx.state / "positions.jsonl")) != len(pos) or \
            len(c.read_jsonl(ctx.state / "settled.jsonl")) != len(done):
        flags.append("duplicate_rows")
    if mine:
        head = (f"{net:+.2%} за {day}/{p['forward_days']} дн; ставок {len(mine)}, решено {T['n_res']}"
                + (f", выигр. {win:.0%} при цене {fill:.0%}" if T["wins"] else ""))
    else:
        head = f"старт {c.iso(start)[:10]}; ставок пока нет"
    n_reg = len(c.read_json(c.LAB / "registry.json", {"experiments": []}).get("experiments", []))
    return {"headline": head[:70], "day": day, "days": p["forward_days"], "units": T["n_res"],
            "net_pct": net, "monthly_pct": (net * 30 / el) if (net is not None and el >= 1) else None,
            "control_net_pct": T["ctrl"] / bank if mine else None, "t": t, "t_control_vs_zero": t_ctrl,
            "t_vs_control": t_diff, "luck_bar_now": c.luck_bar(n_reg),
            "net_stress_pct": T["stress"] / bank if mine else None,
            "net_wo_best_pct": (total - pnl[best]) / bank if best else None, "best_event": best,
            "pnl_by_series": {k: round(v, 2) for k, v in T["by_series"].items()},
            "positions": len(mine), "resolved": T["n_res"], "win_rate": win, "mean_fill": fill,
            "calibration_gap": (win - fill) if T["wins"] else None, "open_usd": round(T["open_cost"], 2),
            "staked_usd": round(T["staked"], 2), "checkpoint": last_cp, "stage_start": c.iso(start),
            "stage_end": c.iso(end), "closed_at": close.get("at"), "dev": c.read_json(ctx.dir / "dev.json"),
            "flags": flags}
