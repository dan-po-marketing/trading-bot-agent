"""E5: the short-hold twin of E4 (family D). E4's code, unchanged except for these docstrings and the dollar fields
of `metrics` (bank_usd, net_usd, usd_month, net_stress_usd, money_bar_usd, and the dollars in the headline; added
2026-12-04 before registration, lab/director.md); the rule differs from E4's only through params.json. Each tick
lists the Yes/No markets that started in the last 24 hours, keeps real-world questions that end 1-13 days later, and
asks the model, with web search but no prediction-market sites, for a YES probability for each market of an event.
The experiment buys $5 of the single side whose forecast beats its recorded ask by at least 6¢ after the fee, filled
at a second book read at least 5 minutes after the first, and holds it to the result. Rules: protocol.md.

No replay exists for this rule (a model's judgment on past questions knows their outcomes), so it runs forward only.
`c.llm` needs the Claude CLI; the lab installs it only for roles (lab/tick.py claude_bin, run after experiments), so
on a GitHub runner this experiment installs it the same way when it is missing."""
from __future__ import annotations

import hashlib
import json
import math
import os
import re
import shutil
import subprocess
import time
from collections import Counter
from concurrent.futures import ThreadPoolExecutor
from datetime import timedelta

GAMMA = "https://gamma-api.polymarket.com/markets"
CLOB = "https://clob.polymarket.com"
CAP_ROWS = 2100          # gamma stops paging at offset 2,100 (notes 2026-12-03, d_supply.py)
EPS = 1e-9

PROMPT = """Today is {today} UTC. Forecast the question(s) below from one prediction-market event: "{title}".

{markets}

For each question, estimate the probability that it resolves YES under its rules. Research with web search: recent
news, official sources, schedules, data and base rates. Do not look up prediction-market or betting odds or prices
for these questions (Polymarket, Kalshi, Manifold, Metaculus, PredictIt, bookmakers): form your own estimate. If the
questions are mutually exclusive outcomes of one event, keep your probabilities consistent with that.

End your answer with one line of JSON and nothing after it, with one entry for each id ({ids}):
{{"forecasts": [{{"id": "<id>", "p_yes": <probability between 0 and 1>}}]}}"""


def first_by_key(rows: list[dict]) -> dict:
    out: dict = {}
    for r in rows:
        out.setdefault(r["key"], r)
    return out


def jl(s) -> list:
    if isinstance(s, list):
        return s
    try:
        v = json.loads(s or "[]")
        return v if isinstance(v, list) else []
    except (TypeError, json.JSONDecodeError):
        return []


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


# ---------- data (keyless public APIs; probes in screens/2026-12-03-notes-map-review/) ----------

def list_slice(c, a, b) -> list[dict]:
    rows, off = [], 0
    while True:
        page = c.get(GAMMA, start_date_min=c.iso(a), start_date_max=c.iso(b), closed="false", limit=100, offset=off)
        rows += page
        if len(page) < 100:
            return rows
        off += 100
        if off >= CAP_ROWS:
            raise OverflowError


def list_window(c, a, b, depth: int = 0) -> list[dict]:
    try:
        return list_slice(c, a, b)
    except OverflowError:
        if depth >= 6:
            raise
        mid = a + (b - a) / 2
        return list_window(c, a, mid, depth + 1) + list_window(c, mid, b, depth + 1)


def list_new(c, p: dict, now, n: Counter) -> list[dict]:
    """Open markets whose startDate is in the last `window_hours`, one row per market id."""
    a = now - timedelta(hours=p["window_hours"])
    slices, t = [], a
    while t < now:
        slices.append((t, min(now, t + timedelta(hours=p["listing_slice_hours"]))))
        t += timedelta(hours=p["listing_slice_hours"])

    def one(s):
        try:
            return list_window(c, s[0], s[1])
        except Exception as e:  # noqa: BLE001 - a failed slice is counted; its markets come back at a later tick
            n["listing_failed_slices"] += 1
            print(f"listing {c.iso(s[0])}..{c.iso(s[1])} failed: {e!r}")
            return []
    with ThreadPoolExecutor(4) as ex:
        parts = list(ex.map(one, slices))
    seen, out = set(), []
    for part in parts:
        for m in part:
            if m.get("id") not in seen:
                seen.add(m.get("id"))
                out.append(m)
    return out


