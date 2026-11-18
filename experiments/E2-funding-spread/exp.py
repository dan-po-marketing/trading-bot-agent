"""E2: end-game favourites on Polymarket (map family E). Rules: protocol.md; numbers: params.json.

Each lab tick: (1) settle open positions from the CLOB's winner flags (50-50 fallback via gamma), marking the rest at
their best bid; (2) buy $10 of every binary market's favourite whose best ask is 0.90-0.98, ending within 48 h, with
lifetime volume >= $1,000 at that moment, walking the visible asks. Control: cash. Order books are live-only, so
each decision uses what is visible at the tick and is recorded with its time. State is append-only rows keyed by the
market id; cash and holdings are derived from them, so a rerun or a crash between writes cannot double-count."""
from __future__ import annotations

import json
import math
from collections import Counter
from datetime import timedelta

GAMMA, CLOB = "https://gamma-api.polymarket.com", "https://clob.polymarket.com"
EPS = 1e-9


def jl(x):
    """gamma sends lists and dicts as JSON strings."""
    if isinstance(x, str):
        try:
            return json.loads(x)
        except json.JSONDecodeError:
            return None
    return x


def ts(c, s: str):
    """gamma times look like '2026-11-16 06:09:52.95396+00' or ISO; seconds precision is enough here."""
    return c.parse(str(s).replace("T", " ")[:19].replace(" ", "T") + "Z")


def first_by_key(rows: list[dict]) -> dict:
    out = {}
    for r in rows:
        out.setdefault(r["key"], r)
    return out


# ---------- data ----------

def candidates(c, p, now) -> tuple[list[dict], bool]:
    """Open markets ending in (now, now + 48 h] with lifetime volume >= the minimum, as gamma shows them now."""
    import urllib.error
    q = {"closed": "false", "limit": 100, "end_date_min": c.iso(now), "volume_num_min": p["min_volume_usd"],
         "end_date_max": c.iso(now + timedelta(hours=p["max_hours_to_end"]))}
    out, truncated = {}, True
    for page in range(p["max_listing_pages"]):
        try:
            rows = c.get(f"{GAMMA}/markets", offset=page * 100, **q)
        except urllib.error.HTTPError as e:
            if e.code == 422 and page > 0:            # gamma refuses deep offsets: keep what was listed, flag it
                break
            raise
        for r in rows:
            out[str(r["id"])] = r
        if len(rows) < 100:
            truncated = False
            break
    return list(out.values()), truncated


def book(c, token: str) -> tuple[list, list, float]:
    """Visible asks (lowest first), bids (highest first) and the minimum order size, in shares."""
    b = c.get(f"{CLOB}/book", token_id=token)
    asks = sorted((float(a["price"]), float(a["size"])) for a in b.get("asks") or [])
    bids = sorted(((float(x["price"]), float(x["size"])) for x in b.get("bids") or []), reverse=True)
    return asks, bids, float(b.get("min_order_size") or 0)


def walk(asks: list, stake: float, max_px: float) -> tuple[float, float] | None:
    """Buy `stake` dollars from the asks priced <= max_px, lowest first: (shares, cost), or None if they hold less."""
    shares = cost = 0.0
    for px, size in asks:
        if px > max_px + EPS:
            break
        take = min(size, (stake - cost) / px)
        shares += take
        cost += take * px
        if cost >= stake - 1e-6:
            return shares, cost
    return None


def fee(shares: float, px: float, sched, enabled, default_rate: float) -> float:
    """Taker fee in USDC: shares x rate x (p (1 - p))^exponent, from the market's own feeSchedule."""
    if enabled is False:
        return 0.0
    sched = jl(sched) if isinstance(sched, str) else sched
    sched = sched if isinstance(sched, dict) else {}
    rate = float(sched.get("rate", default_rate) if sched.get("rate") is not None else default_rate)
    expo = float(sched.get("exponent", 1) if sched.get("exponent") is not None else 1)
    return shares * rate * (px * (1 - px)) ** expo


