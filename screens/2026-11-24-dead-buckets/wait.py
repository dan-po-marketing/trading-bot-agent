"""Block while a background download runs, printing the count of cached tapes (no token cost). Arg: seconds."""
import sys
import time

from lab import common as c

CACHE = c.ROOT / "experiments" / "_screens" / "cache" / "2026-11-24-dead-buckets" / "tapes"
end = time.monotonic() + float(sys.argv[1] if len(sys.argv) > 1 else 300)
while time.monotonic() < end:
    print(time.strftime("%H:%M:%S"), len(list(CACHE.glob("*.json"))) if CACHE.exists() else 0, flush=True)
    time.sleep(60)
print("tapes cached:", len(list(CACHE.glob("*.json"))) if CACHE.exists() else 0)
