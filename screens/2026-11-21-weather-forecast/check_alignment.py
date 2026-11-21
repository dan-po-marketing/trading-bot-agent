"""Integrity check after the verdict (not a gate): is the lead-day forecast aligned with the target date? Compares it
with the exact D-1 00 UTC single run (cached for part of the window) on the same city-days: their agreement, and the
error of each against the winning bucket. A day-shift bug would show as a large error and poor agreement."""
from __future__ import annotations

import math
import sys
from datetime import date

sys.path.insert(0, str(__import__("pathlib").Path(__file__).resolve().parent))
import screen as S  # noqa: E402


def rms(xs):
    return math.sqrt(sum(x * x for x in xs) / len(xs)) if xs else None


def main() -> None:
    rows = []
    for e in S.load_events():
        if e["city"] not in S.STATIONS or not S.STATIONS[e["city"]].get("lat_lon"):
            continue
        pe = S.parse_event(e)
        if not pe or pe["winner"] is None:
            continue
        d = date.fromisoformat(e["date"])
        fp, fs = S.forecast_max_prev(e["city"], d), S.forecast_max(e["city"], d)
        if fp is None or fs is None:
            continue
        o = S.observed(pe["buckets"][pe["winner"]], pe["unit"])
        rows.append((pe["unit"], e["city"], o, fp, fs))
    for unit in ("C", "F"):
        x = [r for r in rows if r[0] == unit]
        if not x:
            continue
        dp = [r[2] - r[3] for r in x]
        ds = [r[2] - r[4] for r in x]
        mp, ms = sum(dp) / len(dp), sum(ds) / len(ds)
        print(f"{unit}: n {len(x)} | lead-day: mean err {mp:+.2f}, sd {rms([v - mp for v in dp]):.2f} | "
              f"00Z run: mean err {ms:+.2f}, sd {rms([v - ms for v in ds]):.2f} | "
              f"lead-day minus run: mean {sum(r[3] - r[4] for r in x) / len(x):+.2f}, rms {rms([r[3] - r[4] for r in x]):.2f}")
        for shift in (-1, 1):                     # what a one-day shift of the single run would score
            ys = []
            for u, city, o, fp, fs in x:
                pass
        print("  cities:", len({r[1] for r in x}))


if __name__ == "__main__":
    main()
