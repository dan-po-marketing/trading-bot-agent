"""Development screen, family K: resting NO bids (a maker selling YES) on Polymarket daily-temperature long shots.
Director, 2026-11-23. Never counts toward any bar. Design and gate: PROTOCOL.md in this folder (written first).

    --run screens 2026-11-23-weather-maker/screen.py list    # closed events by end day (gamma)
    --run screens 2026-11-23-weather-maker/screen.py hist    # YES midpoints over each event's order window (CLOB)
    --run screens 2026-11-23-weather-maker/screen.py tapes   # both Data API v2 tapes of every ever-eligible bucket
    --run screens 2026-11-23-weather-maker/screen.py sim     # the maker replays, the control, results.json

Raw downloads go to experiments/_screens/cache/2026-11-23-weather-maker/ (gitignored). Every phase resumes from its
cache, so the 20-minute --run limit only splits the work. Every phase first logs PROTOCOL.md's sha256.
"""
from __future__ import annotations

import bisect
import hashlib
import json
import math
import re
import sys
import time
from collections import Counter, defaultdict
from concurrent.futures import ThreadPoolExecutor
from datetime import date, datetime, timedelta, timezone
from zoneinfo import ZoneInfo

from lab import common as c

GAMMA, CLOB = "https://gamma-api.polymarket.com", "https://clob.polymarket.com"
DATA = "https://data-api.polymarket.com/v2"
HERE = c.ROOT / "screens" / "2026-11-23-weather-maker"
CACHE = c.ROOT / "experiments" / "_screens" / "cache" / "2026-11-23-weather-maker"
# Data API v2 /v2/trades: 300 requests per 10 s per IP (docs.polymarket.com, quickstart/introduction/rate-limits;
# all v2 endpoints 800 per 10 s) -> 25/s, about 83% of it. The first tape pass ran at 40/s and drew 168 HTTP 429s
# (2026-11-23 16:25 UTC); failed tapes were not cached, so the rerun fills them. At 25/s a second pass still drew
# 74 (16:33 UTC), so the last pass runs at 12/s.
c.set_rate("data-api.polymarket.com", 12.0)
c.RATE_PER_S["clob.polymarket.com"] = 40.0   # /prices-history: 1,000 req/10 s published -> 40% of it (lab default)

D_FIRST, D_LAST = date(2026, 9, 1), date(2026, 11, 20)
L0_LOCAL_H = 8                 # orders from 08:00 local on D - 1 until 00:00 local on D
MAX_AGE_S = 3600               # a midpoint at most 60 minutes old
M_LO, M_HI = 0.03, 0.15
PER_EVENT = 3
STAKE = 10.0
QUOTE_UP = 0.005
STRESS_BEYOND, STRESS_COST = 0.01, 0.005
H_CTRL, RATE_CTRL, H_CTRL_STRESS, RATE_CTRL_STRESS = 0.02, 0.01, 0.03, 0.05
BAR_T = 2.19                   # screen S = 11: max(2, sqrt(2 ln 11))
MAX_PAGES = 50
EPS = 1e-9
DEADLINE_S = 17 * 60
STARTED = time.monotonic()
HALF_SPLIT = date(2026, 10, 10)   # first half: D <= 10-10

