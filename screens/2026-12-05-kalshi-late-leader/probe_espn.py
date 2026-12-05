"""Coverage probe (counts only) for screen 32: can each Kalshi game be matched to an ESPN game whose plays carry wall
clocks, and do ESPN's wall clocks agree with Kalshi's close time?

    --run screens 2026-12-05-kalshi-late-leader/probe_espn.py

Reads ESPN scoreboards (team names, start times, completion flags) for a few dates per league, the Kalshi listing that
probe_kalshi.py saved (labels, codes, close times), and for a few matched games the play list's fields: how many plays
carry a wall clock, the period numbers and clock format, and the last play's wall clock against Kalshi's close time.
It never reads or prints a score, a winner, a price or a result. ESPN publishes no rate limit, so the lab's default cap
(0.4 requests a second) applies. Writes work/espn_probe.json."""
from __future__ import annotations

import difflib
import gzip
import json
import re
import statistics as st
import sys
import time
from collections import Counter, defaultdict

from lab import common as c

HERE = c.ROOT / "screens" / "2026-12-05-kalshi-late-leader"
WORK = HERE / "work"
BASE = "https://site.api.espn.com/apis/site/v2/sports"
PATH = {"KXNBAGAME": ("basketball/nba", {}), "KXNHLGAME": ("hockey/nhl", {}), "KXNFLGAME": ("football/nfl", {}),
        "KXNCAAFGAME": ("football/college-football", {"groups": "80"}),
        "KXNCAAMBGAME": ("basketball/mens-college-basketball", {"groups": "50"})}
MON = {m: i + 1 for i, m in enumerate("JAN FEB MAR APR MAY JUN JUL AUG SEP OCT NOV DEC".split())}
DATES = {"KXNBAGAME": ["20261103", "20261122"], "KXNHLGAME": ["20261103", "20261122"],
         "KXNFLGAME": ["20261116", "20261123"], "KXNCAAFGAME": ["20261115", "20261122"],
         "KXNCAAMBGAME": ["20261115", "20261122"]}
if len(sys.argv) > 1 and sys.argv[1] == "more":   # second pass: Saturdays for college football (FBS and FCS), a
    DATES = {"KXNCAAFGAME": ["20261114", "20261024"], "KXNCAAMBGAME": ["20261128"], "KXNFLGAME": ["20261122"]}
    PATH["KXNCAAFGAME"] = ("football/college-football", {"groups": "80,81"})
NSHAPE = 10 if len(sys.argv) > 1 and sys.argv[1] == "more" else 4


def norm(s: str) -> str:
    s = (s or "").lower().replace("&", " and ").replace("é", "e")
    s = re.sub(r"[.'()’-]", " ", s)
    s = re.sub(r"\bst\b", "state", s)
    s = re.sub(r"\bsaint\b", "state", s)
    return " ".join(s.split())


def get_retry(url, **q):
    for k in range(4):
        try:
            return c.get(url, **q)
        except Exception:  # noqa: BLE001
            if k == 3:
                raise
            time.sleep(5 * (k + 1))


def ev_date(event_ticker: str) -> str | None:
    m = re.match(r"^[A-Z]+-(\d\d)([A-Z]{3})(\d\d)", event_ticker)
    if not m:
        return None
    return f"20{m.group(1)}{MON[m.group(2)]:02d}{m.group(3)}"


def team_names(t: dict) -> list[str]:
    out = [t.get(k) for k in ("location", "displayName", "shortDisplayName", "name", "abbreviation")]
    if t.get("location") and t.get("name"):
        out.append(f"{t['location']} {t['name']}")
    return [norm(x) for x in out if x]


def sim(label: str, code: str, t: dict) -> float:
    lab = norm(label)
    best = 0.0
    for n in team_names(t):
        if not n:
            continue
        if lab == n:
            return 1.0
        r = difflib.SequenceMatcher(None, lab, n).ratio()
        if n.startswith(lab) or lab.startswith(n):
            r = max(r, 0.9)
        best = max(best, r)
    if code and (t.get("abbreviation") or "").upper() == code.upper():
        best = max(best, 0.95)
    return best


def match(event: list[dict], games: list[dict]):
    """Best ESPN game for a Kalshi event: (score, game, {market ticker: competitor index}) or None."""
    a, b = event
    ca, cb = a["ticker"].rsplit("-", 1)[-1], b["ticker"].rsplit("-", 1)[-1]
    scored = []
    for g in games:
        comp = (g.get("competitions") or [{}])[0].get("competitors") or []
        if len(comp) != 2:
            continue
        t0, t1 = comp[0].get("team") or {}, comp[1].get("team") or {}
        s01 = min(sim(a["yes_sub_title"], ca, t0), sim(b["yes_sub_title"], cb, t1))
        s10 = min(sim(a["yes_sub_title"], ca, t1), sim(b["yes_sub_title"], cb, t0))
        if s01 >= s10:
            scored.append((s01, g, {a["ticker"]: 0, b["ticker"]: 1}))
        else:
            scored.append((s10, g, {a["ticker"]: 1, b["ticker"]: 0}))
    scored.sort(key=lambda x: -x[0])
    if not scored:
        return None
    return scored[0], (scored[1][0] if len(scored) > 1 else 0.0)


