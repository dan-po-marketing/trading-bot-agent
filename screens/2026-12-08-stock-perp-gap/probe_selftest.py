"""Self-test of screen.py's rule functions on made-up numbers (no archive file, no price read). Director, 2026-12-08.
Also counts the universe against the 11-22 listing snapshot (listing dates only).

    --run screens 2026-12-08-stock-perp-gap/probe_selftest.py
"""
from __future__ import annotations

import importlib.util
from array import array

from lab import common as c

HERE = c.ROOT / "screens" / "2026-12-08-stock-perp-gap"
spec = importlib.util.spec_from_file_location("spg_screen", HERE / "screen.py")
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


def utc(s: str) -> int:
    return int(c.parse(s).timestamp() * 1000)


# ---- calendar (rule 2)
sess = S.sessions()
per = [x for x in sess if x[0] >= S.P["period_first_day"]]
check("127 US trading days in June-November", len(per) == 127)
check("20 trading days in May (Memorial Day out)", sum(1 for x in sess if x[0][:7] == "2026-05") == 20)
d0 = {x[0]: x for x in sess}
check("EDT session 13:30-20:00 UTC", d0["2026-06-01"][1:] == (utc("2026-06-01T13:30:00Z"), utc("2026-06-01T20:00:00Z")))
check("EST session 14:30-21:00 UTC", d0["2026-11-02"][1:] == (utc("2026-11-02T14:30:00Z"), utc("2026-11-02T21:00:00Z")))
check("early close 13:00 ET on 11-27", d0["2026-11-27"][2] == utc("2026-11-27T18:00:00Z"))
check("holidays out", all(h not in d0 for h in S.P["nyse_holidays"]))
check("Friday 10-30 EDT, Monday 11-02 EST", d0["2026-10-30"][1] == utc("2026-10-30T13:30:00Z"))

# ---- universe against the listing snapshot
ob = S.onboard()
check("180 symbols, all with an onboard date", len(S.P["symbols"]) == 180 and all(s in ob for s in S.P["symbols"]))
print("symbol-months of premium files to read:", sum(len(S.sym_months(ob[s])) for s in S.P["symbols"]))
check("months never before the onboard month", S.sym_months("2026-09-15")[0] == "2026-09")
check("decisions 14 days after onboard", S.first_decision_day("2026-09-15") == "2026-09-29")

# ---- signals (rules 4, 5, 8) on three made-up sessions
three = [d0["2026-06-01"], d0["2026-06-02"], d0["2026-06-03"]]
base = {t: 0.0001 for _, op, cl in three for t in range(op, cl, MIN)}
t11 = utc("2026-06-03T15:00:00Z")          # 11:00 ET
cl = dict(base)
cl[t11], cl[t11 + MIN], cl[t11 + 2 * MIN], cl[t11 + 3 * MIN] = -0.005, -0.005, -0.004, 0.0002
sigs, st = S.find_signals(cl, three, "2026-06-03")
check("two buy signals (11:01 and 11:02)", [(x["t"], x["d"]) for x in sigs] == [(t11 + MIN, 1), (t11 + 2 * MIN, 1)])
check("level is the trailing median", abs(sigs[0]["L"] - 0.0001) < 1e-12 and abs(sigs[0]["g"] + 0.0051) < 1e-12)
check("closed at 11:03, exit bar 11:05", sigs[0]["xb"] == t11 + 5 * MIN and sigs[0]["how"] == "closed")
check("decision minutes 10:00-15:15 on one day", st["decision_minutes"] == 316)
check("beyond two closes counted", st["beyond_two"] == 2 and st["signals"] == 2)
cl2 = dict(base)
cl2[t11], cl2[t11 + MIN] = 0.004, 0.004
sigs2, _ = S.find_signals(cl2, three, "2026-06-03")
check("a sell signal", [(x["t"], x["d"]) for x in sigs2] == [(t11 + MIN, -1)])
check("sell exits when P is back at the level", sigs2[0]["how"] == "closed" and sigs2[0]["xb"] == t11 + 4 * MIN)
cl3 = dict(base)
for k in range(40):
    cl3[t11 + k * MIN] = -0.005
