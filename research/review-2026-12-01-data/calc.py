"""Review calculations (step 3). Reads the autopsy rows, writes calc_results.json and prints a table.

Method, per row that has a monthly bank return m (% a month) and a t over n independent units:
  SE of the monthly return        se = |m / t|
  noncentrality at the bar        ncp = BAR / se          (a true effect of exactly +5% a month)
  power at the row's own luck bar = share of 10,000 simulated t-statistics (noncentral t, n-1 df) >= bar_t
  funnel power                    = power(screen) * power(forward stage)^2, forward ncp scaled by sqrt(stage_days / period_days), bar 2.0
  upper 95% bound                 = m + t_quantile(0.95, n-1) * se ; "bar excluded" when it is below +5
Rows without m: if the per-unit net and its t are known and the upper 95% bound of the per-unit net is below 0,
the bar (which is positive) is excluded; otherwise "no data for the calculation".
"""
import glob
import json
import math
import os
import random
import sys

BAR = 5.0          # % a month, charter "Pass" condition 1
FWD_BAR_T = 2.0    # charter: max(2.0, sqrt(2 ln N)); N = 2 registered experiments -> 2.0
RUNS = 10_000
random.seed(20261201)

here = os.path.dirname(os.path.abspath(__file__))
rows = []
for f in sorted(glob.glob(os.path.join(here, "autopsy*.json"))):
    rows.extend(json.load(open(f)))
rows.sort(key=lambda r: r["n"])


def sim_power(ncp, df, bar, runs=RUNS):
    """Share of noncentral-t draws at or above `bar`: T = (Z + ncp) / sqrt(V / df)."""
    if df < 1:
        return None
    hits = 0
    for _ in range(runs):
        z = random.gauss(0.0, 1.0)
        v = random.gammavariate(df / 2.0, 2.0)
        if (z + ncp) / math.sqrt(v / df) >= bar:
            hits += 1
    return hits / runs


def t_pdf(x, df):
    return math.exp(math.lgamma((df + 1) / 2) - math.lgamma(df / 2)) / math.sqrt(df * math.pi) * (1 + x * x / df) ** (-(df + 1) / 2)


def t_sf(x, df):
    """P(T > x) for central t, Simpson integration."""
    if df > 200:
        return 0.5 * math.erfc(x / math.sqrt(2))
    lo, hi, steps = x, x + 60.0, 6000
    h = (hi - lo) / steps
    s = t_pdf(lo, df) + t_pdf(hi, df)
    for i in range(1, steps):
        s += (4 if i % 2 else 2) * t_pdf(lo + i * h, df)
    return max(0.0, min(1.0, s * h / 3))


def t_q95(df):
    lo, hi = 0.0, 50.0
    for _ in range(60):
        mid = (lo + hi) / 2
        if t_sf(mid, df) > 0.05:
            lo = mid
        else:
            hi = mid
    return (lo + hi) / 2


def num(x):
    return x if isinstance(x, (int, float)) and not isinstance(x, bool) else None


