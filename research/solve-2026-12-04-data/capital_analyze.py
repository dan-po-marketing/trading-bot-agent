"""Capital at work, right-sized banks, dollars, stability and forward power for strategies 27, 33, 41 and 43.

Inputs (read-only):
  27: out27.json (extract27.py, from the rebuild in rebuild27/), rebuild27/results.json, the lab's results.json
  33: screens/2026-11-26-dead-buckets-fast/work/positions-primary.json.gz, results.json; out33.json (extract33.py)
  41: screens/2026-11-28-stock-binaries/units.json.gz, results.json, work/list-probe2.json.gz; out41.json (fetch41.py)
  43: screens/2026-11-29-stock-binaries-cancel/units.json.gz, results.json; 41's list-probe2.json.gz
Output: capital.md and capital.json in this folder. Every table cell is computed here; section markers name the
function that computed it.
"""
from __future__ import annotations

import gzip
import json
import math
import pathlib
import statistics
from collections import defaultdict
from datetime import date, datetime, timedelta, timezone

# The lab clone: LAB_REPO, else agent/ two folders above this file (the Mac workspace), else that folder itself
# (this file inside the lab repo, at research/solve-2026-12-04-data/).
_ROOT = pathlib.Path(__file__).resolve().parents[2]
AGENT = pathlib.Path(__import__("os").environ.get("LAB_REPO") or (_ROOT / "agent" if (_ROOT / "agent" / "lab").is_dir() else _ROOT))
HERE = pathlib.Path(__file__).resolve().parent
SCR = AGENT / "screens"
D27, D33 = SCR / "2026-11-24-dead-buckets", SCR / "2026-11-26-dead-buckets-fast"
D41, D43 = SCR / "2026-11-28-stock-binaries", SCR / "2026-11-29-stock-binaries-cancel"
EPS = 1e-9
POWER_Z = 2.84


def gzj(p):
    return json.loads(gzip.decompress(p.read_bytes()))


def pt(s) -> datetime:
    return datetime.fromisoformat(str(s).replace("Z", "+00:00").replace(" ", "T"))


def utc_day(ts: int) -> str:
    return datetime.fromtimestamp(ts, timezone.utc).date().isoformat()


# ---------------------------------------------------------------- statistics (copies of the lab's own formulas)

def mean_t(xs):
    """lab/common.py mean_t: iid t."""
    n = len(xs)
    if n < 2:
        return (xs[0] if xs else None), None
    m = sum(xs) / n
    var = sum((x - m) ** 2 for x in xs) / (n - 1)
    return m, (m / math.sqrt(var / n) if var > 0 else None)


def clustered_t(xs, clusters):
    """lab/common.py clustered_t."""
    n = len(xs)
    if n < 2:
        return (xs[0] if xs else None), None
    m = sum(xs) / n
    g = {}
    for x, k in zip(xs, clusters):
        g[k] = g.get(k, 0.0) + (x - m)
    k = len(g)
    if k < 2:
        return m, None
    se = math.sqrt(k / (k - 1) * sum(v * v for v in g.values())) / n
    return m, (m / se if se > 0 else None)


def ctr(xs, clusters):
    """Screen 33's ctr: infinite when every unit is the same positive value."""
    if len(xs) >= 2 and max(xs) - min(xs) < 1e-12 and xs[0] > 0:
        return xs[0], math.inf
    return clustered_t(xs, clusters)


def tstat(xs):
    """Screens 41/43 tstat: mean / sd x sqrt(n)."""
    if len(xs) < 2:
        return None
    sd = statistics.stdev(xs)
    return statistics.mean(xs) / sd * math.sqrt(len(xs)) if sd > 0 else None


def pctl(xs, p):
    """Percentile with linear interpolation between order statistics (numpy's default, Excel PERCENTILE.INC)."""
    s = sorted(xs)
    if not s:
        return None
    k = (len(s) - 1) * p / 100
    f = math.floor(k)
    c = min(f + 1, len(s) - 1)
    return s[f] + (s[c] - s[f]) * (k - f)


def units_needed(xs):
    """The lab's rule: n = (2.84 x sd / mean)^2 (knowledge/LEARNINGS.md, 'Per-event: n ~ (2.84 sd / edge)^2')."""
    if len(xs) < 2:
        return None, None, None
    m, sd = statistics.mean(xs), statistics.stdev(xs)
    if m <= 0:
        return m, sd, math.inf
    if sd < 1e-12 * abs(m):      # every unit equal up to float rounding (33): sd is 0
        return m, 0.0, 0.0
    return m, sd, (POWER_Z * sd / m) ** 2


# ---------------------------------------------------------------- loaders: one common record per position
# record: id, t_in, t_out, t_out_alt, cost (dollars locked at entry), pnl, ret, D (target date), ev (cluster), grp

def load27():
    o = json.loads((HERE / "out27.json").read_text())

    def rec(f):
        cost = f["shares"] * f["price"] + f["fee"]
        pnl = f["shares"] * f["pay"] - cost
        return {"id": f"{f['t']:010d}-{f['bucket']}", "t_in": f["t"], "t_out": f["closed"], "t_out_alt": f["closed"],
                "cost": cost, "pnl": pnl, "ret": pnl / cost if cost > 0 else 0.0, "D": f["date"], "ev": f["ev"],
                "grp": f["city"], "shares": f["shares"], "q": f.get("q"), "a": f["a"]}
    raw = [rec(f) for f in o["raw"]]
    pos = [{**rec(f), "cost": f["cost"], "pnl": f["pnl"], "ret": f["ret"], "shares": f["shares"]} for f in o["pos"]]
    return raw, pos, o


def load33():
    disk = json.load(gzip.open(D33 / "work/positions-primary.json.gz", "rt"))
    pos = [{"id": f"{f['t']:010d}-{f['bucket']}", "t_in": f["t"], "t_out": f["closed"], "t_out_alt": f["closed"],
            "cost": f["cost"], "pnl": f["pnl"], "ret": f["ret"], "D": f["date"], "ev": f["ev"], "grp": f["city"],
            "bucket": f["bucket"], "shares": f["shares"]} for f in disk]
    return pos, json.loads((HERE / "out33.json").read_text())


def listing():
    return {r["cid"][:12]: r for r in gzj(D41 / "work/list-probe2.json.gz")}


