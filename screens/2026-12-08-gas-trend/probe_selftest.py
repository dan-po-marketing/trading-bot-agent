"""Self-test for screen S = 43 (director, 2026-12-08): made-up numbers only. No network, no market data.

It loads screen.py and checks the rules' functions on synthetic inputs: the fee and the P&L (rule 7), the parsing of
candle sides and of the settlement value's form, the trend, its errors and the probability (rules 2-3), the decision
hours (rule 4), the signal, the fill and the miss (rules 5-6), the batch plan of the candle requests, the ladder's
implied median and the book's arithmetic. It prints one line a check and exits 1 if any check fails.

Run: .venv/bin/python -I lab/tick.py --run screens 2026-12-08-gas-trend/probe_selftest.py
"""
from __future__ import annotations

import importlib.util
import sys
from collections import Counter
from datetime import date, datetime, timedelta, timezone

from lab import common as c

HERE = c.ROOT / "screens" / "2026-12-08-gas-trend"
spec = importlib.util.spec_from_file_location("gas_screen", HERE / "screen.py")
s = importlib.util.module_from_spec(spec)
spec.loader.exec_module(s)
FAILS = []


def check(name: str, cond) -> None:
    print(("ok   " if cond else "FAIL ") + name)
    if not cond:
        FAILS.append(name)


def close(a, b, eps=1e-9) -> bool:
    return a is not None and b is not None and abs(a - b) < eps


def grid(rows):
    rows = sorted(rows)
    return [r[0] for r in rows], [(r[1], r[2]) for r in rows]


