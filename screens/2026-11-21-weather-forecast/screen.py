"""Development screen, family O: Polymarket daily-temperature buckets vs the public ECMWF forecast.
Director, 2026-11-21. Never counts toward any bar. Design and gate: README.md in this folder (written first).

    --run screens 2026-11-21-weather-forecast/screen.py list    # closed events, by end day (gamma)
    --run screens 2026-11-21-weather-forecast/screen.py fc      # ECMWF IFS 00 UTC run of D-1 per city-day
    --run screens 2026-11-21-weather-forecast/screen.py hist    # YES midpoints at T = D-1 12:00 UTC
    --run screens 2026-11-21-weather-forecast/screen.py sim     # the replay, its diagnostics, results.json

Raw downloads go to experiments/E2-endgame-favourites/cache/screen-2026-11-21-weather/ (gitignored). Every phase
resumes from its cache, so the 20-minute --run limit only splits the work.
"""
from __future__ import annotations

import hashlib
import json
import math
import re
import sys
import time
import urllib.error
from collections import Counter, defaultdict
from concurrent.futures import ThreadPoolExecutor
from datetime import date, datetime, timedelta, timezone
from zoneinfo import ZoneInfo

from lab import common as c

GAMMA, CLOB, OM = "https://gamma-api.polymarket.com", "https://clob.polymarket.com", \
    "https://single-runs-api.open-meteo.com/v1/forecast"
CACHE = c.ROOT / "experiments" / "E2-endgame-favourites" / "cache" / "screen-2026-11-21-weather"
HERE = c.ROOT / "screens" / "2026-11-21-weather-forecast"
STATIONS = json.loads((c.ROOT / "screens" / "2026-11-19-weather-probe" / "stations.json").read_text())
WARM = (date(2026, 9, 6), date(2026, 10, 5))       # calibration only
REPLAY = (date(2026, 10, 6), date(2026, 11, 19))   # trades
DECIDE_H = 12                                      # T = D-1 12:00 UTC
MAX_AGE_S = 3600
WINDOW_D, MIN_N, SHRINK = 31, 10, 5
FLOOR = {"C": 0.8, "F": 1.4}
THETA = 0.08
THETAS = (0.05, 0.08, 0.12)
H, H_STRESS, RATE_MIN, RATE_STRESS = 0.02, 0.03, 0.01, 0.05
M_LO, M_HI = 0.03, 0.97
STAKE, PER_EVENT = 10.0, 3
DEADLINE_S = 17 * 60
STARTED = time.monotonic()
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


# ---------- phase 1: events ----------

def bucket(title: str):
    """(lo, hi, unit) as integer degrees; lo None for 'or below', hi None for 'or higher'."""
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
    CACHE.mkdir(parents=True, exist_ok=True)
    for d in drange(WARM[0] - timedelta(days=1), REPLAY[1] + timedelta(days=1)):
        f = CACHE / f"list-{d}.json"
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
            city = mm.group(1)
            tgt = date(int(mm.group(4)), MONTHS[mm.group(2)], int(mm.group(3)))
            mk = []
            for m in e.get("markets") or []:
                mk.append({"id": str(m.get("id")), "title": m.get("groupItemTitle"),
                           "token": (jl(m.get("clobTokenIds")) or [None])[0], "prices": jl(m.get("outcomePrices")),
                           "fee": jl(m.get("feeSchedule")), "vol": float(m.get("volumeNum") or 0),
                           "closed": m.get("closed")})
            out.append({"id": str(e.get("id")), "slug": e.get("slug"), "city": city, "date": str(tgt),
                        "end": e.get("endDate"), "closedTime": e.get("closedTime"), "markets": mk})
        f.write_text(json.dumps(out))
        print(f"{d}: {len(evs)} events listed, {len(out)} parsed")


def load_events() -> list[dict]:
    seen, out = set(), []
    for f in sorted(CACHE.glob("list-*.json")):
        for e in json.loads(f.read_text()):
            if e["id"] not in seen:
                seen.add(e["id"])
                out.append(e)
    return out


