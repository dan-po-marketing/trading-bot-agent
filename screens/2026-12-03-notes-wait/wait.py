"""Ops helper: block until a file under screens/ is newer than a given UTC epoch, or N seconds pass.
It reads only the file's modification time, never its content.

Run: .venv/bin/python -I lab/tick.py --run screens 2026-12-03-notes-wait/wait.py <path under screens/> <epoch> [seconds]
"""
import sys
import time

from lab import common as c


def main() -> None:
    f = c.ROOT / "screens" / sys.argv[1]
    after = float(sys.argv[2])
    limit = float(sys.argv[3]) if len(sys.argv) > 3 else 540
    t0 = time.monotonic()
    while time.monotonic() - t0 < limit and not (f.exists() and f.stat().st_mtime > after):
        time.sleep(5)
    print("updated" if (f.exists() and f.stat().st_mtime > after) else "waiting", round(time.monotonic() - t0))


if __name__ == "__main__":
    main()
