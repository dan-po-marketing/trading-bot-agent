"""Print the sha256 of the screen's result files (used to show that a rerun of `score` changed nothing)."""
from __future__ import annotations

import hashlib

from lab import common as c

HERE = c.ROOT / "screens" / "2026-11-26-wallet-follow-fast"
for name in ("results.json", "selection.json", "units.jsonl", "units.json.gz"):
    p = HERE / name
    print(name, hashlib.sha256(p.read_bytes()).hexdigest() if p.exists() else "absent",
          p.stat().st_size if p.exists() else "")
