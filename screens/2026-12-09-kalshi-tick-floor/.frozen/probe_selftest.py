"""Self-test of screen.py on made-up numbers only: no price, quote, trade or outcome of any market is read, and nothing
is downloaded. Director, 2026-12-09.

    --run screens 2026-12-09-kalshi-tick-floor/probe_selftest.py
"""
from __future__ import annotations

import importlib.util
import math
import random
import sys
from collections import Counter
from pathlib import Path

HERE = Path(__file__).resolve().parent
spec = importlib.util.spec_from_file_location("tick_floor_screen", HERE / "screen.py")
s = importlib.util.module_from_spec(spec)
spec.loader.exec_module(s)

FAILS: list[str] = []


def check(name: str, cond: bool, detail: str = "") -> None:
    print(("ok   " if cond else "FAIL ") + name + (f"  [{detail}]" if detail else ""))
    if not cond:
        FAILS.append(name)


# 1. Fees per 20-contract order, rounded up to the cent, and break-even flip rates.
check("fee(0.99) = $0.02", s.fee(0.99) == 0.02, str(s.fee(0.99)))
check("fee(0.95) = $0.07", s.fee(0.95) == 0.07, str(s.fee(0.95)))
check("fee(0.995) = $0.01 (stress at 99c)", s.fee(0.995) == 0.01, str(s.fee(0.995)))
check("break-even flip rate at 99c = 0.9%", abs(s.breakeven(0.99) - 0.009) < 1e-12, str(s.breakeven(0.99)))
check("break-even flip rate at 95c = 4.65%", abs(s.breakeven(0.95) - 0.0465) < 1e-12, str(s.breakeven(0.95)))

# 2. Offered prices per side.
check("YES offered at the yes ask", s.side_ask((0.01, 0.99), "yes") == 0.99)
check("NO offered at 1 - the yes bid", s.side_ask((0.03, 0.99), "no") == 0.97)
check("no yes bid -> NO not offered", s.side_ask((None, 0.97), "no") is None and s.side_ask((0.0, 0.97), "no") is None)
check("an ask of $1 is outside the band", not s.in_band(s.side_ask((0.0, 1.0), "yes")))
check("band edges 95c and 99c are inside", s.in_band(0.95) and s.in_band(0.99) and not s.in_band(0.94)
      and not s.in_band(1.0))

# 3. z: sign by side and the basis margin.
check("z YES = (d - 0.001) / den", abs(s.zside(0.005, "yes", 0.001) - 4.0) < 1e-12)
check("z NO = (-d - 0.001) / den", abs(s.zside(-0.005, "no", 0.001) - 4.0) < 1e-12
      and abs(s.zside(0.005, "no", 0.001) + 6.0) < 1e-12)

# 4. Prefix-sum sd equals the naive sd, gaps included.
rnd = random.Random(7)
N = 3000
close, x = [], 100.0
for i in range(N):
    x *= math.exp(rnd.gauss(0, 0.0007))
    close.append(None if rnd.random() < 0.03 else x)
count = [0 if (cl is not None and rnd.random() < 0.02) else 1 for cl in close]
pp = s.Perp(close=close, count=count, base=0)


def naive(t: int, w: int, nmin: int):
    hi = pp.i_end(t)
    rets = []
    for i in range(max(1, hi - w + 1), hi + 1):
        a, b = close[i - 1], close[i]
        if a is not None and b is not None:
            rets.append(math.log(b) - math.log(a))
    if len(rets) < max(2, nmin):
        return None
    m = sum(rets) / len(rets)
    return math.sqrt(sum((r - m) ** 2 for r in rets) / (len(rets) - 1))


worst, mism = 0.0, 0
for t in range(60 * 100, 60 * N, 60 * 37):
    for w, nmin in ((60, 50), (1440, 1200)):
        a, b = pp.sd(t, w, nmin), naive(t, w, nmin)
        if (a is None) != (b is None):
            mism += 1
        elif a is not None:
            worst = max(worst, abs(a - b) / b)
check("prefix-sum sd = naive sd", mism == 0 and worst < 1e-9, f"max relative gap {worst:.1e}, None mismatches {mism}")
t_ok = 60 * 2900
want = max(pp.sd(t_ok, 60, 50) or 0, pp.sd(t_ok, 1440, 1200) or 0, 0.00002)
check("sigma = max(sd60, sd1440, floor)", pp.sigma(t_ok) == want, f"{pp.sigma(t_ok)}")
check("no sigma without 1,200 returns over 1,440 minutes", pp.sigma(60 * 500) is None)
nz = next(i for i in range(2000, N) if close[i] is not None and count[i] == 0)
check("no decision price in a minute without a trade", pp.logp(60 * (nz + 1)) is None
      and pp.price(60 * (nz + 1)) == close[nz])

