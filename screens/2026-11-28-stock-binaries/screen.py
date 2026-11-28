"""Screen 25 (2026-11-28): Polymarket daily stock "Up or Down" markets vs 24/7 Binance stock perps. Rules: PROTOCOL.md.

Phases (each appends PROTOCOL.md's sha256 to protocol-hashes.jsonl first; each is resumable):
    --run screens 2026-11-28-stock-binaries/screen.py perps   # Binance 1m closes at full hours -> logs/
    --run screens 2026-11-28-stock-binaries/screen.py poly    # midpoints at decision times + taker buys -> logs/
    --run screens 2026-11-28-stock-binaries/screen.py sim     # outcomes, P&L, statistics, gates -> results.json
"""
from __future__ import annotations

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

HERE = c.ROOT / "screens" / "2026-11-28-stock-binaries"
LOGS = c.ROOT / "logs" / "screen-2026-11-28-stock-binaries"
SNAP = c.ROOT / "screens" / "2026-11-22-news-shorts" / "notes" / "binance_equity_perps_20261122.json"
BV = "https://data.binance.vision/data/futures/um"
CLOB = "https://clob.polymarket.com"
DATA = "https://data-api.polymarket.com/v2"
# Data API v2 /v2/trades: 300 requests per 10 s published (docs.polymarket.com); screens 29-39 ran 18/s.
c.set_rate("data-api.polymarket.com", 18.0)
c.RATE_PER_S["clob.polymarket.com"] = 40.0   # 1,000 req/10 s published for /prices-history -> 40% of it

UNIVERSE = "AAPL AMZN COIN EWY GOOGL HOOD META MSFT MU NFLX NVDA PLTR QQQ RKLB SPY TSLA TTWO".split()
ETFS = {"EWY", "QQQ", "SPY"}
HOLIDAYS = {date(2026, 4, 3), date(2026, 5, 25), date(2026, 6, 19), date(2026, 7, 3), date(2026, 9, 7),
            date(2026, 11, 26), date(2026, 2, 16)}
DST_START = datetime(2026, 3, 8, 7, tzinfo=timezone.utc)
DST_END = datetime(2026, 11, 1, 6, tzinfo=timezone.utc)
MONTHS = ["2026-02", "2026-03", "2026-04", "2026-05", "2026-06", "2026-07", "2026-08", "2026-09", "2026-10"]
NOV_DAYS = [date(2026, 11, d) for d in range(1, 28)]
DEC_HOURS = (17, 21, 1, 5, 9)
P = {"theta": 0.08, "stake": 25.0, "fee_rate": 0.05, "ask_floor": 0.005, "stress_add": 0.01, "w_closed": 0.25,
     "sigma_n": 20, "sigma_min": 15, "tape_window_s": 3600, "mid_max_age_s": 600, "bank": 1000.0, "bar_t": 2.54,
     "money": 0.05, "wo_best": 0.025, "min_positions": 100, "min_dates": 40, "info_thetas": [0.05, 0.12, 0.20]}
H = 3600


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


def trading_day(d: date) -> bool:
    return d.weekday() < 5 and d not in HOLIDAYS


def prev_trading_day(d: date) -> date:
    d -= timedelta(days=1)
    while not trading_day(d):
        d -= timedelta(days=1)
    return d


def pt(s) -> datetime:
    s = s.replace("Z", "+00:00").replace(" ", "T")
    return datetime.fromisoformat(s)


def decision_times(cday: date, dday: date) -> list[datetime]:
    """17, 21, 01, 05, 09 ET from C + 1 h through 09:00 ET on D."""
    out, d = [], cday
    c_t, last = et_to_utc(cday, 16), et_to_utc(dday, 9)
    while d <= dday:
        for hr in DEC_HOURS:
            t = et_to_utc(d, hr)
            if c_t + timedelta(hours=1) <= t <= last:
                out.append(t)
        d += timedelta(days=1)
    return sorted(set(out))


