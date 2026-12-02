"""Power arithmetic for the measurement of strategy 41 at the recorded ask (lead directive 2026-12-01, item 1.4).

Reads only screen 25's stored results (screens/2026-11-28-stock-binaries/units.json.gz and results.json): no price, no
book, no outcome is fetched. Computes the smallest number of fills per trading day at which a 180-day stage holds the
units that the charter's Length rule needs, with target dates as units:

    units needed = ((luck bar + 0.84) x sd(date P&L) / mean(date P&L))^2   at stress costs

The date P&L is the sum of the positions filled on that date. Per position: mean mu and sd s of screen 25's stress P&L
($25 stake); rho is the correlation of two positions inside one date (one-way ANOVA intraclass correlation, floored at 0).
Two models of how many fills a date holds, at an average of k fills per trading day:
  A  exactly k on every trading date:   var = k s^2 (1 + (k - 1) rho), mean = k mu, units available = D
  B  Poisson(k) fills a date, t over dates with a position (as screen 25 computed t):
       units available = D (1 - e^-k); per such date E[N], E[N(N-1)], var(N) conditional on N >= 1;
       var(S) = s^2 E[N] + rho s^2 E[N(N-1)] + mu^2 var(N), mean(S) = mu E[N]
D = NYSE trading days in a 180-day stage starting 2026-12-18 (the day after the earliest possible end of the
measurement). The gate is the larger of the two k, rounded up to two decimals.

Run: .venv/bin/python -I lab/tick.py --run screens 2026-12-02-notes-stock-binaries-power/power.py
"""
from __future__ import annotations

import gzip
import json
import math
import statistics
from collections import defaultdict
from datetime import date, timedelta

from lab import common as c

S25 = c.ROOT / "screens" / "2026-11-28-stock-binaries"
OUT = c.ROOT / "screens" / "2026-12-02-notes-stock-binaries-power" / "power.json"
LUCK = 2.0            # max(2.0, sqrt(2 ln N)); N = 3 with this experiment (E1, E3 and it) -> 1.48 -> 2.0
Z80 = 0.84            # 80% power
STAGE_START, STAGE_DAYS = date(2026, 12, 18), 180
NYSE_HOLIDAYS = {date(2026, 12, 25), date(2027, 1, 1), date(2027, 1, 18), date(2027, 2, 15), date(2027, 3, 26),
                 date(2027, 5, 31), date(2027, 6, 18), date(2027, 7, 5)}


def trading_days(start: date, n_days: int) -> int:
    return sum(1 for i in range(n_days) if (d := start + timedelta(days=i)).weekday() < 5 and d not in NYSE_HOLIDAYS)


def icc(groups: list[list[float]]) -> dict:
    """One-way ANOVA intraclass correlation for unequal group sizes, and the pairwise-product estimate."""
    ys = [y for g in groups for y in g]
    n, k = len(ys), len(groups)
    grand = statistics.mean(ys)
    ssb = sum(len(g) * (statistics.mean(g) - grand) ** 2 for g in groups)
    ssw = sum((y - statistics.mean(g)) ** 2 for g in groups for y in g)
    msb, msw = ssb / (k - 1), ssw / (n - k)
    n0 = (n - sum(len(g) ** 2 for g in groups) / n) / (k - 1)
    anova = (msb - msw) / (msb + (n0 - 1) * msw)
    var = statistics.pvariance(ys)
    num = pairs = 0
    for g in groups:
        for i in range(len(g)):
            for j in range(i + 1, len(g)):
                num += (g[i] - grand) * (g[j] - grand)
                pairs += 1
    pairwise = num / pairs / var if pairs else None
    return {"anova": anova, "pairwise": pairwise, "pairs": pairs, "n0": n0}


def needed_a(k: float, mu: float, s: float, rho: float) -> float:
    return ((LUCK + Z80) * s / mu) ** 2 * (1 + (k - 1) * rho) / k


