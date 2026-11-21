"""E3: Polymarket daily-temperature buckets vs the public ECMWF forecast (map family O).
Rules: protocol.md; numbers: params.json; cities and stations: stations.json (all three frozen).

Each lab tick:
1. History for calibration: every closed `highest-temperature` event of the last weeks gets one row with its winning
   bucket and the forecast the ECMWF IFS run of 00 UTC on the day before gave for it (Open-Meteo Single Runs API).
2. Settle open positions from the CLOB's winner flags; mark the rest at their best bid.
3. Decide: if now is inside the decision window of target date D, [D-1 12:00, D 00:00) UTC, every open event of D
   not yet decided is decided once. Model probabilities come from the D-1 00 UTC run plus the city's bias and spread
   from history closed before now. Up to 3 sides whose edge at the visible ask is at least theta are bought.
State is append-only rows keyed by event or position, so a rerun or a crash between writes cannot double-count."""
from __future__ import annotations

import json
import math
import re
from collections import Counter, defaultdict
from concurrent.futures import ThreadPoolExecutor
from datetime import date, datetime, timedelta, timezone
from zoneinfo import ZoneInfo

GAMMA, CLOB = "https://gamma-api.polymarket.com", "https://clob.polymarket.com"
OM = "https://single-runs-api.open-meteo.com/v1/forecast"
EPS = 1e-9
MONTHS = {m: i for i, m in enumerate(["january", "february", "march", "april", "may", "june", "july", "august",
                                      "september", "october", "november", "december"], 1)}
SLUG_RE = re.compile(r"^highest-temperature-in-(.+)-on-([a-z]+)-(\d{1,2})-(\d{4})$")
BUCKET_RE = re.compile(r"^\s*([-−]?\d+)(?:\s*-\s*([-−]?\d+))?\s*°\s*([CF])(?:\s+or\s+(below|lower|higher|above))?\s*$")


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


def stations(ctx) -> dict:
    return json.loads((ctx.dir / "stations.json").read_text())


# ---------- events ----------

def bucket(title: str):
    """(lo, hi, unit) in whole degrees; lo None for 'x or below', hi None for 'x or higher'."""
    mm = BUCKET_RE.match(str(title or ""))
    if not mm:
        return None
    a = int(mm.group(1).replace("−", "-"))
    b = int(mm.group(2).replace("−", "-")) if mm.group(2) else a
    unit, tail = mm.group(3), mm.group(4)
    if tail in ("below", "lower"):
        return (None, a, unit)
    if tail in ("higher", "above"):
        return (a, None, unit)
    return (a, b, unit)


def list_events(c, day: date, closed: bool) -> list[dict]:
    """gamma events tagged highest-temperature whose endDate falls on `day` (UTC). The events of target date D end at
    D 12:00 UTC (probe, screens/2026-11-21-weather-forecast/)."""
    out, off = [], 0
    while True:
        r = c.get(f"{GAMMA}/events", tag_slug="highest-temperature", closed="true" if closed else "false", limit=100,
                  offset=off, end_date_min=f"{day}T00:00:00Z", end_date_max=f"{day}T23:59:59Z")
        out += r
        if len(r) < 100 or off >= 1000:
            return out
        off += 100


def parse_event(e: dict, st: dict) -> dict | None:
    """City, target date, unit, buckets in order with their markets, and the winner index (None if not one)."""
    mm = SLUG_RE.match(str(e.get("slug") or ""))
    if not mm or mm.group(2) not in MONTHS or mm.group(1) not in st or not st[mm.group(1)].get("lat_lon"):
        return None
    bs = []
    for m in e.get("markets") or []:
        b = bucket(m.get("groupItemTitle"))
        toks = jl(m.get("clobTokenIds")) or []
        if b is None or len(toks) != 2:
            return None
        bs.append((b, m, toks))
    units = {b[2] for b, _, _ in bs}
    if len(units) != 1 or len(bs) < 3:
        return None
    bs.sort(key=lambda x: (-1e9 if x[0][0] is None else x[0][0]))
    win = [i for i, (_, m, _) in enumerate(bs) if (jl(m.get("outcomePrices")) or [None])[0] in ("1", 1, 1.0)]
    return {"id": str(e.get("id")), "city": mm.group(1),
            "date": date(int(mm.group(4)), MONTHS[mm.group(2)], int(mm.group(3))), "unit": units.pop(),
            "buckets": [b for b, _, _ in bs], "markets": [m for _, m, _ in bs], "tokens": [t for _, _, t in bs],
            "winner": win[0] if len(win) == 1 else None, "closed_at": e.get("closedTime")}