sigs3, _ = S.find_signals(cl3, three, "2026-06-03")
check("horizon exit 30 minutes after entry", sigs3[0]["how"] == "horizon" and sigs3[0]["xb"] == t11 + 33 * MIN)
check("a lasting gap signals every minute", len(sigs3) == 39)
cl4 = {t: -0.005 for t in base}
sigs4, st4 = S.find_signals(cl4, three, "2026-06-03")
check("a level that lasts is not a gap", sigs4 == [] and st4["beyond_two"] == 316)
cl5 = dict(base)
cl5[t11 + MIN] = -0.005
check("one minute is not two", S.find_signals(cl5, three, "2026-06-03")[0] == [])
cl6 = {t: v for t, v in base.items() if t >= three[1][1] + 200 * MIN}
cl6[t11], cl6[t11 + MIN] = -0.005, -0.005
check("no level under 300 closes", S.find_signals(cl6, three, "2026-06-03")[0] == [])
cl7 = dict(base)
cl7[utc("2026-06-03T13:45:00Z")], cl7[utc("2026-06-03T13:46:00Z")] = -0.005, -0.005   # 09:45-09:46 ET
check("no decision before 10:00 ET", S.find_signals(cl7, three, "2026-06-03")[0] == [])


# ---- trades (rules 6-11) on made-up bars
def bars(price: float = 100.0, vol: float = 1000.0) -> S.Bars:
    b = object.__new__(S.Bars)
    b.base, b.months_found = S.month_ms("2026-06"), 1
    n = b.n = 30 * 1440
    b.O, b.H, b.L, b.C = (array("d", [price]) * n for _ in range(4))
    for i in range(n):
        b.H[i], b.L[i] = price * 1.001, price * 0.999
    b.V = array("d", [vol]) * n
    b.TB = array("d", [vol / 2]) * n
    b.TQ = array("d", [vol / 2 * price * 1.0002]) * n      # buyers pay a little above, sellers a little below
    b.QV = array("d", [b.TQ[0] + vol / 2 * price * 0.9998]) * n
    return b


b = bars()
x = dict(sigs[0])
r = S.trade(b, x, [])
check("filled", r["status"] == "fill")
check("entry at the buyers' VWAP of t + 2", abs(r["entry"] - 100.02) < 1e-9 and r["E"] == x["t"] + 2 * MIN)
check("exit at the sellers' VWAP of the exit bar", abs(r["exit"] - 99.98) < 1e-9 and r["X"] == x["xb"])
check("notional capped at $1,000", r["notional"] == 1000.0)
ret = S.ret_of(1, r["entry"], r["exit"], 0.0)
check("net return of a flat round trip", abs(ret - (99.98 / 100.02 - 1 - 0.0005 * (1 + 99.98 / 100.02))) < 1e-12)
check("perp move zero on flat prices", abs(r["perp_move"]) < 1e-12 and r["liq_p"] is False)
check("info exits present", all(r["info"][str(k)] is not None for k in S.P["info_exit_min"]))
thin = bars(vol=10.0)
check("thin when the cap is under $100", S.trade(thin, x, [])["status"] == "thin")
b2 = bars()
ix = b2.idx(x["xb"])
b2.O[ix] = NAN
r2 = S.trade(b2, x, [])
check("missing exit bar: the next one", r2["status"] == "fill" and r2["X"] == x["xb"] + MIN)
b3 = bars()
i0 = b3.idx(x["t"] + 2 * MIN)
b3.L[i0 + 1] = 80.0
check("liquidated below the level", S.trade(b3, x, [])["liq_p"] is True)
fund = [(x["t"] + 3 * MIN, 0.001)]
r4 = S.trade(bars(), x, fund)
check("funding inside the hold is summed", abs(r4["funding"] - 0.001) < 1e-12)
check("a sell pays the sellers' VWAP and exits at the buyers'",
      abs(S.trade(bars(), dict(sigs2[0]), [])["entry"] - 99.98) < 1e-9)

# ---- the book (rule 12)
rows = [{"sym": f"S{i}", "t": t11, "g": -0.003 - 0.001 * i, "X": t11 + 10 * MIN} for i in range(7)]
rows.append({"sym": "S6", "t": t11 + 5 * MIN, "g": -0.02, "X": t11 + 20 * MIN})
rows.append({"sym": "S6", "t": t11 + 10 * MIN, "g": -0.02, "X": t11 + 20 * MIN})
rows.append({"sym": "S0", "t": t11 + 11 * MIN, "g": -0.02, "X": t11 + 20 * MIN})
book = S.take_book(rows)
check("5 slots by largest gap", [r["sym"] for r in book[:5]] == ["S6", "S5", "S4", "S3", "S2"])
check("one position a symbol; a slot frees at the exit bar's close",
      [(r["sym"], r["t"]) for r in book[5:]] == [("S6", t11 + 10 * MIN), ("S0", t11 + 11 * MIN)])
print("all", ok, "checks passed; book rows", [(r["sym"], (r["t"] - t11) // MIN) for r in book])