def resolve(c, pos: dict, p: dict, now) -> tuple[float | None, float | None]:
    """(payout per share, or None while unresolved; best bid for the mark, or None if no book)."""
    m = c.get(f"{CLOB}/markets/{pos['condition']}")
    toks = m.get("tokens") or []
    if any(t.get("winner") for t in toks):
        won = any(t.get("winner") and str(t.get("token_id")) == pos["token"] for t in toks)
        return (1.0 if won else 0.0), None
    if m.get("closed"):                                # 50-50 fallback: gamma shows 0.5/0.5 for 24 h after closing
        g = c.get(f"{GAMMA}/markets", id=pos["key"], closed="true")
        if g:
            px = [float(v) for v in (jl(g[0].get("outcomePrices")) or [])]
            ct = g[0].get("closedTime")
            if len(px) == 2 and all(abs(v - 0.5) < 1e-9 for v in px) and ct and \
                    now - ts(c, ct) >= timedelta(hours=p["settle_fallback_hours"]):
                return 0.5, None
    try:
        _, bids, _ = book(c, pos["token"])
    except Exception:  # noqa: BLE001  (closed markets have no book: keep the last mark)
        return None, None
    return None, (bids[0][0] if bids else 0.0)


# ---------- stage ----------

def stage_window(ctx):
    """[start, end) of the current stage: registration, or `confirm_start` in the registry for a confirming stage.
    Test mode simulates the forward start as the first test run."""
    c, p = ctx.c, ctx.params
    if ctx.registered_at is None:
        meta = c.read_json(ctx.state / "stage.json")
        if not meta.get("start"):
            meta = {"start": c.iso(ctx.now)}
            c.write_json(ctx.state / "stage.json", meta)
        start = c.parse(meta["start"])
    else:
        reg = c.read_json(c.LAB / "registry.json", {"experiments": []})
        e = next((x for x in reg.get("experiments", []) if x["id"] == ctx.id), {})
        start = c.parse(e["confirm_start"]) if e.get("confirm_start") else ctx.registered_at
    return start, start + timedelta(days=p["forward_days"])


def close_path(ctx, start):
    return ctx.state / f"close-{ctx.c.iso(start).replace(':', '')}.json"


def stage_cash(c, p, pos: dict, done: dict, start, end) -> float:
    mine = [x for x in pos.values() if start <= c.parse(x["at"]) < end]
    return p["bank"] - sum(x["cost"] + x["fee"] for x in mine) + sum(done[x["key"]]["payout"] for x in mine
                                                                       if x["key"] in done)


# ---------- the experiment ----------

