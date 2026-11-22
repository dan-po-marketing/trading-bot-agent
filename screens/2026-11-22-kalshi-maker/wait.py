"""Block up to N minutes (argv[1], default 4) while the download runs, then print cache counts. No network calls."""
import sys
import time

from lab import common as c

CACHE = c.ROOT / "experiments" / "E2-endgame-favourites" / "cache" / "screen-2026-11-22-kalshi"
mins = float(sys.argv[1]) if len(sys.argv) > 1 else 4
target = int(sys.argv[2]) if len(sys.argv) > 2 else 10 ** 9
t0 = time.monotonic()
while time.monotonic() - t0 < mins * 60:
    if len(list(CACHE.glob("m-*.json"))) >= target:
        break
    time.sleep(10)
ms = c.read_json(CACHE / "markets.json", [])
print("now:", c.iso(c.now()), "| markets listed:", len(ms), "| cached:", len(list(CACHE.glob("m-*.json"))),
      "| waited s:", round(time.monotonic() - t0))
