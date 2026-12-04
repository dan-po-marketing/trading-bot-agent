"""Notes (lead directive 2, item 3): the flow a short-hold twin of E4 would see. Counts only.

How many new Polymarket questions a day end 1-13 days after listing, pass E4's exclusions and listing rules, and have
a book that E4's first read (S1) accepts with a side that a $5 walk clears inside E4's price band?

It replays no rule: no model, no forecast, no outcome, no resolved price, no trade and no profit. Live books are read
only for the S1 acceptance test (two-sided, spread <= 6c, midpoint 0.05-0.95, a side's $5 walked ask 0.35-0.92).

Steps:
1. gamma /markets, open markets listed by startDate in 3-hour slices over the last DAYS days (as E4 lists them).
2. E4's listing rules and exclusions (its params.json, read-only) on each market, then the life buckets:
   twin = ends 1-13 days after listing (life from startDate) and still open; twin_now = ends 1-13 days from now;
   E4 = ends 14-150 days from now (E4's own window, for comparison with its tick counts).
3. For the last 24 hours only: S1 books of every twin_now event's markets (the first 30 by id, as E4 reads them).

Output: work/survey.json and a printed summary.
Run: .venv/bin/python -I lab/tick.py --run screens 2026-12-03-notes-short-hold-survey/survey.py
"""
from __future__ import annotations

import json
import re
from collections import Counter, defaultdict
from concurrent.futures import ThreadPoolExecutor
from datetime import timedelta

from lab import common as c

HERE = c.ROOT / "screens" / "2026-12-03-notes-short-hold-survey"
E4 = json.loads((c.ROOT / "experiments" / "E4-llm-early" / "params.json").read_text())
RX = {k: re.compile(v, re.I) for k, v in E4["exclude"].items()}
GAMMA = "https://gamma-api.polymarket.com/markets"
CLOB = "https://clob.polymarket.com"
CAP = 2100
DAYS = 7
EPS = 1e-9
TWIN_MIN, TWIN_MAX = 1.0, 13.0


def jl(s) -> list:
    if isinstance(s, list):
        return s
    try:
        v = json.loads(s or "[]")
        return v if isinstance(v, list) else []
    except (TypeError, json.JSONDecodeError):
        return []


def list_slice(a, b) -> list[dict]:
    rows, off = [], 0
    while True:
        page = c.get(GAMMA, start_date_min=c.iso(a), start_date_max=c.iso(b), closed="false", limit=100, offset=off)
        rows += page
        if len(page) < 100:
            return rows
        off += 100
        if off >= CAP:
            raise OverflowError


def list_window(a, b, depth: int = 0) -> list[dict]:
    try:
        return list_slice(a, b)
    except OverflowError:
        if depth >= 6:
            print(f"slice {c.iso(a)}..{c.iso(b)} still over the cap at depth 6: truncated")
            return []
        mid = a + (b - a) / 2
        return list_window(a, mid, depth + 1) + list_window(mid, b, depth + 1)
    except Exception as e:  # noqa: BLE001 - a failed slice is reported, not filled
        print(f"slice {c.iso(a)}..{c.iso(b)} failed: {e!r}")
        return []


def excluded(m: dict, title: str) -> str | None:
    """E4's exclusions (exp.py `excluded`), unchanged."""
    if m.get("sportsMarketType") or m.get("gameStartTime"):
        return "sports"
    text = f"{title} || {m.get('question') or ''}"
    for k in ("sports", "asset_price", "weather", "mention"):
        if RX[k].search(text):
            return k
    return None


def read_book(token: str):
    try:
        b = c.get(f"{CLOB}/book", token_id=token)
    except Exception:  # noqa: BLE001
        return None
    bids = sorted(((float(x["price"]), float(x["size"])) for x in b.get("bids") or []), reverse=True)
    asks = sorted((float(x["price"]), float(x["size"])) for x in b.get("asks") or [])
    return bids, asks


def walk(levels: list, usd: float) -> float | None:
    need, cost, sh = usd, 0.0, 0.0
    for px, sz in levels:
        if px <= 0:
            continue
        take = min(need, px * sz)
        cost += take
        sh += take / px
        need -= take
        if need <= 1e-9:
            return cost / sh
    return None


def s1_ok(bk) -> tuple[bool, bool]:
    """(E4's S1 accepts the market, and a side's $5 walked ask lies in E4's band side_ask_min..side_ask_max)."""
    if not bk or not bk[0] or not bk[1]:
        return False, False
    bb, ba = bk[0][0][0], bk[1][0][0]
    mid, spread = (bb + ba) / 2, ba - bb
    if spread > E4["max_spread"] + EPS or spread <= 0 or not (E4["mid_min"] <= mid <= E4["mid_max"]):
        return False, False
    yes = walk(bk[1], E4["stake_usd"])
    no = walk([(1 - px, sz) for px, sz in bk[0]], E4["stake_usd"])
    band = any(a is not None and E4["side_ask_min"] - EPS <= a <= E4["side_ask_max"] + EPS for a in (yes, no))
    return True, band


def q(xs, ps=(0.1, 0.25, 0.5, 0.75, 0.9)):
    xs = sorted(x for x in xs if x is not None)
    if not xs:
        return None
    return {f"p{int(p * 100)}": round(xs[min(len(xs) - 1, int(p * len(xs)))], 3) for p in ps} | {"n": len(xs)}