def step(ctx) -> dict:
    c, p, now = ctx.c, ctx.params, ctx.now
    start, end = stage_window(ctx)
    pos = first_by_key(c.read_jsonl(ctx.state / "positions.jsonl"))
    done = first_by_key(c.read_jsonl(ctx.state / "settled.jsonl"))
    marks = c.read_json(ctx.state / "marks.json", {})
    calls = errors = 0
    # 1) settle or mark every open position (all stages; a stage's result is frozen at its close)
    new = []
    for k, x in pos.items():
        if k in done:
            continue
        calls += 1
        try:
            pay, bid = resolve(c, x, p, now)
        except Exception:  # noqa: BLE001
            errors += 1
            continue
        if pay is not None:
            row = {"key": k, "at": c.iso(now), "payout_per_share": pay, "payout": round(pay * x["shares"], 6)}
            new.append(row)
            done[k] = row
        elif bid is not None:
            marks[k] = {"bid": bid, "at": c.iso(now)}
    if new:
        c.append_jsonl(ctx.state / "settled.jsonl", new)
    out = {"settled": len(new)}
    # 2) the stage closes once, at the first tick at or after its end
    if now >= end:
        c.write_json(ctx.state / "marks.json", marks)
        if not close_path(ctx, start).exists():
            c.write_json(close_path(ctx, start), {"at": c.iso(now), "marks": marks})
            out["closed_stage"] = c.iso(start)
        c.append_jsonl(ctx.state / "ticks.jsonl", {"at": c.iso(now), "stage_over": True, **out, "errors": errors})
        return {**out, "note": "stage over: settling only"}
    # 3) buy
    cash = stage_cash(c, p, pos, done, start, end)
    ev_usd: dict[str, float] = {}
    for x in pos.values():
        if start <= c.parse(x["at"]) < end:
            ev_usd[x["event"]] = ev_usd.get(x["event"], 0.0) + p["stake_usd"]
    ms, truncated = candidates(c, p, now)
    ms.sort(key=lambda m: (str(m.get("endDate") or ""), str(m["id"])))
    n = Counter()
    rows = []
    for m in ms:
        k = str(m["id"])
        outs, prices, toks = jl(m.get("outcomes")) or [], jl(m.get("outcomePrices")) or [], jl(m.get("clobTokenIds")) or []
        if k in pos or len(outs) != 2 or len(prices) != 2 or len(toks) != 2:
            continue
        if not m.get("enableOrderBook") or not m.get("acceptingOrders") or not m.get("endDate") \
                or not m.get("conditionId"):          # without a condition id the position could never settle
            continue
        end_t = c.parse(m["endDate"])
        vol = float(m.get("volumeNum") or 0)
        if not (now < end_t <= now + timedelta(hours=p["max_hours_to_end"])) or vol < p["min_volume_usd"]:
            continue
        px = [float(v) for v in prices]
        i = 0 if px[0] >= px[1] else 1
        if px[i] < p["prefilter_lo"]:
            continue
        n["prefiltered"] += 1
        ev = str(((m.get("events") or [{}])[0] or {}).get("id"))
        if ev_usd.get(ev, 0.0) + p["stake_usd"] > p["max_event_usd"] + EPS:
            n["event_cap"] += 1
            continue
        calls += 1
        try:
            asks, bids, min_size = book(c, str(toks[i]))
        except Exception:  # noqa: BLE001
            errors += 1
            continue
        if not asks or not (p["band_lo"] - EPS <= asks[0][0] <= p["band_hi"] + EPS):
            continue
        n["in_band"] += 1
        a = asks[0][0]
        if not bids or a - bids[0][0] > p["max_spread"] + EPS:
            n["wide"] += 1
            continue
        fill = walk(asks, p["stake_usd"], a + p["max_ask_walk"])
        if fill is None or fill[0] < min_size:
            n["thin"] += 1
            continue
        shares, cost = fill
        vwap = cost / shares
        f = fee(shares, vwap, m.get("feeSchedule"), m.get("feesEnabled"), p["default_fee_rate"])
        if cash < cost + f - EPS:
            n["no_cash"] += 1
            continue
        row = {"key": k, "at": c.iso(now), "event": ev, "condition": m.get("conditionId"), "token": str(toks[i]),
               "outcome": outs[i], "slug": m.get("slug"), "end": c.iso(end_t),
               "hours_to_end": round((end_t - now).total_seconds() / 3600, 2), "volume": round(vol, 2),
               "fee_type": m.get("feeType"), "ask": a, "bid": bids[0][0] if bids else 0.0, "fill": round(vwap, 6),
               "shares": round(shares, 6), "cost": round(cost, 6), "fee": round(f, 6),
               "fee_stress": round(shares * p["stress_fee_rate"] * vwap * (1 - vwap), 6),
               "extra_stress": round(shares * p["stress_extra_per_share"], 6)}
        rows.append(row)
        pos[k] = row
        marks[k] = {"bid": row["bid"], "at": c.iso(now)}
        cash -= cost + f
        ev_usd[ev] = ev_usd.get(ev, 0.0) + p["stake_usd"]
        n["bought"] += 1
    if rows:
        c.append_jsonl(ctx.state / "positions.jsonl", rows)
    c.write_json(ctx.state / "marks.json", marks)
    open_n = sum(1 for k in pos if k not in done)
    c.append_jsonl(ctx.state / "ticks.jsonl", {"at": c.iso(now), "listed": len(ms), "truncated": truncated, **n,
                                               **out, "errors": errors, "calls": calls, "open": open_n,
                                               "cash": round(cash, 2)})
    if calls >= 10 and errors > calls / 2:
        raise RuntimeError(f"{errors} of {calls} Polymarket calls failed this tick")
    return {**out, "bought": n["bought"], "in_band": n["in_band"], "open": open_n, "cash": round(cash, 2),
            "truncated": truncated, "errors": errors}


def cluster(x: dict) -> str:
    """Correlation cluster: the event, except crypto markets, which share the UTC day of their end."""
    if str(x.get("fee_type") or "").startswith("crypto"):
        return "crypto:" + x["end"][:10]
    return "event:" + str(x.get("event"))


