"""Pull the order-book record of the Cloudflare Worker lab-bookrec (cloud/bookrec/) into lab/bookdata/.

The Worker snapshots Polymarket order books every 5 minutes, 24/7, and keeps 30 days. This module copies them into
the repo, so experiments read them with lab/books.py long after the Worker deleted them. Sets (lab/bookrec.json):
pm-updown ("full": every snapshot holds every open market; coverage on 5-minute slots) and pm-stock-hit ("rotating":
every snapshot is one batch of at most 100 markets and carries `batch`; coverage on 30-minute slots).

    lab/tick.py:   bookpull.pull() -> {"ok", "skipped", "new_snapshots", "last_ts", "age_min", "coverage_24h", "error"}
                   bookpull.status() -> lab/bookdata/status.json
    by hand:       .venv/bin/python -I lab/bookpull.py [--dry-run]
                   .venv/bin/python -I lab/bookpull.py --reconcile [--days N] [--dry-run]

Config: lab/bookrec.json (validated at load). Key: env BOOKREC_KEY (GitHub secret; locally, the caller's env).
Without either, pull() returns {"ok": True, "skipped": "<why>"} and does nothing.

State = the chunk file names. A set's cursor is the newest ts in any chunk name, so a run that crashed, or ran twice,
fetches only what is newer and never writes a snapshot twice. Chunks are immutable: a run adds new files and never
rewrites one (a .tmp left by a crash is deleted and its snapshots fetched again). Files written:
    lab/bookdata/<set>/<YYYY-MM-DD>/<first_ts>-<last_ts>.jsonl.gz   snapshots of one UTC day (format: lab/books.py)
    lab/bookdata/<set>/markets.json                                 market metadata, one market per line
    lab/bookdata/status.json                                        per set: cursor, last pull, counts, coverage of
                                                                    24 h on the set's slots (from the first snapshot
                                                                    when the record is younger), median markets seen
                                                                    per slot

Reconcile compares the Worker's per-day counts (/stats) with the snapshots in the repo. A day where the Worker has more
is fetched again (only the missing snapshots, as a new chunk); a day where the repo has more is reported as an
anomaly and nothing is deleted.
"""
from __future__ import annotations

import argparse
import gzip
import http.client
import json
import os
import re
import ssl
import sys
import time
import urllib.error
import urllib.parse
import urllib.request
from pathlib import Path

sys.path.insert(0, str(Path(__file__).resolve().parent.parent))   # -I drops the script dir; we need `lab`
from lab import books  # noqa: E402

import certifi  # noqa: E402
from tenacity import retry, retry_if_exception_type, stop_after_attempt, wait_exponential  # noqa: E402

CONFIG = Path(__file__).resolve().parent / "bookrec.json"
KEY_ENV = "BOOKREC_KEY"
DAY = 86400
# The Worker is ours (Cloudflare Workers free plan: 100,000 requests a day per account, no per-second limit published).
# A run sends its requests one after another, at most max_pages_per_run export pages plus a few /markets and /stats
# pages; 4-5 runs a day use well under 1% of the daily allowance.
TIMEOUT_S = 30
HEADERS = {"User-Agent": "paper-lab-bookpull/1", "Accept": "application/json", "Accept-Encoding": "gzip"}
DEFAULTS = {"max_pages_per_run": 40, "max_seconds_per_run": 60}
SET_DEFAULTS = {"page_limit": 100}
KINDS = ("full", "rotating")
CTX = ssl.create_default_context(cafile=certifi.where())   # python.org Python ships without CA certs


class ConfigError(ValueError):
    pass


class Transient(Exception):
    """HTTP 429, 5xx or a network failure: retried."""


class Permanent(Exception):
    """Any other HTTP error (400, 401, 403, 404) or a malformed answer: surfaces at once."""


