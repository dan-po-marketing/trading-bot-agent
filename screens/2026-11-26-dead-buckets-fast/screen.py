"""Development screen S = 17, family F: buy NO on Polymarket daily-temperature buckets one minute after a routine
airport report that rules them out is published. Director, 2026-11-26. Never counts toward any bar. Design and gate:
PROTOCOL.md in this folder (written first; its sha256 is appended to protocol-hashes.jsonl at the start of every phase).

    --run screens 2026-11-26-dead-buckets-fast/screen.py list    # closed events by end day (gamma)
    --run screens 2026-11-26-dead-buckets-fast/screen.py metar   # reports with receipt times (aviationweather.gov)
    --run screens 2026-11-26-dead-buckets-fast/screen.py tapes   # taker tapes of ruled-out buckets (Data API v2)
    --run screens 2026-11-26-dead-buckets-fast/screen.py sim     # replays, results.json

Downloads go to work/ in this folder as compressed batch files, written atomically, so a cut run keeps its work and
every phase resumes from what is there.
"""
from __future__ import annotations

import gzip
import hashlib
import json
import math
import os
import re
import sys
import time
from collections import Counter, defaultdict
from concurrent.futures import ThreadPoolExecutor
from datetime import date, datetime, timedelta, timezone
from zoneinfo import ZoneInfo

from lab import common as c

GAMMA = "https://gamma-api.polymarket.com"
DATA = "https://data-api.polymarket.com/v2"
AWC = "https://aviationweather.gov/api/data/metar"
HERE = c.ROOT / "screens" / "2026-11-26-dead-buckets-fast"
WORK = HERE / "work"
# Data API v2 /v2/trades: 300 requests per 10 s published (docs.polymarket.com, rate limits). Screen 26 drew 429s at
# 25/s and 40/s; the 11-25 sports screen ran 18/s without failures -> 18/s (60% of the published limit).
c.set_rate("data-api.polymarket.com", 18.0)
# aviationweather.gov Data API: published limit 100 requests a minute -> 1.5/s is 90% of it.
c.set_rate("aviationweather.gov", 1.5)

D_FIRST, D_LAST = date(2026, 10, 29), date(2026, 11, 24)
FRESH = {date(2026, 10, 29), date(2026, 10, 30), date(2026, 10, 31),
         date(2026, 11, 22), date(2026, 11, 23), date(2026, 11, 24)}
HALF_SPLIT = date(2026, 11, 11)          # first half: D <= 11-11
AWC_FROM = datetime(2026, 10, 28, 6, tzinfo=timezone.utc)
AWC_TO = datetime(2026, 11, 25, 12, tzinfo=timezone.utc)
AWC_CHUNK_H = 96
P_MAX = 0.997
CAP_USD = 50.0
BANK = 1000.0
BAR_T = 2.38                              # S = 17: max(2, sqrt(2 ln 17))
MIN_REPORTS = 12
RUNS = {"primary": {"margin": 0, "latency": 60, "phi": 0.5, "beyond": 0.0, "fee_rate": 0.01},
        "stress": {"margin": 1, "latency": 300, "phi": 0.25, "beyond": 0.001, "fee_rate": 0.05}}
MAX_PAGES = 50
EPS = 1e-9
DEADLINE_S = 17 * 60
STARTED = time.monotonic()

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
    c.append_jsonl(HERE / "protocol-hashes.jsonl", {"phase": phase, "at": c.iso(c.now()), "sha256": sha})
    return sha


def write_gz(path, obj) -> None:
    path.parent.mkdir(parents=True, exist_ok=True)
    tmp = path.with_name(path.name + ".tmp")
    with gzip.open(tmp, "wt", encoding="utf-8") as f:
        json.dump(obj, f, separators=(",", ":"))
    os.replace(tmp, path)


def read_gz(path):
    with gzip.open(path, "rt", encoding="utf-8") as f:
        return json.load(f)


# ---------- phase 1: events ----------