def main() -> None:
    rows = json.loads(gzip.decompress((WORK / "listing.json.gz").read_bytes()))
    ev = defaultdict(list)
    for m in rows:
        ev[(m["series"], m["event_ticker"])].append(m)
    out: dict = {}
    # date-range support (counts only)
    for lim in (() if NSHAPE == 10 else (300, 100)):
        try:
            r = c.get(f"{BASE}/basketball/nba/scoreboard", dates="20261101-20261107", limit=lim)
            out[f"nba_range_20261101_07_events_limit{lim}"] = len(r.get("events") or [])
        except Exception as ex:  # noqa: BLE001
            out[f"nba_range_limit{lim}_error"] = str(ex)[:120]
    matched_all = []
    for s, (path, extra) in PATH.items():
        res = {"kalshi_events": 0, "espn_events": 0, "matched": 0, "score_hist": Counter(), "unmatched": []}
        for d in DATES.get(s, []):
            games = []
            for gq in (extra.get("groups", "").split(",") if extra.get("groups") else [None]):
                q = {"groups": gq} if gq else {}
                games += get_retry(f"{BASE}/{path}/scoreboard", dates=d, limit=300, **q).get("events") or []
            res["espn_events"] += len(games)
            kev = [(k, v) for k, v in ev.items() if k[0] == s and ev_date(k[1]) == d and len(v) == 2]
            res["kalshi_events"] += len(kev)
            for k, v in kev:
                mm = match(v, games)
                if not mm:
                    res["unmatched"].append([m["yes_sub_title"] for m in v])
                    continue
                (score, g, orient), second = mm
                res["score_hist"][round(score, 1)] += 1
                if score >= 0.8 and score - second >= 0.1:
                    res["matched"] += 1
                    matched_all.append((s, k[1], g.get("id"), g.get("date"), max(x["close_time"] for x in v)))
                elif len(res["unmatched"]) < 12:
                    comp = (g.get("competitions") or [{}])[0].get("competitors") or []
                    res["unmatched"].append([[m["yes_sub_title"] for m in v],
                                             [((x.get("team") or {}).get("displayName")) for x in comp],
                                             round(score, 2), round(second, 2)])
        res["score_hist"] = dict(sorted(res["score_hist"].items()))
        out[s] = res
    # play shape for a few matched games per league: wall clocks, periods, clock format, timing vs Kalshi's close
    shape = defaultdict(list)
    per = Counter()
    for s, et, gid, gdate, close in matched_all:
        if per[s] >= NSHAPE:
            continue
        per[s] += 1
        path = PATH[s][0]
        sm = get_retry(f"{BASE}/{path}/summary", event=gid)
        plays = sm.get("plays") or []
        if not plays and isinstance(sm.get("drives"), dict):
            plays = [p for d in (sm["drives"].get("previous") or []) for p in (d.get("plays") or [])]
        wc = [p for p in plays if p.get("wallclock")]
        pers = Counter((p.get("period") or {}).get("number") for p in plays)
        last_wc = max((int(c.parse(p["wallclock"]).timestamp()) for p in wc), default=None)
        clk = [((p.get("clock") or {}).get("value"), (p.get("clock") or {}).get("displayValue")) for p in plays[-3:]]
        mono = sum(1 for x, y in zip(wc, wc[1:]) if c.parse(y["wallclock"]) < c.parse(x["wallclock"]))
        shape[s].append({"event": et, "wallclock_available": sm.get("wallclockAvailable"), "plays": len(plays),
                         "with_wallclock": len(wc), "periods": dict(sorted((k or 0, v) for k, v in pers.items())),
                         "wallclock_backsteps": mono,
                         "close_minus_last_wallclock_s": (int(c.parse(close).timestamp()) - last_wc) if last_wc else None,
                         "start_to_last_wallclock_min": round((last_wc - int(c.parse(gdate).timestamp())) / 60) if last_wc else None,
                         "last_clock_fields": clk})
    out["shape"] = shape
    (WORK / ("espn_probe_more.json" if NSHAPE == 10 else "espn_probe.json")).write_text(
        json.dumps(out, indent=1, default=str))
    print(json.dumps(out, indent=1, default=str))


if __name__ == "__main__":
    main()
