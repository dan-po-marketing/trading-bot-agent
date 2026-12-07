"""Ops helper for screen 40 (no data read): block until a file exists or a background --run's log grows, so the
director's run can wait for a background phase without polling (LEARNINGS, "Ops": waiting inside a role run).
Prints only file names, sizes and counts.

    --run screens 2026-12-07-notes-screen40-ops/wait.py <path relative to the repo> <max seconds>
"""
from __future__ import annotations

import sys
import time
from pathlib import Path

ROOT = Path(__file__).resolve().parents[2]


def main() -> None:
    target, limit = ROOT / sys.argv[1], float(sys.argv[2])
    t0 = time.monotonic()
    while time.monotonic() - t0 < min(limit, 1080):
        if target.exists():
            print("exists", target.relative_to(ROOT), target.stat().st_size, "bytes after",
                  round(time.monotonic() - t0), "s")
            return
        time.sleep(5)
    logs = ROOT / "logs" / "screen-2026-12-07-funding-settlement"
    n = sum(1 for _ in logs.rglob("*.zip")) if logs.exists() else 0
    print("not yet:", target.relative_to(ROOT), "| cached zip files", n, "| waited", round(time.monotonic() - t0), "s")


if __name__ == "__main__":
    main()
