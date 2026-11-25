"""Development screen S = 15 (fresh protocol), family E: "nothing happens". Buy NO, at a real taker ask, on Polymarket
questions whose default is NO (mention, deadline and in-period questions), 7 days to 24 hours before the end; held to
the result. Director, 2026-11-25. Never counts toward any bar. Design and gate: PROTOCOL.md in this folder (written
first; its sha256 is appended to protocol-hashes.jsonl in this folder at the start of every phase).

Resumable: every download is stored compressed under work/ in this folder, which the lab's save step commits even when
a run is cut, so a later run continues where this one stopped. The rule logic is the first version's
(screens/2026-11-25-nothing-happens/screen.py), with the protocol's three changes: open markets listed too, a CLOB
result fallback, and committed storage.

    --run screens 2026-11-25-nothing-happens-v2/screen.py selftest   # the question rules on examples (no data)
    --run screens 2026-11-25-nothing-happens-v2/screen.py list       # gamma /markets by end day, classified by text
    --run screens 2026-11-25-nothing-happens-v2/screen.py hist       # YES-token midpoints at the decision times
    --run screens 2026-11-25-nothing-happens-v2/screen.py tapes      # Data API v2 taker tapes -> per-hour ask, volume
    --run screens 2026-11-25-nothing-happens-v2/screen.py sim        # the replay, results.json
    --run screens 2026-11-25-nothing-happens-v2/screen.py count 600  # progress only (no prices, no outcomes)
The phases can run at the same time; each waits for the one before it and stops when that one is done.
"""
from __future__ import annotations

import bisect
import gzip
import hashlib
import json
import os
import re
import sys
import time
import urllib.error
from collections import Counter, defaultdict
from concurrent.futures import ThreadPoolExecutor
from datetime import date, datetime, timedelta, timezone

from lab import common as c

GAMMA, CLOB = "https://gamma-api.polymarket.com", "https://clob.polymarket.com"
DATA = "https://data-api.polymarket.com/v2"
HERE = c.ROOT / "screens" / "2026-11-25-nothing-happens-v2"
WORK = HERE / "work"
# Data API v2 /v2/trades: 300 requests per 10 s published (docs.polymarket.com, rate limits). Screen 26 drew HTTP 429s
# at 25/s and 40/s and none at 12/s; screen 29 ran 18/s (60% of the published limit) without failures.
c.set_rate("data-api.polymarket.com", 18.0)
c.RATE_PER_S["clob.polymarket.com"] = 40.0   # /prices-history: 1,000 req/10 s published -> 40% of it (lab default)
# gamma: the lab's default 4/s (common.py: 429s at ~16/s from two processes).

W0 = datetime(2026, 8, 1, tzinfo=timezone.utc)
W1 = datetime(2026, 11, 10, tzinfo=timezone.utc)
HALF = W0 + (W1 - W0) / 2
S16_A, S16_B = datetime(2026, 10, 16, tzinfo=timezone.utc).timestamp(), datetime(2026, 11, 16, tzinfo=timezone.utc).timestamp()
SEEN_A, SEEN_B = S16_A, datetime(2026, 10, 17, tzinfo=timezone.utc).timestamp()
H, D = 3600, 86400
FIRST, LAST = 7 * D, 24 * H           # decisions from end - 7 d to end - 24 h, hourly
MIN_AGE = 6 * H                       # and at least 6 h after the market's start
EVID_S = 3600                         # ask evidence at most 60 minutes before T
MAX_AGE_S = 3600                      # midpoint at most 60 minutes old
BAND = (0.50, 0.95)                   # NO's midpoint and NO's entry price
MIN_TAKER_USD = 1000.0                # taker trades from end - 7 d - 1 h to T (= the listing's volume floor)
LIST_VOL = 1000
CAP_PER_EVENT = 5
STAKE, BANK = 10.0, 1000.0
BAR_T = 2.33                          # screen S = 15: max(2, sqrt(2 ln 15))
STRESS_ADD, STRESS_RATE = 0.01, 0.05
MIN_POS = 300
MAX_PAGES = 200
MAX_TRIES = 3
EPS = 1e-9
NEVER = 10 ** 12                      # cash of an unresolved position never comes back inside the window
DEADLINE_S = 17 * 60
STARTED = time.monotonic()

MONTHS = ("january|february|march|april|may|june|july|august|september|october|november|december|"
          "jan|feb|mar|apr|jun|jul|aug|sept|sep|oct|nov|dec")
MON_NUM = {m: i + 1 for i, m in enumerate(("jan", "feb", "mar", "apr", "may", "jun", "jul", "aug", "sep", "oct",
                                           "nov", "dec"))}
