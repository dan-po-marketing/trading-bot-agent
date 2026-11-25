"""Supply count for screen S = 15 while the listing runs: rows listed, skip reasons (from question text and creation
fields) and candidates by class. Prints no price, volume or outcome.

    --run screens 2026-11-25-nothing-happens/supply.py
"""
from __future__ import annotations

import json
from collections import Counter

from lab import common as c

CACHE = c.ROOT / "experiments" / "_screens" / "cache" / "2026-11-25-nothing-happens"


def main():
    rows, skip, cls, days = 0, Counter(), Counter(), 0
    for f in sorted((CACHE / "list").glob("*.json")):
        try:
            j = json.loads(f.read_text())
        except json.JSONDecodeError:
            continue
        days += 1
        rows += j.get("rows", 0)
        skip.update(j.get("skip", {}))
        cls.update(m["cls"] for m in j["markets"])
    print(f"days {days}, rows {rows}, candidates {dict(cls)}")
    print("skips", skip.most_common())


if __name__ == "__main__":
    main()
