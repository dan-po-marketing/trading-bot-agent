"""Development screen, family F: selling YES (a NO bid) on Polymarket daily-temperature buckets that the airport's
routine METAR reports have already ruled out. Director, 2026-11-24. Never counts toward any bar. Design and gate:
PROTOCOL.md in this folder (written first; its sha256 is logged at the start of every phase).

    --run screens 2026-11-24-dead-buckets/screen.py list    # closed events by end day (gamma)
    --run screens 2026-11-24-dead-buckets/screen.py metar   # routine METARs per station (IEM archive)
    --run screens 2026-11-24-dead-buckets/screen.py hist    # YES midpoints of ruled-out buckets (CLOB)
    --run screens 2026-11-24-dead-buckets/screen.py tapes   # both Data API v2 tapes of ruled-out buckets
    --run screens 2026-11-24-dead-buckets/screen.py sim     # replays, results.json

Raw downloads go to experiments/_screens/cache/2026-11-24-dead-buckets/ (gitignored). Every phase resumes from its
cache, so the 20-minute --run limit only splits the work.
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
IEM = "https://mesonet.agron.iastate.edu/cgi-bin/request/asos.py"
HERE = c.ROOT / "screens" / "2026-11-24-dead-buckets"
CACHE = c.ROOT / "experiments" / "_screens" / "cache" / "2026-11-24-dead-buckets"
# Data API v2 /v2/trades: 300 requests per 10 s published (docs.polymarket.com, rate limits); screen 26 drew HTTP 429s
# at 25/s and 40/s and none at 12/s, so 12/s (40% of the published limit).
c.set_rate("data-api.polymarket.com", 12.0)
c.RATE_PER_S["clob.polymarket.com"] = 40.0   # /prices-history: 1,000 req/10 s published -> 40% of it (lab default)
# IEM publishes no numeric limit and asks for modest automated use: the lab default 0.4/s (one request per station).

D_FIRST, D_LAST = date(2026, 11, 1), date(2026, 11, 21)
GRID_S = 6 * 3600              # decision times at 00, 06, 12, 18 UTC
MAX_AGE_S = 3600               # a midpoint at most 60 minutes old
CAP_SHARES = 100.0             # per bucket over the whole day
BANK = 1000.0
BAR_T = 2.23                   # screen S = 12: max(2, sqrt(2 ln 12))
MIN_REPORTS = 12
RUNS = {"primary": {"margin": 0, "latency": 20 * 60, "beyond": 0.0, "fee_rate": 0.0},
        "stress": {"margin": 1, "latency": 60 * 60, "beyond": 0.002, "fee_rate": 0.01}}
TAKER_WIN_S, TAKER_FEE = 30 * 60, 0.01
MAX_PAGES = 50
EPS = 1e-9
DEADLINE_S = 17 * 60
STARTED = time.monotonic()
HALF_SPLIT = date(2026, 11, 11)   # first half: D <= 11-11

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
TGROUP_RE = re.compile(r"\sT([01])(\d{3})([01])(\d{3})(?=\s|$)")
BODY_RE = re.compile(r"\s(M?\d{2})/(M?\d{2})?(?=\s|$)")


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
    for z in TZ.values():
        ZoneInfo(z)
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
            src = str(e.get("resolutionSource") or "") + " " + " ".join(
                str(m.get("resolutionSource") or "") for m in e.get("markets") or [])
            st = re.search(r"ids=([A-Z0-9]{4})", src)
            mk = [{"id": str(m.get("id")), "cid": m.get("conditionId"), "title": m.get("groupItemTitle"),
                   "tokens": jl(m.get("clobTokenIds")) or [], "prices": jl(m.get("outcomePrices")) or [],
                   "tick": m.get("orderPriceMinTickSize")} for m in e.get("markets") or []]
            out.append({"id": str(e.get("id")), "slug": e.get("slug"), "city": mm.group(1), "date": str(tgt),
                        "station": st.group(1) if st else None, "end": e.get("endDate"),
                        "closedTime": e.get("closedTime"), "markets": mk})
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


# ---------- phase 2: METARs ----------

def phase_metar() -> None:
    (CACHE / "metar").mkdir(parents=True, exist_ok=True)
    stations = sorted({e["station"] for e in load_events() if e.get("station")})
    print(f"stations: {len(stations)}")
    for s in stations:
        f = CACHE / "metar" / f"{s}.csv"
        if f.exists():
            continue
        if out_of_time():
            print("deadline: rerun to continue")
            return
        try:
            txt = c.get_text(IEM, station=s, data="metar", year1=2026, month1=10, day1=31, year2=2026, month2=11,
                             day2=23, tz="Etc/UTC", format="onlycomma", latlon="no", missing="M", report_type="3")
            f.write_text(txt)
            print(f"{s}: {len(txt.splitlines()) - 1} reports", flush=True)
        except Exception as ex:  # noqa: BLE001
            print("metar err", s, repr(ex)[:150])


def tenths_of(text: str):
    """The report's temperature in tenths of °C: the T-group when present, else the body's whole °C. None if neither."""
    t = TGROUP_RE.search(" " + text)
    if t:
        v = int(t.group(2))
        return -v if t.group(1) == "1" else v
    body = (" " + text).split(" RMK ")[0]
    b = BODY_RE.search(body)
    if b:
        x = b.group(1)
        return -10 * int(x[1:]) if x.startswith("M") else 10 * int(x)
    return None


def qual(tenths: int, unit: str) -> int:
    """Qualifying whole degree in the market's unit, halves rounded up (market text, probe 2)."""
    if unit == "C":
        return (tenths + 5) // 10
    return (tenths * 18 + 3200 + 50) // 100   # 100 x (t/10 x 9/5 + 32) = 18 t + 3200