MON = rf"(?:{MONTHS})\.?"
NEG_RE = re.compile(r"\b(?:not|no|never|without|fails?)\b|n['’]t\b", re.I)
DATE_RM = re.compile(rf"\b{MON}\s+\d{{1,2}}(?:st|nd|rd|th)?\b(?:,?\s*20\d\d\b)?|\b20\d\d\b|\bq[1-4]\b", re.I)
MD_RE = re.compile(rf"\b({MONTHS})\.?\s+(\d{{1,2}})(?:st|nd|rd|th)?\b(?:,?\s*(20\d\d)\b)?", re.I)
MENTION_RE = re.compile(r"^\s*will\s+.+?\s+say\b", re.I)
DEADLINE_RE = re.compile(rf"\b(?:by|before)\s+(?:the\s+)?(?:end\s+of\s+(?:the\s+)?)?(?:{MON}(?![a-z])|20\d\d\b|q[1-4]\b|"
                         r"(?:mon|tues|wednes|thurs|fri|satur|sun)day\b|tomorrow\b|tonight\b|midnight\b|year\b|"
                         r"month\b|week\b)", re.I)
PERIOD_RE = re.compile(rf"\b(?:in|during)\s+(?:{MON}(?![a-z])|20\d\d\b|q[1-4]\b)|\bthis\s+(?:week|month|year)\b", re.I)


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


# ---------- committed, compressed storage ----------

def write_gz(path, obj) -> None:
    """Atomic: a reader never sees a half-written file."""
    path.parent.mkdir(parents=True, exist_ok=True)
    tmp = path.with_name(path.name + f".tmp{os.getpid()}")
    tmp.write_bytes(gzip.compress(json.dumps(obj, separators=(",", ":")).encode(), 6))
    tmp.replace(path)


def read_gz(path):
    try:
        return json.loads(gzip.decompress(path.read_bytes()))
    except (OSError, EOFError, json.JSONDecodeError):
        return None


def batches(sub: str):
    """All rows of the batch files under work/<sub>/ (each file is a JSON list)."""
    d = WORK / sub
    if not d.exists():
        return []
    out = []
    for f in sorted(d.glob("*.json.gz")):
        rows = read_gz(f)
        if isinstance(rows, list):
            out += rows
    return out


def batch_name(sub: str) -> object:
    return WORK / sub / f"{int(time.time() * 1000)}-{os.getpid()}.json.gz"


def marker(name: str):
    return WORK / f"{name}.done"


def done(name: str) -> bool:
    return marker(name).exists()


def mark(name: str) -> None:
    WORK.mkdir(parents=True, exist_ok=True)
    marker(name).write_text(c.iso(c.now()) + "\n")


def log_protocol(phase: str) -> str:
    sha = hashlib.sha256((HERE / "PROTOCOL.md").read_bytes()).hexdigest()
    c.append_jsonl(HERE / "protocol-hashes.jsonl", {"phase": phase, "at": c.iso(c.now()), "sha256": sha})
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


# ---------- the question rules (PROTOCOL "Rules", 1-5) ----------

def date_ok(mt, end: int) -> bool:
    """Rule 5: the question's month and day lie within 2 days of the endDate day (year as written, else the closest)."""
    mon = MON_NUM.get(mt.group(1).lower()[:3])
    day = int(mt.group(2))
    end_d = datetime.fromtimestamp(end, timezone.utc).date()
    years = [int(mt.group(3))] if mt.group(3) else [end_d.year - 1, end_d.year, end_d.year + 1]
    best = None
    for y in years:
        try:
            d0 = date(y, mon, day)
        except (ValueError, TypeError):
            continue
        diff = abs((d0 - end_d).days)
        best = diff if best is None else min(best, diff)
    return best is not None and best <= 2


def classify(m: dict) -> tuple[str | None, str | None]:
    q = (m.get("question") or "").strip()
    if jl(m.get("outcomes")) != ["Yes", "No"]:
        return None, "not yes/no"
    if m.get("negRisk"):
        return None, "negRisk"
    if m.get("sportsMarketType") or m.get("gameId"):
        return None, "sports"
    if "up or down" in q.lower():
        return None, "up/down"
    if NEG_RE.search(q):
        return None, "negation"
    if re.search(r"\d", DATE_RM.sub(" ", q)):
        return None, "number"
    if MENTION_RE.search(q):
        cls = "mention"
    elif DEADLINE_RE.search(q):
        cls = "deadline"
    elif PERIOD_RE.search(q):
        cls = "in-period"
    else:
        return None, "no pattern"
    end = pt(m.get("endDate"))
    if end is None:
        return None, "no endDate"
    md = list(MD_RE.finditer(q))
    if md and not date_ok(md[-1], end):
        return None, "date inconsistent"
    return cls, None


