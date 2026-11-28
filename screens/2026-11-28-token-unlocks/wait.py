"""Wait inside a role run (no token cost): sleep up to N seconds, then print download counts.
    --run screens 2026-11-28-token-unlocks/wait.py <seconds>"""
import sys
import time
from pathlib import Path

LOGS = Path(__file__).resolve().parents[2] / "logs" / "screen-2026-11-28-unlocks"
secs = int(sys.argv[1]) if len(sys.argv) > 1 else 120
t0 = time.time()
while time.time() - t0 < secs and not (LOGS / "prices.done").exists():
    time.sleep(5)
for k in ("kl", "fu"):
    d = LOGS / k
    print(k, sum(1 for _ in d.rglob("*.json.gz")) if d.exists() else 0)
print("done marker", (LOGS / "prices.done").exists(), "; waited", round(time.time() - t0), "s")
