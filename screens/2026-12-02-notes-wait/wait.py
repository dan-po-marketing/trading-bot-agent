"""Ops helper, not research: block while a background screen download runs, printing only file counts.

Usage: --run screens 2026-12-02-notes-wait/wait.py <dir under logs/> <target count> [max minutes]
Returns when the directory holds the target number of *.json.gz files, when the count has not grown for 90 s (the
download pass ended), or after max minutes (default 18; tick.py stops a --run at 20)."""
from __future__ import annotations

import sys
import time

from lab import common as c


def main() -> int:
    d = c.ROOT / "logs" / sys.argv[1]
    target = int(sys.argv[2])
    limit = float(sys.argv[3]) * 60 if len(sys.argv) > 3 else 18 * 60
    t0, last, last_change = time.monotonic(), -1, time.monotonic()
    while True:
        n = len(list(d.glob("*.json.gz")))
        if n != last:
            last, last_change = n, time.monotonic()
        el = time.monotonic() - t0
        if n >= target or time.monotonic() - last_change > 90 or el > limit:
            print(f"files {n} of {target} after {el / 60:.1f} min")
            return 0
        if int(el) % 120 < 15:
            print(f"files {n} at {el / 60:.1f} min", flush=True)
        time.sleep(15)


if __name__ == "__main__":
    sys.exit(main())
