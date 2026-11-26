"""Development screen S = 16, family K: resting bids on heavy Polymarket sports favourites before the game, filled
only by trade-through. Director, 2026-11-26. Never counts toward any bar. Design and gate: PROTOCOL.md in this folder
(written first; its sha256 is appended to protocol-hashes.jsonl here at the start of every phase).

Listing and midpoint code are screen #29's (screens/2026-11-25-sports-favourites-rep/screen.py), with this window, no
drop of #16's sample (this rule is not #16's), and each market's tick size kept. The tapes are the full Data API v2
tapes (taker_only=false). The phases can run at the same time; each waits for the one before it.

    --run screens 2026-11-26-sports-maker/screen.py list    # game events by end day (gamma)
    --run screens 2026-11-26-sports-maker/screen.py hist    # token-0 midpoints at the decision times (CLOB)
    --run screens 2026-11-26-sports-maker/screen.py tapes   # Data API v2 full tapes of candidate markets
    --run screens 2026-11-26-sports-maker/screen.py sim     # the replay, results.json
    --run screens 2026-11-26-sports-maker/screen.py count 600   # progress only (no prices, no outcomes)
"""
from __future__ import annotations

import bisect
import hashlib
import json
import math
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
HERE = c.ROOT / "screens" / "2026-11-26-sports-maker"
CACHE = c.ROOT / "experiments" / "_screens" / "cache" / "2026-11-26-sports-maker"
# Data API v2 /v2/trades: 300 requests per 10 s published (docs.polymarket.com, rate limits). Screen 26 drew HTTP 429s
# at 25/s and 40/s and none at 12/s; screen 29 ran 18/s (60% of the published limit) without a failed tape.
c.set_rate("data-api.polymarket.com", 18.0)
c.RATE_PER_S["clob.polymarket.com"] = 40.0   # /prices-history: 1,000 req/10 s published -> 40% of it (lab default)
# gamma: the lab's default 4/s (common.py: 429s at ~16/s from two processes).

W0 = datetime(2026, 10, 1, tzinfo=timezone.utc)
W1 = datetime(2026, 11, 24, tzinfo=timezone.utc)
LIST_END = datetime(2026, 12, 4, tzinfo=timezone.utc)       # end dates listed: [W0, LIST_END)
HALF_SPLIT = datetime(2026, 10, 28, tzinfo=timezone.utc)
H = 3600
FIRST, LAST = 26 * H, 2 * H           # decisions from S - 26 h to S - 2 h; each order rests (T, T + 1 h]
MAX_AGE_S = 3600                      # midpoint at most 60 minutes old
ELIG = (0.88, 0.97)                   # side midpoint band
QUOTE_DOWN = 0.005
STAKE, BANK = 10.0, 1000.0
BAR_T = 2.35                          # screen S = 16: max(2, sqrt(2 ln 16))
STRESS_BEYOND, STRESS_COST = 0.01, 0.005
TAKER_GAP = 0.02                      # information: taker baseline at sm + 2c plus the market's fee
MIN_POSITIONS = 500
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
    c.append_jsonl(HERE / "protocol-hashes.jsonl", {"phase": phase, "at": c.iso(c.now()), "sha256": sha})
    return sha


def mid_key(mid: str):
    return (0, int(mid)) if str(mid).isdigit() else (1, str(mid))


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
                   "end": pt(m.get("endDate") or e.get("endDate")), "tick": m.get("orderPriceMinTickSize"),
                   "fee": m.get("feeSchedule"), "feeType": m.get("feeType"), "feesEnabled": m.get("feesEnabled"),
                   "event": str(e.get("id")), "question": m.get("question")})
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
        ms = sorted(g["ml"].values(), key=lambda m: mid_key(m["id"]))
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


def eligible(sm) -> bool:
    return bool(sm) and ELIG[0] - EPS <= sm[1] <= ELIG[1] + EPS


