"""Screen 27 (2026-11-29): screen 26's maker bids on Polymarket's daily stock "Up or Down" markets, cancelled at the
first minute the Binance perp turns against them. Rules: PROTOCOL.md (rules 1-5 are screen 26's, unchanged; rules 6-7
add the cancel). Never counts toward any bar.

Phases (each appends PROTOCOL.md's sha256 to protocol-hashes.jsonl first; each is resumable; perps and poly may run
side by side):
    --run screens 2026-11-29-stock-binaries-cancel/screen.py perps   # Binance 1m closes, every minute -> logs/
    --run screens 2026-11-29-stock-binaries-cancel/screen.py poly    # hourly midpoints + full tapes -> logs/
    --run screens 2026-11-29-stock-binaries-cancel/screen.py count   # progress only (no prices, no outcomes)
    --run screens 2026-11-29-stock-binaries-cancel/screen.py sim     # outcomes, replay, gates -> results.json
"""
from __future__ import annotations

import array
import bisect
import csv
import gzip
import hashlib
import io
import json
import math
import statistics
import sys
import time
import urllib.error
import urllib.request
import zipfile
from collections import defaultdict
from concurrent.futures import ThreadPoolExecutor
from datetime import date, datetime, timedelta, timezone

from lab import common as c

HERE = c.ROOT / "screens" / "2026-11-29-stock-binaries-cancel"
LIST = c.ROOT / "screens" / "2026-11-28-stock-binaries" / "work" / "list-probe2.json.gz"
LOGS = c.ROOT / "logs" / "screen-2026-11-29-stock-binaries-cancel"
SNAP = c.ROOT / "screens" / "2026-11-22-news-shorts" / "notes" / "binance_equity_perps_20261122.json"
BV = "https://data.binance.vision/data/futures/um"
CLOB = "https://clob.polymarket.com"
DATA = "https://data-api.polymarket.com/v2"
# Data API v2 /v2/trades: 300 requests per 10 s published (docs.polymarket.com); screens 29-39 ran 18/s.
c.set_rate("data-api.polymarket.com", 18.0)
c.RATE_PER_S["clob.polymarket.com"] = 40.0   # 1,000 req/10 s published for /prices-history -> 40% of it

OWN = "AAPL AMZN COIN EWY GOOGL HOOD META MSFT MU NFLX NVDA PLTR QQQ RKLB SPY TSLA TTWO".split()
PERP_OF = {**{t: t for t in OWN}, "SPX": "SPY", "NDX": "QQQ", "RUT": "IWM"}
PERPS = sorted(set(PERP_OF.values()))
ETFS, INDICES = {"EWY", "QQQ", "SPY"}, {"SPX", "NDX", "RUT"}
HOLIDAYS = {date(2026, 2, 16), date(2026, 4, 3), date(2026, 5, 25), date(2026, 6, 19), date(2026, 7, 3),
            date(2026, 9, 7), date(2026, 11, 26)}
DST_START = datetime(2026, 3, 8, 7, tzinfo=timezone.utc)
DST_END = datetime(2026, 11, 1, 6, tzinfo=timezone.utc)
MONTHS = ["2026-02", "2026-03", "2026-04", "2026-05", "2026-06", "2026-07", "2026-08", "2026-09", "2026-10"]
NOV_DAYS = [date(2026, 11, d) for d in range(1, 28)]
BASE = int(datetime(2026, 2, 1, tzinfo=timezone.utc).timestamp())     # minute grid of bar END times
NMIN = (int(datetime(2026, 11, 28, tzinfo=timezone.utc).timestamp()) - BASE) // 60 + 1
P = {"theta": 0.08, "cap": 50.0, "bank": 1000.0, "b_min": 0.01, "b_max": 0.98, "stress_beyond": 0.01,
     "stress_cost": 0.005, "w_closed": 0.25, "sigma_n": 20, "sigma_min": 15, "mid_max_age_s": 600, "bar_t": 2.57,
     "money": 0.05, "wo_best": 0.025, "min_filled": 150, "min_dates": 40, "max_incomplete": 0.02,
     "max_missing_minutes": 0.05, "cancel_latency_s": 1, "stress_latency_s": 60,
     "stage_dates": 28, "power_t": 2.84, "info_cancel_thetas": [0.04, 0.0], "info_thetas": [0.05, 0.12],
     "max_pages": 60}
H = 3600
EPS = 1e-9
NAN = float("nan")
STARTED = time.monotonic()


