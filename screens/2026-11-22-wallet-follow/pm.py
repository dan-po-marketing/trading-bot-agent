"""Shared fetchers for screen L1 (PROTOCOL.md). Keyless GETs only, results cached in one SQLite file so a rerun
after a crash continues where it stopped. Values are zlib-compressed JSON to keep the cache small."""
import sys, json, re, sqlite3, threading, zlib, pathlib, urllib.parse, datetime as dt

HERE = pathlib.Path(__file__).resolve().parent
sys.path.insert(0, str(HERE.parents[1]))
from lab import common as c  # noqa: E402

# Data API v2: 1,000 requests per 10 s per IP (docs.polymarket.com, Data API rate limits) -> 25/s, a quarter of it.
c.set_rate("data-api.polymarket.com", 25.0)
GAMMA = "https://gamma-api.polymarket.com/markets"     # capped at 4/s in lab/common.py (polymarket.md #18)
DATA = "https://data-api.polymarket.com/v2"


def ts(s: str) -> int:
    return int(dt.datetime.fromisoformat(s).replace(tzinfo=dt.timezone.utc).timestamp())


F_START, F_END = ts("2026-07-01T00:00:00"), ts("2026-09-30T23:59:59")
T_START, T_END = ts("2026-10-01T00:00:00"), ts("2026-11-07T23:59:59")
MARK_AT = ts("2026-11-22T00:00:00")
SEED_SAMPLE, SEED_CONTROL = 20261122, 20261123
EXCL = re.compile(r"updown|up-or-down", re.I)


def excluded(slug: str | None, title: str | None) -> bool:
    return bool(EXCL.search(slug or "")) or "up or down" in (title or "").lower()


class Cache:
    def __init__(self, path):
        self.db = sqlite3.connect(path, check_same_thread=False)
        self.db.execute("create table if not exists kv(k text primary key, v blob)")
        self.lock = threading.Lock()

    def get(self, k):
        with self.lock:
            r = self.db.execute("select v from kv where k=?", (k,)).fetchone()
        return json.loads(zlib.decompress(r[0])) if r else None

    def put(self, k, v):
        b = zlib.compress(json.dumps(v, separators=(",", ":")).encode(), 6)
        with self.lock:
            self.db.execute("insert or replace into kv values(?,?)", (k, b))
            self.db.commit()


def compact(r: dict) -> list:
    """One fill as [wallet, side, token, condition, size, price, ts, slug, event_slug, title]."""
    return [r["proxy_wallet"], r["side"], r["token_id"], r["condition_id"], r["size"], r["price"], r["timestamp"],
            r.get("slug") or "", r.get("event_slug") or "", (r.get("title") or "")[:80]]


def walk_trades(max_pages: int, **params):
    """All /v2/trades rows for one query, newest first. Returns (rows, complete). Re-sends the same filters on
    every page, as the docs require for feeds."""
    rows, cur = [], None
    for _ in range(max_pages):
        p = dict(params, limit=1000)
        if cur:
            p["cursor"] = cur
        j = c.get(f"{DATA}/trades", **p)
        rows += [compact(r) for r in j.get("data") or []]
        cur = (j.get("pagination") or {}).get("next_cursor")
        if not cur:
            return rows, True
    return rows, False


def market_min(x: dict) -> dict:
    ev = (x.get("events") or [{}])[0]
    fs = x.get("feeSchedule") or {}
    try:
        prices = [float(v) for v in json.loads(x.get("outcomePrices") or "[]")]
    except (ValueError, TypeError):
        prices = []
    return {"cid": x["conditionId"], "slug": x.get("slug") or "", "q": (x.get("question") or "")[:120],
            "end": x.get("endDate"), "closed_time": x.get("closedTime"), "closed": bool(x.get("closed")),
            "tokens": json.loads(x.get("clobTokenIds") or "[]"), "prices": prices,
            "fee_rate": float(fs.get("rate") or 0) if x.get("feesEnabled") else 0.0,
            "fee_exp": float(fs.get("exponent") or 1), "event": ev.get("slug") or x.get("slug") or x["conditionId"],
            "volume": x.get("volumeNum")}


def gamma_lookup(cache: Cache, cids: list[str], closed_only: bool = False) -> dict:
    """Markets by condition id, cached per id (None when Gamma has no such market). Gamma returns only open
    markets unless closed=true is sent, so both are asked; `closed_only` (formation: resolved by 09-30) asks only
    closed=true and caches under its own key. 100 ids per request: Gamma's page cap, and 150 answers HTTP 414."""
    pre, states = ("gmc:", ("true",)) if closed_only else ("gm:", ("true", "false"))
    out, todo = {}, []
    for cid in cids:
        v = cache.get(pre + cid)
        if v is not None:
            out[cid] = v or None
        else:
            todo.append(cid)
    for i in range(0, len(todo), 100):
        batch = todo[i:i + 100]
        found = {}
        for closed in states:
            q = urllib.parse.urlencode([("condition_ids", b) for b in batch] + [("closed", closed), ("limit", 100)])
            for x in c.get(f"{GAMMA}?{q}"):
                found[x["conditionId"]] = market_min(x)
        for cid in batch:
            cache.put(pre + cid, found.get(cid) or {})
            out[cid] = found.get(cid)
    return out


def parse_time(s) -> int | None:
    if not s:
        return None
    s = str(s).replace(" ", "T").replace("Z", "+00:00")
    if s.endswith("+00"):
        s += ":00"
    try:
        d = dt.datetime.fromisoformat(s)
    except ValueError:
        return None
    return int((d if d.tzinfo else d.replace(tzinfo=dt.timezone.utc)).timestamp())


def resolved_payout(m: dict | None, by: int) -> dict | None:
    """{token: payout} when the market closed by `by` with prices of 0, 0.5 or 1; else None."""
    if not m or not m.get("closed") or not m.get("tokens"):
        return None
    t = parse_time(m.get("closed_time"))
    if t is None or t > by or len(m["prices"]) != len(m["tokens"]):
        return None
    if any(p not in (0.0, 0.5, 1.0) for p in m["prices"]):
        return None
    return dict(zip(m["tokens"], m["prices"]))


def price_as_of(cache: Cache, token: str, at: int):
    """(price, observation time) of the latest observation at or before `at`, or None."""
    k = f"px:{token}:{at}"
    v = cache.get(k)
    if v is None:
        d = c.get(f"{DATA}/prices-history", token_id=token, as_of=at).get("data") or []
        v = [d[-1]["price"], d[-1]["timestamp"]] if d else []
        cache.put(k, v)
    return tuple(v) if v else None