def parse_event(e: dict) -> dict | None:
    """Buckets in order, the unit, the winner index; None if malformed."""
    bs = []
    for m in e["markets"]:
        b = bucket(m["title"])
        if b is None or not m.get("token"):
            return None
        bs.append((b, m))
    units = {b[2] for b, _ in bs}
    if len(units) != 1 or len(bs) < 3:
        return None
    bs.sort(key=lambda x: (-1e9 if x[0][0] is None else x[0][0]))
    win = [i for i, (_, m) in enumerate(bs) if (m.get("prices") or [None])[0] in ("1", 1, 1.0)]
    return {"unit": units.pop(), "buckets": [b for b, _ in bs], "markets": [m for _, m in bs],
            "winner": win[0] if len(win) == 1 else None}


# ---------- phase 2: forecasts ----------

def fc_path(city: str, run: date):
    return CACHE / "fc" / f"{city}-{run}.json"


def fetch_fc(city: str, run: date, unit: str) -> dict:
    st = STATIONS[city]
    lat, lon = st["lat_lon"]
    r = c.get(OM, latitude=lat, longitude=lon, hourly="temperature_2m", models="ecmwf_ifs025",
              run=f"{run}T00:00", forecast_days=3, timezone="auto", timeformat="unixtime",
              temperature_unit="fahrenheit" if unit == "F" else "celsius")
    h = r.get("hourly") or {}
    out = {"tz": r.get("timezone"), "off": r.get("utc_offset_seconds"), "t": h.get("time") or [],
           "v": h.get("temperature_2m") or []}
    fc_path(city, run).write_text(json.dumps(out))
    return out


def phase_fc_multi() -> None:
    """The same forecasts as phase_fc, one request per (run, unit) for all cities at once: the single-city requests
    took several seconds each (2026-11-21 00:50 UTC). Open-Meteo counts each location as a call, so the request rate
    is set to stay near 360 locations a minute, 60% of the free tier's 600 a minute."""
    (CACHE / "fc").mkdir(parents=True, exist_ok=True)
    c.set_rate("single-runs-api.open-meteo.com", 0.25)
    need = defaultdict(set)
    for e in load_events():
        pe = parse_event(e)
        if not pe or e["city"] not in STATIONS or not STATIONS[e["city"]].get("lat_lon"):
            continue
        d = date.fromisoformat(e["date"])
        if WARM[0] <= d <= REPLAY[1] and not fc_path(e["city"], d - timedelta(days=1)).exists():
            need[(d - timedelta(days=1), pe["unit"])].add(e["city"])
    print(f"requests to make: {len(need)} for {sum(len(v) for v in need.values())} city-runs")
    done = errs = 0
    for (run, unit), cities in sorted(need.items(), reverse="rev" in sys.argv):
        if out_of_time():
            print("deadline: rerun to continue")
            break
        cs = sorted(x for x in cities if not fc_path(x, run).exists())   # another process may have written it
        if not cs:
            continue
        try:
            r = c.get(OM, latitude=",".join(str(STATIONS[x]["lat_lon"][0]) for x in cs),
                      longitude=",".join(str(STATIONS[x]["lat_lon"][1]) for x in cs), hourly="temperature_2m",
                      models="ecmwf_ifs025", run=f"{run}T00:00", forecast_days=3, timezone="auto",
                      timeformat="unixtime", temperature_unit="fahrenheit" if unit == "F" else "celsius")
        except Exception as ex:  # noqa: BLE001
            errs += 1
            print("fc err", run, unit, repr(ex)[:160])
            continue
        r = r if isinstance(r, list) else [r]
        if len(r) != len(cs):
            errs += 1
            print("fc mismatch", run, unit, len(r), len(cs))
            continue
        for city, x in zip(cs, r):
            h = x.get("hourly") or {}
            fc_path(city, run).write_text(json.dumps({"tz": x.get("timezone"), "off": x.get("utc_offset_seconds"),
                                                      "t": h.get("time") or [], "v": h.get("temperature_2m") or []}))
            done += 1
    print(f"city-runs written {done}, failed requests {errs}, {time.monotonic() - STARTED:.0f}s")


PREV = "https://previous-runs-api.open-meteo.com/v1/forecast"


