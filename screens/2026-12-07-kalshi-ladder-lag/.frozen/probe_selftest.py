"""Self-test of screen.py on synthetic numbers only (no network, no market data). Director, 2026-12-07.

Checks the fee, the candle parsing, the standing-quote grid, the strike selection, rules 3-8 (signal, fill, miss,
NO side, the anchor filter, the placebo arm, the lag measure) and the bookkeeping, on a made-up perp path and made-up
quotes.

    --run screens 2026-12-07-kalshi-ladder-lag/probe_selftest.py
"""
from __future__ import annotations

import importlib.util
import io
import json
import math
import zipfile
from collections import Counter

from lab import common as c

HERE = c.ROOT / "screens" / "2026-12-07-kalshi-ladder-lag"
spec = importlib.util.spec_from_file_location("screen41", HERE / "screen.py")
S = importlib.util.module_from_spec(spec)
spec.loader.exec_module(S)

out: dict = {}


def check(name: str, cond: bool, info=None) -> None:
    out[name] = {"ok": bool(cond), "info": info}
    print(("ok  " if cond else "FAIL"), name, "" if info is None else info)


# ---- fee and parsing
check("fee_50c", abs(S.fee(0.50) - 0.44) < 1e-9, S.fee(0.50))
check("fee_5c", abs(S.fee(0.05) - 0.09) < 1e-9, S.fee(0.05))
check("fee_51c", abs(S.fee(0.51) - 0.44) < 1e-9, S.fee(0.51))
check("dollars", S.dollars({"close_dollars": "0.5100"}) == 0.51 and S.dollars({"close": 51}) == 0.51
      and S.dollars({}) is None and S.dollars(None) is None)
check("strike_custom", abs(S.strike_of({"floor_strike": None, "ticker": "KXDOGED-26DEC0517-T0.0949999"}) - 0.0949999)
      < 1e-12)
check("strike_floor", S.strike_of({"floor_strike": 38500, "ticker": "KXBTCD-26DEC0517-T38499.99"}) == 38500.0)

buf = io.BytesIO()
with zipfile.ZipFile(buf, "w") as z:
    z.writestr("x.csv", "open_time,open,high,low,close,volume,close_time,quote_volume,count,tbv,tbqv,ignore\n"
                        "1759795200000,1,1,1,1.5,1,1759795259999,1,7,1,1,0\n")
rows = S.csv_rows(buf.getvalue())
check("csv_header_dropped", len(rows) == 1 and rows[0][4] == "1.5" and rows[0][8] == "7", rows)

# ---- a made-up perp: alternating +-0.0005 log returns, then a jump in the minute ending at C - 45 minutes
C = S.T0 + 10 * 86400 + 12 * 3600


def make_perp(jump: float, at_tau: int = 45, noise: float = 0.0005) -> S.Perp:
    p = S.Perp.__new__(S.Perp)
    close = [math.nan] * S.NMIN
    cnt = [0] * S.NMIN
    i0, i1 = S.Perp.i_end(C - 200 * 60), S.Perp.i_end(C)
    ij = S.Perp.i_end(C - at_tau * 60)
    x = math.log(100.0)
    for i in range(i0, i1 + 1):
        x += noise if i % 2 else -noise
        if i == ij:
            x += jump
        close[i] = math.exp(x)
        cnt[i] = 5
    p.close, p.count, p._sig = close, cnt, {}
    p.logc = [math.log(v) if v == v and v > 0 else math.nan for v in close]
    return p


flat = make_perp(0.0)
quiet = make_perp(0.0, noise=0.0)
up = make_perp(0.004)
down = make_perp(-0.004)
sg = up.sigma(C - 45 * 60)
check("sigma_with_jump", 0.0006 < sg < 0.0009, sg)
check("sigma_flat", abs(flat.sigma(C - 45 * 60) - 0.0005) < 0.00002, flat.sigma(C - 45 * 60))
check("logp_needs_trade", flat.logp(C - 45 * 60) is not None)

