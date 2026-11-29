"""Block while background downloads run; print counts only (no prices, no outcomes).

    --run screens 2026-11-29-stock-binaries-maker/wait.py <seconds> [poly_target]
"""
import sys
import time

from lab import common as c

LOGS = c.ROOT / "logs" / "screen-2026-11-29-stock-binaries-maker"
secs = int(sys.argv[1]) if len(sys.argv) > 1 else 600
target = int(sys.argv[2]) if len(sys.argv) > 2 else 10 ** 9
t0 = time.monotonic()
while time.monotonic() - t0 < min(secs, 1140):
    n = len(list((LOGS / "poly").glob("*.json.gz"))) if (LOGS / "poly").exists() else 0
    if n >= target:
        break
    time.sleep(20)
poly = len(list((LOGS / "poly").glob("*.json.gz"))) if (LOGS / "poly").exists() else 0
perps = sorted(p.name.split(".")[0] for p in (LOGS / "perps").glob("*.json.gz")) if (LOGS / "perps").exists() else []
err = (LOGS / "poly-errors.jsonl").read_text().count("\n") if (LOGS / "poly-errors.jsonl").exists() else 0
print(f"waited {time.monotonic() - t0:.0f}s; poly cached {poly}; poly errors {err}; perps {len(perps)} {perps}")
