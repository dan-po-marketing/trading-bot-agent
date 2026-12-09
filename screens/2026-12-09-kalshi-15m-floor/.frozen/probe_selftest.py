"""Self-test of screen.py on synthetic numbers only (no download, no price, no outcome is read). Checks the Cholesky
factor, the race model, the fee, the candle request plan, the quote grid, the perp book's covariance and one scan.

Run: .venv/bin/python -I lab/tick.py --run screens 2026-12-09-kalshi-15m-floor/probe_selftest.py
"""
from __future__ import annotations

import importlib.util
import math
import random
import sys
import time
from collections import Counter, defaultdict
from pathlib import Path

HERE = Path(__file__).resolve().parent
spec = importlib.util.spec_from_file_location("coin_race_screen", HERE / "screen.py")
s = importlib.util.module_from_spec(spec)
spec.loader.exec_module(s)

ok = True


def check(name: str, cond: bool, info="") -> None:
    global ok
    ok = ok and bool(cond)
    print(("PASS " if cond else "FAIL ") + name, info)


# 1. Cholesky
A = [[4.0, 2.0, 0.4, 0.2, 0.1], [2.0, 3.0, 0.5, 0.3, 0.2], [0.4, 0.5, 2.0, 0.4, 0.3],
     [0.2, 0.3, 0.4, 1.5, 0.2], [0.1, 0.2, 0.3, 0.2, 1.0]]
L = s.chol(A)
err = max(abs(sum(L[i][k] * L[j][k] for k in range(5)) - A[i][j]) for i in range(5) for j in range(5))
check("chol reproduces A", err < 1e-12, err)
check("chol refuses a singular matrix", s.chol([[1.0, 1.0, 0, 0, 0], [1.0, 1.0, 0, 0, 0], [0, 0, 1.0, 0, 0],
                                                [0, 0, 0, 1.0, 0], [0, 0, 0, 0, 1.0]]) is None)

# 2. Race model
Z = s.make_draws(2000, 1)
I5 = [[1.0 if i == j else 0.0 for j in range(5)] for i in range(5)]
pr = s.race_probs([0.0] * 5, s.chol(I5), 1.0, Z)
check("iid coins about 20% each", all(abs(p - 0.2) < 0.03 for p in pr) and abs(sum(pr) - 1) < 1e-12, pr)
pr = s.race_probs([10.0, 0, 0, 0, 0], s.chol(I5), 1.0, Z)
check("a 10-sd lead wins", pr[0] > 0.999, pr)
V = [[1.0 if i == j else 0.0 for j in range(5)] for i in range(5)]
V[4][4] = 4.0
pr = s.race_probs([0.0] * 5, s.chol(V), 1.0, Z)
check("the most volatile coin wins most often", pr[4] == max(pr) and pr[4] > 0.3, pr)
# exact check: two coins only matter when the other three are far behind
pr = s.race_probs([0.0, 0.0, -50, -50, -50], s.chol(I5), 1.0, Z)
check("two equal coins about 50/50", abs(pr[0] - 0.5) < 0.03 and pr[2] == 0, pr)
# correlated pair: x0 = +0.5, x1 = 0, var 1 each, corr 0.5 -> P(0 wins) = Phi(0.5 / sqrt(2 - 2*0.5)) = Phi(0.5)
Cm = [[1.0, 0.5, 0, 0, 0], [0.5, 1.0, 0, 0, 0], [0, 0, 1.0, 0, 0], [0, 0, 0, 1.0, 0], [0, 0, 0, 0, 1.0]]
pr = s.race_probs([0.5, 0.0, -50, -50, -50], s.chol(Cm), 1.0, Z)
want = 0.5 * math.erfc(-0.5 / math.sqrt(2.0))
check("correlated pair matches the normal law", abs(pr[0] - want) < 0.02, (pr[0], want))
t0 = time.monotonic()
for _ in range(20):
    s.race_probs([0.001, 0.0, -0.0005, 0.0002, 0.0], s.chol(A), 0.01, s.make_draws(int(s.P["mc_pairs"]), 2))
print("race_probs with params draws: %.1f ms a call" % ((time.monotonic() - t0) / 20 * 1000))

# 3. Fee
check("fee at 50c", abs(s.fee(0.5) - 0.35) < 1e-12, s.fee(0.5))
check("fee at 20c", abs(s.fee(0.2) - 0.23) < 1e-12, s.fee(0.2))
check("fee at 97c", abs(s.fee(0.97) - 0.05) < 1e-12, s.fee(0.97))

# 4. Candle plan
evs = []
for k in range(40):
    o = 1_800_000_000 + 900 * k + (900 * 3 if k > 25 else 0)
    evs.append({"event": f"E{k}", "open": o, "close": o + 900, "markets": {cn: f"E{k}-{cn}" for cn in s.COINS}})
