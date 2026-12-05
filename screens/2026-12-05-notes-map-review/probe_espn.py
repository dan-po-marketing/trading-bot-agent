"""Weekly map review 2026-12-05: can a public, keyless source give the game clock of past games, point in time?

Family T (late-game leader) has no history screen because no history held the score and clock beside a quote. Kalshi
keeps 1-minute bid/ask candles and a trade tape for settled game markets (LEARNINGS, Ops). If ESPN's public site API
gives each play's wall-clock time with the period and the clock, a replay on Kalshi could know, at each minute, which
games were in their last five minutes and who led.

This probe reads shape only: for one past date per league, the scoreboard's event count, and for two finished games
the play list's fields: how many plays carry a wall-clock time, the period and clock fields, and the spacing of
wall-clock times in the last period. It prints no score, no winner, no odds and no price. ESPN publishes no rate limit,
so the lab's default cap (0.4 requests a second) applies.

Prints one JSON object and writes it to work/espn.json.
"""
from __future__ import annotations

import json
import sys
from pathlib import Path

ROOT = Path(__file__).resolve().parents[2]
sys.path.insert(0, str(ROOT))
from lab import common as c  # noqa: E402

OUT = Path(__file__).resolve().parent / "work"
BASE = "https://site.api.espn.com/apis/site/v2/sports"
LEAGUES = {"nba": "basketball/nba", "cbb": "basketball/mens-college-basketball", "nhl": "hockey/nhl",
           "nfl": "football/nfl", "cfb": "football/college-football"}
DATE = {"nba": "20261120", "cbb": "20261120", "nhl": "20261120", "nfl": "20261116", "cfb": "20261115"}


def last_period_shape(plays: list[dict]) -> dict:
    """Spacing of wall-clock times among plays of the highest period number (no score read)."""
    per = [p for p in plays if isinstance(p.get("period"), dict)]
    if not per:
        return {}
    top = max(p["period"].get("number") or 0 for p in per)
    reg = [p for p in per if p["period"].get("number") == top]
    ts = sorted(int(c.parse(p["wallclock"]).timestamp()) for p in reg if p.get("wallclock"))
    gaps = [b - a for a, b in zip(ts, ts[1:])]
    gaps.sort()
    clocks = [p.get("clock", {}).get("displayValue") for p in reg[-5:]] if reg else []
    return {"period_number": top, "plays": len(reg), "with_wallclock": len(ts),
            "gap_median_s": gaps[len(gaps) // 2] if gaps else None, "gap_max_s": gaps[-1] if gaps else None,
            "span_min": round((ts[-1] - ts[0]) / 60, 1) if len(ts) > 1 else None,
            "last_clock_values": clocks}


def main() -> None:
    out = {}
    for lg, path in LEAGUES.items():
        row: dict = {"date": DATE[lg]}
        try:
            sb = c.get(f"{BASE}/{path}/scoreboard", dates=DATE[lg], limit=400)
        except Exception as ex:  # noqa: BLE001
            row["scoreboard_error"] = str(ex)[:200]
            out[lg] = row
            continue
        evs = sb.get("events") or []
        row["events"] = len(evs)
        done = [e for e in evs if (e.get("status") or {}).get("type", {}).get("completed")]
        row["completed"] = len(done)
        row["event_keys"] = sorted(evs[0].keys()) if evs else []
        games = []
        for e in done[:2]:
            g: dict = {"id": e.get("id"), "date": e.get("date")}
            try:
                sm = c.get(f"{BASE}/{path}/summary", event=e.get("id"))
            except Exception as ex:  # noqa: BLE001
                g["summary_error"] = str(ex)[:200]
                games.append(g)
                continue
            g["summary_keys"] = sorted(k for k in sm.keys() if k not in ("pickcenter", "odds", "againstTheSpread"))
            plays = sm.get("plays") or []
            if not plays and isinstance(sm.get("drives"), dict):      # football keeps plays inside drives
                plays = [p for d in (sm["drives"].get("previous") or []) for p in (d.get("plays") or [])]
                g["plays_from"] = "drives"
            g["plays"] = len(plays)
            g["play_keys"] = sorted(plays[0].keys()) if plays else []
            g["with_wallclock"] = sum(1 for p in plays if p.get("wallclock"))
            g["with_clock"] = sum(1 for p in plays if isinstance(p.get("clock"), dict))
            g["with_score_fields"] = sum(1 for p in plays if "homeScore" in p and "awayScore" in p)
            g["last_period"] = last_period_shape(plays)
            games.append(g)
        row["games"] = games
        out[lg] = row
    OUT.mkdir(exist_ok=True)
    (OUT / "espn.json").write_text(json.dumps(out, indent=1, default=str))
    json.dump(out, sys.stdout, indent=1, default=str)
    print()


if __name__ == "__main__":
    main()
