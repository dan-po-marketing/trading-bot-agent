"""Ops helper: block until work/<name> exists or N seconds pass. Reads nothing else.
Run: .venv/bin/python -I lab/tick.py --run screens 2026-12-03-notes-map-review/wait.py <name> [seconds]
"""
import sys
import time

from lab import common as c

W = c.ROOT / "screens" / "2026-12-03-notes-map-review" / "work"


def main() -> None:
    f = W / (sys.argv[1] if len(sys.argv) > 1 else "d_supply.json")
    limit = float(sys.argv[2]) if len(sys.argv) > 2 else 600
    t0 = time.monotonic()
    while time.monotonic() - t0 < limit and not f.exists():
        time.sleep(5)
    print("exists" if f.exists() else "waiting", round(time.monotonic() - t0))


if __name__ == "__main__":
    main()
