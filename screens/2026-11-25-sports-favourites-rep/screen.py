"""Development screen S = 14, family E: replication of #28 (Polymarket sports favourites at a real 90-98c ask before
the game) on games starting 2026-08-01..11-08. Director, 2026-11-25. Never counts toward any bar. Design and gate:
PROTOCOL.md in this folder (written first; its sha256 is logged at the start of every phase).

The rule, costs, bank and gate are screen #28's (screens/2026-11-24-sports-favourites/screen.py), unchanged except:
the window, the listing reach (end dates to 11-19), the drop of games other screens used, the bar (2.30), and a
compact cache (each history stored as the rule reads it). The download phases can run at the same time; each waits
for the one before it and stops when that one is done.

    --run screens 2026-11-25-sports-favourites-rep/screen.py list    # game events by end day (gamma)
    --run screens 2026-11-25-sports-favourites-rep/screen.py hist    # YES-token midpoints at the decision times (CLOB)
    --run screens 2026-11-25-sports-favourites-rep/screen.py tapes   # Data API v2 taker tapes of candidate markets
    --run screens 2026-11-25-sports-favourites-rep/screen.py sim     # the replay, results.json
"""
from __future__ import annotations

import bisect
import hashlib
import json
import os
import sys
import time
import urllib.error
from collections import Counter, defaultdict
from concurrent.futures import ThreadPoolExecutor
from datetime import datetime, timedelta, timezone

from lab import common as c

GAMMA, CLOB = "https://gamma-api.polymarket.com", "https://clob.polymarket.com"
DATA = "https://data-api.polymarket.com/v2"
HERE = c.ROOT / "screens" / "2026-11-25-sports-favourites-rep"
CACHE = c.ROOT / "experiments" / "_screens" / "cache" / "2026-11-25-sports-favourites-rep"
PREV = c.ROOT / "screens" / "2026-11-24-sports-favourites" / "results.json"
# Data API v2 /v2/trades: 300 requests per 10 s published (docs.polymarket.com, rate limits). Screen 26 drew HTTP 429s
# at 25/s and 40/s and none at 12/s; 18/s here (60% of the published limit), with failed tapes retried, never cached.
c.set_rate("data-api.polymarket.com", 18.0)
c.RATE_PER_S["clob.polymarket.com"] = 40.0   # /prices-history: 1,000 req/10 s published -> 40% of it (lab default)
# gamma: the lab's default 4/s (common.py: 429s at ~16/s from two processes).

W0 = datetime(2026, 8, 1, tzinfo=timezone.utc)
W1 = datetime(2026, 11, 9, tzinfo=timezone.utc)
LIST_END = datetime(2026, 11, 20, tzinfo=timezone.utc)      # end dates listed: [W0, LIST_END)
HALF_SPLIT = datetime(2026, 9, 20, tzinfo=timezone.utc)
S16_A, S16_B = datetime(2026, 10, 16, tzinfo=timezone.utc).timestamp(), datetime(2026, 11, 16, tzinfo=timezone.utc).timestamp()
SEEN_A, SEEN_B = S16_A, datetime(2026, 10, 17, tzinfo=timezone.utc).timestamp()
H = 3600
FIRST, LAST = 26 * H, 2 * H           # decisions from S - 26 h to S - 2 h
EVID_S = 3600                         # ask evidence at most 60 minutes before T
MAX_AGE_S = 3600                      # midpoint at most 60 minutes old
BAND = (0.90, 0.98)
MIN_SIDE_MID = 0.70
STAKE, BANK = 10.0, 1000.0
BAR_T = 2.30                          # screen S = 14: max(2, sqrt(2 ln 14))
STRESS_ADD, STRESS_RATE = 0.01, 0.05
MAX_PAGES = 200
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
    """Epoch seconds from gamma's time strings ('2026-10-20 19:00:00+00', '...T...Z', fractional seconds)."""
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
    """Like c.read_jsonl, but skips a last line that another phase is still writing."""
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
    c.append_jsonl(CACHE / "protocol-hashes.jsonl", {"phase": phase, "at": c.iso(c.now()), "sha256": sha})
    return sha


