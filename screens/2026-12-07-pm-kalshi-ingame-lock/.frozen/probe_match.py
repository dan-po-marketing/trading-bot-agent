"""Coverage probe (before any freeze): which games of the lab's Polymarket game record (lab/gamedata/) have a Kalshi
game event, matched by league, date and team codes. Reads only listing fields and game-state flags: Kalshi tickers,
team labels and close times; the record's game ids, slugs, outcome names, start times and live/ended flags. It never
reads a price, a size, a book level, a trade, a score or a result, and it stores none.

    .venv/bin/python -I lab/tick.py --run screens 2026-12-07-pm-kalshi-ingame-lock/probe_match.py
"""
from __future__ import annotations

import gzip
import json
import re
import time
import urllib.error
from collections import Counter, defaultdict
from datetime import datetime, timezone

from lab import common as c

HERE = c.ROOT / "screens" / "2026-12-07-pm-kalshi-ingame-lock"
WORK = HERE / "work"
K = "https://api.elections.kalshi.com/trade-api/v2"
KHOST = "api.elections.kalshi.com"
SERIES = {"nba": "KXNBAGAME", "nhl": "KXNHLGAME", "nfl": "KXNFLGAME", "cfb": "KXNCAAFGAME", "cbb": "KXNCAAMBGAME"}
MON = {m: i + 1 for i, m in enumerate("JAN FEB MAR APR MAY JUN JUL AUG SEP OCT NOV DEC".split())}
LO = int(datetime(2026, 12, 4, 20, 0, tzinfo=timezone.utc).timestamp())
HI = int(datetime(2026, 12, 7, 12, 0, tzinfo=timezone.utc).timestamp())
KEEP = ("ticker", "event_ticker", "yes_sub_title", "close_time", "status", "expected_expiration_time")


def get_retry(url, tries=5, **q):
    for k in range(tries):
        try:
            return c.get(url, **q)
        except urllib.error.HTTPError as e:
            if e.code in (400, 404) or k == tries - 1:
                raise
        except Exception:  # noqa: BLE001
            if k == tries - 1:
                raise
        time.sleep(4 * (k + 1))


def ts(s) -> int:
    return int(c.parse(s).timestamp())


def listing() -> list[dict]:
    rows = []
    for lg, s in SERIES.items():
        cur = None
        for _ in range(100):
            q = {"series_ticker": s, "limit": 1000, "min_close_ts": LO, "max_close_ts": HI}
            if cur:
                q["cursor"] = cur
            r = get_retry(f"{K}/markets", **q)
            rows += [{"league": lg, **{k: m.get(k) for k in KEEP}} for m in r.get("markets", [])]
            cur = r.get("cursor")
            if not cur or not r.get("markets"):
                break
    return rows


def ev_parts(event_ticker: str):
    m = re.match(r"^[A-Z]+-(\d\d)([A-Z]{3})(\d\d)([A-Z0-9]+)$", event_ticker or "")
    if not m or m.group(2) not in MON:
        return None, None
    return f"20{m.group(1)}-{MON[m.group(2)]:02d}-{m.group(3)}", m.group(4)


def slug_parts(slug: str):
    m = re.match(r"^([a-z]+)-(.+)-(\d{4}-\d{2}-\d{2})$", slug or "")
    if not m:
        return None, None, None
    return m.group(1), m.group(2), m.group(3)


def main() -> int:
    c.set_rate(KHOST, 4.0)   # Kalshi basic tier 20 reads/s published; listing drew 429s above ~4/s (LEARNINGS 11-30)
    games = c.read_json(c.LAB / "gamedata" / "games.json", {})
    live_ids, first_live = set(), {}
    for p in sorted((c.LAB / "gamedata").glob("2026-12-*.jsonl.gz")):
        with gzip.open(p, "rt") as f:
            for line in f:
                if not line.strip():
                    continue
                s = json.loads(line)
                for row in s.get("rows", []):
                    gid, live, ended = str(row[0]), row[4], row[5]
                    if live is True and ended is False:
                        live_ids.add(gid)
                        first_live.setdefault(gid, int(s["ts"]))
    rows = listing()
    WORK.mkdir(parents=True, exist_ok=True)
    (WORK / "probe_listing.json.gz").write_bytes(gzip.compress(json.dumps(rows).encode()))
    ev = defaultdict(dict)
    for m in rows:
        tk = m["ticker"] or ""
        code = tk.rsplit("-", 1)[-1] if "-" in tk else None
        ev[(m["league"], m["event_ticker"])][code] = m
    by_key = defaultdict(list)
    for (lg, et), mk in ev.items():
        d, _ = ev_parts(et)
        by_key[(lg, d, frozenset(mk))].append(et)
    cnt = Counter()
    unmatched = []
    used_ev = set()
    for gid, g in games.items():
        lg = g.get("league")
        if lg not in SERIES:
            cnt["other_league"] += 1
            continue
        cnt[f"games_{lg}"] += 1
        if str(gid) not in live_ids:
            cnt[f"no_live_row_{lg}"] += 1
            continue
        cnt[f"live_{lg}"] += 1
        sl, mid, d = slug_parts(g.get("slug"))
        codes = mid.upper().split("-") if mid else []
        hit = None
        if len(codes) == 2:
            for dd in (d,):
                hit = by_key.get((lg, dd, frozenset(codes)))
                if hit:
                    break
        if hit and len(hit) == 1:
            cnt[f"matched_{lg}"] += 1
            used_ev.add(hit[0])
        elif hit:
            cnt[f"ambiguous_{lg}"] += 1
        else:
            cnt[f"unmatched_{lg}"] += 1
            if len(unmatched) < 25:
                unmatched.append({"slug": g.get("slug"), "outcomes": g.get("outcomes")})
    left = Counter(lg for (lg, et) in ev if et not in used_ev)
    ex_left = [et for (lg, et) in list(ev)[:400] if et not in used_ev][:25]
    out = {"kalshi_markets": len(rows), "kalshi_events": len(ev),
           "kalshi_events_by_league": dict(Counter(lg for (lg, _) in ev)),
           "kalshi_markets_per_event": dict(Counter(len(v) for v in ev.values())),
           "counts": dict(sorted(cnt.items())), "kalshi_events_unmatched_by_league": dict(left),
           "unmatched_record_examples": unmatched, "unmatched_kalshi_examples": ex_left,
           "record_first_live_utc": datetime.fromtimestamp(min(first_live.values()), timezone.utc).isoformat()
           if first_live else None}
    (WORK / "probe_match.json").write_text(json.dumps(out, indent=1))
    print(json.dumps(out, indent=1))
    return 0


if __name__ == "__main__":
    raise SystemExit(main())
