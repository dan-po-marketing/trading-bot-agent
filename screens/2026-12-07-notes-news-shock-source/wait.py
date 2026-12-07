"""Notes: wait until the scan holds every day from FIRST to LAST (status files only), at most MAX_S seconds.
    --run screens 2026-12-07-notes-news-shock-source/wait.py 20260617 20261128 600
"""
import sys
import time
from datetime import datetime, timedelta

from lab import common as c

OUT = c.ROOT / "logs" / "news-shock" / "gkg"
d0, d1 = (datetime.strptime(x, "%Y%m%d") for x in sys.argv[1:3])
t_end = time.monotonic() + float(sys.argv[3])
while True:
    days = [(d0 + timedelta(days=k)).strftime("%Y%m%d") for k in range((d1 - d0).days + 1)]
    left = [d for d in days if not (OUT / f"{d}.status.json").exists()]
    if not left or time.monotonic() > t_end:
        print(f"{len(days) - len(left)} of {len(days)} days scanned; missing: {left[:3]}{'...' if len(left) > 3 else ''}"
              f" ({len(left)})")
        sys.exit(0 if not left else 3)
    time.sleep(15)
