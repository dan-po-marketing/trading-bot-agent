"""Self-test of screen.py's rule functions on made-up bars (no archive file is read). Director, 2026-12-07.

    --run screens 2026-12-07-perp-forced-selling/probe_selftest.py
"""
from __future__ import annotations

import importlib.util
import math
from array import array

from lab import common as c

HERE = c.ROOT / "screens" / "2026-12-07-perp-forced-selling"
spec = importlib.util.spec_from_file_location("scr", HERE / "screen.py")
scr = importlib.util.module_from_spec(spec)
spec.loader.exec_module(scr)
MIN = scr.MIN
NAN = float("nan")


def fake(n: int, base: int, price_fn, buy_frac=0.5, vol_usd=2_000_000.0):
    b = scr.Bars.__new__(scr.Bars)
    b.base, b.n, b.months_found = base, n, 0
    b.O, b.H, b.L, b.C, b.V, b.QV, b.TB, b.TQ = (array("d", [NAN]) * n for _ in range(8))
    for i in range(n):
        o, h, l, cl = price_fn(i)
        b.O[i], b.H[i], b.L[i], b.C[i] = o, h, l, cl
        mid = (o + cl) / 2
        b.QV[i] = vol_usd
        b.V[i] = vol_usd / mid
        b.TQ[i] = vol_usd * buy_frac
        b.TB[i] = b.TQ[i] / (mid * 1.0001)     # buyers pay 1 bp over the mid
    return b


def check(name, cond):
    print(("ok   " if cond else "FAIL ") + name)
    return cond


def main():
    ok = True
    base = 1_700_000_000_000 - 1_700_000_000_000 % 86_400_000
    flat = fake(400, base, lambda i: (100.0, 100.2, 99.8, 100.0))
    p = scr.position(flat, base + 10 * MIN, 0.01)
    ok &= check("horizon exit on a flat path", p["status"] == "fill" and p["exit_kind"] == "horizon"
                and p["X"] == base + (10 + 240) * MIN)
    ok &= check("entry is the taker-buy VWAP (1 bp over the mid)", abs(p["entry"] - 100.01) < 1e-6)
    ok &= check("no liquidation on a flat path", not p["liq_p"] and not p["liq_s"])
    # a path that falls 5% at minute 60 after entry: stop at 4 sigma (sigma 1%) = entry * exp(-0.04)
    def falling(i):
        if i < 70:
            return (100.0, 100.1, 99.9, 100.0)
        return (95.0, 95.1, 94.9, 95.0)
    st = fake(400, base, falling)
    p2 = scr.position(st, base + 10 * MIN, 0.01)
    ok &= check("stop exit at the first bar under the stop", p2["exit_kind"] == "stop" and p2["X"] == base + 70 * MIN)
    ok &= check("stop fill = min(stop, open, sell VWAP)", abs(p2["exit"] - min(p2["stop"], 95.0, p2["exit"])) < 1e-9
                and p2["exit"] <= 95.0 + 1e-9)
    # a crash of 25% within one minute: liquidated at leverage 5
    def crash(i):
        if i < 50:
            return (100.0, 100.1, 99.9, 100.0)
        return (100.0, 100.0, 74.0, 80.0)
    cr = fake(400, base, crash)
    p3 = scr.position(cr, base + 10 * MIN, 0.01)
    ok &= check("a 26% one-minute crash liquidates (5x, 1% maintenance)", p3["liq_p"] and p3["liq_s"])
    thin = fake(400, base, lambda i: (100.0, 100.2, 99.8, 100.0), vol_usd=20_000.0)
    p4 = scr.position(thin, base + 10 * MIN, 0.01)
    ok &= check("thin minute: no fill when $5,000 > 10% of taker-buy volume", p4["status"] == "thin")
    r = dict(p, funding=0.0001)
    expect = p["exit"] / p["entry"] - 1 - 0.0005 * (1 + p["exit"] / p["entry"]) - 0.0001
    ok &= check("unlevered net return (rule 10)", abs(scr.ret(r, "p") - expect) < 1e-12)
    # sigma: alternating +1% / -1% hourly log returns -> sd about 1%
    n = 40 * 1440
    alt = fake(n, base, lambda i: (100.0,) * 4)
    for i in range(n):
        hour = i // 60
        v = 100.0 * math.exp(0.01 * (hour % 2))
        alt.O[i] = alt.H[i] = alt.L[i] = alt.C[i] = v
    sd = scr.sigma_by_day(alt, [base + 35 * 86_400_000, base + 10 * 86_400_000])
    ok &= check("sigma ~ 1% with 720 hours", abs(sd[base + 35 * 86_400_000] - 0.01) < 0.0005)
    ok &= check("no sigma with under 600 hours", sd[base + 10 * 86_400_000] is None)
    print("all ok" if ok else "SOME CHECKS FAILED")


if __name__ == "__main__":
    main()
