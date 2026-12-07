"""Screen S = 39: checks of screen.py's rule functions on made-up bars. Reads no market data.
    --run screens 2026-12-07-news-shock/probe_selftest.py
"""
from __future__ import annotations

import math
import sys
from array import array
from datetime import timedelta

from lab import common as c

sys.path.insert(0, str(c.ROOT / "screens" / "2026-12-07-news-shock"))
import screen as S  # noqa: E402

N = S.NMIN
ok = []


def fake(price_path, qvol=1e6, buy_share=0.5) -> S.Bars:
    b = object.__new__(S.Bars)
    b.sym = "FAKE"
    for k in ("o", "h", "l", "c", "v", "q", "vb", "qb"):
        setattr(b, k, array("d", [S.NAN]) * N)
    for i, (o, h, l, cl) in price_path.items():
        b.o[i], b.h[i], b.l[i], b.c[i] = o, h, l, cl
        px = (o + cl) / 2
        b.q[i], b.v[i] = qvol, qvol / px
        b.qb[i], b.vb[i] = qvol * buy_share, qvol * buy_share / (px * 1.0005)
    b.fund = []
    return b


def check(name, cond):
    ok.append((name, bool(cond)))
    print(("ok  " if cond else "FAIL") + " " + name)


dec = S.BASE + timedelta(days=40)
i0 = S.idx(dec) + 1
flat = {i: (100.0, 100.1, 99.9, 100.0) for i in range(i0 - 5, i0 + 72 * 60 + 100)}
b = fake(flat)
sig = 0.03
r = S.leg(b, dec, 1, 1250.0, sig, 24)
check("flat long: horizon exit", r["how"] == "horizon")
check("flat long: loses about the fees and the half spread", -0.003 < r["r"] < -0.0009)
rs = S.leg(b, dec, -1, 1250.0, sig, 24)
check("flat short: horizon exit, small loss", rs["how"] == "horizon" and -0.003 < rs["r"] < 0)

up = dict(flat)
for i in range(i0 + 60, i0 + 72 * 60 + 100):
    up[i] = (110.0, 110.1, 109.9, 110.0)
b2 = fake(up)
r = S.leg(b2, dec, 1, 1250.0, sig, 24)
check("10% rise: long gains about 10%", 0.095 < r["r"] < 0.101)
rs = S.leg(b2, dec, -1, 1250.0, sig, 24)
check("10% rise: short stopped near 2 sigma (6.2%)", rs["how"] == "stop" and -0.11 < rs["r"] < -0.05)

crash = dict(flat)
crash[i0 + 30] = (100.0, 100.0, 70.0, 75.0)
for i in range(i0 + 31, i0 + 72 * 60 + 100):
    crash[i] = (75.0, 75.1, 74.9, 75.0)
b3 = fake(crash)
r = S.leg(b3, dec, 1, 1250.0, sig, 24)
check("30% one-minute crash: long liquidated at 5x", r["liq"] and r["how"] == "stop")
row = {"u": "crypto", "res": {"1": [r, r]}}
rr, pnl = S.ev_pnl(row, 1, 1.0, 5)
check("liquidated legs lose the slot margin", abs(pnl + 500.0) < 1e-6)
rr, pnl1 = S.ev_pnl(row, 1, 1.0, 1)
check("at leverage 1 no liquidation, P&L = $500 x return", abs(pnl1 - 500.0 * r["r"]) < 1e-6)

b4 = fake(flat)
b4.fund = [(int((dec + timedelta(hours=8)).timestamp()), 0.001)]
rl = S.leg(b4, dec, 1, 1250.0, sig, 24)
rsh = S.leg(b4, dec, -1, 1250.0, sig, 24)
check("funding: a long pays a positive rate", abs((rl["r"] - S.leg(b, dec, 1, 1250.0, sig, 24)["r"]) + 0.001) < 1e-9)
check("funding: a short receives it", abs((rsh["r"] - S.leg(b, dec, -1, 1250.0, sig, 24)["r"]) - 0.001) < 1e-9)

thin = fake(flat, qvol=100.0)
check("thin bars: no fill", S.leg(thin, dec, 1, 1250.0, sig, 24) is None)

gap = {i: v for i, v in flat.items() if i < i0 + 24 * 60 or i > i0 + 24 * 60 + 70}
check("no bar within 60 minutes of the horizon: unresolved", S.leg(fake(gap), dec, 1, 1250.0, sig, 24).get("unresolved"))

d = S.BASE + timedelta(days=40)
sq = {}
for k in range(-31 * 24 * 60, 10):
    p = 100.0 * (1.01 if (k // 60) % 2 else 1.0)   # +1% and back, hour by hour
    sq[S.idx(d) + k] = (p, p, p, p)
s24 = S.sigma24(fake(sq), d)
check("sigma24 of a +-1% hourly zigzag is about sqrt(24) x 1%", s24 is not None and 0.045 < s24 < 0.052)

bad = [n for n, v in ok if not v]
print("ok" if not bad else f"FAILED: {bad}")
sys.exit(1 if bad else 0)
