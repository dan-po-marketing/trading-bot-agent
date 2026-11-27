"""Exploratory, written after the verdict (information only): which events the new-wallet copies fell in.
Counts copies (primary run) by event slug, and the share whose event slug names an election or a vote."""
import gzip
import json
import re
from collections import Counter

from lab import common as c

HERE = c.ROOT / "screens" / "2026-11-27-fresh-wallets"
with gzip.open(HERE / "units.json.gz", "rt") as f:
    rows = json.load(f)
cols, rows = rows[0], rows[1:]
ix = {k: i for i, k in enumerate(cols)}
new = [r for r in rows if r[ix["group"]] == "new" and r[ix["run"]] == "primary"]
est = [r for r in rows if r[ix["group"]] == "established" and r[ix["run"]] == "primary"]
VOTE = re.compile(r"election|elect|mayor|senate|house|parliament|president|governor|prime-minister|vote|referendum|"
                  r"primary|nominee|party|seats|congress", re.I)
for name, us in (("new", new), ("established", est)):
    ev = Counter(r[ix["event"]] for r in us)
    vote = sum(n for e, n in ev.items() if VOTE.search(e))
    print(name, "copies", len(us), "events", len(ev), "copies in vote-like events", vote,
          f"({vote / max(len(us), 1):.0%})", "vote-like events", sum(1 for e in ev if VOTE.search(e)))
    for e, n in ev.most_common(12):
        print("   ", n, e[:80])