def observed(b, unit: str) -> float:
    """A winning bucket's value: its centre; open-ended buckets as if they were the next regular bucket."""
    w = 1 if unit == "C" else 2
    lo, hi, _ = b
    if lo is None:
        return hi - (w - 1) / 2
    if hi is None:
        return lo + (w - 1) / 2
    return (lo + hi) / 2


# ---------- forecasts ----------

def forecast_max(resp: dict, d: date) -> float | None:
    """Max of the hourly 2 m temperature on local date d, from one location's single-run response."""
    h = resp.get("hourly") or {}
    try:
        tz = ZoneInfo(resp["timezone"])
        loc = [datetime.fromtimestamp(t, timezone.utc).astimezone(tz).date() for t in h.get("time") or []]
    except Exception:  # noqa: BLE001
        off = resp.get("utc_offset_seconds") or 0
        loc = [datetime.fromtimestamp(t + off, timezone.utc).date() for t in h.get("time") or []]
    v = [x for x, dd in zip(h.get("temperature_2m") or [], loc) if dd == d and x is not None]
    return max(v) if len(v) >= 20 else None


def forecasts(c, p: dict, st: dict, wanted: list[tuple[str, date, str]]) -> dict:
    """{(city, target date): f} from the 00 UTC run of the day before each target date, one request per (run, unit)
    for all its cities. Requests run 4 at a time; Open-Meteo counts each location as a call."""
    groups = defaultdict(set)
    for city, d, unit in wanted:
        groups[(d - timedelta(days=1), unit)].add(city)

    def one(item):
        (run, unit), cities = item
        cs = sorted(cities)
        r = c.get(OM, latitude=",".join(str(st[x]["lat_lon"][0]) for x in cs),
                  longitude=",".join(str(st[x]["lat_lon"][1]) for x in cs), hourly="temperature_2m",
                  models=p["model"], run=f"{run}T{p['run_hour_utc']:02d}:00", forecast_days=3, timezone="auto",
                  timeformat="unixtime", temperature_unit="fahrenheit" if unit == "F" else "celsius")
        r = r if isinstance(r, list) else [r]
        if len(r) != len(cs):
            raise RuntimeError(f"Open-Meteo returned {len(r)} locations for {len(cs)}")
        return {(city, run + timedelta(days=1)): forecast_max(x, run + timedelta(days=1)) for city, x in zip(cs, r)}

    out = {}
    with ThreadPoolExecutor(4) as ex:
        for res in ex.map(one, sorted(groups.items())):
            out.update(res)
    return out


# ---------- calibration and probabilities ----------

def calibration(hist: list[dict], city: str, unit: str, d: date, now, p: dict, c) -> tuple | None:
    """(bias, spread, n) for a city at decision time `now` for target date d, from history rows of target dates
    d - window .. d - 2 that closed before now (protocol.md, Rules 4)."""
    lo, hi = d - timedelta(days=p["calib_window_days"]), d - timedelta(days=2)
    use = [r for r in hist if r.get("err") is not None and r["unit"] == unit and r.get("closed_at")
           and lo <= date.fromisoformat(r["date"]) <= hi and ts(c, r["closed_at"]) < now]
    by = defaultdict(list)
    for r in use:
        by[r["city"]].append(r["err"])
    own = by.get(city, [])
    n = len(own)
    if n < p["calib_min_n"]:
        return None
    k = p["calib_shrink"]
    pool = []
    for xs in by.values():
        bc = sum(xs) / (len(xs) + k)
        pool += [(x - bc) ** 2 for x in xs]
    s_pool2 = sum(pool) / len(pool)
    b = sum(own) / (n + k)
    s = math.sqrt((sum((x - b) ** 2 for x in own) + k * s_pool2) / (n + k))
    return b, max(s, p["spread_floor"][unit]), n


