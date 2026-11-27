"""Sleep while background downloads run, then print file counts. Usage: wait.py <seconds>"""
import sys
import time

from lab import common as c

LOGS = c.ROOT / "logs" / "screen-2026-11-27-pm-perps-carry"
time.sleep(min(float(sys.argv[1]) if len(sys.argv) > 1 else 120, 1100))
for d in ("pm", "bn"):
    p = LOGS / d
    files = sorted(p.glob("*.json.gz")) if p.exists() else []
    print(d, len(files), "files", sum(f.stat().st_size for f in files) // 1024, "KB")