def needed_b(k: float, mu: float, s: float, rho: float) -> tuple[float, float]:
    p1 = 1 - math.exp(-k)
    en = k / p1
    enn1 = k * k / p1
    en2 = (k + k * k) / p1
    varn = en2 - en * en
    var_s = s * s * en + rho * s * s * enn1 + mu * mu * varn
    return ((LUCK + Z80) * math.sqrt(var_s) / (mu * en)) ** 2, p1


def solve(fn, avail) -> float | None:
    """Smallest k on a 0.001 grid in (0, 50] with fn(k) <= avail(k)."""
    for i in range(1, 50001):
        k = i / 1000
        if fn(k) <= avail(k):
            return k
    return None


def main() -> None:
    rows = json.loads(gzip.decompress((S25 / "units.json.gz").read_bytes()))
    res = json.loads((S25 / "results.json").read_text())
    # rows: [cid12, ticker, D, ts, side, ask, p, win, pnl, pnl_stress]
    ps = [r[9] for r in rows]
    by_d = defaultdict(list)
    for r in rows:
        by_d[r[2]].append(r[9])
    mu, s = statistics.mean(ps), statistics.stdev(ps)
    rho_est = icc(list(by_d.values()))
    # Two estimators, both within noise of 0 (about 135 pairs); the larger one is used, so the choice of estimator can
    # only raise the gate (second run, 2026-12-02: the first run used the ANOVA estimate floored at 0 and gave 2.51).
    rho = max(0.0, rho_est["anova"], rho_est["pairwise"] or 0.0)
    dates = trading_days(STAGE_START, STAGE_DAYS)
    date_pnl = [sum(v) for v in by_d.values()]
    k_a = solve(lambda k: needed_a(k, mu, s, rho), lambda k: dates)
    k_b = solve(lambda k: needed_b(k, mu, s, rho)[0], lambda k: dates * needed_b(k, mu, s, rho)[1])
    gate = None if k_a is None or k_b is None else math.ceil(max(k_a, k_b) * 100 - 1e-9) / 100
    table = []
    for k in (0.5, 1.0, 1.1, 1.5, 2.0, 2.5, 3.0, 4.0, 5.0, 8.0):
        nb, p1 = needed_b(k, mu, s, rho)
        table.append({"k": k, "A_units_needed": round(needed_a(k, mu, s, rho), 1), "A_units_available": dates,
                      "B_units_needed": round(nb, 1), "B_units_available": round(dates * p1, 1)})
    out = {
        "source": "screens/2026-11-28-stock-binaries/units.json.gz (186 positions, stress P&L at $25) and results.json",
        "positions": len(ps), "dates_with_positions": len(by_d),
        "check_vs_results_json": {"per_usd_stress_results": res["main"]["per_usd_stress"],
                                  "per_usd_stress_units": sum(ps) / (25.0 * len(ps)),
                                  "positions_results": res["main"]["positions"], "dates_results": res["main"]["dates"]},
        "mu_position_stress_usd": mu, "sd_position_stress_usd": s, "cv_position": s / mu,
        "positions_per_date_screen25": len(ps) / len(by_d),
        "date_pnl_stress_mean_usd": statistics.mean(date_pnl), "date_pnl_stress_sd_usd": statistics.stdev(date_pnl),
        "rho_anova": rho_est["anova"], "rho_pairwise": rho_est["pairwise"], "pairs_within_dates": rho_est["pairs"],
        "rho_used": rho, "luck_bar": LUCK, "z_power": Z80,
        "stage": {"start": STAGE_START.isoformat(), "days": STAGE_DAYS, "nyse_trading_days": dates},
        "independent_positions_needed": ((LUCK + Z80) * s / mu) ** 2,
        "k_min_model_A": k_a, "k_min_model_B": k_b, "gate_fills_per_trading_day": gate,
        "table": table,
    }
    c.write_json(OUT, out)
    print(json.dumps(out, indent=1))


if __name__ == "__main__":
    main()