def read_book(c, token: str):
    """(bids best first, asks best first) of a CLOB token, or None if the book cannot be read."""
    try:
        b = c.get(f"{CLOB}/book", token_id=token)
    except Exception:  # noqa: BLE001
        return None
    bids = sorted(((float(x["price"]), float(x["size"])) for x in b.get("bids") or []), reverse=True)
    asks = sorted((float(x["price"]), float(x["size"])) for x in b.get("asks") or [])
    return bids, asks


def clob_market(c, cid: str) -> dict | None:
    try:
        return c.get(f"{CLOB}/markets/{cid}")
    except Exception:  # noqa: BLE001
        return None


def payout_yes(cm: dict | None) -> float | None:
    """$ per YES share once the market has resolved: 1 or 0 from the winner flag, 0.5 for a 50-50 resolution."""
    if not cm or not cm.get("closed"):
        return None
    toks = cm.get("tokens") or []
    for t in toks:
        if t.get("winner"):
            return 1.0 if str(t.get("outcome", "")).lower() == "yes" else 0.0
    px = [float(t.get("price") or 0) for t in toks]
    if len(px) == 2 and all(abs(x - 0.5) < 0.01 for x in px) and not cm.get("accepting_orders"):
        return 0.5
    return None


# ---------- the rule (protocol.md, Rules) ----------

def excluded(m: dict, title: str, rx: dict) -> str | None:
    if m.get("sportsMarketType") or m.get("gameStartTime"):
        return "sports"
    text = f"{title} || {m.get('question') or ''}"
    for k in ("sports", "asset_price", "weather", "mention"):
        if rx[k].search(text):
            return k
    return None


def fee_rate(m: dict, p: dict) -> tuple[float, float]:
    fs = m.get("feeSchedule") or {}
    try:
        r = float(fs.get("rate")) if fs.get("rate") is not None else p["default_fee_rate"]
    except (TypeError, ValueError):
        r = p["default_fee_rate"]
    try:
        e = float(fs.get("exponent")) if fs.get("exponent") is not None else 1.0
    except (TypeError, ValueError):
        e = 1.0
    return r, e


def fee_ps(rate: float, exp_: float, px: float) -> float:
    """Taker fee a share at price px: rate × (px(1 − px))^exponent (gamma feeSchedule)."""
    return rate * (px * (1 - px)) ** exp_


def walk(levels: list, usd: float) -> float | None:
    """Average price paid to buy `usd` dollars from (price, size) levels, best first; None if the book is too thin."""
    need, cost, sh = usd, 0.0, 0.0
    for px, sz in levels:
        if px <= 0:
            continue
        take = min(need, px * sz)
        cost += take
        sh += take / px
        need -= take
        if need <= 1e-9:
            return round(cost / sh, 6)
    return None


def side_prices(book, usd: float) -> dict:
    """Walked ask of each side for `usd`: YES from the YES asks; NO from the YES bids (a NO ask is 1 − a YES bid)."""
    bids, asks = book
    return {"yes": walk(asks, usd), "no": walk([(round(1 - px, 6), sz) for px, sz in bids], usd)}


def eligible_markets(c, p: dict, rx: dict, rows: list[dict], now, end_stage, n: Counter) -> dict:
    """Event id -> {title, first_start, markets[]} for markets passing the listing rules (protocol.md, Rules 1-2)."""
    evs: dict = {}
    lo, hi = now + timedelta(days=p["life_min_days"]), now + timedelta(days=p["life_max_days"])
    hi = min(hi, end_stage - timedelta(days=p["end_buffer_days"]))
    for m in rows:
        ev = ((m.get("events") or [{}])[0] or {})
        if not ev.get("id") or not m.get("endDate") or not m.get("startDate") or not m.get("conditionId"):
            continue
        toks, outs = jl(m.get("clobTokenIds")), [str(x).lower() for x in jl(m.get("outcomes"))]
        if outs != ["yes", "no"] or len(toks) != 2 or not m.get("enableOrderBook") or m.get("closed") \
                or not m.get("active") or m.get("acceptingOrders") is False:
            continue
        start, end = c.parse(m["startDate"]), c.parse(m["endDate"])
        if start > now or start < now - timedelta(hours=p["window_hours"]):
            continue
        n["yes_no_new"] += 1
        why = excluded(m, ev.get("title") or "", rx)
        if why:
            n[f"excluded_{why}"] += 1
            continue
        if not (lo <= end <= hi):
            n["excluded_life"] += 1
            continue
        r, e = fee_rate(m, p)
        e_ = evs.setdefault(str(ev["id"]), {"title": ev.get("title") or m.get("question"), "first_start": start,
                                            "markets": []})
        e_["first_start"] = min(e_["first_start"], start)
        e_["markets"].append({"id": str(m["id"]), "cid": m["conditionId"], "token": str(toks[0]),
                              "question": m.get("question") or "", "desc": (m.get("description") or "")[:700],
                              "end": c.iso(end), "fee_rate": r, "fee_exp": e, "neg_risk": bool(m.get("negRisk"))})
    return evs