def bucket(title: str):
    """(lo, hi, unit) as integer degrees; lo None for 'or below', hi None for 'or higher' (#27's parser)."""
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
    for z in TZ.values():
        ZoneInfo(z)
    for d in drange(D_FIRST - timedelta(days=1), D_LAST + timedelta(days=1)):
        f = WORK / "list" / f"{d}.json.gz"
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
            mk = []
            for m in e.get("markets") or []:
                fs = jl(m.get("feeSchedule")) or {}
                mk.append({"id": str(m.get("id")), "cid": m.get("conditionId"), "title": m.get("groupItemTitle"),
                           "tokens": jl(m.get("clobTokenIds")) or [], "prices": jl(m.get("outcomePrices")) or [],
                           "fee_rate": fs.get("rate") if isinstance(fs, dict) else None})
            out.append({"id": str(e.get("id")), "slug": e.get("slug"), "city": mm.group(1), "date": str(tgt),
                        "station": st.group(1) if st else None, "closedTime": e.get("closedTime"), "markets": mk})
        write_gz(f, out)
        print(f"{d}: {len(evs)} events listed, {len(out)} parsed", flush=True)


def load_events() -> list[dict]:
    seen, out = set(), []
    for f in sorted((WORK / "list").glob("*.json.gz")):
        for e in read_gz(f):
            if e["id"] not in seen:
                seen.add(e["id"])
                out.append(e)
    return out


# ---------- phase 2: reports with receipt times ----------

def receipt_epoch(s) -> int | None:
    if not s:
        return None
    s = str(s).replace(" ", "T")
    try:
        return int(datetime.strptime(s[:19], "%Y-%m-%dT%H:%M:%S").replace(tzinfo=timezone.utc).timestamp())
    except ValueError:
        return None


