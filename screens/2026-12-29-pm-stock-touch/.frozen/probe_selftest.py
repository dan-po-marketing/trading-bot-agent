"""Self-test (before any freeze) of screen.py's calendar and maths on made-up numbers. Reads no data.

    .venv/bin/python -I lab/tick.py --run screens 2026-12-29-pm-stock-touch/probe_selftest.py
"""
from __future__ import annotations

import importlib.util
import math
from datetime import date

from lab import common as c

HERE = c.ROOT / "screens" / "2026-12-29-pm-stock-touch"
spec = importlib.util.spec_from_file_location("scr", HERE / "screen.py")
S = importlib.util.module_from_spec(spec)
spec.loader.exec_module(S)


def main() -> None:
    mon = date(2026, 12, 21)
    o = S.et_ts(mon, "09:30")
    print("monday open utc", S.c.iso(o) if hasattr(S.c, "iso") else o)
    # week of 12-21: Mon-Wed full (3 x 390), Thu 12-24 to 13:00 (210), Fri holiday
    end = S.et_ts(date(2026, 12, 24), "13:00")
    print("rth minutes week 12-21:", S.rth_minutes(o, end), "expected", 3 * 390 + 210)
    print("decision ok Mon 10:00", S.decision_ok(S.et_ts(mon, "10:00")), "09:59", S.decision_ok(S.et_ts(mon, "09:59")))
    print("decision ok 12-24 12:31", S.decision_ok(S.et_ts(date(2026, 12, 24), "12:31")),
          "12:30", S.decision_ok(S.et_ts(date(2026, 12, 24), "12:30")))
    print("decision ok 12-25", S.decision_ok(S.et_ts(date(2026, 12, 25), "11:00")))
    # touch at 1 sd: 2 * (1 - Phi(1)) = 0.3173
    print("touch at z=1", round(2 * (1 - S.phi(1.0)), 4), "close", round(1 - S.phi(1.0), 4))
    sched = {"feesEnabled": True, "feeSchedule": {"rate": 0.05, "exponent": 1}}
    print("fee at 0.5", S.fee_per_share(0.5, sched), "expected 0.0125")
    print("mean_t", S.mean_t([1.0, 2.0, 3.0]))
    print("vol scaling: sd 2% a day, 195 minutes ->", math.sqrt(0.02 ** 2 * 195 / 390))


if __name__ == "__main__":
    main()