def s1_snapshot(c, p: dict, ev: dict, n: Counter) -> list[dict]:
    """First book read: the event's markets with a two-sided book, spread ≤ max_spread and midpoint inside
    [mid_min, mid_max]; the tightest `max_markets_per_event` of them (then by id)."""
    ms = sorted(ev["markets"], key=lambda x: int(x["id"]) if x["id"].isdigit() else 0)
    ms = ms[:p["max_markets_listed_per_event"]]
    with ThreadPoolExecutor(8) as ex:
        books = list(ex.map(lambda x: read_book(c, x["token"]), ms))
    out = []
    for x, bk in zip(ms, books):
        n["s1_books"] += 1
        if not bk or not bk[0] or not bk[1]:
            continue
        bb, ba = bk[0][0][0], bk[1][0][0]
        mid, spread = (bb + ba) / 2, ba - bb
        if spread > p["max_spread"] + EPS or spread <= 0 or not (p["mid_min"] <= mid <= p["mid_max"]):
            continue
        out.append({**x, "s1": {"at": c.iso(c.now()), "bid": bb, "ask": ba, "mid": round(mid, 6),
                                "spread": round(spread, 6), **side_prices(bk, p["stake_usd"])}})
    out.sort(key=lambda x: (x["s1"]["spread"], int(x["id"]) if x["id"].isdigit() else 0))
    return out[:p["max_markets_per_event"]]


def parse_forecasts(text: str, ids: set) -> dict:
    hits = list(re.finditer(r'\{\s*"forecasts"', text or ""))
    if not hits:
        return {}
    try:
        obj, _ = json.JSONDecoder().raw_decode(text[hits[-1].start():])
    except json.JSONDecodeError:
        return {}
    out = {}
    for f in obj.get("forecasts") or []:
        try:
            k, v = str(f["id"]), float(f["p_yes"])
        except (KeyError, TypeError, ValueError):
            continue
        if k in ids and 0.0 <= v <= 1.0:
            out[k] = v
    return out


def ask_model(ctx, ev: dict, mk: list[dict]) -> dict:
    c, p = ctx.c, ctx.params
    L = p["llm"]
    lines = [f"{i}. id={x['id']} | question: {x['question']} | scheduled end: {x['end'][:10]}\n"
             f"   rules: {' '.join(x['desc'].split())}" for i, x in enumerate(mk, 1)]
    prompt = PROMPT.format(today=c.iso(ctx.now)[:16].replace("T", " "), title=ev["title"],
                           markets="\n".join(lines), ids=", ".join(x["id"] for x in mk))
    deny = tuple(f"WebFetch(domain:{d})" for dom in p["deny_domains"] for d in (dom, f"www.{dom}"))
    r = c.llm(prompt, eid=ctx.id, model=L["model"], effort=L["effort"], tools=L["tools"], deny=deny,
              budget_usd=L["budget_usd"], timeout_s=L["timeout_s"])
    return {"ok": r.get("ok"), "p_yes": parse_forecasts(r.get("text", ""), {x["id"] for x in mk}),
            "cost_usd": r.get("cost_usd") or 0, "error": (r.get("error") or "")[-200:]}


def choose(p: dict, mk: list[dict], fc: dict) -> dict | None:
    """The (market, side) with the largest edge = model probability − walked S1 ask − fee a share, if ≥ theta."""
    best = None
    for x in mk:
        py = fc.get(x["id"])
        if py is None:
            continue
        for side in ("yes", "no"):
            a = x["s1"][side]
            if a is None or not (p["side_ask_min"] - EPS <= a <= p["side_ask_max"] + EPS):
                continue
            q = py if side == "yes" else 1 - py
            edge = q - a - fee_ps(x["fee_rate"], x["fee_exp"], a)
            key = (round(edge, 9), x["id"], side)
            if edge >= p["theta"] - EPS and (best is None or key > best[0]):
                best = (key, {"market": x["id"], "side": side, "q": q, "s1_price": a, "edge": round(edge, 6)})
    return best[1] if best else None


