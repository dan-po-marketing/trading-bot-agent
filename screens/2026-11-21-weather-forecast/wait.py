"""Block up to N minutes (argv[1], default 5) while downloads run, then print cache counts. No network calls."""
import sys
import time

from lab import common as c

CACHE = c.ROOT / "experiments" / "E2-endgame-favourites" / "cache" / "screen-2026-11-21-weather"
mins = float(sys.argv[1]) if len(sys.argv) > 1 else 5
target_hist = int(sys.argv[2]) if len(sys.argv) > 2 else 10 ** 6
t0 = time.monotonic()
while time.monotonic() - t0 < mins * 60:
    if len(list(CACHE.glob("hist-*.jsonl"))) >= target_hist:
        break
    time.sleep(15)
print("now:", c.iso(c.now()), "| fc files:", len(list((CACHE / "fc").glob("*.json"))), "| hist days:", len(list(CACHE.glob("hist-*.jsonl"))),
      "| waited s:", round(time.monotonic() - t0))
