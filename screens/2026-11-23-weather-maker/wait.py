"""Block up to N minutes (argv[1], default 5) while a download phase runs, then print cache counts. No network calls.
Stops early once the hist folder has argv[2] day files or the tapes folder has argv[3] files."""
import sys
import time

from lab import common as c

CACHE = c.ROOT / "experiments" / "_screens" / "cache" / "2026-11-23-weather-maker"
mins = float(sys.argv[1]) if len(sys.argv) > 1 else 5
want_hist = int(sys.argv[2]) if len(sys.argv) > 2 else 10 ** 6
want_tapes = int(sys.argv[3]) if len(sys.argv) > 3 else 10 ** 9
t0 = time.monotonic()


def counts():
    return len(list((CACHE / "hist").glob("*.jsonl"))), len(list((CACHE / "tapes").glob("*.json")))


while time.monotonic() - t0 < mins * 60:
    h, t = counts()
    if h >= want_hist or t >= want_tapes:
        break
    time.sleep(15)
h, t = counts()
print("now:", c.iso(c.now()), "| hist day files:", h, "| tape files:", t, "| waited s:", round(time.monotonic() - t0))