def placebo(mk: list[dict], p: dict, key: str) -> dict | None:
    """Information only: a side picked by a hash of the event id among the S1 sides priced side_ask_min..max."""
    opts = [(x["id"], s, x["s1"][s], x["fee_rate"], x["fee_exp"]) for x in mk for s in ("yes", "no")
            if x["s1"][s] is not None and p["side_ask_min"] - EPS <= x["s1"][s] <= p["side_ask_max"] + EPS]
    if not opts:
        return None
    i = int(hashlib.sha256(key.encode()).hexdigest(), 16) % len(opts)
    mid, s, a, r, e = opts[i]
    return {"market": mid, "side": s, "price": a, "fee_ps": round(fee_ps(r, e, a), 6)}


def ensure_cli() -> bool:
    if shutil.which("claude"):
        return True
    if os.environ.get("GITHUB_ACTIONS"):   # the same install lab/tick.py claude_bin() runs for roles
        try:
            subprocess.run(["npm", "install", "-g", "@anthropic-ai/claude-code"], capture_output=True, timeout=300)
        except (OSError, subprocess.TimeoutExpired):
            return False
    return bool(shutil.which("claude"))


# ---------- the experiment ----------

def settle_and_mark(ctx, pos: dict, fcs: list[dict], res: dict, marks: dict, n: Counter) -> list[dict]:
    """Resolve open positions and forecast markets past their scheduled end; mark open positions at their bid."""
    c, p, now = ctx.c, ctx.params, ctx.now
    todo = {}
    for x in pos.values():
        if x["market"] not in res:
            todo[x["market"]] = (x["cid"], x)
    late = []
    for f in fcs:
        for m in f.get("markets", []):
            if m["id"] not in res and m["id"] not in todo and c.parse(m["end"]) <= now:
                late.append((m["end"], m["id"], m["cid"]))
    for _, mid, cid in sorted(late)[:max(0, p["resolve_max_per_tick"] - len(todo))]:
        todo[mid] = (cid, None)
    keys = list(todo)
    with ThreadPoolExecutor(8) as ex:
        cms = list(ex.map(lambda k: clob_market(c, todo[k][0]), keys))
    new = []
    to_mark = []
    for k, cm in zip(keys, cms):
        py = payout_yes(cm)
        if py is not None:
            row = {"key": k, "cid": todo[k][0], "payout_yes": py, "at": c.iso(now)}
            new.append(row)
            res[k] = row
        elif todo[k][1] is not None:
            to_mark.append(todo[k][1])
    with ThreadPoolExecutor(8) as ex:
        books = list(ex.map(lambda x: read_book(c, x["token"]), to_mark[:p["mark_open_max"]]))
    for x, bk in zip(to_mark, books):
        if not bk:
            continue
        bids, asks = bk
        bid = (bids[0][0] if bids else 0.0) if x["side"] == "yes" else (round(1 - asks[0][0], 6) if asks else 0.0)
        marks[x["key"]] = {"bid": bid, "at": c.iso(now)}
    if new:
        c.append_jsonl(ctx.state / "resolved.jsonl", new)
    n["resolved_new"] += len(new)
    return new