def phase_prev() -> None:
    """README, Deviation: one Previous Runs request per city for the whole window, lead days 1-3."""
    (CACHE / "prev").mkdir(parents=True, exist_ok=True)
    c.set_rate("previous-runs-api.open-meteo.com", 1.0)   # free tier 600 calls a minute; long windows count as several
    units = {}
    for e in load_events():
        pe = parse_event(e)
        if pe and e["city"] in STATIONS and STATIONS[e["city"]].get("lat_lon"):
            units[e["city"]] = pe["unit"]
    for city, unit in sorted(units.items()):
        f = CACHE / "prev" / f"{city}.json"
        if f.exists():
            continue
        lat, lon = STATIONS[city]["lat_lon"]
        try:
            r = c.get(PREV, latitude=lat, longitude=lon, start_date=str(WARM[0] - timedelta(days=1)),
                      end_date=str(REPLAY[1] + timedelta(days=1)), models="ecmwf_ifs025", timezone="auto",
                      timeformat="unixtime", temperature_unit="fahrenheit" if unit == "F" else "celsius",
                      hourly="temperature_2m_previous_day1,temperature_2m_previous_day2,temperature_2m_previous_day3")
        except Exception as ex:  # noqa: BLE001
            print("prev err", city, repr(ex)[:150])
            continue
        h = r.get("hourly") or {}
        f.write_text(json.dumps({"tz": r.get("timezone"), "off": r.get("utc_offset_seconds"), "t": h.get("time") or [],
                                 **{f"d{k}": h.get(f"temperature_2m_previous_day{k}") or [] for k in (1, 2, 3)}}))
        print(city, unit, len(h.get("time") or []), "hours")


_PREV: dict = {}


def forecast_max_prev(city: str, d: date) -> float | None:
    """README, Deviation: max over local date d of, per hour H, previous_dayN with N = 1 if H < d 06:00 UTC,
    2 if H < d+1 06:00 UTC, else 3: every value from a run initialised by d-1 00:00 UTC."""
    if city not in _PREV:
        p = CACHE / "prev" / f"{city}.json"
        _PREV[city] = json.loads(p.read_text()) if p.exists() else None
    r = _PREV[city]
    if not r:
        return None
    try:
        tz = ZoneInfo(r["tz"])
    except Exception:  # noqa: BLE001
        tz = timezone(timedelta(seconds=r.get("off") or 0))
    c1 = datetime(d.year, d.month, d.day, 6, tzinfo=timezone.utc).timestamp()
    c2 = c1 + 86400
    vals = []
    for i, t in enumerate(r["t"]):
        if datetime.fromtimestamp(t, timezone.utc).astimezone(tz).date() != d:
            continue
        v = r["d1"][i] if t < c1 else r["d2"][i] if t < c2 else r["d3"][i]
        if v is not None:
            vals.append(v)
    return max(vals) if len(vals) >= 20 else None


def phase_fc() -> None:
    (CACHE / "fc").mkdir(parents=True, exist_ok=True)
    # Open-Meteo free tier: 600 calls a minute, 5,000 an hour, 10,000 a day; 4/s is 40% of the minute cap and the
    # whole screen needs about 3,600 calls.
    c.set_rate("single-runs-api.open-meteo.com", 4.0)
    todo = []
    for e in load_events():
        pe = parse_event(e)
        if not pe or e["city"] not in STATIONS or not STATIONS[e["city"]].get("lat_lon"):
            continue
        d = date.fromisoformat(e["date"])
        if not (WARM[0] <= d <= REPLAY[1]):
            continue
        run = d - timedelta(days=1)
        if not fc_path(e["city"], run).exists():
            todo.append((e["city"], run, pe["unit"]))
    todo = sorted(set(todo))
    print(f"forecasts to fetch: {len(todo)}")
    done = errs = 0

    def one(x):
        try:
            fetch_fc(*x)
            return True
        except Exception as ex:  # noqa: BLE001
            print("fc err", x, repr(ex)[:120])
            return False

    with ThreadPoolExecutor(6) as ex:
        for i in range(0, len(todo), 120):
            if out_of_time():
                print("deadline: rerun to continue")
                break
            for ok in ex.map(one, todo[i:i + 120]):
                done += ok
                errs += not ok
    print(f"fetched {done}, errors {errs}, {time.monotonic() - STARTED:.0f}s")