def h16(event_id) -> bool:
    """Screen #16's sample: events whose sha256(id) is 0 mod 4."""
    return int(hashlib.sha256(str(event_id).encode()).hexdigest()[:8], 16) % 4 == 0


def used_by_16(m: dict) -> bool:
    """#16 sampled a quarter of events (by hash) among markets ending 10-16..11-15, and replayed all of 10-16."""
    e = m.get("end")
    if e is not None and SEEN_A <= e < SEEN_B:
        return True
    return h16(m["event"]) and (e is None or S16_A <= e < S16_B)


# ---------- phase 1: games ----------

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
    ml = []
    for m in e.get("markets") or []:
        if m.get("sportsMarketType") != "moneyline":
            continue
        ml.append({"id": str(m.get("id")), "cid": m.get("conditionId"), "tokens": jl(m.get("clobTokenIds")) or [],
                   "outcomes": jl(m.get("outcomes")) or [], "prices": jl(m.get("outcomePrices")) or [],
                   "start": pt(m.get("gameStartTime")), "closed": pt(m.get("closedTime")),
                   "end": pt(m.get("endDate") or e.get("endDate")),
                   "created": pt(m.get("startDate") or m.get("createdAt")), "fee": m.get("feeSchedule"),
                   "feeType": m.get("feeType"), "feesEnabled": m.get("feesEnabled"), "event": str(e.get("id")),
                   "question": m.get("question")})
    return {"id": str(e.get("id")), "gameId": str(e.get("gameId")), "sport": sport, "slug": e.get("slug"),
            "start": pt(e.get("startTime") or e.get("endDate")), "closed_flag": bool(e.get("closed")), "ml": ml}


def list_day(d: datetime) -> str:
    try:
        return list_day_(d)
    except Exception as ex:  # noqa: BLE001 -- the day stays unlisted; a rerun lists it
        return f"{d:%Y-%m-%d}: ERROR {ex!r:.120}"


def list_day_(d: datetime) -> str:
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
    return f"{d:%Y-%m-%d}: {len(got)} game events"


def phase_list() -> None:
    (CACHE / "list").mkdir(parents=True, exist_ok=True)
    days, d = [], W0
    while d < LIST_END:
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
    d, missing = W0, 0
    while d < LIST_END:
        missing += not (CACHE / "list" / f"{d:%Y-%m-%d}.json").exists()
        d += timedelta(days=1)
    if missing:
        print(f"{missing} days failed: rerun to list them", flush=True)
        return
    write_atomic(CACHE / "list.done", c.iso(c.now()))
    print("listing complete", flush=True)


def load_games():
    """{gameId: game} for games whose start is in the window; with counted skip reasons."""
    by_game = defaultdict(lambda: {"events": set(), "ml": {}, "sport": None})
    for f in sorted((CACHE / "list").glob("*.json")):
        try:
            evs = json.loads(f.read_text())
        except json.JSONDecodeError:
            continue
        for e in evs:
            g = by_game[e["gameId"]]
            g["events"].add(e["id"])
            g["sport"] = g["sport"] or e.get("sport")
            for m in e["ml"]:
                g["ml"][m["id"]] = m
    games, skip = {}, Counter()
    for gid, g in by_game.items():
        ms = sorted(g["ml"].values(), key=lambda m: m["id"])
        if not ms:
            skip["no moneyline market"] += 1
            continue
        starts = {m["start"] for m in ms}
        s = ms[0]["start"]
        if len(starts) != 1 or s is None:
            skip["start missing or inconsistent"] += 1
            continue
        if not (W0.timestamp() <= s < W1.timestamp()):
            skip["outside the window"] += 1
            continue
        if any(used_by_16(m) for m in ms):
            skip["used by screen #16"] += 1
            continue
        shape = None
        if len(ms) == 1 and len(ms[0]["outcomes"]) == 2 and ms[0]["outcomes"] != ["Yes", "No"]:
            shape = "two-outcome"
        elif len(ms) == 3 and all(m["outcomes"] == ["Yes", "No"] for m in ms):
            shape = "three-way"
        if shape is None or any(len(m["tokens"]) != 2 or not m["cid"] for m in ms):
            skip["other moneyline shape"] += 1
            continue
        ok = True
        for m in ms:
            try:
                px = [float(v) for v in m["prices"]]
            except (TypeError, ValueError):
                px = []
            if len(px) != 2 or not all(v in (0.0, 0.5, 1.0) for v in px) or not m["closed"]:
                ok = False
        if not ok:
            skip["unresolved"] += 1
            continue
        games[gid] = {"gid": gid, "sport": g["sport"] or "?", "start": s, "shape": shape, "ml": ms}
    return games, skip


