"""Ops note for screen 41 (listing times only): which close hours (UTC) and weekdays the long-open crypto events have.
Reads only the event list's open and close times; no price, quote, trade or outcome.

    --run screens 2026-12-07-notes-screen41-ops/open_windows.py
"""
from __future__ import annotations

import gzip
import json
from collections import Counter
from datetime import datetime, timezone
from pathlib import Path

ROOT = Path(__file__).resolve().parents[2]
EV = ROOT / "logs" / "screen-2026-12-07-kalshi-ladder-lag" / "events.json.gz"


def main() -> None:
    evs = json.loads(gzip.decompress(EV.read_bytes()))
    cnt = Counter()
    for e in evs:
        mins = (e["close"] - e["open"]) // 60
        if mins <= 120:
            continue
        d = datetime.fromtimestamp(e["close"], timezone.utc)
        cnt[(e["series"], mins, d.strftime("%H:%M"), d.strftime("%a"))] += 1
    out = Counter()
    for (s, mins, hm, wd), n in cnt.items():
        out[f"{mins} min, close {hm} UTC, {wd}"] += n
    for k, n in sorted(out.items()):
        print(k, n)


if __name__ == "__main__":
    main()
