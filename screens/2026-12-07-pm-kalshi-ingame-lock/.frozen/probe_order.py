"""Coverage probe 2 (before any freeze). (1) Runs only screen.py's rule-2 matching (match(), no price is used) on the
listing that probe_match.py stored (tickers, team labels, close times: no price, no result) and counts matches by method
and league. (2) Checks the matching's side assignment, i.e. that a slug's first team code is the record's first
outcome: against the Kalshi team labels where a label names one outcome (college), and against Polymarket's public team
table (Gamma /teams: names and abbreviations) where it covers the code. Reads names, codes and flags only; never a
price, a size, a book level, a trade, a score or a result.

    .venv/bin/python -I lab/tick.py --run screens 2026-12-07-pm-kalshi-ingame-lock/probe_order.py
"""
from __future__ import annotations

import gzip
import importlib.util
import json
from collections import Counter

from lab import common as c

HERE = c.ROOT / "screens" / "2026-12-07-pm-kalshi-ingame-lock"
WORK = HERE / "work"
GAMMA = "https://gamma-api.polymarket.com"


def load_screen():
    spec = importlib.util.spec_from_file_location("screen37", HERE / "screen.py")
    mod = importlib.util.module_from_spec(spec)
    spec.loader.exec_module(mod)
    return mod


def teams(league: str) -> list[dict]:
    out = []
    for page in range(10):
        try:
            r = c.get(f"{GAMMA}/teams", league=league, limit=500, offset=500 * page)
        except Exception as e:  # noqa: BLE001
            return out + [{"error": str(e)[:200]}] if not out else out
        if not isinstance(r, list) or not r:
            break
        out += [{"league": t.get("league"), "name": t.get("name"), "abbreviation": t.get("abbreviation"),
                 "alias": t.get("alias")} for t in r]
        if len(r) < 500:
            break
    return out


def main() -> int:
    s = load_screen()
    listing = json.loads(gzip.decompress((WORK / "probe_listing.json.gz").read_bytes()))
    games = c.read_json(c.LAB / "gamedata" / "games.json", {})
    snaps, _ = s.load_record()
    live = s.live_games(snaps)
    matched, cnt = s.match(games, live, listing)
    by = Counter((g["league"], g["how"]) for g in matched)
    # side check 1: Kalshi labels that name exactly one outcome
    lab_chk = Counter()
    # side check 2: Gamma team table
    tab = {}
    tcount = {}
    for lg in s.SER:
        ts_ = teams(lg)
        tcount[lg] = len([t for t in ts_ if "error" not in t])
        if ts_ and "error" in ts_[-1]:
            tcount[lg + "_error"] = ts_[-1]["error"]
        for t in ts_:
            if t.get("abbreviation") and t.get("name") and (t.get("league") or lg) == lg:
                tab.setdefault((lg, str(t["abbreviation"]).lower()), set()).add(s.norm(t["name"]))
    gam_chk = Counter()
    examples = []
    for g in matched:
        outs = g["outcomes"]
        for i, tk in enumerate(g["kalshi"]):
            j = s.name_side(g["markets"][tk]["label"] or "", outs)
            if j is None:
                lab_chk[f"{g['league']}_{g['how']}_no_label_side"] += 1
            elif j == i:
                lab_chk[f"{g['league']}_{g['how']}_agree"] += 1
            else:
                lab_chk[f"{g['league']}_{g['how']}_DISAGREE"] += 1
                if len(examples) < 10:
                    examples.append({"slug": g["slug"], "outcomes": outs, "kalshi": g["kalshi"],
                                     "label": g["markets"][tk]["label"]})
        _, codes = s.slug_parts(g["slug"])
        for i, code in enumerate(codes):
            names = tab.get((g["league"], code.lower()))
            if not names:
                gam_chk[f"{g['league']}_unknown"] += 1
                continue
            hit = [j for j, o in enumerate(outs) if s.norm(o) in names]
            if len(hit) != 1:
                gam_chk[f"{g['league']}_no_unique_name"] += 1
            elif hit[0] == i:
                gam_chk[f"{g['league']}_slug_order_agrees"] += 1
            else:
                gam_chk[f"{g['league']}_SLUG_ORDER_DISAGREES"] += 1
                if len(examples) < 10:
                    examples.append({"slug": g["slug"], "outcomes": outs, "code": code, "gamma_names": sorted(names)})
    out = {"match_counts": dict(sorted(cnt.items())), "matched_by_league_how": {f"{a}_{b}": n for (a, b), n in
                                                                               sorted(by.items())},
           "gamma_team_rows": tcount, "label_side_check": dict(sorted(lab_chk.items())),
           "gamma_side_check": dict(sorted(gam_chk.items())), "disagree_examples": examples}
    (WORK / "probe_order.json").write_text(json.dumps(out, indent=1))
    print(json.dumps(out, indent=1))
    return 0


if __name__ == "__main__":
    raise SystemExit(main())