TZ = {
    "amsterdam": "Europe/Amsterdam", "ankara": "Europe/Istanbul", "atlanta": "America/New_York",
    "austin": "America/Chicago", "beijing": "Asia/Shanghai", "buenos-aires": "America/Argentina/Buenos_Aires",
    "busan": "Asia/Seoul", "cape-town": "Africa/Johannesburg", "chengdu": "Asia/Shanghai",
    "chicago": "America/Chicago", "chongqing": "Asia/Shanghai", "dallas": "America/Chicago",
    "denver": "America/Denver", "guangzhou": "Asia/Shanghai", "helsinki": "Europe/Helsinki",
    "hong-kong": "Asia/Hong_Kong", "houston": "America/Chicago", "istanbul": "Europe/Istanbul",
    "jeddah": "Asia/Riyadh", "karachi": "Asia/Karachi", "kuala-lumpur": "Asia/Kuala_Lumpur",
    "london": "Europe/London", "los-angeles": "America/Los_Angeles", "lucknow": "Asia/Kolkata",
    "madrid": "Europe/Madrid", "manila": "Asia/Manila", "mexico-city": "America/Mexico_City",
    "miami": "America/New_York", "milan": "Europe/Rome", "moscow": "Europe/Moscow", "munich": "Europe/Berlin",
    "nyc": "America/New_York", "panama-city": "America/Panama", "paris": "Europe/Paris",
    "qingdao": "Asia/Shanghai", "san-francisco": "America/Los_Angeles", "sao-paulo": "America/Sao_Paulo",
    "seattle": "America/Los_Angeles", "seoul": "Asia/Seoul", "shanghai": "Asia/Shanghai",
    "shenzhen": "Asia/Shanghai", "singapore": "Asia/Singapore", "taipei": "Asia/Taipei",
    "tel-aviv": "Asia/Jerusalem", "tokyo": "Asia/Tokyo", "toronto": "America/Toronto", "warsaw": "Europe/Warsaw",
    "wellington": "Pacific/Auckland", "wuhan": "Asia/Shanghai",
}
MONTHS = {m: i for i, m in enumerate(["january", "february", "march", "april", "may", "june", "july", "august",
                                      "september", "october", "november", "december"], 1)}
SLUG_RE = re.compile(r"^highest-temperature-in-(.+)-on-([a-z]+)-(\d{1,2})-(\d{4})$")
BUCKET_RE = re.compile(r"^\s*([-−]?\d+)(?:\s*-\s*([-−]?\d+))?\s*°\s*([CF])(?:\s+or\s+(below|lower|higher|above))?\s*$")


def out_of_time() -> bool:
    return time.monotonic() - STARTED > DEADLINE_S


def jl(x):
    if isinstance(x, str):
        try:
            return json.loads(x)
        except json.JSONDecodeError:
            return None
    return x


def drange(a: date, b: date):
    d = a
    while d <= b:
        yield d
        d += timedelta(days=1)


def log_protocol(phase: str) -> str:
    sha = hashlib.sha256((HERE / "PROTOCOL.md").read_bytes()).hexdigest()
    c.append_jsonl(CACHE / "protocol-hashes.jsonl", {"phase": phase, "at": c.iso(c.now()), "sha256": sha})
    return sha


# ---------- phase 1: events ----------

def bucket(title: str):
    """(lo, hi, unit) as integer degrees; lo None for 'or below', hi None for 'or higher' (screen 2026-11-21)."""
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


def phase_list() -> None:
    (CACHE / "list").mkdir(parents=True, exist_ok=True)
    for city, z in TZ.items():
        ZoneInfo(z)   # fail loudly before any download if a zone is unknown
    for d in drange(D_FIRST - timedelta(days=1), D_LAST + timedelta(days=1)):
        f = CACHE / "list" / f"{d}.json"
        if f.exists():
            continue
        if out_of_time():
            print("deadline: rerun to continue listing")
            return
        evs, off = [], 0
        while True:
            r = c.get(f"{GAMMA}/events", tag_slug="highest-temperature", closed="true", limit=100, offset=off,
                      end_date_min=f"{d}T00:00:00Z", end_date_max=f"{d}T23:59:59Z")
            evs += r
            if len(r) < 100:
                break
            off += 100
        out = []
        for e in evs:
            mm = SLUG_RE.match(str(e.get("slug") or ""))
            if not mm or mm.group(2) not in MONTHS:
                continue
            tgt = date(int(mm.group(4)), MONTHS[mm.group(2)], int(mm.group(3)))
            mk = [{"id": str(m.get("id")), "cid": m.get("conditionId"), "title": m.get("groupItemTitle"),
                   "tokens": jl(m.get("clobTokenIds")) or [], "prices": jl(m.get("outcomePrices")) or [],
                   "tick": m.get("orderPriceMinTickSize")} for m in e.get("markets") or []]
            out.append({"id": str(e.get("id")), "slug": e.get("slug"), "city": mm.group(1), "date": str(tgt),
                        "end": e.get("endDate"), "closedTime": e.get("closedTime"), "markets": mk})
        f.write_text(json.dumps(out))
        print(f"{d}: {len(evs)} events listed, {len(out)} parsed")