def load_metar(station: str) -> list[tuple[int, int]]:
    """[(UTC epoch seconds, tenths of °C)], routine reports only, one per time stamp (the last listed), sorted."""
    f = CACHE / "metar" / f"{station}.csv"
    if not f.exists():
        return []
    by_t = {}
    for line in f.read_text().splitlines()[1:]:
        parts = line.split(",", 2)
        if len(parts) < 3:
            continue
        text = parts[2].strip()
        if text.startswith("SPECI") or " SPECI " in text[:12]:
            continue
        v = tenths_of(text)
        if v is None:
            continue
        ts = int(datetime.strptime(parts[1], "%Y-%m-%d %H:%M").replace(tzinfo=timezone.utc).timestamp())
        by_t[ts] = v
    return sorted(by_t.items())


def parse_event(e: dict, metar_cache: dict):
    """(event, skip reason)."""
    if e["city"] not in TZ:
        return None, "city without a time zone"
    d = date.fromisoformat(e["date"])
    if not (D_FIRST <= d <= D_LAST):
        return None, "outside the window"
    if not e.get("station"):
        return None, "no station code"
    if not e.get("closedTime"):
        return None, "no close time"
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
    l0 = int(datetime(d.year, d.month, d.day, 0, tzinfo=tz).timestamp())
    nd = d + timedelta(days=1)
    l1 = int(datetime(nd.year, nd.month, nd.day, 0, tzinfo=tz).timestamp())
    st = e["station"]
    if st not in metar_cache:
        metar_cache[st] = load_metar(st)
    reps = [(t, v) for t, v in metar_cache[st] if l0 <= t < l1]
    if len(reps) < MIN_REPORTS:
        return None, "few routine reports"
    return {"id": e["id"], "city": e["city"], "d": d, "unit": units.pop(), "l0": l0, "l1": l1,
            "closed": int(c.parse(e["closedTime"]).timestamp()), "reports": reps, "buckets": bs}, None


def death_time(pe: dict, b: dict, margin: int):
    """Time stamp of the first routine report on D whose qualifying value is >= hi + 1 + margin, or None."""
    hi = b["b"][1]
    if hi is None:
        return None
    for t, v in pe["reports"]:
        if qual(v, pe["unit"]) >= hi + 1 + margin:
            return t
    return None


def dead_buckets(pe: dict, margin: int, latency: int):
    """[(bucket, report time, known time)] for buckets ruled out before the close."""
    out = []
    for b in pe["buckets"]:
        t = death_time(pe, b, margin)
        if t is not None and t + latency < pe["closed"]:
            out.append((b, t, t + latency))
    return out


def all_events():
    mc, evs, skipped = {}, [], Counter()
    for e in load_events():
        pe, why = parse_event(e, mc)
        if pe:
            evs.append(pe)
        elif why != "outside the window":
            skipped[why] += 1
    return evs, skipped


