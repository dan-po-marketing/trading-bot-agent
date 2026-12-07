"""Screen 36 probe (coverage only): what screen 32's downloads hold for the final period of each game.

    .venv/bin/python -I lab/tick.py --run screens 2026-12-07-kalshi-late-momentum/probe_coverage.py

Reads only timestamps, periods, game-clock texts and identifiers: the games' series, event, ESPN id and market close
times; the ESPN plays' wall-clock stamps, period numbers and clock texts; the candles' end times. It never reads a bid,
an ask, a score, a result or a settlement value. Prints the sha256 of the input set (for params.json) and the counts
the protocol's Power section uses. Writes nothing but work/coverage.json."""
from __future__ import annotations

import gzip
import hashlib
import json
import statistics as st
from collections import Counter, defaultdict

from lab import common as c

HERE = c.ROOT / "screens" / "2026-12-07-kalshi-late-momentum"
SRC = c.ROOT / "screens" / "2026-12-05-kalshi-late-leader" / "work"
SER = {"KXNBAGAME": {"fp": 4, "mp": 99, "clock": "remaining"},
       "KXNHLGAME": {"fp": 3, "mp": 4, "clock": "elapsed", "plen": 1200, "otlen": 300},
       "KXNFLGAME": {"fp": 4, "mp": 99, "clock": "remaining"},
       "KXNCAAFGAME": {"fp": 4, "mp": 99, "clock": "remaining"},
       "KXNCAAMBGAME": {"fp": 2, "mp": 99, "clock": "remaining"}}
START_LAG_S, STATE_LAG_S, FILL_S = 120, 60, 60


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


def secs_left(s: str, per: int, txt):
    if txt is None:
        return None
    try:
        if ":" in str(txt):
            mm, ss = str(txt).split(":", 1)
            v = int(mm) * 60 + float(ss)
        else:
            v = float(txt)
    except ValueError:
        return None
    cfg = SER[s]
    if cfg["clock"] == "elapsed":
        if per <= cfg["fp"]:
            return cfg["plen"] - v
        if per <= cfg["mp"]:
            return cfg["otlen"] - v
        return None
    return v


def q(xs, p):
    return round(sorted(xs)[int(p * (len(xs) - 1))], 1) if xs else None


def main() -> None:
    fs = input_files()
    print("input files:", len(fs), "sha256 of the set:", input_hash(fs))
    games = rgz(SRC / "games.json.gz")
    espn, cand = {}, {}
    for p in sorted((SRC / "espn").glob("part-*.json.gz")):
        for k, v in rgz(p).items():
            # wall clock, running-max wall clock, period, clock text: no score is read
            espn[k] = {"n_wall": v.get("n_wall"), "rows": [(r[0], r[1], r[2], r[3]) for r in (v.get("plays") or [])]}
    for p in sorted((SRC / "candles").glob("part-*.json.gz")):
        for ev, d in rgz(p).items():
            cand[ev] = {tk: [r[0] for r in rows] for tk, rows in d.items()}
    by = defaultdict(Counter)
    win_min, last5_min, rows_in = defaultdict(list), defaultdict(list), defaultdict(list)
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
        rows = e["rows"]
        fp = SER[s]["fp"]
        fin = [w for w, mx, per, ck in rows if w is not None and int(per or 0) >= fp]
        if not fin:
            by[s]["no_final_period_play"] += 1
            continue
        b = min(fin)
        t = (b + START_LAG_S + 59) // 60 * 60
        n, n5, i, ts_in = 0, 0, -1, []
        while True:
            open_mk = [tk for tk, m in g["markets"].items() if m["close"] > t + FILL_S]
            if not open_mk:
                break
            while i + 1 < len(rows) and rows[i + 1][1] <= t - STATE_LAG_S:
                i += 1
            if i >= 0:
                w, mx, per, ck = rows[i]
                per = int(per or 0)
                left = secs_left(s, per, ck)
                if fp <= per <= SER[s]["mp"] and left is not None and left > 0:
                    n += 1
                    ts_in.append(t)
                    if left <= 300:
                        n5 += 1
            t += 60
        if n == 0:
            by[s]["no_late_window"] += 1
            continue
        by[s]["with_late_window"] += 1
        win_min[s].append(n)
        last5_min[s].append(n5)
        lo, hi = min(ts_in) - 180, max(ts_in) + FILL_S
        rows_in[s].append(sum(1 for tk, xs in cd.items() for x in xs if lo < x <= hi) / max(1, (hi - lo) / 60))
    out = {"inputs_sha256": input_hash(fs), "n_input_files": len(fs), "games": len(games),
           "by_series": {s: dict(v) for s, v in by.items()},
           "late_decision_minutes_p10_p50_p90": {s: [q(v, .1), q(v, .5), q(v, .9)] for s, v in win_min.items()},
           "of_which_clock_5min_or_less_p50": {s: q(v, .5) for s, v in last5_min.items()},
           "candles_per_minute_both_markets_p10_p50_p90": {s: [q(v, .1), q(v, .5), q(v, .9)]
                                                           for s, v in rows_in.items()},
           "total_with_late_window": sum(v["with_late_window"] for v in by.values()),
           "total_late_minutes": sum(sum(v) for v in win_min.values()),
           "total_late_minutes_clock_5min_or_less": sum(sum(v) for v in last5_min.values()),
           "median_candles_per_minute": round(st.median([x for v in rows_in.values() for x in v]), 3)}
    (HERE / "work").mkdir(parents=True, exist_ok=True)
    (HERE / "work" / "coverage.json").write_text(json.dumps(out, indent=1))
    print(json.dumps(out, indent=1))


if __name__ == "__main__":
    main()