def step(ctx) -> dict:
    c, p, now = ctx.c, ctx.params, ctx.now
    t0 = time.monotonic()
    start, end = stage_window(ctx)
    pos = first_by_key(c.read_jsonl(ctx.state / "positions.jsonl"))
    fcs = list(first_by_key(c.read_jsonl(ctx.state / "forecasts.jsonl")).values())
    res = first_by_key(c.read_jsonl(ctx.state / "resolved.jsonl"))
    marks = c.read_json(ctx.state / "marks.json", {})
    n: Counter = Counter()
    out: dict = {}
    # 1) resolve and mark (a stage's result is frozen at its close)
    settle_and_mark(ctx, pos, fcs, res, marks, n)
    c.write_json(ctx.state / "marks.json", marks)
    # 2) the stage closes once, at the first tick at or after its end
    if now >= end:
        if not close_path(ctx, start).exists():
            c.write_json(close_path(ctx, start), {"at": c.iso(now), "marks": marks})
            out["closed_stage"] = c.iso(start)
        c.append_jsonl(ctx.state / "ticks.jsonl", {"at": c.iso(now), **n})
        return {**out, **n, "note": "stage over: resolving only"}
    # 3) the weekly early-stop tests, once per checkpoint day (protocol.md, Early stop)
    cp = checkpoint(ctx, start, end, pos, res, marks)
    if cp:
        out["checkpoint"] = cp
    # 4) new forecasts, within the daily and per-tick caps
    done_ev = {f["key"] for f in fcs}
    today = c.iso(now)[:10]
    used = sum(1 for f in fcs if f["at"][:10] == today)
    room = min(p["forecasts_per_tick"], p["forecasts_per_day"] - used)
    if ctx.test:
        room = min(room, p["test_forecasts"])
    if room <= 0:
        c.append_jsonl(ctx.state / "ticks.jsonl", {"at": c.iso(now), **n, "note": "daily cap"})
        return {**out, **n, "note": "daily forecast cap reached"}
    rx = {k: re.compile(v, re.I) for k, v in p["exclude"].items()}
    rows = list_new(c, p, now, n)
    n["listed"] = len(rows)
    evs = eligible_markets(c, p, rx, rows, now, end, n)
    order = sorted((k for k in evs if k not in done_ev), key=lambda k: (-evs[k]["first_start"].timestamp(), k))
    n["events_eligible"] = len(order)
    jobs = []
    for k in order:
        if len(jobs) >= room or time.monotonic() - t0 > p["tick_budget_s"] - p["llm"]["timeout_s"] - 120:
            break
        mk = s1_snapshot(c, p, evs[k], n)
        if mk:
            jobs.append((k, evs[k], mk))
        else:
            n["events_no_book"] += 1
    if not jobs:
        c.append_jsonl(ctx.state / "ticks.jsonl", {"at": c.iso(now), **n})
        return {**out, **n, "forecasts": 0}
    if not ensure_cli():
        n["llm_unavailable"] += 1
        c.append_jsonl(ctx.state / "ticks.jsonl", {"at": c.iso(now), **n})
        return {**out, **n, "forecasts": 0, "note": "claude CLI unavailable: nothing forecast"}

    def run(job):
        k, ev, mk = job
        t_s1 = time.monotonic()
        r = ask_model(ctx, ev, mk)
        pick = choose(p, mk, r["p_yes"]) if r["p_yes"] else None
        fill = None
        if pick:
            wait = p["fill_wait_s"] - (time.monotonic() - t_s1)
            if wait > 0:
                time.sleep(wait)
            x = next(m for m in mk if m["id"] == pick["market"])
            bk = read_book(c, x["token"])
            s2 = side_prices(bk, p["stake_usd"])[pick["side"]] if bk else None
            bid = None
            if bk:
                bid = (bk[0][0][0] if bk[0] else 0.0) if pick["side"] == "yes" else \
                    (round(1 - bk[1][0][0], 6) if bk[1] else 0.0)
            fill = {"at": c.iso(c.now()), "price": s2, "bid": bid}
        return k, ev, mk, r, pick, fill

    with ThreadPoolExecutor(min(4, len(jobs))) as ex:
        results = list(ex.map(run, jobs))
    open_usd = sum(x["cost"] + x["fee"] for x in pos.values() if x["market"] not in res)
    f_rows, p_rows = [], []
    for k, ev, mk, r, pick, fill in results:
        if not r["ok"] and not r["cost_usd"] and not r["error"].startswith("timeout"):
            n["llm_failed_free"] += 1      # a call that failed before spending (e.g. no login): retried later
            continue
        status = "no_forecast" if not r["p_yes"] else ("no_edge" if not pick else "")
        if pick:
            x = next(m for m in mk if m["id"] == pick["market"])
            if fill["price"] is None:
                status = "missed_thin_book"
            elif fill["price"] > pick["s1_price"] + p["fill_tolerance"] + EPS:
                status = "missed_price_moved"
            elif open_usd + p["stake_usd"] > p["max_open_usd"] + EPS:
                status = "capacity"
            else:
                a = fill["price"]
                sh = p["stake_usd"] / a
                fee = sh * fee_ps(x["fee_rate"], x["fee_exp"], a)
                p_rows.append({"key": k, "event": k, "title": ev["title"][:160], "market": x["id"], "cid": x["cid"],
                               "token": x["token"], "question": x["question"][:200], "side": pick["side"],
                               "decided_at": x["s1"]["at"], "at": fill["at"], "s1_price": pick["s1_price"],
                               "price": a, "q_model": round(pick["q"], 4), "edge_s1": pick["edge"],
                               "shares": round(sh, 6), "cost": round(p["stake_usd"], 6), "fee": round(fee, 6),
                               "bid": fill["bid"], "end": x["end"]})
                marks[k] = {"bid": fill["bid"], "at": fill["at"]}
                open_usd += p["stake_usd"] + fee
                status = "bought"
        n[f"forecast_{status}"] += 1
        f_rows.append({"key": k, "at": c.iso(now), "title": ev["title"][:160], "ok": r["ok"],
                       "cost_usd": r["cost_usd"], "error": r["error"], "status": status, "pick": pick, "fill": fill,
                       "placebo": placebo(mk, p, k),
                       "markets": [{"id": x["id"], "cid": x["cid"], "token": x["token"], "end": x["end"],
                                    "question": x["question"][:200], "fee_rate": x["fee_rate"],
                                    "fee_exp": x["fee_exp"], "s1": x["s1"], "p_yes": r["p_yes"].get(x["id"])}
                                   for x in mk]})
    c.append_jsonl(ctx.state / "forecasts.jsonl", f_rows)
    if p_rows:
        c.append_jsonl(ctx.state / "positions.jsonl", p_rows)
    c.write_json(ctx.state / "marks.json", marks)
    cost = round(sum(r["cost_usd"] for _, _, _, r, _, _ in results), 4)
    c.append_jsonl(ctx.state / "ticks.jsonl", {"at": c.iso(now), **n, "llm_cost_usd": cost,
                                               "seconds": round(time.monotonic() - t0)})
    return {**out, **n, "forecasts": len(f_rows), "bought": len(p_rows), "llm_cost_usd": cost}


