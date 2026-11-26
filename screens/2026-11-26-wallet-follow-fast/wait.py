"""Block while a background phase downloads (a role's Bash cannot sleep). Prints the batch files in each download
folder every 60 s, for at most argv[1] seconds (default 540); stops early when argv[2] (a file name in the screen
folder) exists."""
from __future__ import annotations

import sys
import time

from lab import common as c

HERE = c.ROOT / "screens" / "2026-11-26-wallet-follow-fast"
WORK = c.ROOT / "logs" / "screen-2026-11-26-wallet-follow-fast"
limit = int(sys.argv[1]) if len(sys.argv) > 1 else 540
stop = HERE / sys.argv[2] if len(sys.argv) > 2 else None
t0 = time.monotonic()
last = None
while time.monotonic() - t0 < limit:
    counts = {p.name: len(list(p.glob("*.json.gz"))) for p in sorted(WORK.glob("*")) if p.is_dir()} if WORK.exists() else {}
    if counts != last:
        print(f"{c.iso(c.now())} {counts}", flush=True)
        last = counts
    if stop is not None and stop.exists():
        print("found", stop.name)
        break
    time.sleep(30)
print("waited", round(time.monotonic() - t0), "s")