# ---------- phase 3: midpoints ----------

def phase_hist() -> None:
    (CACHE / "hist").mkdir(parents=True, exist_ok=True)
    evs, _ = all_events()
    f = CACHE / "hist" / "hist.jsonl"
    done = {r["id"] for r in c.read_jsonl(f)} if f.exists() else set()
    p = RUNS["primary"]
    todo = [(b["id"], b["tokens"][0], pe["l0"] - 3600, pe["closed"] + 600)
            for pe in evs for b, _, _ in dead_buckets(pe, p["margin"], p["latency"]) if b["id"] not in done]
    print(f"histories to fetch: {len(todo)}", flush=True)

    def one(x):
        try:
            h = c.get(f"{CLOB}/prices-history", market=x[1], startTs=x[2], endTs=x[3], fidelity=10).get("history", [])
            return {"id": x[0], "pts": sorted([int(q["t"]), float(q["p"])] for q in h)}
        except Exception as ex:  # noqa: BLE001
            print("hist err", x[0], repr(ex)[:100])
            return None

    with ThreadPoolExecutor(24) as ex:
        for i in range(0, len(todo), 500):
            if out_of_time():
                print("deadline: rerun to continue")
                return
            rows = [r for r in ex.map(one, todo[i:i + 500]) if r]
            c.append_jsonl(f, rows)
            print(f"hist {i + len(rows)}/{len(todo)}, {time.monotonic() - STARTED:.0f}s", flush=True)


def load_hist() -> dict:
    out = {}
    f = CACHE / "hist" / "hist.jsonl"
    for r in c.read_jsonl(f) if f.exists() else []:
        pts = sorted(r["pts"])
        out[r["id"]] = ([q[0] for q in pts], [q[1] for q in pts])
    return out


def mid_at(h, t: int):
    if not h:
        return None
    i = bisect.bisect_right(h[0], t) - 1
    return h[1][i] if i >= 0 and t - h[0][i] <= MAX_AGE_S else None


# ---------- phase 4: tapes ----------

def compact(r: dict, tokens: list) -> list:
    tok = 0 if r.get("token_id") == tokens[0] else 1 if r.get("token_id") == tokens[1] else -1
    return [tok, "B" if r.get("side") == "BUY" else "S", float(r["price"]), float(r["size"]), int(r["timestamp"]),
            str(r.get("transaction_hash") or "")[:24], str(r.get("proxy_wallet") or "")[:16]]


def walk(cid: str, taker_only: str, stop_before: int):
    rows, cur = [], None
    for _ in range(MAX_PAGES):
        q = {"condition": cid, "taker_only": taker_only, "limit": 1000}
        if cur:
            q["cursor"] = cur
        j = c.get(f"{DATA}/trades", **q)
        data = j.get("data") or []
        rows += data
        cur = (j.get("pagination") or {}).get("next_cursor")
        if not cur or not data or min(int(r["timestamp"]) for r in data) < stop_before:
            return rows, True
    return rows, False


def phase_tapes() -> None:
    (CACHE / "tapes").mkdir(parents=True, exist_ok=True)
    evs, _ = all_events()
    p = RUNS["primary"]
    todo = [(b, t_rep, pe["closed"]) for pe in evs for b, t_rep, _ in dead_buckets(pe, p["margin"], p["latency"])
            if not (CACHE / "tapes" / f"{b['id']}.json").exists()]
    print(f"tapes to fetch: {len(todo)}", flush=True)

    def one(x):
        b, t_rep, closed = x
        try:
            lo, hi = t_rep - 3600, closed + 3600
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
    """Rows of the full tape that are not the taker's row of their transaction (screen 26). A transaction whose taker
    row is not in the taker tape is dropped whole."""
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


# ---------- phase 5: replays ----------

def quote(m: float) -> float:
    if m < 0.04:
        a = math.floor(round(m * 1000, 6)) / 1000
    else:
        a = math.floor(round(m * 100, 6)) / 100
    return max(a, 0.001)


def beyond(tok: int, side: str, px: float, a: float, by: float) -> bool:
    """A maker fill our YES ask at a (NO bid at 1 - a) would have preceded on price, by more than `by`."""
    if tok == 0 and side == "S":
        return px > a + by + EPS if by == 0 else px >= a + by - EPS
    if tok == 1 and side == "B":
        return px < (1 - a) - by - EPS if by == 0 else px <= (1 - a) - by + EPS
    return False


