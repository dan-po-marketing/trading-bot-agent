"""Block while screen 28's downloads run, printing file counts only (no prices, no outcomes).
    --run screens 2026-11-30-kalshi-yes-premium/wait.py <list|quotes> [minutes] [target]
"""
import sys
import time

from lab import common as c

LOGS = c.ROOT / "logs" / "screen-2026-11-30-kalshi-yes-premium"
what = sys.argv[1]
limit = float(sys.argv[2]) if len(sys.argv) > 2 else 15
target = int(sys.argv[3]) if len(sys.argv) > 3 else 0
t0 = time.monotonic()
while True:
    n = len(list((LOGS / what).glob("*.json.gz"))) if (LOGS / what).exists() else 0
    mins = (time.monotonic() - t0) / 60
    print(f"{mins:5.1f} min: {what} files {n}" + (f"/{target}" if target else ""), flush=True)
    if (target and n >= target) or mins >= limit:
        break
    time.sleep(60)
