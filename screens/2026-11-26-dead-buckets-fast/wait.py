"""Block while a background phase downloads (a role's Bash cannot sleep). Prints the number of tape batch files and
the buckets in them every 60 s, for at most argv[1] seconds (default 540)."""
from __future__ import annotations

import sys
import time

from lab import common as c

HERE = c.ROOT / "screens" / "2026-11-26-dead-buckets-fast"
limit = int(sys.argv[1]) if len(sys.argv) > 1 else 540
t0 = time.monotonic()
last = None
while time.monotonic() - t0 < limit:
    files = sorted((HERE / "work" / "tapes").glob("*.json.gz"))
    n = len(files)
    if n != last:
        print(f"{c.iso(c.now())} batch files {n}", flush=True)
        last = n
    time.sleep(60)
print("waited", round(time.monotonic() - t0), "s")