def grid_after(t: int) -> int:
    return -(-t // GRID_S) * GRID_S


def maker_fills(pe, hist, tapes, run):
    out = []
    for b, t_rep, known in dead_buckets(pe, run["margin"], run["latency"]):
        if b["id"] not in tapes:
            continue
        times, rows = tapes[b["id"]]
        left = CAP_SHARES
        T = grid_after(known)
        while T < pe["closed"] and left > EPS:
            end = min(T + GRID_S, pe["closed"])
            m = mid_at(hist.get(b["id"]), T)
            if m is not None:
                a = quote(m)
                q, first = 0.0, None
                for i in range(bisect.bisect_right(times, T), len(rows)):
                    tok, side, px, size, ts, _, _ = rows[i]
                    if ts > end:
                        break
                    if beyond(tok, side, px, a, run["beyond"]):
                        q += size
                        first = ts if first is None else first
                if q > 0:
                    sh = min(left, q)
                    left -= sh
                    p = 1 - a
                    out.append({"ev": pe["id"], "date": str(pe["d"]), "unit": pe["unit"], "city": pe["city"],
                                "bucket": b["id"], "t": first, "T": T, "a": a, "price": p, "shares": sh,
                                "fee": sh * run["fee_rate"] * p * (1 - p), "pay": 1 - b["yes_pay"],
                                "closed": pe["closed"], "hours_after_report": (first - t_rep) / 3600})
            T += GRID_S
    return out


def taker_fills(pe, tapes, run):
    """Information arm: NO asks evidenced by maker rows in (T, T + 30 min], taken at their prices."""
    out = []
    for b, t_rep, known in dead_buckets(pe, run["margin"], run["latency"]):
        if b["id"] not in tapes:
            continue
        times, rows = tapes[b["id"]]
        left = CAP_SHARES
        T = grid_after(known)
        while T < pe["closed"] and left > EPS:
            end = min(T + TAKER_WIN_S, pe["closed"])
            for i in range(bisect.bisect_right(times, T), len(rows)):
                tok, side, px, size, ts, _, _ = rows[i]
                if ts > end or left <= EPS:
                    break
                q = px if (tok == 1 and side == "S") else (1 - px) if (tok == 0 and side == "B") else None
                if q is None or q >= 1 - EPS:
                    continue
                sh = min(left, size)
                left -= sh
                out.append({"ev": pe["id"], "date": str(pe["d"]), "unit": pe["unit"], "city": pe["city"],
                            "bucket": b["id"], "t": ts, "T": T, "a": 1 - q, "price": q, "shares": sh,
                            "fee": sh * TAKER_FEE * q * (1 - q), "pay": 1 - b["yes_pay"], "closed": pe["closed"],
                            "hours_after_report": (ts - t_rep) / 3600})
            T += GRID_S
    return out


def apply_bank(fills: list[dict]) -> tuple[list[dict], dict]:
    """Time order across events; a fill is cut to the money not held in open positions; money returns at the close."""
    pos, open_, cut = [], [], 0
    peak = 0.0
    for f in sorted(fills, key=lambda x: (x["t"], x["bucket"])):
        open_ = [(cl, v) for cl, v in open_ if cl > f["t"]]
        free = BANK - sum(v for _, v in open_)
        need = f["shares"] * f["price"] + f["fee"]
        if free <= 0.01:
            cut += 1
            continue
        k = min(1.0, free / need)
        if k < 1.0:
            cut += 1
        g = {**f, "shares": f["shares"] * k, "fee": f["fee"] * k}
        g["cost"] = g["shares"] * g["price"] + g["fee"]
        g["pnl"] = g["shares"] * g["pay"] - g["cost"]
        g["ret"] = g["pnl"] / g["cost"] if g["cost"] > 0 else 0.0
        pos.append(g)
        open_.append((g["closed"], g["cost"]))
        peak = max(peak, sum(v for _, v in open_))
    return pos, {"fills_cut_or_skipped_by_bank": cut, "peak_open_usd": round(peak, 2)}


def block(pos: list[dict], ndays: int) -> dict:
    if not pos:
        return {"n": 0}
    r = [x["ret"] for x in pos]
    m, t_ev = c.clustered_t(r, [x["ev"] for x in pos])
    _, t_day = c.clustered_t(r, [x["date"] for x in pos])
    pnl_ev = defaultdict(float)
    for x in pos:
        pnl_ev[x["ev"]] += x["pnl"]
    pnl = sum(pnl_ev.values())
    best = max(pnl_ev, key=pnl_ev.get)
    losses = [x for x in pos if x["pay"] < 1]
    return {"n": len(pos), "events": len(pnl_ev), "days": len({x["date"] for x in pos}),
            "no_win": round(sum(x["pay"] for x in pos) / len(pos), 4), "false_rulings_out": len(losses),
            "mean_ask": round(sum(x["a"] for x in pos) / len(pos), 5),
            "shares": round(sum(x["shares"] for x in pos), 1),
            "share_weighted_ask": round(sum(x["a"] * x["shares"] for x in pos) / max(sum(x["shares"] for x in pos),
                                                                                    EPS), 5),
            "net_per_usd": round(m, 6) if m is not None else None, "t_event": round(t_ev, 2) if t_ev else None,
            "t_date": round(t_day, 2) if t_day else None,
            "dollars": round(sum(x["cost"] for x in pos), 1), "pnl_usd": round(pnl, 3),
            "monthly_pct_on_1000": round(pnl / BANK / ndays * 30 * 100, 3),
            "monthly_pct_wo_best_event": round((pnl - pnl_ev[best]) / BANK / ndays * 30 * 100, 3),
            "best_event_pnl": round(pnl_ev[best], 3)}


def supply(evs, tapes_taker, run) -> dict:
    """Information: taker trades on ruled-out buckets after the report that ruled them out, by delay and side."""
    edges = [("le15m", 900), ("15-60m", 3600), ("1-6h", 6 * 3600), ("gt6h", 10 ** 9)]
    agg = {k: {"yes_bought_shares": 0.0, "yes_bought_usd": 0.0, "no_bought_shares": 0.0, "no_bought_usd": 0.0,
               "yes_sold_shares": 0.0, "yes_sold_usd": 0.0} for k, _ in edges}
    price_yes_buys = Counter()
    for pe in evs:
        for b, t_rep, _ in dead_buckets(pe, run["margin"], run["latency"]):
            for tok, side, px, size, ts, _, _ in tapes_taker.get(b["id"], []):
                if ts <= t_rep or ts > pe["closed"]:
                    continue
                k = next(name for name, lim in edges if ts - t_rep <= lim)
                if tok == 0 and side == "B":
                    agg[k]["yes_bought_shares"] += size
                    agg[k]["yes_bought_usd"] += size * px
                    price_yes_buys["0.001" if px < 0.0015 else "0.002-0.009" if px < 0.0095 else
                                   "0.01-0.049" if px < 0.0495 else "0.05+"] += size * px
                elif tok == 1 and side == "B":
                    agg[k]["no_bought_shares"] += size
                    agg[k]["no_bought_usd"] += size * px
                elif tok == 0 and side == "S":
                    agg[k]["yes_sold_shares"] += size
                    agg[k]["yes_sold_usd"] += size * px
    return {"by_delay": {k: {kk: round(vv, 1) for kk, vv in v.items()} for k, v in agg.items()},
            "yes_bought_usd_by_price": {k: round(v, 1) for k, v in price_yes_buys.items()}}


def phase_sim() -> None:
    hist = load_hist()
    evs, skipped = all_events()
    p = RUNS["primary"]
    tapes, tapes_taker, incomplete, dropped_tx, dead_total = {}, {}, 0, 0, 0
    for pe in evs:
        for b, _, _ in dead_buckets(pe, p["margin"], p["latency"]):
            dead_total += 1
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
            tapes_taker[b["id"]] = tp["taker"]
    n_listed = len(evs) + sum(skipped.values())
    no_station = skipped.get("no station code", 0) + skipped.get("few routine reports", 0)
    print(f"events {len(evs)}, skipped {dict(skipped)}; ruled-out buckets {dead_total}, without a complete tape "
          f"{incomplete}; transactions dropped {dropped_tx}", flush=True)
    ndays = (D_LAST - D_FIRST).days + 1
    out = {"_design": {"window": [str(D_FIRST), str(D_LAST)], "grid_hours": GRID_S // 3600, "cap_shares": CAP_SHARES,
                       "bank": BANK, "runs": RUNS, "events": len(evs), "skipped": dict(skipped),
                       "ruled_out_buckets_primary": dead_total, "incomplete_tapes": incomplete,
                       "dropped_transactions": dropped_tx, "buckets_total": sum(len(pe["buckets"]) for pe in evs)},
           "_protocol_hashes": c.read_jsonl(CACHE / "protocol-hashes.jsonl")}
    res = {}
    for name, run in RUNS.items():
        raw = [x for pe in evs for x in maker_fills(pe, hist, tapes, run)]
        pos, bk = apply_bank(raw)
        res[name] = pos
        out[f"maker_{name}"] = {**block(pos, ndays), **bk, "raw_fills": len(raw)}
    raw_t = [x for pe in evs for x in taker_fills(pe, tapes, RUNS["primary"])]
    pos_t, bk_t = apply_bank(raw_t)
    out["info_taker_arm"] = {**block(pos_t, ndays), **bk_t, "raw_fills": len(raw_t)}
    out["info_supply_after_ruling_out"] = supply(evs, tapes_taker, RUNS["primary"])
    prim = res["primary"]
    groups = {"unit_C": [x for x in prim if x["unit"] == "C"], "unit_F": [x for x in prim if x["unit"] == "F"],
              "ask_0.001": [x for x in prim if x["a"] < 0.0015],
              "ask_0.002-0.009": [x for x in prim if 0.0015 <= x["a"] < 0.0095],
              "ask_0.01+": [x for x in prim if x["a"] >= 0.0095],
              "first_half": [x for x in prim if x["date"] <= str(HALF_SPLIT)],
              "second_half": [x for x in prim if x["date"] > str(HALF_SPLIT)]}
    out["cuts_primary"] = {k: block(v, ndays) for k, v in groups.items()}
    out["false_rulings_out_primary"] = [{k: x[k] for k in ("ev", "city", "date", "bucket", "a", "shares")}
                                        for x in prim if x["pay"] < 1][:20]
    mp, ms = out["maker_primary"], out["maker_stress"]
    void = (dead_total and incomplete / dead_total > 0.10) or (n_listed and no_station / n_listed > 0.10)
    t_min = min(mp["t_event"], mp["t_date"]) if mp.get("t_event") is not None and mp.get("t_date") is not None \
        else None
    g1 = bool(mp.get("n", 0) >= 2 and (mp["net_per_usd"] or 0) > 0 and t_min is not None and t_min >= BAR_T)
    g2 = bool(ms.get("n", 0) >= 1 and (ms["net_per_usd"] or 0) > 0)
    g3 = bool(mp.get("n", 0) >= 1 and mp["pnl_usd"] > 0)
    g4 = bool(mp.get("n", 0) >= 1 and mp["monthly_pct_on_1000"] >= 5.0 and mp["monthly_pct_wo_best_event"] >= 2.5)
    out["_gate"] = {"bar_t": BAR_T, "t_min": t_min, "1_primary_positive_t": g1, "2_stress_positive": g2,
                    "3_beats_cash": g3, "4_money": g4,
                    "verdict": "VOID" if void else ("PASS-SCREEN" if g1 and g2 and g3 and g4 else "FAIL")}
    (HERE / "results.json").write_text(json.dumps(out, indent=1))
    c.write_json(CACHE / "positions-primary.json", prim)
    print("gate:", json.dumps(out["_gate"]))
    for k in ("maker_primary", "maker_stress", "info_taker_arm"):
        print(f"{k:16s}", json.dumps(out[k]))
    for k, v in out["cuts_primary"].items():
        print(f"  {k:16s}", json.dumps(v))
    print("supply:", json.dumps(out["info_supply_after_ruling_out"]))
    print("false rulings-out:", json.dumps(out["false_rulings_out_primary"]))


if __name__ == "__main__":
    CACHE.mkdir(parents=True, exist_ok=True)
    print("PROTOCOL.md sha256", log_protocol(sys.argv[1]))
    {"list": phase_list, "metar": phase_metar, "hist": phase_hist, "tapes": phase_tapes, "sim": phase_sim}[sys.argv[1]]()