def compact(m: dict, cls: str) -> dict:
    evs = m.get("events") or []
    ev = str(evs[0].get("id")) if evs and isinstance(evs[0], dict) and evs[0].get("id") else f"m{m.get('id')}"
    return {"id": str(m.get("id")), "cid": m.get("conditionId"), "tokens": jl(m.get("clobTokenIds")) or [],
            "prices": jl(m.get("outcomePrices")) or [], "q": (m.get("question") or "")[:200], "cls": cls,
            "end": pt(m.get("endDate")), "start": pt(m.get("startDate") or m.get("createdAt")),
            "closed": pt(m.get("closedTime")), "is_closed": bool(m.get("closed")), "fee": m.get("feeSchedule"),
            "feesEnabled": m.get("feesEnabled"), "event": ev, "vol": float(m.get("volumeNum") or 0)}


# ---------- phase 1: markets ----------

def list_slice(a: datetime, b: datetime, closed: str, vmin: float = LIST_VOL, vmax: float | None = None):
    rows = []
    vq = {"volume_num_min": vmin, **({"volume_num_max": vmax} if vmax is not None else {})}
    for page in range(21):
        try:
            r = c.get(f"{GAMMA}/markets", closed=closed, limit=100, offset=page * 100, **vq,
                      end_date_min=c.iso(a), end_date_max=c.iso(b))
        except urllib.error.HTTPError as e:
            if e.code == 422:
                return None
            raise
        rows += r
        if len(r) < 100:
            return rows
    return None


def day_file(d: datetime):
    return WORK / "list" / f"{d:%Y-%m-%d}.json.gz"


def list_day(d: datetime) -> str:
    if day_file(d).exists():              # another listing process (e.g. `list rev`) got here first
        return f"{d:%Y-%m-%d}: already listed"
    try:
        return list_day_(d)
    except Exception as ex:  # noqa: BLE001 -- the day stays unlisted; a rerun lists it
        return f"{d:%Y-%m-%d}: ERROR {ex!r:.120}"


def list_day_(d: datetime) -> str:
    got, skip, n, n_open = {}, Counter(), 0, 0
    seen = set()
    for closed in ("true", "false"):
        stack = [(d + timedelta(hours=h), d + timedelta(hours=h + 6) - timedelta(seconds=1), LIST_VOL, None)
                 for h in (0, 6, 12, 18)]
        while stack:
            x, y, v0, v1 = stack.pop()
            rows = list_slice(x, y, closed, v0, v1)
            if rows is None:
                if (y - x) >= timedelta(minutes=2):
                    mid = x + (y - x) / 2
                    stack += [(x, mid, v0, v1), (mid + timedelta(seconds=1), y, v0, v1)]
                elif v1 is None:          # thousands of markets share one end minute (2026-11-04): split by volume
                    stack += [(x, y, v0, v0 * 4), (x, y, v0 * 4, None)]
                elif v1 / v0 > 1.02:
                    vm = (v0 * v1) ** 0.5
                    stack += [(x, y, v0, vm), (x, y, vm, v1)]
                else:
                    raise RuntimeError(f"cannot split {x}..{y} at volume {v0:.0f}..{v1:.0f}")
                continue
            for m in rows:
                mid_ = str(m.get("id"))
                if mid_ in seen:
                    continue
                seen.add(mid_)
                n += 1
                n_open += closed == "false"
                cls, why = classify(m)
                if cls is None:
                    skip[why] += 1
                    continue
                got[mid_] = compact(m, cls)
    write_gz(day_file(d), {"rows": n, "rows_open": n_open, "skip": dict(skip), "markets": list(got.values())})
    return f"{d:%Y-%m-%d}: {n} rows ({n_open} open), {len(got)} candidates"


def all_days() -> list[datetime]:
    out, d = [], W0
    while d < W1:
        out.append(d)
        d += timedelta(days=1)
    return out


def phase_list() -> None:
    days = [d for d in all_days() if not day_file(d).exists()]
    if len(sys.argv) > 2 and sys.argv[2] == "rev":   # a second process from the other end (gamma 4/s each)
        days = days[::-1]
    print(f"days to list: {len(days)}", flush=True)
    with ThreadPoolExecutor(4) as ex:
        for i in range(0, len(days), 8):
            if out_of_time():
                print("deadline: rerun to continue listing")
                return
            for msg in ex.map(list_day, days[i:i + 8]):
                print(msg, flush=True)
    missing = sum(not day_file(d).exists() for d in all_days())
    if missing:
        print(f"{missing} days failed: rerun to list them", flush=True)
        return
    mark("list")
    print("listing complete", flush=True)