class _NoRedirect(urllib.request.HTTPRedirectHandler):
    def redirect_request(self, *a, **k):   # never follow a redirect: it would carry the Authorization header elsewhere
        return None


OPENER = urllib.request.build_opener(urllib.request.HTTPSHandler(context=CTX), _NoRedirect)


# ---------- config ----------

def load_config(path: Path | None = None) -> dict:
    """lab/bookrec.json, checked field by field. Raises ConfigError naming every bad field."""
    p = path or CONFIG
    try:
        raw = json.loads(p.read_text())
    except OSError as e:
        raise ConfigError(f"{p.name} unreadable: {e}") from None
    except ValueError as e:
        raise ConfigError(f"{p.name} is not valid JSON: {e}") from None
    if not isinstance(raw, dict):
        raise ConfigError(f"{p.name} must be a JSON object")
    cfg = {**DEFAULTS, **raw}
    errs = []

    def int_in(v, lo, hi) -> bool:
        return not isinstance(v, bool) and isinstance(v, int) and lo <= v <= hi

    if not isinstance(cfg.get("base_url"), str) or not re.fullmatch(r"https://[a-z0-9.-]+", cfg["base_url"]):
        errs.append("base_url: https://<host>, no path, query or trailing slash")
    for k, lo, hi in (("max_pages_per_run", 1, 500), ("max_seconds_per_run", 5, 600)):
        if not int_in(cfg.get(k), lo, hi):
            errs.append(f"{k}: an integer from {lo} to {hi}")
    sets = cfg.get("sets")
    if not isinstance(sets, dict) or not sets:
        errs.append('sets: an object of set id -> {"kind", "step_s", "target_coverage"}, e.g. "pm-updown"')
        sets = {}
    norm = {}
    for sid, sc in sets.items():
        where = f"sets.{sid}"
        if not re.fullmatch(r"[a-z0-9][a-z0-9-]{1,40}", sid):
            errs.append(f"{where}: id of 2-41 characters a-z, 0-9 and -")
        if not isinstance(sc, dict):
            errs.append(f"{where}: an object")
            continue
        sc = {**SET_DEFAULTS, **sc}
        if sc.get("kind") not in KINDS:
            errs.append(f"{where}.kind: one of {', '.join(KINDS)}")
        if not int_in(sc.get("step_s"), 60, 86400) or DAY % sc["step_s"]:
            errs.append(f"{where}.step_s: whole seconds from 60 to 86400 that divide 86400")
        tc = sc.get("target_coverage")
        if isinstance(tc, bool) or not isinstance(tc, (int, float)) or not 0 < tc <= 1:
            errs.append(f"{where}.target_coverage: a number above 0 and at most 1")
        if not int_in(sc.get("page_limit"), 1, 500):
            errs.append(f"{where}.page_limit: an integer from 1 to 500")
        norm[sid] = sc
    if errs:
        raise ConfigError(f"{p.name}: " + "; ".join(errs))
    cfg["sets"] = norm
    return cfg


# ---------- network ----------

@retry(retry=retry_if_exception_type(Transient), stop=stop_after_attempt(3),
       wait=wait_exponential(multiplier=2, min=2, max=30), reraise=True)
def _get(base: str, path: str, params: dict, key: str) -> dict:
    """GET JSON from the Worker. Errors name the path and params only, never the key."""
    url = f"{base}{path}?{urllib.parse.urlencode(params)}"
    req = urllib.request.Request(url, headers={**HEADERS, "Authorization": f"Bearer {key}"})
    try:
        with OPENER.open(req, timeout=TIMEOUT_S) as r:
            body = r.read()
            if r.headers.get("Content-Encoding") == "gzip":
                body = gzip.decompress(body)
    except urllib.error.HTTPError as e:
        msg = f"HTTP {e.code} from {path}: {e.read(200).decode(errors='replace')}"
        if e.code == 429 or e.code >= 500:
            raise Transient(msg) from None
        raise Permanent(msg) from None
    except (urllib.error.URLError, http.client.HTTPException, OSError) as e:
        raise Transient(f"{type(e).__name__} from {path}: {e}"[:300]) from None
    try:
        return json.loads(body)
    except ValueError:
        raise Permanent(f"{path} answered non-JSON: {body[:120]!r}") from None