def phi(z: float) -> float:
    return 0.5 * (1 + math.erf(z / math.sqrt(2)))


def cdf(x: float, mu: float, s: float, mix: list) -> float:
    if x == math.inf:
        return 1.0
    if x == -math.inf:
        return 0.0
    return sum(w * phi((x - mu) / (k * s)) for w, k in mix)


def probs(buckets: list, mu: float, s: float, mix: list) -> list[float]:
    out = []
    for lo, hi, _ in buckets:
        a = -math.inf if lo is None else lo - 0.5
        b = math.inf if hi is None else hi + 0.5
        out.append(cdf(b, mu, s, mix) - cdf(a, mu, s, mix))
    return out


# ---------- order books and settlement ----------

def book(c, token: str) -> tuple[list, list, float]:
    """Visible asks (lowest first), bids (highest first) and the minimum order size, in shares."""
    b = c.get(f"{CLOB}/book", token_id=token)
    asks = sorted((float(a["price"]), float(a["size"])) for a in b.get("asks") or [])
    bids = sorted(((float(x["price"]), float(x["size"])) for x in b.get("bids") or []), reverse=True)
    return asks, bids, float(b.get("min_order_size") or 0)


def walk(asks: list, stake: float, max_px: float) -> tuple[float, float]:
    """Buy up to `stake` dollars from the asks priced <= max_px, lowest first: (shares, cost)."""
    shares = cost = 0.0
    for px, size in asks:
        if px > max_px + EPS or cost >= stake - 1e-6:
            break
        take = min(size, (stake - cost) / px)
        shares += take
        cost += take * px
    return shares, cost


def fee_rate(m: dict, p: dict) -> float:
    s = jl(m.get("feeSchedule"))
    own = float(s.get("rate") or 0) if isinstance(s, dict) else 0.0
    if m.get("feesEnabled") is False:
        own = 0.0
    return max(own, p["fee_rate_min"])


def resolve(c, pos: dict, p: dict, now) -> tuple[float | None, float | None]:
    """(payout per share, or None while unresolved; best bid for the mark, or None if no book)."""
    m = c.get(f"{CLOB}/markets/{pos['condition']}")
    toks = m.get("tokens") or []
    if any(t.get("winner") for t in toks):
        won = any(t.get("winner") and str(t.get("token_id")) == pos["token"] for t in toks)
        return (1.0 if won else 0.0), None
    if m.get("closed"):                       # fallback: gamma's final 0/1 prices, unchanged for 24 h after closing
        g = c.get(f"{GAMMA}/markets", id=pos["market"], closed="true")
        if g:
            px = [float(v) for v in (jl(g[0].get("outcomePrices")) or [])]
            ct = g[0].get("closedTime")
            if sorted(px) == [0.0, 1.0] and ct and now - ts(c, ct) >= timedelta(hours=p["settle_fallback_hours"]):
                i = 0 if pos["side"] == "YES" else 1
                return px[i], None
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


# ---------- step ----------

