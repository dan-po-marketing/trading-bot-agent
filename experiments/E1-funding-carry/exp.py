"""E1: delta-neutral funding carry on OKX. Long spot + short USDT perp on the 5 coins with the highest trailing
72 h funding; the control holds all 25 universe coins the same way with no selection. Rules: protocol.md."""
from __future__ import annotations

import json
from datetime import timedelta

DAY_MS = 86_400_000
OKX = "https://www.okx.com/api/v5"


# ---------- data (point in time: confirmed daily candles and settled funding events) ----------

def candles(c, inst: str) -> dict[int, tuple]:
    """Confirmed UTC-day candles, {day_ms: (open, high, low, close)}, the last ~100 days."""
    rows = c.get(f"{OKX}/market/history-candles", instId=inst, bar="1Dutc", limit=100)["data"]
    return {int(r[0]): tuple(float(x) for x in r[1:5]) for r in rows if r[8] == "1"}


def funding(c, coin: str, since_ms: int) -> list[tuple[int, float]]:
    """Settled funding events (time ms, realized rate) from since_ms on. Positive: longs pay shorts."""
    out, after = [], None
    while True:
        q = {"instId": f"{coin}-USDT-SWAP", "limit": 100, **({"after": after} if after else {})}
        rows = c.get(f"{OKX}/public/funding-rate-history", **q)["data"]
        if not rows:
            break
        for r in rows:
            rate = r.get("realizedRate") or r.get("fundingRate")
            out.append((int(r["fundingTime"]), float(rate)))
        after = min(int(r["fundingTime"]) for r in rows)
        if after <= since_ms or len(rows) < 100:
            break
    return sorted(x for x in set(out) if x[0] >= since_ms)


def load(c, coins: list[str], from_day: int) -> dict:
    data = {}
    for coin in coins:
        data[coin] = {"spot": candles(c, f"{coin}-USDT"), "swap": candles(c, f"{coin}-USDT-SWAP"),
                      "fund": funding(c, coin, from_day - 4 * DAY_MS)}
    return data


# ---------- the book ----------

def new_book(p: dict) -> dict:
    return {"eq_p": p["bank"], "eq_s": p["bank"], "pos": {}, "last_day": None}


def score(d: dict, day: int, p: dict) -> float | None:
    lo = day - p["lookback_hours"] * 3_600_000
    if day not in d["spot"] or day not in d["swap"] or day - DAY_MS not in d["swap"]:
        return None                                   # no tradable prices at this decision time
    return sum(r for t, r in d["fund"] if lo <= t < day)


def run_day(book: dict, day: int, data: dict, p: dict, mode: str) -> dict:
    """Decide at `day` 00:00 UTC with data before it, trade at the day's open, hold to the next 00:00."""
    sc = {k: score(v, day, p) for k, v in data.items()}
    ok = {k: s for k, s in sc.items() if s is not None}
    held = set(book["pos"])
    if mode == "carry":
        ranked = sorted(ok, key=lambda k: -ok[k])
        rank = {k: i for i, k in enumerate(ranked)}
        target = [k for k in held if k in rank and rank[k] < p["keep_rank"] and ok[k] > 0]
        for k in ranked:
            if len(target) >= p["k"]:
                break
            if k not in target and ok[k] >= p["min_score"]:
                target.append(k)
    else:                                             # control: everything tradable on day 1, then hold
        target = [k for k in held if k in ok] if book["last_day"] is not None else list(ok)
    row = {"day": day, "pnl": 0.0, "funding": 0.0, "fees_p": 0.0, "fees_s": 0.0, "by_coin": {}, "entered": [],
           "exited": [], "liquidated": []}

    def add(coin, pnl=0.0, fund=0.0, fp=0.0, fs=0.0):
        row["pnl"] += pnl; row["funding"] += fund; row["fees_p"] += fp; row["fees_s"] += fs
        row["by_coin"][coin] = row["by_coin"].get(coin, 0.0) + pnl + fund - fp

    for coin in sorted(held - set(target)):           # exits at the open
        pos, d = book["pos"].pop(coin), data[coin]
        so, wo = d["spot"].get(day, (pos["spot_ref"],))[0], d["swap"].get(day, (pos["swap_ref"],))[0]
        pnl = pos["q"] * (so - pos["spot_ref"]) - pos["q"] * (wo - pos["swap_ref"])
        base = pos["q"] * so * p["fee_spot"] + pos["q"] * wo * p["fee_perp"]
        add(coin, pnl, 0, base + pos["q"] * (so + wo) * p["slip_primary"], base + pos["q"] * (so + wo) * p["slip_stress"])
        row["exited"].append(coin)
    n_new = [k for k in target if k not in book["pos"]]
    slots = p["k"] if mode == "carry" else max(len(target), 1)
    for coin in n_new:                                 # entries at the open
        so, wo = data[coin]["spot"][day][0], data[coin]["swap"][day][0]
        notional = book["eq_p"] / (slots * p["capital_per_notional"])
        q = notional / so
        book["pos"][coin] = {"q": q, "spot_ref": so, "swap_ref": wo, "swap_entry": wo, "since": day}
        base = notional * p["fee_spot"] + q * wo * p["fee_perp"]
        add(coin, 0, 0, base + q * (so + wo) * p["slip_primary"], base + q * (so + wo) * p["slip_stress"])
        row["entered"].append(coin)
    for coin, pos in list(book["pos"].items()):        # hold through the day
        d = data[coin]
        if day not in d["spot"] or day not in d["swap"]:
            continue                                   # no candle: carry the reference to the next day
        _, sh, _, sc_ = d["spot"][day]
        _, wh, _, wc = d["swap"][day]
        if wh >= pos["swap_entry"] * (1 + p["liq_move"]):   # short perp margin gone: both legs closed at the high
            pnl = pos["q"] * (wh - pos["spot_ref"]) - pos["q"] * (wh - pos["swap_ref"])   # Rules: "closed at that high"
            pen = pos["q"] * wh * p["liq_penalty"]
            add(coin, pnl, 0, pen, pen)
            row["liquidated"].append(coin)
            del book["pos"][coin]
            continue
        pnl = pos["q"] * (sc_ - pos["spot_ref"]) - pos["q"] * (wc - pos["swap_ref"])
        fund = sum(r for t, r in d["fund"] if day < t <= day + DAY_MS) * pos["q"] * wc
        add(coin, pnl, fund)
        pos["spot_ref"], pos["swap_ref"] = sc_, wc
    start_p = book["eq_p"]
    book["eq_p"] += row["pnl"] + row["funding"] - row["fees_p"]
    book["eq_s"] += row["pnl"] + row["funding"] - row["fees_s"]
    book["last_day"] = day
    row.update(book=mode, eq_p=book["eq_p"], eq_s=book["eq_s"], ret_p=book["eq_p"] / start_p - 1,
               held=sorted(book["pos"]), scores={k: round(v, 6) for k, v in sorted(ok.items(), key=lambda x: -x[1])[:10]})
    row["by_coin"] = {k: round(v, 4) for k, v in row["by_coin"].items()}
    return row