def fetch_station(st: str) -> tuple[list, list]:
    """All reports for AWC_FROM..AWC_TO in 96-hour chunks: [obsTime, receipt epoch, metarType, rawOb]; chunk errors."""
    rows, errs = {}, []
    end = AWC_TO
    while end > AWC_FROM:
        start = max(AWC_FROM, end - timedelta(hours=AWC_CHUNK_H))
        hours = int((end - start).total_seconds() // 3600)
        try:
            j = c.get(AWC, ids=st, format="json", hours=hours, date=end.strftime("%Y-%m-%dT%H:%M:%SZ"))
            if isinstance(j, list):
                if len(j) >= 400:
                    errs.append([c.iso(end), "400-row cap reached"])
                for r in j:
                    key = (int(r.get("obsTime") or 0), str(r.get("rawOb") or ""))
                    rows[key] = [int(r.get("obsTime") or 0), receipt_epoch(r.get("receiptTime")),
                                 r.get("metarType"), str(r.get("rawOb") or "")]
        except Exception as ex:  # noqa: BLE001
            errs.append([c.iso(end), repr(ex)[:120]])
        end = start
    return sorted(rows.values()), errs


def phase_metar() -> None:
    stations = sorted({e["station"] for e in load_events() if e.get("station")})
    todo = [s for s in stations if not (WORK / "metar" / f"{s}.json.gz").exists()]
    print(f"stations: {len(stations)}, to fetch {len(todo)}", flush=True)

    def one(s):
        if out_of_time():
            return s, None
        rows, errs = fetch_station(s)
        write_gz(WORK / "metar" / f"{s}.json.gz", {"rows": rows, "errors": errs})
        return s, (len(rows), errs)

    with ThreadPoolExecutor(3) as ex:
        for s, r in ex.map(one, todo):
            print(s, r if r else "deadline: rerun to continue", flush=True)


def tenths_of(text: str):
    """The report's temperature in tenths of °C: the T-group when present, else the body's whole °C (#27)."""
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
    """Qualifying whole degree in the market's unit, halves rounded up (market text, #27 probe 2)."""
    if unit == "C":
        return (tenths + 5) // 10
    return (tenths * 18 + 3200 + 50) // 100


_METAR: dict = {}
DROPPED = Counter()


def load_reports(st: str) -> list[tuple[int, int, int]]:
    """[(obs epoch, receipt epoch, tenths)] of routine reports (metarType METAR) with a value and a receipt time."""
    if st in _METAR:
        return _METAR[st]
    f = WORK / "metar" / f"{st}.json.gz"
    out = []
    if f.exists():
        for obs, rec, typ, raw in read_gz(f)["rows"]:
            if typ != "METAR":
                DROPPED["not METAR (SPECI)"] += 1
                continue
            v = tenths_of(raw)
            if v is None:
                DROPPED["no value"] += 1
                continue
            if rec is None:
                DROPPED["no receipt time"] += 1
                continue
            out.append((obs, rec, v))
    _METAR[st] = sorted(out)
    return _METAR[st]


def parse_event(e: dict):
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
    reps = [r for r in load_reports(e["station"]) if l0 <= r[0] < l1]
    if len(reps) < MIN_REPORTS:
        return None, "few routine reports"
    reps.sort(key=lambda r: (r[1], r[0]))   # receipt order
    return {"id": e["id"], "city": e["city"], "station": e["station"], "d": d, "unit": units.pop(), "l0": l0,
            "l1": l1, "closed": int(c.parse(e["closedTime"]).timestamp()), "reports": reps, "buckets": bs}, None


def death(pe: dict, b: dict, margin: int):
    """(obs time, receipt time) of the first routine report on D, in receipt order, whose qualifying value is at
    least hi + 1 + margin; None if no such report."""
    hi = b["b"][1]
    if hi is None:
        return None
    for obs, rec, v in pe["reports"]:
        if qual(v, pe["unit"]) >= hi + 1 + margin:
            return obs, rec
    return None


def dead_buckets(pe: dict, run: dict):
    """[(bucket, report obs time, receipt time K, decision time T0)] with T0 before the close."""
    out = []
    for b in pe["buckets"]:
        r = death(pe, b, run["margin"])
        if r is None:
            continue
        t0 = r[1] + run["latency"]
        if t0 < pe["closed"]:
            out.append((b, r[0], r[1], t0))
    return out


_EVS = None


def all_events():
    global _EVS
    if _EVS is None:
        evs, skipped = [], Counter()
        for e in load_events():
            pe, why = parse_event(e)
            if pe:
                evs.append(pe)
            elif why != "outside the window":
                skipped[why] += 1
        _EVS = (evs, skipped)
    return _EVS


# ---------- phase 3: taker tapes ----------

def compact(r: dict, tokens: list) -> list:
    tok = 0 if r.get("token_id") == tokens[0] else 1 if r.get("token_id") == tokens[1] else -1
    return [tok, "B" if r.get("side") == "BUY" else "S", float(r["price"]), float(r["size"]), int(r["timestamp"])]


def walk(cid: str, stop_before: int):
    rows, cur = [], None
    for _ in range(MAX_PAGES):
        q = {"condition": cid, "taker_only": "true", "limit": 1000}
        if cur:
            q["cursor"] = cur
        j = c.get(f"{DATA}/trades", **q)
        data = j.get("data") or []
        rows += data
        cur = (j.get("pagination") or {}).get("next_cursor")
        if not cur or not data or min(int(r["timestamp"]) for r in data) < stop_before:
            return rows, True
    return rows, False


def tapes_done() -> dict:
    out = {}
    for f in sorted((WORK / "tapes").glob("*.json.gz")):
        out.update(read_gz(f))
    return out


def phase_tapes() -> None:
    evs, _ = all_events()
    have = tapes_done()
    todo = [(b, obs, pe["closed"]) for pe in evs for b, obs, _, _ in dead_buckets(pe, RUNS["primary"])
            if b["id"] not in have or not have[b["id"]].get("complete")]
    print(f"tapes to fetch: {len(todo)} (have {len(have)})", flush=True)

    def one(x):
        b, obs, closed = x
        try:
            lo, hi = obs - 3600, closed + 3600
            tk, ok = walk(b["cid"], lo)
            rows = [compact(r, b["tokens"]) for r in tk if lo <= int(r["timestamp"]) <= hi]
            return b["id"], {"complete": ok, "rows": rows, "n_raw": len(tk)}
        except Exception as ex:  # noqa: BLE001
            print("tape err", b["id"], repr(ex)[:100], flush=True)
            return b["id"], None

    n_files = len(list((WORK / "tapes").glob("*.json.gz")))
    done = errs = 0
    with ThreadPoolExecutor(16) as ex:
        for i in range(0, len(todo), 300):
            if out_of_time():
                print("deadline: rerun to continue", flush=True)
                break
            batch = {}
            for bid, r in ex.map(one, todo[i:i + 300]):
                if r is None:
                    errs += 1
                else:
                    batch[bid] = r
                    done += 1
            if batch:
                write_gz(WORK / "tapes" / f"b{n_files:04d}.json.gz", batch)
                n_files += 1
            print(f"tapes {done} done, {errs} errors, {time.monotonic() - STARTED:.0f}s", flush=True)


# ---------- phase 4: replays ----------

def fills_for(pe, tapes, run, own_price=False, yes_sells=False):
    out = []
    for b, obs, k, t0 in dead_buckets(pe, run):
        tp = tapes.get(b["id"])
        if tp is None:
            continue
        used = 0.0
        lim = P_MAX - run["beyond"] + EPS
        for tok, side, px, size, ts in tp:
            if ts < t0:
                continue
            if ts >= pe["closed"] or used >= CAP_USD - 1e-6:
                break
            if tok == 1 and side == "B" and px <= lim:
                ev_px = px
            elif yes_sells and tok == 0 and side == "S" and (1 - px) <= lim:
                ev_px = 1 - px
            else:
                continue
            price = min(ev_px, P_MAX) if own_price else P_MAX
            fee_sh = run["fee_rate"] * price * (1 - price)
            sh = min(run["phi"] * size, (CAP_USD - used) / (price + fee_sh))
            if sh <= EPS:
                continue
            used += sh * (price + fee_sh)
            out.append({"ev": pe["id"], "date": str(pe["d"]), "city": pe["city"], "unit": pe["unit"],
                        "bucket": b["id"], "t": ts, "price": price, "shares": sh, "fee": sh * fee_sh,
                        "pay": 1 - b["yes_pay"], "closed": pe["closed"], "after_receipt_s": ts - k,
                        "pub_delay_s": k - obs})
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


def ctr(xs: list[float], clusters: list):
    """Cluster-robust t; infinite when every unit is the same positive value (protocol, 'Statistics')."""
    if len(xs) >= 2 and max(xs) - min(xs) < 1e-12 and xs[0] > 0:
        return xs[0], math.inf
    return c.clustered_t(xs, clusters)


def r2(x, n=3):
    return None if x is None else (x if isinstance(x, float) and math.isinf(x) else round(x, n))


def block(pos: list[dict], dates: list) -> dict:
    ndays = len(dates)
    if not pos:
        return {"n": 0, "pnl_usd": 0.0, "monthly_pct_on_1000": 0.0}
    r = [x["ret"] for x in pos]
    m, t_ev = ctr(r, [x["ev"] for x in pos])
    _, t_day = ctr(r, [x["date"] for x in pos])
    pnl_ev, pnl_city, pnl_date = defaultdict(float), defaultdict(float), defaultdict(float)
    for x in pos:
        pnl_ev[x["ev"]] += x["pnl"]
        pnl_city[x["city"]] += x["pnl"]
        pnl_date[x["date"]] += x["pnl"]
    daily = [pnl_date.get(str(d), 0.0) / BANK for d in dates]
    _, t_bank = c.mean_t(daily)
    pnl = sum(pnl_ev.values())
    be, bc = max(pnl_ev, key=pnl_ev.get), max(pnl_city, key=pnl_city.get)
    return {"n": len(pos), "events": len(pnl_ev), "dates_with_fills": len(pnl_date), "dates": ndays,
            "no_win": round(sum(x["pay"] for x in pos) / len(pos), 4),
            "false_rulings_out": sum(1 for x in pos if x["pay"] < 1),
            "shares": round(sum(x["shares"] for x in pos), 1), "dollars": round(sum(x["cost"] for x in pos), 1),
            "mean_price": round(sum(x["price"] * x["shares"] for x in pos) / max(sum(x["shares"] for x in pos), EPS),
                                5),
            "net_per_usd": r2(m, 6), "t_event": r2(t_ev, 2), "t_date": r2(t_day, 2), "t_daily_bank": r2(t_bank, 2),
            "pnl_usd": round(pnl, 3), "monthly_pct_on_1000": round(pnl / BANK / ndays * 30 * 100, 3),
            "monthly_pct_wo_best_event": round((pnl - pnl_ev[be]) / BANK / ndays * 30 * 100, 3),
            "monthly_pct_wo_best_city": round((pnl - pnl_city[bc]) / BANK / ndays * 30 * 100, 3),
            "best_event": [be, round(pnl_ev[be], 3)], "best_city": [bc, round(pnl_city[bc], 3)],
            "median_hours_to_close": round(sorted((x["closed"] - x["t"]) / 3600 for x in pos)[len(pos) // 2], 2),
            "median_s_after_receipt": sorted(x["after_receipt_s"] for x in pos)[len(pos) // 2]}


def delay_table(evs, tapes) -> dict:
    """Information: NO bought by takers on ruled-out buckets (primary), by delay after publication (receipt)."""
    edges = [("before_publication", 0), ("0-1m", 60), ("1-2m", 120), ("2-5m", 300), ("5-10m", 600),
             ("10-30m", 1800), ("30-60m", 3600), ("1-6h", 6 * 3600), ("gt6h", 10 ** 9)]
    agg = {k: {"usd": 0.0, "shares": 0.0, "trades": 0, "usd_le_pmax": 0.0} for k, _ in edges}
    for pe in evs:
        for b, obs, k, _ in dead_buckets(pe, RUNS["primary"]):
            for tok, side, px, size, ts in tapes.get(b["id"], []):
                if not (tok == 1 and side == "B") or ts >= pe["closed"]:
                    continue
                dt = ts - k
                name = "before_publication" if dt < 0 else next(n for n, lim in edges[1:] if dt < lim)
                a = agg[name]
                a["usd"] += size * px
                a["shares"] += size
                a["trades"] += 1
                if px <= P_MAX + EPS:
                    a["usd_le_pmax"] += size * px
    out = {}
    for k, v in agg.items():
        if v["shares"] > 0:
            mp = v["usd"] / v["shares"]
            out[k] = {"trades": v["trades"], "usd": round(v["usd"]), "mean_price": round(mp, 5),
                      "gain_per_usd": round((1 - mp) / mp, 5), "usd_at_or_below_pmax": round(v["usd_le_pmax"])}
    return out


def phase_sim() -> None:
    evs, skipped = all_events()
    have = tapes_done()
    tapes, incomplete, dead_total = {}, 0, 0
    for pe in evs:
        for b, _, _, _ in dead_buckets(pe, RUNS["primary"]):
            dead_total += 1
            tp = have.get(b["id"])
            if tp is None or not tp.get("complete"):
                incomplete += 1
                continue
            tapes[b["id"]] = sorted(tp["rows"], key=lambda r: r[4])
    n_listed = len(evs) + sum(skipped.values())
    no_data = skipped.get("no station code", 0) + skipped.get("few routine reports", 0)
    dates = list(drange(D_FIRST, D_LAST))
    fresh_dates = [d for d in dates if d in FRESH]
    delays = defaultdict(list)
    for pe in evs:
        for obs, rec, _ in pe["reports"]:
            delays[pe["station"]].append(rec - obs)
    st_delay = {s: sorted(v)[len(v) // 2] for s, v in sorted(delays.items())}
    print(f"events {len(evs)}, skipped {dict(skipped)}; ruled-out buckets {dead_total}, without a complete tape "
          f"{incomplete}; reports dropped {dict(DROPPED)}", flush=True)
    out = {"_design": {"window": [str(D_FIRST), str(D_LAST)], "fresh": sorted(str(d) for d in FRESH),
                       "p_max": P_MAX, "cap_usd": CAP_USD, "bank": BANK, "runs": RUNS, "events": len(evs),
                       "listed_in_window": n_listed, "skipped": dict(skipped), "reports_dropped": dict(DROPPED),
                       "ruled_out_buckets_primary": dead_total, "incomplete_tapes": incomplete,
                       "buckets_total": sum(len(pe["buckets"]) for pe in evs)},
           "_protocol_hashes": c.read_jsonl(HERE / "protocol-hashes.jsonl")}
    res = {}
    for name, run in RUNS.items():
        raw = [x for pe in evs for x in fills_for(pe, tapes, run)]
        pos, bk = apply_bank(raw)
        res[name] = pos
        out[name] = {**block(pos, dates), **bk, "raw_fills": len(raw)}
    prim = res["primary"]
    fr = [x for x in prim if date.fromisoformat(x["date"]) in FRESH]
    out["fresh_dates_primary"] = block(fr, fresh_dates)
    groups = {"unit_C": [x for x in prim if x["unit"] == "C"], "unit_F": [x for x in prim if x["unit"] == "F"],
              "first_half": [x for x in prim if date.fromisoformat(x["date"]) <= HALF_SPLIT],
              "second_half": [x for x in prim if date.fromisoformat(x["date"]) > HALF_SPLIT],
              "seen_dates": [x for x in prim if date.fromisoformat(x["date"]) not in FRESH]}
    out["cuts_primary"] = {k: {kk: v for kk, v in block(g, dates).items() if kk in (
        "n", "events", "dollars", "pnl_usd", "monthly_pct_on_1000", "false_rulings_out")} for k, g in groups.items()}
    for label, kw in (("info_own_price", {"own_price": True}), ("info_with_yes_sells", {"yes_sells": True})):
        raw = [x for pe in evs for x in fills_for(pe, tapes, RUNS["primary"], **kw)]
        pos, bk = apply_bank(raw)
        out[label] = {**block(pos, dates), **bk, "raw_fills": len(raw)}
    out["info_no_bought_by_delay_after_publication"] = delay_table(evs, tapes)
    out["info_station_median_publication_delay_s"] = st_delay
    out["false_rulings_out_primary"] = [{k: x[k] for k in ("ev", "city", "date", "bucket", "price", "shares")}
                                        for x in prim if x["pay"] < 1][:20]
    mp, ms, mf = out["primary"], out["stress"], out["fresh_dates_primary"]
    void = (dead_total and incomplete / dead_total > 0.10) or (n_listed and no_data / n_listed > 0.10)

    def tval(x):
        return -math.inf if x is None else x
    g1 = bool(mp.get("n", 0) >= 2 and (mp.get("net_per_usd") or 0) > 0
              and min(tval(mp.get("t_event")), tval(mp.get("t_date"))) >= BAR_T
              and tval(mp.get("t_daily_bank")) >= BAR_T)
    g2 = bool(ms.get("n", 0) >= 1 and (ms.get("net_per_usd") or 0) > 0 and ms["pnl_usd"] > 0)
    g3 = bool(mp.get("n", 0) >= 1 and mp["pnl_usd"] > 0)
    g4 = bool(mp.get("n", 0) >= 1 and mp["monthly_pct_on_1000"] >= 5.0 and mp["monthly_pct_wo_best_event"] >= 2.5
              and mp["monthly_pct_wo_best_city"] >= 2.5)
    g5 = bool(mf.get("n", 0) >= 1 and mf["monthly_pct_on_1000"] >= 5.0)
    out["_gate"] = {"bar_t": BAR_T, "1_primary_positive_t": g1, "2_stress_positive": g2, "3_beats_cash": g3,
                    "4_money": g4, "5_fresh_dates_money": g5,
                    "void_reasons": {"incomplete_tape_share": round(incomplete / dead_total, 4) if dead_total else None,
                                     "no_data_event_share": round(no_data / n_listed, 4) if n_listed else None},
                    "verdict": "VOID" if void else ("PASS-SCREEN" if g1 and g2 and g3 and g4 and g5 else "FAIL")}

    def enc(o):
        if isinstance(o, float) and math.isinf(o):
            return "inf"
        if isinstance(o, dict):
            return {k: enc(v) for k, v in o.items()}
        if isinstance(o, list):
            return [enc(v) for v in o]
        return o
    (HERE / "results.json").write_text(json.dumps(enc(out), indent=1))
    write_gz(WORK / "positions-primary.json.gz", prim)
    print("gate:", json.dumps(enc(out["_gate"])))
    for k in ("primary", "stress", "fresh_dates_primary", "info_own_price", "info_with_yes_sells"):
        print(f"{k:22s}", json.dumps(enc(out[k])))
    for k, v in out["cuts_primary"].items():
        print(f"  {k:14s}", json.dumps(v))
    print("delays:", json.dumps(out["info_no_bought_by_delay_after_publication"]))
    print("false rulings-out:", json.dumps(out["false_rulings_out_primary"]))


if __name__ == "__main__":
    print("PROTOCOL.md sha256", log_protocol(sys.argv[1]))
    {"list": phase_list, "metar": phase_metar, "tapes": phase_tapes, "sim": phase_sim}[sys.argv[1]]()