def forecast_max(city: str, d: date) -> float | None:
    p = fc_path(city, d - timedelta(days=1))
    if not p.exists():
        return None
    r = json.loads(p.read_text())
    try:
        tz = ZoneInfo(r["tz"])
        loc = [datetime.fromtimestamp(t, timezone.utc).astimezone(tz).date() for t in r["t"]]
    except Exception:  # noqa: BLE001
        loc = [(datetime.fromtimestamp(t + (r.get("off") or 0), timezone.utc)).date() for t in r["t"]]
    v = [x for x, dd in zip(r["v"], loc) if dd == d and x is not None]
    return max(v) if len(v) >= 20 else None


# ---------- phase 3: midpoints at T ----------

def decide_at(d: date) -> datetime:
    return datetime(d.year, d.month, d.day, DECIDE_H, tzinfo=timezone.utc) - timedelta(days=1)


def fetch_mid(tok: str, T: int) -> list:
    h = c.get(f"{CLOB}/prices-history", market=tok, startTs=T - 7200, endTs=T, fidelity=10).get("history", [])
    pts = sorted((int(x["t"]), float(x["p"])) for x in h if int(x["t"]) <= T)
    return list(pts[-1]) if pts else [None, None]


def phase_hist() -> None:
    c.RATE_PER_S["clob.polymarket.com"] = 40.0   # /prices-history: 1,000 req/10 s published -> 40% of it
    evs = [e for e in load_events() if REPLAY[0] <= date.fromisoformat(e["date"]) <= REPLAY[1]
           and e["city"] in STATIONS and STATIONS[e["city"]].get("lat_lon")]
    by_day = defaultdict(list)
    for e in evs:
        by_day[e["date"]].append(e)
    for d in sorted(by_day):
        f = CACHE / f"hist-{d}.jsonl"
        done = {r["id"] for r in c.read_jsonl(f)} if f.exists() else set()
        T = int(decide_at(date.fromisoformat(d)).timestamp())
        todo = [(m["id"], m["token"]) for e in by_day[d] if parse_event(e) for m in e["markets"] if m["id"] not in done]
        if not todo:
            continue
        if out_of_time():
            print("deadline: rerun to continue")
            return

        def one(x):
            try:
                return {"id": x[0], "pt": fetch_mid(x[1], T)}
            except Exception as ex:  # noqa: BLE001
                print("hist err", x[0], repr(ex)[:100])
                return None

        with ThreadPoolExecutor(32) as ex:
            rows = [r for r in ex.map(one, todo) if r]
        c.append_jsonl(f, rows)
        print(f"{d}: {len(rows)}/{len(todo)} midpoints, {time.monotonic() - STARTED:.0f}s")


# ---------- phase 4: the replay ----------

def phi(z: float) -> float:
    return 0.5 * (1 + math.erf(z / math.sqrt(2)))


def cdf(x: float, mu: float, s: float) -> float:
    if x == math.inf:
        return 1.0
    if x == -math.inf:
        return 0.0
    return 0.8 * phi((x - mu) / (0.8 * s)) + 0.2 * phi((x - mu) / (1.6 * s))


def bounds(b) -> tuple[float, float]:
    lo, hi, _ = b
    return (-math.inf if lo is None else lo - 0.5, math.inf if hi is None else hi + 0.5)


def observed(b, unit: str) -> float:
    w = 1 if unit == "C" else 2
    lo, hi, _ = b
    if lo is None:
        return hi - (w - 1) / 2
    if hi is None:
        return lo + (w - 1) / 2
    return (lo + hi) / 2


def region(city: str) -> str:
    lon = STATIONS[city]["lat_lon"][1]
    return "americas" if lon < -30 else "europe_africa_mideast" if lon < 60 else "asia_oceania"


def h_hash(s: str) -> int:
    return int(hashlib.sha256(s.encode()).hexdigest()[:12], 16)