def update_history(ctx, st: dict, hist: dict, decided: dict) -> dict:
    """Rows for closed events of the last calib_window_days + 3 days not yet recorded (Rules 1). Days older than 3
    days that were fully recorded are not listed again (`history_days.json`)."""
    c, p, now = ctx.c, ctx.params, ctx.now
    seen_days = set(c.read_json(ctx.state / "history_days.json", {"days": []}).get("days", []))
    today = now.date()
    days = [today - timedelta(days=k) for k in range(p["calib_window_days"] + 3, -1, -1)]
    new_events, listed = [], 0
    for d in days:
        if str(d) in seen_days:
            continue
        evs = list_events(c, d, closed=True)
        listed += 1
        for e in evs:
            pe = parse_event(e, st)
            if pe and pe["id"] not in hist and pe["closed_at"]:
                new_events.append(pe)
        if (today - d).days > 3:
            seen_days.add(str(d))
    # forecasts: reuse the one recorded at decision time for events this experiment decided
    need = [(e["city"], e["date"], e["unit"]) for e in new_events
            if e["winner"] is not None and e["id"] not in decided]
    fc = forecasts(c, p, st, need) if need else {}
    rows = []
    for e in new_events:
        f = decided[e["id"]]["f"] if e["id"] in decided else fc.get((e["city"], e["date"]))
        obs = observed(e["buckets"][e["winner"]], e["unit"]) if e["winner"] is not None else None
        rows.append({"key": e["id"], "city": e["city"], "date": str(e["date"]), "unit": e["unit"],
                     "closed_at": c.iso(ts(c, e["closed_at"])), "obs": obs, "f": f,
                     "err": (obs - f) if (obs is not None and f is not None) else None, "recorded": c.iso(now)})
    if rows:
        c.append_jsonl(ctx.state / "history.jsonl", rows)
        for r in rows:
            hist[r["key"]] = r
    c.write_json(ctx.state / "history_days.json", {"days": sorted(seen_days)})
    return {"history_new": len(rows), "history_days_listed": listed, "history_forecasts": len(fc)}


def decide(ctx, st: dict, hist: dict, decided: dict, pos: dict, done: dict, start, end) -> dict:
    """Rules 3-7: decide every open event of the target date whose window contains now, once."""
    c, p, now = ctx.c, ctx.params, ctx.now
    n = Counter()
    if now.hour < p["decide_from_utc_hour"]:
        return {"window": None}
    d = now.date() + timedelta(days=1)
    evs = [pe for pe in (parse_event(e, st) for e in list_events(c, d, closed=False)) if pe and pe["date"] == d]
    evs = [e for e in evs if e["id"] not in decided]
    n["open_events"] = len(evs)
    if not evs:
        return {"window": str(d), **n}
    fc = forecasts(c, p, st, [(e["city"], e["date"], e["unit"]) for e in evs])
    cash = stage_cash(c, p, pos, done, start, end)
    hrows = list(hist.values())
    for e in sorted(evs, key=lambda x: x["city"]):
        f = fc.get((e["city"], e["date"]))
        cal = calibration(hrows, e["city"], e["unit"], d, now, p, c)
        row = {"key": e["id"], "at": c.iso(now), "city": e["city"], "date": str(d), "unit": e["unit"], "f": f,
               "bias": None, "spread": None, "n_cal": None, "bought": 0, "why": None}
        if any(x["event"] == e["id"] for x in pos.values()):
            row["why"] = "positions already recorded"          # a crash after buying: record the decision only
        elif f is None:
            row["why"] = "no forecast"
        elif cal is None:
            row["why"] = "calibration n too small"
        if row["why"]:
            n[row["why"]] += 1
            c.append_jsonl(ctx.state / "decisions.jsonl", row)
            decided[e["id"]] = row
            continue
        b, s, k = cal
        mu = f + b
        qs = probs(e["buckets"], mu, s, p["mix"])
        row.update(bias=round(b, 3), spread=round(s, 3), n_cal=k, mu=round(mu, 3))
        cands, quotes = [], []
        for i, m in enumerate(e["markets"]):
            if not m.get("enableOrderBook") or m.get("closed") or not m.get("conditionId"):
                quotes.append(None)
                continue
            try:
                asks, bids, mins = book(c, str(e["tokens"][i][0]))
            except Exception:  # noqa: BLE001
                n["book errors"] += 1
                quotes.append(None)
                continue
            if not asks or not bids:
                quotes.append([bids[0][0] if bids else None, asks[0][0] if asks else None])
                continue
            bid, ask = bids[0][0], asks[0][0]
            quotes.append([bid, ask])
            mid = (bid + ask) / 2
            if not (p["mid_lo"] - EPS <= mid <= p["mid_hi"] + EPS):
                continue
            cands.append({"i": i, "side": "YES", "edge": qs[i] - ask, "q": qs[i]})
            cands.append({"i": i, "side": "NO", "edge": bid - qs[i], "q": 1 - qs[i]})
        row["q"] = [round(x, 4) for x in qs]
        row["quotes"] = quotes
        cands = sorted((x for x in cands if x["edge"] >= p["theta"] - EPS), key=lambda x: -x["edge"])
        new = []
        for x in cands:
            if len(new) >= p["max_positions_per_event"]:
                break
            i, side = x["i"], x["side"]
            m, tok = e["markets"][i], str(e["tokens"][i][0 if side == "YES" else 1])
            try:
                asks, bids, mins = book(c, tok)
            except Exception:  # noqa: BLE001
                n["book errors"] += 1
                continue
            limit = x["q"] - p["theta"]                       # never pay more than q - theta a share
            shares, cost = walk(asks, p["stake_usd"], limit)
            if shares <= EPS or shares < mins or cost < p["min_fill_usd"] - EPS:
                n["thin"] += 1
                continue
            vwap = cost / shares
            rate = fee_rate(m, p)
            fee = shares * rate * vwap * (1 - vwap)
            if cash < cost + fee - EPS:
                n["no cash"] += 1
                continue
            new.append({"key": f"{m['id']}:{side}", "at": c.iso(now), "event": e["id"], "market": str(m["id"]),
                        "condition": m.get("conditionId"), "token": tok, "side": side,
                        "bucket": m.get("groupItemTitle"), "city": e["city"], "date": str(d), "q": round(x["q"], 4),
                        "edge_at_best": round(x["edge"], 4), "best_ask": asks[0][0] if asks else None,
                        "fill": round(vwap, 6), "shares": round(shares, 6), "cost": round(cost, 6),
                        "fee": round(fee, 6), "fee_stress": round(shares * p["stress_fee_rate"] * vwap * (1 - vwap), 6),
                        "extra_stress": round(shares * p["stress_extra_per_share"], 6)})
            cash -= cost + fee
        if new:
            c.append_jsonl(ctx.state / "positions.jsonl", new)    # positions first, then the decision row
            for r in new:
                pos[r["key"]] = r
        row["bought"] = len(new)
        n["bought"] += len(new)
        n["decided"] += 1
        c.append_jsonl(ctx.state / "decisions.jsonl", row)
        decided[e["id"]] = row
    return {"window": str(d), **n}


