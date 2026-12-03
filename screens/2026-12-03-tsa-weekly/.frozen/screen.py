"""Screen 30 (2026-12-03): partly published outcomes, Kalshi's weekly TSA series (KXTSAW). Rules: PROTOCOL.md
(numbered rules 1-12); numbers: params.json.

    --run screens 2026-12-03-tsa-weekly/screen.py data   # listing, TSA daily numbers, hourly candles; exit 3 until done
    --run screens 2026-12-03-tsa-weekly/screen.py sim    # predictions, signals, fills, P&L -> results.json

Downloads go to work/ (compressed, written atomically, one file per event), so a cut run resumes where it stopped.
`data` prints counts only; only `sim` scores positions."""
from __future__ import annotations

import bisect
import gzip
import json
import math
import re
import statistics as st
import sys
import time
import urllib.error
import urllib.parse
from collections import Counter, defaultdict
from concurrent.futures import ThreadPoolExecutor
from datetime import date, datetime, timedelta, timezone
from zoneinfo import ZoneInfo

from lab import common as c

HERE = c.ROOT / "screens" / "2026-12-03-tsa-weekly"
WORK = HERE / "work"
K = "https://api.elections.kalshi.com/trade-api/v2"
HOST = "api.elections.kalshi.com"
ET = ZoneInfo("America/New_York")
P = json.loads((HERE / "params.json").read_text())
SER = P["series"]
LAG = timedelta(days=int(P["lag_days"]))
C = int(P["contracts"])
BANK = float(P["bank_usd"])
HOL = {date.fromisoformat(d) for d in P["holidays"]}
WEEK_RE = re.compile(r"week ending ([A-Z][a-z]+ \d{1,2}, \d{4})")
ABOVE_RE = re.compile(r"above ([\d,]+(?:\.\d+)?)( million)?")
T_LIMIT_S = 17.5 * 60                                     # tick.py stops a --run at 20 minutes


# ---------- helpers ----------

def wgz(path, obj) -> None:
    path.parent.mkdir(parents=True, exist_ok=True)
    tmp = path.with_suffix(path.suffix + ".tmp")
    tmp.write_bytes(gzip.compress(json.dumps(obj, separators=(",", ":")).encode()))
    tmp.replace(path)


def rgz(path):
    return json.loads(gzip.decompress(path.read_bytes()))


def rate() -> None:
    # Kalshi basic tier: 20 reads a second published (docs.kalshi.com, rate limits); listings and candle routes drew
    # HTTP 429 above about 4 a second (LEARNINGS, 2026-11-30), so params.json rate_per_s.
    c.set_rate(HOST, float(P["rate_per_s"]))
    c.set_rate("www.tsa.gov", 1.0)   # tsa.gov publishes no limit; nine pages


def get_retry(url: str, **q):
    for k in range(6):
        try:
            return c.get(url, **q)
        except Exception:  # noqa: BLE001 - retried in place; a final failure is reported, never cached
            if k == 5:
                raise
            time.sleep(5 * (k + 1))


def et_ts(d: date, hour: int) -> int:
    return int(datetime(d.year, d.month, d.day, hour, tzinfo=ET).timestamp())


def week_end(m: dict) -> date | None:
    """Rule 1: the Sunday that ends the market's week, from the rules text, else the close time's ET date."""
    w = WEEK_RE.search(m.get("rules") or "")
    if w:
        return datetime.strptime(w.group(1), "%B %d, %Y").date()
    if m.get("close"):
        return c.parse(m["close"]).astimezone(ET).date()
    return None


def strike(m: dict) -> float | None:
    """Rule 1: the market's threshold X (YES if the week's average is above X)."""
    if m.get("floor_strike") not in (None, ""):
        return float(m["floor_strike"])
    a = ABOVE_RE.search(m.get("rules") or "")
    if not a:
        return None
    v = float(a.group(1).replace(",", ""))
    return v * 1e6 if a.group(2) else v


def excluded(mon: date) -> bool:
    """Rule 2: a weekday federal holiday in the week or in its comparison week (364 days earlier)."""
    for base in (mon, mon - LAG):
        if any(base + timedelta(i) in HOL for i in range(5)):
            return True
    return False


def price(d: dict | None) -> float | None:
    """A candle side's close in dollars; historical candles carry `close` strings, live ones `close_dollars`."""
    if not d:
        return None
    s = d.get("close_dollars")
    if s in (None, ""):
        s = d.get("close")
    if s in (None, ""):
        return None
    s = str(s)
    return float(s) if "." in s else float(s) / 100.0