def load41(L):
    u = gzj(D41 / "units.json.gz")
    out = []
    for i, (cid12, tk, D, ts, side, ask, p, win, pnl, pnl_s) in enumerate(u):
        r = L[cid12]
        fee = (25.0 / ask) * 0.05 * ask * (1 - ask)        # screen.py pnl(): shares x 0.05 x a x (1 - a)
        pnl_re = (25.0 / ask if win else 0.0) - 25.0 - fee
        out.append({"id": f"{ts:010d}-{cid12}", "t_in": ts, "t_out": int(pt(r["closed"]).timestamp()),
                    "t_out_alt": int(pt(r["end"]).timestamp()), "cost": 25.0 + fee, "stake": 25.0, "pnl": pnl,
                    "pnl_re": pnl_re, "pnl_s": pnl_s, "ret": pnl / 25.0, "D": D, "ev": D, "grp": tk, "win": win,
                    "ask": ask, "side": side, "cid12": cid12})
    return out


def load43(L):
    u = gzj(D43 / "units.json.gz")
    out = []
    for cid12, tk, D, ts, side, b, sh, win, pnl, canc in u:
        r = L[cid12]
        cost = sh * b
        out.append({"id": f"{ts:010d}-{cid12}", "t_in": ts, "t_out": int(pt(r["closed"]).timestamp()),
                    "t_out_alt": int(pt(r["end"]).timestamp()), "cost": cost, "pnl": pnl,
                    "pnl_re": sh * (1.0 if win else 0.0) - cost, "ret": pnl / cost if cost > 0 else 0.0, "D": D,
                    "ev": cid12, "grp": tk, "win": win, "b": b, "shares": sh, "cid12": cid12, "cancelled": canc})
    return out


# ---------------------------------------------------------------- strategy settings (from each PROTOCOL.md)

def drange(a: date, b: date):
    d = a
    while d <= b:
        yield d.isoformat()
        d += timedelta(days=1)


CFG = {
    27: {"unit": "fill", "window_days": 21, "month_mult": 30 / 21, "dates": list(drange(date(2026, 11, 1), date(2026, 11, 21))),
         "month_rule": "P&L / bank / 21 days x 30 (protocol 27, `block`)"},
    33: {"unit": "fill", "window_days": 27, "month_mult": 30 / 27, "dates": list(drange(date(2026, 10, 29), date(2026, 11, 24))),
         "month_rule": "P&L / bank / 27 days x 30 (protocol 33, `block`)"},
    41: {"unit": "date", "window_days": 241, "month_mult": 30.44 / 241, "dates": list(drange(date(2026, 4, 1), date(2026, 11, 27))),
         "month_rule": "P&L / bank / months, months = 241 days / 30.44 = 7.9172 (results.json counts.months)"},
    43: {"unit": "date", "window_days": 241, "month_mult": 30.44 / 241, "dates": list(drange(date(2026, 4, 1), date(2026, 11, 27))),
         "month_rule": "P&L / bank / months, months = 241 days / 30.44 = 7.9172 (results.json counts.months)"},
}


# ---------------------------------------------------------------- item 2: capital at work

def concurrency(pos, key="t_out"):
    """At each position's entry time t: the summed cost of positions with t_in <= t < t_out (the entering one and any
    entering at the same second included; one sample per position)."""
    s = []
    for p in pos:
        t = p["t_in"]
        s.append(sum(q["cost"] for q in pos if q["t_in"] <= t < q[key]))
    return s


def capital_table(pos, cfg, key="t_out"):
    s = concurrency(pos, key)
    tot = sum(p["cost"] for p in pos)
    active = len({utc_day(p["t_in"]) for p in pos})
    tw = sum(p["cost"] * (p[key] - p["t_in"]) for p in pos) / (cfg["window_days"] * 86400)
    hold = sorted((p[key] - p["t_in"]) / 3600 for p in pos)
    return {"n": len(pos), "max": max(s), "p99": pctl(s, 99), "p95": pctl(s, 95), "p90": pctl(s, 90),
            "median": pctl(s, 50), "deployed_total": tot, "daily_new_window": tot / cfg["window_days"],
            "entry_days": active, "daily_new_entry_days": tot / active, "time_weighted_mean": tw,
            "hold_h_median": pctl(hold, 50), "hold_h_max": hold[-1]}


# ---------------------------------------------------------------- item 3: replay with a hard cap

def replay(pos, B, key="t_out"):
    kept, skipped, open_ = [], [], []
    for p in sorted(pos, key=lambda x: (x["t_in"], x["id"])):
        open_ = [(e, v) for e, v in open_ if e > p["t_in"]]
        used = sum(v for _, v in open_)
        if used + p["cost"] > B + 1e-9:
            skipped.append(p)
            continue
        kept.append(p)
        open_.append((p[key], p["cost"]))
    return kept, skipped


def metrics(kept, B, sid):
    cfg = CFG[sid]
    mm = cfg["month_mult"]
    pnl = sum(p["pnl"] for p in kept)
    out = {"n": len(kept), "pnl": pnl, "pnl_month": pnl * mm, "pct_month": pnl / B * mm * 100,
           "cost": sum(p["cost"] for p in kept)}
    by_d, by_ev, by_grp = defaultdict(float), defaultdict(float), defaultdict(float)
    for p in kept:
        by_d[p["D"]] += p["pnl"]
        by_ev[p["ev"]] += p["pnl"]
        by_grp[p["grp"]] += p["pnl"]
    if cfg["unit"] == "fill":
        r = [p["ret"] for p in kept]
        cl_ev, cl_d = [p["ev"] for p in kept], [p["D"] for p in kept]
        tf = ctr if sid == 33 else clustered_t
        m, te = tf(r, cl_ev)
        _, td = tf(r, cl_d)
        out.update({"net_per_usd": m, "t_event": te, "t_date": td,
                    "t_unit": None if te is None or td is None else min(te, td),
                    "t_daily_bank": mean_t([by_d.get(d, 0.0) / B for d in cfg["dates"]])[1],
                    "pct_wo_best_unit": (pnl - max(p["pnl"] for p in kept)) / B * mm * 100,
                    "pct_wo_best_event": (pnl - max(by_ev.values())) / B * mm * 100,
                    "pct_wo_best_city": (pnl - max(by_grp.values())) / B * mm * 100})
    else:
        dv = list(by_d.values())
        out.update({"net_per_usd": pnl / sum(p.get("stake", p["cost"]) for p in kept), "t_unit": tstat(dv),
                    "dates": len(dv), "pct_wo_best_unit": (pnl - max(dv)) / B * mm * 100,
                    "pct_wo_best_ticker": (pnl - max(by_grp.values())) / B * mm * 100})
    return out