def phase_sim() -> None:
    evs = []
    for e in load_events():
        if e["city"] not in STATIONS or not STATIONS[e["city"]].get("lat_lon"):
            continue
        d = date.fromisoformat(e["date"])
        if not (WARM[0] <= d <= REPLAY[1]):
            continue
        pe = parse_event(e)
        if not pe:
            continue
        f = forecast_max_prev(e["city"], d)                 # README, Deviation
        e.update(pe, d=d, f=f, closed_at=c.parse(e["closedTime"]) if e.get("closedTime") else None)
        if f is not None and pe["winner"] is not None:
            e["err"] = observed(pe["buckets"][pe["winner"]], pe["unit"]) - f
        evs.append(e)
    print(f"events: {len(evs)}; with forecast {sum(e['f'] is not None for e in evs)}; with a unique winner "
          f"{sum(e['winner'] is not None for e in evs)}; units {Counter(e['unit'] for e in evs)}")
    mids = {}
    for f in CACHE.glob("hist-*.jsonl"):
        for r in c.read_jsonl(f):
            mids[r["id"]] = r["pt"]
    by_city = defaultdict(list)
    for e in evs:
        if "err" in e:
            by_city[e["city"]].append(e)

    def calib(e: dict, T: datetime):
        """(bias, spread, n) for the city of e at T, from earlier closed events only."""
        lo_d, hi_d = e["d"] - timedelta(days=WINDOW_D), e["d"] - timedelta(days=2)

        def errs(city):
            return [x["err"] for x in by_city[city] if lo_d <= x["d"] <= hi_d and x["closed_at"] and x["closed_at"] < T]
        own = errs(e["city"])
        n = len(own)
        if n < MIN_N:
            return None
        pool = []
        for city in by_city:
            xs = errs(city)
            if xs and by_city[city][0]["unit"] == e["unit"]:
                bc = sum(xs) / (len(xs) + SHRINK)
                pool += [(x - bc) ** 2 for x in xs]
        s_pool2 = sum(pool) / len(pool)
        b = sum(own) / (n + SHRINK)
        s = math.sqrt((sum((x - b) ** 2 for x in own) + SHRINK * s_pool2) / (n + SHRINK))
        return b, max(s, FLOOR[e["unit"]]), n

    rows, scored, skipped = [], [], Counter()
    for e in evs:
        if not (REPLAY[0] <= e["d"] <= REPLAY[1]):
            continue
        if e["f"] is None:
            skipped["no forecast"] += 1
            continue
        if e["winner"] is None:
            skipped["no unique winner"] += 1
            continue
        T = decide_at(e["d"])
        cal = calib(e, T)
        if not cal:
            skipped["calibration n < 10"] += 1
            continue
        b, s, n = cal
        mu = e["f"] + b
        qs = [cdf(bounds(bk)[1], mu, s) - cdf(bounds(bk)[0], mu, s) for bk in e["buckets"]]
        ms = []
        for m in e["markets"]:
            pt = mids.get(m["id"])
            ok = pt and pt[0] is not None and int(T.timestamp()) - pt[0] <= MAX_AGE_S
            ms.append(float(pt[1]) if ok else None)
        if all(x is None for x in ms):
            skipped["no fresh midpoint"] += 1
            continue
        y = [1 if i == e["winner"] else 0 for i in range(len(qs))]
        if all(x is not None for x in ms) and sum(ms) > 0:
            tot = sum(ms)
            mn = [max(x / tot, 1e-4) for x in ms]
            scored.append({"q_win": max(qs[e["winner"]], 1e-4), "m_win": mn[e["winner"]],
                           "brier_q": sum((q - yy) ** 2 for q, yy in zip(qs, y)),
                           "brier_m": sum((x - yy) ** 2 for x, yy in zip(mn, y)), "overround": tot})
        cands = []
        for i, (q, m) in enumerate(zip(qs, ms)):
            if m is None or not (M_LO <= m <= M_HI):
                continue
            mk = e["markets"][i]
            rate = max(float((mk.get("fee") or {}).get("rate") or 0), RATE_MIN) if isinstance(mk.get("fee"), dict) \
                else RATE_MIN
            cands.append({"i": i, "side": "YES", "edge": q - (m + H), "q": q, "m": m, "pay": y[i], "rate": rate})
            cands.append({"i": i, "side": "NO", "edge": (m - H) - q, "q": 1 - q, "m": 1 - m, "pay": 1 - y[i],
                          "rate": rate})
        base = {"ev": e["id"], "city": e["city"], "date": str(e["d"]), "unit": e["unit"], "region": region(e["city"]),
                "f": e["f"], "mu": mu, "s": s, "n_cal": n, "n_tradable": len(cands) // 2}
        rows.append({**base, "cands": cands})
    print("skipped:", dict(skipped), "| events replayed:", len(rows), "| scored (all buckets fresh):", len(scored))

    def take(r, theta, side=None):
        cs = [x for x in r["cands"] if x["edge"] >= theta and (side is None or x["side"] == side)]
        cs.sort(key=lambda x: -x["edge"])
        return cs[:PER_EVENT]

    def net(x, h, rate=None):
        px = min(x["m"] + h, 0.999)
        sh = STAKE / px
        fee = sh * (x["rate"] if rate is None else rate) * px * (1 - px)
        return (sh * x["pay"] - STAKE - fee) / (STAKE + fee)

    def block(pos: list[dict]) -> dict:
        if not pos:
            return {"n": 0}
        r = [net(x, H) for x in pos]
        rs = [net(x, H_STRESS, RATE_STRESS) for x in pos]
        m, t = c.clustered_t(r, [x["ev"] for x in pos])
        _, t_day = c.clustered_t(r, [x["date"] for x in pos])
        mst, tst = c.clustered_t(rs, [x["ev"] for x in pos])
        pnl = defaultdict(float)
        for x, v in zip(pos, r):
            pnl[x["ev"]] += v * STAKE
        best = max(pnl, key=pnl.get)
        tot = sum(pnl.values())
        return {"n": len(pos), "events": len(pnl), "days": len({x["date"] for x in pos}),
                "win": round(sum(x["pay"] for x in pos) / len(pos), 4),
                "fill": round(sum(min(x["m"] + H, 0.999) for x in pos) / len(pos), 4),
                "q": round(sum(x["q"] for x in pos) / len(pos), 4),
                "net_per_usd": round(m, 4), "t_event": round(t, 2) if t else None,
                "t_day": round(t_day, 2) if t_day else None,
                "net_stress_per_usd": round(mst, 4), "t_stress": round(tst, 2) if tst else None,
                "pnl_usd": round(tot, 1), "pnl_wo_best_event_usd": round(tot - pnl[best], 1)}

    out = {}
    for theta in THETAS:
        pos = [{**base_of(r), **x} for r in rows for x in take(r, theta)]
        out[f"theta_{theta}"] = block(pos)
    prim = [{**base_of(r), **x} for r in rows for x in take(r, THETA)]
    groups = {
        "primary": prim,
        "yes_only": [{**base_of(r), **x} for r in rows for x in take(r, THETA, "YES")],
        "no_only": [{**base_of(r), **x} for r in rows for x in take(r, THETA, "NO")],
        "unit_F": [x for x in prim if x["unit"] == "F"], "unit_C": [x for x in prim if x["unit"] == "C"],
        "fill_lt_15": [x for x in prim if x["m"] + H < 0.15], "fill_15_40": [x for x in prim if 0.15 <= x["m"] + H < 0.40],
        "fill_40_70": [x for x in prim if 0.40 <= x["m"] + H < 0.70], "fill_70_up": [x for x in prim if x["m"] + H >= 0.70],
        "first_half": [x for x in prim if x["date"] <= "2026-10-28"], "second_half": [x for x in prim if x["date"] > "2026-10-28"],
    }
    for reg in ("americas", "europe_africa_mideast", "asia_oceania"):
        groups[f"region_{reg}"] = [x for x in prim if x["region"] == reg]
    for k, v in groups.items():
        out[k] = block(v)
    # placebo: same count per traded event, random tradable buckets and sides
    plac = []
    n_by_ev = Counter(x["ev"] for x in prim)
    for r in rows:
        k = n_by_ev.get(r["ev"], 0)
        if not k:
            continue
        idx = sorted({x["i"] for x in r["cands"]}, key=lambda i: h_hash(f"{r['ev']}:{i}:placebo"))[:k]
        for i in idx:
            side = "YES" if h_hash(f"{r['ev']}:{i}:side") % 2 == 0 else "NO"
            x = next(x for x in r["cands"] if x["i"] == i and x["side"] == side)
            plac.append({**base_of(r), **x})
    out["placebo"] = block(plac)
    # scores on events whose every bucket had a fresh midpoint
    if scored:
        out["_scores"] = {"events": len(scored),
                          "logscore_model": round(sum(math.log(x["q_win"]) for x in scored) / len(scored), 4),
                          "logscore_market": round(sum(math.log(x["m_win"]) for x in scored) / len(scored), 4),
                          "brier_model": round(sum(x["brier_q"] for x in scored) / len(scored), 4),
                          "brier_market": round(sum(x["brier_m"] for x in scored) / len(scored), 4),
                          "overround_mean": round(sum(x["overround"] for x in scored) / len(scored), 4)}
        d_ls = [math.log(x["q_win"]) - math.log(x["m_win"]) for x in scored]
        out["_scores"]["logscore_diff_t"] = round(c.mean_t(d_ls)[1] or 0, 2)
    # calibration summary and bank arithmetic
    errs = [e["err"] for e in evs if "err" in e and REPLAY[0] <= e["d"] <= REPLAY[1]]
    per_day = Counter(x["date"] for x in prim)
    days_sorted = sorted(per_day)
    open_usd = max((per_day[d] + per_day.get(str(date.fromisoformat(d) + timedelta(days=1)), 0)) * STAKE
                   for d in days_sorted) if days_sorted else 0
    p = out["primary"]
    ndays = (REPLAY[1] - REPLAY[0]).days + 1
    out["_bank"] = {"positions_per_day": round(len(prim) / ndays, 1), "max_open_usd_approx": open_usd,
                    "pnl_usd": p.get("pnl_usd"), "monthly_pct_on_1000": round((p.get("pnl_usd") or 0) / 1000 / ndays * 30 * 100, 2)}
    out["_calibration"] = {"replay_errors": len(errs), "mean_err": round(sum(errs) / len(errs), 3) if errs else None,
                           "rms_err": round(math.sqrt(sum(x * x for x in errs) / len(errs)), 3) if errs else None,
                           "mean_s_used": round(sum(r["s"] for r in rows) / len(rows), 3) if rows else None}
    out["_gate"] = {"rule": "primary net per dollar at primary costs > 0 and > placebo",
                    "net_per_usd": p.get("net_per_usd"), "placebo_net_per_usd": out["placebo"].get("net_per_usd"),
                    "pass": bool(p.get("n") and p["net_per_usd"] > 0 and p["net_per_usd"] > (out["placebo"].get("net_per_usd") or -9))}
    out["_design"] = {"warm": [str(x) for x in WARM], "replay": [str(x) for x in REPLAY], "decide_utc_hour_on_D-1": DECIDE_H,
                      "theta": THETA, "h": H, "h_stress": H_STRESS, "rate_min": RATE_MIN, "rate_stress": RATE_STRESS,
                      "per_event": PER_EVENT, "stake": STAKE, "events_replayed": len(rows), "skipped": dict(skipped)}
    (HERE / "results.json").write_text(json.dumps(out, indent=1))
    print("gate:", json.dumps(out["_gate"]))
    print("scores:", json.dumps(out.get("_scores")))
    print("calibration:", json.dumps(out["_calibration"]), "| bank:", json.dumps(out["_bank"]))
    hdr = f"{'group':24s} {'n':>5s} {'ev':>5s} {'win':>6s} {'fill':>6s} {'q':>6s} {'net/$':>8s} {'t_ev':>6s} {'t_day':>6s} {'stress':>8s} {'pnl$':>7s} {'wo_best':>7s}"
    print(hdr)
    for k, v in out.items():
        if k.startswith("_") or not v.get("n"):
            continue
        g = lambda z: "-" if z is None else f"{z:.2f}"
        print(f"{k:24s} {v['n']:5d} {v['events']:5d} {v['win']:6.3f} {v['fill']:6.3f} {v['q']:6.3f} {v['net_per_usd']:+8.4f} "
              f"{g(v['t_event']):>6s} {g(v['t_day']):>6s} {v['net_stress_per_usd']:+8.4f} {v['pnl_usd']:7.0f} {v['pnl_wo_best_event_usd']:7.0f}")


def base_of(r: dict) -> dict:
    return {k: r[k] for k in ("ev", "city", "date", "unit", "region")}


if __name__ == "__main__":
    CACHE.mkdir(parents=True, exist_ok=True)
    {"list": phase_list, "fc": phase_fc, "fcm": phase_fc_multi, "prev": phase_prev, "hist": phase_hist,
     "sim": phase_sim}[sys.argv[1]]()
