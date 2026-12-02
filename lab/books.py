"""Read the order-book record that lab/bookpull.py saved under lab/bookdata/ (Worker lab-bookrec, cloud/bookrec/).

Point-in-time rules (an experiment that breaks them is looking ahead):
- A snapshot's `ts` is the Worker's clock (whole seconds) when Polymarket's /books response arrived. Use a snapshot
  only at or after its ts. `book_ts` is Polymarket's time of the book's last change (ms); it can be up to 1 s after
  ts * 1000 because ts is truncated, and it can be hours old when nobody touched the book.
- The recorder aims at one snapshot per 5-minute slot. A slot without a snapshot is missing: never fill it from a
  later snapshot. as_of() returns the latest snapshot at or before t, and None when that one is older than max_age_s.
- Data exist only from the day recording started (2026-12-01 for set pm-updown): this is a forward record, not
  history. A market appears only from its first discovery (every 30 minutes) after Polymarket listed it.
- Set pm-updown records the Up token's book only. Down's book is its exact mirror: Down asks = 1 - Up bids and
  Down bids = 1 - Up asks, same sizes (cloud/bookrec/README.md has the evidence). `last` is the market's last trade
  price as Polymarket reports it, on whichever outcome traded last, so its side is unknown.
- bids and asks are the best 5 levels, best first, as [price, size] (size in shares).

    from lab import books
    meta = books.markets("pm-updown")                    # {market_id: {"ticker", "end_ts", "up_token", ...}}
    for snap in books.snapshots("pm-updown", "2026-12-02T00:00:00Z", "2026-12-02T06:00:00Z"):
        snap["ts"], snap["books"][market_id]["asks"][0]   # best ask [price, size] of Up
    books.as_of("pm-updown", "2026-12-02T03:00:00Z")      # latest snapshot at or before t, at most 600 s old
    books.coverage("pm-updown", "2026-12-02", "2026-12-03")   # share of 5-minute slots with a snapshot

Chunk files (immutable, written by lab/bookpull.py): lab/bookdata/<set>/<YYYY-MM-DD>/<first_ts>-<last_ts>.jsonl.gz,
one JSON line per snapshot: {"ts": <unix s>, "ids": [market ids present], "rows": [[id, book_ts, bids, asks, last]]}.
The first line of a chunk lists every market's row; each later line lists only the rows that differ from the last row
stored for that market in the chunk. A day may hold several chunks; they are merged by ts.
"""
from __future__ import annotations

import gzip
import heapq
import io
import json
import math
from datetime import datetime, timezone
from pathlib import Path

DATA = Path(__file__).resolve().parent / "bookdata"
STEP_S = 300
DAY = 86400


# ---------- time ----------

def to_ts(t) -> int | None:
    """ISO 8601 text, a datetime, or unix seconds/milliseconds to unix seconds (int). None stays None."""
    if t is None:
        return None
    if isinstance(t, datetime):
        return math.floor((t if t.tzinfo else t.replace(tzinfo=timezone.utc)).timestamp())
    if isinstance(t, (int, float)) or (isinstance(t, str) and t.strip().isdigit()):
        v = float(t)
        return math.floor(v / 1000 if v > 1e11 else v)
    s = str(t).strip().replace("Z", "+00:00").replace(" ", "T")
    d = datetime.fromisoformat(s)
    return math.floor((d if d.tzinfo else d.replace(tzinfo=timezone.utc)).timestamp())


def iso(ts: int) -> str:
    return datetime.fromtimestamp(ts, timezone.utc).strftime("%Y-%m-%dT%H:%M:%SZ")


def day_of(ts: int) -> str:
    return datetime.fromtimestamp(ts, timezone.utc).strftime("%Y-%m-%d")


# ---------- chunk format ----------

def encode(snaps: list[dict]) -> bytes:
    """Snapshots [{"ts": int, "rows": [[id, book_ts, bids, asks, last], ...]}] in ascending ts -> gzip bytes of a chunk.
    Deterministic (gzip mtime 0), so the same snapshots always give the same file."""
    last: dict[int, list] = {}
    buf = io.StringIO()
    prev = None
    for i, s in enumerate(snaps):
        ts = int(s["ts"])
        if prev is not None and ts <= prev:
            raise ValueError(f"snapshots must be in strictly ascending ts: {ts} after {prev}")
        prev = ts
        ids, changed = [], []
        for r in s["rows"]:
            mid = int(r[0])
            ids.append(mid)
            if i == 0 or last.get(mid) != r:
                changed.append(r)
                last[mid] = r
        buf.write(json.dumps({"ts": ts, "ids": ids, "rows": changed}, separators=(",", ":")) + "\n")
    raw = io.BytesIO()
    with gzip.GzipFile(fileobj=raw, mode="wb", mtime=0) as g:
        g.write(buf.getvalue().encode())
    return raw.getvalue()


def decode(data: bytes) -> list[dict]:
    """gzip bytes of a chunk -> [{"ts": int, "rows": [[id, book_ts, bids, asks, last], ...]}], every row rebuilt."""
    state: dict[int, list] = {}
    out = []
    for line in gzip.decompress(data).decode().splitlines():
        if not line.strip():
            continue
        rec = json.loads(line)
        for r in rec["rows"]:
            state[int(r[0])] = r
        missing = [i for i in rec["ids"] if i not in state]
        if missing:
            raise ValueError(f"corrupt chunk: ts {rec['ts']} lists markets {missing[:3]} with no stored row")
        out.append({"ts": int(rec["ts"]), "rows": [state[i] for i in rec["ids"]]})
    return out