# ---------- the experiment ----------

def start_day(ctx) -> int:
    """First forward decision day: the first UTC midnight after registration (test mode: 3 days ago)."""
    from datetime import datetime, timezone
    if ctx.registered_at is None:
        d = ctx.c.day_start(ctx.now) - timedelta(days=3)
    else:
        d = ctx.c.day_start(ctx.registered_at) + timedelta(days=1)
    return int(d.replace(tzinfo=timezone.utc).timestamp() * 1000) if d.tzinfo is None else int(d.timestamp() * 1000)


def last_complete_day(ctx) -> int:
    t = ctx.now - timedelta(minutes=ctx.params["process_lag_minutes"])
    return int(ctx.c.day_start(t).timestamp() * 1000) - DAY_MS


READY_ALARM_H = 6   # ops alarm, not a rule: a day still unpublished this long after its close is a data failure


def published(data: dict, day: int) -> bool:
    """Is everything the Data section needs for `day` out: confirmed spot and swap candles, and every funding event in
    (day, day + 1 day]? BTC stands for the venue: OKX confirms all daily candles and settles all funding at once.
    Without this check a tick that runs before OKX publishes would book the day with no candles (every coin
    untradable: the carry book churns, the control drops every coin for good) or with funding missing."""
    ref = data["BTC"]
    return day in ref["spot"] and day in ref["swap"] and max((t for t, _ in ref["fund"]), default=0) >= day + DAY_MS


def simulate(data: dict, p: dict, days: list[int], books: dict | None = None) -> tuple[dict, list[dict]]:
    books = books or {"carry": new_book(p), "all": new_book(p)}
    rows = []
    for day in days:
        for mode in ("carry", "all"):
            rows.append(run_day(books[mode], day, data, p, mode))
    return books, rows


