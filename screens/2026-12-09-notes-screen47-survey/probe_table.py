"""Coverage table of Kalshi max/min (one-touch) series from work/barrier.json.

Reads only the survey's own output (series metadata, settled-event counts, close times, rules text).
No price, midpoint, trade or outcome is read.
"""
import json
import re
import sys
from pathlib import Path

HERE = Path(__file__).resolve().parent
rows = json.loads((HERE / "work" / "barrier.json").read_text())
if isinstance(rows, dict):
    rows = rows.get("series") or rows.get("rows") or list(rows.values())[0]

pat = re.compile(r"(MAX|MIN)")
out = []
for r in rows:
    t = r.get("ticker", "")
    if not pat.search(t[2:]):
        continue
    n = r.get("settled_events") or 0
    ex = r.get("example") or {}
    mpe = r.get("markets_per_event") or {}
    mode = max(mpe.items(), key=lambda kv: kv[1])[0] if mpe else "-"
    out.append((n, t, r.get("frequency") or "", (r.get("first_close") or "")[:10], (r.get("last_close") or "")[:10], mode,
                (ex.get("rules_primary") or "")[:150]))
out.sort(reverse=True)
min_n = int(sys.argv[1]) if len(sys.argv) > 1 else 15
print("settled ticker frequency first_close last_close mode_markets rules")
for o in out:
    if o[0] >= min_n:
        print(*o, sep=" | ")
print("series listed:", len(out), "with >=", min_n, "settled:", sum(1 for o in out if o[0] >= min_n))