def chunk_name(first_ts: int, last_ts: int) -> str:
    return f"{first_ts}-{last_ts}.jsonl.gz"


def chunks(set_id: str, start: int | None = None, end: int | None = None, root: Path | None = None):
    """[(first_ts, last_ts, path)] of a set's chunk files that may hold snapshots in [start, end], by first_ts."""
    base = (root or DATA) / set_id
    if not base.is_dir():
        return []
    out = []
    for day in base.iterdir():
        if not day.is_dir() or len(day.name) != 10:
            continue
        if (start is not None and day.name < day_of(start)) or (end is not None and day.name > day_of(end)):
            continue
        for f in day.glob("*.jsonl.gz"):
            a, _, b = f.name[:-len(".jsonl.gz")].partition("-")
            if not (a.isdigit() and b.isdigit()):
                continue
            a, b = int(a), int(b)
            if (start is not None and b < start) or (end is not None and a > end):
                continue
            out.append((a, b, f))
    return sorted(out)


def last_ts(set_id: str, root: Path | None = None) -> int | None:
    """Newest snapshot ts stored for a set, from the chunk file names alone (lab/bookpull.py's cursor)."""
    base = (root or DATA) / set_id
    if not base.is_dir():
        return None
    days = sorted((d for d in base.iterdir() if d.is_dir() and len(d.name) == 10), reverse=True)
    for d in days:
        ends = [int(f.name.split("-")[1].split(".")[0]) for f in d.glob("*.jsonl.gz")
                if f.name.split("-")[0].isdigit()]
        if ends:
            return max(ends)
    return None


def first_ts(set_id: str, root: Path | None = None) -> int | None:
    """Oldest snapshot ts stored for a set (the first chunk's first_ts), or None when nothing is stored."""
    c = chunks(set_id, root=root)
    return c[0][0] if c else None


def raw(set_id: str, start: int | None, end: int | None, root: Path | None = None):
    """Rebuilt raw snapshots in ascending ts with start <= ts <= end, merged across chunks, one per ts."""
    by_day: dict[str, list] = {}
    for a, b, f in chunks(set_id, start, end, root):
        by_day.setdefault(f.parent.name, []).append(f)
    for day in sorted(by_day):
        streams = [decode(f.read_bytes()) for f in by_day[day]]
        seen = None
        for s in heapq.merge(*streams, key=lambda x: x["ts"]):
            if s["ts"] == seen or (start is not None and s["ts"] < start) or (end is not None and s["ts"] > end):
                continue
            seen = s["ts"]
            yield s


# ---------- reader API ----------

def markets(set_id: str) -> dict:
    """{market_id (int): metadata} from lab/bookdata/<set>/markets.json: condition_id, up_token, down_token, ticker,
    title, end_ts, end_date, created_at, fee_schedule, first_seen, last_seen. Empty when absent."""
    try:
        doc = json.loads((DATA / set_id / "markets.json").read_text())
    except (OSError, ValueError):
        return {}
    return {int(m["id"]): m for m in doc.get("markets", [])}


def _book(row: list) -> dict:
    return {"book_ts": row[1], "bids": row[2], "asks": row[3], "last": row[4]}


def snapshots(set_id: str, start=None, end=None):
    """Snapshots with start <= ts <= end (either may be None), in time order:
    {"ts": ISO, "books": {market_id: {"book_ts", "bids": [[p, s], ...], "asks": [[p, s], ...], "last"}}}."""
    for s in raw(set_id, to_ts(start), to_ts(end)):
        yield {"ts": iso(s["ts"]), "books": {int(r[0]): _book(r) for r in s["rows"]}}


def as_of(set_id: str, t, max_age_s: int = 600):
    """The latest snapshot at or before t if it is at most max_age_s old at t, else None."""
    te = to_ts(t)
    last = None
    for s in raw(set_id, te - max_age_s, te):
        last = s
    if last is None:
        return None
    return {"ts": iso(last["ts"]), "books": {int(r[0]): _book(r) for r in last["rows"]}}


def slots_present(set_id: str, start, end, step_s: int = STEP_S, root: Path | None = None) -> tuple[int, int]:
    """(slots with at least one snapshot, slots expected) for the step_s slots starting in [start, end)."""
    s, e = to_ts(start), to_ts(end)
    first = -(-s // step_s) * step_s
    expected = max(0, -(-(e - first) // step_s)) if e > first else 0
    if not expected:
        return 0, 0
    last_slot = first + (expected - 1) * step_s
    have = {x["ts"] // step_s * step_s for x in raw(set_id, first, last_slot + step_s - 1, root)}
    return sum(1 for k in have if first <= k <= last_slot), expected


def coverage(set_id: str, start, end, step_s: int = STEP_S) -> float:
    """Share of the step_s slots starting in [start, end) that hold at least one snapshot (0.0 when none expected)."""
    present, expected = slots_present(set_id, start, end, step_s)
    return present / expected if expected else 0.0
