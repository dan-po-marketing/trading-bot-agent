"""E7 build (lead directive 5): the shape of Gamma's and the CLOB's answers for games of the record, format only.

For a few games of lab/gamedata/games.json that the record shows as done, read Gamma /markets?slug=<slug> and CLOB
/markets/<conditionId>, and print field names, status flags and timestamps. It never prints a price, an outcome
price, a winner flag or a score: only which fields exist and when the market closed against when the record first saw
the game ended (games.json `ended_seen`), to choose how E7 learns the publication time of a result.

Prints one JSON object and writes it to work/gamma.json.
"""
from __future__ import annotations

import json
import sys
from datetime import datetime, timezone
from pathlib import Path

ROOT = Path(__file__).resolve().parents[2]
sys.path.insert(0, str(ROOT))
from lab import common as c  # noqa: E402

GD = ROOT / "lab" / "gamedata"
OUT = Path(__file__).resolve().parent / "work"
TIME_KEYS = ("closedTime", "umaEndDate", "endDate", "endDateIso", "updatedAt", "gameStartTime", "createdAt",
             "umaResolutionStatus", "umaResolutionStatuses", "closed", "active", "acceptingOrders", "archived",
             "automaticallyResolved", "resolvedBy", "sportsMarketType", "negRisk", "enableOrderBook")


def ts_of(s):
    try:
        return int(c.parse(str(s).replace(" ", "T").replace("+00", "Z")).timestamp())
    except Exception:  # noqa: BLE001
        return None


def main() -> None:
    games = json.loads((GD / "games.json").read_text())
    done = sorted((g for g in games.values() if g.get("done") and g.get("ended_seen")), key=lambda g: g["ended_seen"])
    pick = []
    seen = set()
    for g in done:                      # one or two games of each league
        if sum(1 for x in pick if x["league"] == g["league"]) < 2:
            pick.append(g)
        seen.add(g["league"])
    out = {"picked": len(pick), "games": []}
    for g in pick:
        row = {"league": g["league"], "slug": g["slug"], "ended_seen": g["ended_seen"]}
        try:
            ms = c.get("https://gamma-api.polymarket.com/markets", slug=g["slug"], closed="true")
            if not ms:
                ms = c.get("https://gamma-api.polymarket.com/markets", slug=g["slug"])
        except Exception as ex:  # noqa: BLE001
            row["gamma_error"] = str(ex)[:200]
            out["games"].append(row)
            continue
        row["gamma_rows"] = len(ms) if isinstance(ms, list) else None
        m = ms[0] if isinstance(ms, list) and ms else {}
        row["gamma_keys"] = sorted(m.keys())
        row["fields"] = {k: m.get(k) for k in TIME_KEYS if k in m}
        ct = ts_of(m.get("closedTime")) if m.get("closedTime") else None
        row["closed_minus_ended_seen_s"] = (ct - g["ended_seen"]) if ct else None
        row["has_conditionId"] = bool(m.get("conditionId"))
        row["token_ids_match_record"] = (json.loads(m.get("clobTokenIds") or "[]") == [g["t0"], g["t1"]]) if m else None
        row["outcomes_match_record"] = (json.loads(m.get("outcomes") or "[]") == g.get("outcomes")) if m else None
        if m.get("conditionId"):
            try:
                cm = c.get(f"https://clob.polymarket.com/markets/{m['conditionId']}")
                row["clob_keys"] = sorted(cm.keys())
                row["clob_flags"] = {k: cm.get(k) for k in ("closed", "active", "accepting_orders", "archived",
                                                            "end_date_iso", "game_start_time") if k in cm}
                toks = cm.get("tokens") or []
                row["clob_token_keys"] = sorted(toks[0].keys()) if toks else None
                row["clob_token_ids_match"] = sorted(str(t.get("token_id")) for t in toks) == sorted([g["t0"], g["t1"]])
                row["clob_has_winner_field"] = all("winner" in t for t in toks) if toks else None
            except Exception as ex:  # noqa: BLE001
                row["clob_error"] = str(ex)[:200]
        out["games"].append(row)
    OUT.mkdir(exist_ok=True)
    (OUT / "gamma.json").write_text(json.dumps(out, indent=1, default=str))
    json.dump(out, sys.stdout, indent=1, default=str)
    print()


if __name__ == "__main__":
    main()
