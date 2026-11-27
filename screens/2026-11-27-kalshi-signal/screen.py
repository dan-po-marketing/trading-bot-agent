"""Development screen S = 22, family G (one leg): Kalshi's bid as a signal for resting bids on Polymarket's heavy sports
favourites. Director, 2026-11-27. Never counts toward any bar. Design and gates: PROTOCOL.md in this folder (written
first; its sha256 is appended to protocol-hashes.jsonl here at the start of every phase).

Polymarket listing, midpoint, tape, fill and bank code are screen #32's (screens/2026-11-26-sports-maker/screen.py),
restricted to six leagues. Phases can run side by side; each waits for the ones it needs.

    --run screens 2026-11-27-kalshi-signal/screen.py klist   # Kalshi settled game markets, six series
    --run screens 2026-11-27-kalshi-signal/screen.py plist   # Polymarket game events by end day (gamma)
    --run screens 2026-11-27-kalshi-signal/screen.py match   # names and times only: matched games, counts
    --run screens 2026-11-27-kalshi-signal/screen.py hist    # Polymarket token-0 midpoints at decision times
    --run screens 2026-11-27-kalshi-signal/screen.py kcand   # Kalshi 1-minute bid/ask at decision times
    --run screens 2026-11-27-kalshi-signal/screen.py tapes   # Polymarket full tapes of matched games
    --run screens 2026-11-27-kalshi-signal/screen.py sim     # the replay, results.json
    --run screens 2026-11-27-kalshi-signal/screen.py count 600   # progress only (no prices, no outcomes)
"""
from __future__ import annotations

import bisect
import hashlib
import json
import math
import os
import re
import statistics
import sys
import time
import urllib.error
from collections import Counter, defaultdict
from concurrent.futures import ThreadPoolExecutor
from datetime import datetime, timedelta, timezone

from lab import common as c

K = "https://api.elections.kalshi.com/trade-api/v2"
GAMMA, CLOB = "https://gamma-api.polymarket.com", "https://clob.polymarket.com"
DATA = "https://data-api.polymarket.com/v2"
HERE = c.ROOT / "screens" / "2026-11-27-kalshi-signal"
CACHE = c.ROOT / "experiments" / "_screens" / "cache" / "2026-11-27-kalshi-signal"
# Data API v2 /v2/trades: 300 requests per 10 s published (docs.polymarket.com, rate limits); screens 29 and 32 ran
# 18/s (60% of it) without a failed tape.
c.set_rate("data-api.polymarket.com", 18.0)
c.RATE_PER_S["clob.polymarket.com"] = 40.0   # /prices-history: 1,000 req/10 s published -> 40% of it (lab default)
# gamma: the lab's 4/s. Kalshi: the lab's 15/s (basic tier 20 reads/s, common.py).

SERIES = {"KXNBAGAME": "nba", "KXNHLGAME": "nhl", "KXNFLGAME": "nfl", "KXNCAAFGAME": "cfb",
          "KXNCAAMBGAME": "cbb", "KXNCAAWBGAME": "cwbb"}
W0 = datetime(2026, 9, 29, tzinfo=timezone.utc)
W1 = datetime(2026, 11, 25, tzinfo=timezone.utc)
LIST0, LIST1 = datetime(2026, 9, 28, tzinfo=timezone.utc), datetime(2026, 12, 3, tzinfo=timezone.utc)
K_CLOSE0, K_CLOSE1 = datetime(2026, 9, 28, tzinfo=timezone.utc), datetime(2026, 11, 27, tzinfo=timezone.utc)
HALF_SPLIT = datetime(2026, 10, 28, tzinfo=timezone.utc)
NOV0, NOV1 = datetime(2026, 11, 3, tzinfo=timezone.utc), datetime(2026, 11, 25, tzinfo=timezone.utc)
H = 3600
FIRST, LAST = 26 * H, 2 * H
MATCH_BEFORE = 8 * H
PM_MAX_AGE, K_MAX_AGE = 3600, 7200
BAND = (0.85, 0.97)
GAP, GUARD, BELOW, K_SPREAD = 0.02, 0.15, 0.01, 0.05
STAKE, BANK = 20.0, 1000.0
BAR_T = 2.49                          # screen S = 22: max(2, sqrt(2 ln 22))
STRESS_BEYOND, STRESS_COST = 0.01, 0.005
TAKER_GAP = 0.02
MIN_POSITIONS = 150
MAX_PAGES = 300
MAX_TRIES = 3
EPS = 1e-9
DEADLINE_S = 17 * 60
STARTED = time.monotonic()


def out_of_time() -> bool:
    return time.monotonic() - STARTED > DEADLINE_S


def jl(x):
    if isinstance(x, str):
        try:
            return json.loads(x)
        except json.JSONDecodeError:
            return None
    return x


def pt(s) -> int | None:
    """Epoch seconds from gamma's or Kalshi's time strings."""
    if not s:
        return None
    s = str(s).strip().replace(" ", "T")
    if s.endswith("+00"):
        s += ":00"
    try:
        return int(c.parse(s).timestamp())
    except ValueError:
        return None


def read_jsonl(path) -> list[dict]:
    if not path.exists():
        return []
    out = []
    for line in path.read_text().splitlines():
        if line.strip():
            try:
                out.append(json.loads(line))
            except json.JSONDecodeError:
                pass
    return out


def write_atomic(path, text: str) -> None:
    tmp = path.with_suffix(path.suffix + f".tmp{os.getpid()}")
    tmp.write_text(text)
    tmp.replace(path)


