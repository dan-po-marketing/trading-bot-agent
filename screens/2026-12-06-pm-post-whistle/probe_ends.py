"""Coverage probe, before any freeze: does the game record (lab/gamedata/) keep a game's rows after it ends?

Counts only. For every game, it finds the first recorded row with ended = true and counts the rows recorded for that
game afterwards: how many, over how many minutes, and how many of them carry a book with at least one bid level and
at least one ask level (a count of levels, never their prices or sizes). It never reads a score, a price, a size, a
last-trade price or a settled price.

Writes work/probe_ends.json and prints it.
"""
from __future__ import annotations

import gzip
import json
from collections import Counter, defaultdict
from datetime import datetime, timezone
from pathlib import Path
from statistics import median

ROOT = Path(__file__).resolve().parents[2]
GD = ROOT / "lab" / "gamedata"
OUT = Path(__file__).resolve().parent / "work"


def q(xs, f):
    if not xs:
        return None
    xs = sorted(xs)
    return xs[min(len(xs) - 1, int(f * len(xs)))]


def main() -> None:
    games = json.loads((GD / "games.json").read_text())
    snaps = {}
    for p in sorted(GD.glob("*.jsonl.gz")):
        with gzip.open(p, "rt") as f:
            for x in f:
                if x.strip():
                    s = json.loads(x)
                    snaps.setdefault(int(s["ts"]), s)
    ts_all = sorted(snaps)
    seq = defaultdict(list)
    for t in ts_all:
        for r in snaps[t]["rows"]:
            seq[str(r[0])].append((t, r[4], r[5], r[2], r[6] is not None, bool(r[7]), bool(r[8])))
    per_league = Counter()
    ended_league = Counter()
    ended_day = Counter()
    post_rows, post_min, post_book2, flaps = [], [], [], 0
    no_post = 0
    by_league_post = defaultdict(list)
    periods_at_end = Counter()
    for gid, xs in seq.items():
        lg = games.get(gid, {}).get("league", "?")
        per_league[lg] += 1
        i = next((k for k, x in enumerate(xs) if x[2] is True), None)
        if i is None:
            continue
        ended_league[lg] += 1
        t0 = xs[i][0]
        ended_day[datetime.fromtimestamp(t0, timezone.utc).strftime("%Y-%m-%d")] += 1
        periods_at_end[str(xs[i][3])] += 1
        after = xs[i + 1:]
        if any(x[2] is False for x in after):
            flaps += 1
        if not after:
            no_post += 1
        post_rows.append(len(after))
        span = (xs[-1][0] - t0) / 60.0
        post_min.append(span)
        by_league_post[lg].append(len(after))
        post_book2.append(sum(1 for x in after if x[4] and x[5] and x[6]))
    combos = Counter()
    combos_first2 = Counter()
    lv_counts = defaultdict(list)
    for gid, xs in seq.items():
        i = next((k for k, x in enumerate(xs) if x[2] is True), None)
        if i is None:
            continue
        for j, x in enumerate(xs[i + 1:]):
            key = "no_book" if not x[4] else ("both" if x[5] and x[6] else ("bids_only" if x[5] else
                                                                            ("asks_only" if x[6] else "empty")))
            combos[key] += 1
            if j < 2:
                combos_first2[key] += 1
    # level counts after the end (how many price levels each side holds), never the prices themselves
    for t in ts_all:
        for r in snaps[t]["rows"]:
            if r[5] is True and r[6] is not None:
                lv_counts["bid_levels"].append(len(r[7] or []))
                lv_counts["ask_levels"].append(len(r[8] or []))
    # rows just before the first ended row whose period is an "End ..." state (the buzzer has sounded, the record has
    # not yet marked the game ended): how many, how long, and which book sides they hold (counts only)
    pre = Counter()
    pre_games = Counter()
    pre_span = []
    for gid, xs in seq.items():
        i = next((k for k, x in enumerate(xs) if x[2] is True), None)
        if i is None:
            continue
        j = i - 1
        n = 0
        while j >= 0 and str(xs[j][3]).startswith("End") and xs[j][2] is not True:
            x = xs[j]
            key = "no_book" if not x[4] else ("both" if x[5] and x[6] else ("bids_only" if x[5] else
                                                                            ("asks_only" if x[6] else "empty")))
            pre[key] += 1
            n += 1
            j -= 1
        pre_games[n] += 1
        if n:
            pre_span.append(n)
    out = {
        "end_state_rows_before_ended_by_book_side": dict(pre),
        "games_by_number_of_end_state_rows_before_ended": dict(sorted(pre_games.items())),
        "post_end_rows_by_book_side": dict(combos),
        "first_two_post_end_rows_by_book_side": dict(combos_first2),
        "ended_rows_level_counts_median": {k: median(v) for k, v in lv_counts.items()},
        "ended_rows_level_counts_p90": {k: q(v, 0.9) for k, v in lv_counts.items()},
        "snapshots": len(ts_all),
        "first": datetime.fromtimestamp(ts_all[0], timezone.utc).isoformat() if ts_all else None,
        "last": datetime.fromtimestamp(ts_all[-1], timezone.utc).isoformat() if ts_all else None,
        "games_known": len(games),
        "games_with_rows": dict(per_league),
        "games_ended": dict(ended_league),
        "games_ended_by_utc_day": dict(sorted(ended_day.items())),
        "period_at_first_ended_row": dict(periods_at_end.most_common()),
        "ended_games_with_no_row_after": no_post,
        "ended_games_whose_ended_flag_went_back_to_false": flaps,
        "rows_after_end": {"median": median(post_rows) if post_rows else None, "p10": q(post_rows, 0.1),
                           "p90": q(post_rows, 0.9), "max": max(post_rows) if post_rows else None},
        "minutes_from_end_to_last_row": {"median": median(post_min) if post_min else None,
                                         "p10": q(post_min, 0.1), "p90": q(post_min, 0.9),
                                         "max": max(post_min) if post_min else None},
        "rows_after_end_with_two_sided_book": {"median": median(post_book2) if post_book2 else None,
                                               "games_with_at_least_2": sum(1 for v in post_book2 if v >= 2)},
        "rows_after_end_by_league_median": {k: median(v) for k, v in by_league_post.items()},
    }
    OUT.mkdir(exist_ok=True)
    (OUT / "probe_ends.json").write_text(json.dumps(out, indent=1))
    print(json.dumps(out, indent=1))


if __name__ == "__main__":
    main()
