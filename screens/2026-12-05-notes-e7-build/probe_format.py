"""E7 build (lead directive 5): the shape of the game record lab/gamedata/, format and coverage only.

Reads lab/gamedata/games.json and lab/gamedata/<day>.jsonl.gz. It never reads a book price, a size, a last trade
price, a settled price (games.json `final`) or any outcome. It reads the game state (period, clock, score, live,
ended, update time), the presence and the number of book levels, the fee schedule and the timing of snapshots.

Prints one JSON object and writes it to work/format.json.
"""
from __future__ import annotations

import gzip
import json
import re
import statistics
import sys
from collections import Counter, defaultdict
from datetime import datetime, timezone
from pathlib import Path

ROOT = Path(__file__).resolve().parents[2]
GD = ROOT / "lab" / "gamedata"
OUT = Path(__file__).resolve().parent / "work"

LAST = {"Q4", "H2", "P3", "OT"}
RX = {"MM:SS": re.compile(r"^\d{1,2}:\d{2}$"), "MM:SS.s": re.compile(r"^\d{1,2}:\d{2}\.\d+$"),
      "SS.s": re.compile(r"^\d{1,2}\.\d+$"), "digits": re.compile(r"^\d+$")}


def cls(x) -> str:
    if x is None:
        return "None"
    if x == "":
        return "empty"
    for k, r in RX.items():
        if r.match(str(x)):
            return k
    return "other"


def secs(x) -> int | None:
    m = re.match(r"^(\d{1,2}):(\d{2})$", str(x or ""))
    return int(m.group(1)) * 60 + int(m.group(2)) if m else None


def q(xs: list[float], p: float):
    if not xs:
        return None
    xs = sorted(xs)
    return xs[min(len(xs) - 1, int(p * len(xs)))]