def needs_tape(g, hist) -> list[dict]:
    out = []
    for m in g["ml"]:
        hm = hist.get(m["id"])
        if not hm or hm[0] != g["start"]:
            continue
        if any(eligible(side_mid(hm[1], k)) for k in range(len(hm[1]))):
            out.append(m)
    return out


# ---------- phase 3: full tapes ----------

def phase_tapes() -> None:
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


# ---------- phase 4: the replay ----------

def tick_of(m: dict) -> float:
    try:
        t = float(m.get("tick") or 0.01)
    except (TypeError, ValueError):
        t = 0.01
    return t if 0 < t <= 0.01 + EPS else 0.01


def quote(sm: float, tick: float) -> float:
    return round(math.floor(round((sm - QUOTE_DOWN) / tick, 6)) * tick, 6)


def rate_of(m: dict) -> float:
    s = m.get("fee") if isinstance(m.get("fee"), dict) else jl(m.get("fee")) or {}
    if m.get("feesEnabled") is False:
        return 0.0
    return float(s.get("rate") or 0.0) if isinstance(s, dict) else 0.0


def beyond(tok: int, sd: str, px: float, side: int, b: float, stress: bool) -> bool:
    """A row showing a seller below our bid b on `side`: a BUY of the side below b, or a SELL of the other token above
    1 - b. Stress: at least STRESS_BEYOND beyond."""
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