def main() -> None:
    now = c.now()
    start = now - timedelta(days=DAYS)
    slices, t = [], start
    while t < now:
        slices.append((t, min(now, t + timedelta(hours=E4["listing_slice_hours"]))))
        t += timedelta(hours=E4["listing_slice_hours"])
    with ThreadPoolExecutor(4) as ex:
        parts = list(ex.map(lambda s: list_window(*s), slices))
    seen, rows = set(), []
    for part in parts:
        for m in part:
            if m.get("id") not in seen:
                seen.add(m.get("id"))
                rows.append(m)
    print(f"open markets listed {c.iso(start)}..{c.iso(now)}: {len(rows)}")

    n = defaultdict(Counter)                     # day index (0 = last 24 h) -> counts
    ev_twin = defaultdict(lambda: defaultdict(list))
    ev_e4 = defaultdict(set)
    twin_now: dict = {}                          # last 24 h, life 1-13 days from now: event -> markets
    life_twin = []
    for m in rows:
        if not m.get("startDate") or not m.get("endDate") or not m.get("conditionId"):
            continue
        s, e = c.parse(m["startDate"]), c.parse(m["endDate"])
        if s > now or s < start:
            continue
        d = int((now - s).total_seconds() // 86400)
        ev = ((m.get("events") or [{}])[0] or {})
        if not ev.get("id"):
            continue
        toks, outs = jl(m.get("clobTokenIds")), [str(x).lower() for x in jl(m.get("outcomes"))]
        if outs != ["yes", "no"] or len(toks) != 2 or not m.get("enableOrderBook") or m.get("closed") \
                or not m.get("active") or m.get("acceptingOrders") is False:
            continue
        n[d]["yes_no_new"] += 1
        why = excluded(m, ev.get("title") or "")
        if why:
            n[d][f"excluded_{why}"] += 1
            continue
        n[d]["passed_exclusions"] += 1
        life_s = (e - s).total_seconds() / 86400
        life_n = (e - now).total_seconds() / 86400
        if TWIN_MIN <= life_s <= TWIN_MAX and e > now:
            n[d]["twin_markets"] += 1
            ev_twin[d][str(ev["id"])].append(m)
            life_twin.append(life_s)
        elif life_s < TWIN_MIN:
            n[d]["life_under_1d"] += 1
        if E4["life_min_days"] <= life_n <= E4["life_max_days"]:
            n[d]["e4_markets"] += 1
            ev_e4[d].add(str(ev["id"]))
        if d == 0 and TWIN_MIN <= life_n <= TWIN_MAX:
            twin_now.setdefault(str(ev["id"]), {"title": ev.get("title") or m.get("question") or "", "markets": []})
            twin_now[str(ev["id"])]["markets"].append({"id": str(m["id"]), "token": str(toks[0]), "life_now": life_n})

    # S1 books, last 24 h, twin_now events (E4 reads the first max_markets_listed_per_event markets by id)
    jobs = []
    for k, v in twin_now.items():
        ms = sorted(v["markets"], key=lambda x: int(x["id"]) if x["id"].isdigit() else 0)
        for x in ms[:E4["max_markets_listed_per_event"]]:
            jobs.append((k, x))
    with ThreadPoolExecutor(8) as ex:
        books = list(ex.map(lambda j: read_book(j[1]["token"]), jobs))
    ev_s1, ev_band = set(), set()
    reads = Counter()
    for (k, x), bk in zip(jobs, books):
        reads["books_read"] += 1
        if bk is None:
            reads["book_error"] += 1
            continue
        ok, band = s1_ok(bk)
        if ok:
            reads["s1_markets"] += 1
            ev_s1.add(k)
            if band:
                reads["s1_band_markets"] += 1
                ev_band.add(k)
    ev_life = {k: min(x["life_now"] for x in v["markets"]) for k, v in twin_now.items()}
    per_day = {}
    for d in range(DAYS):
        per_day[d] = {**dict(n[d]), "twin_events": len(ev_twin[d]), "e4_events": len(ev_e4[d])}
    out = {
        "at": c.iso(now), "window_days": DAYS, "listed": len(rows),
        "per_day_back": per_day,
        "note_per_day": "day 0 = the last 24 hours, day 1 = 24-48 hours ago, ...; open markets only, so for days >= 1 "
                        "the twin counts are lower bounds (markets that already closed are not listed)",
        "last_24h": {
            "twin_now_events": len(twin_now),
            "twin_now_markets": sum(len(v["markets"]) for v in twin_now.values()),
            **dict(reads),
            "events_with_s1_book": len(ev_s1),
            "events_with_s1_book_and_5usd_side_in_band": len(ev_band),
            "life_days_now_of_band_events": q([ev_life[k] for k in ev_band]),
            "markets_per_band_event": q([len(twin_now[k]["markets"]) for k in ev_band]),
            "band_event_titles": sorted(twin_now[k]["title"][:90] for k in ev_band),
        },
        "twin_life_days_from_listing": q(life_twin),
    }
    (HERE / "work").mkdir(parents=True, exist_ok=True)
    (HERE / "work" / "survey.json").write_text(json.dumps(out, indent=1))
    print(json.dumps({k: v for k, v in out.items() if k != "last_24h"}, indent=1))
    print(json.dumps({k: v for k, v in out["last_24h"].items() if k != "band_event_titles"}, indent=1))
    for x in out["last_24h"]["band_event_titles"]:
        print("  ", x)


if __name__ == "__main__":
    main()
