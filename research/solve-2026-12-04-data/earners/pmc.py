"""Cached, rate-capped GETs for Polymarket's keyless Data API v2 and Gamma.

Every successful response (and every permanent 4xx) is stored in one SQLite file keyed by the full URL, so a rerun
costs zero requests. Rate: at most 4 requests a second per host (the task's cap; Data API v2 publishes 1,000 req/10 s
overall and 300 req/10 s on /v2/trades, Gamma answered 429 at ~16 req/s per polymarket.md #18, so 4/s is well under
90% of every published limit). Retries: lab/common.py's tenacity wrapper (3 attempts, 2 s -> 30 s exponential) on
429, 5xx and network errors; other HTTP errors surface at once and are cached as {"_error": code}.
"""
from __future__ import annotations

import gzip
import http.client
import json
import os
import sqlite3
import sys
import threading
import time
import urllib.error
import urllib.parse
import urllib.request
import zlib
from pathlib import Path

# The lab clone: LAB_REPO, else agent/ three folders above this file (the Mac workspace), else that folder itself
# (this file inside the lab repo, at research/solve-2026-12-04-data/earners/).
_ROOT = Path(__file__).resolve().parents[3]
REPO = Path(os.environ.get("LAB_REPO") or (_ROOT / "agent" if (_ROOT / "agent" / "lab").is_dir() else _ROOT))
sys.path.insert(0, str(REPO))
from lab import common as c  # noqa: E402
from tenacity import retry, retry_if_exception_type, stop_after_attempt, wait_exponential  # noqa: E402

HERE = Path(__file__).resolve().parent
DATA = "https://data-api.polymarket.com/v2"
GAMMA = "https://gamma-api.polymarket.com"
c.set_rate("data-api.polymarket.com", 4.0)
c.set_rate("gamma-api.polymarket.com", 4.0)

_db = sqlite3.connect(HERE / "cache.sqlite", check_same_thread=False, timeout=60)
_db.execute("pragma journal_mode=wal")
_db.execute("create table if not exists kv(k text primary key, v blob, at real)")
_lock = threading.Lock()
STATS = {"hit": 0, "miss": 0, "err": 0}


def _cget(k):
    with _lock:
        r = _db.execute("select v from kv where k=?", (k,)).fetchone()
    return json.loads(zlib.decompress(r[0])) if r else None


def _cput(k, v):
    b = zlib.compress(json.dumps(v, separators=(",", ":")).encode(), 6)
    with _lock:
        _db.execute("insert or replace into kv values(?,?,?)", (k, b, time.time()))
        _db.commit()


class HTTPErr(Exception):
    def __init__(self, code, body):
        super().__init__(f"HTTP {code}")
        self.code, self.body = code, body


_tl = threading.local()


def _conn(host):
    d = getattr(_tl, "conns", None)
    if d is None:
        d = _tl.conns = {}
    if host not in d:
        d[host] = http.client.HTTPSConnection(host, timeout=45, context=c.CTX)
    return d[host]


@retry(retry=retry_if_exception_type(c.Transient), stop=stop_after_attempt(3),
       wait=wait_exponential(multiplier=2, min=2, max=30), reraise=True)
def _fetch(url):
    """One GET over a kept-alive per-thread connection (new TCP connects to Polymarket stalled 10-20 s on
    2026-12-03 evening, so connections are reused). Rate cap from lab/common.py's per-host limiter."""
    c._limiter(url).wait()
    pu = urllib.parse.urlparse(url)
    path = pu.path + ("?" + pu.query if pu.query else "")
    conn = _conn(pu.hostname)
    try:
        conn.request("GET", path, headers=c.HEADERS)
        r = conn.getresponse()
        raw = r.read()
    except (http.client.HTTPException, OSError) as e:
        conn.close()
        _tl.conns.pop(pu.hostname, None)
        raise c.Transient(f"{e!r} from {url}") from e
    if r.getheader("Content-Encoding") == "gzip":
        raw = gzip.decompress(raw)
    if r.status == 429 or r.status >= 500:
        raise c.Transient(f"HTTP {r.status} from {url}")
    if r.status >= 400:
        raise HTTPErr(r.status, raw.decode(errors="replace")[:300])
    return json.loads(raw)


def url_of(base: str, params) -> str:
    items = params if isinstance(params, list) else sorted((params or {}).items())
    return f"{base}?{urllib.parse.urlencode(items)}" if items else base


def get(base: str, params=None, refresh: bool = False, reduce=None):
    """Cached GET. Returns parsed JSON, or {"_error": code} for a permanent HTTP error.
    `reduce` (optional) shrinks a successful response before it is cached (and returned); the cache key carries
    the reducer's name so reduced and full copies never mix."""
    u = url_of(base, params)
    if reduce is not None:
        u = f"{u}#{reduce.__name__}"
    if not refresh:
        v = _cget(u)
        if v is not None:
            STATS["hit"] += 1
            return v
    STATS["miss"] += 1
    for attempt in range(4):
        try:
            v = _fetch(u.split("#")[0])
            if reduce is not None:
                v = reduce(v)
            break
        except HTTPErr as e:
            STATS["err"] += 1
            v = {"_error": e.code, "_body": e.body}
            break
        except c.Transient:
            # the tenacity wrapper already tried 3 times (2-30 s); one longer pause, then give up loudly
            if attempt == 3:
                raise
            time.sleep(15 * (attempt + 1))
    _cput(u, v)
    return v


def walk(base: str, params: dict, max_pages: int = 200, page_key: str = "data", reduce=None):
    """Follow pagination.next_cursor (Data API v2). Returns (rows, complete). Each page cached by its own URL."""
    rows, cur, p0 = [], None, dict(params)
    for _ in range(max_pages):
        p = dict(p0)
        if cur:
            p["cursor"] = cur
            p.pop("limit", None)   # limit applies on the first page only (polymarket.md #19)
        j = get(base, p, reduce=reduce)
        if isinstance(j, dict) and "_error" in j:
            return rows, False
        rows += (j.get(page_key) or []) if isinstance(j, dict) else j
        cur = ((j.get("pagination") or {}) if isinstance(j, dict) else {}).get("next_cursor")
        if not cur:
            return rows, True
    return rows, False


def short(w: str) -> str:
    """Public pseudonym only as its first 6 hex characters."""
    return (w or "")[2:8] if (w or "").startswith("0x") else (w or "")[:6]
