"""Screen 33 probe (coverage only): what screen 32's downloads hold for the early part of each game.

    .venv/bin/python -I lab/tick.py --run screens 2026-12-06-kalshi-early-fade/probe_coverage.py

Reads only timestamps, periods and identifiers: the games' series, event, ESPN id, scheduled start and market close;
the ESPN plays' wall-clock stamps and period numbers; the candles' end times. It never reads a bid, an ask, a score,
a result or a settlement value. Prints the sha256 of the input set (for params.json) and the counts the protocol's
Power section uses. Writes nothing but work/coverage.json."""
from __future__ import annotations

import gzip
import hashlib
import json
import statistics as st
from collections import Counter, defaultdict

from lab import common as c

HERE = c.ROOT / "screens" / "2026-12-06-kalshi-early-fade"
SRC = c.ROOT / "screens" / "2026-12-05-kalshi-late-leader" / "work"
FINAL = {"KXNBAGAME": 4, "KXNHLGAME": 3, "KXNFLGAME": 4, "KXNCAAFGAME": 4, "KXNCAAMBGAME": 2}
FROM_START_S, LOOK_S, MARGIN_S = 1800, 180, 120


def ts(s) -> int:
    return int(c.parse(s).timestamp())


def rgz(p):
    return json.loads(gzip.decompress(p.read_bytes()))


def input_files() -> list:
    fs = [SRC / "games.json.gz"]
    for sub in ("candles", "espn"):
        fs += sorted((SRC / sub).glob("part-*.json.gz"))
        if (SRC / sub / "failed.json").exists():
            fs.append(SRC / sub / "failed.json")
    return fs


def input_hash(fs: list) -> str:
    h = hashlib.sha256()
    for p in fs:
        h.update(str(p.relative_to(SRC)).encode() + b"\0" + hashlib.sha256(p.read_bytes()).hexdigest().encode() + b"\n")
    return h.hexdigest()


def q(xs, p):
    return round(sorted(xs)[int(p * (len(xs) - 1))], 1) if xs else None


def main() -> None:
    fs = input_files()
    print("input files:", len(fs), "sha256 of the set:", input_hash(fs))
    games = rgz(SRC / "games.json.gz")
    espn, cand = {}, {}
    for p in sorted((SRC / "espn").glob("part-*.json.gz")):
        for k, v in rgz(p).items():
            espn[k] = {"n_wall": v.get("n_wall"), "wp": [(r[0], r[2]) for r in (v.get("plays") or [])]}
    for p in sorted((SRC / "candles").glob("part-*.json.gz")):
        for ev, d in rgz(p).items():
            cand[ev] = {tk: [r[0] for r in rows] for tk, rows in d.items()}
    by = defaultdict(Counter)
    win_min, to_final, rows_in = defaultdict(list), defaultdict(list), defaultdict(list)
    for g in games:
        s = g["series"]
        by[s]["games"] += 1
        e, cd = espn.get(g["espn_id"]), cand.get(g["event"])
        if e is None or cd is None:
            by[s]["missing_download"] += 1
            continue
        if not e["n_wall"]:
            by[s]["no_wallclock"] += 1
            continue
        fin = [w for w, per in e["wp"] if per >= FINAL[s]]
        if not fin:
            by[s]["no_final_period_play"] += 1
            continue
        b = min(fin)
        end = g["close"] + 120
        a = ts(g["start"]) + FROM_START_S if g.get("start") else end - 5 * 3600
        a = max(a, end - 8 * 3600)
        a -= a % 60
        first_t, last_t = a + LOOK_S, b - MARGIN_S
        n = max(0, (last_t - first_t) // 60 + 1) if last_t >= first_t else 0
        if g.get("start"):
            to_final[s].append((b - ts(g["start"])) / 60)
        if n <= 0:
            by[s]["no_early_window"] += 1
            continue
        by[s]["with_early_window"] += 1
        win_min[s].append(n)
        rows_in[s].append(sum(1 for tk, xs in cd.items() for x in xs if a < x <= last_t))
    out = {"inputs_sha256": input_hash(fs), "n_input_files": len(fs), "games": len(games),
           "by_series": {s: dict(v) for s, v in by.items()},
           "early_window_minutes_p10_p50_p90": {s: [q(v, .1), q(v, .5), q(v, .9)] for s, v in win_min.items()},
           "start_to_final_period_min_p10_p50_p90": {s: [q(v, .1), q(v, .5), q(v, .9)] for s, v in to_final.items()},
           "candles_in_window_both_markets_p10_p50_p90": {s: [q(v, .1), q(v, .5), q(v, .9)] for s, v in rows_in.items()},
           "total_with_early_window": sum(v["with_early_window"] for v in by.values()),
           "total_early_minutes": sum(sum(v) for v in win_min.values()),
           "median_candles_per_window_minute": round(st.median(
               [r / n for s in win_min for r, n in zip(rows_in[s], win_min[s]) if n]), 3)}
    (HERE / "work").mkdir(parents=True, exist_ok=True)
    (HERE / "work" / "coverage.json").write_text(json.dumps(out, indent=1))
    print(json.dumps(out, indent=1))


if __name__ == "__main__":
    main()