def decision_times(s: int) -> list[int]:
    first = -(-(s - FIRST) // H) * H
    return list(range(first, s - LAST + 1, H))


# ---------- phase 2: midpoints ----------

def load_hist() -> tuple[dict, dict]:
    """{market id: (start, [midpoint or None at each decision time])}, and {market id: failed attempts} for markets
    with no successful fetch."""
    out, fails = {}, Counter()
    for r in read_jsonl(CACHE / "hist" / "hist.jsonl"):
        if r.get("ok"):
            out[r["id"]] = (r["s"], r["mids"])
        else:
            fails[r["id"]] += 1
    return out, {k: v for k, v in fails.items() if k not in out}


def phase_hist() -> None:
    (CACHE / "hist").mkdir(parents=True, exist_ok=True)
    f = CACHE / "hist" / "hist.jsonl"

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
                mids.append(pts[i][1] if i >= 0 and t - ts[i] <= MAX_AGE_S else None)
            return {"id": mid, "ok": True, "s": s, "n": len(pts), "mids": mids}
        except Exception as ex:  # noqa: BLE001
            return {"id": mid, "ok": False, "err": repr(ex)[:120]}

    with ThreadPoolExecutor(32) as ex:
        while not out_of_time():
            list_done = (CACHE / "list.done").exists()
            games, skip = load_games()
            hist, fails = load_hist()
            todo = [(m["id"], m["tokens"][0], g["start"]) for g in games.values() for m in g["ml"]
                    if m["id"] not in hist and fails.get(m["id"], 0) < MAX_TRIES]
            if not todo:
                if list_done:
                    write_atomic(CACHE / "hist.done", c.iso(c.now()))
                    print(f"histories complete: ok {len(hist)}, failed {len(fails)}; games {len(games)}, "
                          f"skipped {dict(skip)}", flush=True)
                    return
                time.sleep(20)
                continue
            print(f"games {len(games)}; histories to fetch: {len(todo)}", flush=True)
            for i in range(0, len(todo), 800):
                if out_of_time():
                    break
                rows = list(ex.map(one, todo[i:i + 800]))
                c.append_jsonl(f, rows)
                print(f"hist {i + len(rows)}/{len(todo)}, errors {sum(not r['ok'] for r in rows)}, "
                      f"{time.monotonic() - STARTED:.0f}s", flush=True)
    print("deadline: rerun to continue")


def side_mid(mids, k: int):
    m = mids[k] if mids is not None else None
    if m is None:
        return None
    return (0, m) if m >= 0.5 else (1, 1 - m)


def needs_tape(g, hist) -> list[dict]:
    out = []
    for m in g["ml"]:
        hm = hist.get(m["id"])
        if not hm or hm[0] != g["start"]:
            continue
        if any((sm := side_mid(hm[1], k)) and MIN_SIDE_MID - EPS <= sm[1] <= BAND[1] + EPS
               for k in range(len(hm[1]))):
            out.append(m)
    return out


# ---------- phase 3: taker tapes ----------

def phase_tapes() -> None:
    (CACHE / "tapes").mkdir(parents=True, exist_ok=True)
    errf = CACHE / "tape-errors.jsonl"

    def one(x):
        m, s = x
        lo, hi = s - FIRST - H, s - LAST
        rows, cur, complete = [], None, False
        try:
            for _ in range(MAX_PAGES):
                q = {"condition": m["cid"], "taker_only": "true", "limit": 1000}
                if cur:
                    q["cursor"] = cur
                j = c.get(f"{DATA}/trades", **q)
                data = j.get("data") or []
                for r in data:
                    ts = int(r["timestamp"])
                    if lo <= ts <= hi:
                        tok = 0 if r.get("token_id") == m["tokens"][0] else 1 if r.get("token_id") == m["tokens"][1] \
                            else -1
                        rows.append([tok, "B" if r.get("side") == "BUY" else "S", float(r["price"]),
                                     float(r["size"]), ts])
                cur = (j.get("pagination") or {}).get("next_cursor")
                if not cur or not data or min(int(r["timestamp"]) for r in data) < lo:
                    complete = True
                    break
            write_atomic(CACHE / "tapes" / f"{m['id']}.json", json.dumps({"complete": complete, "rows": rows}))
            return True
        except Exception as ex:  # noqa: BLE001
            c.append_jsonl(errf, {"id": m["id"], "err": repr(ex)[:120]})
            return False

    with ThreadPoolExecutor(16) as ex:
        while not out_of_time():
            hist_done = (CACHE / "hist.done").exists()
            games, _ = load_games()
            hist, _ = load_hist()
            errs = Counter(r["id"] for r in read_jsonl(errf))
            have = {p.stem for p in (CACHE / "tapes").glob("*.json")}
            todo = [(m, g["start"]) for g in games.values() for m in needs_tape(g, hist)
                    if m["id"] not in have and errs.get(m["id"], 0) < MAX_TRIES]
            if not todo:
                if hist_done:
                    write_atomic(CACHE / "tapes.done", c.iso(c.now()))
                    print(f"tapes complete: {len(have)} cached", flush=True)
                    return
                time.sleep(20)
                continue
            print(f"tapes to fetch: {len(todo)}", flush=True)
            done = bad = 0
            for i in range(0, len(todo), 400):
                if out_of_time():
                    break
                for r in ex.map(one, todo[i:i + 400]):
                    done += r
                    bad += not r
                print(f"tapes {done} done, {bad} errors, {time.monotonic() - STARTED:.0f}s", flush=True)
    print("deadline: rerun to continue")


# ---------- phase 4: the replay (as #28) ----------

def evidence(rows, side: int, t: int):
    """Latest ask of `side` shown by a taker row in [t - 60 min, t]: BUY of side at p, or SELL of the other at q (1 - q)."""
    best = None
    for tok, sd, px, size, ts in rows:
        if ts > t:
            break
        if ts < t - EVID_S:
            continue
        if tok == side and sd == "B":
            best = px
        elif tok == 1 - side and tok >= 0 and sd == "S":
            best = 1 - px
    return best


def rate_of(m: dict) -> float:
    s = m.get("fee") if isinstance(m.get("fee"), dict) else jl(m.get("fee")) or {}
    if m.get("feesEnabled") is False:
        return 0.0
    return float(s.get("rate") or 0.0) if isinstance(s, dict) else 0.0


def decide(g, hist, tapes):
    for k, t in enumerate(decision_times(g["start"])):
        cands = []
        for m in g["ml"]:
            if m["id"] not in tapes:
                continue
            hm = hist.get(m["id"])
            sm = side_mid(hm[1], k) if hm and hm[0] == g["start"] else None
            if not sm or sm[1] < MIN_SIDE_MID - EPS:
                continue
            ev = evidence(tapes[m["id"]], sm[0], t)
            if ev is None:
                continue
            a = round(max(ev, sm[1] + 0.005), 3)
            if BAND[0] - EPS <= a <= BAND[1] + EPS:
                cands.append((a, m["id"], m, sm[0], sm[1], ev))
        if cands:
            a, _, m, side, smid, ev = sorted(cands, key=lambda x: (x[0], x[1]))[0]
            return {"gid": g["gid"], "sport": g["sport"], "shape": g["shape"], "start": g["start"], "t": t,
                    "market": m["id"], "side": side, "a": a, "mid": smid, "ev": ev, "rate": rate_of(m),
                    "pay": float(m["prices"][side]), "closed": m["closed"],
                    "date": datetime.fromtimestamp(g["start"], timezone.utc).strftime("%Y-%m-%d")}
    return None


def value(x: dict, price: float, rate: float) -> tuple[float, float, float]:
    sh = STAKE / price
    fee = sh * rate * price * (1 - price)
    cost = sh * price + fee
    pnl = sh * x["pay"] - cost
    return pnl, cost, pnl / cost


def apply_bank(pos: list[dict]) -> tuple[list[dict], dict]:
    out, open_, cut, skipped, peak = [], [], 0, 0, 0.0
    for x in sorted(pos, key=lambda x: (x["t"], x["gid"])):
        open_ = [(cl, v) for cl, v in open_ if cl > x["t"]]
        free = BANK - sum(v for _, v in open_)
        pnl, cost, r = value(x, x["a"], x["rate"])
        if free <= 0.01:
            skipped += 1
            continue
        k = min(1.0, free / cost)
        cut += k < 1.0
        ps, cs, rs = value(x, min(x["a"] + STRESS_ADD, 0.999), max(x["rate"], STRESS_RATE))
        p0, c0, r0 = value(x, x["mid"], 0.0)
        y = {**x, "k": k, "pnl": pnl * k, "cost": cost * k, "ret": r, "pnl_s": ps * k, "ret_s": rs, "ret_mid": r0}
        out.append(y)
        open_.append((x["closed"], cost * k))
        peak = max(peak, sum(v for _, v in open_))
    return out, {"cut_by_bank": cut, "skipped_bank_full": skipped, "peak_open_usd": round(peak, 2)}


def block(pos: list[dict], ndays: float) -> dict:
    if not pos:
        return {"n": 0}
    r = [x["ret"] for x in pos]
    m, t_date = c.clustered_t(r, [x["date"] for x in pos])
    _, t_game = c.mean_t(r)
    ms, ts_date = c.clustered_t([x["ret_s"] for x in pos], [x["date"] for x in pos])
    m0, t0 = c.clustered_t([x["ret_mid"] for x in pos], [x["date"] for x in pos])
    by_date = defaultdict(float)
    for x in pos:
        by_date[x["date"]] += x["pnl"]
    pnl = sum(by_date.values())
    best = max(by_date, key=by_date.get)
    return {"n": len(pos), "dates": len(by_date), "win": round(sum(x["pay"] for x in pos) / len(pos), 4),
            "mean_entry": round(sum(x["a"] for x in pos) / len(pos), 4),
            "mean_side_mid": round(sum(x["mid"] for x in pos) / len(pos), 4),
            "net_per_usd": round(m, 5), "t_date": round(t_date, 2) if t_date else None,
            "t_game": round(t_game, 2) if t_game else None,
            "net_stress_per_usd": round(ms, 5), "t_stress_date": round(ts_date, 2) if ts_date else None,
            "info_at_mid_no_fee": round(m0, 5), "t_mid": round(t0, 2) if t0 else None,
            "staked_usd": round(sum(x["cost"] for x in pos), 1), "pnl_usd": round(pnl, 2),
            "pnl_stress_usd": round(sum(x["pnl_s"] for x in pos), 2),
            "monthly_pct_on_1000": round(pnl / BANK / ndays * 30 * 100, 2),
            "monthly_pct_wo_best_date": round((pnl - by_date[best]) / BANK / ndays * 30 * 100, 2),
            "best_date": best, "best_date_pnl": round(by_date[best], 2)}


def pooled_with_28(a: dict) -> dict:
    """Information only: this screen and #28 pooled from their summaries (n-weighted mean; standard errors from each
    screen's own t). #28's positions were cached on another runner and are not available here."""
    try:
        p = json.loads(PREV.read_text())["all"]
    except (OSError, KeyError, json.JSONDecodeError):
        return {}
    out = {"n": a["n"] + p["n"]}
    mean = (a["n"] * a["net_per_usd"] + p["n"] * p["net_per_usd"]) / out["n"]
    out["net_per_usd"] = round(mean, 5)
    for key in ("t_date", "t_game"):
        if a.get(key) and p.get(key):
            se2 = sum((x["n"] / out["n"]) ** 2 * (x["net_per_usd"] / x[key]) ** 2 for x in (a, p))
            out[key] = round(mean / se2 ** 0.5, 2)
    return out


def phase_sim() -> None:
    games, skip = load_games()
    hist, fails = load_hist()
    need, have, incomplete, tapes = 0, 0, 0, {}
    for g in games.values():
        for m in needs_tape(g, hist):
            need += 1
            f = CACHE / "tapes" / f"{m['id']}.json"
            if not f.exists():
                incomplete += 1
                continue
            tp = json.loads(f.read_text())
            if not tp.get("complete"):
                incomplete += 1
                continue
            have += 1
            tapes[m["id"]] = sorted(tp["rows"], key=lambda r: r[4])
    wanted = sum(len(g["ml"]) for g in games.values())
    missing_hist = sum(1 for g in games.values() for m in g["ml"] if m["id"] not in hist)
    print(f"games {len(games)}, skipped {dict(skip)}; histories ok {len(hist)}, wanted {wanted}, missing "
          f"{missing_hist}; tapes needed {need}, complete {have}, missing or incomplete {incomplete}", flush=True)
    raw = [p for g in games.values() if (p := decide(g, hist, tapes))]
    pos, bk = apply_bank(raw)
    ndays = (W1 - W0).days
    out = {"_design": {"window": [c.iso(W0), c.iso(W1)], "listed_end_dates": [c.iso(W0), c.iso(LIST_END)],
                       "band": BAND, "min_side_mid": MIN_SIDE_MID, "stake": STAKE, "bank": BANK,
                       "decisions": "S-26h..S-2h hourly", "games": len(games), "skipped": dict(skip),
                       "histories_wanted": wanted, "histories_missing": missing_hist, "tapes_needed": need,
                       "tapes_complete": have, "tapes_missing_or_incomplete": incomplete,
                       "positions_before_bank": len(raw), **bk},
           "_protocol_hashes": read_jsonl(CACHE / "protocol-hashes.jsonl"),
           "all": block(pos, ndays)}
    lg = Counter(x["sport"] for x in pos)
    top = [k for k, _ in lg.most_common(10)]
    cuts = {f"league_{k}": [x for x in pos if x["sport"] == k] for k in top}
    cuts["league_others"] = [x for x in pos if x["sport"] not in top]
    cuts.update({
        "band_0.90-0.93": [x for x in pos if x["a"] < 0.93], "band_0.93-0.96": [x for x in pos if 0.93 <= x["a"] < 0.96],
        "band_0.96-0.98": [x for x in pos if x["a"] >= 0.96],
        "hours_2-8": [x for x in pos if (x["start"] - x["t"]) <= 8 * H],
        "hours_8-20": [x for x in pos if 8 * H < (x["start"] - x["t"]) <= 20 * H],
        "hours_20-26": [x for x in pos if (x["start"] - x["t"]) > 20 * H],
        "shape_two-outcome": [x for x in pos if x["shape"] == "two-outcome"],
        "shape_three-way": [x for x in pos if x["shape"] == "three-way"],
        "first_half": [x for x in pos if x["start"] < HALF_SPLIT.timestamp()],
        "second_half": [x for x in pos if x["start"] >= HALF_SPLIT.timestamp()],
    })
    for mo in ("2026-08", "2026-09", "2026-10", "2026-11"):
        cuts[f"month_{mo}"] = [x for x in pos if x["date"].startswith(mo)]
    for rt in sorted({x["rate"] for x in pos}):
        cuts[f"fee_rate_{rt}"] = [x for x in pos if x["rate"] == rt]
    out["cuts"] = {k: block(v, ndays) for k, v in cuts.items()}
    out["voids"] = sum(1 for x in pos if x["pay"] == 0.5)
    a = out["all"]
    out["info_pooled_with_28"] = pooled_with_28(a) if a.get("n") else {}
    void = (need and incomplete / need > 0.10) or (wanted and missing_hist / wanted > 0.10)
    t_min = min(a["t_date"], a["t_game"]) if a.get("t_date") is not None and a.get("t_game") is not None else None
    g1 = bool(a.get("n", 0) >= 2 and a["net_per_usd"] > 0 and t_min is not None and t_min >= BAR_T)
    g2 = bool(a.get("n", 0) >= 1 and a["net_stress_per_usd"] > 0)
    g3 = bool(a.get("n", 0) >= 1 and a["pnl_usd"] > 0)
    g4 = bool(a.get("n", 0) >= 1 and a["monthly_pct_on_1000"] >= 5.0 and a["monthly_pct_wo_best_date"] >= 2.5)
    out["_gate"] = {"bar_t": BAR_T, "t_min": t_min, "1_primary_positive_t": g1, "2_stress_positive": g2,
                    "3_beats_cash": g3, "4_money": g4,
                    "verdict": "VOID" if void else ("PASS-SCREEN" if g1 and g2 and g3 and g4 else "FAIL")}
    (HERE / "results.json").write_text(json.dumps(out, indent=1))
    c.write_json(CACHE / "positions.json", pos)
    print("gate:", json.dumps(out["_gate"]))
    print("design:", json.dumps(out["_design"]))
    print("all:", json.dumps(a))
    print("pooled with #28 (information):", json.dumps(out["info_pooled_with_28"]))
    for k, v in out["cuts"].items():
        print(f"  {k:22s}", json.dumps({kk: v.get(kk) for kk in ("n", "win", "mean_entry", "net_per_usd", "t_date",
                                                                  "net_stress_per_usd", "info_at_mid_no_fee",
                                                                  "pnl_usd")}))


def phase_count() -> None:
    """Progress only (no prices, no outcomes): files and rows cached so far. Arg: seconds to keep printing."""
    end = time.monotonic() + float(sys.argv[2] if len(sys.argv) > 2 else 0)
    while True:
        lst = len(list((CACHE / "list").glob("*.json"))) if (CACHE / "list").exists() else 0
        hf = CACHE / "hist" / "hist.jsonl"
        nh = sum(1 for _ in open(hf)) if hf.exists() else 0
        nt = len(list((CACHE / "tapes").glob("*.json"))) if (CACHE / "tapes").exists() else 0
        done = [p for p in ("list.done", "hist.done", "tapes.done") if (CACHE / p).exists()]
        print(time.strftime("%H:%M:%S"), f"list days {lst}, hist rows {nh}, tapes {nt}, done {done}", flush=True)
        if time.monotonic() >= end or len(done) == 3:
            return
        time.sleep(60)


if __name__ == "__main__":
    CACHE.mkdir(parents=True, exist_ok=True)
    if sys.argv[1] != "count":
        print("PROTOCOL.md sha256", log_protocol(sys.argv[1]))
    {"list": phase_list, "hist": phase_hist, "tapes": phase_tapes, "sim": phase_sim,
     "count": phase_count}[sys.argv[1]]()