def step(ctx) -> dict:
    c, p, now = ctx.c, ctx.params, ctx.now
    c.set_rate("single-runs-api.open-meteo.com", 0.5)   # free tier: 600 locations a minute; a request carries <= 48
    st = stations(ctx)
    start, end = stage_window(ctx)
    pos = first_by_key(c.read_jsonl(ctx.state / "positions.jsonl"))
    done = first_by_key(c.read_jsonl(ctx.state / "settled.jsonl"))
    hist = first_by_key(c.read_jsonl(ctx.state / "history.jsonl"))
    decided = first_by_key(c.read_jsonl(ctx.state / "decisions.jsonl"))
    marks = c.read_json(ctx.state / "marks.json", {})
    out = update_history(ctx, st, hist, decided)
    # settle or mark every open position (all stages; a stage's result is frozen at its close)
    new, errors = [], 0
    for k, x in pos.items():
        if k in done:
            continue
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
    c.write_json(ctx.state / "marks.json", marks)
    out.update(settled=len(new), settle_errors=errors)
    if now >= end:                                     # the stage closes once, at the first tick at or after its end
        if not close_path(ctx, start).exists():
            c.write_json(close_path(ctx, start), {"at": c.iso(now), "marks": marks})
            out["closed_stage"] = c.iso(start)
        c.append_jsonl(ctx.state / "ticks.jsonl", {"at": c.iso(now), "stage_over": True, **out})
        return {**out, "note": "stage over: settling only"}
    cp = checkpoint(ctx, start, end, pos, done, marks)
    if cp:
        out["checkpoint"] = cp
    if now >= start:
        out.update(decide(ctx, st, hist, decided, pos, done, start, end))
    open_n = sum(1 for k in pos if k not in done)
    c.append_jsonl(ctx.state / "ticks.jsonl", {"at": c.iso(now), **out, "open": open_n})
    return {**out, "open": open_n}