# ---------------------------------------------------------------- helpers

def log_hash(phase: str) -> None:
    sha = hashlib.sha256((HERE / "PROTOCOL.md").read_bytes()).hexdigest()
    c.append_jsonl(HERE / "protocol-hashes.jsonl", {"phase": phase, "at": c.iso(c.now()), "sha256": sha})
    print("protocol sha256", sha, flush=True)


def gz_write(path, obj) -> None:
    path.parent.mkdir(parents=True, exist_ok=True)
    tmp = path.with_suffix(".tmp")
    tmp.write_bytes(gzip.compress(json.dumps(obj, separators=(",", ":")).encode()))
    tmp.replace(path)


def gz_read(path):
    return json.loads(gzip.decompress(path.read_bytes()))


def zip_rows(url: str):
    try:
        b = c._send(urllib.request.Request(url, headers=c.HEADERS))
    except urllib.error.HTTPError as e:
        if e.code in (403, 404):
            return None
        raise
    z = zipfile.ZipFile(io.BytesIO(b))
    return [r for r in csv.reader(io.StringIO(z.read(z.namelist()[0]).decode())) if r and r[0][:1].isdigit()]


def et_off(utc_guess: datetime) -> int:
    return 4 if DST_START <= utc_guess < DST_END else 5


def et_to_utc(d: date, hour: int, minute: int = 0) -> datetime:
    naive = datetime(d.year, d.month, d.day, hour, minute, tzinfo=timezone.utc)
    return naive + timedelta(hours=et_off(naive + timedelta(hours=5)))


def utc_to_et_date(t: datetime) -> date:
    return (t - timedelta(hours=et_off(t))).date()


def et_hour(ts: int) -> int:
    t = datetime.fromtimestamp(ts, timezone.utc)
    return (t - timedelta(hours=et_off(t))).hour


def trading_day(d: date) -> bool:
    return d.weekday() < 5 and d not in HOLIDAYS


def prev_trading_day(d: date) -> date:
    d -= timedelta(days=1)
    while not trading_day(d):
        d -= timedelta(days=1)
    return d


def pt(s) -> datetime:
    return datetime.fromisoformat(s.replace("Z", "+00:00").replace(" ", "T"))


def decision_times(cday: date, dday: date) -> list[tuple[int, int]]:
    """Rule 2: every full hour from 17:00 ET on C to 09:00 ET on D; each with its bid's end (next hour, or 09:30 ET)."""
    t, last = et_to_utc(cday, 16) + timedelta(hours=1), et_to_utc(dday, 9)
    open_ts = int(et_to_utc(dday, 9, 30).timestamp())
    out = []
    while t <= last:
        ts = int(t.timestamp())
        out.append((ts, min(ts + H, open_ts)))
        t += timedelta(hours=1)
    return out


def markets() -> list[dict]:
    out = []
    for r in gz_read(LIST):
        if r["ticker"] not in PERP_OF or not r.get("end") or (r.get("outcomes") or []) != ["Up", "Down"]:
            continue
        dday = utc_to_et_date(pt(r["end"]))
        if not trading_day(dday):
            continue
        out.append({**r, "D": dday.isoformat(), "C": prev_trading_day(dday).isoformat(),
                    "end_ts": int(pt(r["end"]).timestamp())})
    return out


# ---------------------------------------------------------------- phase: perps (every minute)