def step(ctx) -> dict:
    c, p = ctx.c, ctx.params
    coins = json.loads((ctx.dir / "universe.json").read_text())["coins"]
    s0, last = start_day(ctx), last_complete_day(ctx)
    cur = c.read_json(ctx.state / "books.json", {})
    nxt = cur["carry"]["last_day"] + DAY_MS if cur else s0
    out = {}
    if not c.read_json(ctx.state / "dev.json").get("complete") and s0 - DAY_MS <= last:
        dev_from = s0 - p["dev_days"] * DAY_MS         # development replay before the forward start; never counts
        data = load(c, coins, dev_from)
        if published(data, s0 - DAY_MS):              # its last day must be out, like any forward day
            books, rows = simulate(data, p, list(range(dev_from, s0, DAY_MS)))
            c.write_json(ctx.state / "dev.json", {"from": c.iso(dev_from / 1000), "to": c.iso(s0 / 1000),
                                                  "days": len(rows) // 2, "complete": True,
                                                  "summary": summarize(rows, p)})
            out["dev"] = "computed"
    if nxt > last:
        return {**out, "processed": 0, "note": "no new complete day"}
    data = load(c, coins, nxt - DAY_MS)
    while last >= nxt and not published(data, last):
        last -= DAY_MS
    if last < nxt:
        late_h = (ctx.now.timestamp() * 1000 - (nxt + DAY_MS)) / 3_600_000
        if late_h > READY_ALARM_H:
            raise RuntimeError(f"OKX has not published {c.iso(nxt / 1000)[:10]} {late_h:.0f} h after it closed")
        return {**out, "processed": 0, "note": f"waiting for OKX to publish {c.iso(nxt / 1000)[:10]}"}
    books = cur or None
    if books:                                          # json keys are strings; positions are fine as they are
        for b in books.values():
            b["last_day"] = int(b["last_day"]) if b["last_day"] is not None else None
    books, rows = simulate(data, p, list(range(nxt, last + DAY_MS, DAY_MS)), books)
    c.append_jsonl(ctx.state / "days.jsonl", [{**r, "date": c.iso(r["day"] / 1000)[:10]} for r in rows])
    c.write_json(ctx.state / "books.json", books)     # written after the rows: a crash between them is caught below
    return {**out, "processed": len(rows) // 2, "through": c.iso(last / 1000)[:10]}


def summarize(rows: list[dict], p: dict) -> dict:
    out = {}
    for mode in ("carry", "all"):
        rs = [r for r in rows if r["book"] == mode]
        if not rs:
            continue
        eq_p, eq_s, n = rs[-1]["eq_p"], rs[-1]["eq_s"], len(rs)
        by = {}
        for r in rs:
            for k, v in r["by_coin"].items():
                by[k] = by.get(k, 0) + v
        best = max(by, key=by.get) if by else None
        out[mode] = {"days": n, "net_pct": eq_p / p["bank"] - 1, "net_stress_pct": eq_s / p["bank"] - 1,
                     "monthly_pct": (eq_p / p["bank"] - 1) * 30 / n, "funding": sum(r["funding"] for r in rs),
                     "fees_p": sum(r["fees_p"] for r in rs), "price_pnl": sum(r["pnl"] for r in rs),
                     "best_coin": best, "net_wo_best_pct": (eq_p - p["bank"] - by.get(best, 0)) / p["bank"],
                     "liquidations": sum(len(r["liquidated"]) for r in rs), "held_now": rs[-1]["held"]}
    return out


def metrics(ctx) -> dict:
    c, p = ctx.c, ctx.params
    rows = c.read_jsonl(ctx.state / "days.jsonl")
    seen, uniq = set(), []
    for r in rows:                                     # idempotency guard: one row per (day, book)
        if (r["day"], r["book"]) not in seen:
            seen.add((r["day"], r["book"]))
            uniq.append(r)
    s = summarize(uniq, p)
    dev = c.read_json(ctx.state / "dev.json").get("summary", {})
    car, ctl = s.get("carry", {}), s.get("all", {})
    n = car.get("days", 0)
    diff = [a["ret_p"] - b["ret_p"] for a, b in zip([r for r in uniq if r["book"] == "carry"],
                                                     [r for r in uniq if r["book"] == "all"])]
    _, t_vs = c.mean_t(diff)
    _, t_abs = c.mean_t([r["ret_p"] for r in uniq if r["book"] == "carry"])
    flags = []
    if n >= p["falsifier_day"] and car.get("net_pct", 0) < 0 and car.get("funding", 0) < car.get("fees_p", 0):
        flags.append("falsified")
    if n >= p["forward_days"]:
        flags.append("end")
    if len(rows) != len(uniq):
        flags.append("duplicate_rows")
    head = (f"{car['net_pct']:+.2%} за {n}/{p['forward_days']} дн, все монеты {ctl.get('net_pct', 0):+.2%}"
            if n else f"старт {c.iso(start_day(ctx) / 1000)[:10]}; история: {dev.get('carry', {}).get('monthly_pct', 0):+.1%}/мес")
    return {"headline": head, "day": n, "days": p["forward_days"], "units": n,
            "net_pct": car.get("net_pct"), "monthly_pct": car.get("monthly_pct"),
            "net_stress_pct": car.get("net_stress_pct"), "net_wo_best_pct": car.get("net_wo_best_pct"),
            "best_coin": car.get("best_coin"), "funding_usd": car.get("funding"), "fees_usd": car.get("fees_p"),
            "price_pnl_usd": car.get("price_pnl"), "liquidations": car.get("liquidations"),
            "control_net_pct": ctl.get("net_pct"), "t": t_vs, "t_vs_zero": t_abs, "held": car.get("held_now"),
            "dev": dev, "flags": flags}
