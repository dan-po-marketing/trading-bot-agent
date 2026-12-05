"""Self-test of screen.py's rule functions on synthetic data (no download, no market data).

    --run screens 2026-12-05-kalshi-late-leader/probe_selftest.py

Imports screen.py (it reads only params.json at import) and checks the clock parsing, the fee, the binomial z, the
state / signal / fill logic of rules 4-11 and the clock check of rule 13 on a made-up game."""
from __future__ import annotations

import importlib.util
import math

from lab import common as c

spec = importlib.util.spec_from_file_location("scr", c.ROOT / "screens" / "2026-12-05-kalshi-late-leader" / "screen.py")
S = importlib.util.module_from_spec(spec)
spec.loader.exec_module(S)


def main() -> None:
    assert S.secs_left("KXNBAGAME", 4, "4:59") == 299
    assert S.secs_left("KXNBAGAME", 4, "12.5") == 12.5
    assert S.secs_left("KXNHLGAME", 3, "16:00") == 240
    assert S.secs_left("KXNHLGAME", 4, "3:30") == 90
    assert S.secs_left("KXNHLGAME", 5, "0:00") is None
    assert S.fee(0.97) == 0.21 and S.fee(0.95) == 0.34 and S.fee(0.98) == 0.14, (S.fee(0.97), S.fee(0.95), S.fee(0.98))
    z0 = S.binom_z(200, 0, 0.028)
    z5 = S.binom_z(200, 5, 0.028)
    assert z0 > 2.64 > z5 > -1, (z0, z5)
    assert S.norm("Sacramento St.") == S.norm("Sacramento Saint") == "sacramento state"
    assert S.ev_date("KXNBAGAME-26NOV22BOSGSW") == "20261122"
    # a made-up NBA game: home leads 100-90 with 5:30 left, then 4:50, 3:00; trailing side cuts to 100-98 at 1:00
    base = 1_800_000_000 - 1_800_000_000 % 60
    plays = []
    mx = 0
    for k, (dt, per, ck, h, a) in enumerate([(0, 3, "0:00", 80, 75), (60, 4, "5:30", 100, 90), (120, 4, "4:50", 100, 90),
                                             (300, 4, "3:00", 100, 92), (600, 4, "1:00", 100, 98),
                                             (900, 4, "0:00", 104, 98)]):
        mx = max(mx, base + dt)
        plays.append([base + dt, mx, per, ck, h, a])
    g = {"series": "KXNBAGAME", "event": "E", "side": {"H": "home", "A": "away"}, "close": base + 1000,
         "markets": {"H": {"close": base + 1000, "settle": base + 1600, "result": "yes", "sv": None},
                     "A": {"close": base + 1000, "settle": base + 1600, "result": "no", "sv": None}}}
    qh = [[base + m * 60, 0.95, 0.97] for m in range(0, 17)]
    qa = [[base + m * 60, 0.03, 0.05] for m in range(0, 17)]
    qs = {"H": S.Quotes(qh), "A": S.Quotes(qa)}
    cs, cnt = S.candidates(g, plays, qs)
    first = cs[0]
    # state at T needs a play stamped <= T - 120: the 4:50 play (base+120) is first usable at T = base + 240
    assert first["t"] == base + 240 and first["status"] == "filled" and first["q"] == 0.97, first
    assert all(x["ticker"] == "H" for x in cs)
    assert all(x["t"] < g["close"] for x in cs)
    # a state older than 300 s is refused: no candidate after the 1:00 play's minute + 300 s unless a newer play
    assert max(x["t"] for x in cs) <= base + 900 + 120 + 300
    # rule 13: a lead flip from home to away when home's midpoint was >= 60c, market flips 30 s later
    p2 = [[base, base, 4, "6:00", 50, 48], [base + 400, base + 400, 4, "2:00", 50, 52]]
    q2h = [[base + m * 60, 0.70, 0.72] for m in range(0, 7)] + [[base + 420, 0.30, 0.32]]
    d = S.align_delays(g, p2, {"H": S.Quotes(q2h), "A": S.Quotes(qa)})
    assert d == [20], d
    print("selftest ok:", len(cs), "candidate minutes; fee 97c", S.fee(0.97), "z0", round(z0, 2), "z5", round(z5, 2))


if __name__ == "__main__":
    main()