# ---------- metrics ----------

def tally(c, mine: list[dict], done: dict, marks: dict, cut) -> dict:
    """The stage's book: P&L by event (open positions at their bid), resolved per-dollar returns, stakes."""
    T = {"pnl": {}, "stress": 0.0, "res_r": [], "res_cl": [], "gap": [], "wins": [], "fills": [], "qs": [],
         "n_res": 0, "open_cost": 0.0, "realized": 0.0, "staked": 0.0}
    for x in mine:
        s = done.get(x["key"])
        T["staked"] += x["cost"] + x["fee"]
        if s and (cut is None or c.parse(s["at"]) <= cut):
            val = s["payout"]
            T["n_res"] += 1
            T["res_r"].append((val - x["cost"] - x["fee"]) / (x["cost"] + x["fee"]))
            T["res_cl"].append(x["event"])
            T["gap"].append(s["payout_per_share"] - x["fill"])
            T["wins"].append(s["payout_per_share"])
            T["fills"].append(x["fill"])
            T["qs"].append(x["q"])
            T["realized"] += val - x["cost"] - x["fee"]
        else:
            val = x["shares"] * float((marks.get(x["key"]) or {}).get("bid", 0.0))
            T["open_cost"] += x["cost"] + x["fee"]
        v = val - x["cost"] - x["fee"]
        T["pnl"][x["event"]] = T["pnl"].get(x["event"], 0.0) + v
        T["stress"] += v - x["extra_stress"] - (x["fee_stress"] - x["fee"])
    return T


def clustered_mean_se(xs: list[float], cl: list) -> tuple[float | None, float | None]:
    """Mean and its cluster-robust standard error (the same formula as lab/common.py clustered_t)."""
    n = len(xs)
    if n < 2:
        return (xs[0] if xs else None), None
    m = sum(xs) / n
    g: dict = {}
    for x, k in zip(xs, cl):
        g[k] = g.get(k, 0.0) + (x - m)
    if len(g) < 2:
        return m, None
    return m, math.sqrt(len(g) / (len(g) - 1) * sum(v * v for v in g.values())) / n