# 5. The standing-quote grid: C - 30 .. C - 2 minutes, the last candle ending at or before each minute.
C = 60 * 2060
rows = [[C - 45 * 60, 0.01, 0.99], [C - 20 * 60, 0.02, 0.97], [C - 2 * 60, 0.03, 0.96], [C - 60, 0.5, 0.6]]
g = s.quote_grid(rows, C)
check("grid has 29 minutes", len(g) == 29)
check("C-30 stands on the C-45 candle", g[0] == (0.01, 0.99))
check("C-21 still stands on the C-45 candle", g[9] == (0.01, 0.99))
check("C-20 reads the candle ending at C-20", g[10] == (0.02, 0.97))
check("C-2 reads the candle ending at C-2, never the one ending at C-1", g[28] == (0.03, 0.96))
check("no quote before the first candle", s.quote_grid([[C - 10 * 60, 0.1, 0.2]], C)[0] is None)

# 6. One event: smallest z in the band, a missed fill, then a fill; P&L at both costs; a flip.
alt = [100.0 if i % 2 == 0 else 100.05 for i in range(2100)]   # sd of 1-minute log returns about 0.0005
perp = s.Perp(close=alt, count=[1] * 2100, base=0)
ev = {"series": "KXTEST", "event": "KXTEST-1", "close": C}
strikes = [["T90", 90.0, "yes"], ["T97", 97.0, "yes"], ["T98.5", 98.5, "yes"], ["T99.5", 99.5, "yes"],
           ["T103", 103.0, "no"], ["T110", 110.0, "no"]]


def const(q):
    return [q] * 29


grids = {"T90": const((0.01, 0.99)), "T97": const((0.95, 0.97)), "T98.5": const((0.90, 0.93)),
         "T99.5": const((0.60, 0.70)), "T103": const((0.04, 0.06)), "T110": const((0.01, 0.03))}
grids["T97"][1] = (0.95, 1.0)   # T97's YES offer is gone at t + 1 of the first decision: missed
cnt = Counter()
got = {p["side"]: p for p in s.scan(ev, strikes, grids, perp, cnt)}
y, nn = got.get("yes"), got.get("no")
check("YES: first signal on T97 (the smallest in-band z; T98.5 at 93c is not traded) is missed",
      cnt["signals_yes"] == 2 and cnt["missed_yes"] == 1, str(dict(cnt)))
check("YES: then T90 is bought at 99c with 29 minutes left", y is not None and y["ticker"] == "T90"
      and y["fill"] == 0.99 and y["tau"] == 29, str(y))
check("YES P&L = 20 x 1c - 2c = $0.18; stress at 99.5c = $0.09", y is not None and abs(y["pnl"] - 0.18) < 1e-9
      and abs(y["pnl_stress"] - 0.09) < 1e-9, f"{y and y['pnl']} {y and y['pnl_stress']}")
check("NO: T103 at 96c (smaller z than T110) with 30 minutes left", nn is not None and nn["ticker"] == "T103"
      and nn["fill"] == 0.96 and nn["tau"] == 30, str(nn))
check("NO P&L = 20 x 4c - 6c = $0.74", nn is not None and abs(nn["pnl"] - 0.74) < 1e-9, f"{nn and nn['pnl']}")
check("floor counts cover all 28 minutes of both sides", cnt["certain_minutes_yes"] == 28
      and cnt["offered_minutes_yes"] == 28 and cnt["cheap_minutes_yes"] == 28 and cnt["certain_minutes_no"] == 28,
      str(dict(cnt)))
check("z of the NO position is at least 4", nn is not None and nn["z"] >= 4.0 and nn["model_p"] > 0.9999)
strikes_flip = [r if r[0] != "T103" else ["T103", 103.0, "yes"] for r in strikes]
got2 = {p["side"]: p for p in s.scan(ev, strikes_flip, grids, perp, Counter())}
check("a flip loses 20 x 96c + 6c = $19.26", "no" in got2 and abs(got2["no"]["pnl"] + 19.26) < 1e-9
      and got2["no"]["win"] == 0.0, str(got2.get("no")))

# 7. Point in time: a candle after the last fill minute never changes the grid.
g_late = s.quote_grid([[C - 45 * 60, 0.01, 0.99], [C - 60, 0.99, 1.0]], C)
check("the grid ignores a candle ending at C-1", all(q == (0.01, 0.99) for q in g_late))

# 8. Selection of the strikes read: within 40 sigma of S_R (S_R = 100, sigma about 0.000504: 2.02%) plus two on each
#    side, nearest first. 98 is 2.02% away (ln 0.98 = -0.0202) and falls just outside.
R = C - 31 * 60
h = 40 * perp.sigma(R)
sel = s.select({"close": C, "strikes": [[f"K{k}", float(k), "no"] for k in range(80, 121)]}, perp)
want_sel = {float(k) for k in range(80, 121) if abs(math.log(k / perp.price(R))) <= h} | {99.0, 100.0, 101.0, 102.0}
check("select keeps the strikes within 40 sigma of S_R and two each side", sel is not None
      and {x[1] for x in sel} == want_sel == {99.0, 100.0, 101.0, 102.0},
      f"S_R {perp.price(R)}, h {h:.5f}, read {sel and [x[1] for x in sel]}")
check("select orders the strikes nearest first", sel is not None and sel[0][1] == 100.0)

print(f"{len(FAILS)} failed" if FAILS else "all checks passed")
sys.exit(1 if FAILS else 0)