# ---------- data ----------

def listing() -> list[dict]:
    p = WORK / "markets.json.gz"
    if p.exists():
        return rgz(p)
    rows: dict[str, dict] = {}
    for route, extra in (("historical/markets", {}), ("markets", {"status": "settled"})):
        cur = None
        for _ in range(60):
            q = {"series_ticker": SER, "limit": 1000, **extra}
            if cur:
                q["cursor"] = cur
            j = get_retry(f"{K}/{route}", **q)
            for m in j.get("markets") or []:
                rows.setdefault(m["ticker"], {
                    "ticker": m["ticker"], "event": m.get("event_ticker"), "route": route,
                    "strike_type": m.get("strike_type"), "floor_strike": m.get("floor_strike"),
                    "rules": m.get("rules_primary") or "", "open": m.get("open_time"), "close": m.get("close_time"),
                    "result": m.get("result"), "status": m.get("status")})
            cur = j.get("cursor")
            if not cur or not j.get("markets"):
                break
    out = list(rows.values())
    wgz(p, out)
    return out


def tsa_table() -> dict[str, int]:
    p = WORK / "tsa.json.gz"
    if p.exists():
        return rgz(p)
    out = {}
    for y in ("2019", "2020", "2021", "2022", "2023", "2024", "2025", ""):
        url = "https://www.tsa.gov/travel/passenger-volumes" + (f"/{y}" if y else "")
        t = c.get_text(url)
        for tr in re.findall(r"(?is)<tr[^>]*>(.*?)</tr>", t):
            cells = [re.sub(r"<[^>]+>", "", x).strip() for x in re.findall(r"(?is)<td[^>]*>(.*?)</td>", tr)]
            if len(cells) < 2:
                continue
            m = re.fullmatch(r"(\d{1,2})/(\d{1,2})/(\d{4})", cells[0])
            n = re.sub(r"[,\s]", "", cells[1])
            if m and n.isdigit():
                mo, d, yy = map(int, m.groups())
                out[date(yy, mo, d).isoformat()] = int(n)
    wgz(p, out)
    return out


def universe(ms: list[dict]):
    """Rules 1-2: included weeks (Monday -> list of markets with strike and result), and counts for the record."""
    ev = defaultdict(list)
    for m in ms:
        ev[m["event"]].append(m)
    lo, hi = date.fromisoformat(P["weeks_end_from"]), date.fromisoformat(P["weeks_end_to"])
    weeks, cnt = {}, Counter()
    for e, v in ev.items():
        ends = {week_end(m) for m in v}
        if len(ends) != 1 or None in ends:
            cnt["event_week_unclear"] += 1
            continue
        end = ends.pop()
        if not (lo <= end <= hi):
            cnt["event_outside_window"] += 1
            continue
        if end.weekday() != 6:
            cnt["event_end_not_sunday"] += 1
            continue
        mon = end - timedelta(days=6)
        if any(m.get("result") not in ("yes", "no") for m in v):
            cnt["event_without_yes_no_result"] += 1
            continue
        if excluded(mon):
            cnt["event_holiday_excluded"] += 1
            continue
        good = []
        for m in v:
            x = strike(m)
            if x is None:
                cnt["market_without_strike"] += 1
                continue
            good.append({**m, "x": x})
        if mon in weeks:
            cnt["event_duplicate_week"] += 1
            weeks[mon] += good
        else:
            weeks[mon] = good
    cnt["weeks_included"] = len(weeks)
    cnt["markets_included"] = sum(len(v) for v in weeks.values())
    return weeks, cnt


