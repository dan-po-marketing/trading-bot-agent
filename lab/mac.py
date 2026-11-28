"""Read what the Mac fetcher (lab/macfetch.py) saved under lab/macdata/, point in time.

- Every record carries `fetched_at`, the Mac's clock when the response arrived. Use a record only at or after it.
- When the Mac slept there is no file for that slot. Treat the unit as missing; never fill it from a later file.
- Data exist only from the day an entry was added to lab/macfetch.json: this is a forward record, not history.

    from lab import mac
    for rec in mac.records("binance-options-mark", "2026-11-29T00:00:00Z"):
        rec["fetched_at"], rec["rows"]        # rows: the response, lists of objects restored
    mac.as_of("binance-options-ticker", "2026-11-30T12:00:00Z")
"""
from __future__ import annotations

import gzip
import json
from datetime import datetime, timezone
from pathlib import Path

DATA = Path(__file__).resolve().parent / "macdata"


def _iso(t) -> str:
    """Any ISO time to the fetcher's form, 2026-11-29T10:00:00Z, so strings compare in time order."""
    d = datetime.fromisoformat(str(t).replace("Z", "+00:00"))
    return (d if d.tzinfo else d.replace(tzinfo=timezone.utc)).astimezone(timezone.utc).strftime("%Y-%m-%dT%H:%M:%SZ")


def _rows(rec: dict):
    if rec.get("format") == "cols":
        cols = rec["data"]["cols"]
        return [dict(zip(cols, r)) for r in rec["data"]["rows"]]
    return rec["data"]


def records(entry_id: str, start=None, end=None):
    """Records of one entry in time order, with fetched_at in [start, end] (either may be None)."""
    s, e = (_iso(start) if start else None), (_iso(end) if end else None)
    base = DATA / entry_id
    if not base.is_dir():
        return
    for day in sorted(p for p in base.iterdir() if p.is_dir()):
        if (s and day.name < s[:10]) or (e and day.name > e[:10]):
            continue
        for f in sorted(day.glob("*.json.gz")):
            with gzip.open(f, "rt") as fh:
                rec = json.load(fh)
            if (s and rec["fetched_at"] < s) or (e and rec["fetched_at"] > e):
                continue
            rec["rows"] = _rows(rec)
            yield rec


def as_of(entry_id: str, t):
    """The latest record fetched at or before t, or None."""
    last = None
    for rec in records(entry_id, end=t):
        last = rec
    return last


def status() -> dict:
    """The fetcher's lab/macdata/status.json: per entry last_ok and last_error, refused entries, git errors."""
    try:
        return json.loads((DATA / "status.json").read_text())
    except (OSError, ValueError):
        return {}
