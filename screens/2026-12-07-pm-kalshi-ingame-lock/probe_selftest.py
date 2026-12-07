"""Self-test probe (before any freeze): imports screen.py and checks its pure functions on made-up numbers only. Reads
no market data at all: no record, no listing, no network.

    .venv/bin/python -I lab/tick.py --run screens 2026-12-07-pm-kalshi-ingame-lock/probe_selftest.py
"""
from __future__ import annotations

import importlib.util
import json
import math

from lab import common as c

HERE = c.ROOT / "screens" / "2026-12-07-pm-kalshi-ingame-lock"


def close(a, b, tol=1e-6) -> bool:
    return abs(a - b) <= tol


def main() -> int:
    spec = importlib.util.spec_from_file_location("screen37", HERE / "screen.py")
    s = importlib.util.module_from_spec(spec)
    spec.loader.exec_module(s)
    ok = []
    row = [1, "0-0", "Q1", "10:00", True, False, 123, [[0.40, 100], [0.39, 50]], [[0.43, 200], [0.42, 30]], 0.41, None]
    assert s.pm_asks(row, 0) == [(0.42, 30.0), (0.43, 200.0)]
    assert s.pm_asks(row, 1) == [(0.6, 100.0), (0.61, 50.0)]
    assert s.pm_asks(row[:6] + [None] + row[7:], 0) == []
    ok.append("pm_asks")
    leg = s.k_leg((0.55, 0.56), (0.43, 0.45), 0)
    assert leg == (0.45, ("no", 0)), leg
    leg = s.k_leg((0.55, 0.56), (0.43, 0.44), 0)
    assert leg == (0.44, ("yes", 1)), leg
    leg = s.k_leg((0.55, 0.56), (0.43, 0.45), 1)
    assert leg == (0.56, ("yes", 0)) or leg == (0.57, ("no", 1)), leg
    assert s.k_leg(None, (0.43, 0.45), 0) == (0.45, ("yes", 1))
    assert s.k_leg((0.0, 0.56), None, 0) is None
    assert close(s.k_price((0.55, 0.56), (0.43, 0.45), ("no", 0)), 0.45)
    assert close(s.k_price((0.55, 0.56), (0.43, 0.45), ("yes", 1)), 0.45)
    assert s.k_price(None, (0.43, 0.45), ("no", 0)) is None
    ok.append("k_leg/k_price")
    e = s.edge_unit(0.42, 0.45, 0.05, 1.0)
    assert close(e, 1 - 0.42 - 0.05 * 0.42 * 0.58 - 0.45 - 0.07 * 0.45 * 0.55), e
    ok.append("edge_unit")
    f = s.fill_pair([(0.42, 30.0), (0.43, 200.0)], 0.45, 0.05, 1.0, 100.0)
    assert f is not None and f["n"] == 110, f
    assert close(f["pm_cost"], 0.42 * 30 + 0.43 * 80), f
    assert close(f["k_fee"], 1.91), f
    assert f["cost"] <= 100.0 + 1e-9 and close(f["locked_gain"], 110 - f["cost"]), f
    f2 = s.fill_pair([(0.42, 30.0), (0.43, 200.0)], 0.45, 0.05, 1.0, 20.0)
    assert f2 is not None and f2["cost"] <= 20.0 + 1e-9 and f2["n"] == 22, f2
    assert s.fill_pair([(0.56, 300.0)], 0.45, 0.05, 1.0, 100.0) is None          # no gain left
    assert s.fill_pair([(0.42, 3.0)], 0.45, 0.05, 1.0, 100.0) is None            # under min_pairs
    ok.append("fill_pair")
    pnl_s = s.stress_pnl(f, 0.05, 1.0, 1.0, 0.0)
    want = 110 - (0.43 * 30 + 0.44 * 80) - (30 * 0.05 * 0.43 * 0.57 + 80 * 0.05 * 0.44 * 0.56) - 110 * 0.46 \
        - math.ceil(round(0.07 * 110 * 0.46 * 0.54 * 100, 9)) / 100
    assert close(pnl_s, want), (pnl_s, want)
    ok.append("stress_pnl")
    q = s.Quotes([[180, 0.51, 0.53], [60, 0.5, 0.52]])
    assert q.at(100) == (0.5, 0.52) and q.at(200) == (0.51, 0.53) and q.at(400) is None and q.at(50) is None
    assert q.at(60) == (0.5, 0.52) and q.at(180) == (0.51, 0.53)
    assert q.at(100, 30) is None and q.at(100, 60) == (0.5, 0.52) and q.at(120, 60) is None
    assert q.next_after(100, 60) is None and q.next_after(130, 60) == (0.51, 0.53) and q.next_after(180, 60) is None
    ok.append("Quotes")
    assert s.k_payout({"result": "yes"}, "no") == 0.0 and s.k_payout({"result": "no"}, "no") == 1.0
    assert s.k_payout({"result": "", "sv": "1.00"}, "yes") == 1.0 and s.k_payout({"result": ""}, "yes") is None
    ok.append("k_payout")
    assert s.mean_t([1.0, 1.0, 1.0]) == (1.0, 99.0) and s.mean_t([1.0]) == (1.0, 0.0)
    m, t = s.mean_t([1.0, 2.0, 3.0])
    assert close(m, 2.0) and close(t, 2.0 / (1.0 / math.sqrt(3))), t
    ok.append("mean_t")
    assert s.name_side("Sacred Heart", ["Sacred Heart Pioneers", "Marist Red Foxes"]) == 0
    assert s.name_side("Florida A&M", ["Norfolk State Spartans", "Florida A&M Rattlers"]) == 1
    assert s.name_side("Mount St. Mary's", ["Mount St. Mary's Mountaineers", "Niagara Purple Eagles"]) == 0
    assert s.name_side("San Jose", ["Sharks", "Islanders"]) is None
    ok.append("name_side")
    cm = {"closed": True, "tokens": [{"token_id": "a", "outcome": "X", "winner": True},
                                     {"token_id": "b", "outcome": "Y", "winner": False}]}
    assert s.payout_of(cm, "a", "X") == 1.0 and s.payout_of(cm, "b", "Y") == 0.0
    assert s.payout_of({"closed": False}, "a", "X") is None
    ok.append("payout_of")
    assert s.pm_fee_params({"feeSchedule": {"rate": 0.05, "exponent": 1}, "feesEnabled": True}) == (0.05, 1.0)
    assert s.pm_fee_params(None) == (0.05, 1.0)
    assert s.k_fee_order(0.5, 1) == 0.02 and s.k_fee_order(0.5, 100) == 1.75
    ok.append("fees")
    assert s.ev_date("KXNHLGAME-26DEC04SJNYI") == "2026-12-04"
    assert s.slug_parts("nhl-sj-nyi-2026-12-04") == ("2026-12-04", ["SJ", "NYI"])
    ok.append("parsing")
    print(json.dumps({"selftest": "ok", "checked": ok}))
    return 0


if __name__ == "__main__":
    raise SystemExit(main())