def log_protocol(phase: str) -> str:
    sha = hashlib.sha256((HERE / "PROTOCOL.md").read_bytes()).hexdigest()
    c.append_jsonl(HERE / "protocol-hashes.jsonl", {"phase": phase, "at": c.iso(c.now()), "sha256": sha})
    return sha


def wait_for(*marks: str) -> bool:
    while not all((CACHE / m).exists() for m in marks):
        if out_of_time():
            return False
        time.sleep(20)
    return True


# ---------- phase: Kalshi markets ----------

def phase_klist() -> None:
    rows = []
    for s in SERIES:
        cursor, n = None, 0
        for _ in range(60):
            q = {"series_ticker": s, "status": "settled", "limit": 1000,
                 "min_close_ts": int(K_CLOSE0.timestamp()), "max_close_ts": int(K_CLOSE1.timestamp())}
            if cursor:
                q["cursor"] = cursor
            r = c.get(f"{K}/markets", **q)
            for m in r.get("markets", []):
                n += 1
                rows.append({"ticker": m["ticker"], "event": m["event_ticker"], "series": s,
                             "code": m["ticker"].rsplit("-", 1)[-1], "name": m.get("yes_sub_title"),
                             "open": pt(m.get("open_time")), "close": pt(m.get("close_time")),
                             "occ": pt(m.get("occurrence_datetime") or m.get("expected_expiration_time")),
                             "result": m.get("result")})
            cursor = r.get("cursor")
            if not cursor or not r.get("markets"):
                break
        print(f"{s}: {n} settled markets", flush=True)
    write_atomic(CACHE / "kalshi_markets.json", json.dumps(rows))
    write_atomic(CACHE / "klist.done", c.iso(c.now()))
    print(f"kalshi markets: {len(rows)}", flush=True)


# ---------- phase: Polymarket games ----------

def list_slice(closed: str, a: datetime, b: datetime):
    rows = []
    for page in range(21):
        try:
            r = c.get(f"{GAMMA}/events", tag_slug="sports", closed=closed, limit=100, offset=page * 100,
                      end_date_min=c.iso(a), end_date_max=c.iso(b))
        except urllib.error.HTTPError as e:
            if e.code == 422:
                return None
            raise
        rows += r
        if len(r) < 100:
            return rows
    return None


def compact_event(e: dict) -> dict | None:
    if not e.get("gameId"):
        return None
    sp = e.get("sport")
    sport = sp.get("sport") if isinstance(sp, dict) else (str(sp) if sp else None)
    if sport not in SERIES.values():
        return None
    ml = []
    for m in e.get("markets") or []:
        if m.get("sportsMarketType") != "moneyline":
            continue
        ml.append({"id": str(m.get("id")), "cid": m.get("conditionId"), "tokens": jl(m.get("clobTokenIds")) or [],
                   "outcomes": jl(m.get("outcomes")) or [], "prices": jl(m.get("outcomePrices")) or [],
                   "start": pt(m.get("gameStartTime")), "closed": pt(m.get("closedTime")),
                   "tick": m.get("orderPriceMinTickSize"), "fee": m.get("feeSchedule"),
                   "feesEnabled": m.get("feesEnabled")})
    teams = [{k: t.get(k) for k in ("name", "alias", "abbreviation")} for t in (e.get("teams") or [])]
    return {"id": str(e.get("id")), "gameId": str(e.get("gameId")), "sport": sport, "teams": teams, "ml": ml}


def list_day(d: datetime) -> str:
    try:
        f = CACHE / "list" / f"{d:%Y-%m-%d}.json"
        got = {}
        for closed in ("true", "false"):
            stack = [(d + timedelta(hours=h), d + timedelta(hours=h + 6) - timedelta(seconds=1)) for h in (0, 6, 12, 18)]
            while stack:
                x, y = stack.pop()
                rows = list_slice(closed, x, y)
                if rows is None:
                    if (y - x) < timedelta(minutes=2):
                        raise RuntimeError(f"cannot split {x}..{y}")
                    mid = x + (y - x) / 2
                    stack += [(x, mid), (mid + timedelta(seconds=1), y)]
                    continue
                for e in rows:
                    ce = compact_event(e)
                    if ce:
                        got[ce["id"]] = ce
        write_atomic(f, json.dumps(list(got.values())))
        return f"{d:%Y-%m-%d}: {len(got)} game events in six leagues"
    except Exception as ex:  # noqa: BLE001 -- the day stays unlisted; a rerun lists it
        return f"{d:%Y-%m-%d}: ERROR {ex!r:.120}"


def phase_plist() -> None:
    (CACHE / "list").mkdir(parents=True, exist_ok=True)
    days, d = [], LIST0
    while d < LIST1:
        if not (CACHE / "list" / f"{d:%Y-%m-%d}.json").exists():
            days.append(d)
        d += timedelta(days=1)
    print(f"days to list: {len(days)}", flush=True)
    with ThreadPoolExecutor(4) as ex:
        for i in range(0, len(days), 8):
            if out_of_time():
                print("deadline: rerun to continue listing")
                return
            for msg in ex.map(list_day, days[i:i + 8]):
                print(msg, flush=True)
    d, missing = LIST0, 0
    while d < LIST1:
        missing += not (CACHE / "list" / f"{d:%Y-%m-%d}.json").exists()
        d += timedelta(days=1)
    if missing:
        print(f"{missing} days failed: rerun to list them", flush=True)
        return
    write_atomic(CACHE / "plist.done", c.iso(c.now()))
    print("listing complete", flush=True)