def main() -> int:
    # fee and P&L (rule 7)
    check("fee at 0.50 is $0.35", close(s.fee(0.5), 0.35))
    check("fee at 0.90 rounds 0.126 up to $0.13", close(s.fee(0.9), 0.13))
    check("pnl of a win at 0.40", close(s.pnl(True, 0.4), 20 - 8 - s.fee(0.4)))
    check("pnl of a loss at 0.40", close(s.pnl(False, 0.4), -8 - s.fee(0.4)))
    # parsing
    check("candle side close_dollars", close(s.dollars({"close_dollars": "0.4500"}), 0.45))
    check("candle side close in cents", close(s.dollars({"close": 45}), 0.45))
    check("candle side close in dollars", close(s.dollars({"close": "0.45"}), 0.45))
    check("candle side missing", s.dollars(None) is None and s.dollars({}) is None)
    check("value plain", close(s.value("3.123"), 3.123))
    check("value with $", close(s.value("$3.123"), 3.123))
    check("value as a number", close(s.value(3.123), 3.123))
    check("value in cents", close(s.value("312.3"), 3.123))
    check("value missing", s.value(None) is None and s.value("") is None)
    check("event date from ticker", s.ev_date("KXAAAGASD-26DEC07") == date(2026, 12, 7))
    check("event date bad ticker", s.ev_date("KXAAAGASD") is None)
    # trend, errors, probability (rules 2-3): a series falling 1c a day
    d0 = date.fromisoformat(s.P["date_from"])
    iso = lambda i: (d0 + timedelta(days=i)).isoformat()  # noqa: E731
    A = {iso(i): 3.5 - 0.01 * i for i in range(90)}
    r = s.inputs(A, iso(60))
    check("inputs valid at day 60", not isinstance(r, str))
    F, mu, errs = r
    check("trend is -1c a day", close(mu, -0.01))
    check("forecast is A(D-1) - 1c", close(F, A[iso(59)] - 0.01))
    check("42 errors, all zero", len(errs) == 42 and max(abs(e) for e in errs) < 1e-9)
    rp = s.inputs(A, iso(60), False)
    check("placebo trend 0, forecast A(D-1)", rp[1] == 0.0 and close(rp[0], A[iso(59)]))
    check("placebo errors all -1c", len(rp[2]) == 42 and all(close(e, -0.01) for e in rp[2]))
    check("first eligible date is day 36", s.inputs(A, iso(35)) == "few_errors" and not isinstance(s.inputs(A, iso(36)), str))
    check("day 7 lacks trend inputs", s.inputs(A, iso(7)) == "no_trend_inputs")
    gap = dict(A)
    del gap[iso(55)]
    check("a missing A(D-3) skips the event", s.inputs(gap, iso(58)) == "no_trend_inputs")
    r2 = s.inputs(gap, iso(70))
    check("a gap removes its 9 dates from the errors", not isinstance(r2, str) and len(r2[2]) == 42)
    check("errors use only dates before D", s.inputs({**A, iso(60): 99.0}, iso(60))[2] == errs)
    check("P strictly greater: all above", close(s.prob(3.0, [0.0] * 42, 2.995), 42.5 / 43))
    check("P strictly greater: equal is not above", close(s.prob(3.0, [0.0] * 42, 3.0), 0.5 / 43))
    check("P half split", close(s.prob(3.0, [-0.01] * 21 + [0.01] * 21, 3.0), 21.5 / 43))
    # decision hours (rule 4): open 12:00 UTC on D-1, previous expiry 14:00 UTC, close 03:59 UTC on D
    t0 = int(datetime(2026, 6, 1, 12, tzinfo=timezone.utc).timestamp())
    ev = {"event": "KXAAAGASD-26JUN02", "date": "2026-06-02", "open": t0, "close": t0 + 16 * 3600 - 60,
          "exp": t0 + 26 * 3600, "A": None, "strikes": []}
    prev = {"exp": t0 + 2 * 3600}
    hrs = s.decision_hours(ev, prev)
    check("12 decision hours 15:00..02:00 UTC", len(hrs) == 12 and hrs[0] == t0 + 3 * 3600 and hrs[-1] == t0 + 14 * 3600)
    check("no previous event, no hours", s.decision_hours(ev, None) == [])
    prev_late = {"exp": t0 + 2 * 3600 + 45 * 60}
    check("previous expiry 14:45 -> first hour 16:00", s.decision_hours(ev, prev_late)[0] == t0 + 4 * 3600)
    # signal, fill, miss (rules 5-7). F = 3.02, errors 0: P(3.00) = 42.5/43, P(3.02) = 0.5/43.
    t = hrs[0]
    ev["strikes"] = [["A-T3.00", 3.00, "yes", "markets"], ["A-T3.02", 3.02, "no", "markets"]]
    grids = {"A-T3.00": grid([(t - 600, 0.90, 0.92)]),
             "A-T3.02": grid([(t - 300, 0.70, 0.72), (t + 60, 0.695, 0.72)])}
    cnt = Counter()
    p = s.scan(ev, prev, grids, (3.02, -0.01, [0.0] * 42), cnt, "rule")
    check("signal takes NO on 3.02 at the first hour", p is not None and p["side"] == "no" and p["t"] == t)
    check("decision price 1 - bid = 0.30, fill 1 - 0.695", p and close(p["decision_price"], 0.30) and close(p["fill"], 0.305))
    check("won and pnl", p and p["won"] and close(p["pnl"], round(20 - 20 * 0.305 - s.fee(0.305), 4)))
    check("stress pnl at +1c", p and close(p["pnl_stress"], round(20 - 20 * 0.315 - s.fee(0.315), 4)))
    # the fill one minute later is 2c worse: missed, and the next hour fills
    grids2 = {"A-T3.00": grid([(t - 600, 0.90, 0.92)]),
              "A-T3.02": grid([(t - 300, 0.70, 0.72), (t + 60, 0.68, 0.72), (t + 3000, 0.70, 0.72)])}
    cnt2 = Counter()
    p2 = s.scan(ev, prev, grids2, (3.02, -0.01, [0.0] * 42), cnt2, "rule")
    check("2c slip is missed, next hour fills", cnt2["missed"] == 1 and p2 is not None and p2["t"] == t + 3600
          and close(p2["fill"], 0.30))
    # YES side: P(3.00) = 0.988 against ask 0.85 -> edge 0.138; NO on 3.02 removed (bid 0)
    grids3 = {"A-T3.00": grid([(t - 600, 0.83, 0.85)]), "A-T3.02": grid([(t - 300, 0.0, 0.05)])}
    p3 = s.scan(ev, prev, grids3, (3.02, -0.01, [0.0] * 42), Counter(), "rule")
    check("YES on 3.00 at the ask", p3 is not None and p3["side"] == "yes" and close(p3["fill"], 0.85) and p3["won"])
    # edge below 8c: no position
    grids4 = {"A-T3.00": grid([(t - 600, 0.90, 0.92)]), "A-T3.02": grid([(t - 300, 0.0, 0.05)])}
    check("edge 6.8c: no position", s.scan(ev, prev, grids4, (3.02, -0.01, [0.0] * 42), Counter(), "rule") is None)
    # crossed quote gives nothing
    cnt5 = Counter()
    grids5 = {"A-T3.00": grid([(t - 600, 0.90, 0.92)]), "A-T3.02": grid([(t - 300, 0.72, 0.70)])}
    check("crossed quote skipped", s.scan(ev, prev, grids5, (3.02, -0.01, [0.0] * 42), cnt5, "rule") is None
          and cnt5["crossed_quote"] >= 1)
    # a quote that appears only after t is not used at t
    grids6 = {"A-T3.02": grid([(t + 60, 0.70, 0.72)])}
    p6 = s.scan(ev, prev, grids6, (3.02, -0.01, [0.0] * 42), Counter(), "rule")
    check("no look-ahead: a candle ending after t is not the quote at t", p6 is None or p6["t"] > t)
    check("skip reasons are counted", s.scan(ev, prev, grids, "few_errors", cnt, "rule") is None
          and cnt["skip_few_errors"] == 1)
    # the ladder's implied median
    sk = [["a", 3.00, "yes", "markets"], ["b", 3.01, "yes", "markets"], ["c", 3.02, "no", "markets"]]
    g = {"a": grid([(t - 60, 0.80, 0.82)]), "b": grid([(t - 60, 0.59, 0.61)]), "c": grid([(t - 60, 0.39, 0.41)])}
    check("implied median 3.015", close(s.implied_median(sk, g, t), 3.015))
    # candle batches: within the caps, every ticker, the whole window once
    tks = [f"T{i}" for i in range(17)]
    a, b = t0, t0 + 960 * 60
    plan = s.chunk_plan(a, b, tks)
    within = all(len(x[0]) * ((x[2] - x[1]) // 60 + 1) <= s.P["candle_max_periods"] and len(x[0]) <= 100 for x in plan)
    cover = all(sum(((x[2] - x[1]) // 60 + 1) for x in plan if tk in x[0]) == (b - a) // 60 + 1 for tk in tks)
    check(f"batch plan within caps ({len(plan)} requests)", within)
    check("batch plan covers every ticker-minute once", cover)
    # the book
    pos = [{"date": "2026-06-01", "pnl": 2.0, "won": True, "fill": 0.5},
           {"date": "2026-06-02", "pnl": -1.0, "won": False, "fill": 0.5},
           {"date": "2026-06-03", "pnl": 1.0, "won": True, "fill": 0.5}]
    bk = s.book(pos, 1.0)
    check("book: units, total, % a month", bk["dates"] == 3 and close(bk["usd"], 2.0) and close(bk["pct_month"], 10.0))
    check("book: without the best date", close(bk["pct_month_without_best"], 0.0))
    check("book: t", close(bk["t"], c.mean_t([2.0, -1.0, 1.0])[1]))
    print(f"{len(FAILS)} failed" + (": " + "; ".join(FAILS) if FAILS else ""))
    return 1 if FAILS else 0


if __name__ == "__main__":
    sys.exit(main())