def fetch_perp(tk: str, onboard: str) -> str:
    out = LOGS / "perps" / f"{tk}.bin.gz"
    if out.exists():
        return "cached"
    sym, ob = f"{tk}USDT", date.fromisoformat(onboard)
    arr = array.array("d", [NAN]) * NMIN
    missing, n = [], 0

    def take(rows):
        nonlocal n
        for x in rows:
            i = ((int(x[0]) + 60_000) // 1000 - BASE) // 60      # index of the bar's END minute
            if 0 <= i < NMIN:
                arr[i] = float(x[4])
                n += 1
    for mo in MONTHS:
        y, m = map(int, mo.split("-"))
        if date(y, m, 1) + timedelta(days=31) < ob:
            continue
        r = zip_rows(f"{BV}/monthly/klines/{sym}/1m/{sym}-1m-{mo}.zip")
        if r is None:
            missing.append(mo)
            continue
        take(r)
    for d in NOV_DAYS:
        if d < ob:
            continue
        r = zip_rows(f"{BV}/daily/klines/{sym}/1m/{sym}-1m-{d.isoformat()}.zip")
        if r is None:
            missing.append(d.isoformat())
            continue
        take(r)
    out.parent.mkdir(parents=True, exist_ok=True)
    (LOGS / "perps" / f"{tk}.json").write_text(json.dumps({"bars": n, "missing": missing}))
    tmp = out.with_suffix(".tmp")
    tmp.write_bytes(gzip.compress(arr.tobytes()))
    tmp.replace(out)
    return f"{n} bars, missing {missing[:6]}{'...' if len(missing) > 6 else ''}"


def phase_perps() -> None:
    log_hash("perps")
    snap = {u["sym"]: u for u in json.loads(SNAP.read_text())}

    def one(tk):
        if time.monotonic() - STARTED > 16 * 60:
            return tk, "deferred"
        u = snap.get(f"{tk}USDT")
        if not u:
            return tk, "NO SYMBOL"
        try:
            return tk, fetch_perp(tk, u["onboard"]) + f" (onboard {u['onboard']})"
        except Exception as e:  # noqa: BLE001
            return tk, f"ERROR {e!r}"[:160]
    with ThreadPoolExecutor(6) as ex:
        for tk, msg in ex.map(one, PERPS):
            print(tk, msg, flush=True)


# ---------------------------------------------------------------- phase: poly (unchanged from screen 26)

def fetch_poly(m: dict) -> bool:
    out = LOGS / "poly" / f"{m['cid']}.json.gz"
    if out.exists():
        return True
    dts = decision_times(date.fromisoformat(m["C"]), date.fromisoformat(m["D"]))
    first, last_end = dts[0][0], dts[-1][1]
    h = c.get(f"{CLOB}/prices-history", market=m["tokens"][0], startTs=first - P["mid_max_age_s"],
              endTs=dts[-1][0] + 60, fidelity=1).get("history", [])
    pts = sorted((int(q["t"]), float(q["p"])) for q in h)
    mids, j = {}, 0
    for ts, _ in dts:
        while j < len(pts) and pts[j][0] <= ts:
            j += 1
        if j and ts - pts[j - 1][0] <= P["mid_max_age_s"]:
            mids[str(ts)] = pts[j - 1][1]
    rows, cur, complete, pages = [], None, False, 0
    for _ in range(P["max_pages"]):
        q = {"condition": m["cid"], "taker_only": "false", "limit": 1000}
        if cur:
            q["cursor"] = cur
        jj = c.get(f"{DATA}/trades", **q)
        pages += 1
        data = jj.get("data") or []
        for r in data:
            ts = int(r["timestamp"])
            if first < ts <= last_end:
                k = 0 if r.get("token_id") == m["tokens"][0] else 1 if r.get("token_id") == m["tokens"][1] else -1
                if k >= 0:
                    rows.append([k, "B" if r.get("side") == "BUY" else "S", float(r["price"]), float(r["size"]), ts])
        cur = (jj.get("pagination") or {}).get("next_cursor")
        if not cur or not data or min(int(r["timestamp"]) for r in data) <= first:
            complete = True
            break
    rows.sort(key=lambda x: x[4])
    gz_write(out, {"mids": mids, "rows": rows, "complete": complete, "pages": pages})
    return True


def phase_poly() -> None:
    log_hash("poly")
    ms = markets()
    todo = [m for m in ms if not (LOGS / "poly" / f"{m['cid']}.json.gz").exists()]
    print("markets in universe", len(ms), "to fetch", len(todo), flush=True)

    def one(m):
        if time.monotonic() - STARTED > 17 * 60:
            return None
        try:
            return fetch_poly(m)
        except Exception as e:  # noqa: BLE001  (not cached; a rerun fills it)
            c.append_jsonl(LOGS / "poly-errors.jsonl", {"cid": m["cid"], "err": repr(e)[:160]})
            return False
    with ThreadPoolExecutor(16) as ex:
        res = list(ex.map(one, todo))
    left = sum(1 for m in ms if not (LOGS / "poly" / f"{m['cid']}.json.gz").exists())
    print("errors", sum(1 for r in res if r is False), "left", left,
          "minutes", round((time.monotonic() - STARTED) / 60, 1), flush=True)


def phase_count() -> None:
    ms = markets()
    have = sum(1 for m in ms if (LOGS / "poly" / f"{m['cid']}.json.gz").exists())
    perps = sorted(p.name for p in (LOGS / "perps").glob("*.bin.gz")) if (LOGS / "perps").exists() else []
    print("universe", len(ms), "poly cached", have, "perps cached", len(perps), "of", len(PERPS))


# ---------------------------------------------------------------- phase: sim

def phi(x: float) -> float:
    return 0.5 * (1 + math.erf(x / math.sqrt(2)))


def outcome(cid: str):
    p = LOGS / "outcomes" / f"{cid}.json"
    if p.exists():
        return json.loads(p.read_text())
    try:
        j = c.get(f"{CLOB}/markets/{cid}")
    except Exception as e:  # noqa: BLE001  (not cached; a rerun fills it)
        return {"winner_token": None, "err": repr(e)[:120]}
    w = [str(t.get("token_id")) for t in (j.get("tokens") or []) if t.get("winner")]
    o = {"winner_token": w[0] if len(w) == 1 else None}
    p.parent.mkdir(parents=True, exist_ok=True)
    p.write_text(json.dumps(o))
    return o


def tstat(xs):
    if len(xs) < 2:
        return None
    sd = statistics.stdev(xs)
    return statistics.mean(xs) / sd * math.sqrt(len(xs)) if sd > 0 else None


def idx(ts: int) -> int:
    return (ts - BASE) // 60


def at_hour(arr, ts: int):
    """Screen 26's M_t: the close of the bar ending at t, else the latest bar ending within the 10 minutes before t."""
    i = idx(ts)
    for j in range(11):
        if 0 <= i - j < NMIN:
            v = arr[i - j]
            if v == v:
                return v
    return None


def build(ms, perps):
    """Per market: model probability and midpoint at each hourly decision (rules 1-2); tape rows. No outcomes."""
    rows = []
    for m in ms:
        arr = perps.get(PERP_OF[m["ticker"]])
        f = LOGS / "poly" / f"{m['cid']}.json.gz"
        if arr is None or not f.exists():
            continue
        poly = gz_read(f)
        cday, dday = date.fromisoformat(m["C"]), date.fromisoformat(m["D"])
        c_ts = int(et_to_utc(cday, 16).timestamp())
        mc = at_hour(arr, c_ts)
        closes, d = [], cday
        while len(closes) < P["sigma_n"] + 1 and d > date(2026, 1, 1):
            closes.append(at_hour(arr, int(et_to_utc(d, 16).timestamp())))
            d = prev_trading_day(d)
        rets = [math.log(a / b) for a, b in zip(closes[:-1], closes[1:]) if a and b]
        if mc is None or len(rets) < P["sigma_min"]:
            continue
        sig = statistics.stdev(rets)
        if sig <= 0:
            continue
        T = (int(et_to_utc(dday, 9, 30).timestamp()) - c_ts) / H
        decs = []
        for ts, end in decision_times(cday, dday):
            mt, mid = at_hour(arr, ts), poly["mids"].get(str(ts))
            if mt is None or mid is None:
                continue
            f_ = (1 - P["w_closed"]) + P["w_closed"] * (1 - (ts - c_ts) / H / T)
            decs.append((ts, end, phi(math.log(mt / mc) / (sig * math.sqrt(f_))), mid))
        if decs:
            tape = poly["rows"]
            rows.append({"m": m, "decs": decs, "tape": ([r[4] for r in tape], tape), "complete": poly["complete"],
                         "arr": arr, "sig": sig, "mc": mc, "c_ts": c_ts, "T": T})
    return rows


def bid_of(mid_side: float) -> float:
    return math.floor(mid_side * 100 + 1e-6) / 100


def cancel_at(x, ts: int, end: int, k: int, b: float, theta_c: float, lat: int, cnt: dict):
    """Rule 6: the first minute end e in (ts, end) whose perp bar gives P_k(e) - b < theta_c; cancelled at e + lat."""
    arr, sig, mc, c_ts, T = x["arr"], x["sig"], x["mc"], x["c_ts"], x["T"]
    e = ts + 60
    while e < end:
        cnt["checks"] += 1
        i = idx(e)
        v = arr[i] if 0 <= i < NMIN else NAN
        if v != v:
            cnt["missing"] += 1
        else:
            f_ = (1 - P["w_closed"]) + P["w_closed"] * (1 - (e - c_ts) / H / T)
            pu = phi(math.log(v / mc) / (sig * math.sqrt(f_)))
            if (pu if k == 0 else 1 - pu) - b < theta_c - EPS:
                return e + lat
        e += 60
    return None


def through(tape, ts: int, end: int, k: int, b: float, stress: bool, stop=None) -> float:
    """Rules 4 and 7: shares in rows strictly after ts, up to end and before the cancel, showing a seller below b."""
    times, rows = tape
    d = P["stress_beyond"] if stress else 0.0
    q = 0.0
    for i in range(bisect.bisect_right(times, ts), len(rows)):
        tok, sd, px, size, t = rows[i]
        if t > end or (stop is not None and t >= stop):
            break
        if tok == k and sd == "B" and (px <= b - d + EPS if stress else px < b - EPS):
            q += size
        elif tok == 1 - k and sd == "S" and (px >= 1 - b + d - EPS if stress else px > 1 - b + EPS):
            q += size
    return q


def coin_side(cid: str) -> int:
    return 0 if hashlib.sha256(cid.encode()).digest()[0] % 2 == 0 else 1


def replay(rows, theta, stress=False, mode="model", theta_c="theta", lat=None, cnt=None):
    """Rules 3-7 per market (before the bank). theta_c None = no cancel (screen 26's rule); "theta" = rule 6."""
    if theta_c == "theta":
        theta_c = theta
    if lat is None:
        lat = P["stress_latency_s"] if stress else P["cancel_latency_s"]
    cnt = cnt if cnt is not None else {}
    for kk in ("bids", "cancelled", "checks", "missing"):
        cnt.setdefault(kk, 0)
    fills, firsts = [], {}
    for x in rows:
        m, spent = x["m"], 0.0
        for ts, end, pu, mid in x["decs"]:
            if P["cap"] - spent < 0.01:
                break
            k = None
            if mode == "coin":
                k = coin_side(m["cid"])
                b = bid_of(mid if k == 0 else 1 - mid)
                if not (P["b_min"] - EPS <= b <= P["b_max"] + EPS):
                    continue
            else:
                for kk, p_side, mid_side in ((0, pu, mid), (1, 1 - pu, 1 - mid)):
                    bb = bid_of(mid_side)
                    if P["b_min"] - EPS <= bb <= P["b_max"] + EPS and p_side - bb >= theta - EPS:
                        k, b = kk, bb
                        break
                if k is None:
                    continue
            if m["cid"] not in firsts:
                firsts[m["cid"]] = (k, b)
            cnt["bids"] += 1
            stop = None
            if theta_c is not None and mode != "coin":
                stop = cancel_at(x, ts, end, k, b, theta_c, lat, cnt)
                cnt["cancelled"] += stop is not None
            q = through(x["tape"], ts, end, k, b, stress, stop)
            if q <= 0:
                continue
            price = b + (P["stress_cost"] if stress else 0.0)
            sh = min((P["cap"] - spent) / price, q)
            spent += sh * price
            fills.append({"cid": m["cid"], "tk": m["ticker"], "D": m["D"], "ts": ts, "end_ts": m["end_ts"], "side": k,
                          "b": b, "price": price, "shares": sh, "tok": m["tokens"][k], "hour_et": et_hour(ts),
                          "p": pu if k == 0 else 1 - pu, "cancelled": stop is not None})
    return fills, firsts


def bank(fills):
    out, open_ = [], []
    for f in sorted(fills, key=lambda f: (f["ts"], f["cid"])):
        open_ = [(e, v) for e, v in open_ if e > f["ts"]]
        free = P["bank"] - sum(v for _, v in open_)
        cost = f["shares"] * f["price"]
        k = max(0.0, min(1.0, free / cost)) if cost > 0 else 0.0
        if k <= 0:
            continue
        out.append({**f, "cost": cost * k, "shares": f["shares"] * k, "cut": k < 1})
        open_.append((f["end_ts"], cost * k))
    return out


def score(fills, outs):
    done = []
    for f in fills:
        o = outs.get(f["cid"])
        if o is None or o["winner_token"] is None:
            continue
        win = o["winner_token"] == str(f["tok"])
        done.append({**f, "win": win, "pnl": f["shares"] * (1.0 if win else 0.0) - f["cost"]})
    return done


def summary(done, months, ndays):
    if not done:
        return {"fills": 0, "filled_markets": 0}
    by_d, by_tk, by_m = defaultdict(float), defaultdict(float), defaultdict(float)
    for f in done:
        by_d[f["D"]] += f["pnl"]
        by_tk[f["tk"]] += f["pnl"]
        by_m[f["cid"]] += f["pnl"]
    tot, cost = sum(f["pnl"] for f in done), sum(f["cost"] for f in done)
    dv = list(by_d.values())
    bd, bt = max(by_d, key=by_d.get), max(by_tk, key=by_tk.get)
    sharpe = statistics.mean(dv) / statistics.stdev(dv) if len(dv) > 1 and statistics.stdev(dv) > 0 else None
    proj_units = P["stage_dates"] * len(by_d) / ndays
    return {"fills": len(done), "filled_markets": len(by_m), "dates": len(by_d),
            "cost_usd": cost, "pnl": tot, "per_usd": tot / cost, "t_by_date": tstat(dv),
            "t_by_market": tstat(list(by_m.values())),
            "monthly": tot / P["bank"] / months, "best_date": bd, "monthly_wo_best_date": (tot - by_d[bd]) / P["bank"] / months,
            "best_ticker": bt, "monthly_wo_best_ticker": (tot - by_tk[bt]) / P["bank"] / months,
            "mean_price": sum(f["cost"] for f in done) / sum(f["shares"] for f in done),
            "win_share_usd": sum(f["cost"] for f in done if f["win"]) / cost,
            "median_fill_usd": statistics.median(f["cost"] for f in done),
            "cut_by_bank": sum(1 for f in done if f["cut"]),
            "per_date_sharpe": sharpe, "projected_units_42d": proj_units,
            "projected_t_42d": sharpe * math.sqrt(proj_units) if sharpe is not None else None}


def phase_sim() -> None:
    log_hash("sim")
    ms = markets()
    perps = {}
    for tk in PERPS:
        f = LOGS / "perps" / f"{tk}.bin.gz"
        if f.exists():
            a = array.array("d")
            a.frombytes(gzip.decompress(f.read_bytes()))
            perps[tk] = a
    print("perps loaded", sorted(perps), flush=True)
    rows_all = build(ms, perps)
    incomplete = sum(not x["complete"] for x in rows_all)
    rows = [x for x in rows_all if x["complete"]]
    days = sorted({x["m"]["D"] for x in rows})
    months = ((date.fromisoformat(days[-1]) - date.fromisoformat(days[0])).days + 1) / 30.44
    print("universe", len(ms), "eligible", len(rows_all), "incomplete tapes", incomplete, "days", len(days),
          days[0], days[-1], "months", round(months, 2), flush=True)
    with ThreadPoolExecutor(16) as ex:
        outs = dict(zip([x["m"]["cid"] for x in rows], ex.map(lambda x: outcome(x["m"]["cid"]), rows)))
    unres = sum(1 for o in outs.values() if o["winner_token"] is None)

    cnt = {}
    fills, firsts = replay(rows, P["theta"], cnt=cnt)
    done = score(bank(fills), outs)
    main = summary(done, months, len(days))
    done_s = score(bank(replay(rows, P["theta"], stress=True)[0]), outs)
    main["pnl_stress"] = sum(f["pnl"] for f in done_s)
    main["per_usd_stress"] = main["pnl_stress"] / sum(f["cost"] for f in done_s) if done_s else None
    main["monthly_stress"] = main["pnl_stress"] / P["bank"] / months
    nc_fills, nc_firsts = replay(rows, P["theta"], theta_c=None)
    nc_done = score(bank(nc_fills), outs)
    nocancel = summary(nc_done, months, len(days))
    missing_share = cnt["missing"] / max(1, cnt["checks"])
    gates = {
        "void": main.get("filled_markets", 0) < P["min_filled"] or main.get("dates", 0) < P["min_dates"]
                or incomplete > P["max_incomplete"] * len(rows_all) or missing_share > P["max_missing_minutes"],
        "luck": (main.get("t_by_date") or -9) >= P["bar_t"],
        "stress": main.get("pnl_stress", -1) > 0,
        "money": main.get("monthly", -1) >= P["money"],
        "not_one_bet": min(main.get("monthly_wo_best_date", -1), main.get("monthly_wo_best_ticker", -1)) >= P["wo_best"],
        "beats_control": main.get("per_usd", -9) > (nocancel.get("per_usd") if nocancel.get("fills") else -9)}
    verdict = "VOID" if gates["void"] else "PASS" if all(v for k, v in gates.items() if k != "void") else "FAIL"
    registration_power = (main.get("projected_t_42d") or -9) >= P["power_t"]

    # ---- information only
    info = {"bids": cnt["bids"], "bids_cancelled": cnt["cancelled"], "cancel_rate": cnt["cancelled"] / max(1, cnt["bids"]),
            "minute_checks": cnt["checks"], "minute_checks_missing": cnt["missing"], "missing_share": missing_share,
            "quoted_markets": len(firsts), "fill_rate": main.get("filled_markets", 0) / max(1, len(firsts)),
            "fills_per_trading_day": main.get("fills", 0) / len(days),
            "filled_markets_per_trading_day": main.get("filled_markets", 0) / len(days),
            "control_no_cancel": nocancel,
            "coin_flip_maker": summary(score(bank(replay(rows, P["theta"], mode="coin")[0]), outs), months, len(days))}
    filled = {f["cid"] for f in done}
    toks = {x["m"]["cid"]: x["m"]["tokens"] for x in rows}
    adv = {"filled": [], "never": []}
    for cid, (k, b) in firsts.items():
        o = outs.get(cid)
        if not o or o["winner_token"] is None:
            continue
        win = o["winner_token"] == str(toks[cid][k])
        adv["filled" if cid in filled else "never"].append((1.0 / b if win else 0.0) - 1.0)
    info["first_quote_return"] = {g: {"n": len(v), "per_usd": statistics.mean(v) if v else None,
                                      "t": tstat(v)} for g, v in adv.items()}

    def split(key, src=done):
        g = defaultdict(list)
        for f in src:
            g[key(f)].append(f)
        out = {}
        for kk, v in sorted(g.items()):
            cost = sum(f["cost"] for f in v)
            by_d = defaultdict(float)
            for f in v:
                by_d[f["D"]] += f["pnl"]
            out[str(kk)] = {"fills": len(v), "cost": round(cost, 2), "pnl": round(sum(f["pnl"] for f in v), 2),
                            "per_usd": round(sum(f["pnl"] for f in v) / cost, 4) if cost else None,
                            "t_by_date": tstat(list(by_d.values()))}
        return out
    info["by_hour_et"] = split(lambda f: f["hour_et"])
    info["by_hour_et_no_cancel"] = split(lambda f: f["hour_et"], nc_done)
    info["by_month"] = split(lambda f: f["D"][:7])
    info["by_kind"] = split(lambda f: "index" if f["tk"] in INDICES else "etf" if f["tk"] in ETFS else "stock")
    info["by_cancelled_bid"] = split(lambda f: "bid later cancelled" if f["cancelled"] else "bid not cancelled")
    info["by_ticker"] = split(lambda f: f["tk"])
    info["cancel_thetas"] = {str(tc): summary(score(bank(replay(rows, P["theta"], theta_c=tc)[0]), outs), months,
                                              len(days)) for tc in P["info_cancel_thetas"]}
    info["latency_60s_primary_prices"] = summary(score(bank(replay(rows, P["theta"], lat=P["stress_latency_s"])[0]),
                                                       outs), months, len(days))
    info["thetas_with_cancel"] = {str(th): summary(score(bank(replay(rows, th)[0]), outs), months, len(days))
                                  for th in P["info_thetas"]}
    res = {"verdict": verdict, "gates": gates, "registration_power": registration_power, "main": main, "info": info,
           "params": P, "counts": {"universe_markets": len(ms), "eligible_markets": len(rows_all),
                                   "incomplete_tapes": incomplete, "unresolved": unres, "days": len(days),
                                   "first_day": days[0], "last_day": days[-1], "months": months}}
    c.write_json(HERE / "results.json", res)
    gz_write(HERE / "units.json.gz", [[f["cid"][:12], f["tk"], f["D"], f["ts"], f["side"], f["b"],
                                       round(f["shares"], 3), int(f["win"]), round(f["pnl"], 3), int(f["cancelled"])]
                                      for f in done])
    print(json.dumps({"verdict": verdict, "gates": gates, "registration_power": registration_power, "main": main,
                      "counts": res["counts"]}, indent=1, default=str))
    print(json.dumps({k: v for k, v in info.items() if k != "by_ticker"}, indent=1, default=str)[:12000])
    print("by_ticker", json.dumps(info["by_ticker"], default=str))


if __name__ == "__main__":
    {"perps": phase_perps, "poly": phase_poly, "sim": phase_sim, "count": phase_count}[sys.argv[1]]()