def load_markets():
    """{market id: market} for candidates whose end is in the window, not used by #16; with counted skip reasons."""
    out, skip, rows, rows_open = {}, Counter(), 0, 0
    for d in all_days():
        j = read_gz(day_file(d)) if day_file(d).exists() else None
        if not j:
            continue
        rows += j.get("rows", 0)
        rows_open += j.get("rows_open", 0)
        skip.update(j.get("skip", {}))
        for m in j["markets"]:
            if m["end"] is None or not (W0.timestamp() <= m["end"] < W1.timestamp()):
                skip["end outside the window"] += 1
                continue
            if used_by_16(m):
                skip["used by screen #16"] += 1
                continue
            if len(m["tokens"]) != 2 or not m["cid"]:
                skip["tokens missing"] += 1
                continue
            if not decision_times(m):
                skip["no decision time"] += 1
                continue
            out[m["id"]] = m
    skip["_rows_listed"] = rows
    skip["_rows_listed_open"] = rows_open
    return out, skip


def decision_times(m: dict) -> list[int]:
    e = m["end"]
    first = -(-(e - FIRST) // H) * H
    lo = (m["start"] + MIN_AGE) if m.get("start") else first
    return [t for t in range(first, e - LAST + 1, H) if t >= lo]


# ---------- phase 2: midpoints ----------

def load_hist() -> tuple[dict, dict]:
    """{market id: (end, [YES midpoint or None at each decision time])}, and {market id: failed attempts}."""
    out, fails = {}, Counter()
    for r in batches("hist"):
        if r.get("ok"):
            out[r["id"]] = (r["e"], r["mids"])
        else:
            fails[r["id"]] += 1
    return out, {k: v for k, v in fails.items() if k not in out}


def phase_hist() -> None:
    def one(m):
        try:
            e = m["end"]
            h = c.get(f"{CLOB}/prices-history", market=m["tokens"][0], startTs=e - FIRST - H, endTs=e - LAST + 60,
                      fidelity=10).get("history", [])
            pts = sorted([int(q["t"]), float(q["p"])] for q in h)
            ts = [q[0] for q in pts]
            mids = []
            for t in decision_times(m):
                i = bisect.bisect_right(ts, t) - 1
                mids.append(round(pts[i][1], 4) if i >= 0 and t - ts[i] <= MAX_AGE_S else None)
            return {"id": m["id"], "ok": True, "e": e, "n": len(pts), "mids": mids}
        except Exception as ex:  # noqa: BLE001
            return {"id": m["id"], "ok": False, "err": repr(ex)[:120]}

    with ThreadPoolExecutor(32) as ex:
        while not out_of_time():
            list_done = done("list")
            mk, skip = load_markets()
            hist, fails = load_hist()
            todo = [m for m in mk.values() if m["id"] not in hist and fails.get(m["id"], 0) < MAX_TRIES]
            if not todo:
                if list_done:
                    mark("hist")
                    print(f"histories complete: ok {len(hist)}, failed {len(fails)}; markets {len(mk)}, "
                          f"skipped {dict(skip)}", flush=True)
                    return
                time.sleep(20)
                continue
            print(f"markets {len(mk)}; histories to fetch: {len(todo)}", flush=True)
            for i in range(0, len(todo), 800):
                if out_of_time():
                    break
                rows = list(ex.map(one, todo[i:i + 800]))
                write_gz(batch_name("hist"), rows)
                print(f"hist {i + len(rows)}/{len(todo)}, errors {sum(not r['ok'] for r in rows)}, "
                      f"{time.monotonic() - STARTED:.0f}s", flush=True)
    print("deadline: rerun to continue")


def no_mid(hm, k: int):
    y = hm[1][k] if hm is not None and k < len(hm[1]) else None
    return None if y is None else 1.0 - y


def needs_tape(m: dict, hist) -> bool:
    hm = hist.get(m["id"])
    if not hm or hm[0] != m["end"]:
        return False
    return any((x := no_mid(hm, k)) is not None and BAND[0] - EPS <= x <= BAND[1] + EPS for k in range(len(hm[1])))


# ---------- phase 3: taker tapes ----------

def evidence(rows, tss, t: int):
    """Latest ask of NO shown by a taker row in [t - 60 min, t]: BUY of NO at p, or SELL of YES at q (1 - q)."""
    i = bisect.bisect_right(tss, t) - 1
    while i >= 0 and tss[i] >= t - EVID_S:
        tok, sd, px, _, _ = rows[i]
        if tok == 1 and sd == "B":
            return px
        if tok == 0 and sd == "S":
            return 1.0 - px
        i -= 1
    return None


def per_hour(m: dict, rows: list) -> tuple[list, list]:
    """At each decision time: taker USD in the tape since end - 7 d - 1 h, and NO's evidenced ask (or None)."""
    rows = sorted(rows, key=lambda r: r[4])
    tss = [r[4] for r in rows]
    cum = [0.0]
    for r in rows:
        cum.append(cum[-1] + r[2] * r[3])
    usd, ask = [], []
    for t in decision_times(m):
        usd.append(round(cum[bisect.bisect_right(tss, t)], 2))
        ev = evidence(rows, tss, t)
        ask.append(None if ev is None else round(ev, 6))
    return usd, ask


def load_tapes() -> dict:
    return {r["id"]: r for r in batches("tapes")}


def phase_tapes() -> None:
    errf = WORK / "tape-errors.jsonl"

    def one(m):
        lo, hi = m["end"] - FIRST - H, m["end"] - LAST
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
            usd, ask = per_hour(m, rows)
            return {"id": m["id"], "complete": complete, "n": len(rows), "usd": usd, "ask": ask}
        except Exception as ex:  # noqa: BLE001
            c.append_jsonl(errf, {"id": m["id"], "err": repr(ex)[:120]})
            return None

    with ThreadPoolExecutor(16) as ex:
        while not out_of_time():
            hist_done = done("hist")
            mk, _ = load_markets()
            hist, _ = load_hist()
            errs = Counter(r["id"] for r in c.read_jsonl(errf)) if errf.exists() else Counter()
            have = set(load_tapes())
            todo = [m for m in mk.values() if needs_tape(m, hist) and m["id"] not in have
                    and errs.get(m["id"], 0) < MAX_TRIES]
            if not todo:
                if hist_done:
                    mark("tapes")
                    print(f"tapes complete: {len(have)} stored", flush=True)
                    return
                time.sleep(20)
                continue
            print(f"tapes to fetch: {len(todo)}", flush=True)
            ok = bad = 0
            for i in range(0, len(todo), 300):
                if out_of_time():
                    break
                got = [r for r in ex.map(one, todo[i:i + 300])]
                good = [r for r in got if r]
                if good:
                    write_gz(batch_name("tapes"), good)
                ok += len(good)
                bad += len(got) - len(good)
                print(f"tapes {ok} done, {bad} errors, {time.monotonic() - STARTED:.0f}s", flush=True)
    print("deadline: rerun to continue")


# ---------- phase 4: the replay ----------

def rate_of(m: dict) -> float:
    if m.get("feesEnabled") is False:
        return 0.0
    s = m.get("fee") if isinstance(m.get("fee"), dict) else jl(m.get("fee"))
    return float(s.get("rate") or 0.0) if isinstance(s, dict) else 0.0


def gamma_pay(m: dict):
    try:
        px = [float(v) for v in m["prices"]]
    except (TypeError, ValueError):
        px = []
    if len(px) == 2 and px[1] in (0.0, 0.5, 1.0) and abs(px[0] + px[1] - 1.0) < 1e-9:
        return px[1]
    return None


def clob_pay(m: dict):
    """NO's payout from CLOB markets/{conditionId} tokens[].winner, or None if no winner is shown."""
    try:
        j = c.get(f"{CLOB}/markets/{m['cid']}")
    except Exception:  # noqa: BLE001
        return None
    win = [str(t.get("token_id")) for t in (j.get("tokens") or []) if t.get("winner")]
    if len(win) != 1:
        return None
    if win[0] == str(m["tokens"][1]):
        return 1.0
    if win[0] == str(m["tokens"][0]):
        return 0.0
    return None


def decide(m: dict, hm, tp):
    for k, t in enumerate(decision_times(m)):
        x = no_mid(hm, k)
        if x is None or not (BAND[0] - EPS <= x <= BAND[1] + EPS):
            continue
        if tp["usd"][k] < MIN_TAKER_USD:
            continue
        ev = tp["ask"][k]
        if ev is None:
            continue
        a = round(max(ev, x + 0.005), 3)
        if BAND[0] - EPS <= a <= BAND[1] + EPS:
            ed = datetime.fromtimestamp(m["end"], timezone.utc)
            return {"market": m["id"], "event": m["event"], "cls": m["cls"], "end": m["end"], "t": t, "a": a,
                    "mid": round(x, 4), "ev": ev, "rate": rate_of(m), "is_closed": m.get("is_closed", True),
                    "closed": m["closed"] or m["end"], "age_d": round((t - m["start"]) / D, 2) if m["start"] else None,
                    "date": ed.strftime("%Y-%m-%d"), "q": m["q"][:120]}
    return None


def value(x: dict, price: float, rate: float) -> tuple[float, float, float]:
    sh = STAKE / price
    fee = sh * rate * price * (1 - price)
    cost = sh * price + fee
    pnl = sh * x["pay"] - cost
    return pnl, cost, pnl / cost


def cap_events(pos: list[dict]) -> tuple[list[dict], int]:
    out, n, dropped = [], Counter(), 0
    for x in sorted(pos, key=lambda x: (x["t"], x["market"])):
        if n[x["event"]] >= CAP_PER_EVENT:
            dropped += 1
            continue
        n[x["event"]] += 1
        out.append(x)
    return out, dropped


def apply_bank(pos: list[dict]) -> tuple[list[dict], dict]:
    out, open_, cut, skipped, peak = [], [], 0, 0, 0.0
    for x in sorted(pos, key=lambda x: (x["t"], x["market"])):
        open_ = [(cl, v) for cl, v in open_ if cl > x["t"]]
        free = BANK - sum(v for _, v in open_)
        pnl, cost, r = value(x, x["a"], x["rate"])
        if free <= 0.01:
            skipped += 1
            continue
        k = min(1.0, free / cost)
        cut += k < 1.0
        ps, _, rs = value(x, min(x["a"] + STRESS_ADD, 0.999), max(x["rate"], STRESS_RATE))
        _, _, r0 = value(x, x["mid"], 0.0)
        y = {**x, "k": k, "pnl": pnl * k, "cost": cost * k, "ret": r, "pnl_s": ps * k, "ret_s": rs, "ret_mid": r0}
        out.append(y)
        open_.append((x["closed"] if x["resolved"] else NEVER, cost * k))
        peak = max(peak, sum(v for _, v in open_))
    return out, {"cut_by_bank": cut, "skipped_bank_full": skipped, "peak_open_usd": round(peak, 2)}


def block(pos: list[dict], ndays: float) -> dict:
    if not pos:
        return {"n": 0}
    r = [x["ret"] for x in pos]
    m, t_event = c.clustered_t(r, [x["event"] for x in pos])
    _, t_day = c.clustered_t(r, [x["date"] for x in pos])
    _, t_pos = c.mean_t(r)
    ms, ts_event = c.clustered_t([x["ret_s"] for x in pos], [x["event"] for x in pos])
    m0, t0 = c.clustered_t([x["ret_mid"] for x in pos], [x["event"] for x in pos])
    by_ev, by_day = defaultdict(float), defaultdict(float)
    for x in pos:
        by_ev[x["event"]] += x["pnl"]
        by_day[x["date"]] += x["pnl"]
    pnl = sum(by_ev.values())
    best = max(by_ev, key=by_ev.get)
    best_d = max(by_day, key=by_day.get)
    rd = lambda v: round(v, 2) if v is not None else None  # noqa: E731
    return {"n": len(pos), "events": len(by_ev), "end_days": len(by_day),
            "win": round(sum(x["pay"] for x in pos) / len(pos), 4),
            "mean_entry": round(sum(x["a"] for x in pos) / len(pos), 4),
            "mean_no_mid": round(sum(x["mid"] for x in pos) / len(pos), 4),
            "net_per_usd": round(m, 5), "t_event": rd(t_event), "t_day": rd(t_day), "t_position": rd(t_pos),
            "net_stress_per_usd": round(ms, 5), "t_stress_event": rd(ts_event),
            "info_at_mid_no_fee": round(m0, 5), "t_mid_event": rd(t0),
            "staked_usd": round(sum(x["cost"] for x in pos), 1), "pnl_usd": round(pnl, 2),
            "pnl_stress_usd": round(sum(x["pnl_s"] for x in pos), 2),
            "monthly_pct_on_1000": round(pnl / BANK / ndays * 30 * 100, 2),
            "monthly_pct_wo_best_event": round((pnl - by_ev[best]) / BANK / ndays * 30 * 100, 2),
            "monthly_pct_wo_best_day": round((pnl - by_day[best_d]) / BANK / ndays * 30 * 100, 2),
            "best_event": best, "best_event_pnl": round(by_ev[best], 2),
            "best_day": best_d, "best_day_pnl": round(by_day[best_d], 2),
            "unresolved": sum(1 for x in pos if not x["resolved"]), "half_pay": sum(1 for x in pos if x["pay"] == 0.5),
            "result_from_clob": sum(1 for x in pos if x.get("pay_src") == "clob")}


def phase_sim() -> None:
    mk, skip = load_markets()
    hist, fails = load_hist()
    tapes = load_tapes()
    need, have, incomplete, raw = 0, 0, 0, []
    for m in mk.values():
        if not needs_tape(m, hist):
            continue
        need += 1
        tp = tapes.get(m["id"])
        if not tp or not tp.get("complete"):
            incomplete += 1
            continue
        have += 1
        p = decide(m, hist.get(m["id"]), tp)
        if p:
            raw.append(p)
    missing_hist = sum(1 for m in mk.values() if m["id"] not in hist)
    print(f"markets {len(mk)}, skipped {dict(skip)}; histories ok {len(hist)}, missing {missing_hist}; tapes needed "
          f"{need}, complete {have}, missing or incomplete {incomplete}", flush=True)
    # results: gamma first, then CLOB tokens[].winner (PROTOCOL "Data"); none -> a loss whose cash never comes back
    need_clob = [x for x in raw if gamma_pay(mk[x["market"]]) is None]
    with ThreadPoolExecutor(8) as ex:
        clob = dict(zip([x["market"] for x in need_clob], ex.map(lambda x: clob_pay(mk[x["market"]]), need_clob)))
    for x in raw:
        g = gamma_pay(mk[x["market"]])
        cp = clob.get(x["market"])
        x["pay"], x["resolved"], x["pay_src"] = ((g, True, "gamma") if g is not None else
                                                 (cp, True, "clob") if cp is not None else (0.0, False, "none"))
    capped, dropped_cap = cap_events(raw)
    pos, bk = apply_bank(capped)
    ndays = (W1 - W0).days
    cls_n = Counter(m["cls"] for m in mk.values())
    out = {"_design": {"window_end_dates": [c.iso(W0), c.iso(W1)], "band": BAND, "stake": STAKE, "bank": BANK,
                       "decisions": "end-7d..end-24h hourly, >= start+6h", "min_taker_usd": MIN_TAKER_USD,
                       "cap_per_event": CAP_PER_EVENT, "markets": len(mk), "markets_by_class": dict(cls_n),
                       "markets_open_today": sum(1 for m in mk.values() if not m.get("is_closed", True)),
                       "skipped": dict(skip), "histories_missing": missing_hist, "tapes_needed": need,
                       "tapes_complete": have, "tapes_missing_or_incomplete": incomplete,
                       "positions_before_cap": len(raw), "results_checked_on_clob": len(need_clob),
                       "dropped_by_event_cap": dropped_cap, **bk},
           "_protocol_hashes": c.read_jsonl(HERE / "protocol-hashes.jsonl"),
           "all": block(pos, ndays)}
    cuts = {f"class_{k}": [x for x in pos if x["cls"] == k] for k in ("mention", "deadline", "in-period")}
    cuts.update({
        "ask_0.50-0.70": [x for x in pos if x["a"] < 0.70], "ask_0.70-0.85": [x for x in pos if 0.70 <= x["a"] < 0.85],
        "ask_0.85-0.95": [x for x in pos if x["a"] >= 0.85],
        "hours_24-48": [x for x in pos if x["end"] - x["t"] <= 48 * H],
        "hours_48-96": [x for x in pos if 48 * H < x["end"] - x["t"] <= 96 * H],
        "hours_96-168": [x for x in pos if x["end"] - x["t"] > 96 * H],
        "age_<2d": [x for x in pos if x["age_d"] is not None and x["age_d"] < 2],
        "age_2-7d": [x for x in pos if x["age_d"] is not None and 2 <= x["age_d"] < 7],
        "age_7-30d": [x for x in pos if x["age_d"] is not None and 7 <= x["age_d"] < 30],
        "age_>=30d": [x for x in pos if x["age_d"] is not None and x["age_d"] >= 30],
        "first_half": [x for x in pos if x["end"] < HALF.timestamp()],
        "second_half": [x for x in pos if x["end"] >= HALF.timestamp()],
        "open_today": [x for x in pos if not x["is_closed"]],
    })
    for mo in ("2026-08", "2026-09", "2026-10", "2026-11"):
        cuts[f"month_{mo}"] = [x for x in pos if x["date"].startswith(mo)]
    for rt in sorted({x["rate"] for x in pos}):
        cuts[f"fee_rate_{rt}"] = [x for x in pos if x["rate"] == rt]
    out["cuts"] = {k: block(v, ndays) for k, v in cuts.items()}
    a = out["all"]
    void = (a.get("n", 0) < MIN_POS or (need and incomplete / need > 0.10)
            or (len(mk) and missing_hist / len(mk) > 0.10))
    t_min = min(a["t_event"], a["t_day"]) if a.get("t_event") is not None and a.get("t_day") is not None else None
    g1 = bool(a.get("n", 0) >= 2 and a["net_per_usd"] > 0 and t_min is not None and t_min >= BAR_T)
    g2 = bool(a.get("n", 0) >= 1 and a["net_stress_per_usd"] > 0)
    g3 = bool(a.get("n", 0) >= 1 and a["pnl_usd"] > 0)
    g4 = bool(a.get("n", 0) >= 1 and a["monthly_pct_on_1000"] >= 5.0 and a["monthly_pct_wo_best_event"] >= 2.5)
    out["_gate"] = {"bar_t": BAR_T, "t_min": t_min, "1_luck": g1, "2_stress_positive": g2, "3_beats_cash": g3,
                    "4_money": g4, "verdict": "VOID" if void else ("PASS-SCREEN" if g1 and g2 and g3 and g4 else "FAIL")}
    (HERE / "results.json").write_text(json.dumps(out, indent=1))
    write_gz(HERE / "positions.json.gz", pos)
    print("gate:", json.dumps(out["_gate"]))
    print("design:", json.dumps(out["_design"]))
    print("all:", json.dumps(a))
    for k, v in out["cuts"].items():
        print(f"  {k:16s}", json.dumps({kk: v.get(kk) for kk in ("n", "events", "win", "mean_entry", "net_per_usd",
                                                                  "t_event", "net_stress_per_usd", "info_at_mid_no_fee",
                                                                  "t_mid_event", "pnl_usd")}))


def phase_count() -> None:
    """Progress only (no prices, no outcomes): files and rows stored so far. Arg: seconds to keep printing."""
    end = time.monotonic() + float(sys.argv[2] if len(sys.argv) > 2 else 0)
    while True:
        lst = len(list((WORK / "list").glob("*.json.gz"))) if (WORK / "list").exists() else 0
        nh = len(list((WORK / "hist").glob("*.json.gz"))) if (WORK / "hist").exists() else 0
        nt = len(list((WORK / "tapes").glob("*.json.gz"))) if (WORK / "tapes").exists() else 0
        fin = [p for p in ("list", "hist", "tapes") if done(p)]
        print(time.strftime("%H:%M:%S"), f"list days {lst}, hist batches {nh}, tape batches {nt}, done {fin}",
              flush=True)
        if time.monotonic() >= end or len(fin) == 3:
            return
        time.sleep(60)


def phase_selftest() -> None:
    """The question rules on hand-written examples (no data)."""
    cases = [("Will Trump say \"Low Energy\" this week?", "mention"),
             ("Will China blockade Taiwan by June 30?", "deadline"),
             ("Israeli parliament dissolved by June 30?", "deadline"),
             ("Will GTA VI be released before 2027?", "deadline"),
             ("Will Trump meet with Elon Musk in June 2026?", "in-period"),
             ("Will Fannie Mae not IPO by June 30, 2026?", None),
             ("Will Bitcoin reach $150,000 by December 31?", None),
             ("Will NVIDIA be the largest company in the world by market cap on June 30?", None),
             ("Will Trump say \"Tariff\" 10+ times this week?", None),
             ("Will no company have an AI model hit 1500 on Chatbot Arena by June 30 2026?", None),
             ("Will the government shutdown end by the end of the year?", "deadline"),
             ("Will Zelenskyy be out as president by end of 2026?", "deadline"),
             ("Will Putin meet with Zelenskyy by June 30, 2026?", "deadline")]
    bad = 0
    for q, want in cases:
        m = {"question": q, "outcomes": '["Yes", "No"]', "negRisk": False, "endDate": "2026-06-30T00:00:00Z"}
        got, why = classify(m)
        bad += got != want
        print("OK " if got == want else "BAD", f"{q[:70]:70s} -> {got} ({why})")
    m = {"question": "Will X happen by July 31?", "outcomes": '["Yes", "No"]', "negRisk": False,
         "endDate": "2026-06-30T00:00:00Z"}
    bad += classify(m)[1] != "date inconsistent"
    print("OK " if classify(m)[1] == "date inconsistent" else "BAD", "date check", classify(m))
    # storage round trip and the per-hour tape summary on a made-up tape (no data)
    mm = {"end": 1_000_000 * H, "start": None}
    ts = decision_times(mm)
    rows = [[1, "B", 0.61, 1000.0, ts[0] - 30], [0, "S", 0.35, 10.0, ts[1] - 10], [0, "B", 0.40, 5.0, ts[1] - 5]]
    usd, ask = per_hour(mm, rows)
    ok = usd[0] == 610.0 and ask[0] == 0.61 and usd[1] == 615.5 and abs(ask[1] - 0.65) < 1e-9 and ask[2] is None
    bad += not ok
    print("OK " if ok else "BAD", "per_hour", usd[:3], ask[:3])
    print("selftest:", "all OK" if not bad else f"{bad} BAD")


if __name__ == "__main__":
    WORK.mkdir(parents=True, exist_ok=True)
    if sys.argv[1] not in ("count", "selftest"):
        print("PROTOCOL.md sha256", log_protocol(sys.argv[1]))
    {"list": phase_list, "hist": phase_hist, "tapes": phase_tapes, "sim": phase_sim, "count": phase_count,
     "selftest": phase_selftest}[sys.argv[1]]()
