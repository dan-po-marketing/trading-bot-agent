"""Data shape of the hourly Kalshi quotes downloaded by screen 29 (screens/2026-12-02-linked-contracts), to check the
parsing before its verdict: how many candles carry a bid and an ask, how wide the quotes are, and three sample ladders
at one hour (strike, bid, ask), to see that quotes fall with the strike as the ladders' rules say they should.

No trading rule is replayed: no pair is formed, no fee is applied, nothing is filled or scored, and no result is read.
Output: printed counts only.

Run: .venv/bin/python -I lab/tick.py --run screens 2026-12-02-notes-ladder-quotes/shape.py
"""
from __future__ import annotations

import bisect
import gzip
import json
import re
from collections import Counter

from lab import common as c

LOGS = c.ROOT / "logs" / "screen-2026-12-02-linked-contracts"
SAFE = re.compile(r"[^A-Za-z0-9._-]")


def rgz(p):
    return json.loads(gzip.decompress(p.read_bytes()))


def main() -> None:
    lad = rgz(LOGS / "ladders.json.gz")
    n_c = n_b = n_a = n_both = 0
    spread = Counter()
    cats = Counter()
    samples = []
    for k, ev in enumerate(sorted(lad)):
        d = rgz(LOGS / "candles" / f"{SAFE.sub('_', ev)}.json.gz")
        for seq in d.values():
            for _, b, a in seq:
                n_c += 1
                vb = b is not None and 0 < b < 1
                va = a is not None and 0 < a < 1
                n_b += vb
                n_a += va
                if vb and va:
                    n_both += 1
                    w = round(a - b, 2)
                    spread["<=0" if w <= 0 else "0.01" if w <= 0.01 else "0.02-0.03" if w <= 0.03 else
                           "0.04-0.10" if w <= 0.10 else ">0.10"] += 1
        info = lad[ev]
        if info["cat"] in ("Crypto", "Financials", "Sports") and cats[info["cat"]] < 1 and len(info["groups"][0]["m"]) >= 6:
            g = info["groups"][0]
            hours = sorted({e for t in [x["t"] for x in g["m"]] for e, _, _ in d.get(t, [])})
            if hours:
                h = hours[len(hours) // 2]
                rows = []
                for x in g["m"]:
                    seq = d.get(x["t"], [])
                    i = bisect.bisect_right([z[0] for z in seq], h) - 1
                    rows.append((x["k"], seq[i][1] if i >= 0 else None, seq[i][2] if i >= 0 else None))
                samples.append({"event": ev, "cat": info["cat"], "strike_type": g["st"], "hour": c.iso(h), "ladder": rows[:15]})
                cats[info["cat"]] += 1
    print(f"candles {n_c}: valid bid {n_b / n_c:.3f}, valid ask {n_a / n_c:.3f}, both {n_both / n_c:.3f}")
    print("spread at candle close where both are valid:", {k: round(v / max(n_both, 1), 3) for k, v in spread.items()})
    for s in samples:
        print(s["event"], s["cat"], s["strike_type"], s["hour"])
        for r in s["ladder"]:
            print("   ", r)


if __name__ == "__main__":
    main()