out = []
for r in rows:
    n_units = num((r.get("units") or {}).get("n"))
    netp = r.get("net_primary") or {}
    t = num(netp.get("t"))
    mean_unit = num(netp.get("value"))
    m = num((r.get("bank_monthly_pct") or {}).get("primary"))
    bar_t = num(r.get("bar_t"))
    months = num(r.get("months"))
    rec = {"n": r["n"], "name": r.get("name"), "tested_how": r.get("tested_how"), "class_plain": r.get("class_plain"),
           "death_cause_checked": r.get("death_cause_checked"), "units": n_units, "t": t, "bank_monthly_pct": m,
           "bar_t": bar_t, "months": months, "net_per_unit": mean_unit}
    df = (n_units - 1) if n_units and n_units > 1 else None
    if m is not None and t not in (None, 0) and df and (m * t) > 0:
        se = abs(m / t)
        ncp = BAR / se
        b = bar_t if bar_t is not None else 2.0
        rec.update({
            "se_monthly_pct": round(se, 3),
            "ncp_at_bar": round(ncp, 3),
            "power_own_bar": sim_power(ncp, df, b),
            "power_at_t2": sim_power(ncp, df, 2.0),
            "upper95_monthly_pct": round(m + t_q95(df) * se, 2),
            "lower95_monthly_pct": round(m - t_q95(df) * se, 2),
        })
        if months:
            period_days = months * 30.44
            for stage in (21, 42):
                scale = math.sqrt(stage / period_days)
                df_f = max(1, int(round(n_units * stage / period_days)) - 1)
                pf = sim_power(ncp * scale, df_f, FWD_BAR_T)
                rec[f"power_forward_{stage}d"] = pf
                rec[f"funnel_power_{stage}d"] = round(rec["power_own_bar"] * pf * pf, 4)
        up = rec["upper95_monthly_pct"]
        lo = rec["lower95_monthly_pct"]
        if up < BAR:
            rec["bar_verdict"] = "bar excluded (real answer: below the bar)"
        elif lo > BAR:
            rec["bar_verdict"] = "above the bar with 95% confidence"
        else:
            rec["bar_verdict"] = "bar inside the interval (no answer at the bar)"
        rec["calc"] = "monthly"
    elif mean_unit is not None and t not in (None, 0) and df and (mean_unit * t) > 0:
        se_u = abs(mean_unit / t)
        up_u = mean_unit + t_q95(df) * se_u
        rec["upper95_per_unit"] = round(up_u, 3)
        if up_u < 0:
            rec["bar_verdict"] = "bar excluded (net per unit significantly below zero)"
            rec["calc"] = "per-unit sign only"
        else:
            rec["bar_verdict"] = "no data for the calculation (no monthly bank return)"
            rec["calc"] = "none"
    else:
        rec["bar_verdict"] = "no data for the calculation"
        rec["calc"] = "none"
    # one-sided p for the Benjamini-Hochberg comparison
    if t is not None and df:
        rec["p_one_sided"] = t_sf(t, df)
    out.append(rec)

# Benjamini-Hochberg at 10% over the dev screens that have a t
screens = [x for x in out if x["tested_how"] == "dev screen (history)"]
with_p = sorted([x for x in screens if "p_one_sided" in x], key=lambda x: x["p_one_sided"])
mtests = len(screens)
k_max = 0
for i, x in enumerate(with_p, start=1):
    if x["p_one_sided"] <= 0.10 * i / mtests:
        k_max = i
bh_pass = [x["n"] for x in with_p[:k_max]]
lab_pass = [x["n"] for x in screens if x["t"] is not None and x["bar_t"] is not None and x["t"] >= x["bar_t"]]
t2_pass = [x["n"] for x in screens if x["t"] is not None and x["t"] >= 2.0]

summary = {
    "rows": len(out),
    "dev_screens": mtests,
    "screens_with_power_calc": sum(1 for x in screens if x.get("calc") == "monthly"),
    "screens_no_data": sum(1 for x in screens if x.get("calc") == "none"),
    "bh_10pct_luck_pass": bh_pass,
    "lab_rule_luck_pass": lab_pass,
    "fixed_t2_luck_pass": t2_pass,
}
pw = sorted(x["power_own_bar"] for x in screens if x.get("power_own_bar") is not None)
if pw:
    mid = len(pw) // 2
    summary["median_power_own_bar"] = pw[mid] if len(pw) % 2 else (pw[mid - 1] + pw[mid]) / 2
    summary["screens_power_ge_80"] = sum(1 for p in pw if p >= 0.8)
    summary["screens_power_lt_50"] = sum(1 for p in pw if p < 0.5)
json.dump({"summary": summary, "rows": out}, open(os.path.join(here, "calc_results.json"), "w"), indent=1)

hdr = f"{'#':>3} {'units':>6} {'t':>6} {'bar':>5} {'%/mo':>7} {'SE':>6} {'pow@bar':>8} {'fwd21':>6} {'fwd42':>6} {'funnel42':>8} {'up95':>7}  verdict"
print(hdr)
for x in out:
    f = lambda v, w, d=2: (f"{v:>{w}.{d}f}" if isinstance(v, (int, float)) else f"{'-':>{w}}")
    print(f"{x['n']:>3} {f(x['units'], 6, 0)} {f(x['t'], 6)} {f(x['bar_t'], 5)} {f(x['bank_monthly_pct'], 7)} {f(x.get('se_monthly_pct'), 6)} {f(x.get('power_own_bar'), 8, 3)} {f(x.get('power_forward_21d'), 6, 3)} {f(x.get('power_forward_42d'), 6, 3)} {f(x.get('funnel_power_42d'), 8, 4)} {f(x.get('upper95_monthly_pct'), 7)}  {x['bar_verdict']}")
print(json.dumps(summary, indent=1))