def load_events() -> list[dict]:
    seen, out = set(), []
    for f in sorted((CACHE / "list").glob("*.json")):
        for e in json.loads(f.read_text()):
            if e["id"] not in seen:
                seen.add(e["id"])
                out.append(e)
    return out


def parse_event(e: dict):
    """(event, skip reason). Buckets need one unit, at least 3 of them, tokens, and final prices of 0, 0.5 or 1."""
    if e["city"] not in TZ:
        return None, "city without a time zone"
    d = date.fromisoformat(e["date"])
    if not (D_FIRST <= d <= D_LAST):
        return None, "outside the window"
    bs = []
    for m in e["markets"]:
        b = bucket(m["title"])
        if b is None or len(m.get("tokens") or []) != 2 or not m.get("cid"):
            return None, "malformed bucket"
        try:
            yes_pay = float((m.get("prices") or [None])[0])
        except (TypeError, ValueError):
            return None, "unresolved"
        if yes_pay not in (0.0, 0.5, 1.0):
            return None, "unresolved"
        bs.append({**m, "b": b, "yes_pay": yes_pay})
    units = {x["b"][2] for x in bs}
    if len(units) != 1 or len(bs) < 3:
        return None, "malformed event"
    tz = ZoneInfo(TZ[e["city"]])
    dm1 = d - timedelta(days=1)
    l0 = int(datetime(dm1.year, dm1.month, dm1.day, L0_LOCAL_H, tzinfo=tz).timestamp())
    l1 = int(datetime(d.year, d.month, d.day, 0, tzinfo=tz).timestamp())
    hours = list(range(-(-l0 // 3600) * 3600, l1, 3600))
    closed = c.parse(e["closedTime"]).timestamp() if e.get("closedTime") else l1 + 2 * 86400
    return {"id": e["id"], "city": e["city"], "d": d, "unit": units.pop(), "l0": l0, "l1": l1, "hours": hours,
            "closed": closed, "buckets": bs}, None


# ---------- phase 2: midpoints over the order window ----------

def phase_hist() -> None:
    (CACHE / "hist").mkdir(parents=True, exist_ok=True)
    by_day = defaultdict(list)
    for e in load_events():
        pe, _ = parse_event(e)
        if pe:
            by_day[str(pe["d"])].append(pe)
    for d in sorted(by_day):
        f = CACHE / "hist" / f"{d}.jsonl"
        done = {r["id"] for r in c.read_jsonl(f)} if f.exists() else set()
        todo = [(b["id"], b["tokens"][0], pe["l0"] - 3600, pe["l1"]) for pe in by_day[d] for b in pe["buckets"]
                if b["id"] not in done]
        if not todo:
            continue
        if out_of_time():
            print("deadline: rerun to continue")
            return

        def one(x):
            try:
                h = c.get(f"{CLOB}/prices-history", market=x[1], startTs=x[2], endTs=x[3], fidelity=10).get("history", [])
                return {"id": x[0], "pts": sorted([int(p["t"]), float(p["p"])] for p in h)}
            except Exception as ex:  # noqa: BLE001
                print("hist err", x[0], repr(ex)[:100])
                return None

        with ThreadPoolExecutor(24) as ex:
            rows = [r for r in ex.map(one, todo) if r]
        c.append_jsonl(f, rows)
        print(f"{d}: {len(rows)}/{len(todo)} bucket histories, {time.monotonic() - STARTED:.0f}s", flush=True)


def load_hist() -> dict:
    """{market id: (times, prices)}, sorted by time."""
    out = {}
    for f in (CACHE / "hist").glob("*.jsonl"):
        for r in c.read_jsonl(f):
            pts = sorted(r["pts"])
            out[r["id"]] = ([p[0] for p in pts], [p[1] for p in pts])
    return out


def mid_at(h, t: int):
    """The last midpoint at or before t, if at most MAX_AGE_S old."""
    if not h:
        return None
    i = bisect.bisect_right(h[0], t) - 1
    return h[1][i] if i >= 0 and t - h[0][i] <= MAX_AGE_S else None


def ever_eligible(pe: dict, hist: dict) -> list[dict]:
    out = []
    for b in pe["buckets"]:
        h = hist.get(b["id"])
        if h and any(M_LO <= m <= M_HI for m in (mid_at(h, t) for t in pe["hours"]) if m is not None):
            out.append(b)
    return out


# ---------- phase 3: trade tapes ----------

def compact(r: dict, tokens: list) -> list:
    tok = 0 if r.get("token_id") == tokens[0] else 1 if r.get("token_id") == tokens[1] else -1
    return [tok, "B" if r.get("side") == "BUY" else "S", float(r["price"]), float(r["size"]), int(r["timestamp"]),
            str(r.get("transaction_hash") or "")[:24], str(r.get("proxy_wallet") or "")[:16]]


def walk(cid: str, taker_only: str, stop_before: int):
    rows, cur = [], None
    for _ in range(MAX_PAGES):
        p = {"condition": cid, "taker_only": taker_only, "limit": 1000}
        if cur:
            p["cursor"] = cur
        j = c.get(f"{DATA}/trades", **p)
        data = j.get("data") or []
        rows += data
        cur = (j.get("pagination") or {}).get("next_cursor")
        if not cur or not data or min(int(r["timestamp"]) for r in data) < stop_before:
            return rows, True
    return rows, False


def phase_tapes() -> None:
    (CACHE / "tapes").mkdir(parents=True, exist_ok=True)
    hist = load_hist()
    todo = []
    for e in load_events():
        pe, _ = parse_event(e)
        if not pe:
            continue
        for b in ever_eligible(pe, hist):
            if not (CACHE / "tapes" / f"{b['id']}.json").exists():
                todo.append((b, pe["l0"], pe["l1"]))
    print(f"tapes to fetch: {len(todo)}", flush=True)

    def one(x):
        b, l0, l1 = x
        try:
            lo, hi = l0 - 3600, l1 + 3600
            tk, ok_t = walk(b["cid"], "true", lo)
            fu, ok_f = walk(b["cid"], "false", lo)
            keep = lambda rows: [compact(r, b["tokens"]) for r in rows if lo <= int(r["timestamp"]) <= hi]  # noqa: E731
            (CACHE / "tapes" / f"{b['id']}.json").write_text(json.dumps(
                {"complete": ok_t and ok_f, "taker": keep(tk), "full": keep(fu), "n_taker": len(tk), "n_full": len(fu)}))
            return True
        except Exception as ex:  # noqa: BLE001
            print("tape err", b["id"], repr(ex)[:100])
            return False

    done = errs = 0
    with ThreadPoolExecutor(16) as ex:
        for i in range(0, len(todo), 400):
            if out_of_time():
                print("deadline: rerun to continue")
                break
            for ok in ex.map(one, todo[i:i + 400]):
                done += ok
                errs += not ok
            print(f"tapes {done} done, {errs} errors, {time.monotonic() - STARTED:.0f}s", flush=True)


def maker_rows(tp: dict):
    """Rows of the full tape that are not the taker's row of their transaction. A transaction whose taker row is not
    in the taker tape is dropped whole (it could otherwise pass a taker's average price off as a maker level)."""
    left = Counter((r[5], r[6], r[0], r[1]) for r in tp["taker"])
    by_tx = defaultdict(list)
    for r in tp["full"]:
        by_tx[r[5]].append(r)
    out, dropped = [], 0
    for tx, rows in by_tx.items():
        idx = next((i for i, r in enumerate(rows) if left[(r[5], r[6], r[0], r[1])] > 0), None)
        if idx is None:
            dropped += 1
            continue
        r = rows[idx]
        left[(r[5], r[6], r[0], r[1])] -= 1
        out += [x for i, x in enumerate(rows) if i != idx]
    out.sort(key=lambda r: r[4])
    return out, dropped


# ---------- phase 4: the replays ----------

def quote(m: float) -> float:
    x = m + QUOTE_UP
    if x < 0.04:
        return math.ceil(round(x * 1000, 6)) / 1000
    return math.ceil(round(x * 100, 6)) / 100


def beyond(tok: int, side: str, px: float, a: float, stress: bool) -> bool:
    """A maker fill our order (YES ask at a, i.e. NO bid at 1 - a) would have preceded on price. Primary: strictly
    beyond. Stress: at least STRESS_BEYOND beyond."""
    if tok == 0 and side == "S":
        return px >= a + STRESS_BEYOND - EPS if stress else px > a + EPS
    if tok == 1 and side == "B":
        return px <= (1 - a) - STRESS_BEYOND + EPS if stress else px < (1 - a) - EPS
    return False


def filled_qty(tape, t: int, a: float, stress: bool) -> float:
    """Shares of maker fills in (t, t + 1 h] that our order would have preceded. tape = (times, rows), sorted."""
    times, rows = tape
    q = 0.0
    for i in range(bisect.bisect_right(times, t), len(rows)):
        tok, side, px, size, ts, _, _ = rows[i]
        if ts > t + 3600:
            break
        if beyond(tok, side, px, a, stress):
            q += size
    return q


def maker_replay(pe: dict, hist: dict, tapes: dict, stress: bool):
    pos, orders = {}, []
    for t in pe["hours"]:
        if len(pos) >= PER_EVENT:
            break
        elig = []
        for b in pe["buckets"]:
            if b["id"] in pos or b["id"] not in tapes:
                continue
            m = mid_at(hist.get(b["id"]) or [], t)
            if m is not None and M_LO <= m <= M_HI:
                elig.append((m, b))
        elig.sort(key=lambda x: (-x[0], x[1]["id"]))
        for m, b in elig[:PER_EVENT - len(pos)]:
            a = quote(m)
            shares_max = STAKE / (1 - a)
            q = filled_qty(tapes[b["id"]], t, a, stress)
            orders.append({"bucket": b["id"], "t": t, "m": m, "filled": q > 0})
            if q > 0:
                sh = min(shares_max, q)
                px = (1 - a) + (STRESS_COST if stress else 0.0)
                pay = 1 - b["yes_pay"]
                pos[b["id"]] = {"ev": pe["id"], "date": str(pe["d"]), "unit": pe["unit"], "city": pe["city"],
                                "t": t, "m": m, "a": a, "price": px, "shares": sh, "cost": sh * px, "pay": pay,
                                "ret": (sh * pay - sh * px) / (sh * px), "ret_mid": (pay - (1 - m)) / (1 - m),
                                "closed": pe["closed"]}
    return list(pos.values()), orders


def control_replay(pe: dict, hist: dict, tapes: dict, stress: bool):
    h, rate = (H_CTRL_STRESS, RATE_CTRL_STRESS) if stress else (H_CTRL, RATE_CTRL)
    taken = {}
    for t in pe["hours"]:
        if len(taken) >= PER_EVENT:
            break
        elig = []
        for b in pe["buckets"]:
            if b["id"] in taken or b["id"] not in tapes:
                continue
            m = mid_at(hist.get(b["id"]) or [], t)
            if m is not None and M_LO <= m <= M_HI:
                elig.append((m, b))
        elig.sort(key=lambda x: (-x[0], x[1]["id"]))
        for m, b in elig[:PER_EVENT - len(taken)]:
            p = min((1 - m) + h, 0.999)
            sh = STAKE / p
            fee = sh * rate * p * (1 - p)
            pay = 1 - b["yes_pay"]
            taken[b["id"]] = {"ev": pe["id"], "date": str(pe["d"]), "unit": pe["unit"], "t": t, "m": m,
                              "price": p, "pay": pay, "ret": (sh * pay - STAKE - fee) / (STAKE + fee),
                              "cost": STAKE + fee, "closed": pe["closed"]}
    return list(taken.values())


def block(pos: list[dict]) -> dict:
    if len(pos) < 2:
        return {"n": len(pos)}
    r = [x["ret"] for x in pos]
    m, t_ev = c.clustered_t(r, [x["ev"] for x in pos])
    _, t_day = c.clustered_t(r, [x["date"] for x in pos])
    pnl = defaultdict(float)
    for x in pos:
        pnl[x["ev"]] += x["ret"] * x["cost"]
    best = max(pnl, key=pnl.get)
    wo = [x["ret"] for x in pos if x["ev"] != best]
    return {"n": len(pos), "events": len(pnl), "days": len({x["date"] for x in pos}),
            "no_win": round(sum(x["pay"] for x in pos) / len(pos), 4),
            "mean_no_price_paid": round(sum(x["price"] for x in pos) / len(pos), 4),
            "mean_no_mid": round(sum(1 - x["m"] for x in pos) / len(pos), 4),
            "net_per_usd": round(m, 5), "t_event": round(t_ev, 2) if t_ev else None,
            "t_date": round(t_day, 2) if t_day else None,
            "net_wo_best_event": round(sum(wo) / len(wo), 5) if wo else None,
            "dollars": round(sum(x["cost"] for x in pos), 1), "pnl_usd": round(sum(pnl.values()), 2)}


def bank(pos: list[dict], ndays: int) -> dict:
    ev = sorted([(x["t"], x["cost"]) for x in pos] + [(x["closed"], -x["cost"]) for x in pos])
    cur = peak = 0.0
    for _, v in ev:
        cur += v
        peak = max(peak, cur)
    pnl = sum(x["ret"] * x["cost"] for x in pos)
    return {"positions_per_day": round(len(pos) / ndays, 1), "peak_open_usd": round(peak, 0),
            "pnl_usd": round(pnl, 1), "monthly_pct_on_1000": round(pnl / 1000 / ndays * 30 * 100, 2)}


def phase_sim() -> None:
    hist = load_hist()
    evs, skipped = [], Counter()
    for e in load_events():
        pe, why = parse_event(e)
        if pe:
            evs.append(pe)
        elif why != "outside the window":
            skipped[why] += 1
    tapes, incomplete, dropped_tx, elig_total = {}, 0, 0, 0
    for pe in evs:
        for b in ever_eligible(pe, hist):
            elig_total += 1
            f = CACHE / "tapes" / f"{b['id']}.json"
            if not f.exists():
                incomplete += 1
                continue
            tp = json.loads(f.read_text())
            if not tp.get("complete"):
                incomplete += 1
                continue
            rows, dr = maker_rows(tp)
            dropped_tx += dr
            tapes[b["id"]] = ([r[4] for r in rows], rows)
    print(f"events {len(evs)}, skipped {dict(skipped)}; ever-eligible buckets {elig_total}, without a complete tape "
          f"{incomplete}; transactions dropped for a missing taker row {dropped_tx}", flush=True)

    out = {"_design": {"window": [str(D_FIRST), str(D_LAST)], "orders_local": "08:00 on D-1 to 00:00 on D",
                       "band": [M_LO, M_HI], "per_event": PER_EVENT, "stake": STAKE, "quote_up": QUOTE_UP,
                       "stress": {"beyond": STRESS_BEYOND, "cost_per_share": STRESS_COST},
                       "control": {"h": H_CTRL, "rate": RATE_CTRL, "h_stress": H_CTRL_STRESS,
                                   "rate_stress": RATE_CTRL_STRESS},
                       "events": len(evs), "skipped": dict(skipped), "ever_eligible_buckets": elig_total,
                       "incomplete_tapes": incomplete, "dropped_transactions": dropped_tx},
           "_protocol_hashes": c.read_jsonl(CACHE / "protocol-hashes.jsonl")}
    runs = {}
    for name, stress in (("primary", False), ("stress", True)):
        pos, orders = [], []
        for pe in evs:
            p, o = maker_replay(pe, hist, tapes, stress)
            pos += p
            orders += [{**x, "ev": pe["id"]} for x in o]
        runs[name] = (pos, orders)
    ctrl = [x for pe in evs for x in control_replay(pe, hist, tapes, False)]
    ctrl_s = [x for pe in evs for x in control_replay(pe, hist, tapes, True)]
    prim, prim_orders = runs["primary"]
    st, _ = runs["stress"]
    ndays = (D_LAST - D_FIRST).days + 1

    out["maker_primary"] = block(prim)
    out["maker_stress"] = block(st)
    out["control_primary"] = block(ctrl)
    out["control_stress"] = block(ctrl_s)
    out["orders"] = {"bucket_hours_with_an_order": len(prim_orders),
                     "filled": sum(o["filled"] for o in prim_orders),
                     "buckets_ordered": len({o["bucket"] for o in prim_orders}),
                     "buckets_filled": len(prim)}
    groups = {
        "band_3_6": [x for x in prim if x["m"] < 0.06], "band_6_10": [x for x in prim if 0.06 <= x["m"] < 0.10],
        "band_10_15": [x for x in prim if x["m"] >= 0.10],
        "unit_C": [x for x in prim if x["unit"] == "C"], "unit_F": [x for x in prim if x["unit"] == "F"],
        "first_half": [x for x in prim if x["date"] <= str(HALF_SPLIT)],
        "second_half": [x for x in prim if x["date"] > str(HALF_SPLIT)],
    }
    out["cuts_primary"] = {k: block(v) for k, v in groups.items()}
    # adverse selection: NO bought at the midpoint of the first order hour, filled buckets vs never-filled ones
    first = {}
    for o in prim_orders:
        first.setdefault(o["bucket"], o)
    pay_of = {b["id"]: 1 - b["yes_pay"] for pe in evs for b in pe["buckets"]}
    ev_of = {o["bucket"]: o["ev"] for o in prim_orders}
    filled_b = {o["bucket"] for o in prim_orders if o["filled"]}
    am = {"filled": [], "never_filled": []}
    for bid, o in first.items():
        r = (pay_of[bid] - (1 - o["m"])) / (1 - o["m"])
        am["filled" if bid in filled_b else "never_filled"].append((r, ev_of[bid]))
    out["adverse_selection_no_at_mid_first_order"] = {
        k: {"n": len(v), "mean": round(c.clustered_t([x[0] for x in v], [x[1] for x in v])[0] or 0, 5),
            "t": round(c.clustered_t([x[0] for x in v], [x[1] for x in v])[1] or 0, 2)} for k, v in am.items() if v}
    out["maker_primary_ret_mid_at_fill"] = round(sum(x["ret_mid"] for x in prim) / len(prim), 5) if prim else None
    out["bank_primary"] = bank(prim, ndays)
    out["bank_stress"] = bank(st, ndays)
    out["bank_control"] = bank(ctrl, ndays)

    mp, ms, cp = out["maker_primary"], out["maker_stress"], out["control_primary"]
    void = (mp.get("n", 0) < 500) or (elig_total and incomplete / elig_total > 0.10)
    t_min = min(x for x in (mp.get("t_event"), mp.get("t_date")) if x is not None) \
        if mp.get("t_event") is not None and mp.get("t_date") is not None else None
    g1 = bool(mp.get("n", 0) >= 2 and mp["net_per_usd"] > 0 and t_min is not None and t_min >= BAR_T)
    g2 = bool(ms.get("n", 0) >= 2 and ms["net_per_usd"] > 0)
    g3 = bool(mp.get("n", 0) >= 2 and cp.get("n", 0) >= 2 and mp["net_per_usd"] > cp["net_per_usd"])
    out["_gate"] = {"bar_t": BAR_T, "t_min": t_min, "1_primary_positive_t": g1, "2_stress_positive": g2,
                    "3_beats_control": g3,
                    "verdict": "VOID" if void else ("PASS-SCREEN" if g1 and g2 and g3 else "FAIL")}
    (HERE / "results.json").write_text(json.dumps(out, indent=1))
    c.write_json(CACHE / "positions-primary.json", prim)
    print("gate:", json.dumps(out["_gate"]))
    for k in ("maker_primary", "maker_stress", "control_primary", "control_stress"):
        print(f"{k:16s}", json.dumps(out[k]))
    print("orders:", json.dumps(out["orders"]))
    for k, v in out["cuts_primary"].items():
        print(f"  {k:12s}", json.dumps(v))
    print("adverse selection:", json.dumps(out["adverse_selection_no_at_mid_first_order"]),
          "| maker NO-at-mid on filled:", out["maker_primary_ret_mid_at_fill"])
    print("bank:", json.dumps({k: out[k] for k in ("bank_primary", "bank_stress", "bank_control")}))


if __name__ == "__main__":
    CACHE.mkdir(parents=True, exist_ok=True)
    print("PROTOCOL.md sha256", log_protocol(sys.argv[1]))
    {"list": phase_list, "hist": phase_hist, "tapes": phase_tapes, "sim": phase_sim}[sys.argv[1]]()
