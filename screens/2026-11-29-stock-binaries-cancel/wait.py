"""Block until screen 27's downloads finish (or up to N minutes), printing file counts only: no prices, no outcomes.
    --run screens 2026-11-29-stock-binaries-cancel/wait.py [minutes]
"""
import sys
import time

from lab import common as c

LOGS = c.ROOT / "logs" / "screen-2026-11-29-stock-binaries-cancel"
limit = float(sys.argv[1]) if len(sys.argv) > 1 else 15
t0 = time.monotonic()
while True:
    perps = len(list((LOGS / "perps").glob("*.bin.gz"))) if (LOGS / "perps").exists() else 0
    poly = len(list((LOGS / "poly").glob("*.json.gz"))) if (LOGS / "poly").exists() else 0
    mins = (time.monotonic() - t0) / 60
    print(f"{mins:5.1f} min: perps {perps}/18, poly {poly}/2815", flush=True)
    if (perps >= 18 and poly >= 2815) or mins >= limit:
        break
    time.sleep(30)