def candles_event(mon: date, mk: list[dict]) -> str:
    p = WORK / "candles" / f"{mon.isoformat()}.json.gz"
    if p.exists():
        return "skip"
    fri_end = et_ts(mon + timedelta(days=4), 18)
    out = {}
    for m in mk:
        a = int(c.parse(m["open"]).timestamp()) - 3600
        b = min(int(c.parse(m["close"]).timestamp()), fri_end)
        tq = urllib.parse.quote(m["ticker"], safe="")   # some 2022 tickers hold spaces ("A2.15 MILLION…")
        hist = f"{K}/historical/markets/{tq}/candlesticks"
        live = f"{K}/series/{SER}/markets/{tq}/candlesticks"
        urls = [hist, live] if m["route"] == "historical/markets" else [live, hist]
        try:
            j = c.get(urls[0], start_ts=a, end_ts=b, period_interval=60)
        except urllib.error.HTTPError as e:
            if e.code != 404:
                j = get_retry(urls[0], start_ts=a, end_ts=b, period_interval=60)
            else:                                   # the market sits on the other route
                j = get_retry(urls[1], start_ts=a, end_ts=b, period_interval=60)
        except Exception:  # noqa: BLE001 - transient after the lab's own retries: retried in place
            j = get_retry(urls[0], start_ts=a, end_ts=b, period_interval=60)
        out[m["ticker"]] = [[int(cd["end_period_ts"]), price(cd.get("yes_bid")), price(cd.get("yes_ask"))]
                            for cd in (j.get("candlesticks") or []) if cd.get("end_period_ts")]
    wgz(p, out)
    return "done"


def cmd_data() -> int:
    rate()
    t0 = time.monotonic()
    ms = listing()
    tsa = tsa_table()
    weeks, cnt = universe(ms)
    print("markets listed", len(ms), "| tsa days", len(tsa), min(tsa), "..", max(tsa))
    print("universe", dict(cnt))
    todo = sorted(weeks)
    done = err = 0
    with ThreadPoolExecutor(max_workers=4) as ex:
        futs = {mon: ex.submit(candles_event, mon, weeks[mon]) for mon in todo}
        for mon in todo:
            if time.monotonic() - t0 > T_LIMIT_S:
                for f in futs.values():
                    f.cancel()
                break
            try:
                futs[mon].result()
                done += 1
            except Exception as e:  # noqa: BLE001 - reported; the file is not written, so a rerun fetches it
                err += 1
                print("candles error", mon, repr(e)[:120])
    have = len(list((WORK / "candles").glob("*.json.gz"))) if (WORK / "candles").exists() else 0
    print("weeks with candles", have, "of", len(todo), "| errors this run", err,
          "| minutes", round((time.monotonic() - t0) / 60, 1))
    return 0 if have == len(todo) else 3


# ---------- sim ----------

def fee(q: float) -> float:
    """Kalshi taker fee for one order of C contracts at price q, rounded up to the cent (rule 9)."""
    return math.ceil(float(P["taker_fee_rate"]) * C * q * (1 - q) * 100 - 1e-9) / 100


def predict(mon: date, k: int, tsa: dict) -> float | None:
    """Rule 4: the week's average from its first k published days and the rest scaled from 364 days earlier."""
    try:
        days = [mon + timedelta(i) for i in range(7)]
        ref = days[:k] if k >= 1 else [mon - timedelta(7 - i) for i in range(7)]
        g = sum(tsa[d.isoformat()] for d in ref) / sum(tsa[(d - LAG).isoformat()] for d in ref)
        known = sum(tsa[d.isoformat()] for d in days[:k])
        rest = sum(tsa[(d - LAG).isoformat()] for d in days[k:])
        return (known + g * rest) / 7
    except (KeyError, ZeroDivisionError):
        return None


def actual(mon: date, tsa: dict) -> float | None:
    try:
        return sum(tsa[(mon + timedelta(i)).isoformat()] for i in range(7)) / 7
    except KeyError:
        return None


def quote(series: list, t: int):
    """Rule 7: the standing quote at t, the last hourly candle ending at or before t: (end, bid, ask)."""
    i = bisect.bisect_right([s[0] for s in series], t) - 1
    return series[i] if i >= 0 else None


def valid(v) -> bool:
    return v is not None and 0.0 < v < 1.0


