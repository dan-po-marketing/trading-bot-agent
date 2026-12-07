"""Ops helper for screen 41 (no data read): block until a file is newer than a given age or a time limit passes, so
the director's run can wait for a background phase without polling (LEARNINGS, "Ops": waiting inside a role run).
Prints only file names, sizes and counts of cached files; never opens a data file.

    --run screens 2026-12-07-notes-screen41-ops/wait.py <path relative to the repo> <max seconds>
"""
from __future__ import annotations

import sys
import time
from pathlib import Path

ROOT = Path(__file__).resolve().parents[2]
LOGS = ROOT / "logs" / "screen-2026-12-07-kalshi-ladder-lag"


def counts() -> str:
    lst = sum(1 for _ in (LOGS / "list").rglob("*.json.gz")) if (LOGS / "list").exists() else 0
    cnd = sum(1 for _ in (LOGS / "candles").glob("*.json.gz")) if (LOGS / "candles").exists() else 0
    return f"list slices {lst} | candle files {cnd}"


def main() -> None:
    target, limit = ROOT / sys.argv[1], float(sys.argv[2])
    t0 = time.time()
    while time.time() - t0 < min(limit, 1080):
        if target.exists() and target.stat().st_mtime >= t0 - 1:
            print("updated", target.relative_to(ROOT), target.stat().st_size, "bytes after",
                  round(time.time() - t0), "s |", counts())
            return
        time.sleep(5)
    print("not yet:", target.relative_to(ROOT), "| waited", round(time.time() - t0), "s |", counts())


if __name__ == "__main__":
    main()