def markets() -> list[dict]:
    rows = json.loads(gzip.decompress((HERE / "work" / "list-probe2.json.gz").read_bytes()))
    out = []
    for r in rows:
        if r["ticker"] not in UNIVERSE or not r.get("end") or (r.get("outcomes") or []) != ["Up", "Down"]:
            continue
        end = pt(r["end"])
        dday = utc_to_et_date(end)
        if not trading_day(dday):
            continue
        cday = prev_trading_day(dday)
        out.append({**r, "D": dday.isoformat(), "C": cday.isoformat()})
    return out


# ---------------------------------------------------------------- phase: perps

def fetch_perp(tk: str, onboard: str) -> str:
    out = LOGS / "perps" / f"{tk}.json.gz"
    if out.exists():
        return "cached"
    sym, ob = f"{tk}USDT", date.fromisoformat(onboard)
    best: dict[int, tuple[int, float]] = {}
    missing = []

    def take(rows):
        for x in rows:
            t_end = int(x[0]) + 60_000
            hr = -(-t_end // (H * 1000)) * H * 1000          # the full hour at or after the bar's end
            if hr - t_end <= 600_000 and (hr not in best or best[hr][0] < t_end):
                best[hr] = (t_end, float(x[4]))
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
    ts = sorted(best)
    gz_write(out, {"t": [t // 1000 for t in ts], "c": [best[t][1] for t in ts], "missing": missing})
    return f"{len(ts)} hours, missing {missing[:6]}{'...' if len(missing) > 6 else ''}"


def phase_perps() -> None:
    log_hash("perps")
    snap = {u["sym"]: u for u in json.loads(SNAP.read_text())}
    t0 = time.monotonic()

    def one(tk):
        if time.monotonic() - t0 > 16 * 60:
            return tk, "deferred"
        u = snap.get(f"{tk}USDT")
        if not u:
            return tk, "NO SYMBOL"
        try:
            return tk, fetch_perp(tk, u["onboard"]) + f" (onboard {u['onboard']})"
        except Exception as e:  # noqa: BLE001
            return tk, f"ERROR {e!r}"[:160]
    with ThreadPoolExecutor(6) as ex:
        for tk, msg in ex.map(one, UNIVERSE):
            print(tk, msg, flush=True)


# ---------------------------------------------------------------- phase: poly

def fetch_poly(m: dict) -> bool:
    out = LOGS / "poly" / f"{m['cid']}.json"
    if out.exists():
        return True
    cday, dday = date.fromisoformat(m["C"]), date.fromisoformat(m["D"])
    dts = decision_times(cday, dday)
    if not dts:
        out.parent.mkdir(parents=True, exist_ok=True)
        out.write_text(json.dumps({"mids": {}, "buys": [], "complete": True}))
        return True
    lo = int(dts[0].timestamp()) - P["tape_window_s"] - 600
    hi = int(dts[-1].timestamp())
    up = m["tokens"][0]
    h = c.get(f"{CLOB}/prices-history", market=up, startTs=lo, endTs=hi + 60, fidelity=1).get("history", [])
    pts = sorted((int(q["t"]), float(q["p"])) for q in h)
    mids = {}
    j = 0
    for t in dts:
        ts = int(t.timestamp())
        while j < len(pts) and pts[j][0] <= ts:
            j += 1
        if j and ts - pts[j - 1][0] <= P["mid_max_age_s"]:
            mids[str(ts)] = pts[j - 1][1]
    buys, cur, complete = [], None, False
    for _ in range(60):
        q = {"condition": m["cid"], "taker_only": "true", "limit": 1000}
        if cur:
            q["cursor"] = cur
        jj = c.get(f"{DATA}/trades", **q)
        data = jj.get("data") or []
        for r in data:
            ts = int(r["timestamp"])
            if lo <= ts <= hi and r.get("side") == "BUY":
                k = 0 if r.get("token_id") == m["tokens"][0] else 1 if r.get("token_id") == m["tokens"][1] else -1
                if k >= 0:
                    buys.append([k, float(r["price"]), float(r["size"]), ts])
        cur = (jj.get("pagination") or {}).get("next_cursor")
        if not cur or not data or min(int(r["timestamp"]) for r in data) < lo:
            complete = True
            break
    out.parent.mkdir(parents=True, exist_ok=True)
    tmp = out.with_suffix(".tmp")
    tmp.write_text(json.dumps({"mids": mids, "buys": buys, "complete": complete}))
    tmp.replace(out)
    return True


def phase_poly() -> None:
    log_hash("poly")
    ms = markets()
    todo = [m for m in ms if not (LOGS / "poly" / f"{m['cid']}.json").exists()]
    print("markets in universe", len(ms), "to fetch", len(todo), flush=True)
    t0, errs = time.monotonic(), 0

    def one(m):
        if time.monotonic() - t0 > 17 * 60:
            return None
        try:
            return fetch_poly(m)
        except Exception as e:  # noqa: BLE001
            c.append_jsonl(LOGS / "poly-errors.jsonl", {"cid": m["cid"], "err": repr(e)[:160]})
            return False
    with ThreadPoolExecutor(16) as ex:
        res = list(ex.map(one, todo))
    errs = sum(1 for r in res if r is False)
    left = sum(1 for m in ms if not (LOGS / "poly" / f"{m['cid']}.json").exists())
    print("errors", errs, "left", left, "minutes", round((time.monotonic() - t0) / 60, 1))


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
    toks = j.get("tokens") or []
    w = [str(t.get("token_id")) for t in toks if t.get("winner")]
    o = {"winner_token": w[0] if len(w) == 1 else None, "outcomes": [t.get("outcome") for t in toks]}
    p.parent.mkdir(parents=True, exist_ok=True)
    p.write_text(json.dumps(o))
    return o


def tstat(xs):
    if len(xs) < 2:
        return None
    sd = statistics.stdev(xs)
    return statistics.mean(xs) / sd * math.sqrt(len(xs)) if sd > 0 else None


def build(ms, perps):
    """Per market: sigma, and per decision time the model probability, mids and evidenced asks (no outcomes)."""
    rows = []
    for m in ms:
        pp = perps.get(m["ticker"])
        f = LOGS / "poly" / f"{m['cid']}.json"
        if pp is None or not f.exists():
            continue
        poly = json.loads(f.read_text())
        cday, dday = date.fromisoformat(m["C"]), date.fromisoformat(m["D"])
        c_ts = int(et_to_utc(cday, 16).timestamp())
        mc = pp.get(c_ts)
        closes, d = [], cday
        while len(closes) < P["sigma_n"] + 1 and d > date(2026, 1, 1):
            closes.append(pp.get(int(et_to_utc(d, 16).timestamp())))
            d = prev_trading_day(d)
        rets = [math.log(a / b) for a, b in zip(closes[:-1], closes[1:]) if a and b]
        if mc is None or len(rets) < P["sigma_min"]:
            continue
        sig = statistics.stdev(rets)
        if sig <= 0:
            continue
        open_ts = int(et_to_utc(dday, 9, 30).timestamp())
        T = (open_ts - c_ts) / H
        decs = []
        for t in decision_times(cday, dday):
            ts = int(t.timestamp())
            mt, mid = pp.get(ts), poly["mids"].get(str(ts))
            if mt is None or mid is None:
                continue
            h = (ts - c_ts) / H
            f_ = (1 - P["w_closed"]) + P["w_closed"] * (1 - h / T)
            pu = phi(math.log(mt / mc) / (sig * math.sqrt(f_)))
            asks = []
            for k, (p_side, mid_side) in enumerate(((pu, mid), (1 - pu, 1 - mid))):
                ev = [b for b in poly["buys"] if b[0] == k and ts - P["tape_window_s"] <= b[3] < ts]
                if ev:
                    last = max(ev, key=lambda b: b[3])
                    asks.append((max(last[1], mid_side + P["ask_floor"]), last[1] * last[2]))
                else:
                    asks.append(None)
            decs.append({"ts": ts, "pu": pu, "mid": mid, "asks": asks, "r": math.log(mt / mc), "h": h})
        if decs:
            rows.append({"m": m, "sig": sig, "decs": decs, "complete": poly["complete"]})
    return rows


def entries(rows, theta, ask_mode="evidenced"):
    pos = []
    for x in rows:
        for dc in x["decs"]:
            best = None
            for k in (0, 1):
                p_side = dc["pu"] if k == 0 else 1 - dc["pu"]
                mid_side = dc["mid"] if k == 0 else 1 - dc["mid"]
                if ask_mode == "evidenced":
                    a = dc["asks"][k]
                    if a is None:
                        continue
                    ask, usd = a
                else:
                    ask, usd = mid_side + 0.01, None
                if ask >= 1 or ask <= 0:
                    continue
                e = p_side - ask
                if e >= theta and (best is None or e > best[1]):
                    best = (k, e, ask, p_side, usd)
            if best:
                pos.append({"cid": x["m"]["cid"], "tokens": x["m"]["tokens"], "tk": x["m"]["ticker"],
                            "D": x["m"]["D"], "ts": dc["ts"],
                            "side": best[0], "e": best[1], "ask": best[2], "p": best[3], "ev_usd": best[4],
                            "hour_et": (datetime.fromtimestamp(dc["ts"], timezone.utc)
                                        - timedelta(hours=et_off(datetime.fromtimestamp(dc["ts"], timezone.utc)))).hour})
                break
    return pos


def pnl(ask, win, add=0.0):
    a = min(ask + add, 0.999)
    sh = P["stake"] / a
    fee = sh * P["fee_rate"] * a * (1 - a)
    return (sh if win else 0.0) - P["stake"] - fee


def score(pos, outs):
    done = []
    for p in pos:
        o = outs.get(p["cid"])
        if o is None or o["winner_token"] is None:
            continue
        win = o["winner_token"] == str(p["tokens"][p["side"]])
        done.append({**p, "win": win, "pnl": pnl(p["ask"], win), "pnl_s": pnl(p["ask"], win, P["stress_add"])})
    return done


def summary(done, months):
    if not done:
        return {"positions": 0}
    by_d, by_tk = defaultdict(float), defaultdict(float)
    for p in done:
        by_d[p["D"]] += p["pnl"]
        by_tk[p["tk"]] += p["pnl"]
    tot = sum(p["pnl"] for p in done)
    tot_s = sum(p["pnl_s"] for p in done)
    staked = P["stake"] * len(done)
    bd = max(by_d, key=by_d.get)
    bt = max(by_tk, key=by_tk.get)
    return {"positions": len(done), "dates": len(by_d), "wins": sum(p["win"] for p in done),
            "mean_entry": statistics.mean(p["ask"] for p in done), "mean_p": statistics.mean(p["p"] for p in done),
            "pnl": tot, "pnl_stress": tot_s, "per_usd": tot / staked, "per_usd_stress": tot_s / staked,
            "t_by_date": tstat(list(by_d.values())), "t_by_position": tstat([p["pnl"] for p in done]),
            "t_stress_by_date": tstat([sum(q["pnl_s"] for q in done if q["D"] == d) for d in by_d]),
            "monthly": tot / P["bank"] / months, "monthly_stress": tot_s / P["bank"] / months,
            "best_date": bd, "monthly_wo_best_date": (tot - by_d[bd]) / P["bank"] / months,
            "best_ticker": bt, "monthly_wo_best_ticker": (tot - by_tk[bt]) / P["bank"] / months}


def phase_sim() -> None:
    log_hash("sim")
    ms = markets()
    perps = {}
    for tk in UNIVERSE:
        f = LOGS / "perps" / f"{tk}.json.gz"
        if f.exists():
            s = gz_read(f)
            perps[tk] = dict(zip(s["t"], s["c"]))
    rows = build(ms, perps)
    elig_days = sorted({x["m"]["D"] for x in rows})
    months = ((date.fromisoformat(elig_days[-1]) - date.fromisoformat(elig_days[0])).days + 1) / 30.44
    print("universe markets", len(ms), "eligible", len(rows), "incomplete tapes", sum(not x["complete"] for x in rows),
          "days", len(elig_days), elig_days[0], elig_days[-1], "months", round(months, 2), flush=True)
    with ThreadPoolExecutor(16) as ex:
        outs = dict(zip([x["m"]["cid"] for x in rows], ex.map(lambda x: outcome(x["m"]["cid"]), rows)))
    unres = sum(1 for o in outs.values() if o["winner_token"] is None)
    pos = entries(rows, P["theta"])
    done = score(pos, outs)
    main = summary(done, months)
    gates = {
        "void": main.get("positions", 0) < P["min_positions"] or main.get("dates", 0) < P["min_dates"],
        "luck": (main.get("t_by_date") or -9) >= P["bar_t"],
        "stress": main.get("pnl_stress", -1) > 0,
        "money": main.get("monthly", -1) >= P["money"],
        "not_one_bet": min(main.get("monthly_wo_best_date", -1), main.get("monthly_wo_best_ticker", -1)) >= P["wo_best"]}
    verdict = "VOID" if gates["void"] else "PASS" if all(gates[k] for k in ("luck", "stress", "money", "not_one_bet")) \
        else "FAIL"
    # information only
    br_m, br_k, ll_m, ll_k, by_date = [], [], [], [], defaultdict(list)
    for x in rows:
        o = outs.get(x["m"]["cid"])
        if not o or o["winner_token"] is None:
            continue
        y = 1.0 if o["winner_token"] == str(x["m"]["tokens"][0]) else 0.0
        for dc in x["decs"]:
            pm, pk = min(max(dc["pu"], 1e-3), 1 - 1e-3), min(max(dc["mid"], 1e-3), 1 - 1e-3)
            br_m.append((pm - y) ** 2)
            br_k.append((pk - y) ** 2)
            ll_m.append(math.log(pm if y else 1 - pm))
            ll_k.append(math.log(pk if y else 1 - pk))
            by_date[x["m"]["D"]].append((pk - y) ** 2 - (pm - y) ** 2)
    info = {"brier_model": statistics.mean(br_m), "brier_mid": statistics.mean(br_k),
            "log_model": statistics.mean(ll_m), "log_mid": statistics.mean(ll_k), "decisions_scored": len(br_m),
            "t_brier_gain_by_date": tstat([statistics.mean(v) for v in by_date.values()])}
    info["thetas"] = {str(th): summary(score(entries(rows, th), outs), months) for th in P["info_thetas"]}
    info["mid_plus_1c_no_evidence"] = summary(score(entries(rows, P["theta"], "mid"), outs), months)

    def split(key):
        g = defaultdict(list)
        for p in done:
            g[key(p)].append(p)
        return {k: {"n": len(v), "pnl": round(sum(p["pnl"] for p in v), 2),
                    "per_usd": round(sum(p["pnl"] for p in v) / (P["stake"] * len(v)), 4)} for k, v in sorted(g.items())}
    info["by_hour_et"] = split(lambda p: p["hour_et"])
    info["by_ticker"] = split(lambda p: p["tk"])
    info["by_month"] = split(lambda p: p["D"][:7])
    info["by_kind"] = split(lambda p: "etf" if p["tk"] in ETFS else "stock")
    info["evidence_usd_median"] = statistics.median([p["ev_usd"] for p in done]) if done else None
    res = {"verdict": verdict, "gates": gates, "main": main, "info": info, "params": P,
           "counts": {"universe_markets": len(ms), "eligible_markets": len(rows), "unresolved": unres,
                      "incomplete_tapes": sum(not x["complete"] for x in rows), "days": len(elig_days),
                      "first_day": elig_days[0], "last_day": elig_days[-1], "months": months}}
    c.write_json(HERE / "results.json", res)
    gz_write(HERE / "units.json.gz", [[p["cid"][:12], p["tk"], p["D"], p["ts"], p["side"], round(p["ask"], 4),
                                        round(p["p"], 4), int(p["win"]), round(p["pnl"], 3), round(p["pnl_s"], 3)]
                                       for p in done])
    print(json.dumps({"verdict": verdict, "gates": gates, "main": main}, indent=1, default=str))
    print(json.dumps({k: v for k, v in info.items() if k not in ("by_ticker",)}, indent=1, default=str)[:6000])
    print("by_ticker", json.dumps(info["by_ticker"]))


if __name__ == "__main__":
    {"perps": phase_perps, "poly": phase_poly, "sim": phase_sim}[sys.argv[1]]()