def _snaps(j: dict) -> list[dict]:
    """The snapshots of one /export page, checked: [{"ts": int, "rows": [[id, book_ts, bids, asks, last], ...]}]."""
    if not isinstance(j, dict) or not isinstance(j.get("snaps"), list) or "next_after" not in j:
        raise Permanent("/export answered without snaps/next_after")
    out = []
    for s in j["snaps"]:
        rows = s.get("rows") if isinstance(s, dict) else None
        batch = s.get("batch") if isinstance(s, dict) else None
        if (not isinstance(s.get("ts"), int) or not isinstance(rows, list)
                or not all(isinstance(r, list) and len(r) == 5 and isinstance(r[0], int) for r in rows)
                or (batch is not None and (not isinstance(batch, dict) or not isinstance(batch.get("ids"), list)))):
            raise Permanent(f"/export returned a malformed snapshot near ts {s.get('ts') if isinstance(s, dict) else '?'}")
        out.append({"ts": s["ts"], "rows": rows, **({"batch": batch} if batch is not None else {})})
    return out


# ---------- files ----------

def _atomic(path: Path, data: bytes) -> None:
    path.parent.mkdir(parents=True, exist_ok=True)
    tmp = path.with_name(path.name + ".tmp")
    tmp.write_bytes(data)
    os.replace(tmp, path)


def _write_chunk(set_id: str, snaps: list[dict], dry: bool, plan: list) -> int:
    """Write snapshots of one UTC day as a new chunk. Returns the number written (0 if the file already exists)."""
    if not snaps:
        return 0
    first, last = snaps[0]["ts"], snaps[-1]["ts"]
    day = books.day_of(first)
    if books.day_of(last) != day:
        raise ValueError(f"chunk {first}-{last} spans two UTC days")
    path = books.DATA / set_id / day / books.chunk_name(first, last)
    if path.exists():
        return 0
    plan.append(f"{'would write' if dry else 'wrote'} {path.relative_to(books.DATA.parent.parent)} ({len(snaps)} snapshots)")
    if not dry:
        _atomic(path, books.encode(snaps))
    return len(snaps)


def _markets_path(set_id: str) -> Path:
    return books.DATA / set_id / "markets.json"


def _read_markets(set_id: str) -> dict[int, dict]:
    try:
        return {int(m["id"]): m for m in json.loads(_markets_path(set_id).read_text()).get("markets", [])}
    except (OSError, ValueError):
        return {}


def _write_markets(set_id: str, known: dict[int, dict]) -> None:
    lines = ",\n".join(json.dumps(known[i], separators=(",", ":"), ensure_ascii=False) for i in sorted(known))
    _atomic(_markets_path(set_id), (f'{{"set": {json.dumps(set_id)}, "markets": [\n{lines}\n]}}\n').encode())


def status() -> dict:
    """lab/bookdata/status.json: per set cursor, last pull, snapshots written, 24 h coverage and target ({} if absent)."""
    try:
        return json.loads((books.DATA / "status.json").read_text())
    except (OSError, ValueError):
        return {}