# ---------- the book ----------

def tally(c, p: dict, mine: list[dict], res: dict, marks: dict, cut) -> dict:
    T = {"pnl": {}, "stress": 0.0, "res_r": [], "n_res": 0, "open_cost": 0.0, "realized": 0.0, "staked": 0.0,
         "wins": [], "fills": [], "by_side": Counter()}
    for x in mine:
        r = res.get(x["market"])
        T["staked"] += x["cost"] + x["fee"]
        if r and (cut is None or c.parse(r["at"]) <= cut):
            pay = r["payout_yes"] if x["side"] == "yes" else 1 - r["payout_yes"]
            T["n_res"] += 1
            T["res_r"].append((x["shares"] * pay - x["cost"] - x["fee"]) / (x["cost"] + x["fee"]))
            T["wins"].append(pay)
            T["fills"].append(x["price"])
            T["realized"] += x["shares"] * pay - x["cost"] - x["fee"]
        else:
            pay = float((marks.get(x["key"]) or {}).get("bid") or x.get("bid") or 0.0)
            T["open_cost"] += x["cost"] + x["fee"]
        v = x["shares"] * pay - x["cost"] - x["fee"]
        T["pnl"][x["key"]] = v
        T["by_side"][x["side"]] += v
        T["stress"] += v - p["stress_per_share"] * x["shares"]
    return T


