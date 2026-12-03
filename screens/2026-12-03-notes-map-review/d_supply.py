"""Map review 2026-12-03, family D (LLM judgment early in a market's life): how many new Polymarket questions a day
could a forward stage forecast, how long do they live, and what does a taker pay on their books?

A survey of the data's shape for the power arithmetic. It replays no rule: it reads no outcome, no resolved price
and no trade, and computes no profit. Live books are read only to measure spreads and depth.

Steps:
1. gamma /markets listed by startDate in 3-hour slices over the last DAYS days (open and closed), split when a slice
   fills gamma's 2,100-row cap.
2. Each market is classed from its own fields: sports (sportsMarketType or gameStartTime), up/down series ("Up or
   Down"), crypto price ladders, weather, mention markets, else "question".
3. For "question" markets started in the last BOOK_HOURS hours and still open: the CLOB book of the YES token.

Output: work/d_supply.json (counts, quantiles) and a printed summary.
Run: .venv/bin/python -I lab/tick.py --run screens 2026-12-03-notes-map-review/d_supply.py
"""
from __future__ import annotations

import json
import math
import re
import statistics
from collections import Counter, defaultdict
from concurrent.futures import ThreadPoolExecutor
from datetime import timedelta

from lab import common as c

HERE = c.ROOT / "screens" / "2026-12-03-notes-map-review"
GAMMA = "https://gamma-api.polymarket.com/markets"
BOOK = "https://clob.polymarket.com/book"
DAYS = 7
BOOK_HOURS = 48
CAP = 2100
CRYPTO = re.compile(r"\b(bitcoin|btc|ethereum|eth|solana|sol|xrp|dogecoin|doge|bnb|hyperliquid|hype|cardano|ada|"
                    r"litecoin|ltc|chainlink|link|sui|avax|shib|pepe|ton)\b", re.I)
PRICEWORD = re.compile(r"(above|below|between|reach|hit|dip|price|\$\d)", re.I)


def pt(s):
    return c.parse(s) if s else None


def klass(m: dict) -> str:
    q = m.get("question") or ""
    if m.get("sportsMarketType") or m.get("gameStartTime"):
        return "sports"
    if re.search(r"up or down", q, re.I):
        return "updown"
    if CRYPTO.search(q) and PRICEWORD.search(q):
        return "crypto_price"
    if re.search(r"temperature|°[CF]", q, re.I):
        return "weather"
    if re.search(r"\bsay\b|\bmention", q, re.I):
        return "mention"
    return "question"


def list_slice(a, b, closed: str) -> list[dict]:
    rows, off = [], 0
    while True:
        page = c.get(GAMMA, start_date_min=c.iso(a), start_date_max=c.iso(b), closed=closed, limit=100, offset=off)
        rows += page
        if len(page) < 100:
            return rows
        off += 100
        if off >= CAP:
            raise OverflowError


def list_window(a, b, closed: str) -> list[dict]:
    try:
        return list_slice(a, b, closed)
    except OverflowError:
        mid = a + (b - a) / 2
        return list_window(a, mid, closed) + list_window(mid, b, closed)
    except Exception as e:  # noqa: BLE001 - a failed slice is reported, not filled
        print(f"slice {c.iso(a)}..{c.iso(b)} closed={closed} failed: {e!r}")
        return []


def book(token: str):
    try:
        b = c.get(BOOK, token_id=token)
    except Exception:  # noqa: BLE001
        return None
    bids = sorted(((float(x["price"]), float(x["size"])) for x in b.get("bids") or []), reverse=True)
    asks = sorted((float(x["price"]), float(x["size"])) for x in b.get("asks") or [])
    return bids, asks


def q(xs, ps=(0.1, 0.25, 0.5, 0.75, 0.9)):
    xs = sorted(x for x in xs if x is not None)
    if not xs:
        return None
    return {f"p{int(p * 100)}": round(xs[min(len(xs) - 1, int(p * len(xs)))], 4) for p in ps} | {"n": len(xs)}


