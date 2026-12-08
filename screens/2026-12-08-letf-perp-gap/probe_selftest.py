"""Self-test of screen.py's rule functions on made-up numbers (no archive file, no price read). Director, 2026-12-08.
Also checks the calendar and the universe against the 11-22 listing snapshot (listing dates only).

    --run screens 2026-12-08-letf-perp-gap/probe_selftest.py
"""
from __future__ import annotations

import importlib.util
from array import array

from lab import common as c

HERE = c.ROOT / "screens" / "2026-12-08-letf-perp-gap"
spec = importlib.util.spec_from_file_location("lpg_screen", HERE / "screen.py")
S = importlib.util.module_from_spec(spec)
spec.loader.exec_module(S)
MIN = S.MIN
NAN = float("nan")
ok = 0


def check(name: str, cond: bool) -> None:
    global ok
    if not cond:
        raise SystemExit(f"FAILED: {name}")
    ok += 1
    print("ok", name)


def near(a: float, b: float, eps: float = 1e-9) -> bool:
    return abs(a - b) <= eps * max(1.0, abs(b))


def utc(s: str) -> int:
    return int(c.parse(s).timestamp() * 1000)


# ---- calendar (rules 2-3)
wins = S.windows()
d0 = {w[0]: w for w in wins}
check("98 nights keyed 07-13..11-27", len(wins) == 98)
check("first night 07-13 20:00 UTC to 07-14 13:30 UTC",
      wins[0] == ("2026-07-13", utc("2026-07-13T20:00:00Z"), utc("2026-07-14T13:30:00Z")))
check("last night: early close 11-27 13:00 ET to 11-30 09:30 ET",
      wins[-1] == ("2026-11-27", utc("2026-11-27T18:00:00Z"), utc("2026-11-30T14:30:00Z")))
check("Labor Day: Friday 09-04 close to Tuesday 09-08 open", d0["2026-09-04"][2] == utc("2026-09-08T13:30:00Z"))
check("Thanksgiving: 11-25 close to 11-27 open",
      d0["2026-11-25"][1:] == (utc("2026-11-25T21:00:00Z"), utc("2026-11-27T14:30:00Z")))
check("clock change: Friday 10-30 20:00 UTC to Monday 11-02 14:30 UTC",
      d0["2026-10-30"][1:] == (utc("2026-10-30T20:00:00Z"), utc("2026-11-02T14:30:00Z")))
check("no night keyed on a holiday", all(h not in d0 for h in S.P["nyse_holidays"]))
check("long nights: 20 Friday nights and the Thanksgiving night",
      sum(1 for w in wins if w[2] - w[1] > 20 * S.HOUR) == 21)

# ---- universe (rule 1)
ob = S.onboard()
fd = {p["pair"]: S.first_decision_day(p, ob) for p in S.P["pairs"]}
print("first decision days", fd)
check("first decision days 14 days after the later onboard date",
      fd == {"TQQQ": "2026-07-13", "SQQQ": "2026-07-13", "TZA": "2026-07-30", "TSLL": "2026-09-16",
             "NVDL": "2026-09-16", "MSTU": "2026-10-26"})
need = S.sym_months(ob)
print("symbol-months", sum(len(v) for v in need.values()), {s: len(v) for s, v in need.items()})
check("QQQ read July-November, MSTR October-November, TSLA September-November",
      need["QQQUSDT"] == ["2026-07", "2026-08", "2026-09", "2026-10", "2026-11"]
      and need["MSTRUSDT"] == ["2026-10", "2026-11"] and need["TSLAUSDT"] == ["2026-09", "2026-10", "2026-11"])
check("thresholds 0.8% at 3x and 0.6% at 2x", near(S.theta(3), 0.008) and near(S.theta(-3), 0.008)
      and near(S.theta(2), 0.006))
check("hedge sides", S.side_u(3, 1) == -1 and S.side_u(3, -1) == 1 and S.side_u(-3, 1) == 1
      and S.side_u(-3, -1) == -1)


# ---- made-up bars
def setbar(b, i: int, p: float, vol: float = 1000.0) -> None:
    b.O[i] = b.C[i] = p
    b.H[i], b.L[i] = p * 1.001, p * 0.999
    b.V[i], b.TB[i] = vol, vol / 2
    b.TQ[i] = vol / 2 * p * 1.0002          # buyers pay a little above, sellers a little below
    b.QV[i] = b.TQ[i] + vol / 2 * p * 0.9998