def assess(ctx, start, end, pos: dict, res: dict, marks: dict) -> dict:
    """protocol.md, Early stop. early_pass: every pass condition holds pro-rated to the days elapsed, with the luck bar
    raised by 1.0. futile: the resolved per-dollar mean plus 1.3 standard errors, earned on the open stakes and on new
    stakes at the pace so far until new buys stop (life_min_days + end_buffer_days before the end), leaves the bank
    below the money bar."""
    c, p, now = ctx.c, ctx.params, ctx.now
    mine = [x for x in pos.values() if start <= c.parse(x["at"]) < end]
    T = tally(c, p, mine, res, marks, None)
    bank, pnl = p["bank_usd"], T["pnl"]
    el = max((min(now, end) - start).total_seconds() / 86400, 1e-9)
    last_buy = end - timedelta(days=p["life_min_days"] + p["end_buffer_days"])
    rem = max((last_buy - now).total_seconds() / 86400, 0.0)
    total = sum(pnl.values())
    best = max(pnl, key=pnl.get) if pnl else None
    net = total / bank
    wo_best = (total - pnl[best]) / bank if best else 0.0
    m, t = c.mean_t(T["res_r"])
    se = (m / t) if (m is not None and t) else None
    n_reg = len(c.read_json(c.LAB / "registry.json", {"experiments": []}).get("experiments", []))
    t_bar = c.luck_bar(n_reg) + p["early_pass_t_add"]
    money_now = p["money_bar_monthly"] * el / 30
    early = bool(T["n_res"] >= p["min_units_for_flags"] and t is not None and t >= t_bar and net >= money_now
                 and wo_best >= p["one_bet_bar_monthly"] * el / 30)
    e_hi = proj = pace = None
    futile = False
    if m is not None and se is not None and T["n_res"] >= p["min_units_for_flags"]:
        e_hi = m + p["futility_se_mult"] * se
        pace = T["staked"] / el
        proj = (T["realized"] + e_hi * (T["open_cost"] + pace * rem)) / bank
        futile = proj < p["money_bar_monthly"] * p["forward_days"] / 30
    return {"elapsed_days": round(el, 3), "net_pct": net, "net_wo_best_pct": wo_best, "t": t, "t_bar_early": t_bar,
            "money_bar_now": money_now, "resolved": T["n_res"], "mean_per_usd": m, "se_per_usd": se,
            "optimistic_per_usd": e_hi, "staked_per_day": pace, "projected_end_net_pct": proj,
            "early_pass": early, "futile": futile}


def checkpoint(ctx, start, end, pos: dict, res: dict, marks: dict) -> dict | None:
    """Record the early-stop tests once per checkpoint day of this stage (keys: stage start, day)."""
    c, p = ctx.c, ctx.params
    el = (ctx.now - start).total_seconds() / 86400
    f = ctx.state / "checkpoints.jsonl"
    have = {(r.get("stage"), r.get("day")) for r in c.read_jsonl(f)}
    due = [k for k in p["checkpoint_days"] if el >= k and (c.iso(start), k) not in have]
    if not due:
        return None
    a = assess(ctx, start, end, pos, res, marks)
    c.append_jsonl(f, [{"stage": c.iso(start), "day": k, "at": c.iso(ctx.now), **a} for k in due])
    return {"days": due, "early_pass": a["early_pass"], "futile": a["futile"]}


def brier(c, fcs: list[dict], res: dict, cut) -> dict:
    """Per forecast event: mean over its resolved markets (50-50 results left out) of (p − y)² − (mid − y)², where mid
    is the S1 midpoint. Negative favours the model. One unit per event."""
    diffs, nm = [], 0
    for f in fcs:
        d = []
        for m in f.get("markets", []):
            r = res.get(m["id"])
            if m.get("p_yes") is None or not r or r["payout_yes"] not in (0.0, 1.0):
                continue
            if cut is not None and c.parse(r["at"]) > cut:
                continue
            y = r["payout_yes"]
            d.append((m["p_yes"] - y) ** 2 - (m["s1"]["mid"] - y) ** 2)
        if d:
            diffs.append(sum(d) / len(d))
            nm += len(d)
    m, t = c.mean_t(diffs)
    return {"events": len(diffs), "markets": nm, "mean_diff": m, "t": t}


def placebo_book(fcs: list[dict], res: dict) -> dict:
    rs = []
    for f in fcs:
        pl = f.get("placebo")
        r = res.get(pl["market"]) if pl else None
        if not r:
            continue
        pay = r["payout_yes"] if pl["side"] == "yes" else 1 - r["payout_yes"]
        rs.append((pay - pl["price"] - pl["fee_ps"]) / (pl["price"] + pl["fee_ps"]))
    return {"resolved": len(rs), "mean_per_usd": (sum(rs) / len(rs)) if rs else None}