def replay(g, hist, tapes, stress: bool):
    """The maker rule on one game: (position or None, orders placed, first eligible (t, market, side, sm) or None)."""
    first, orders = None, 0
    for k, t in enumerate(decision_times(g["start"])):
        cands = []
        for m in g["ml"]:
            hm = hist.get(m["id"])
            sm = side_mid(hm[1], k) if hm and hm[0] == g["start"] else None
            if not eligible(sm):
                continue
            cands.append((-sm[1], mid_key(m["id"]), m, sm[0], sm[1]))
        if not cands:
            continue
        _, _, m, side, smid = sorted(cands, key=lambda x: (x[0], x[1]))[0]
        if first is None:
            first = (t, m, side, smid)
        if m["id"] not in tapes:
            continue                      # counted in the VOID rule; such a market cannot fill
        b = quote(smid, tick_of(m))
        if b <= 0:
            continue
        orders += 1
        q = filled_qty(tapes[m["id"]], t, side, b, stress)
        if q > 0:
            sh = min(STAKE / b, q)
            price = b + (STRESS_COST if stress else 0.0)
            pay = float(m["prices"][side])
            return ({"gid": g["gid"], "sport": g["sport"], "shape": g["shape"], "start": g["start"], "t": t,
                     "market": m["id"], "side": side, "sm": smid, "b": b, "price": price, "shares": sh,
                     "pay": pay, "ret": pay / price - 1, "ret_mid": pay / smid - 1, "closed": m["closed"],
                     "date": datetime.fromtimestamp(g["start"], timezone.utc).strftime("%Y-%m-%d")}, orders, first)
    return None, orders, first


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
    m0, t0 = c.clustered_t([x["ret_mid"] for x in pos], [x["date"] for x in pos])
    by_date = defaultdict(float)
    for x in pos:
        by_date[x["date"]] += x["pnl"]
    pnl = sum(by_date.values())
    best = max(by_date, key=by_date.get)
    return {"n": len(pos), "dates": len(by_date), "win": round(sum(x["pay"] for x in pos) / len(pos), 4),
            "mean_price": round(sum(x["price"] for x in pos) / len(pos), 4),
            "mean_side_mid": round(sum(x["sm"] for x in pos) / len(pos), 4),
            "net_per_usd": round(m, 5), "t_date": round(t_date, 2) if t_date else None,
            "t_game": round(t_game, 2) if t_game else None,
            "info_ret_at_mid": round(m0, 5), "t_mid": round(t0, 2) if t0 else None,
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
    games, skip = load_games()
    hist, fails = load_hist()
    need, have, incomplete, tapes, pages = 0, 0, 0, {}, Counter()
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
            pages[min(tp.get("pages", 0), 20)] += 1
            rows = sorted(tp["rows"], key=lambda r: r[4])
            tapes[m["id"]] = ([r[4] for r in rows], rows)
    wanted = sum(len(g["ml"]) for g in games.values())
    missing_hist = sum(1 for g in games.values() for m in g["ml"] if m["id"] not in hist)
    print(f"games {len(games)}, skipped {dict(skip)}; histories ok {len(hist)}, wanted {wanted}, missing "
          f"{missing_hist}; tapes needed {need}, complete {have}, missing or incomplete {incomplete}", flush=True)
    ndays = (W1 - W0).days
    res, firsts, n_orders = {}, {}, {}
    for stress in (False, True):
        raw, orders = [], 0
        for g in games.values():
            p, o, first = replay(g, hist, tapes, stress)
            orders += o
            if first is not None and not stress:
                firsts[g["gid"]] = (g, first)
            if p:
                raw.append(p)
        pos, bk = apply_bank(raw)
        res["stress" if stress else "primary"] = (pos, bk, len(raw))
        n_orders["stress" if stress else "primary"] = orders
    prim, bk, nraw = res["primary"]
    st, bks, nraws = res["stress"]
    a, s_ = block(prim, ndays), block(st, ndays)
    filled = {x["gid"] for x in prim}
    taker, midb, fill_mid, never_mid = [], [], [], []
    for gid, (g, (t, m, side, smid)) in firsts.items():
        pay = float(m["prices"][side])
        date = datetime.fromtimestamp(g["start"], timezone.utc).strftime("%Y-%m-%d")
        p = min(smid + TAKER_GAP, 0.999)
        fee = rate_of(m) * p * (1 - p)
        taker.append(((pay - p - fee) / (p + fee), date))
        midb.append((pay / smid - 1, date))
        (fill_mid if gid in filled else never_mid).append((pay / smid - 1, date))
    out = {"_design": {"window": [c.iso(W0), c.iso(W1)], "listed_end_dates": [c.iso(W0), c.iso(LIST_END)],
                       "eligible_side_mid": ELIG, "quote": "side mid - 0.005, down to the tick", "stake": STAKE,
                       "bank": BANK, "decisions": "S-26h..S-2h hourly, each order rests 1 h", "games": len(games),
                       "skipped": dict(skip), "histories_wanted": wanted, "histories_missing": missing_hist,
                       "history_fetch_failures": len(fails), "tapes_needed": need, "tapes_complete": have,
                       "tapes_missing_or_incomplete": incomplete, "tape_pages_hist": dict(sorted(pages.items())),
                       "games_eligible": len(firsts), "orders_primary": n_orders["primary"],
                       "positions_before_bank_primary": nraw, "positions_before_bank_stress": nraws,
                       "bank_primary": bk, "bank_stress": bks},
           "_protocol_hashes": read_jsonl(HERE / "protocol-hashes.jsonl"),
           "primary": a, "stress": s_,
           "info_taker_baseline": mean_t_date(taker), "info_unselected_mid_baseline": mean_t_date(midb),
           "info_adverse_selection": {"filled_games_ret_at_first_mid": mean_t_date(fill_mid),
                                      "never_filled_games_ret_at_first_mid": mean_t_date(never_mid)}}
    lg = Counter(x["sport"] for x in prim)
    top = [k for k, _ in lg.most_common(10)]
    cuts = {f"league_{k}": [x for x in prim if x["sport"] == k] for k in top}
    cuts["league_others"] = [x for x in prim if x["sport"] not in top]
    cuts.update({
        "band_0.87-0.90": [x for x in prim if x["b"] < 0.90 - EPS],
        "band_0.90-0.93": [x for x in prim if 0.90 - EPS <= x["b"] < 0.93 - EPS],
        "band_0.93-0.97": [x for x in prim if x["b"] >= 0.93 - EPS],
        "hours_2-8": [x for x in prim if (x["start"] - x["t"]) <= 8 * H],
        "hours_8-20": [x for x in prim if 8 * H < (x["start"] - x["t"]) <= 20 * H],
        "hours_20-26": [x for x in prim if (x["start"] - x["t"]) > 20 * H],
        "shape_two-outcome": [x for x in prim if x["shape"] == "two-outcome"],
        "shape_three-way": [x for x in prim if x["shape"] == "three-way"],
        "first_half": [x for x in prim if x["start"] < HALF_SPLIT.timestamp()],
        "second_half": [x for x in prim if x["start"] >= HALF_SPLIT.timestamp()],
    })
    out["cuts"] = {k: block(v, ndays) for k, v in cuts.items()}
    out["voids"] = sum(1 for x in prim if x["pay"] == 0.5)
    void = (a.get("n", 0) < MIN_POSITIONS) or (need and incomplete / need > 0.10) or \
        (wanted and len(fails) / wanted > 0.10)
    t_min = min(a["t_date"], a["t_game"]) if a.get("t_date") is not None and a.get("t_game") is not None else None
    g1 = bool(a.get("n", 0) >= 2 and a["net_per_usd"] > 0 and t_min is not None and t_min >= BAR_T)
    g2 = bool(s_.get("n", 0) >= 2 and s_["net_per_usd"] > 0)
    g3 = bool(a.get("n", 0) >= 2 and a["pnl_usd"] > 0)
    g4 = bool(a.get("n", 0) >= 2 and a["monthly_pct_on_1000"] >= 5.0 and a["monthly_pct_wo_best_date"] >= 2.5)
    out["_gate"] = {"bar_t": BAR_T, "t_min": t_min, "1_primary_positive_t": g1, "2_stress_positive": g2,
                    "3_beats_cash": g3, "4_money": g4,
                    "verdict": "VOID" if void else ("PASS-SCREEN" if g1 and g2 and g3 and g4 else "FAIL")}
    (HERE / "results.json").write_text(json.dumps(out, indent=1))
    c.write_json(CACHE / "positions.json", prim)
    print("gate:", json.dumps(out["_gate"]))
    print("design:", json.dumps(out["_design"]))
    print("primary:", json.dumps(a))
    print("stress:", json.dumps(s_))
    for k in ("info_taker_baseline", "info_unselected_mid_baseline", "info_adverse_selection"):
        print(k, json.dumps(out[k]))
    for k, v in out["cuts"].items():
        print(f"  {k:22s}", json.dumps({kk: v.get(kk) for kk in ("n", "win", "mean_price", "net_per_usd", "t_date",
                                                                  "info_ret_at_mid", "pnl_usd")}))


def phase_count() -> None:
    """Progress only (no prices, no outcomes): files and rows cached so far. Arg: seconds to keep printing."""
    end = time.monotonic() + float(sys.argv[2] if len(sys.argv) > 2 else 0)
    while True:
        lst = len(list((CACHE / "list").glob("*.json"))) if (CACHE / "list").exists() else 0
        hf = CACHE / "hist" / "hist.jsonl"
        nh = sum(1 for _ in open(hf)) if hf.exists() else 0
        nt = len(list((CACHE / "tapes").glob("*.json"))) if (CACHE / "tapes").exists() else 0
        ne = sum(1 for _ in open(CACHE / "tape-errors.jsonl")) if (CACHE / "tape-errors.jsonl").exists() else 0
        done = [p for p in ("list.done", "hist.done", "tapes.done") if (CACHE / p).exists()]
        print(time.strftime("%H:%M:%S"), f"list days {lst}, hist rows {nh}, tapes {nt}, tape errors {ne}, "
              f"done {done}", flush=True)
        if time.monotonic() >= end or len(done) == 3:
            return
        time.sleep(60)


if __name__ == "__main__":
    CACHE.mkdir(parents=True, exist_ok=True)
    if sys.argv[1] != "count":
        print("PROTOCOL.md sha256", log_protocol(sys.argv[1]))
    {"list": phase_list, "hist": phase_hist, "tapes": phase_tapes, "sim": phase_sim,
     "count": phase_count}[sys.argv[1]]()