def bars(price: float, vol: float = 1000.0):
    b = object.__new__(S.Bars)
    b.base, b.months_found = S.month_ms("2026-07"), 1
    n = b.n = (S.month_ms("2026-08") - b.base) // MIN
    b.O, b.H, b.L, b.C, b.V, b.QV, b.TB, b.TQ = (array("d", [0.0]) * n for _ in range(8))
    for i in range(n):
        setbar(b, i, price, vol)
    return b


def world(pL: list[tuple[int, float]], pU: list[tuple[int, float]], vol: float = 1000.0, until_ms: int | None = None):
    """Leveraged perp at 50 and underlying at 500, then each listed (from minute, price) holds to the next one."""
    bl, bu = bars(50.0, vol), bars(500.0, vol)
    for b, steps in ((bl, pL), (bu, pU)):
        for k, (t, p) in enumerate(steps):
            end = steps[k + 1][0] if k + 1 < len(steps) else (until_ms or (b.base + b.n * MIN))
            for u in range(t, end, MIN):
                setbar(b, b.idx(u), p, vol)
    return bl, bu


TQQQ, SQQQ = S.PAIRS["TQQQ"], S.PAIRS["SQQQ"]
w = d0["2026-07-13"]
cl, op = w[1], w[2]
t0 = utc("2026-07-13T22:00:00Z")

bl, bu = bars(50.0), bars(500.0)
cs, st = S.candidates(TQQQ, bl, bu, [w], "2026-07-13")
check("flat prices: no signal, 1006 decision minutes (16:15 to 09:00 ET)", cs == [] and st["decision_minutes"] == 1006)
check("reference is the last bar before the close", S.ref_bar(bl, bu, cl) == cl - MIN)
bl.O[bl.idx(cl - MIN)] = NAN
check("missing reference bar: the one before", S.ref_bar(bl, bu, cl) == cl - 2 * MIN)

# the underlying's perp rises 1% at t0 - 1 min; the 3x perp lags at 51.00 (fair 51.50) for 4 minutes, then 51.45
bl, bu = world([(t0 - MIN, 51.0), (t0 + 3 * MIN, 51.45)], [(t0 - MIN, 505.0)])
check("stray formula", near(S.stray(bl, bu, 3, 50.0, 500.0, t0), 51.0 / 51.5 - 1))
cs, st = S.candidates(TQQQ, bl, bu, [w], "2026-07-13")
check("signals at the second, third and fourth lagging close",
      [(x["t"], x["s"]) for x in cs] == [(t0, 1), (t0 + MIN, 1), (t0 + 2 * MIN, 1)])
check("no signal before the first decision day", S.candidates(TQQQ, bl, bu, [w], "2026-07-14")[0] == [])
x = cs[0]
check("closure exit two bars after the stray is back within 0.10%", S.exit_bar(x, bl, bu) == (t0 + 5 * MIN, "closed"))
fl, fu = [(t0 + 3 * MIN, 0.001)], [(t0 + 4 * MIN, 0.0005), (t0 + 6 * MIN, 0.5)]
r = S.trade(x, bl, bu, fl, fu)
lam = 3 * (505.0 / 500.0) * (50.0 / 51.0)
eL, eU, xL, xU = 51.0 * 1.0002, 505.0 * 0.9998, 51.45 * 0.9998, 505.0 * 1.0002
N, h = 1000.0, lam * 1000.0
want = (N * (xL / eL - 1) - h * (xU / eU - 1) - 0.0005 * (N * (1 + xL / eL) + h * (1 + xU / eU))
        - (N * 0.001 - h * 0.0005))
check("filled at $1,000 with the hedge 3 x 1.01 x 50/51", r["status"] == "fill" and near(r["N"], 1000.0)
      and near(r["lam"], lam) and near(r["h"], h))
check("buy the 3x at the buyers' VWAP, sell the underlying at the sellers' VWAP, both in bar t + 2",
      r["E"] == t0 + 2 * MIN and near(r["eL"], eL) and near(r["eU"], eU) and r["su"] == -1)
check("exit at the opposite VWAPs of the exit bar", r["X"] == t0 + 5 * MIN and near(r["xL"], xL) and near(r["xU"], xU))
check("funding inside the hold only, a long pays", near(r["FL"], 0.001) and near(r["FU"], 0.0005)
      and near(r["funding_usd"], -(N * 0.001 - h * 0.0005)))
check("dollars of the pair", near(r["pnl"], want))
check("stress is 0.05% worse on every fill", r["pnl_s"] < r["pnl"] and near(
    r["pnl_s"], S.pnl_of(1, -1, N, h, eL * 1.0005, xL * 0.9995, eU * 0.9995, xU * 1.0005, 0.001, 0.0005)))