def metrics(ctx) -> dict:
    c, p, now = ctx.c, ctx.params, ctx.now
    start, end = stage_window(ctx)
    pos = first_by_key(c.read_jsonl(ctx.state / "positions.jsonl"))
    fcs_all = c.read_jsonl(ctx.state / "forecasts.jsonl")
    fmap = first_by_key(fcs_all)
    res = first_by_key(c.read_jsonl(ctx.state / "resolved.jsonl"))
    close = c.read_json(close_path(ctx, start))
    cut = c.parse(close["at"]) if close.get("at") else None
    marks = close.get("marks") if close.get("at") else c.read_json(ctx.state / "marks.json", {})
    mine = [x for x in pos.values() if start <= c.parse(x["at"]) < end]
    fcs = [f for f in fmap.values() if start <= c.parse(f["at"]) < end]
    T = tally(c, p, mine, res, marks, cut)
    bank, pnl = p["bank_usd"], T["pnl"]
    total = sum(pnl.values())
    net = total / bank if mine else None
    best = max(pnl, key=pnl.get) if pnl else None
    m_r, t = c.mean_t(T["res_r"])
    el = (min(now, cut or now, end) - start).total_seconds() / 86400
    day = max(0, int(el))
    B = brier(c, fcs, res, cut)
    flags = []
    if B["events"] >= p["falsifier_min_events"] and B["t"] is not None and B["t"] >= p["falsifier_brier_t"]:
        flags.append("falsified")
    elif T["n_res"] >= p["falsifier_min_positions"] and m_r is not None and t is not None \
            and m_r <= p["falsifier_mean_per_usd"] and t <= p["falsifier_money_t"]:
        flags.append("falsified")
    cps = [r for r in c.read_jsonl(ctx.state / "checkpoints.jsonl") if r.get("stage") == c.iso(start)]
    last_cp = max(cps, key=lambda r: r["day"]) if cps else None
    if last_cp and last_cp.get("early_pass"):
        flags.append("early_pass")
    if last_cp and last_cp.get("futile"):
        flags.append("futile")
    if now >= end:
        flags.append("end")
    if len(c.read_jsonl(ctx.state / "positions.jsonl")) != len(pos) or len(fcs_all) != len(fmap) or \
            len(c.read_jsonl(ctx.state / "resolved.jsonl")) != len(res):
        flags.append("duplicate_rows")
    win = sum(T["wins"]) / len(T["wins"]) if T["wins"] else None
    fill = sum(T["fills"]) / len(T["fills"]) if T["fills"] else None
    usd_month = (total * 30 / el) if (mine and el >= 1) else None
    if mine:
        head = (f"{net:+.2%} ({total:+.0f} $) за {day}/{p['forward_days']} дн; ставок {len(mine)}, "
                f"решено {T['n_res']}; прогнозов {len(fcs)}")
    else:
        head = f"старт {c.iso(start)[:10]}; прогнозов {len(fcs)}, ставок пока нет"
    n_reg = len(c.read_json(c.LAB / "registry.json", {"experiments": []}).get("experiments", []))
    st = Counter(f.get("status") for f in fcs)
    return {"headline": head[:70], "day": day, "days": p["forward_days"], "units": T["n_res"],
            "net_pct": net, "monthly_pct": (net * 30 / el) if (net is not None and el >= 1) else None,
            "bank_usd": bank, "stake_usd": p["stake_usd"], "net_usd": round(total, 2) if mine else None,
            "usd_month": round(usd_month, 2) if usd_month is not None else None,
            "net_stress_usd": round(T["stress"], 2) if mine else None,
            "money_bar_usd": round(bank * p["money_bar_monthly"] * p["forward_days"] / 30, 2),
            "control_net_pct": 0.0, "t": t, "luck_bar_now": c.luck_bar(n_reg),
            "net_stress_pct": T["stress"] / bank if mine else None,
            "net_wo_best_pct": (total - pnl[best]) / bank if best else None, "best_event": best,
            "mean_per_usd": m_r, "pnl_by_side": {k: round(v, 2) for k, v in T["by_side"].items()},
            "positions": len(mine), "resolved": T["n_res"], "win_rate": win, "mean_fill": fill,
            "open_usd": round(T["open_cost"], 2), "staked_usd": round(T["staked"], 2),
            "forecasts": len(fcs), "forecast_status": dict(st),
            "llm_cost_usd": round(sum(f.get("cost_usd") or 0 for f in fcs), 2),
            "brier_vs_mid": B, "placebo": placebo_book(fcs, res), "checkpoint": last_cp,
            "stage_start": c.iso(start), "stage_end": c.iso(end), "closed_at": close.get("at"), "flags": flags}
