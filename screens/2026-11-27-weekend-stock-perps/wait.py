"""Block while a background phase downloads (a role's Bash cannot sleep). Prints the files in each download folder
every 30 s, for at most argv[1] seconds (default 540)."""
from __future__ import annotations

import sys
import time

from lab import common as c

LOGS = c.ROOT / "logs" / "screen-2026-11-27-weekend-stock-perps"
limit = int(sys.argv[1]) if len(sys.argv) > 1 else 540
t0 = time.monotonic()
last = None
while time.monotonic() - t0 < limit:
    counts = {p.name: len(list(p.glob("*.json.gz"))) for p in sorted(LOGS.glob("*")) if p.is_dir()} if LOGS.exists() \
        else {}
    if counts != last:
        print(f"{c.iso(c.now())} {counts}", flush=True)
        last = counts
    time.sleep(30)
print("waited", round(time.monotonic() - t0), "s")
