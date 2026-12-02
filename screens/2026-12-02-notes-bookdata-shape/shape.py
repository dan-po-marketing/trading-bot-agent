"""Data shape of the order-book record (set pm-updown), read after the freeze of screens/2026-12-02-stock-binaries-book.

Survey only: field names and types, tickers and counts of the market list, snapshot counts. It prints no price, no
size and no midpoint, and replays no rule. Its purpose is to catch a mismatch (ticker spelling, end times) between the
record and the frozen measuring script before the measurement's window ends.

Run: .venv/bin/python -I lab/tick.py --run screens 2026-12-02-notes-bookdata-shape/shape.py
"""
from __future__ import annotations

import json
from collections import Counter
from datetime import datetime, timedelta, timezone

from lab import books

UNIVERSE = set(json.loads((books.DATA.parent.parent / "screens" / "2026-12-02-stock-binaries-book" / "params.json")
                          .read_text())["universe"])


def main() -> None:
    meta = books.markets("pm-updown")
    print("markets in the list:", len(meta))
    if meta:
        one = next(iter(meta.values()))
        print("fields:", sorted(one))
    tick = Counter(m.get("ticker") for m in meta.values())
    print("tickers:", dict(sorted(tick.items())))
    print("universe tickers present:", sorted(UNIVERSE & set(tick)), "absent:", sorted(UNIVERSE - set(tick)))
    ends = Counter()
    for m in meta.values():
        t = datetime.fromtimestamp(int(m["end_ts"]), timezone.utc)
        ends[(t - timedelta(hours=5)).strftime("%Y-%m-%d %H:%M ET")] += 1
    print("end times (ET) and counts:", dict(sorted(ends.items())))
    first, last = books.first_ts("pm-updown"), books.last_ts("pm-updown")
    print("record:", books.iso(first) if first else None, "to", books.iso(last) if last else None)
    snaps = list(books.raw("pm-updown", first, last)) if first else []
    print("snapshots:", len(snaps))
    if snaps:
        r = snaps[-1]["rows"][0]
        print("row shape: id", type(r[0]).__name__, "| book_ts", type(r[1]).__name__, "| bids levels", len(r[2]),
              "of", [type(x).__name__ for x in (r[2][0] if r[2] else [])], "| asks levels", len(r[3]),
              "| last", type(r[4]).__name__)
        per = Counter(len(s["rows"]) for s in snaps)
        print("markets per snapshot (count: snapshots):", dict(sorted(per.items())))
        uni_ids = {i for i, m in meta.items() if m.get("ticker") in UNIVERSE}
        seen = Counter()
        for s in snaps:
            seen[sum(1 for x in s["rows"] if int(x[0]) in uni_ids)] += 1
        print("universe markets per snapshot (count: snapshots):", dict(sorted(seen.items())))


if __name__ == "__main__":
    main()