check("stray closed from -0.97% to -0.10%", near(r["dx"], 51.45 / 51.5 - 1) and r["liq"] is False)
check("the 3x leg made the closure", r["letf_part"] > 0 and near(r["stray_part"], S.math.log((51.45 / 51.5) / (51 / 51.5))))
check("unhedged leg alone", near(r["letf_alone"], N * (xL / eL - 1) - 0.0005 * N * (1 + xL / eL) - N * 0.001))
bl.L[bl.idx(t0 + 4 * MIN)] = 30.0
check("liquidated when the worst minute takes the margin above maintenance", S.trade(x, bl, bu, [], [])["liq"] is True)
bl.L[bl.idx(t0 + 4 * MIN)] = 51.45 * 0.999
bl.O[bl.idx(t0 + 5 * MIN)] = NAN
check("missing exit bar: the next minute with both bars", S.trade(x, bl, bu, [], [])["X"] == t0 + 6 * MIN)
bl.O[bl.idx(t0 + 5 * MIN)] = 51.45
bl.TB[bl.idx(t0 + 2 * MIN)] = 0.0
check("no buyers in the entry minute: no fill", S.trade(x, bl, bu, [], [])["status"] == "no_bar")

bl, bu = world([(t0 - MIN, 51.0)], [(t0 - MIN, 505.0)])
xo = S.candidates(TQQQ, bl, bu, [w], "2026-07-13")[0][0]
r = S.trade(xo, bl, bu, [], [])
check("a stray that stays: exit 5 minutes after the open", r["how"] == "open" and r["X"] == op + 5 * MIN)
check("signals every minute while it stays (22:00 to 12:59 UTC)",
      len(S.candidates(TQQQ, bl, bu, [w], "2026-07-13")[0]) == 1006 - 106)

bl, bu = world([(t0 - MIN, 52.0)], [(t0 - MIN, 505.0)])
xs = S.candidates(TQQQ, bl, bu, [w], "2026-07-13")[0][0]
r = S.trade(xs, bl, bu, [], [])
check("rich 3x: sell it, buy the underlying", xs["s"] == -1 and r["su"] == 1 and near(r["eL"], 52 * 0.9998)
      and near(r["eU"], 505 * 1.0002))

bl, bu = world([(t0 - MIN, 48.0)], [(t0 - MIN, 505.0)])
xi = S.candidates(SQQQ, bl, bu, [w], "2026-07-13")[0][0]
r = S.trade(xi, bl, bu, [], [])
check("inverse 3x below its fair 48.50: buy it and buy the underlying",
      xi["s"] == 1 and near(xi["d"], 48.0 / 48.5 - 1) and r["su"] == 1 and near(r["lam"], 3 * 1.01 * 50 / 48))

bl, bu = world([(t0 - MIN, 51.0)], [(t0 - MIN, 505.0)], vol=1.0)
check("thin when the cap is under $100", S.trade(S.candidates(TQQQ, bl, bu, [w], "2026-07-13")[0][0], bl, bu, [], [])
      ["status"] == "thin")

# ---- the book (rule 13), with a stand-in for the trade
real_trade = S.trade
S.trade = lambda x, bl, bu, fl, fu: {"status": "fill", "X": x["t"] + 10 * MIN}
t1 = t0
rows = [{"pair": p, "t": t1, "d": -0.01 - 0.001 * i} for i, p in enumerate(["TQQQ", "SQQQ", "TZA", "TSLL"])]
rows += [{"pair": "TSLL", "t": t1 + 5 * MIN, "d": -0.02}, {"pair": "TZA", "t": t1 + 5 * MIN, "d": -0.02},
         {"pair": "NVDL", "t": t1 + 9 * MIN, "d": -0.02}, {"pair": "MSTU", "t": t1 + 10 * MIN, "d": -0.02}]
dummy = {s: None for p in S.P["pairs"] for s in (p["letf"], p["under"])}
book, status = S.take_book(rows, dummy, dummy)
S.trade = real_trade
check("3 slots by the largest stray", [r["pair"] for r in book[:3]] == ["TSLL", "TZA", "SQQQ"])
check("a slot frees when the exit bar has closed", [(r["pair"], r["t"]) for r in book[3:]] == [("MSTU", t1 + 10 * MIN)])
check("one position a pair, slots full counted", status["pair_held"] == 2 and status["slots_full"] == 2)
print("all", ok, "checks passed")