# ---------------------------------------------------------------- items 5, 6

def stability(pos, sid):
    cfg = CFG[sid]
    by_m = defaultdict(lambda: [0, 0.0, 0.0])
    for p in pos:
        k = p["D"][:7]
        by_m[k][0] += 1
        by_m[k][1] += p["pnl"]
        by_m[k][2] += p["cost"]
    by_w = defaultdict(lambda: [0, 0.0])
    for p in pos:
        iso = date.fromisoformat(p["D"]).isocalendar()
        k = f"{iso[0]}-W{iso[1]:02d}"
        by_w[k][0] += 1
        by_w[k][1] += p["pnl"]
    if cfg["unit"] == "date":
        by_d = defaultdict(float)
        for p in pos:
            by_d[p["D"]] += p["pnl"]
        seq = [by_d[d] for d in sorted(by_d)]
        unit_label = "dates with positions, in date order"
    else:
        seq = [p["pnl"] for p in sorted(pos, key=lambda x: (x["t_in"], x["id"]))]
        unit_label = "fills, in time order"
    run = best = 0
    for v in seq:
        run = run + 1 if v < 0 else 0
        best = max(best, run)
    pseq = [p["pnl"] for p in sorted(pos, key=lambda x: (x["t_in"], x["id"]))]
    prun = pbest = 0
    for v in pseq:
        prun = prun + 1 if v < 0 else 0
        pbest = max(pbest, prun)
    worst = min(by_m.items(), key=lambda kv: kv[1][1])
    return {"by_month": dict(sorted(by_m.items())), "by_week": dict(sorted(by_w.items())), "worst_month": worst,
            "longest_losing_units": best, "unit_label": unit_label, "losing_positions": sum(1 for p in pos if p["pnl"] < 0),
            "largest_loss": min(p["pnl"] for p in pos), "longest_losing_positions": pbest, "n_units": len(seq),
            "losing_units": sum(1 for v in seq if v < 0)}


def power(pos, sid, B):
    cfg = CFG[sid]
    if cfg["unit"] == "date":
        by_d = defaultdict(float)
        for p in pos:
            by_d[p["D"]] += p["pnl"]
        xs = list(by_d.values())
        label = "date P&L ($), dates with positions"
    else:
        xs = [p["ret"] for p in pos]
        label = "fill's net per dollar"
    m, sd, n = units_needed(xs)
    rate = len(xs) / cfg["window_days"]
    out = {"label": label, "n_hist": len(xs), "mean": m, "sd": sd, "units": n, "rate_per_day": rate,
           "days": (n / rate) if n is not None and rate > 0 else None}
    # information: the daily bank P&L over every calendar date of the window (zeros included)
    by_d = defaultdict(float)
    for p in pos:
        by_d[p["D"]] += p["pnl"]
    daily = [by_d.get(d, 0.0) / B for d in cfg["dates"]]
    m2, sd2, n2 = units_needed(daily)
    out["daily_bank"] = {"mean": m2, "sd": sd2, "days": n2}
    return out


# ---------------------------------------------------------------- supplementary: collateral of resting orders

def reserved(windows):
    """windows: [(start, end, dollars)]. Concurrent reserved dollars sampled at each start."""
    import heapq
    ws = sorted(windows)
    s, heap, cur, i = [], [], 0.0, 0
    while i < len(ws):
        a, k = ws[i][0], 0
        while i < len(ws) and ws[i][0] == a:          # every window starting at this second
            heapq.heappush(heap, (ws[i][1], ws[i][2]))
            cur += ws[i][2]
            i += 1
            k += 1
        while heap and heap[0][0] <= a:               # windows that ended at or before it
            cur -= heapq.heappop(heap)[1]
        s.extend([cur] * k)                           # one sample per order, as in `concurrency`
    return {"n": len(ws), "starts": len(s), "max": max(s), "p95": pctl(s, 95), "median": pctl(s, 50)}


# ---------------------------------------------------------------- formatting

def f(x, n=2):
    if x is None:
        return "n/a"
    if isinstance(x, float) and math.isinf(x):
        return "inf"
    if isinstance(x, (int,)) and not isinstance(x, bool):
        return f"{x:,}"
    return f"{x:,.{n}f}"


