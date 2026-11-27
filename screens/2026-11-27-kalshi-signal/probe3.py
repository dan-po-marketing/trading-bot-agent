"""Director probe 3, 2026-11-27 (team names and times only; no price, no result): can each Kalshi game event in the six
two-team US leagues be matched to one Polymarket game, by league, start time and team names? Sample: games ending
2026-11-20..11-23. Prints match counts and unmatched names, to fix the matching rule before the protocol."""
from __future__ import annotations

import json
import re
from collections import Counter, defaultdict
from datetime import datetime, timedelta, timezone

from lab import common as c

K = "https://api.elections.kalshi.com/trade-api/v2"
GAMMA = "https://gamma-api.polymarket.com"
LEAGUES = {"KXNBAGAME": "nba", "KXNHLGAME": "nhl", "KXNFLGAME": "nfl", "KXNCAAFGAME": "cfb",
           "KXNCAAMBGAME": "cbb", "KXNCAAWBGAME": "cwbb"}
D0, D1 = datetime(2026, 11, 20, tzinfo=timezone.utc), datetime(2026, 11, 24, tzinfo=timezone.utc)


def norm(s: str) -> str:
    s = (s or "").lower().replace("&", " and ").replace("'", "").replace("’", "")
    s = re.sub(r"\bst\.?(?=\s|$)", "state", s)
    s = re.sub(r"[^a-z0-9 ]+", " ", s)
    return " ".join(s.split())


def kalshi_events(series: str) -> list[dict]:
    out, cursor = [], None
    for _ in range(30):
        q = {"series_ticker": series, "status": "settled", "with_nested_markets": "true", "limit": 200}
        if cursor:
            q["cursor"] = cursor
        r = c.get(f"{K}/events", **q)
        evs = r.get("events", [])
        for e in evs:
            ms = e.get("markets") or []
            if not ms:
                continue
            occ = ms[0].get("occurrence_datetime") or ms[0].get("expected_expiration_time")
            if not occ:
                continue
            t = c.parse(occ)
            if D0 <= t < D1:
                out.append({"event": e["event_ticker"], "sub": e.get("sub_title"), "title": e.get("title"),
                            "occ": int(t.timestamp()),
                            "teams": [(m["ticker"].rsplit("-", 1)[-1], m.get("yes_sub_title")) for m in ms]})
        cursor = r.get("cursor")
        if not cursor or not evs:
            break
        last = min((c.parse((e.get("markets") or [{}])[0].get("occurrence_datetime") or "2100-01-01T00:00:00Z")
                    for e in evs), default=None)
        if last and last < D0 - timedelta(days=3):
            break
    return out


def pm_games() -> list[dict]:
    out = {}
    d = D0 - timedelta(days=1)
    while d < D1 + timedelta(days=1):
        for h in (0, 6, 12, 18):
            a, b = d + timedelta(hours=h), d + timedelta(hours=h + 6) - timedelta(seconds=1)
            for page in range(21):
                r = c.get(f"{GAMMA}/events", tag_slug="sports", closed="true", limit=100, offset=page * 100,
                          end_date_min=c.iso(a), end_date_max=c.iso(b))
                for e in r:
                    sp = e.get("sport")
                    code = sp.get("sport") if isinstance(sp, dict) else sp
                    if not e.get("gameId") or code not in LEAGUES.values():
                        continue
                    ml = [m for m in e.get("markets") or [] if m.get("sportsMarketType") == "moneyline"]
                    if len(ml) != 1:
                        continue
                    outs = json.loads(ml[0]["outcomes"]) if isinstance(ml[0]["outcomes"], str) else ml[0]["outcomes"]
                    st = ml[0].get("gameStartTime")
                    if not st or len(outs) != 2:
                        continue
                    teams = e.get("teams") or []
                    out[str(e["gameId"])] = {"gid": str(e["gameId"]), "sport": code, "outcomes": outs,
                                             "start": int(c.parse(st.replace(" ", "T").replace("+00", "+00:00")).timestamp()),
                                             "teams": [{k: t.get(k) for k in ("name", "alias", "abbreviation")}
                                                       for t in teams]}
                if len(r) < 100:
                    break
        d += timedelta(days=1)
    return list(out.values())


def keys_pm(g: dict, i: int) -> set[str]:
    """Names of outcome i: the outcome string, plus name, alias, abbreviation and 'alias name' of every team entry
    linked to it (the outcome equals one of them, or contains both the alias and the name)."""
    o = norm(g["outcomes"][i])
    ks = {o}
    for t in g["teams"]:
        nm, al, ab = norm(t.get("name")), norm(t.get("alias")), norm(t.get("abbreviation"))
        full = norm(f"{t.get('alias') or ''} {t.get('name') or ''}")
        if o and (o in {nm, al, full} or (nm and al and nm in o and al in o)):
            ks |= {nm, al, ab, full}
    return {k for k in ks if k}


def team_match(code: str, name: str, ks: set[str]) -> bool:
    n, a = norm(name), norm(code)
    return n in ks or a in ks


def classify(e: dict, g: dict) -> str | None:
    """'strong' when both Kalshi teams match different outcomes, 'weak' when exactly one Kalshi team matches exactly one
    outcome and the other matches none, else None. A Kalshi name also matches an outcome it begins, word by word."""
    k = [keys_pm(g, 0), keys_pm(g, 1)]
    outs = [norm(g["outcomes"][0]), norm(g["outcomes"][1])]
    hits = [[j for j in (0, 1) if team_match(code, name, k[j]) or
             (norm(name) and outs[j].startswith(norm(name) + " "))] for code, name in e["teams"]]
    if len(hits[0]) == 1 and len(hits[1]) == 1 and hits[0] != hits[1]:
        return "strong"
    if sorted(len(h) for h in hits) == [0, 1]:
        return "weak"
    return None


def main() -> None:
    pm = pm_games()
    by_sport = defaultdict(list)
    for g in pm:
        by_sport[g["sport"]].append(g)
    print("PM games in sample:", dict(Counter(g["sport"] for g in pm)))
    for series, sp in LEAGUES.items():
        ks = kalshi_events(series)
        matched, amb, miss, kinds = 0, 0, [], Counter()
        for e in ks:
            if len(e["teams"]) != 2:
                miss.append(("shape", e["title"]))
                continue
            cands = []
            for g in by_sport[sp]:
                if not (e["occ"] - 8 * 3600 <= g["start"] <= e["occ"]):
                    continue
                kind = classify(e, g)
                if kind:
                    cands.append((kind, g))
            if len(cands) == 1:
                matched += 1
                kinds[cands[0][0]] += 1
            elif len(cands) > 1:
                amb += 1
            else:
                miss.append((e["sub"], [n for _, n in e["teams"]]))
        print(f"\n{series} ({sp}): Kalshi events {len(ks)}, matched {matched} {dict(kinds)}, ambiguous {amb}, "
              f"unmatched {len(miss)}")
        for m in miss[:12]:
            print("   unmatched:", m)
        # PM names on the same days, to see naming differences
        if miss:
            print("   PM names (sample):", [(g["outcomes"], [t.get("abbreviation") for t in g["teams"]])
                                          for g in by_sport[sp][:6]])


if __name__ == "__main__":
    main()
