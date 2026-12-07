"""Development screen S = 39 (2026-12-07): news shocks on liquid crypto and index perps (lead directive 7).
Rules: PROTOCOL.md; numbers: params.json; inputs frozen before any price was read: events.json, judgments.json.

    --run screens 2026-12-07-news-shock/screen.py check    # events.json == a rebuild from the GDELT extraction
    --run screens 2026-12-07-news-shock/screen.py prices   # Binance 1m bars and funding (cached under logs/)
    --run screens 2026-12-07-news-shock/screen.py sim      # both arms, controls, the book -> results.json
"""
from __future__ import annotations

import csv
import io
import json
import math
import sys
import urllib.error
import urllib.parse
import urllib.request
import zipfile
from array import array
from collections import Counter, defaultdict
from datetime import datetime, timedelta, timezone

from lab import common as c

HERE = c.ROOT / "screens" / "2026-12-07-news-shock"
LOGS = c.ROOT / "logs" / "news-shock" / "binance"
P = json.loads((HERE / "params.json").read_text())
S3H = "s3-ap-northeast-1.amazonaws.com"
S3 = f"https://{S3H}/data.binance.vision"
BV = "https://data.binance.vision"
c.set_rate(S3H, 40.0)   # AWS S3 publishes >= 5,500 GET/HEAD requests a second per prefix; 40/s is under 1% of it
UTC = timezone.utc
NAN = float("nan")
BASE = datetime(2026, 6, 1, tzinfo=UTC)
NMIN = 186 * 1440   # minutes from 2026-06-01 to 2026-12-04
L = P["leverage"]
MONTHS = P["period_days"] / P["month_days"]


# ---------------------------------------------------------------- check

def check() -> None:
    sys.path.insert(0, str(HERE))
    import probe_events
    rebuilt = json.loads(json.dumps(probe_events.build_events()))
    frozen = json.loads((HERE / "events.json").read_text())
    if rebuilt != frozen:
        a = {e["id"] for e in rebuilt}
        b = {e["id"] for e in frozen}
        raise SystemExit(f"events.json differs from a rebuild: only rebuilt {sorted(a - b)[:5]}, "
                         f"only frozen {sorted(b - a)[:5]}")
    js = json.loads((HERE / "judgments.json").read_text())
    if [j["id"] for j in js] != [e["id"] for e in frozen]:
        raise SystemExit("judgments.json does not hold exactly one judgment per event, in order")
    c.write_json(HERE / "work" / "check.json", {"events": len(frozen), "judgments": len(js), "ok": True,
                                                "events_sha256": c.sha256(HERE / "events.json"),
                                                "judgments_sha256": c.sha256(HERE / "judgments.json")})
    print(f"ok: {len(frozen)} events rebuilt identically; {len(js)} judgments")


# ---------------------------------------------------------------- prices

def fetch(path: str) -> bytes | None:
    f = LOGS / path
    if f.exists():
        return f.read_bytes()
    for base in (S3, BV):
        try:
            data = c._send(urllib.request.Request(f"{base}/{urllib.parse.quote(path, safe='/')}", headers=c.HEADERS))
        except urllib.error.HTTPError as e:
            if e.code == 404:
                return None
            if e.code == 403 and base == S3:
                continue
            raise
        f.parent.mkdir(parents=True, exist_ok=True)
        tmp = f.with_name(f.name + ".part")
        tmp.write_bytes(data)
        tmp.replace(f)
        return data
    return None


def csv_rows(data: bytes) -> list[list[str]]:
    z = zipfile.ZipFile(io.BytesIO(data))
    rows = [r for r in csv.reader(io.StringIO(z.read(z.namelist()[0]).decode())) if r]
    return rows[1:] if rows and not rows[0][0][:1].isdigit() else rows


def kline_paths(sym: str) -> list[str]:
    return ([f"data/futures/um/monthly/klines/{sym}/1m/{sym}-1m-{m}.zip" for m in P["kline_months"]] +
            [f"data/futures/um/daily/klines/{sym}/1m/{sym}-1m-{d}.zip" for d in P["kline_days"]])


def funding_paths(sym: str) -> list[str]:
    return [f"data/futures/um/monthly/fundingRate/{sym}/{sym}-fundingRate-{m}.zip" for m in P["funding_months"]]