# ---- quote grid
m = 60
rows_static = [[C - 59 * m, 0.49, 0.51]]
g = S.quote_grid(rows_static, C)
check("grid_len", len(g) == 54, len(g))
check("grid_standing", g[0] == (0.49, 0.51) and g[-1] == (0.49, 0.51))
g2 = S.quote_grid([[C - 50 * m, 0.40, 0.45], [C - 58 * m, 0.30, 0.35]], C)
check("grid_before_first_and_order", g2[0] == (0.30, 0.35) and g2[6] == (0.40, 0.45) and g2[5] == (0.30, 0.35), g2[:8])
g3 = S.quote_grid([[C - 40 * m, 0.40, 0.45]], C)
check("grid_none_before_first", g3[0] is None and g3[16] == (0.40, 0.45))

E = {"series": "KXBTCD", "event": "TEST-1", "close": C, "open": C - 60 * m}
ST = [["TK1", 100.0, "yes"]]


def run(perp, rows, arm="rule", res="yes", series="KXBTCD"):
    e = dict(E, series=series)
    cnt = Counter()
    pos = S.scan(e, [["TK1", 100.0, res]], {"TK1": S.quote_grid(rows, C)}, perp, arm, cnt)
    return pos, cnt


# 1. stale quote after an up jump: YES at the ask one minute later; quote catches up 3 minutes after the fill
p1, c1 = run(up, [[C - 59 * m, 0.49, 0.51], [C - 41 * m, 0.79, 0.81]])
check("signal_yes_at_tau45", p1 is not None and p1["side"] == "yes" and p1["tau"] == 45 and p1["fill"] == 0.51,
      None if p1 is None else {k: p1[k] for k in ("side", "tau", "fill", "edge", "p")})
check("pnl_yes", p1 is not None and abs(p1["pnl"] - (25 * 0.49 - 0.44)) < 1e-9, None if p1 is None else p1["pnl"])
check("pnl_stress_yes", p1 is not None and abs(p1["pnl_stress"] - (25 * 0.48 - 0.44)) < 1e-9,
      None if p1 is None else p1["pnl_stress"])
check("lag_yes", p1 is not None and abs(p1["lag_c"] - 30.0) < 1e-6, None if p1 is None else p1["lag_c"])
check("no_signal_before_jump", c1["rule_signals"] == 1 and c1["rule_decision_minutes"] == 6, dict(c1))
p1l, _ = run(up, [[C - 59 * m, 0.49, 0.51]], res="no")
check("loss_when_side_loses", p1l is not None and abs(p1l["pnl"] - (-25 * 0.51 - 0.44)) < 1e-9)

# 2. the ask moves up 9c before the fill: missed, then a new signal at the next minute fills at the new ask
p2, c2 = run(up, [[C - 59 * m, 0.49, 0.51], [C - 44 * m, 0.55, 0.60]])
check("miss_then_fill", p2 is not None and c2["rule_missed"] == 1 and p2["tau"] == 44 and p2["fill"] == 0.60,
      None if p2 is None else {"tau": p2["tau"], "fill": p2["fill"], "counts": dict(c2)})

# 3. down jump: NO at 1 - bid
p3, _ = run(down, [[C - 59 * m, 0.49, 0.51]], res="no")
check("signal_no", p3 is not None and p3["side"] == "no" and abs(p3["fill"] - 0.51) < 1e-9 and p3["win"] == 1.0,
      None if p3 is None else {k: p3[k] for k in ("side", "fill", "win", "pnl")})

# 4. no perp move: no signal (sigma floored); a 1-minute wiggle signals only near the close; placebo: no signal
p4, c4 = run(quiet, [[C - 59 * m, 0.49, 0.51]])
check("quiet_no_signal", p4 is None and c4["rule_signals"] == 0 and c4["rule_decision_minutes"] == 41, dict(c4))
p4b, c4b = run(flat, [[C - 59 * m, 0.49, 0.51]])
check("wiggle_signals_only_late", p4b is None or p4b["tau"] <= 20, None if p4b is None else p4b["tau"])
p5, c5 = run(up, [[C - 59 * m, 0.49, 0.51]], arm="placebo")
check("placebo_static_no_signal", p5 is None and c5["placebo_signals"] == 0, dict(c5))