def load_pm_games():
    """{gameId: game} with one two-outcome moneyline market, S in the window and resolved; skip reasons counted."""
    by_game = defaultdict(lambda: {"ml": {}, "sport": None, "teams": []})
    for f in sorted((CACHE / "list").glob("*.json")):
        try:
            evs = json.loads(f.read_text())
        except json.JSONDecodeError:
            continue
        for e in evs:
            g = by_game[e["gameId"]]
            g["sport"] = g["sport"] or e.get("sport")
            g["teams"] = g["teams"] or e.get("teams") or []
            for m in e["ml"]:
                g["ml"][m["id"]] = m
    games, skip = {}, Counter()
    for gid, g in by_game.items():
        ms = list(g["ml"].values())
        if len(ms) != 1 or len(ms[0]["outcomes"]) != 2 or ms[0]["outcomes"] == ["Yes", "No"] \
                or len(ms[0]["tokens"]) != 2 or not ms[0]["cid"]:
            skip["not one two-outcome moneyline"] += 1
            continue
        m = ms[0]
        s = m["start"]
        if s is None or not (W0.timestamp() <= s < W1.timestamp()):
            skip["start missing or outside the window"] += 1
            continue
        try:
            px = [float(v) for v in m["prices"]]
        except (TypeError, ValueError):
            px = []
        if len(px) != 2 or not all(v in (0.0, 0.5, 1.0) for v in px) or not m["closed"]:
            skip["unresolved"] += 1
            continue
        games[gid] = {"gid": gid, "sport": g["sport"], "start": s, "m": m, "teams": g["teams"]}
    return games, skip


# ---------- phase: matching (names and times only) ----------

def norm(s) -> str:
    s = str(s or "").lower().replace("&", " and ").replace("'", "").replace("’", "")
    s = re.sub(r"\bst\.?(?=\s|$)", "state", s)
    s = re.sub(r"[^a-z0-9 ]+", " ", s)
    return " ".join(s.split())


def outcome_names(g: dict, j: int) -> set[str]:
    o = norm(g["m"]["outcomes"][j])
    ks = {o}
    for t in g["teams"]:
        nm, al, ab = norm(t.get("name")), norm(t.get("alias")), norm(t.get("abbreviation"))
        full = norm(f"{t.get('alias') or ''} {t.get('name') or ''}")
        if o and (o in {nm, al, full} or (nm and al and nm in o and al in o)):
            ks |= {nm, al, ab, full}
    return {k for k in ks if k}


def team_score(code: str, name: str, g: dict, names) -> tuple[int | None, int]:
    n, a = norm(name), norm(code)
    sc = []
    for j in (0, 1):
        o = norm(g["m"]["outcomes"][j])
        if (n and n in names[j]) or (a and a in names[j]):
            sc.append(2)
        elif n and o.startswith(n + " "):
            sc.append(1)
        else:
            sc.append(0)
    if sc[0] == sc[1]:
        return None, sc[0]
    j = 0 if sc[0] > sc[1] else 1
    return j, sc[j]


def candidate(teams: list[dict], g: dict):
    names = [outcome_names(g, 0), outcome_names(g, 1)]
    (j0, s0), (j1, s1) = (team_score(t["code"], t["name"], g, names) for t in teams)
    if j0 is not None and j1 is not None and j0 != j1:
        return {teams[0]["ticker"]: j0, teams[1]["ticker"]: j1}, s0 + s1, "strong"
    if j0 is not None and j1 is None and s1 == 0:
        return {teams[0]["ticker"]: j0, teams[1]["ticker"]: 1 - j0}, s0, "weak"
    if j1 is not None and j0 is None and s0 == 0:
        return {teams[1]["ticker"]: j1, teams[0]["ticker"]: 1 - j1}, s1, "weak"
    return None