def main():
    L = listing()
    raw27, pos27, o27 = load27()
    pos33, o33 = load33()
    pos41 = load41(L)
    pos43 = load43(L)
    ev41 = json.loads((HERE / "out41.json").read_text())
    r27 = json.loads((D27 / "results.json").read_text())
    r27b = json.loads((HERE / "rebuild27/results.json").read_text())
    r33 = json.loads((D33 / "results.json").read_text())
    r41 = json.loads((D41 / "results.json").read_text())
    r43 = json.loads((D43 / "results.json").read_text())
    md, J = [], {}
    w = md.append

    w("# Capital at work for strategies 27, 33, 41 and 43")
    w("")
    w("Computed by `analyze.py` in this folder on " + datetime.now(timezone.utc).strftime("%Y-%m-%d %H:%M UTC") +
      " from the lab repo at commit `036d6d4` (read-only). Stdlib Python, run with the lab's venv and `-I`.")
    w("")
    w("**Population used for capital (items 2-3).** 27: the 106 raw primary fills before the $1,000 bank cut them "
      "(rebuilt, see item 1; the screen's banked file has 104 because the bank skipped 2 fills and cut 1). 33: the 159 "
      "primary fills (the bank never bound, so raw = banked). 41: the 186 positions of `units.json.gz` (17 × $25 open "
      "at most, so the bank never bound). 43: the 505 fills of `units.json.gz` (`cut_by_bank` 0; see item 2 for why no "
      "fill was skipped either).")
    w("")
    w("**Conventions.**")
    w("- Dollars locked by a position = its cost at entry: 27 and 33 shares × price + fee (27's primary fee is 0); 41 the "
      "$25 stake + the taker fee 0.05 × p(1 − p) a share, i.e. $25 + $1.25 × (1 − ask); 43 shares × bid (no fee).")
    w("- Entry time: 27 and 33 the fill's tape time (`t`); 41 the decision time `ts` (the evidenced taker buy is up to 1 h "
      "earlier, the entry is at `ts`); 43 the decision time `ts` of the hourly bid whose fill it is. 43's units do not "
      "store the fill's own time, which lies in (`ts`, `ts` + 1 h]; using `ts` locks the money up to 1 h early "
      "(conservative), as the screen's own bank did.")
    w("- Resolution time (money free again): 27 and 33 the event's `closedTime` (`closed` in the position rows), as the "
      "protocols define it. 41 and 43: the market's `closed` time in `screens/2026-11-28-stock-binaries/work/"
      "list-probe2.json.gz` (gamma's close time). The protocols and 43's bank used `endDate` (16:00 ET on D) instead; "
      "`closed` is later than `end` by a median of 0.46 h (41's markets) and 0.66 h (43's), at most 90.3 h (41) and "
      "133.7 h (43), and earlier by at most 2.7 h. Item 2 shows both.")
    w("- Concurrent capital is sampled once per position at its entry time and includes every position entered at or "
      "before that second and not yet resolved (the entering one included). Percentiles interpolate linearly between "
      "order statistics.")
    w("- A month is the protocol's: 27 and 33 use P&L ÷ days × 30 (21 and 27 days); 41 and 43 use 30.44-day months "
      "over 241 days (04-01..11-27), 7.9172 months.")
    w("")

    # ------------------------------------------------ item 1
    w("## 1. Reconciliation (`analyze.py: main`, item 1)")
    w("")
    w("### 27: the per-position file is not on disk; rebuilt")
    w("The screen wrote its positions to `experiments/_screens/cache/2026-11-24-dead-buckets/positions-primary.json`, a "
      "gitignored cache that does not exist on this Mac. `rebuild27.py` re-ran the screen's own `list`, `metar`, "
      "`tapes` and `sim` phases (imported unmodified from the lab repo; only the cache path, the request rate (≤ 5/s "
      "together on Polymarket hosts) and the thread count changed). `hist` fetched midpoints only for ruled-out buckets "
      "with at least one maker row the rule could ever count (a bucket without one cannot fill at any ask ≥ 0.001). "
      "Downloads ran 2026-12-03 22:35 UTC onward, nine days after the screen's.")
    w("")
    mp, mpb = r27["maker_primary"], r27b["maker_primary"]
    raw_r = [p["ret"] for p in pos27]
    m27, te27 = clustered_t(raw_r, [p["ev"] for p in pos27])
    _, td27 = clustered_t(raw_r, [p["D"] for p in pos27])
    pnl27 = sum(p["pnl"] for p in pos27)
    by_ev = defaultdict(float)
    for p in pos27:
        by_ev[p["ev"]] += p["pnl"]
    rows = [
        ("Positions (banked)", "104", mp["n"], mpb["n"], len(pos27)),
        ("Raw fills before the bank", "106 (results.json only)", mp["raw_fills"], mpb["raw_fills"], len(raw27)),
        ("Events / dates", "73 / 18", f"{mp['events']} / {mp['days']}", f"{mpb['events']} / {mpb['days']}",
         f"{len(by_ev)} / {len({p['D'] for p in pos27})}"),
        ("P&L $", "10.48", mp["pnl_usd"], mpb["pnl_usd"], pnl27),
        ("Net per dollar (mean of fills)", "+0.124%", mp["net_per_usd"], mpb["net_per_usd"], m27),
        ("t by event / by date", "12.48 / 13.03", f"{mp['t_event']} / {mp['t_date']}",
         f"{mpb['t_event']} / {mpb['t_date']}", f"{te27:.4f} / {td27:.4f}"),
        ("% a month on $1,000", "+1.50%", mp["monthly_pct_on_1000"], mpb["monthly_pct_on_1000"],
         pnl27 / 1000 / 21 * 30 * 100),
        ("% a month w/o best event", "+1.35%", mp["monthly_pct_wo_best_event"], mpb["monthly_pct_wo_best_event"],
         (pnl27 - max(by_ev.values())) / 1000 / 21 * 30 * 100),
        ("Shares", "8,160", mp["shares"], mpb["shares"], sum(p["shares"] for p in pos27)),
        ("Fills cut or skipped by the bank", "3", mp["fills_cut_or_skipped_by_bank"],
         mpb["fills_cut_or_skipped_by_bank"], o27["bank"]["fills_cut_or_skipped_by_bank"]),
        ("Ruled-out buckets / events", "5,746 / 1,008", f"{r27['_design']['ruled_out_buckets_primary']} / "
         f"{r27['_design']['events']}", f"{r27b['_design']['ruled_out_buckets_primary']} / {r27b['_design']['events']}",
         f"{len(o27['dead'])} / {o27['events']}"),
        ("Stress fills / P&L $", "30 / 3.11", f"{r27['maker_stress']['n']} / {r27['maker_stress']['pnl_usd']}",
         f"{r27b['maker_stress']['n']} / {r27b['maker_stress']['pnl_usd']}", "(not recomputed)"),
    ]
    w("| Quantity | RESULT.md | lab results.json | rebuilt results.json | recomputed from rebuilt positions |")
    w("|---|---|---|---|---|")
    for a, b, c_, d_, e_ in rows:
        w(f"| {a} | {b} | {c_} | {d_} | {e_ if isinstance(e_, str) else f(e_, 6)} |")
    w("")
    J["recon27"] = {"lab": mp, "rebuilt": mpb}

    # 33
    w("### 33: from `work/positions-primary.json.gz` (on disk)")
    w("`extract33.py` also re-ran the screen's own replay on its committed `work/` downloads: "
      f"{o33['n_pos']} positions, identical to the file (`replay_equals_disk_positions` = "
      f"{o33['replay_equals_disk_positions']}).")
    w("")
    p33 = r33["primary"]
    k33 = metrics(pos33, 1000.0, 33)
    rows = [
        ("Positions", "159", p33["n"], k33["n"]),
        ("P&L $", "+6.55", p33["pnl_usd"], k33["pnl"]),
        ("Dollars filled", "2,197.60", p33["dollars"], k33["cost"]),
        ("Net per dollar", "+0.298%", p33["net_per_usd"], k33["net_per_usd"]),
        ("t by event / by date", "∞ / ∞", f"{p33['t_event']} / {p33['t_date']}", f"{f(k33['t_event'])} / {f(k33['t_date'])}"),
        ("t of daily bank P&L", "5.02", p33["t_daily_bank"], k33["t_daily_bank"]),
        ("% a month on $1,000", "+0.73%", p33["monthly_pct_on_1000"], k33["pct_month"]),
        ("% a month w/o best event / city", "+0.65% / +0.65%",
         f"{p33['monthly_pct_wo_best_event']} / {p33['monthly_pct_wo_best_city']}",
         f"{k33['pct_wo_best_event']:.6f} / {k33['pct_wo_best_city']:.6f}"),
    ]
    w("| Quantity | RESULT.md | results.json | recomputed |")
    w("|---|---|---|---|")
    for a, b, c_, d_ in rows:
        w(f"| {a} | {b} | {c_} | {d_ if isinstance(d_, str) else f(d_, 6)} |")
    w("")

    # 41
    w("### 41: from `units.json.gz` (on disk; P&L per row is rounded to 0.001 there)")
    m41 = r41["main"]
    k41 = metrics(pos41, 1000.0, 41)
    by_d = defaultdict(float)
    for p in pos41:
        by_d[p["D"]] += p["pnl"]
    tpos41 = tstat([p["pnl"] for p in pos41])
    pnl_re41 = sum(p["pnl_re"] for p in pos41)
    ok_ev = [r for r in ev41 if r.get("ev_usd") is not None]
    rows = [
        ("Positions / dates / wins", "186 / 100 / 108", f"{m41['positions']} / {m41['dates']} / {m41['wins']}",
         f"{len(pos41)} / {len(by_d)} / {sum(p['win'] for p in pos41)}"),
        ("Mean entry", "48.1¢", m41["mean_entry"], statistics.mean(p["ask"] for p in pos41)),
        ("P&L $ (sum of rounded rows)", "+1,169.91", m41["pnl"], k41["pnl"]),
        ("P&L $ recomputed from ask and win", "", "", pnl_re41),
        ("Stress P&L $", "", m41["pnl_stress"], sum(p["pnl_s"] for p in pos41)),
        ("Net per dollar (P&L ÷ $25 × n)", "+25.2%", m41["per_usd"], k41["net_per_usd"]),
        ("t by date / by position", "2.38 / 2.49", f"{m41['t_by_date']} / {m41['t_by_position']}",
         f"{k41['t_unit']:.6f} / {tpos41:.6f}"),
        ("% a month on $1,000", "+14.8%", m41["monthly"] * 100, k41["pct_month"]),
        ("% a month w/o best date / ticker", "+12.2% / +11.8%",
         f"{m41['monthly_wo_best_date'] * 100} / {m41['monthly_wo_best_ticker'] * 100}",
         f"{k41['pct_wo_best_unit']:.6f} / {k41['pct_wo_best_ticker']:.6f}"),
        ("Median taker-buy $ that set the ask", "$6.68", r41["info"]["evidence_usd_median"],
         pctl([r["ev_usd"] for r in ok_ev], 50) if ok_ev else None),
        ("Asks reproduced from the re-fetched tape and midpoints", "", "",
         f"{sum(1 for r in ev41 if r.get('ask_match'))} of {len(ev41)}"),
    ]
    w("| Quantity | RESULT.md | results.json | recomputed |")
    w("|---|---|---|---|")
    for a, b, c_, d_ in rows:
        w(f"| {a} | {b} | {c_} | {d_ if isinstance(d_, str) else f(d_, 6)} |")
    w("")
    # 43
    w("### 43: from `units.json.gz` (on disk; shares and P&L per row rounded to 0.001 there)")
    m43 = r43["main"]
    k43 = metrics(pos43, 1000.0, 43)
    by_m43 = defaultdict(float)
    for p in pos43:
        by_m43[p["cid12"]] += p["pnl"]
    rows = [
        ("Fills / filled markets / dates", "505 / 331 / 129", f"{m43['fills']} / {m43['filled_markets']} / {m43['dates']}",
         f"{len(pos43)} / {len(by_m43)} / {k43['dates']}"),
        ("Cost $", "8,389", m43["cost_usd"], k43["cost"]),
        ("P&L $ (sum of rounded rows)", "+899.57", m43["pnl"], k43["pnl"]),
        ("P&L $ recomputed from shares, bid, win", "", "", sum(p["pnl_re"] for p in pos43)),
        ("Net per dollar", "+10.7%", m43["per_usd"], k43["net_per_usd"]),
        ("t by date / by market", "0.84 / 1.20", f"{m43['t_by_date']} / {m43['t_by_market']}",
         f"{k43['t_unit']:.6f} / {tstat(list(by_m43.values())):.6f}"),
        ("% a month on $1,000", "+11.4%", m43["monthly"] * 100, k43["pct_month"]),
        ("% a month w/o best date / ticker", "+3.9% / +7.2%",
         f"{m43['monthly_wo_best_date'] * 100} / {m43['monthly_wo_best_ticker'] * 100}",
         f"{k43['pct_wo_best_unit']:.6f} / {k43['pct_wo_best_ticker']:.6f}"),
        ("Median fill $", "$7.80", m43["median_fill_usd"], pctl([p["cost"] for p in pos43], 50)),
        ("Per-date Sharpe", "0.074", m43["per_date_sharpe"],
         statistics.mean(metrics_dates(pos43).values()) / statistics.stdev(metrics_dates(pos43).values())),
    ]
    w("| Quantity | RESULT.md | results.json | recomputed |")
    w("|---|---|---|---|")
    for a, b, c_, d_ in rows:
        w(f"| {a} | {b} | {c_} | {d_ if isinstance(d_, str) else f(d_, 6)} |")
    w("")

    # ------------------------------------------------ item 2
    w("## 2. Capital at work (`analyze.py: capital_table`, `concurrency`)")
    w("")
    w("| Strategy | Positions | Resolution | Max $ | P99 $ | P95 $ | P90 $ | Median $ | Time-weighted mean $ | "
      "Mean $ newly deployed a calendar day | … a day with entries (days) | Median / max hold, h |")
    w("|---|---|---|---|---|---|---|---|---|---|---|---|")
    caps = {}
    for sid, pos in ((27, raw27), (33, pos33), (41, pos41), (43, pos43)):
        for key, lab in (("t_out", "closed"), ("t_out_alt", "endDate")):
            if sid in (27, 33) and key == "t_out_alt":
                continue
            ct = capital_table(pos, CFG[sid], key)
            if key == "t_out":
                caps[sid] = ct
            J[f"capital{sid}_{lab}"] = ct
            w(f"| {sid} | {ct['n']} | {lab} | {f(ct['max'])} | {f(ct['p99'])} | {f(ct['p95'])} | {f(ct['p90'])} | "
              f"{f(ct['median'])} | {f(ct['time_weighted_mean'])} | {f(ct['daily_new_window'])} | "
              f"{f(ct['daily_new_entry_days'])} ({ct['entry_days']}) | {f(ct['hold_h_median'], 1)} / {f(ct['hold_h_max'], 1)} |")
    ct27b = capital_table(pos27, CFG[27])
    w(f"| 27 (banked file) | {ct27b['n']} | closed | {f(ct27b['max'])} | {f(ct27b['p99'])} | {f(ct27b['p95'])} | "
      f"{f(ct27b['p90'])} | {f(ct27b['median'])} | {f(ct27b['time_weighted_mean'])} | {f(ct27b['daily_new_window'])} | "
      f"{f(ct27b['daily_new_entry_days'])} ({ct27b['entry_days']}) | {f(ct27b['hold_h_median'], 1)} / "
      f"{f(ct27b['hold_h_max'], 1)} |")
    w("")
    w("Calendar days: 27 21 (D 11-01..11-21), 33 27 (10-29..11-24), 41 and 43 241 (04-01..11-27). "
      "Time-weighted mean = Σ cost × hold ÷ window length. 43's screen ran its $1,000 bank with `endDate` as the "
      f"release time; the maximum under that convention is ${J['capital43_endDate']['max']:,.2f} < $1,000, so its bank "
      "skipped no fill (its `bank` skips only when nothing is free).")
    w("")

    # ------------------------------------------------ item 3
    w("## 3. Return on a right-sized bank (`analyze.py: replay`, `metrics`)")
    w("")
    w("Positions replayed in entry-time order (ties by id); a position whose cost does not fit in B minus the money "
      "open at its entry is skipped whole; money returns at `closed`. Protocol units: 27 a fill's net per dollar, t = "
      "min(t clustered by event, by date); 33 the same unit (every fill has the same return, so t is infinite; the "
      "protocol's third t, of daily bank P&L over all 27 dates, is shown); 41 and 43 the target date's P&L, t = mean ÷ "
      "sd × √n over dates with positions.")
    w("")
    J["replays"] = {}
    for sid, pos in ((27, raw27), (33, pos33), (41, pos41), (43, pos43)):
        ct = caps[sid]
        banks = [("max", ct["max"]), ("P99", ct["p99"]), ("P95", ct["p95"]), ("P90", ct["p90"]), ("$1,000", 1000.0)]
        if sid in (41, 43):
            banks.append(("P95, endDate convention", J[f"capital{sid}_endDate"]["p95"]))
        w(f"**{sid}**")
        w("")
        if CFG[sid]["unit"] == "fill":
            w("| Bank | B $ | Kept | Skipped | P&L $ | P&L $ a month | % a month on B | t (protocol) | t of daily bank P&L "
              "| % a month w/o best fill | % a month w/o best event (protocol gate) |")
            w("|---|---|---|---|---|---|---|---|---|---|---|")
        else:
            w("| Bank | B $ | Kept | Skipped | P&L $ | P&L $ a month | % a month on B | t by date | Dates | "
              "% a month w/o best date | % a month w/o best ticker (protocol gate) |")
            w("|---|---|---|---|---|---|---|---|---|---|---|")
        J["replays"][sid] = {}
        for lab, B in banks:
            kept, sk = replay(pos, B, "t_out_alt" if "endDate" in lab else "t_out")
            k = metrics(kept, B, sid)
            J["replays"][sid][lab] = {"B": B, "skipped": len(sk), **k}
            if CFG[sid]["unit"] == "fill":
                w(f"| {lab} | {f(B)} | {k['n']} | {len(sk)} | {f(k['pnl'], 3)} | {f(k['pnl_month'], 2)} | "
                  f"{f(k['pct_month'], 3)} | {f(k['t_unit'])} | {f(k['t_daily_bank'])} | {f(k['pct_wo_best_unit'], 3)} | "
                  f"{f(k['pct_wo_best_event'], 3)} |")
            else:
                w(f"| {lab} | {f(B)} | {k['n']} | {len(sk)} | {f(k['pnl'], 2)} | {f(k['pnl_month'], 2)} | "
                  f"{f(k['pct_month'], 2)} | {f(k['t_unit'], 3)} | {k['dates']} | {f(k['pct_wo_best_unit'], 2)} | "
                  f"{f(k['pct_wo_best_ticker'], 2)} |")
        w("")
    w("- The $1,000 row for 27 differs from the screen's own bank, which cut the fill that did not fit to the money "
      "left instead of skipping it, and skipped only when under $0.01 was free.")
    w("- Skipping is path-dependent and which positions fall out decides the P&L: 41's P99 replay skips one position, "
      "a +$112.86 GOOGL winner (D 08-04); its P95 replay skips that one plus three −$25 losers and two small winners, "
      "so it earns more than the P99 bank. Each row is one greedy replay in time order, not an optimum.")
    w("- On a bank sized to the history's own peak, the % a month uses capital the strategy needed only at its busiest "
      "moment of this sample; a forward period with more simultaneous signals would skip positions or need more.")
    w("")

    # ------------------------------------------------ item 4
    w("## 4. Dollars and size evidence (`analyze.py: main`, item 4)")
    w("")
    w("| Strategy | P&L $ a month at the protocol's stake ($1,000 bank, screen's positions) | Size evidence | "
      "P&L $ a month with each stake capped at its evidence |")
    w("|---|---|---|---|")
    # 27
    q_bound = sum(1 for p in raw27 if p["shares"] < (p["q"] or 0) - 1e-6)
    c27 = [p["cost"] for p in raw27]
    w(f"| 27 | {f(sum(p['pnl'] for p in pos27) * CFG[27]['month_mult'], 3)} | Each fill is min(shares left of the "
      f"100-share cap, the trade-through shares q in its 6-h window). Fill $: median {f(pctl(c27, 50))}, quartiles "
      f"{f(pctl(c27, 25))}-{f(pctl(c27, 75))}, max {f(max(c27))}; fills where the cap (not q) bound: {q_bound} of "
      f"{len(raw27)}; q: median {f(pctl([p['q'] for p in raw27], 50), 1)} shares | Same as the protocol: every fill "
      f"is already capped at its evidence |")
    # 33
    e33 = o33["evidence"]
    c33 = [p["cost"] for p in pos33]
    ev33 = [x["ev_size_shares"] * x["ev_price"] for x in e33 if x["ev_price"] is not None]
    w(f"| 33 | {f(sum(p['pnl'] for p in pos33) * CFG[33]['month_mult'], 3)} | Each fill is half (φ = 0.5) of one taker "
      f"NO buy at ≤ 99.7¢, up to $50 a bucket. Fill $: median {f(pctl(c33, 50))}, quartiles {f(pctl(c33, 25))}-"
      f"{f(pctl(c33, 75))}, max {f(max(c33))}; the evidencing taker buy (where φ × size set the fill, "
      f"{len(ev33)} fills): median ${f(pctl(ev33, 50))}, quartiles ${f(pctl(ev33, 25))}-${f(pctl(ev33, 75))}; "
      f"fills where the $50 cap bound: {sum(1 for x in e33 if x['cap_bound'])} of {len(e33)} | Same as the "
      f"protocol: every fill is already ≤ half its evidence |")
    # 41
    evs = [r["ev_usd"] for r in ev41 if r.get("ev_usd") is not None]
    hr = [r["hour_usd"] for r in ev41 if r.get("hour_usd") is not None]
    byk = {(r["cid12"], r["ts"]): r for r in ev41}
    pnl_cap = sum(p["pnl"] * min(25.0, byk[(p["cid12"], p["t_in"])]["ev_usd"]) / 25.0 for p in pos41
                  if byk.get((p["cid12"], p["t_in"]), {}).get("ev_usd") is not None)
    pnl_caph = sum(p["pnl"] * min(25.0, byk[(p["cid12"], p["t_in"])]["hour_usd"]) / 25.0 for p in pos41
                   if byk.get((p["cid12"], p["t_in"]), {}).get("hour_usd") is not None)
    n_cov = sum(1 for p in pos41 if byk.get((p["cid12"], p["t_in"]), {}).get("ev_usd") is not None)
    stake_cap = sum(min(25.0, byk[(p["cid12"], p["t_in"])]["ev_usd"]) for p in pos41
                    if byk.get((p["cid12"], p["t_in"]), {}).get("ev_usd") is not None)
    J["ev41"] = {"n": len(evs), "median": pctl(evs, 50), "q1": pctl(evs, 25), "q3": pctl(evs, 75),
                 "share_ge_25": sum(1 for x in evs if x >= 25) / len(evs) if evs else None,
                 "pnl_month_capped": pnl_cap * CFG[41]["month_mult"], "pnl_month_capped_hour": pnl_caph * CFG[41]["month_mult"],
                 "stake_total_capped": stake_cap}
    w(f"| 41 | {f(sum(p['pnl'] for p in pos41) * CFG[41]['month_mult'])} | The latest taker buy of the side in the "
      f"hour before `ts` (price × size, the screen's `ev_usd`), re-fetched for {len(evs)} of {len(pos41)} entries: "
      f"median ${f(pctl(evs, 50))}, quartiles ${f(pctl(evs, 25))}-${f(pctl(evs, 75))}, mean ${f(statistics.mean(evs))}, "
      f"max ${f(max(evs))}; at least $25 in {sum(1 for x in evs if x >= 25)} of {len(evs)} "
      f"({f(100 * sum(1 for x in evs if x >= 25) / len(evs), 1)}%). All taker buys of that side in the hour: median "
      f"${f(pctl(hr, 50))}, ≥ $25 in {sum(1 for x in hr if x >= 25)} | {f(pnl_cap * CFG[41]['month_mult'])} "
      f"(stake min($25, that buy); {n_cov} entries; total stake ${f(stake_cap)} against ${f(25 * len(pos41))}); "
      f"{f(pnl_caph * CFG[41]['month_mult'])} if capped at the hour's taker buys |")
    sb = defaultdict(list)
    for p in pos41:
        r = byk.get((p["cid12"], p["t_in"]), {})
        if r.get("set_by"):
            sb[r["set_by"]].append(p["pnl"])
    note41 = "; ".join(f"{k}: {len(v)} entries, {100 * sum(v) / (25 * len(v)):+.1f}% a dollar" for k, v in sorted(sb.items()))
    # 41 with each stake capped at its evidence: capital and return on that capital
    capped = []
    for p in pos41:
        r = byk.get((p["cid12"], p["t_in"]), {})
        if r.get("ev_usd") is None:
            continue
        k = min(25.0, r["ev_usd"]) / 25.0
        capped.append({**p, "cost": p["cost"] * k, "pnl": p["pnl"] * k, "stake": 25.0 * k})
    ctc = capital_table(capped, CFG[41])
    kc, skc = replay(capped, ctc["p95"])
    mc = metrics(kc, ctc["p95"], 41)
    J["ev41"]["capped_capital"] = ctc
    J["ev41"]["capped_p95_replay"] = {"skipped": len(skc), **mc}
    note41b = (f"41 with each stake capped at min($25, the evidencing buy): concurrent capital max ${ctc['max']:,.2f}, "
               f"P95 ${ctc['p95']:,.2f}, median ${ctc['median']:,.2f}; replayed on a P95 bank: {len(skc)} skipped, "
               f"${mc['pnl_month']:,.2f} a month, {mc['pct_month']:,.2f}% a month on ${ctc['p95']:,.2f}, t by date "
               f"{mc['t_unit']:.3f}.")
    # 43
    cum = defaultdict(float)
    cap_bound43 = 0
    for p in sorted(pos43, key=lambda x: (x["t_in"], x["id"])):
        cum[p["cid12"]] += p["cost"]
        if cum[p["cid12"]] >= 50.0 - 0.01:
            cap_bound43 += 1
    c43 = [p["cost"] for p in pos43]
    mk43 = list(cum.values())
    w(f"| 43 | {f(sum(p['pnl'] for p in pos43) * CFG[43]['month_mult'])} | Each fill is min($50 left in the market ÷ bid, "
      f"the trade-through shares in its hour). Fill $: median {f(pctl(c43, 50))}, quartiles {f(pctl(c43, 25))}-"
      f"{f(pctl(c43, 75))}, max {f(max(c43))}; fills after which the market's $50 cap was used (within 1¢): "
      f"{cap_bound43} of {len(pos43)}; $ filled a market: median {f(pctl(mk43, 50))}, markets reaching the cap "
      f"{sum(1 for v in mk43 if v >= 49.99)} of {len(mk43)} | Same as the protocol: every fill is already capped at "
      f"its evidence |")
    w("")
    w(f"- 41, how each ask was set (recomputed exactly as `build` does from the re-fetched tape and midpoints): "
      f"{note41}. Where the midpoint floor set the ask, the evidencing taker buy was at a lower price than the ask "
      "paid, so no trade at the ask itself is evidenced.")
    w(f"- {note41b}")
    w("- 27 and 43 fills that used up their cap are those where more size traded through than the cap allowed; the "
      "data do not say how much of that extra size a larger order would have taken.")
    w("")

    # ------------------------------------------------ item 5
    w("## 5. Stability (`analyze.py: stability`; positions of the screens' own $1,000 runs)")
    w("")
    J["stability"] = {}
    for sid, pos in ((27, pos27), (33, pos33), (41, pos41), (43, pos43)):
        st = stability(pos, sid)
        J["stability"][sid] = st
        w(f"**{sid}** (by month of the target date D)")
        w("")
        w("| Month | Positions | Cost $ | P&L $ |")
        w("|---|---|---|---|")
        for k, (n, pnl, cost) in st["by_month"].items():
            w(f"| {k} | {n} | {f(cost)} | {f(pnl, 3)} |")
        w("")
        extra = ""
        if sid in (27, 33):
            extra = "; by ISO week of D: " + ", ".join(f"{k} {n} / ${v:.3f}" for k, (n, v) in st["by_week"].items())
        big = (f"largest single loss −${-st['largest_loss']:.3f}" if st["largest_loss"] < 0 else
               f"no loss (smallest P&L +${st['largest_loss']:.5f})")
        w(f"Worst month {st['worst_month'][0]} (P&L {st['worst_month'][1][1]:+.3f} $); longest run of losing units "
          f"({st['unit_label']}): {st['longest_losing_units']} (losing units {st['losing_units']} of {st['n_units']}); "
          f"losing positions {st['losing_positions']} of {len(pos)}; {big}; "
          f"longest run of losing positions in entry order {st['longest_losing_positions']}{extra}.")
        w("")

    # ------------------------------------------------ item 6
    w("## 6. Forward power (`analyze.py: power`; units = (2.84 × sd ÷ mean)², sd with n − 1)")
    w("")
    w("| Strategy | Case | Unit | Units in history | Mean | sd | Units needed | Units a calendar day | Calendar days "
      "needed | Information: daily bank P&L over all window days, days needed |")
    w("|---|---|---|---|---|---|---|---|---|---|")
    J["power"] = {}
    for sid, pos_a, pos_raw in ((27, pos27, raw27), (33, pos33, pos33), (41, pos41, pos41), (43, pos43, pos43)):
        pa = power(pos_a, sid, 1000.0)
        B95 = caps[sid]["p95"]
        kept, _ = replay(pos_raw, B95)
        pb = power(kept, sid, B95)
        J["power"][sid] = {"a": pa, "b": pb, "B95": B95}
        for lab, pw in (("(a) protocol stake, $1,000", pa), (f"(b) P95 bank ${B95:,.2f}", pb)):
            w(f"| {sid} | {lab} | {pw['label']} | {pw['n_hist']} | {f(pw['mean'], 6)} | {f(pw['sd'], 6)} | "
              f"{f(pw['units'], 1)} | {f(pw['rate_per_day'], 4)} | {f(pw['days'], 1)} | "
              f"{f(pw['daily_bank']['days'], 1)} |")
    w("")
    w("For 33 every fill returned exactly the same net per dollar, so sd = 0 and the protocol's unit needs 0 units "
      "(any one fill 'confirms' it); the daily bank P&L column is the only finite power figure for it.")
    w("")

    # ------------------------------------------------ supplementary
    w("## Supplementary: money held by resting orders (not asked; affects the bank a maker rule needs)")
    w("")
    d33 = [(x["t0"], x["closed"], 50.0) for x in o33["dead_buckets"]]
    s33 = reserved(d33)
    d27 = [(x["first_T"], x["closed"], 100 * 0.999) for x in o27["dead"] if x["first_T"] < x["closed"]]
    s27 = reserved(d27)
    J["reserved"] = {"27": s27, "33": s33}
    w("Items 2-3 count only filled positions. 27, 33 and 43 are maker rules: their orders rest before they fill. "
      "Assumption, unverified in this run (docs.polymarket.com could not be fetched): Polymarket's CLOB sizes a new "
      "order against the balance minus the unfilled part of open orders, so a live bot would need this money too.")
    w("")
    pm27 = sum(p["pnl"] for p in pos27) * CFG[27]["month_mult"]
    pm33 = sum(p["pnl"] for p in pos33) * CFG[33]["month_mult"]
    w("| Strategy | Orders | Concurrent $ at order start: max | P95 | Median | Protocol P&L $ a month ÷ max, % | How computed |")
    w("|---|---|---|---|---|---|---|")
    w(f"| 27 | {s27['n']} | {f(s27['max'])} | {f(s27['p95'])} | {f(s27['median'])} | "
      f"{f(100 * pm27 / s27['max'], 3)} (on an upper bound of the need) | Upper bound: a NO bid of 100 × "
      f"(1 − 0.001) = $99.90 from the first 6-hour decision time after each ruling-out to the close, for every "
      f"ruled-out bucket (an order needs a midpoint ≤ 60 min old, which was not checked for all buckets) |")
    w(f"| 33 | {s33['n']} | {f(s33['max'])} | {f(s33['p95'])} | {f(s33['median'])} | {f(100 * pm33 / s33['max'], 3)} "
      f"| Exact under the protocol: a "
      f"$50 NO bid at 99.7¢ from T0 = receipt + 60 s to the close, on each of the {len(o33['dead_buckets'])} ruled-out "
      f"buckets (filled or not, the $50 stays committed to the close) |")
    i43 = r43["info"]
    w(f"| 43 | {i43['bids']} hourly bids | not on disk | | | | Each bid rests ≤ 1 h for ≤ $50; the bid-level records "
      f"(midpoints, tapes, perps under `logs/`) are not on this Mac. Bound from results.json: {i43['bids']} bids × "
      f"≤ $50 × ≤ 1 h over the window |")
    w("")
    w("## Files (this folder)")
    w("- `rebuild27.py` → `rebuild27/` (27's downloads and its own `sim` output, `rebuild27/results.json`, identical "
      "to the lab's results.json in every field except the protocol-hash log); `extract27.py` → `out27.json`.")
    w("- `extract33.py` → `out33.json` (33's replay from its committed `work/`, evidence rows, ruled-out bucket windows).")
    w("- `fetch41.py` → `rebuild41/poly/` (41's tapes and midpoints for the 186 position markets) and `out41.json`.")
    w("- `analyze.py` → `capital.md`, `capital.json` (every number above, unrounded).")
    w("")
    (HERE / "capital.md").write_text("\n".join(md) + "\n")
    (HERE / "capital.json").write_text(json.dumps(J, indent=1, default=str))
    print("\n".join(md))


def metrics_dates(pos):
    by_d = defaultdict(float)
    for p in pos:
        by_d[p["D"]] += p["pnl"]
    return by_d


if __name__ == "__main__":
    main()