# 5. anchor too wide (20c): no model, no signal
p6, _ = run(up, [[C - 59 * m, 0.30, 0.50]])
check("anchor_spread_filter", p6 is None)

# 6. placebo catches a ladder move that the perp did not make (mean reversion of the quote)
p7, _ = run(quiet, [[C - 59 * m, 0.49, 0.51], [C - 40 * m, 0.69, 0.71]], arm="placebo")
check("placebo_reversion_signal", p7 is not None and p7["side"] == "no" and p7["tau"] == 40
      and abs(p7["fill"] - 0.31) < 1e-9, None if p7 is None else {k: p7[k] for k in ("side", "tau", "fill")})

# 7. commodity timing (no 60-second average): still a YES signal at tau 45
p8, _ = run(up, [[C - 59 * m, 0.49, 0.51]], series="KXGOLDH")
check("commodity_yes", p8 is not None and p8["side"] == "yes" and p8["kind"] == "commodity")

# ---- strike selection (rule 2)
ladder = [[f"K{k}", 90 + 0.25 * k, "yes"] for k in range(81)]
pick = S.select({"close": C, "strikes": ladder}, flat)
ks = sorted(x[1] for x in pick)
s_r = flat.price(C - 56 * m)
h = 4 * flat.sigma(C - 56 * m) * math.sqrt(60)
inside = [x for x in ladder if abs(math.log(x[1] / s_r)) <= h]
check("select_band", len(pick) == len(inside) and len(pick) <= 50 and min(ks) < s_r < max(ks),
      {"n": len(pick), "s_r": round(s_r, 4), "lo": ks[0], "hi": ks[-1]})
far = [[f"F{k}", 200 + k, "yes"] for k in range(5)] + [[f"G{k}", 10 + k, "yes"] for k in range(5)]
pick2 = S.select({"close": C, "strikes": far}, flat)
check("select_two_each_side", sorted(x[1] for x in pick2) == [13, 14, 200, 201], sorted(x[1] for x in pick2))

# ---- candle request plan: every request within the cap; every ticker covered from a to b, no gap, no overlap
def plan_ok(minutes: int, ntk: int) -> tuple[bool, int]:
    a = C - 3 * 60 - (minutes - 1) * 60
    b = C - 3 * 60
    tks = [f"T{i}" for i in range(ntk)]
    plan = S.chunk_plan(a, b, tks)
    ok = all(len(p) * ((cb - ca) // 60 + 1) <= 10000 and len(p) <= 100 for p, ca, cb in plan)
    cover = {t: [] for t in tks}
    for p, ca, cb in plan:
        for t in p:
            cover[t].append((ca, cb))
    for t, iv in cover.items():
        iv.sort()
        ok = ok and iv[0][0] == a and iv[-1][1] == b and all(x[1] + 60 == y[0] for x, y in zip(iv, iv[1:]))
    return ok, len(plan)


for mins, ntk, want in ((58, 350, 4), (118, 150, 2), (1498, 350, None), (10138, 350, None), (10198, 50, None)):
    ok, nreq = plan_ok(mins, ntk)
    check(f"chunk_plan_{mins}x{ntk}", ok and (want is None or nreq == want), nreq)

# ---- bookkeeping
pos = [{"date": "2026-10-10", "pnl": 10.0, "series": "A"}, {"date": "2026-10-11", "pnl": -4.0, "series": "B"},
       {"date": "2026-10-11", "pnl": 6.0, "series": "A"}]
bk = S.book(pos)
scale = 30.4375 / 60 / 250 * 100
check("book_pct_month", abs(bk["pct_month"] - 12 * scale) < 1e-9 and bk["units"] == 2, bk["pct_month"])
wb = S.without_best(pos)
check("without_best", abs(wb["pct_month_without_best"] - min(2 * scale, -4 * scale)) < 1e-9, wb)

ok = all(v["ok"] for v in out.values())
c.write_json(HERE / "work" / "selftest.json", {"all_ok": ok, "checks": out})
print("ALL OK" if ok else "SOME FAILED")