def main() -> None:
    games = json.loads((GD / "games.json").read_text())
    g_keys = Counter()
    leagues = Counter()
    fees = Counter()
    ticks = Counter()
    outcomes_ex = defaultdict(list)
    done = Counter()
    for gid, g in games.items():
        g_keys.update(g.keys())
        leagues[g.get("league")] += 1
        fees[json.dumps(g.get("fee_schedule"), sort_keys=True)] += 1
        ticks[str(g.get("tick"))] += 1
        done[(g.get("league"), g.get("done"))] += 1
        if len(outcomes_ex[g.get("league")]) < 3:
            outcomes_ex[g.get("league")].append({"slug": g.get("slug"), "outcomes": g.get("outcomes")})
    snaps = []
    for p in sorted(GD.glob("*.jsonl.gz")):
        with gzip.open(p, "rt") as f:
            snaps += [json.loads(x) for x in f if x.strip()]
    snaps.sort(key=lambda s: s["ts"])
    s_keys = Counter()
    for s in snaps:
        s_keys.update(s.keys())
    lag_slot = [s["ts"] - s["slot"] for s in snaps]
    lag_state = [s["ts"] - s["state_ts"] for s in snaps if s.get("state_ts")]
    gaps = Counter()
    for a, b in zip(snaps[:-1], snaps[1:]):
        d = b["slot"] - a["slot"]
        gaps["60" if d == 60 else ("<=120" if d <= 120 else (">120,<=600" if d <= 600 else ">600"))] += 1
    rowlen = Counter()
    period = defaultdict(Counter)
    el_cls = defaultdict(Counter)
    el_other = defaultdict(set)
    live_t, ended_t = Counter(), Counter()
    age_live = defaultdict(list)
    book_present = Counter()
    nlev = Counter()
    score_cls = Counter()
    direction = defaultdict(Counter)
    prev = {}
    per_snap_n = []
    elig_games = defaultdict(set)
    last_period_games = defaultdict(set)
    fresh_last5 = defaultdict(set)
    for s in snaps:
        per_snap_n.append(len(s["rows"]))
        for r in s["rows"]:
            rowlen[len(r)] += 1
            gid = str(r[0])
            g = games.get(gid, {})
            lg = g.get("league", "?")
            sc, per, el, live, ended = r[1], r[2], r[3], r[4], r[5]
            upd = r[10] if len(r) > 10 else None
            period[lg][str(per)] += 1
            el_cls[lg][cls(el)] += 1
            if cls(el) == "other" and len(el_other[lg]) < 8:
                el_other[lg].add(str(el))
            live_t[repr(live)] += 1
            ended_t[repr(ended)] += 1
            bk = r[6] is not None and (len(r[7]) > 0 or len(r[8]) > 0)
            book_present[(lg, bk)] += 1
            nlev[(len(r[7]), len(r[8]))] += 1
            score_cls["A-B" if re.match(r"^\d+-\d+$", str(sc or "")) else ("None" if sc is None else "other")] += 1
            age = (s["state_ts"] - upd) if (upd and s.get("state_ts")) else None
            if live is True and age is not None:
                age_live[lg].append(age)
            sec = secs(el)
            key = (gid, str(per))
            if sec is not None and key in prev:
                d = sec - prev[key]
                direction[lg]["down" if d < 0 else ("up" if d > 0 else "same")] += 1
            if sec is not None:
                prev[key] = sec
            if live is True and not ended and str(per) in LAST:
                last_period_games[lg].add(gid)
                if sec is not None and sec <= 300:
                    fresh = age is not None and age <= 120
                    m = re.match(r"^(\d+)-(\d+)$", str(sc or ""))
                    if fresh:
                        fresh_last5[lg].add(gid)
                    if fresh and m and m.group(1) != m.group(2):
                        elig_games[lg].add(gid)
    t0 = datetime.fromtimestamp(snaps[0]["ts"], timezone.utc).isoformat() if snaps else None
    t1 = datetime.fromtimestamp(snaps[-1]["ts"], timezone.utc).isoformat() if snaps else None
    out = {
        "games": len(games), "game_keys": dict(g_keys), "leagues": dict(leagues), "fee_schedules": dict(fees),
        "ticks": dict(ticks), "done_by_league": {f"{k[0]}|{k[1]}": v for k, v in done.items()},
        "outcomes_examples": outcomes_ex,
        "snapshots": len(snaps), "first": t0, "last": t1, "snap_keys": dict(s_keys),
        "ts_minus_slot": {"median": q(lag_slot, 0.5), "p90": q(lag_slot, 0.9), "max": max(lag_slot) if lag_slot else None},
        "ts_minus_state_ts": {"median": q(lag_state, 0.5), "p90": q(lag_state, 0.9),
                              "min": min(lag_state) if lag_state else None, "max": max(lag_state) if lag_state else None},
        "slot_gaps": dict(gaps), "rows_per_snapshot_max": max(per_snap_n) if per_snap_n else None,
        "row_lengths": dict(rowlen),
        "period_values": {k: dict(v.most_common()) for k, v in period.items()},
        "elapsed_classes": {k: dict(v) for k, v in el_cls.items()},
        "elapsed_other_examples": {k: sorted(v) for k, v in el_other.items()},
        "live_values": dict(live_t), "ended_values": dict(ended_t),
        "state_age_live_s": {k: {"n": len(v), "median": q(v, 0.5), "p90": q(v, 0.9), "share_le_120": round(sum(1 for x in v if x <= 120) / len(v), 3) if v else None} for k, v in age_live.items()},
        "book_present": {f"{k[0]}|{k[1]}": v for k, v in book_present.items()},
        "levels_bids_asks": {f"{k[0]}|{k[1]}": v for k, v in nlev.most_common(12)},
        "score_classes": dict(score_cls),
        "clock_direction_within_period": {k: dict(v) for k, v in direction.items()},
        "games_reaching_last_period_live": {k: len(v) for k, v in last_period_games.items()},
        "games_last5_fresh_state": {k: len(v) for k, v in fresh_last5.items()},
        "games_state_eligible_untied": {k: len(v) for k, v in elig_games.items()},
    }
    OUT.mkdir(exist_ok=True)
    (OUT / "format.json").write_text(json.dumps(out, indent=1, ensure_ascii=False, default=str))
    json.dump(out, sys.stdout, indent=1, ensure_ascii=False, default=str)
    print()


if __name__ == "__main__":
    main()