def prices() -> None:
    got = {}
    for u, syms in P["symbols"].items():
        for s in syms:
            for p in kline_paths(s) + funding_paths(s):
                got[p] = fetch(p) is not None
    missing = [p for p, ok in got.items() if not ok]
    c.write_json(HERE / "work" / "prices.json", {"files": len(got), "missing": missing})
    print(f"{len(got)} files, {len(missing)} missing: {missing[:6]}")


# ---------------------------------------------------------------- bars

class Bars:
    """1-minute bars of one symbol on a fixed grid from 2026-06-01; NaN where the archive has no bar."""

    def __init__(self, sym: str):
        self.sym = sym
        cols = ("o", "h", "l", "c", "v", "q", "vb", "qb")
        for k in cols:
            setattr(self, k, array("d", [NAN]) * NMIN)
        for p in kline_paths(sym):
            data = fetch(p)
            if data is None:
                continue
            for r in csv_rows(data):
                i = (int(r[0]) // 1000 - int(BASE.timestamp())) // 60
                if 0 <= i < NMIN:
                    self.o[i], self.h[i], self.l[i], self.c[i] = float(r[1]), float(r[2]), float(r[3]), float(r[4])
                    self.v[i], self.q[i], self.vb[i], self.qb[i] = float(r[5]), float(r[7]), float(r[9]), float(r[10])
        self.fund = []
        for p in funding_paths(sym):
            data = fetch(p)
            if data is None:
                continue
            for r in csv_rows(data):
                self.fund.append((int(r[0]) // 1000, float(r[2])))
        self.fund.sort()

    def price(self, t: datetime) -> float:
        """P(x): the close of the bar opening at x - 1 minute."""
        i = idx(t) - 1
        return self.c[i] if 0 <= i < NMIN else NAN

    def funding(self, t0: datetime, t1: datetime) -> float:
        a, b = t0.timestamp(), t1.timestamp()
        return sum(r for s, r in self.fund if a < s <= b)


def idx(t: datetime) -> int:
    return int((t - BASE).total_seconds() // 60)


def sigma24(b: Bars, dec: datetime) -> float | None:
    """Rule 9: sd of hourly log returns over the 30 days before the decision's UTC day, times sqrt(24)."""
    d = dec.replace(hour=0, minute=0, second=0, microsecond=0)
    xs = []
    h = d - timedelta(days=P["sigma_days"])
    while h < d:
        p1, p0 = b.price(h + timedelta(hours=1)), b.price(h)
        if p1 > 0 and p0 > 0:
            xs.append(math.log(p1 / p0))
        h += timedelta(hours=1)
    if len(xs) < P["sigma_min_hours"]:
        return None
    m = sum(xs) / len(xs)
    return math.sqrt(sum((x - m) ** 2 for x in xs) / (len(xs) - 1) * 24)


def walk(b: Bars, i0: int, notional: float, must_fill: bool):
    """Rule 10: bars from i0 until both sides' quote volume reaches 2 x 10 x the leg notional, at most 15 bars.
    Returns (last bar, buy VWAP, sell VWAP, worst high, worst low) or None."""
    need = 2 * P["fill_volume_multiple"] * notional
    q = qb = v = vb = 0.0
    hi, lo, last = -math.inf, math.inf, None
    for i in range(i0, min(i0 + P["fill_window_min"], NMIN)):
        if not (b.q[i] == b.q[i]):   # NaN: no bar
            continue
        q, qb, v, vb = q + b.q[i], qb + b.qb[i], v + b.v[i], vb + b.vb[i]
        hi, lo, last = max(hi, b.h[i]), min(lo, b.l[i]), i
        if q >= need:
            break
    if last is None or (must_fill and q < need):
        return None
    buy = qb / vb if vb > 0 else hi
    sell = (q - qb) / (v - vb) if v - vb > 0 else lo
    return last, buy, sell, hi, lo


def leg(b: Bars, dec: datetime, s: int, notional: float, sig: float, hold_h: int) -> dict | None:
    """One leg of one event in direction s (+1 long, -1 short), size 1: rules 10-14. None = not filled (thin)."""
    i0 = idx(dec) + P["fill_delay_min"]
    w = walk(b, i0, notional, True)
    if w is None:
        return None
    e_last, buy, sell, ehi, elo = w
    entry = buy if s > 0 else sell
    entry_x = ehi if s > 0 else elo   # stress: the worst trade price of the fill bars
    t_e = BASE + timedelta(minutes=i0)
    stop = entry * math.exp(-s * P["stop_sigmas"] * sig)
    out = {"entry": entry, "entry_x": entry_x}
    for tag, ent in (("p", entry), ("x", entry_x)):
        out[f"liq_{tag}"] = ent * (1 - 1 / L) / (1 - P["maint_margin"]) if s > 0 else \
            ent * (1 + 1 / L) / (1 + P["maint_margin"])
    i_h = i0 + hold_h * 60
    how, i_x, ex, ex_x = None, None, None, None
    liq_p = liq_x = False
    for i in range(e_last + 1, min(i_h, NMIN)):
        if not (b.l[i] == b.l[i]):
            continue
        if (s > 0 and b.l[i] <= out["liq_p"]) or (s < 0 and b.h[i] >= out["liq_p"]):
            liq_p = True
        if (s > 0 and b.l[i] <= out["liq_x"]) or (s < 0 and b.h[i] >= out["liq_x"]):
            liq_x = True
        if (s > 0 and b.l[i] <= stop) or (s < 0 and b.h[i] >= stop):
            tv_sell = (b.q[i] - b.qb[i]) / (b.v[i] - b.vb[i]) if b.v[i] - b.vb[i] > 0 else b.l[i]
            tv_buy = b.qb[i] / b.vb[i] if b.vb[i] > 0 else b.h[i]
            ex = min(stop, b.o[i], tv_sell) if s > 0 else max(stop, b.o[i], tv_buy)
            ex_x = min(stop, b.l[i]) if s > 0 else max(stop, b.h[i])
            how, i_x = "stop", i
            break
    if how is None:
        for j in range(i_h, min(i_h + P["exit_search_min"], NMIN)):
            if b.q[j] == b.q[j]:
                w2 = walk(b, j, notional, False)
                if w2:
                    x_last, xbuy, xsell, xhi, xlo = w2
                    ex, ex_x = (xsell, xlo) if s > 0 else (xbuy, xhi)
                    how, i_x = "horizon", x_last
                break
        if how is None:
            return {"unresolved": True}
        for i in range(i_h, i_x + 1):   # the exit walk's bars count for liquidation too
            if b.l[i] == b.l[i]:
                if (s > 0 and b.l[i] <= out["liq_p"]) or (s < 0 and b.h[i] >= out["liq_p"]):
                    liq_p = True
                if (s > 0 and b.l[i] <= out["liq_x"]) or (s < 0 and b.h[i] >= out["liq_x"]):
                    liq_x = True
    t_x = BASE + timedelta(minutes=i_x)
    f = b.funding(t_e, t_x)
    r = s * (ex / entry - 1) - P["fee_side"] * (1 + ex / entry) - s * f
    rx = s * (ex_x / entry_x - 1) - P["stress_fee_side"] * (1 + ex_x / entry_x) - s * f
    gross = s * (b.o[i_x] / b.o[i0] - 1) if b.o[i_x] == b.o[i_x] and b.o[i0] == b.o[i0] else NAN
    return {"r": r, "rx": rx, "gross": gross, "how": how, "liq": liq_p, "liq_x": liq_x, "fund": -s * f,
            "fees": P["fee_side"] * (1 + ex / entry), "exit_t": c.iso(t_x), "slip": (entry / b.o[i0] - 1) * s
            if b.o[i0] == b.o[i0] else NAN}


# ---------------------------------------------------------------- sim

def sim() -> None:
    events = json.loads((HERE / "events.json").read_text())
    judg = {j["id"]: j for j in json.loads((HERE / "judgments.json").read_text())}
    bars = {s: Bars(s) for syms in P["symbols"].values() for s in syms}
    rows = []
    for e in events:
        u, dec, bb = e["universe"], c.parse(e["decision"]), datetime.strptime(e["burst_batch"], "%Y%m%d%H%M%S")
        bb = bb.replace(tzinfo=UTC)
        syms = P["symbols"][u]
        margin = P["slot_margin_usd"][u]
        notional = margin * L / len(syms)   # size 1, per leg
        sig = {s: sigma24(bars[s], dec) for s in syms}
        row = {"id": e["id"], "u": u, "decision": e["decision"], "date": e["decision"][:10], "cats": e["cats"],
               "reach": e["reach"], "baseline": e["baseline"]}
        if any(v is None for v in sig.values()):
            row["status"] = "no sigma"
            rows.append(row)
            continue
        pre = [bars[s].price(bb - timedelta(minutes=60)) for s in syms]
        mid = [bars[s].price(bb) for s in syms]
        now = [bars[s].price(dec) for s in syms]
        if not all(x > 0 for x in pre + mid + now):
            row["status"] = "no price"
            rows.append(row)
            continue
        shock = sum(math.log(n / p) for n, p in zip(now, pre)) / len(syms)
        first = sum(math.log(n / p) for n, p in zip(now, mid)) / len(syms)
        row.update({"shock": shock, "first_hour": first, "sigma24": sig})
        res = {}
        for hold, tag in ((P["hold_hours"], ""), (P["readout_hold_hours"], "72")):
            for sgn in (1, -1):
                legs = [leg(bars[s], dec, sgn, notional, sig[s], hold) for s in syms]
                if any(x is None for x in legs):
                    res[f"{sgn}{tag}"] = "thin"
                elif any(x.get("unresolved") for x in legs):
                    res[f"{sgn}{tag}"] = "unresolved"
                else:
                    res[f"{sgn}{tag}"] = legs
        row["res"] = res
        cont = [math.log(bars[s].price(dec + timedelta(hours=P["hold_hours"])) / bars[s].price(dec)) for s in syms]
        row["cont24"] = sum(cont) / len(cont) if all(x == x for x in cont) else NAN
        row["status"] = "ok" if isinstance(res["1"], list) and isinstance(res["-1"], list) else \
            (res["1"] if isinstance(res["1"], str) else res["-1"])
        rows.append(row)
    c.write_json(HERE / "work" / "rows.json", rows)
    results(rows, judg, bars)


def ev_pnl(row: dict, sgn: int, size: float, lev: float, tag: str = "", stress: bool = False) -> tuple[float, float]:
    """(unlevered return of the event at this size, P&L in dollars at this leverage)."""
    legs = row["res"][f"{sgn}{tag}"]
    margin = P["slot_margin_usd"][row["u"]]
    k = "rx" if stress else "r"
    lq = "liq_x" if stress else "liq"
    r = size * sum(x[k] for x in legs) / len(legs)
    pnl = 0.0
    for x in legs:
        if lev > 1 and x[lq]:
            pnl += -size * margin / len(legs)
        else:
            pnl += size * lev * margin / len(legs) * x[k]
    return r, pnl


def arm_dirs(rows, judg) -> dict[str, dict[str, tuple[int, float]]]:
    out = {"model": {}, "mech": {}, "mech1h": {}, "long": {}, "short": {}}
    for row in rows:
        if row.get("status") != "ok":
            continue
        j = judg[row["id"]]
        if j["known"] == "no" and j["dir"] != "none":
            out["model"][row["id"]] = (1 if j["dir"] == "long" else -1, j["size"])
        if row["shock"] != 0:
            out["mech"][row["id"]] = (1 if row["shock"] > 0 else -1, 1.0)
        if row["first_hour"] != 0:
            out["mech1h"][row["id"]] = (1 if row["first_hour"] > 0 else -1, 1.0)
        out["long"][row["id"]] = (1, 1.0)
        out["short"][row["id"]] = (-1, 1.0)
    return out


def book(rows, dirs: dict, lev: float, tag: str = "", stress: bool = False) -> dict:
    by = {r["id"]: r for r in rows}
    items = []
    for eid, (sgn, size) in dirs.items():
        row = by[eid]
        if not isinstance(row["res"].get(f"{sgn}{tag}"), list):
            continue
        r, pnl = ev_pnl(row, sgn, size, lev, tag, stress)
        items.append({"id": eid, "date": row["date"], "u": row["u"], "r": r, "pnl": pnl, "sgn": sgn, "size": size})
    xs = [x["r"] for x in items]
    m, t = c.clustered_t(xs, [x["date"] for x in items]) if len(xs) > 1 else (xs[0] if xs else None, None)
    tot = sum(x["pnl"] for x in items)
    return {"n": len(items), "dates": len({x["date"] for x in items}), "mean_r": m, "t": t, "pnl": tot,
            "pct_month": tot / P["bank_usd"] / MONTHS * 100, "usd_month": tot / MONTHS, "items": items}


def without_best(rows, b: dict) -> float:
    items = b["items"]
    tot = b["pnl"]
    cands = [tot]
    if items:
        best_ev = max(x["pnl"] for x in items)
        cands.append(tot - max(best_ev, 0))
        bydate = defaultdict(float)
        for x in items:
            bydate[x["date"]] += x["pnl"]
        cands.append(tot - max(max(bydate.values()), 0))
        by = {r["id"]: r for r in rows}
        bysym = defaultdict(float)
        for x in items:
            row = by[x["id"]]
            legs = row["res"][f"{x['sgn']}"]
            syms = P["symbols"][row["u"]]
            per_leg = [x["size"] * b["lev"] * P["slot_margin_usd"][row["u"]] / len(legs) * lg["r"]
                       if not (b["lev"] > 1 and lg["liq"]) else -x["size"] * P["slot_margin_usd"][row["u"]] / len(legs)
                       for lg in legs]
            for s, v in zip(syms, per_leg):
                bysym[s] += v
        cands.append(tot - max(max(bysym.values()), 0))
    return min(cands[1:]) / P["bank_usd"] / MONTHS * 100 if len(cands) > 1 else tot


def results(rows, judg, bars) -> None:
    dirs = arm_dirs(rows, judg)
    unlev = book(rows, dirs["model"], 1.0)
    lev = L if (unlev["mean_r"] or 0) > 0 else 1.0
    arms = {a: book(rows, d, lev) for a, d in dirs.items()}
    stress = book(rows, dirs["model"], lev, stress=True)
    for a in arms.values():
        a["lev"] = lev
    model = arms["model"]
    # exposure control (charter, Pass 4): the model arm's mean signed size over all resolved events, held every event
    ok_ids = [r["id"] for r in rows if r.get("status") == "ok"]
    e_exp = sum(dirs["model"].get(i, (0, 0.0))[0] * dirs["model"].get(i, (0, 0.0))[1] for i in ok_ids) / \
        max(len(ok_ids), 1)
    exp_dirs = {i: ((1 if e_exp >= 0 else -1), abs(e_exp)) for i in ok_ids} if e_exp != 0 else {}
    exposure = book(rows, exp_dirs, lev) if exp_dirs else {"pct_month": 0.0, "pnl": 0.0, "n": 0}
    wb = without_best(rows, model)
    metrics = {
        "units": model["n"],
        "t": model["t"] if model["t"] is not None else 0.0,
        "pct_month": model["pct_month"],
        "stress_pct_month": stress["pct_month"],
        "pct_month_without_best": wb,
        "model_minus_mech_pct_month": model["pct_month"] - arms["mech"]["pct_month"],
        "model_minus_exposure_pct_month": model["pct_month"] - exposure["pct_month"],
        "usd_month": model["usd_month"],
        "bank_usd": P["bank_usd"],
        "leverage_used": lev,
        "mean_unlevered_r": unlev["mean_r"] if unlev["mean_r"] is not None else 0.0,
    }
    info = {}
    for a, bk in arms.items():
        info[a] = {k: bk[k] for k in ("n", "dates", "mean_r", "t", "pnl", "pct_month", "usd_month")}
        r72 = book(rows, dirs[a], lev, tag="72")
        info[a]["h72"] = {k: r72[k] for k in ("n", "mean_r", "t", "pnl", "pct_month")}
        un = book(rows, dirs[a], 1.0)
        info[a]["unlevered"] = {k: un[k] for k in ("n", "mean_r", "t")}
    info["exposure"] = {"mean_signed_size": e_exp, "pct_month": exposure["pct_month"], "pnl": exposure["pnl"]}
    info["stress_model"] = {k: stress[k] for k in ("n", "mean_r", "pnl", "pct_month")}
    # who pays: the gross continuation in the shock's direction, decision to +24 h, over all events with prices
    cont = [math.copysign(1, r["shock"]) * r["cont24"] for r in rows
            if r.get("status") == "ok" and r["shock"] != 0 and r["cont24"] == r["cont24"]]
    mc, tc = c.clustered_t(cont, list(range(len(cont)))) if len(cont) > 1 else (None, None)
    info["continuation_gross"] = {"n": len(cont), "mean_log": mc, "t": tc}
    # diagnosis slices of the model arm (information)
    by = {r["id"]: r for r in rows}
    sl = defaultdict(list)
    for x in model["items"]:
        row = by[x["id"]]
        cat = max(row["cats"].items(), key=lambda kv: kv[1])[0] if row["cats"] else "none"
        legs = row["res"][str(x["sgn"])]
        wk = "weekend" if c.parse(row["decision"]).weekday() >= 5 else "weekday"
        agree = dirs["mech"].get(x["id"], (0, 0))[0] == x["sgn"]
        for key in (f"universe:{x['u']}", f"category:{cat}", f"dir:{'long' if x['sgn'] > 0 else 'short'}",
                    f"size:{x['size']}", f"week:{wk}", f"agrees_with_mech:{agree}",
                    "exit:" + ("stop" if any(lg["how"] == "stop" for lg in legs) else "horizon")):
            sl[key].append(x)
    info["model_slices"] = {k: {"n": len(v), "mean_r": sum(x["r"] for x in v) / len(v), "pnl": sum(x["pnl"] for x in v)}
                            for k, v in sorted(sl.items())}
    agree_n = sum(1 for i, (sg, _) in dirs["model"].items() if dirs["mech"].get(i, (0, 0))[0] == sg)
    info["model_vs_mech_agreement"] = {"traded": len(dirs["model"]), "same_direction": agree_n}
    costs = {"fees_usd": 0.0, "funding_usd": 0.0, "fill_slip_usd": 0.0, "stops": 0, "liquidations": 0}
    for x in model["items"]:
        row = by[x["id"]]
        legs = row["res"][str(x["sgn"])]
        nl = x["size"] * lev * P["slot_margin_usd"][row["u"]] / len(legs)
        for lg in legs:
            costs["fees_usd"] += nl * lg["fees"]
            costs["funding_usd"] += nl * lg["fund"]
            costs["fill_slip_usd"] += nl * (lg["slip"] if lg["slip"] == lg["slip"] else 0.0)
            costs["stops"] += lg["how"] == "stop"
            costs["liquidations"] += bool(lg["liq"]) and lev > 1
    info["model_costs"] = costs
    ranked = sorted(model["items"], key=lambda x: x["pnl"])
    info["model_worst5"] = ranked[:5]
    info["model_best5"] = ranked[-5:][::-1]
    info["events"] = {"total": len(rows), "by_status": dict(Counter(r.get("status") for r in rows)),
                      "by_universe": dict(Counter(r["u"] for r in rows)),
                      "judged": dict(Counter(judg[r["id"]]["dir"] for r in rows)),
                      "known_yes": sum(judg[r["id"]]["known"] == "yes" for r in rows),
                      "per_month": len(rows) / MONTHS}
    cap = []
    for r in rows:
        if r.get("status") == "ok":
            i = idx(c.parse(r["decision"])) + P["fill_delay_min"]
            for s in P["symbols"][r["u"]]:
                q = bars[s].q[i]
                if q == q:
                    cap.append((r["u"], q))
    for u in P["symbols"]:
        qs = sorted(q for uu, q in cap if uu == u)
        info.setdefault("capacity_entry_minute_quote_usd_median", {})[u] = qs[len(qs) // 2] if qs else None
    out = {"metrics": metrics, "info": info,
           "inputs": {"events_sha256": c.sha256(HERE / "events.json"),
                      "judgments_sha256": c.sha256(HERE / "judgments.json")}}
    c.write_json(HERE / "results.json", json.loads(json.dumps(out, default=lambda o: None)))
    print(json.dumps(metrics, indent=1))


if __name__ == "__main__":
    {"check": check, "prices": prices, "sim": sim}[sys.argv[1]]()
