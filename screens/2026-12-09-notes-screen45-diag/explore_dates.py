"""Screen 45 after its verdict: positions and the floor share (near-certain sides offered at 95-99c) by UTC date of the
close, to see when offers at the floor appeared. Re-runs the frozen screen.py's own scan() on its downloads with one
floor counter a date; changes nothing in the screen folder. Director, 2026-12-09.

    --run screens 2026-12-09-notes-screen45-diag/explore_dates.py
"""
from __future__ import annotations

import importlib.util
import json
from collections import Counter, defaultdict
from pathlib import Path

HERE = Path(__file__).resolve().parent
SCREEN = HERE.parent / "2026-12-09-kalshi-tick-floor"
spec = importlib.util.spec_from_file_location("tick_floor_screen", SCREEN / "screen.py")
s = importlib.util.module_from_spec(spec)
spec.loader.exec_module(s)


def main() -> int:
    events = {e["event"]: e for e in s.rgz(s.LOGS / "events.json.gz")}
    sel = s.rgz(s.LOGS / "selection.json.gz")
    jobs = s.rgz(s.LOGS / "candle_jobs.json.gz")
    perps = {sym: s.Perp(sym) for sym in sorted({v["perp"] for v in s.SER.values()})}
    files_by_key = defaultdict(list)
    for key, k, tks, a, b in jobs:
        files_by_key[key].append(k)
    events_by_key = defaultdict(list)
    for ev in sel:
        events_by_key[s.gkey(events[ev])].append(ev)
    floor = defaultdict(Counter)
    npos = defaultdict(Counter)
    for key in sorted(files_by_key, key=lambda x: (int(x.split("-")[0]), x)):
        raw = {}
        for k in files_by_key[key]:
            for tk, rows in s.rgz(s.cand_file(key, k)).items():
                raw.setdefault(tk, []).extend(rows)
        for ev in sorted(events_by_key[key]):
            e = events[ev]
            grids = {x[0]: s.quote_grid(raw[x[0]], e["close"]) for x in sel[ev] if x[0] in raw}
            d = s.day_of(e["close"])
            for p in s.scan(e, sel[ev], grids, perps[s.SER[e["series"]]["perp"]], Counter(), floor[d]):
                npos[d][p["series"]] += 1
    out = {}
    for d in sorted(floor):
        f = floor[d]
        cert = f["certain_minutes_yes"] + f["certain_minutes_no"]
        off = f["offered_minutes_yes"] + f["offered_minutes_no"]
        out[d] = {"positions": sum(npos[d].values()), "offered_minutes": off, "certain_minutes": cert,
                  "floor_share": round(off / cert, 5) if cert else None, "by_series": dict(npos[d])}
    (HERE / "work").mkdir(parents=True, exist_ok=True)
    (HERE / "work" / "dates.json").write_text(json.dumps(out, indent=1))
    for d, v in out.items():
        print(d, v["positions"], v["offered_minutes"], v["certain_minutes"], v["floor_share"], json.dumps(v["by_series"]))
    return 0


if __name__ == "__main__":
    raise SystemExit(main())