def run_rule(weeks, cands, tsa, hour: int, info: dict | None):
    """Rules 3-10 at one decision hour. Returns positions; fills `info` with the descriptive counts when given."""
    all_weeks = tsa_weeks(tsa)                                     # rule 5: any week with TSA numbers
    errs_cache: dict[tuple, list] = {}
    positions = []
    n_md = n_sig = 0
    brier = defaultdict(list)
    ages = []
    for mon in sorted(weeks):
        if mon not in cands:
            continue
        held, nweek = set(), 0
        for k in range(5):
            day = mon + timedelta(days=k)
            T = et_ts(day, hour)
            if k == 0 and excluded(mon - timedelta(days=7)):
                continue                                           # rule 3: Monday needs a clean previous week
            pred = predict(mon, k, tsa)
            if pred is None:
                continue
            key = (mon, k)
            if key not in errs_cache:
                past = []
                for w in reversed(all_weeks):
                    if w >= mon or excluded(w) or (k == 0 and excluded(w - timedelta(days=7))):
                        continue
                    pw, aw = predict(w, k, tsa), actual(w, tsa)
                    if pw and aw:
                        past.append(math.log(aw / pw))
                    if len(past) >= int(P["error_weeks"]):
                        break
                errs_cache[key] = past
            errs = errs_cache[key]
            if len(errs) < int(P["min_error_weeks"]):
                continue
            sigs = []
            for m in weeks[mon]:
                tk = m["ticker"]
                op, cl = c.parse(m["open"]).timestamp(), c.parse(m["close"]).timestamp()
                if tk in held or not (op <= T and T + int(P["fill_delay_s"]) < cl):
                    continue
                qd = quote(cands[mon].get(tk) or [], T)
                if not qd:
                    continue
                _, b, a = qd
                if not (valid(b) or valid(a)):
                    continue
                cnt = sum(1 for e in errs if math.log(pred) + e > math.log(m["x"]))
                p = (cnt + 1) / (len(errs) + 2)                     # rule 6
                n_md += 1
                ages.append((T - qd[0]) / 3600)
                if valid(b) and valid(a) and info is not None:
                    o = 1.0 if m["result"] == "yes" else 0.0
                    brier[mon].append((p - o) ** 2 - ((a + b) / 2 - o) ** 2)
                best = None
                if valid(a):
                    e_yes = p - a - fee(a) / C
                    best = ("yes", a, e_yes)
                if valid(b):
                    e_no = (1 - p) - (1 - b) - fee(1 - b) / C
                    if best is None or e_no > best[2]:
                        best = ("no", 1 - b, e_no)
                lo, hi = P["band"]
                if best and best[2] >= float(P["theta"]) and lo <= best[1] <= hi:
                    sigs.append((best[2], tk, best[0], best[1], p, m))
            n_sig += len(sigs)
            for edge, tk, side, q, p, m in sorted(sigs, key=lambda s: -s[0]):
                if nweek >= int(P["max_positions_week"]):
                    break
                qf = quote(cands[mon].get(tk) or [], T + int(P["fill_delay_s"]))
                if not qf:
                    continue
                qa = qf[2] if side == "yes" else (1 - qf[1] if valid(qf[1]) else None)
                if not valid(qa) or qa > q + float(P["fill_tolerance"]) + 1e-9:
                    continue
                win = (m["result"] == side)
                qs = min(qa + float(P["stress_add"]), 0.99)
                positions.append({
                    "week": mon.isoformat(), "k": k, "ticker": tk, "side": side, "p": round(p, 4),
                    "q_decision": q, "q_fill": qa, "edge": round(edge, 4), "win": win,
                    "pnl": C * (1.0 if win else 0.0) - C * qa - fee(qa),
                    "pnl_stress": C * (1.0 if win else 0.0) - C * qs - fee(qs)})
                held.add(tk)
                nweek += 1
    if info is not None:
        wk = [sum(v) / len(v) for v in brier.values() if v]
        mb, tb = c.mean_t(wk)
        info.update({"market_decisions": n_md, "signals": n_sig,
                     "signal_rate": (n_sig / n_md) if n_md else None,
                     "quote_age_h": {"median": st.median(ages) if ages else None,
                                     "share_over_24h": (sum(a > 24 for a in ages) / len(ages)) if ages else None},
                     "brier_model_minus_mid": {"weeks": len(wk), "mean": mb, "t": tb}})
    return positions


def tsa_weeks(tsa: dict) -> list[date]:
    ds = sorted(date.fromisoformat(d) for d in tsa)
    out, d = [], ds[0] + timedelta(days=(7 - ds[0].weekday()) % 7)
    while d + timedelta(days=6) <= ds[-1]:
        out.append(d)
        d += timedelta(days=7)
    return out


def summarize(pos: list[dict], weeks_all: list[date], key: str = "pnl") -> dict:
    by = defaultdict(float)
    for x in pos:
        by[x["week"]] += x[key]
    vals = list(by.values())
    lo, hi = date.fromisoformat(P["weeks_end_from"]) - timedelta(days=6), date.fromisoformat(P["weeks_end_to"])
    months = ((hi - lo).days + 1) / float(P["month_days"])
    tot = sum(vals)
    m, t = c.mean_t(vals)
    best = max(vals) if vals else 0.0
    sd = st.stdev(vals) if len(vals) >= 2 else None
    return {"units": len(vals), "total_usd": tot, "mean_week_usd": m, "sd_week_usd": sd, "t": t,
            "pct_month": tot / BANK / months * 100, "pct_month_without_best": (tot - best) / BANK / months * 100,
            "months": months, "best_week": max(by, key=by.get) if by else None, "best_week_usd": best}