def main() -> None:
    end = c.now().replace(minute=0, second=0, microsecond=0)
    start = end - timedelta(days=DAYS)
    slices = []
    t = start
    while t < end:
        slices.append((t, t + timedelta(hours=3)))
        t += timedelta(hours=3)
    rows = []
    # Open markets only: gamma answered HTTP 500 to closed=true with a start-date window (check_filter.py, 12-03),
    # and the questions D needs live 10 days or more, so those started in the last DAYS days are still open.
    with ThreadPoolExecutor(4) as ex:
        for closed in ("false",):
            for part in ex.map(lambda s: list_window(s[0], s[1], closed), slices):
                rows += part
    seen, mk = set(), []
    for m in rows:
        if m.get("id") in seen:
            continue
        seen.add(m.get("id"))
        mk.append(m)
    print(f"markets listed: {len(mk)} (raw rows {len(rows)})")

    by_day = defaultdict(Counter)
    ev_day = defaultdict(lambda: defaultdict(set))
    ev_markets = defaultdict(set)
    life_q, life_q_binary = [], []
    fee_rates = Counter()
    for m in mk:
        s = pt(m.get("startDate") or m.get("createdAt"))
        e = pt(m.get("endDate"))
        if not s or s < start:
            continue
        k = klass(m)
        day = s.date().isoformat()
        by_day[day][k] += 1
        ev = ((m.get("events") or [{}])[0] or {}).get("id")
        ev_day[day][k].add(ev)
        if k == "question":
            ev_markets[ev].add(m.get("id"))
            fee_rates[str((m.get("feeSchedule") or {}).get("rate"))] += 1
    for m in mk:
        s, e = pt(m.get("startDate") or m.get("createdAt")), pt(m.get("endDate"))
        if not s or s < start or klass(m) != "question" or not e:
            continue
        ev = ((m.get("events") or [{}])[0] or {}).get("id")
        d = (e - s).total_seconds() / 86400
        life_q.append(d)
        if len(ev_markets[ev]) == 1:
            life_q_binary.append(d)

    days = sorted(by_day)
    per_day = {d: {"markets": dict(by_day[d]), "events": {k: len(v) for k, v in ev_day[d].items()}} for d in days}
    q_events = [len(ev_day[d]["question"]) for d in days]
    q_binary_events = []
    for d in days:
        q_binary_events.append(sum(1 for ev in ev_day[d]["question"] if len(ev_markets[ev]) == 1))
    q_events_life = []
    for d in days:
        n = 0
        for ev in ev_day[d]["question"]:
            n += 1
        q_events_life.append(n)

    # Live books of recent open question markets (shape only).
    recent = [m for m in mk if klass(m) == "question" and m.get("closed") is False and m.get("active")
              and (pt(m.get("startDate") or m.get("createdAt")) or start) >= end - timedelta(hours=BOOK_HOURS)]
    toks = []
    for m in recent:
        try:
            ids = json.loads(m.get("clobTokenIds") or "[]")
        except json.JSONDecodeError:
            ids = []
        if ids:
            toks.append((m, ids[0]))
    with ThreadPoolExecutor(8) as ex:
        books = list(ex.map(lambda x: book(x[1]), toks))
    spreads, ask_sizes, mids, side_sd, side_in_band, two_sided, walk10 = [], [], [], [], 0, 0, []
    sides = 0
    for (m, _), bk in zip(toks, books):
        if not bk:
            continue
        bids, asks = bk
        if bids and asks:
            two_sided += 1
            bb, ba = bids[0][0], asks[0][0]
            spreads.append(round(ba - bb, 4))
            mids.append((ba + bb) / 2)
            ask_sizes.append(asks[0][0] * asks[0][1])
            # $10 walked on YES asks: average price minus best ask, in cents
            need, cost, sh = 10.0, 0.0, 0.0
            for p, s in asks:
                take = min(need, p * s)
                cost += take
                sh += take / p
                need -= take
                if need <= 1e-9:
                    break
            if need <= 1e-9:
                walk10.append(round((cost / sh - ba) * 100, 2))
            for side_ask in (ba, 1 - bb):     # YES ask, and NO ask = 1 - YES bid
                sides += 1
                if 0.35 <= side_ask <= 0.92:
                    side_in_band += 1
                    side_sd.append(math.sqrt(side_ask * (1 - side_ask)) / side_ask)
    out = {
        "window": [c.iso(start), c.iso(end)], "markets": len(mk), "per_day": per_day,
        "question_events_per_day": q_events, "question_binary_events_per_day": q_binary_events,
        "question_life_days": q(life_q), "question_binary_life_days": q(life_q_binary),
        "question_life_share_2_to_60_days": round(sum(1 for d in life_q if 2 <= d <= 60) / max(1, len(life_q)), 3),
        "question_fee_rates": dict(fee_rates),
        "books": {"recent_open_question_markets": len(recent), "books_read": sum(1 for b in books if b),
                  "two_sided": two_sided, "spread": q(spreads), "best_ask_dollars": q(ask_sizes),
                  "walk_10usd_cents_over_best_ask": q(walk10), "mid": q(mids),
                  "sides": sides, "sides_ask_035_092": side_in_band,
                  "sd_per_dollar_in_band_mean": round(statistics.mean(side_sd), 3) if side_sd else None},
    }
    (HERE / "work").mkdir(parents=True, exist_ok=True)
    (HERE / "work" / "d_supply.json").write_text(json.dumps(out, indent=1))
    print(json.dumps({k: v for k, v in out.items() if k != "per_day"}, indent=1))
    for d in days:
        print(d, per_day[d])


if __name__ == "__main__":
    main()
