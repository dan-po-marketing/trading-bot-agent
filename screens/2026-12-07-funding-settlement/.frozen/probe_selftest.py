"""Self-test of screen.py's rule functions on made-up bars (no archive file, no price read). Director, 2026-12-07.

    --run screens 2026-12-07-funding-settlement/probe_selftest.py
"""
from __future__ import annotations

import importlib.util
from array import array

from lab import common as c

HERE = c.ROOT / "screens" / "2026-12-07-funding-settlement"
spec = importlib.util.spec_from_file_location("fs_screen", HERE / "screen.py")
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


def bars(n: int, base: int, price: float = 100.0, vol: float = 1000.0) -> S.Bars:
    b = object.__new__(S.Bars)
    b.base, b.n, b.months_found = base, n, 1
    b.O, b.H, b.L, b.C = (array("d", [price]) * n for _ in range(4))
    for i in range(n):
        b.H[i], b.L[i] = price * 1.001, price * 0.999
    b.V = array("d", [vol]) * n                 # coins a minute
    b.QV = array("d", [vol * price]) * n         # quote a minute
    b.TB = array("d", [vol / 2]) * n             # taker-buy coins
    b.TQ = array("d", [vol / 2 * price * 1.0002]) * n   # buyers pay a little above, sellers a little below
    b.QV = array("d", [b.TQ[0] + vol / 2 * price * 0.9998]) * n
    return b


base = 1_700_000_000_000 - 1_700_000_000_000 % (60 * MIN)
T = base + 60 * MIN
b = bars(240, base)
# 1. long: entry at the taker-buy VWAP of T+1, exit at the taker-sell VWAP of T+30
r = S.trade(b, T, 1, [])
check("long fills", r["status"] == "fill")
check("long entry = buy vwap of T+1", abs(r["entry"] - 100.02) < 1e-9 and r["E"] == T + MIN)
check("long exit = sell vwap of T+30", abs(r["exit"] - 99.98) < 1e-9 and r["X"] == T + 30 * MIN)
check("cap is 10% of the decision bar's taker-buy quote", abs(r["cap_usd"] - round(0.1 * 500 * 100.02, 2)) < 1e-6)
check("notional capped at $1,000", r["notional"] == 1000.0)
ret = S.ret_of(1, r["entry"], r["exit"], 0.0)
check("long net return", abs(ret - (99.98 / 100.02 - 1 - 0.0005 * (1 + 99.98 / 100.02))) < 1e-12)
# 2. short: entry at the taker-sell VWAP, exit at the taker-buy VWAP; it pays the same crossing
r = S.trade(b, T, -1, [])
check("short entry = sell vwap", abs(r["entry"] - 99.98) < 1e-9)
check("short exit = buy vwap", abs(r["exit"] - 100.02) < 1e-9)
check("short net return", abs(S.ret_of(-1, 99.98, 100.02, 0.0) - (1 - 100.02 / 99.98 - 0.0005 * (1 + 100.02 / 99.98))) < 1e-12)
check("short receives positive funding", S.ret_of(-1, 100, 100, 0.001) > S.ret_of(-1, 100, 100, 0.0))
# 3. stress prices are the worst trade of each bar
check("long stress entry = high, exit = low", r is not None and S.trade(b, T, 1, [])["entry_s"] == b.H[61]
      and S.trade(b, T, 1, [])["exit_s"] == b.L[90])
check("short stress entry = low, exit = high", r["entry_s"] == b.L[61] and r["exit_s"] == b.H[90])
# 4. thin: the decision bar's taker quote under $2,000 makes a notional under $200
b2 = bars(240, base, vol=10.0)
check("thin skipped", S.trade(b2, T, 1, [])["status"] == "thin")
# 5. missing exit bar: the next bar within 10 minutes
b3 = bars(240, base)
for i in range(90, 93):
    b3.O[i] = NAN
r = S.trade(b3, T, 1, [])
check("exit searched forward", r["status"] == "fill" and r["X"] == T + 33 * MIN)
for i in range(90, 120):
    b3.O[i] = NAN
check("unresolved without an exit bar", S.trade(b3, T, 1, [])["status"] == "unresolved")
# 6. missing decision or entry bar
b4 = bars(240, base)
b4.O[60] = NAN
check("no decision bar", S.trade(b4, T, 1, [])["status"] == "no_bar")
# 7. liquidation: a long at 5x is liquidated at a 19.2% fall after the entry bar
b5 = bars(240, base)
b5.L[70] = 100.02 * 0.8 / 0.99 - 0.01
r = S.trade(b5, T, 1, [])
check("long liquidated", r["liq_p"] is True)
b6 = bars(240, base)
b6.H[70] = 99.98 * 1.2 / 1.01 + 0.01
check("short liquidated", S.trade(b6, T, -1, [])["liq_p"] is True)
check("short not liquidated by a fall", S.trade(b5, T, -1, [])["liq_p"] is False)
# 8. funding during the hold: only settlements after the entry bar's open and at or before the exit bar's open
r = S.trade(b, T, 1, [(T, 0.01), (T + 30 * MIN, 0.002), (T + 31 * MIN, 0.5)])
check("funding window (T excluded, exit-bar open included)", abs(r["funding"] - 0.002) < 1e-12)
# 9. P(x) is the close of the bar opening at x - 1 minute
b7 = bars(240, base)
b7.C[59] = 123.0
check("price at T", b7.price(T) == 123.0)
print("all", ok, "checks ok")