def cmd_sim() -> int:
    ms = listing()
    tsa = tsa_table()
    weeks, cnt = universe(ms)
    cands = {}
    for mon in weeks:
        p = WORK / "candles" / f"{mon.isoformat()}.json.gz"
        if not p.exists():
            print("missing candles for", mon, "- run `data` first")
            return 3
        cands[mon] = rgz(p)
    info = {}
    pos = run_rule(weeks, cands, tsa, int(P["decision_hour_et"]), info)
    prim = summarize(pos, sorted(weeks))
    strs = summarize(pos, sorted(weeks), "pnl_stress")
    # information only: the same rule deciding at 16:00 ET
    pos16 = run_rule(weeks, cands, tsa, int(P["info_decision_hour_et"]), None)
    s16 = summarize(pos16, sorted(weeks))
    by_year, by_k, by_side, by_band = (defaultdict(lambda: [0, 0.0]) for _ in range(4))
    for x in pos:
        for d, kk in ((by_year, x["week"][:4]), (by_k, x["k"]), (by_side, x["side"]),
                      (by_band, f"{int(x['q_fill'] * 10) / 10:.1f}")):
            d[kk][0] += 1
            d[kk][1] += x["pnl"]
    staked = sum(C * x["q_fill"] + fee(x["q_fill"]) for x in pos)
    mean_w, sd_w = strs["mean_week_usd"], strs["sd_week_usd"]
    need = (((2.0 + 0.84) * sd_w / mean_w) ** 2) if (mean_w and sd_w and mean_w > 0) else None
    included_share = len(weeks) / max(1, round(((date.fromisoformat(P["weeks_end_to"])
                                                 - date.fromisoformat(P["weeks_end_from"])).days + 7) / 7))
    res = {
        "metrics": {"units": prim["units"], "t": prim["t"] if prim["t"] is not None else 0.0,
                    "pct_month": prim["pct_month"], "stress_pct_month": strs["pct_month"],
                    "pct_month_without_best": prim["pct_month_without_best"]},
        "t_defined": prim["t"] is not None,
        "universe": dict(cnt),
        "primary": prim, "stress": strs,
        "positions": len(pos), "wins": sum(x["win"] for x in pos), "staked_usd": staked,
        "per_dollar": (prim["total_usd"] / staked) if staked else None,
        "mean_fill": (sum(x["q_fill"] for x in pos) / len(pos)) if pos else None,
        "mean_model_p_of_side": (sum((x["p"] if x["side"] == "yes" else 1 - x["p"]) for x in pos) / len(pos))
        if pos else None,
        "info": info,
        "info_16et": {"positions": len(pos16), **{k: s16[k] for k in ("units", "t", "pct_month", "total_usd")}},
        "by_year": {k: {"n": v[0], "pnl": round(v[1], 2)} for k, v in sorted(by_year.items())},
        "by_weekday_k": {str(k): {"n": v[0], "pnl": round(v[1], 2)} for k, v in sorted(by_k.items())},
        "by_side": {k: {"n": v[0], "pnl": round(v[1], 2)} for k, v in sorted(by_side.items())},
        "by_fill_band": {k: {"n": v[0], "pnl": round(v[1], 2)} for k, v in sorted(by_band.items())},
        "forward_power": {"week_sharpe_stress": (mean_w / sd_w) if (mean_w and sd_w) else None,
                          "weeks_needed_at_bar_2": need, "included_share": included_share,
                          "stage_180d_units": 180 / 7 * included_share * (prim["units"] / len(weeks))
                          if weeks else None},
    }
    wgz(HERE / "positions.json.gz", pos)
    (HERE / "results.json").write_text(json.dumps(res, indent=1, default=str))
    print(json.dumps(res["metrics"]))
    return 0


if __name__ == "__main__":
    cmd = sys.argv[1] if len(sys.argv) > 1 else ""
    if cmd == "data":
        sys.exit(cmd_data())
    if cmd == "sim":
        sys.exit(cmd_sim())
    print(__doc__)
    sys.exit(2)