def assess(ctx, start, end, pos: dict, done: dict, marks: dict) -> dict:
    """protocol.md, Early stop: the bar on the book as it stands, and the two mechanical tests."""
    c, p, now = ctx.c, ctx.params, ctx.now
    mine = [x for x in pos.values() if start <= c.parse(x["at"]) < end]
    T = tally(c, mine, done, marks, None)
    bank, pnl = p["bank"], T["pnl"]
    el = max((min(now, end) - start).total_seconds() / 86400, 1e-9)
    rem = max((end - now).total_seconds() / 86400, 0.0)
    total = sum(pnl.values())
    best = max(pnl, key=pnl.get) if pnl else None
    net = total / bank
    wo_best = (total - pnl[best]) / bank if best else 0.0
    m, se = clustered_mean_se(T["res_r"], T["res_cl"])
    t = (m / se) if (m is not None and se) else None
    n_reg = len(c.read_json(c.LAB / "registry.json", {"experiments": []}).get("experiments", []))
    t_bar = c.luck_bar(n_reg) + p["early_pass_luck_add"]
    money_now = p["money_bar_month"] * el / 30
    early = bool(t is not None and t >= t_bar and net >= money_now and wo_best >= p["wo_best_bar_month"] * el / 30)
    n_cl = len(set(T["res_cl"]))
    e_hi = proj = pace = None
    futile = False
    if m is not None and se is not None and n_cl >= p["futility_min_clusters"]:
        e_hi = m + p["futility_z"] * se
        pace = T["staked"] / el
        proj = (T["realized"] + e_hi * (T["open_cost"] + pace * rem)) / bank
        futile = proj < p["money_bar_month"] * p["forward_days"] / 30
    return {"elapsed_days": round(el, 3), "net_pct": net, "net_wo_best_pct": wo_best, "t": t, "t_bar_early": t_bar,
            "money_bar_now": money_now, "resolved": T["n_res"], "resolved_clusters": n_cl, "mean_per_usd": m,
            "se_per_usd": se, "optimistic_per_usd": e_hi, "staked_per_day": pace, "projected_end_net_pct": proj,
            "early_pass": early, "futile": futile}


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
    T = tally(c, mine, done, marks, cut)
    pnl, bank = T["pnl"], p["bank"]
    net = sum(pnl.values()) / bank if mine else None
    best = max(pnl, key=pnl.get) if pnl else None
    _, t = c.clustered_t(T["res_r"], T["res_cl"])
    _, t_gap = c.clustered_t(T["gap"], T["res_cl"])
    el = (min(now, cut or now, end) - start).total_seconds() / 86400
    day = max(0, int(el))
    wins, fills = T["wins"], T["fills"]
    win_rate = sum(wins) / len(wins) if wins else None
    mean_fill = sum(fills) / len(fills) if fills else None
    flags = []
    if day >= p["falsifier_day"] and T["n_res"] >= p["falsifier_min_resolved"] and net is not None and net < 0 \
            and win_rate is not None and win_rate < mean_fill:
        flags.append("falsified")
    cps = [r for r in c.read_jsonl(ctx.state / "checkpoints.jsonl") if r.get("stage") == c.iso(start)]
    last_cp = max(cps, key=lambda r: r["day"]) if cps else None
    if last_cp and last_cp.get("early_pass"):
        flags.append("early_pass")
    if last_cp and last_cp.get("futile"):
        flags.append("futile")
    if now >= end:
        flags.append("end")
    for name in ("positions.jsonl", "decisions.jsonl", "history.jsonl", "settled.jsonl"):
        rows = c.read_jsonl(ctx.state / name)
        if len(rows) != len({r["key"] for r in rows}):
            flags.append("duplicate_rows")
            break
    decs = [r for r in c.read_jsonl(ctx.state / "decisions.jsonl") if start <= c.parse(r["at"]) < end]
    if mine:
        head = (f"{net:+.2%} за {day}/{p['forward_days']} дн; ставок {len(mine)}, решено {T['n_res']}"
                + (f", выигр. {win_rate:.0%} при цене {mean_fill:.0%}" if wins else ""))
    else:
        head = f"старт {c.iso(start)[:10]}; ставок пока нет, решений {len(decs)}"
    return {"headline": head[:70], "day": day, "days": p["forward_days"], "units": len(set(T["res_cl"])),
            "net_pct": net, "monthly_pct": (net * 30 / el) if (net is not None and el >= 1) else None,
            "control_net_pct": 0.0, "t": t, "luck_bar_now": c.luck_bar(len(c.read_json(
                c.LAB / "registry.json", {"experiments": []}).get("experiments", []))),
            "net_stress_pct": T["stress"] / bank if mine else None,
            "net_wo_best_pct": (sum(pnl.values()) - pnl[best]) / bank if best else None, "best_event": best,
            "positions": len(mine), "resolved": T["n_res"], "resolved_events": len(set(T["res_cl"])),
            "events_decided": len(decs), "events_with_positions": len({x["event"] for x in mine}),
            "win_rate": win_rate, "mean_fill": mean_fill,
            "mean_model_q": (sum(T["qs"]) / len(T["qs"])) if T["qs"] else None,
            "calibration_gap": (win_rate - mean_fill) if wins else None, "t_calibration": t_gap,
            "deployed_usd": round(T["open_cost"], 2), "cash_usd": round(stage_cash(c, p, pos, done, start, end), 2),
            "history_rows": len(c.read_jsonl(ctx.state / "history.jsonl")),
            "checkpoint": last_cp, "stage_start": c.iso(start), "stage_end": c.iso(end),
            "closed_at": close.get("at"), "flags": flags}