def metrics(ctx) -> dict:
    c, p, now = ctx.c, ctx.params, ctx.now
    start, end = stage_window(ctx)
    pos = first_by_key(c.read_jsonl(ctx.state / "positions.jsonl"))
    done = first_by_key(c.read_jsonl(ctx.state / "settled.jsonl"))
    close = c.read_json(close_path(ctx, start))
    cut = c.parse(close["at"]) if close.get("at") else None
    marks = close.get("marks") if close.get("at") else c.read_json(ctx.state / "marks.json", {})
    mine = [x for x in pos.values() if start <= c.parse(x["at"]) < end]
    pnl, stress, res_r, res_cl, gap, wins, fills = {}, 0.0, [], [], [], [], []
    by_type, n_res, deployed = Counter(), 0, 0.0
    for x in mine:
        s = done.get(x["key"])
        if s and (cut is None or c.parse(s["at"]) <= cut):
            val = s["payout"]
            n_res += 1
            r = (val - x["cost"] - x["fee"]) / (x["cost"] + x["fee"])
            res_r.append(r)
            res_cl.append(cluster(x))
            gap.append(s["payout_per_share"] - x["fill"])
            wins.append(s["payout_per_share"])
            fills.append(x["fill"])
        else:
            val = x["shares"] * float((marks.get(x["key"]) or {}).get("bid", x.get("bid", 0.0)))
            deployed += x["cost"] + x["fee"]
        v = val - x["cost"] - x["fee"]
        pnl[cluster(x)] = pnl.get(cluster(x), 0.0) + v
        by_type[str(x.get("fee_type") or "none").split("_")[0]] += v
        stress += v - x["extra_stress"] - (x["fee_stress"] - x["fee"])
    bank = p["bank"]
    net = sum(pnl.values()) / bank if mine else None
    best = max(pnl, key=pnl.get) if pnl else None
    crypto = sum(v for k, v in pnl.items() if k.startswith("crypto:"))
    _, t = c.clustered_t(res_r, res_cl)
    _, t_gap = c.clustered_t(gap, res_cl)
    el = (min(now, cut or now, end) - start).total_seconds() / 86400
    day = max(0, int(el))
    win_rate = sum(wins) / len(wins) if wins else None
    mean_fill = sum(fills) / len(fills) if fills else None
    flags = []
    if day >= p["falsifier_day"] and n_res >= p["falsifier_min_resolved"] and net is not None and net < 0 \
            and win_rate is not None and win_rate < mean_fill:
        flags.append("falsified")
    if now >= end:
        flags.append("end")
    rows_p = c.read_jsonl(ctx.state / "positions.jsonl")
    if len(rows_p) != len(pos):
        flags.append("duplicate_rows")
    clusters_res = len(set(res_cl))
    if mine:
        head = (f"{net:+.2%} за {day}/{p['forward_days']} дн; ставок {len(mine)}, решено {n_res}"
                + (f", выигр. {win_rate:.0%} при цене {mean_fill:.0%}" if wins else ""))
    else:
        head = f"старт {c.iso(start)[:10]}; ставок пока нет"
    return {"headline": head[:70], "day": day, "days": p["forward_days"], "units": clusters_res,
            "net_pct": net, "monthly_pct": (net * 30 / el) if (net is not None and el >= 1) else None,
            "control_net_pct": 0.0, "t": t, "luck_bar_now": c.luck_bar(len(c.read_json(
                c.LAB / "registry.json", {"experiments": []}).get("experiments", []))),
            "net_stress_pct": stress / bank if mine else None,
            "net_wo_best_pct": (sum(pnl.values()) - pnl[best]) / bank if best else None, "best_cluster": best,
            "net_wo_crypto_pct": (sum(pnl.values()) - crypto) / bank if mine else None,
            "pnl_by_fee_type": {k: round(v, 2) for k, v in by_type.items()},
            "positions": len(mine), "resolved": n_res, "resolved_clusters": clusters_res,
            "win_rate": win_rate, "mean_fill": mean_fill, "calibration_gap": (win_rate - mean_fill) if wins else None,
            "t_calibration": t_gap, "deployed_usd": round(deployed, 2),
            "cash_usd": round(stage_cash(c, p, pos, done, start, end), 2),
            "stage_start": c.iso(start), "stage_end": c.iso(end), "closed_at": close.get("at"), "flags": flags}
