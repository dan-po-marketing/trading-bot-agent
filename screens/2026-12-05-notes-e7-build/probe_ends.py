"""E7 build (lead directive 5): how the game state reads in the last minutes, format only.

For every game of lab/gamedata/ that the record shows ending (a row with ended = true), print the state fields of its
last 12 recorded rows before the first ended row: minute offset, period, clock, live, ended, the state's age
(state_ts - state_upd, when recorded) and whether the row had a book. It never prints a score, a price, a size or a
settled price. Also counts clock moves within a period for rows recorded after the 03:10 UTC fix (rows of 11 fields).

Prints one JSON object and writes it to work/ends.json.
"""
from __future__ import annotations

import gzip
import json
import re
import sys
from collections import Counter, defaultdict
from pathlib import Path

ROOT = Path(__file__).resolve().parents[2]
GD = ROOT / "lab" / "gamedata"
OUT = Path(__file__).resolve().parent / "work"


def secs(x):
    m = re.match(r"^(\d{1,2}):(\d{2})$", str(x or ""))
    return int(m.group(1)) * 60 + int(m.group(2)) if m else None


def main() -> None:
    games = json.loads((GD / "games.json").read_text())
    snaps = []
    for p in sorted(GD.glob("*.jsonl.gz")):
        with gzip.open(p, "rt") as f:
            snaps += [json.loads(x) for x in f if x.strip()]
    snaps.sort(key=lambda s: s["ts"])
    seq = defaultdict(list)
    for s in snaps:
        for r in s["rows"]:
            upd = r[10] if len(r) > 10 else None
            seq[str(r[0])].append({"ts": s["ts"], "period": r[2], "clock": r[3], "live": r[4], "ended": r[5],
                                   "age": (s["state_ts"] - upd) if upd else None, "book": bool(r[7] or r[8]),
                                   "n11": len(r) > 10})
    ends = {}
    for gid, xs in seq.items():
        i = next((k for k, x in enumerate(xs) if x["ended"] is True), None)
        if i is None:
            continue
        lg = games.get(gid, {}).get("league", "?")
        tail = xs[max(0, i - 12): i + 2]
        ends[f"{lg}|{gid}"] = [[round((x["ts"] - xs[i]["ts"]) / 60, 1), x["period"], x["clock"], x["live"],
                                x["ended"], x["age"], x["book"]] for x in tail]
    moves = defaultdict(Counter)
    prev = {}
    for gid, xs in seq.items():
        lg = games.get(gid, {}).get("league", "?")
        for x in xs:
            if not x["n11"]:
                continue
            sc = secs(x["clock"])
            key = (gid, x["period"])
            if sc is not None and key in prev:
                d = sc - prev[key]
                moves[lg]["down" if d < 0 else ("up" if d > 0 else "same")] += 1
                if d > 0:
                    moves[lg]["up_by_s_" + ("le30" if d <= 30 else ("le120" if d <= 120 else "gt120"))] += 1
            if sc is not None:
                prev[key] = sc
    out = {"games_with_end": len(ends), "clock_moves_after_fix": {k: dict(v) for k, v in moves.items()},
           "columns": ["min_from_first_ended_row", "period", "clock", "live", "ended", "state_age_s", "book"],
           "ends": ends}
    OUT.mkdir(exist_ok=True)
    (OUT / "ends.json").write_text(json.dumps(out, indent=1, default=str))
    json.dump({k: v for k, v in out.items() if k != "ends"}, sys.stdout, indent=1, default=str)
    print()
    for k, v in list(ends.items())[:40]:
        print(k, json.dumps(v, default=str))


if __name__ == "__main__":
    main()
