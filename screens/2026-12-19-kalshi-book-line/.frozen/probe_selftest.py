"""Self-test on synthetic values only (no download, no market data): odds conversion, fee, routes, quotes, evidence.

    --run screens 2026-12-19-kalshi-book-line/probe_selftest.py
"""
from __future__ import annotations

import importlib.util

from lab import common as c

HERE = c.ROOT / "screens" / "2026-12-19-kalshi-book-line"
spec = importlib.util.spec_from_file_location("scr48", HERE / "screen.py")
S = importlib.util.module_from_spec(spec)
spec.loader.exec_module(S)


def close(a, b, tol=1e-9):
    return a is not None and abs(a - b) <= tol


def main() -> int:
    ok = []
    ok.append(close(S.implied("-150"), 0.6))
    ok.append(close(S.implied("+150"), 0.4))
    ok.append(close(S.implied("EVEN"), 0.5))
    ok.append(S.implied("OFF") is None and S.implied("") is None and S.implied("-50") is None)
    ok.append(close(S.no_vig("-150", "+130"), 0.6 / (0.6 + 100 / 230)))
    ok.append(close(S.fee(0.5, 20), 0.35))            # 0.07*20*0.25 = 0.35
    ok.append(close(S.fee(0.43, 20), 0.35))           # 0.07*20*0.2451 = 0.34314 -> 0.35
    ok.append(close(S.fee(0.5, 1), 0.02))             # 0.0175 -> 0.02
    ok.append(S.back_price((0.40, 0.42), (0.57, 0.59)) == (0.42, "yes"))
    ok.append(S.back_price((0.40, 0.45), (0.57, 0.59)) == (0.43, "no"))
    ok.append(S.back_price((0.40, 0.43), (0.57, 0.59)) == (0.43, "yes"))   # tie -> YES
    ok.append(S.back_price(None, None) is None)
    q = S.Quotes([[1000, 0.4, 0.42], [1060, 0.41, 0.43]])
    ok.append(q.at(1059) == (0.4, 0.42) and q.at(1060) == (0.41, 0.43) and q.at(999) is None)
    ok.append(q.at(1060 + 43200) is None and q.at(1059 + 43200) == (0.41, 0.43))
    cache = {"X|0|600": [["yes", 0.42, 0.58, 7.0, 100], ["yes", 0.44, 0.56, 50.0, 200], ["no", 0.40, 0.60, 9.0, 300],
                         ["yes", 0.41, 0.59, 5.0, 700]]}
    ok.append(close(S.tape_evidence("X", "yes", 0.42, 0, 600, cache), 7.0))
    ok.append(close(S.tape_evidence("X", "no", 0.60, 0, 600, cache), 9.0))
    ok.append(S.et_day(1765170000) == "2025-12-08")   # 2025-12-08 05:00 UTC -> 00:00 EST
    print({"passed": sum(ok), "of": len(ok), "flags": ok})
    return 0 if all(ok) else 1


if __name__ == "__main__":
    raise SystemExit(main())
