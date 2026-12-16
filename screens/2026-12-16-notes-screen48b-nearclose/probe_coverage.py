"""Notes probe (director, 2026-12-16 19:xx UTC, `next screen` S = 48): does the pm-updown record hold the daily stock
"Up or Down" markets in their last half hour of trading, and on how many dates?

Coverage only. For each market's target day (the ET date of its end_ts), over the snapshots from 30 to 5 minutes
before end_ts: how many snapshots exist, how many of that day's markets appear with a book, and how many of those books
have at least one bid level and one ask level. It counts levels; it never reads a price, a size, `last` or an outcome.
Output: work/coverage.json (git-ignored) and a printed table.

Run: .venv/bin/python -I lab/tick.py --run screens 2026-12-16-notes-screen48b-nearclose/probe_coverage.py
"""
from __future__ import annotations

import json
from collections import defaultdict
from datetime import datetime, timedelta, timezone

from lab import books
from lab import common as c

HERE = c.ROOT / "screens" / "2026-12-16-notes-screen48b-nearclose"
SET = "pm-updown"


def et_date(ts: int) -> str:
    # ET = UTC - 5 in December (no DST); every end_ts in the record is in winter time.
    return (datetime.fromtimestamp(ts, timezone.utc) - timedelta(hours=5)).strftime("%Y-%m-%d")


def main() -> None:
    meta = books.markets(SET)
    by_end: dict[int, list[int]] = defaultdict(list)
    for mid, m in meta.items():
        if m.get("end_ts"):
            by_end[int(m["end_ts"])].append(mid)
    last = books.last_ts(SET) or 0
    out = []
    for end_ts in sorted(by_end):
        if end_ts > last:
            continue
        lo, hi = end_ts - 30 * 60, end_ts - 5 * 60
        ids = set(by_end[end_ts])
        snaps = 0
        seen: set[int] = set()
        two_sided: set[int] = set()
        two_sided_all_snaps = defaultdict(int)
        for s in books.raw(SET, lo, hi):
            snaps += 1
            for r in s["rows"]:
                mid = int(r[0])
                if mid not in ids:
                    continue
                seen.add(mid)
                if r[2] and r[3]:  # at least one bid level and one ask level (lengths only)
                    two_sided.add(mid)
                    two_sided_all_snaps[mid] += 1
        out.append({"day": et_date(end_ts), "end_utc": books.iso(end_ts), "markets": len(ids), "snapshots": snaps,
                    "with_book": len(seen), "two_sided_once": len(two_sided),
                    "two_sided_every_snapshot": sum(1 for v in two_sided_all_snaps.values() if v == snaps and snaps)})
    (HERE / "work").mkdir(exist_ok=True)
    (HERE / "work" / "coverage.json").write_text(json.dumps(out, indent=1))
    print("day         end (UTC)             markets snaps with_book two_sided every_snap")
    for r in out:
        print(f"{r['day']}  {r['end_utc']}  {r['markets']:7d} {r['snapshots']:5d} {r['with_book']:9d} "
              f"{r['two_sided_once']:9d} {r['two_sided_every_snapshot']:10d}")
    full = [r for r in out if r["snapshots"] >= 5]
    print(f"dates with >= 5 of 6 snapshots in the window: {len(full)} of {len(out)}")


if __name__ == "__main__":
    main()
