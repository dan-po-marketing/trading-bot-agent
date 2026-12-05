"""E7 build (lead directive 5): power arithmetic for the late-game leader, by simulation. Reads no market data.

Each game fills one position of $100 at a price drawn evenly from the levels a 1-cent book can show inside the band
(95, 96, 97 or 98 cents; mean 96.5) or, in a second run, at 97.5 cents flat (the lead's wallets' mean). It loses with
probability q, else wins $1 a share; fee 0.05 x p(1 - p) a share. The stage holds n = fills a day x 28 days games.
A stage passes when all hold:
- money: net >= $186.67 (20% a month on $1,000 over 28 days);
- luck: min(t of per-game P&L, z of the exact binomial test of the losses against the pooled break-even loss rate)
  >= 2.0;
- not one bet: net without the best game >= $93.33.
Prints, for each q and fills a day, the share of 20,000 simulated stages that pass, and the share whose classic t
alone is >= 2.0 (to show how much the binomial guard costs).
"""
from __future__ import annotations

import json
import math
import random
from statistics import NormalDist

ND = NormalDist()
FEE = 0.05
BANK, DAYS = 1000.0, 28
MONEY = BANK * 0.20 * DAYS / 30
ONE_BET = BANK * 0.10 * DAYS / 30


def binom_cdf(k: int, n: int, p: float) -> float:
    if k < 0:
        return 0.0
    s, term = 0.0, (1 - p) ** n
    for i in range(0, k + 1):
        if i > 0:
            term *= (n - i + 1) / i * p / (1 - p)
        s += term
    return min(1.0, s)


def one_stage(rng: random.Random, n: int, q: float, prices: list[float], stake: float = 100.0):
    pnl, w, l, losses = [], [], [], 0
    for _ in range(n):
        p = rng.choice(prices)
        sh = stake / p
        fee = sh * FEE * p * (1 - p)
        win = sh - stake - fee
        lose = -stake - fee
        w.append(win / stake)
        l.append(-lose / stake)
        if rng.random() < q:
            pnl.append(lose)
            losses += 1
        else:
            pnl.append(win)
    m = sum(pnl) / n
    var = sum((x - m) ** 2 for x in pnl) / (n - 1)
    t = m / math.sqrt(var / n) if var > 0 else float("inf")
    qstar = sum(w) / sum(a + b for a, b in zip(w, l))
    pval = binom_cdf(losses, n, qstar)
    z = ND.inv_cdf(min(max(1 - pval, 1e-12), 1 - 1e-12))
    net = sum(pnl)
    wo_best = net - max(pnl)
    ok = net >= MONEY and min(t, z) >= 2.0 and wo_best >= ONE_BET
    return ok, t >= 2.0 and net >= MONEY and wo_best >= ONE_BET, net


def main() -> None:
    rng = random.Random(20261205)
    out = {}
    for label, prices in (("band_1c_mean_96.5", [0.95, 0.96, 0.97, 0.98]), ("flat_97.5", [0.975])):
        tab = {}
        for q in (0.0, 0.005, 0.01, 0.015, 0.02):
            for per_day in (2, 4, 8, 12, 16):
                n = per_day * DAYS
                sims = 20000
                res = [one_stage(rng, n, q, prices) for _ in range(sims)]
                tab[f"q={q:.3f}|{per_day}/day|n={n}"] = {
                    "pass": round(sum(r[0] for r in res) / sims, 3),
                    "pass_classic_t": round(sum(r[1] for r in res) / sims, 3),
                    "mean_net_usd": round(sum(r[2] for r in res) / sims, 1)}
        out[label] = tab
    p = 0.975
    win = (1 - p) * (1 / p - FEE)
    lose = 1 + FEE * (1 - p)
    out["break_even_loss_rate_at_97.5c"] = round(win / (win + lose), 5)
    out["money_bar_usd_28d"] = round(MONEY, 2)
    from pathlib import Path
    work = Path(__file__).resolve().parent / "work"
    work.mkdir(exist_ok=True)
    (work / "power.json").write_text(json.dumps(out, indent=1))
    print(json.dumps(out, indent=1))


if __name__ == "__main__":
    main()