def _window_24h(set_id: str, step_s: int, now: float) -> tuple[int, int] | None:
    """The completed step_s slots of the last 24 h, from the set's first snapshot's slot when the record is younger:
    (start, end), or None when the set has no snapshot."""
    first = books.first_ts(set_id)
    if first is None:
        return None
    end = int(now) // step_s * step_s
    return max(end - DAY, first // step_s * step_s), end


def _coverage_24h(set_id: str, step_s: int, now: float) -> float:
    """Share of the completed step_s slots of the last 24 h that hold a snapshot in the repo (for a rotating set: a
    batch). A record younger than 24 h is measured from its first snapshot's slot, so a new set is not shown as mostly
    missing. 0.0 when the set has no snapshot; 1.0 when its first snapshot is in the current, still open slot."""
    w = _window_24h(set_id, step_s, now)
    if w is None:
        return 0.0
    present, expected = books.slots_present(set_id, w[0], w[1], step_s)
    return round(present / expected, 4) if expected else 1.0


def _markets_median_24h(set_id: str, step_s: int, now: float) -> float | None:
    """Median number of distinct markets with a book per step_s slot over the same window (0 for an empty slot)."""
    w = _window_24h(set_id, step_s, now)
    counts = books.markets_per_slot(set_id, w[0], w[1], step_s) if w else []
    if not counts:
        return None
    s, n = sorted(counts), len(counts)
    return float(s[n // 2]) if n % 2 else (s[n // 2 - 1] + s[n // 2]) / 2


# ---------- pull ----------

def _update_markets(cfg: dict, set_id: str, key: str, referenced: set, now: float, dry: bool, plan: list) -> int:
    """Fetch /markets rows that are new, still active (end within a day) or referenced by new snapshots."""
    known = _read_markets(set_id)
    since = [max(known, default=0)]
    active = [i for i, m in known.items() if (m.get("end_ts") or 0) >= now - DAY]
    if active:
        since.append(min(active) - 1)
    missing = [i for i in referenced if i not in known]
    if missing:
        since.append(min(missing) - 1)
    after = max(0, min(since))
    fetched: dict[int, dict] = {}
    for _ in range(100):
        j = _get(cfg["base_url"], "/markets", {"set": set_id, "since_id": after}, key)
        if not isinstance(j, dict) or not isinstance(j.get("markets"), list):
            raise Permanent("/markets answered without a markets list")
        for m in j["markets"]:
            fetched[int(m["id"])] = m
        if j.get("next_since_id") is None:
            break
        after = j["next_since_id"]
    changed = {i: m for i, m in fetched.items() if known.get(i) != m}
    if changed:
        plan.append(f"{'would update' if dry else 'updated'} {set_id}/markets.json: {len(changed)} new or changed")
        if not dry:
            known.update(changed)
            _write_markets(set_id, known)
    gone = [i for i in referenced if i not in known and i not in fetched]
    if gone:
        plan.append(f"warning: {len(gone)} market ids in snapshots have no /markets row, e.g. {gone[:3]}")
    return len(changed)


def _pull_set(cfg: dict, set_id: str, key: str, dry: bool, deadline: float, plan: list) -> dict:
    base = books.DATA / set_id
    if not dry and base.is_dir():
        for tmp in base.rglob("*.tmp"):   # a run cut mid-write; its snapshots are fetched again
            tmp.unlink()
    cursor = books.last_ts(set_id) or 0
    after, written, pages, caught_up = cursor, 0, 0, False
    buf: list[dict] = []
    referenced: set[int] = set()
    errors = []
    try:
        while pages < cfg["max_pages_per_run"] and time.monotonic() < deadline:
            j = _get(cfg["base_url"], "/export",
                     {"set": set_id, "after": after, "limit": cfg["sets"][set_id]["page_limit"]}, key)
            pages += 1
            page = _snaps(j)
            for s in page:
                if s["ts"] <= after:          # the Worker answers ts > after; never store a ts twice
                    continue
                if buf and books.day_of(s["ts"]) != books.day_of(buf[0]["ts"]):
                    written += _write_chunk(set_id, buf, dry, plan)
                    buf = []
                buf.append(s)
                after = s["ts"]
                referenced.update(r[0] for r in s["rows"])
            if j["next_after"] is None or not page:
                caught_up = True
                break
    except Exception as e:  # noqa: BLE001  (keep what arrived before the failure, then report it)
        errors.append(f"export: {type(e).__name__}: {e}")
    written += _write_chunk(set_id, buf, dry, plan)
    changed = 0
    try:
        changed = _update_markets(cfg, set_id, key, referenced, time.time(), dry, plan)
    except Exception as e:  # noqa: BLE001
        errors.append(f"markets: {type(e).__name__}: {e}")
    return {"written": written, "pages": pages, "caught_up": caught_up, "markets_changed": changed,
            "cursor": after if dry else (books.last_ts(set_id) or 0), "error": "; ".join(errors)[:300] or None}


def _local(cfg: dict, now: float) -> dict:
    """last_ts, age_min and coverage_24h from the repo files alone (oldest set wins when there are several)."""
    lasts = [books.last_ts(s) for s in cfg["sets"]]
    covs = [_coverage_24h(s, sc["step_s"], now) for s, sc in cfg["sets"].items()]
    known = [x for x in lasts if x is not None]
    if not known or len(known) < len(lasts):
        last = None
    else:
        last = min(known)
    return {"last_ts": books.iso(last) if last else None,
            "age_min": round((now - last) / 60, 1) if last else None,
            "coverage_24h": min(covs) if covs else None}


def pull(dry: bool = False) -> dict:
    """Fetch new snapshots and markets of every configured set. Never raises: failures come back as ok False."""
    out = {"ok": True, "skipped": None, "new_snapshots": 0, "last_ts": None, "age_min": None,
           "coverage_24h": None, "error": None}
    try:
        if not CONFIG.exists():
            out["skipped"] = "lab/bookrec.json is missing"
            return out
        cfg = load_config()
        key = os.environ.get(KEY_ENV, "").strip()
        now = time.time()
        if not key:
            out["skipped"] = f"{KEY_ENV} is not set in the environment"   # tick.py matches "BOOKREC_KEY is not set"
            out.update(_local(cfg, now))
            return out
        deadline = time.monotonic() + cfg["max_seconds_per_run"]
        old = status()
        sets_st = dict(old.get("sets", {}))
        errors, plan = [], []
        for set_id, sc in cfg["sets"].items():
            prev = sets_st.get(set_id, {})
            try:
                r = _pull_set(cfg, set_id, key, dry, deadline, plan)
            except Exception as e:  # noqa: BLE001  (one set's failure must not stop the others)
                r = {"written": 0, "caught_up": False, "cursor": books.last_ts(set_id) or 0,
                     "error": f"{type(e).__name__}: {e}"}
            err = f"{set_id}: {r['error']}"[:300] if r.get("error") else None
            if err:
                errors.append(err)
            out["new_snapshots"] += r["written"]
            cur = r["cursor"]
            sets_st[set_id] = {
                "cursor": cur, "cursor_iso": books.iso(cur) if cur else None, "last_pull": books.iso(int(now)),
                "snapshots_written": r["written"], "snapshots_total": int(prev.get("snapshots_total", 0)) + r["written"],
                "caught_up": r["caught_up"], "kind": sc["kind"], "step_s": sc["step_s"],
                "coverage_24h": _coverage_24h(set_id, sc["step_s"], now), "target_coverage": sc["target_coverage"],
                "markets_per_slot_median_24h": _markets_median_24h(set_id, sc["step_s"], now), "last_error": err}
        out.update(_local(cfg, now))
        if errors:
            out.update(ok=False, error="; ".join(errors)[:500])
        if dry:
            for line in plan or ["nothing new"]:
                print(line)
        else:
            _atomic(books.DATA / "status.json", (json.dumps(
                {"updated": books.iso(int(now)), "sets": sets_st}, indent=1, ensure_ascii=False) + "\n").encode())
    except Exception as e:  # noqa: BLE001  (tick.py must never see an exception from here)
        out.update(ok=False, error=f"{type(e).__name__}: {e}"[:500])
    return out


# ---------- reconcile ----------

def _refetch_day(cfg: dict, set_id: str, key: str, d0: int, have: set, cursor: int, dry: bool, plan: list):
    """Fetch the snapshots of UTC day [d0, d0 + 1 day) that the repo lacks, up to the cursor. Returns (written, newer)."""
    gap, newer, after = [], 0, d0 - 1
    for _ in range(cfg["max_pages_per_run"]):
        j = _get(cfg["base_url"], "/export",
                 {"set": set_id, "after": after, "limit": cfg["sets"][set_id]["page_limit"]}, key)
        page = _snaps(j)
        for s in page:
            if s["ts"] >= d0 + DAY:
                break
            if s["ts"] > cursor:
                newer += 1
            elif s["ts"] not in have:
                gap.append(s)
        if j["next_after"] is None or not page or page[-1]["ts"] >= d0 + DAY:
            break
        after = j["next_after"]
    return _write_chunk(set_id, gap, dry, plan), newer


def reconcile(days: int = 7, dry: bool = False) -> dict:
    """Pull, then compare the Worker's per-day snapshot counts with the repo's for the last `days` UTC days."""
    res = pull(dry=dry)
    rep = {"ok": res["ok"] and not res["skipped"], "pull": res, "sets": {}}
    if not rep["ok"]:
        rep["error"] = res["error"] or res["skipped"]
        return rep
    cfg = load_config()
    key = os.environ[KEY_ENV].strip()
    today = int(time.time()) // DAY
    plan: list[str] = []
    for set_id in cfg["sets"]:
        st = _get(cfg["base_url"], "/stats", {"set": set_id, "days": days}, key)
        worker = {d["day"]: d for d in st.get("days", [])}
        cursor = books.last_ts(set_id) or 0
        rows = []
        for k in range(today - days + 1, today + 1):
            d0 = k * DAY
            day = books.day_of(d0)
            w = worker.get(day, {"snaps": 0, "errors": 0})
            have = {s["ts"] for s in books.raw(set_id, d0, d0 + DAY - 1)}
            if not w["snaps"] and not have and not w.get("errors"):
                continue
            row = {"day": day, "worker": w["snaps"], "repo": len(have), "errors": w.get("errors", 0), "action": "ok"}
            if w["snaps"] > len(have):
                got, newer = _refetch_day(cfg, set_id, key, d0, have, cursor, dry, plan)
                row.update(fetched=got, newer_than_cursor=newer)
                left = w["snaps"] - len(have) - got - newer
                if left > 0:
                    row["action"] = f"mismatch: {left} snapshots on the Worker could not be fetched"
                    rep["ok"] = False
                elif got:
                    row["action"] = "would fetch" if dry else "fetched"
                else:
                    row["action"] = "ok (newer snapshots wait for the next pull)"
            elif len(have) > w["snaps"]:
                row["action"] = "anomaly: the repo has more than the Worker (reported, nothing deleted)"
                rep["ok"] = False
            rows.append(row)
        rep["sets"][set_id] = rows
    rep["plan"] = plan
    return rep


def main(argv: list[str]) -> int:
    ap = argparse.ArgumentParser(description="Pull lab-bookrec order-book snapshots into lab/bookdata/")
    ap.add_argument("--dry-run", action="store_true", help="fetch and show what would be written; write nothing")
    ap.add_argument("--reconcile", action="store_true", help="compare per-day counts with the Worker and fill gaps")
    ap.add_argument("--days", type=int, default=7, help="days back for --reconcile (1-31)")
    a = ap.parse_args(argv)
    if not 1 <= a.days <= 31:
        ap.error("--days must be 1-31")
    r = reconcile(a.days, a.dry_run) if a.reconcile else pull(a.dry_run)
    print(json.dumps(r, indent=1))
    return 0 if r["ok"] else 1


if __name__ == "__main__":
    sys.exit(main(sys.argv[1:]))