jobs = s.plan_candles(evs)
cost_ok = all(len(tks) * ((b - a) // 60 + 1) <= 10000 and len(tks) <= 100 for _, tks, a, b in jobs)
cover = sorted(tk for _, tks, _, _ in jobs for tk in tks) == sorted(f"E{k}-{cn}" for k in range(40) for cn in s.COINS)
check("candle plan within caps and covering all", cost_ok and cover, [len(j[1]) // 5 for j in jobs])

# 5. Quote grid
rows = [[1000 + 60, 0.10, 0.12], [1000 + 180, 0.20, 0.22], [1000 + 900, 0.5, 0.6]]
g = s.quote_grid(rows, 1000)
check("quote grid", g[0] == (0.10, 0.12) and g[1] == (0.10, 0.12) and g[2] == (0.20, 0.22) and g[14] == (0.5, 0.6)
      and len(g) == 15, g[:4])
check("side prices", s.side_price((0.10, 0.12), "yes") == 0.12 and abs(s.side_price((0.10, 0.12), "no") - 0.90) < 1e-9
      and s.side_price((None, 0.12), "no") is None and s.side_price((0.1, 1.0), "yes") is None)

# 6. Perp book: covariance of a synthetic correlated random walk
rng = random.Random(7)
n = 3000
base = 1_800_000_000
true = A
Lt = s.chol([[v * 1e-8 for v in row] for row in true])
data = {cn: {"open": [], "high": [], "low": [], "close": [], "count": []} for cn in s.COINS}
lv = [math.log(100.0)] * 5
for i in range(n):
    z = [rng.gauss(0, 1) for _ in range(5)]
    step = [sum(Lt[a][k] * z[k] for k in range(5)) for a in range(5)]
    for a, cn in enumerate(s.COINS):
        o = math.exp(lv[a])
        lv[a] += step[a]
        cl = math.exp(lv[a])
        dd = data[cn]
        dd["open"].append(o)
        dd["high"].append(max(o, cl))
        dd["low"].append(min(o, cl))
        dd["close"].append(cl)
        dd["count"].append(5)
bk = s.Book5(data, base)
cv = bk.cov(base + 60 * 2000)
rel = max(abs(cv[i][i] / (true[i][i] * 1e-8) - 1) for i in range(5))
check("book covariance near the truth (240 returns)", rel < 0.3, rel)
ref = bk.start_ref(0, base + 60 * 10)
check("start ref is the OHLC mean of the minute ending at the start",
      abs(ref - (data["BTC"]["open"][9] + data["BTC"]["high"][9] + data["BTC"]["low"][9] + data["BTC"]["close"][9]) / 4)
      < 1e-9)
check("logp is the close of the minute ending at t", abs(bk.logp(1, base + 60 * 10) - math.log(data["ETH"]["close"][9]))
      < 1e-12)

# 7. One scan on the synthetic book: a market quoted far from the model must give one position per coin at most
t_open = base + 60 * 2000
e = {"event": "EX", "open": t_open, "close": t_open + 900, "markets": {cn: f"EX-{cn}" for cn in s.COINS},
     "yes_pay": {"BTC": 0.0, "ETH": 0.0, "SOL": 0.0, "XRP": 0.0, "HYPE": 1.0}}
grids = {f"EX-{cn}": [(0.18, 0.20)] * 15 for cn in s.COINS}
grids["EX-HYPE"] = [(0.01, 0.02)] * 15         # HYPE offered at 2c: the model says far more
counts = Counter()
diag = {"brier": defaultdict(lambda: [0.0, 0]), "coin_m1": defaultdict(lambda: [0, 0.0, 0.0, 0.0]),
        "overround_ask": [], "overround_mid": []}
pos = s.scan(e, grids, bk, s.make_draws(500, 3), counts, diag)
hy = [p for p in pos if p["coin"] == "HYPE"]
check("scan buys the cheap coin once", len(hy) == 1 and hy[0]["side"] == "yes" and hy[0]["fill"] == 0.02, hy[:1])
if hy:
    p = hy[0]
    check("pnl arithmetic", abs(p["pnl"] - (20 * (1.0 - 0.02) - s.fee(0.02))) < 1e-9
          and abs(p["pnl_stress"] - (20 * (1.0 - 0.03) - s.fee(0.03))) < 1e-9, (p["pnl"], p["pnl_stress"]))
check("one position per coin", len({p["coin"] for p in pos}) == len(pos), counts)
print("ALL PASS" if ok else "SOME FAIL")
sys.exit(0 if ok else 1)
