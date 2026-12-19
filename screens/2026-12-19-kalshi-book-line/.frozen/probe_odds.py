"""Coverage probe (before any freeze): do ESPN's past scoreboards and summaries keep a sportsbook line per game?

Reads only the SHAPE of the odds objects: key paths, provider names and how many games carry each field.
It never prints or stores a number from an odds field (no line, no price), and it reads no score or outcome.

    --run screens 2026-12-19-kalshi-book-line/probe_odds.py
"""
from __future__ import annotations

import json
from collections import Counter

from lab import common as c

HERE = c.ROOT / "screens" / "2026-12-19-kalshi-book-line"
ESPN = "https://site.api.espn.com/apis/site/v2/sports"
LEAGUES = {"nba": ("basketball/nba", None), "ncaamb": ("basketball/mens-college-basketball", "50"),
           "nhl": ("hockey/nhl", None), "nfl": ("football/nfl", None), "ncaaf": ("football/college-football", "80")}
DATES = ["20261020", "20261108", "20261125", "20261215"]


def paths(o, pre="", out=None, depth=0):
    """Key paths of a JSON object (dict keys joined by '.', lists as []). Values are never kept."""
    out = out if out is not None else set()
    if depth > 6:
        return out
    if isinstance(o, dict):
        for k, v in o.items():
            p = f"{pre}.{k}" if pre else k
            out.add(p)
            paths(v, p, out, depth + 1)
    elif isinstance(o, list):
        for v in o[:3]:
            paths(v, pre + "[]", out, depth + 1)
    return out


def main() -> int:
    rep = {}
    for lg, (path, grp) in LEAGUES.items():
        for d in DATES:
            q = {"dates": d, "limit": 300}
            if grp:
                q["groups"] = grp
            try:
                evs = c.get(f"{ESPN}/{path}/scoreboard", **q).get("events") or []
            except Exception as e:  # noqa: BLE001
                rep[f"{lg}-{d}"] = {"error": type(e).__name__}
                continue
            n, with_odds, prov, keyp = len(evs), 0, Counter(), Counter()
            for e in evs:
                comp = (e.get("competitions") or [{}])[0]
                odds = comp.get("odds") or []
                if odds:
                    with_odds += 1
                for o in odds:
                    prov[((o.get("provider") or {}).get("name")) or "?"] += 1
                    for p in paths(o):
                        keyp[p] += 1
            summ = {}
            if evs:
                eid = evs[0].get("id")
                try:
                    sm = c.get(f"{ESPN}/{path}/summary", event=eid)
                    pc = sm.get("pickcenter") or []
                    summ = {"pickcenter_entries": len(pc),
                            "pickcenter_providers": [((x.get("provider") or {}).get("name")) for x in pc],
                            "pickcenter_paths": sorted({p for x in pc for p in paths(x)})[:80],
                            "odds_key_present": "odds" in sm, "top_keys": sorted(sm.keys())}
                except Exception as ex:  # noqa: BLE001
                    summ = {"error": type(ex).__name__}
            rep[f"{lg}-{d}"] = {"events": n, "events_with_odds": with_odds, "providers": dict(prov),
                                "odds_paths_count": dict(sorted(keyp.items())), "first_summary": summ}
            print(lg, d, n, with_odds, dict(prov))
    (HERE / "work").mkdir(parents=True, exist_ok=True)
    (HERE / "work" / "probe_odds.json").write_text(json.dumps(rep, indent=1))
    return 0


if __name__ == "__main__":
    raise SystemExit(main())
