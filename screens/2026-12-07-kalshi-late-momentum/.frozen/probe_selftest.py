"""Screen 36 self-test (synthetic games only; reads no download, no price, no score, no result of a real game).

    .venv/bin/python -I lab/tick.py --run screens 2026-12-07-kalshi-late-momentum/probe_selftest.py

Loads screen.py's functions and checks rules 2-5 and 9 on hand-made quotes and plays. Prints "all ok" or fails."""
from __future__ import annotations

import importlib.util
from collections import Counter

from lab import common as c

HERE = c.ROOT / "screens" / "2026-12-07-kalshi-late-momentum"
spec = importlib.util.spec_from_file_location("screen36", HERE / "screen.py")
S = importlib.util.module_from_spec(spec)
spec.loader.exec_module(S)


def check(cond, what):
    if not cond:
        raise SystemExit(f"FAILED: {what}")
    print("ok:", what)


def main() -> None:
    T0 = 1_700_000_040
    check(T0 % 60 == 0, "T0 on a whole minute")
    # fee and payout (rule 9, Costs)
    check(abs(S.fee(0.5) - 0.88) < 1e-9, "fee at 50c for 50 contracts is $0.88")
    check(abs(S.fee(0.57) - 0.86) < 1e-9, "fee at 57c for 50 contracts is $0.86")
    check(S.payout({"result": "yes"}) == 1.0 and S.payout({"result": "no"}) == 0.0, "payout yes/no")
    check(S.payout({"result": "scalar", "sv": "0.42"}) == 0.42, "payout scalar")
    check(S.payout({}) is None, "payout unresolved")
    # clocks
    check(S.secs_left("KXNBAGAME", 4, "5:00") == 300, "NBA clock 5:00 = 300 s left")
    check(S.secs_left("KXNBAGAME", 4, "12.5") == 12.5, "NBA clock 12.5 = 12.5 s left")
    check(S.secs_left("KXNHLGAME", 3, "19:47") == 13, "NHL elapsed 19:47 in P3 = 13 s left")
    check(S.secs_left("KXNHLGAME", 4, "3:30") == 90, "NHL elapsed 3:30 in OT = 90 s left")
    check(S.secs_left("KXNHLGAME", 5, "0:00") is None, "NHL shootout has no clock")
    # a synthetic NBA game: B = T0; the team of market A rises 12c between T0+120 and T0+300
    g = {"series": "KXNBAGAME", "event": "EV1",
         "markets": {"EV1-A": {"close": T0 + 3000, "settle": T0 + 3100, "result": "yes"},
                     "EV1-B": {"close": T0 + 3000, "settle": T0 + 3100, "result": "no"}}}
    plays = [[T0 - 100, T0 - 100, 3, "0.0", 0, 0], [T0, T0, 4, "12:00", 0, 0], [T0 + 600, T0 + 600, 4, "6:00", 0, 0],
             [T0 + 1500, T0 + 1500, 4, "0.0", 0, 0]]
    first, b = S.window_start(g, plays)
    check(b == T0 and first == T0 + 120, "window starts 2 minutes after the first final-period stamp")
    ok, left = S.in_progress(g, S.State(plays).at(T0 + 60))
    check(ok and left == 720, "state a minute after B is the final period with 12:00 left")
    ok, _ = S.in_progress(g, S.State(plays).at(T0 + 1600))
    check(not ok, "state after the 0.0 play is not in progress")
    ok, _ = S.in_progress(g, S.State(plays).at(T0 - 50))
    check(not ok, "state before B is not in progress")
    qa = S.Quotes([[T0 + 120, 0.40, 0.42], [T0 + 300, 0.52, 0.54], [T0 + 360, 0.55, 0.57]])
    qb = S.Quotes([[T0 + 120, 0.58, 0.60], [T0 + 300, 0.46, 0.48], [T0 + 360, 0.43, 0.45]])
    check(qa.at(T0 + 330) == (0.52, 0.54), "quote is the last candle at or before T")
    check(qa.at(T0 + 360 + 600) is None, "a candle 600 s old is too old")
    check(qa.at(T0 + 360 + 599) == (0.55, 0.57), "a candle 599 s old still counts")
    cnt = Counter()
    cs = S.signals(g, first, b, plays, {"EV1-A": qa, "EV1-B": qb}, cnt)
    fills = [x for x in cs if x["status"] == "filled"]
    check([y["t"] for y in cs] == [T0 + 300, T0 + 360, T0 + 420] and len(fills) == 3
          and all(y["ticker"] == "EV1-A" for y in cs),
          "every signal minute is listed (rule 6 keeps the first): 3 minutes, all on the riser, all filled")
    x = fills[0]
    check(x["ticker"] == "EV1-A" and x["t"] == T0 + 300 and x["f"] == T0 + 360, "signal on the riser, fill a minute later")
    check(abs(x["q"] - 0.57) < 1e-9 and abs(x["rise"] - 0.12) < 1e-9, "fill at the next minute's ask; rise 12c")
    check(x["other"] == "EV1-B", "mirror market recorded")
    pnl = 50 * (1.0 - x["q"]) - S.fee(x["q"])
    check(abs(pnl - 20.64) < 1e-9, "P&L of a winning fill at 57c is $20.64")
    inf = S.info(x, g, {"EV1-A": qa, "EV1-B": qb})
    check(abs(inf["pnl_mid_dec"] - 50 * (1 - 0.53)) < 1e-9, "decision-minute midpoint P&L")
    check(abs(inf["pnl_mid_fill"] - 50 * (1 - 0.56)) < 1e-9, "fill-minute midpoint P&L")
    check(abs(inf["pnl_mirror"] - (50 * (0 - 0.45) - S.fee(0.45))) < 1e-9, "mirror: the faller at its own ask")
    # a wide quote blocks the signal; a fall is not a signal; an ask above 90c is not a signal
    qw = S.Quotes([[T0 + 120, 0.40, 0.42], [T0 + 300, 0.50, 0.56], [T0 + 360, 0.55, 0.57]])
    cs = S.signals(g, first, b, plays, {"EV1-A": qw, "EV1-B": S.Quotes([])}, Counter())
    check(cs and all(y["t"] != T0 + 300 for y in cs) and cs[0]["t"] == T0 + 360,
          "a quote wider than 3c gives no signal at its minute; the next minute with tight quotes does")
    qh = S.Quotes([[T0 + 120, 0.79, 0.80], [T0 + 300, 0.90, 0.91], [T0 + 360, 0.92, 0.93]])
    cs = S.signals(g, first, b, plays, {"EV1-A": qh, "EV1-B": S.Quotes([])}, Counter())
    check(not cs, "an ask above 90c at the decision gives no signal")
    qo = S.Quotes([[T0 + 120, 0.70, 0.71], [T0 + 300, 0.81, 0.82], [T0 + 360, 0.91, 0.92]])
    cs = S.signals(g, first, b, plays, {"EV1-A": qo, "EV1-B": S.Quotes([])}, Counter())
    check(len(cs) == 1 and cs[0]["status"] == "out_of_band_at_fill", "an ask above 90c at the fill is no fill")
    # the market closes before the fill minute: no decision for it
    g2 = {"series": "KXNBAGAME", "event": "EV2",
          "markets": {"EV2-A": {"close": T0 + 340, "settle": None, "result": "yes"}}}
    cs = S.signals(g2, first, b, plays, {"EV2-A": qa}, Counter())
    check(not cs, "no decision when the market closes before the fill minute")
    print("all ok")


if __name__ == "__main__":
    main()