def phase_match() -> None:
    if not wait_for("klist.done", "plist.done"):
        print("deadline while waiting for the listings")
        return
    km = json.loads((CACHE / "kalshi_markets.json").read_text())
    games, skip = load_pm_games()
    events = defaultdict(list)
    for m in km:
        events[(m["series"], m["event"])].append(m)
    by_sport = defaultdict(list)
    for g in games.values():
        by_sport[g["sport"]].append(g)
    for v in by_sport.values():
        v.sort(key=lambda g: g["start"])
    starts = {sp: [g["start"] for g in v] for sp, v in by_sport.items()}
    counts = defaultdict(Counter)
    picks = {}
    for (series, ev), ms in events.items():
        sp = SERIES[series]
        if len(ms) != 2 or not all(m["occ"] for m in ms):
            counts[sp]["kalshi shape or time missing"] += 1
            continue
        occ = ms[0]["occ"]
        lst, st = by_sport.get(sp, []), starts.get(sp, [])
        i0, i1 = bisect.bisect_left(st, occ - MATCH_BEFORE), bisect.bisect_right(st, occ)
        cands = []
        for g in lst[i0:i1]:
            cd = candidate(ms, g)
            if cd:
                cands.append((cd[1], cd[2], g, cd[0]))
        if not cands:
            counts[sp]["unmatched"] += 1
            continue
        cands.sort(key=lambda x: -x[0])
        if len(cands) > 1 and cands[0][0] == cands[1][0]:
            counts[sp]["ambiguous"] += 1
            continue
        sc, kind, g, mp = cands[0]
        picks[ev] = {"event": ev, "series": series, "sport": sp, "gid": g["gid"], "kind": kind, "map": mp,
                     "markets": [{k: m[k] for k in ("ticker", "code", "name", "open")} for m in ms]}
    claimed = Counter(p["gid"] for p in picks.values())
    out = []
    for p in picks.values():
        if claimed[p["gid"]] > 1:
            counts[p["sport"]]["pm game claimed twice"] += 1
            continue
        counts[p["sport"]][f"matched {p['kind']}"] += 1
        out.append(p)
    write_atomic(CACHE / "matches.json", json.dumps(out))
    summary = {"pm_games_in_window": dict(Counter(g["sport"] for g in games.values())), "pm_skipped": dict(skip),
               "kalshi_events": dict(Counter(SERIES[s] for s, _ in events)),
               "by_league": {k: dict(v) for k, v in sorted(counts.items())}, "matched_total": len(out)}
    write_atomic(HERE / "matching.json", json.dumps(summary, indent=1))
    write_atomic(CACHE / "match.done", c.iso(c.now()))
    print(json.dumps(summary, indent=1), flush=True)
    import random
    rnd = random.Random(20261127)
    for p in rnd.sample(out, min(12, len(out))):
        g = games[p["gid"]]
        print("example:", p["sport"], p["kind"], [(m["name"], g["m"]["outcomes"][p["map"][m["ticker"]]])
                                                 for m in p["markets"]], flush=True)


def load_matches():
    games, _ = load_pm_games()
    out = []
    for p in json.loads((CACHE / "matches.json").read_text()):
        g = games.get(p["gid"])
        if g:
            out.append({**p, "g": g})
    return out


