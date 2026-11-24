"""Diagnostic after the verdict (no outcome involved): why 3,945 listed games fell outside the window by their
moneyline gameStartTime. Prints the sports and how far their starts lie from the window.
    --run screens 2026-11-24-sports-favourites/diag_window.py
"""
from __future__ import annotations

import json
import statistics
from collections import Counter, defaultdict

from lab import common as c

CACHE = c.ROOT / "experiments" / "_screens" / "cache" / "2026-11-24-sports-favourites"
W0, W1 = 1794182400, 1795392000          # 2026-11-09 and 2026-11-23 00:00 UTC

by_game = defaultdict(lambda: {"ml": {}, "sport": None, "ev_start": set(), "slugs": set()})
for f in sorted((CACHE / "list").glob("*.json")):
    for e in json.loads(f.read_text()):
        g = by_game[e["gameId"]]
        g["sport"] = g["sport"] or e.get("sport")
        g["ev_start"].add(e.get("start"))
        g["slugs"].add(e.get("slug"))
        for m in e["ml"]:
            g["ml"][m["id"]] = m
out = []
for gid, g in by_game.items():
    starts = {m["start"] for m in g["ml"].values()}
    if len(starts) == 1:
        s = next(iter(starts))
        if s is not None and not (W0 <= s < W1):
            out.append((g["sport"], s, min(x for x in g["ev_start"] if x) if any(g["ev_start"]) else None,
                        sorted(g["slugs"])[0]))
print("outside:", len(out))
print("sports:", Counter(x[0] for x in out).most_common(12))
d = [(x[1] - W0) / 86400 if x[1] < W0 else (x[1] - W1) / 86400 for x in out]
print("days beyond the window edge: min", round(min(d), 2), "median", round(statistics.median(d), 2), "max",
      round(max(d), 2))
print("before W0:", sum(x[1] < W0 for x in out), "after W1:", sum(x[1] >= W1 for x in out))
gap = [(x[1] - x[2]) / 3600 for x in out if x[2]]
print("moneyline start minus event start (h): median", round(statistics.median(gap), 2), "share 0:",
      round(sum(abs(v) < 0.01 for v in gap) / len(gap), 3))
print("examples:", out[:6])
