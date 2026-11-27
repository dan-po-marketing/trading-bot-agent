"""Wait inside a role run (no token cost): sleep up to N seconds, then print the screen's download counts.
    --run screens 2026-11-27-fresh-wallets/wait.py <seconds> [<file that ends the wait early>]"""
import json
import sys
import time
from pathlib import Path

ROOT = Path(__file__).resolve().parents[2]
WORK = ROOT / "logs" / "screen-2026-11-27-fresh-wallets"
secs = int(sys.argv[1]) if len(sys.argv) > 1 else 120
stop = WORK / sys.argv[2] if len(sys.argv) > 2 else None
t0 = time.time()
while time.time() - t0 < secs:
    if stop is not None and stop.exists():
        break
    time.sleep(5)
st = WORK / "tape_state.json"
if st.exists():
    s = json.loads(st.read_text())
    s.pop("cursor", None)
    print("tape", s)
for sub in ("tape", "facts", "hist", "win", "mark"):
    d = WORK / sub
    print(sub, len(list(d.glob("*.json.gz"))) if d.exists() else 0)
print("waited", round(time.time() - t0), "s")