def decision_times(s: int) -> list[int]:
    first = -(-(s - FIRST) // H) * H
    return list(range(first, s - LAST + 1, H))


# ---------- phase: Polymarket midpoints ----------

def load_hist() -> tuple[dict, dict]:
    out, fails = {}, Counter()
    for r in read_jsonl(CACHE / "hist.jsonl"):
        if r.get("ok"):
            out[r["id"]] = (r["s"], r["mids"])
        else:
            fails[r["id"]] += 1
    return out, {k: v for k, v in fails.items() if k not in out}


def phase_hist() -> None:
    if not wait_for("match.done"):
        print("deadline while waiting for the matches")
        return
    f = CACHE / "hist.jsonl"

    def one(x):
        mid, tok, s = x
        try:
            h = c.get(f"{CLOB}/prices-history", market=tok, startTs=s - FIRST - H, endTs=s - LAST + 60,
                      fidelity=1).get("history", [])
            pts = sorted([int(q["t"]), float(q["p"])] for q in h)
            ts = [q[0] for q in pts]
            mids = []
            for t in decision_times(s):
                i = bisect.bisect_right(ts, t) - 1
                mids.append(pts[i][1] if i >= 0 and t - ts[i] <= PM_MAX_AGE else None)
            return {"id": mid, "ok": True, "s": s, "n": len(pts), "mids": mids}
        except Exception as ex:  # noqa: BLE001
            return {"id": mid, "ok": False, "err": repr(ex)[:120]}

    with ThreadPoolExecutor(32) as ex:
        hist, fails = load_hist()
        todo = [(p["g"]["m"]["id"], p["g"]["m"]["tokens"][0], p["g"]["start"]) for p in load_matches()
                if p["g"]["m"]["id"] not in hist and fails.get(p["g"]["m"]["id"], 0) < MAX_TRIES]
        print(f"histories to fetch: {len(todo)}", flush=True)
        for i in range(0, len(todo), 800):
            if out_of_time():
                print("deadline: rerun to continue")
                return
            rows = list(ex.map(one, todo[i:i + 800]))
            c.append_jsonl(f, rows)
            print(f"hist {i + len(rows)}/{len(todo)}, errors {sum(not r['ok'] for r in rows)}, "
                  f"{time.monotonic() - STARTED:.0f}s", flush=True)
    hist, fails = load_hist()
    if not [p for p in load_matches() if p["g"]["m"]["id"] not in hist and fails.get(p["g"]["m"]["id"], 0) < MAX_TRIES]:
        write_atomic(CACHE / "hist.done", c.iso(c.now()))
        print(f"histories complete: ok {len(hist)}, failed {len(fails)}", flush=True)


# ---------- phase: Kalshi quotes ----------

def load_kq() -> tuple[dict, dict]:
    out, fails = {}, Counter()
    for r in read_jsonl(CACHE / "kq.jsonl"):
        if r.get("ok"):
            out[r["ticker"]] = (r["s"], r["q"])
        else:
            fails[r["ticker"]] += 1
    return out, {k: v for k, v in fails.items() if k not in out}


def phase_kcand() -> None:
    if not wait_for("match.done"):
        print("deadline while waiting for the matches")
        return
    f = CACHE / "kq.jsonl"

    def one(x):
        series, tk, s, opened = x
        a, b = max(opened or 0, s - FIRST - H), s - LAST
        try:
            if b <= a:
                return {"ticker": tk, "ok": True, "s": s, "q": [None] * len(decision_times(s)), "n": 0}
            cs = c.get(f"{K}/series/{series}/markets/{tk}/candlesticks", start_ts=a, end_ts=b,
                       period_interval=1).get("candlesticks", [])
            pts = []
            for x_ in cs:
                yb, ya = (x_.get("yes_bid") or {}).get("close_dollars"), (x_.get("yes_ask") or {}).get("close_dollars")
                if yb is None or ya is None:
                    continue
                pts.append((int(x_["end_period_ts"]), float(yb), float(ya)))
            pts.sort()
            ts = [p[0] for p in pts]
            q = []
            for t in decision_times(s):
                i = bisect.bisect_right(ts, t) - 1
                q.append([pts[i][1], pts[i][2], t - ts[i]] if i >= 0 else None)
            return {"ticker": tk, "ok": True, "s": s, "q": q, "n": len(pts)}
        except Exception as ex:  # noqa: BLE001
            return {"ticker": tk, "ok": False, "err": repr(ex)[:120]}

    with ThreadPoolExecutor(12) as ex:
        kq, fails = load_kq()
        todo = [(p["series"], m["ticker"], p["g"]["start"], m["open"]) for p in load_matches() for m in p["markets"]
                if m["ticker"] not in kq and fails.get(m["ticker"], 0) < MAX_TRIES]
        print(f"kalshi quote sets to fetch: {len(todo)}", flush=True)
        for i in range(0, len(todo), 600):
            if out_of_time():
                print("deadline: rerun to continue")
                return
            rows = list(ex.map(one, todo[i:i + 600]))
            c.append_jsonl(f, rows)
            print(f"kq {i + len(rows)}/{len(todo)}, errors {sum(not r['ok'] for r in rows)}, "
                  f"{time.monotonic() - STARTED:.0f}s", flush=True)
    kq, fails = load_kq()
    if not [1 for p in load_matches() for m in p["markets"] if m["ticker"] not in kq and fails.get(m["ticker"], 0) < MAX_TRIES]:
        write_atomic(CACHE / "kcand.done", c.iso(c.now()))
        print(f"kalshi quotes complete: ok {len(kq)}, failed {len(fails)}", flush=True)


# ---------- phase: Polymarket full tapes ----------

def phase_tapes() -> None:
    if not wait_for("match.done"):
        print("deadline while waiting for the matches")
        return
    (CACHE / "tapes").mkdir(parents=True, exist_ok=True)
    errf = CACHE / "tape-errors.jsonl"

    def one(x):
        m, s = x
        lo, hi = s - FIRST - H, s - LAST + H
        rows, cur, complete, pages = [], None, False, 0
        try:
            for _ in range(MAX_PAGES):
                q = {"condition": m["cid"], "taker_only": "false", "limit": 1000}
                if cur:
                    q["cursor"] = cur
                j = c.get(f"{DATA}/trades", **q)
                pages += 1
                data = j.get("data") or []
                for r in data:
                    ts = int(r["timestamp"])
                    if lo <= ts <= hi:
                        tok = 0 if r.get("token_id") == m["tokens"][0] else 1 if r.get("token_id") == m["tokens"][1] \
                            else -1
                        rows.append([tok, "B" if r.get("side") == "BUY" else "S", float(r["price"]),
                                     float(r["size"]), ts])
                cur = (j.get("pagination") or {}).get("next_cursor")
                if not cur or not data or min(int(r["timestamp"]) for r in data) < s - FIRST - H:
                    complete = True
                    break
            write_atomic(CACHE / "tapes" / f"{m['id']}.json",
                         json.dumps({"complete": complete, "pages": pages, "rows": rows}))
            return True
        except Exception as ex:  # noqa: BLE001
            c.append_jsonl(errf, {"id": m["id"], "err": repr(ex)[:120]})
            return False

    with ThreadPoolExecutor(16) as ex:
        errs = Counter(r["id"] for r in read_jsonl(errf))
        have = {p.stem for p in (CACHE / "tapes").glob("*.json")}
        todo = [(p["g"]["m"], p["g"]["start"]) for p in load_matches()
                if p["g"]["m"]["id"] not in have and errs.get(p["g"]["m"]["id"], 0) < MAX_TRIES]
        print(f"tapes to fetch: {len(todo)}", flush=True)
        done = bad = 0
        for i in range(0, len(todo), 400):
            if out_of_time():
                print("deadline: rerun to continue")
                return
            for r in ex.map(one, todo[i:i + 400]):
                done += r
                bad += not r
            print(f"tapes {done} done, {bad} errors, {time.monotonic() - STARTED:.0f}s", flush=True)
    errs = Counter(r["id"] for r in read_jsonl(errf))
    have = {p.stem for p in (CACHE / "tapes").glob("*.json")}
    if not [1 for p in load_matches() if p["g"]["m"]["id"] not in have and errs.get(p["g"]["m"]["id"], 0) < MAX_TRIES]:
        write_atomic(CACHE / "tapes.done", c.iso(c.now()))
        print(f"tapes complete: {len(have)} cached", flush=True)


# ---------- phase: the replay ----------

def tick_of(m: dict) -> float:
    try:
        t = float(m.get("tick") or 0.01)
    except (TypeError, ValueError):
        t = 0.01
    return t if 0 < t <= 0.01 + EPS else 0.01


def rate_of(m: dict) -> float:
    s = m.get("fee") if isinstance(m.get("fee"), dict) else jl(m.get("fee")) or {}
    if m.get("feesEnabled") is False:
        return 0.0
    return float(s.get("rate") or 0.0) if isinstance(s, dict) else 0.0


def beyond(tok: int, sd: str, px: float, side: int, b: float, stress: bool) -> bool:
    """Screen #32's rule: a row showing a seller below our bid b on `side` (a BUY of the side below b, or a SELL of the
    other token above 1 - b). Stress: at least STRESS_BEYOND beyond."""
    d = STRESS_BEYOND if stress else 0.0
    if tok == side and sd == "B":
        return px <= b - d + EPS if stress else px < b - EPS
    if tok == 1 - side and tok >= 0 and sd == "S":
        return px >= (1 - b) + d - EPS if stress else px > (1 - b) + EPS
    return False


def filled_qty(tape, t: int, side: int, b: float, stress: bool) -> float:
    times, rows = tape
    q = 0.0
    for i in range(bisect.bisect_right(times, t), len(rows)):
        tok, sd, px, size, ts = rows[i]
        if ts > t + H:
            break
        if beyond(tok, sd, px, side, b, stress):
            q += size
    return q


def floor_tick(x: float, tick: float) -> float:
    return round(math.floor(round(x / tick, 6)) * tick, 6)


def states(p, hist, kq):
    """Per decision time k: None or (side j, kb, ka, km, pm, signal) for the team whose Kalshi mid is in band."""
    g = p["g"]
    s = g["start"]
    hm = hist.get(g["m"]["id"])
    mids = hm[1] if hm and hm[0] == s else None
    out = []
    for k, t in enumerate(decision_times(s)):
        st = None
        for m in p["markets"]:
            q = kq.get(m["ticker"])
            if not q or q[0] != s or q[1][k] is None:
                continue
            kb, ka, age = q[1][k]
            if age > K_MAX_AGE or (m["open"] and m["open"] > t) or not (0 < kb < ka < 1) or ka - kb > K_SPREAD + EPS:
                continue
            km = (kb + ka) / 2
            if not (BAND[0] - EPS <= km <= BAND[1] + EPS):
                continue
            j = p["map"][m["ticker"]]
            m0 = mids[k] if mids is not None else None
            if m0 is None:
                continue
            pm = m0 if j == 0 else 1 - m0
            if abs(km - pm) > GUARD + EPS:
                continue
            st = (j, kb, ka, km, pm, kb - pm >= GAP - EPS)
        out.append(st)
    return out


def replay(p, sts, tapes, stress: bool, signal_only: bool):
    g = p["g"]
    m = g["m"]
    tape = tapes.get(m["id"])
    orders = 0
    for k, t in enumerate(decision_times(g["start"])):
        st = sts[k]
        if st is None or (signal_only and not st[5]):
            continue
        j, kb, ka, km, pm, sig = st
        L = floor_tick(kb - BELOW, tick_of(m))
        if L <= 0 or tape is None:
            continue
        orders += 1
        q = filled_qty(tape, t, j, L, stress)
        if q > 0:
            sh = min(STAKE / L, q)
            fee = rate_of(m) * L * (1 - L)
            price = L + (STRESS_COST if stress else 0.0) + fee
            pay = float(m["prices"][j])
            return {"gid": g["gid"], "sport": g["sport"], "kind": p["kind"], "start": g["start"], "t": t, "side": j,
                    "L": L, "price": price, "shares": sh, "pay": pay, "ret": pay / price - 1, "kb": kb, "km": km,
                    "pm": pm, "gap": kb - pm, "closed": m["closed"],
                    "date": datetime.fromtimestamp(g["start"], timezone.utc).strftime("%Y-%m-%d")}, orders
    return None, orders


def apply_bank(pos: list[dict]) -> tuple[list[dict], dict]:
    out, open_, cut, skipped, peak = [], [], 0, 0, 0.0
    for x in sorted(pos, key=lambda x: (x["t"], x["gid"])):
        open_ = [(cl, v) for cl, v in open_ if cl > x["t"]]
        free = BANK - sum(v for _, v in open_)
        cost = x["shares"] * x["price"]
        if free <= 0.01:
            skipped += 1
            continue
        k = min(1.0, free / cost)
        cut += k < 1.0
        y = {**x, "k": k, "cost": cost * k, "pnl": (x["shares"] * x["pay"] - cost) * k}
        out.append(y)
        open_.append((x["closed"], cost * k))
        peak = max(peak, sum(v for _, v in open_))
    return out, {"cut_by_bank": cut, "skipped_bank_full": skipped, "peak_open_usd": round(peak, 2)}


def block(pos: list[dict], ndays: float) -> dict:
    if len(pos) < 2:
        return {"n": len(pos)}
    r = [x["ret"] for x in pos]
    m, t_date = c.clustered_t(r, [x["date"] for x in pos])
    _, t_game = c.mean_t(r)
    by_date = defaultdict(float)
    for x in pos:
        by_date[x["date"]] += x["pnl"]
    pnl = sum(by_date.values())
    best = max(by_date, key=by_date.get)
    return {"n": len(pos), "dates": len(by_date), "win": round(sum(x["pay"] for x in pos) / len(pos), 4),
            "mean_price": round(sum(x["price"] for x in pos) / len(pos), 4),
            "mean_pm_mid": round(sum(x["pm"] for x in pos) / len(pos), 4),
            "mean_kalshi_mid": round(sum(x["km"] for x in pos) / len(pos), 4),
            "net_per_usd": round(m, 5), "sd_per_usd": round(statistics.pstdev(r), 4),
            "t_date": round(t_date, 2) if t_date else None, "t_game": round(t_game, 2) if t_game else None,
            "staked_usd": round(sum(x["cost"] for x in pos), 1), "pnl_usd": round(pnl, 2),
            "monthly_pct_on_1000": round(pnl / BANK / ndays * 30 * 100, 2),
            "monthly_pct_wo_best_date": round((pnl - by_date[best]) / BANK / ndays * 30 * 100, 2),
            "best_date": best, "best_date_pnl": round(by_date[best], 2)}


def mean_t_date(vals: list[tuple[float, str]]) -> dict:
    if len(vals) < 2:
        return {"n": len(vals)}
    m, t = c.clustered_t([v for v, _ in vals], [d for _, d in vals])
    return {"n": len(vals), "mean_per_usd": round(m, 5), "t_date": round(t, 2) if t else None}


def phase_sim() -> None:
    matches = load_matches()
    hist, hfails = load_hist()
    kq, kfails = load_kq()
    tapes, incomplete, pages = {}, 0, Counter()
    for p in matches:
        f = CACHE / "tapes" / f"{p['g']['m']['id']}.json"
        if not f.exists():
            incomplete += 1
            continue
        tp = json.loads(f.read_text())
        if not tp.get("complete"):
            incomplete += 1
            continue
        pages[min(tp.get("pages", 0), 20)] += 1
        rows = sorted(tp["rows"], key=lambda r: r[4])
        tapes[p["g"]["m"]["id"]] = ([r[4] for r in rows], rows)
    miss_hist = sum(1 for p in matches if p["g"]["m"]["id"] not in hist)
    miss_kq = sum(1 for p in matches if any(m["ticker"] not in kq for m in p["markets"]))
    missing_any = sum(1 for p in matches if p["g"]["m"]["id"] not in hist or p["g"]["m"]["id"] not in tapes
                      or any(m["ticker"] not in kq for m in p["markets"]))
    print(f"matched {len(matches)}; missing hist {miss_hist}, kalshi {miss_kq}, tapes {incomplete}; any {missing_any}",
          flush=True)
    ndays = (W1 - W0).days
    sts = {p["gid"]: states(p, hist, kq) for p in matches}
    res, orders = {}, {}
    for name, sig_only in (("signal", True), ("control", False)):
        for stress in (False, True):
            raw, o = [], 0
            for p in matches:
                x, n = replay(p, sts[p["gid"]], tapes, stress, sig_only)
                o += n
                if x:
                    raw.append(x)
            pos, bk = apply_bank(raw)
            key = f"{name}_{'stress' if stress else 'primary'}"
            res[key] = (pos, bk, len(raw))
            orders[key] = o
    a, bk, nraw = res["signal_primary"]
    s_, bks, _ = res["signal_stress"]
    ca, cbk, _ = res["control_primary"]
    A, S_, C = block(a, ndays), block(s_, ndays), block(ca, ndays)
    # information: first signal of each game, and band games that never signalled
    first_sig, never = [], []
    for p in matches:
        st = sts[p["gid"]]
        g = p["g"]
        date = datetime.fromtimestamp(g["start"], timezone.utc).strftime("%Y-%m-%d")
        fs = next((x for x in st if x and x[5]), None)
        fb = next((x for x in st if x), None)
        if fs:
            j, kb, ka, km, pm, _ = fs
            pay = float(g["m"]["prices"][j])
            ptk = min(pm + TAKER_GAP, 0.999)
            fee = rate_of(g["m"]) * ptk * (1 - ptk)
            first_sig.append({"date": date, "pm": pay / pm - 1, "km": pay / km - 1, "kb": pay / kb - 1,
                              "taker": (pay - ptk - fee) / (ptk + fee), "gap": kb - pm})
        elif fb:
            j, kb, ka, km, pm, _ = fb
            pay = float(g["m"]["prices"][j])
            never.append((pay / pm - 1, date))
    info = {"signal_games": len(first_sig), "band_games_never_signalled": len(never),
            "first_signal_at_pm_mid": mean_t_date([(x["pm"], x["date"]) for x in first_sig]),
            "first_signal_at_kalshi_mid": mean_t_date([(x["km"], x["date"]) for x in first_sig]),
            "first_signal_at_kalshi_bid": mean_t_date([(x["kb"], x["date"]) for x in first_sig]),
            "first_signal_taker_pm_mid_plus_2c": mean_t_date([(x["taker"], x["date"]) for x in first_sig]),
            "never_signalled_at_pm_mid": mean_t_date(never),
            "first_signal_mean_gap": round(sum(x["gap"] for x in first_sig) / len(first_sig), 4) if first_sig else None,
            "orders": orders, "fill_rate_signal": round(nraw / orders["signal_primary"], 3)
            if orders["signal_primary"] else None}
    # forward power from November, when all six leagues played
    nov = [x for x in a if NOV0.timestamp() <= x["start"] < NOV1.timestamp()]
    r_day = len(nov) / ((NOV1 - NOV0).days)
    power = None
    if A.get("n", 0) >= 2 and A["sd_per_usd"] > 0:
        z = A["net_per_usd"] * math.sqrt(42 * r_day) / A["sd_per_usd"] - 2.0
        power = round(0.5 * (1 + math.erf(z / math.sqrt(2))), 3)
    cuts = {f"league_{k}": [x for x in a if x["sport"] == k] for k in SERIES.values()}
    cuts.update({
        "gap_2-3c": [x for x in a if x["gap"] < 0.03 - EPS], "gap_3-5c": [x for x in a if 0.03 - EPS <= x["gap"] < 0.05 - EPS],
        "gap_5c+": [x for x in a if x["gap"] >= 0.05 - EPS],
        "hours_2-8": [x for x in a if x["start"] - x["t"] <= 8 * H],
        "hours_8-20": [x for x in a if 8 * H < x["start"] - x["t"] <= 20 * H],
        "hours_20-26": [x for x in a if x["start"] - x["t"] > 20 * H],
        "first_half": [x for x in a if x["start"] < HALF_SPLIT.timestamp()],
        "second_half": [x for x in a if x["start"] >= HALF_SPLIT.timestamp()],
        "match_strong": [x for x in a if x["kind"] == "strong"], "match_weak": [x for x in a if x["kind"] == "weak"],
    })
    out = {"_design": {"window": [c.iso(W0), c.iso(W1)], "band_kalshi_mid": BAND, "gap": GAP, "guard": GUARD,
                       "bid": "kalshi bid - 0.01, down to the tick", "stake": STAKE, "bank": BANK,
                       "decisions": "S-26h..S-2h hourly, each order rests 1 h", "matched_games": len(matches),
                       "missing_pm_history": miss_hist, "missing_kalshi_quotes": miss_kq,
                       "missing_or_incomplete_tapes": incomplete, "missing_any": missing_any,
                       "hist_fetch_failures": len(hfails), "kalshi_fetch_failures": len(kfails),
                       "tape_pages_hist": dict(sorted(pages.items())), "positions_before_bank": nraw,
                       "bank_primary": bk, "bank_stress": bks, "bank_control": cbk},
           "_protocol_hashes": read_jsonl(HERE / "protocol-hashes.jsonl"),
           "signal_primary": A, "signal_stress": S_, "control_primary": C, "info": info,
           "power_42d": {"november_positions_per_day": round(r_day, 2), "power_t2": power},
           "cuts": {k: block(v, ndays) for k, v in cuts.items()}}
    void = A.get("n", 0) < MIN_POSITIONS or (matches and missing_any / len(matches) > 0.10)
    t_min = min(A["t_date"], A["t_game"]) if A.get("t_date") is not None and A.get("t_game") is not None else None
    g1 = bool(A.get("n", 0) >= 2 and A["net_per_usd"] > 0 and t_min is not None and t_min >= BAR_T)
    g2 = bool(S_.get("n", 0) >= 2 and S_["net_per_usd"] > 0)
    g3 = bool(A.get("n", 0) >= 2 and A["monthly_pct_on_1000"] >= 5.0)
    g4 = bool(A.get("n", 0) >= 2 and A["monthly_pct_wo_best_date"] >= 2.5)
    g5 = bool(A.get("n", 0) >= 2 and C.get("n", 0) >= 2 and A["net_per_usd"] > C["net_per_usd"])
    out["_gate"] = {"bar_t": BAR_T, "t_min": t_min, "1_luck": g1, "2_stress": g2, "3_money": g3, "4_not_one_bet": g4,
                    "5_beats_control": g5,
                    "verdict": "VOID" if void else ("PASS-SCREEN" if g1 and g2 and g3 and g4 and g5 else "FAIL"),
                    "registration_power_ok": bool(power is not None and power >= 0.8)}
    (HERE / "results.json").write_text(json.dumps(out, indent=1))
    c.write_json(CACHE / "positions.json", a)
    print("gate:", json.dumps(out["_gate"]))
    print("design:", json.dumps(out["_design"]))
    for k in ("signal_primary", "signal_stress", "control_primary", "info", "power_42d"):
        print(k, json.dumps(out[k]))
    for k, v in out["cuts"].items():
        print(f"  {k:16s}", json.dumps({kk: v.get(kk) for kk in ("n", "win", "mean_price", "net_per_usd", "t_date",
                                                              "pnl_usd")}))


def phase_count() -> None:
    """Progress only (no prices, no outcomes). Arg: seconds to keep printing."""
    end = time.monotonic() + float(sys.argv[2] if len(sys.argv) > 2 else 0)
    while True:
        lst = len(list((CACHE / "list").glob("*.json"))) if (CACHE / "list").exists() else 0
        nh = sum(1 for _ in open(CACHE / "hist.jsonl")) if (CACHE / "hist.jsonl").exists() else 0
        nk = sum(1 for _ in open(CACHE / "kq.jsonl")) if (CACHE / "kq.jsonl").exists() else 0
        nt = len(list((CACHE / "tapes").glob("*.json"))) if (CACHE / "tapes").exists() else 0
        done = [p for p in ("klist.done", "plist.done", "match.done", "hist.done", "kcand.done", "tapes.done")
                if (CACHE / p).exists()]
        print(time.strftime("%H:%M:%S"), f"list days {lst}, hist rows {nh}, kalshi rows {nk}, tapes {nt}, "
              f"done {done}", flush=True)
        if time.monotonic() >= end or len(done) == 6:
            return
        time.sleep(min(60, max(1, end - time.monotonic())))


if __name__ == "__main__":
    CACHE.mkdir(parents=True, exist_ok=True)
    if sys.argv[1] != "count":
        print("PROTOCOL.md sha256", log_protocol(sys.argv[1]))
    {"klist": phase_klist, "plist": phase_plist, "match": phase_match, "hist": phase_hist, "kcand": phase_kcand,
     "tapes": phase_tapes, "sim": phase_sim, "count": phase_count}[sys.argv[1]]()
