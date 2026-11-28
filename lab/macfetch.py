"""Mac fetcher: keyless public market data fetched from Daniel's Mac, for sources that block GitHub's US runners.

Charter hard rule 2; the plan is `reports/proposal-mac-fetch-20261122.md`. GET requests only: no keys, no accounts.

Safety: `lab/macfetch_install.sh` installs this file as a fixed copy outside the repo, with its own clone and venv.
So the job never runs code the lab pushes. From its clone it reads only the request list `lab/macfetch.json`, which
the director edits, and it checks every entry against the rules below before any request.

Each run (launchd `com.endless.tradingbot.macfetch`, every 30 minutes while the Mac is awake):
1. rebase the clone on origin/main, so new entries take effect;
2. fetch every valid entry whose current slot has no file yet. The slot's file is the state: a crashed or repeated
   run never fetches a slot twice;
3. write `lab/macdata/<id>/<YYYY-MM-DD>/<HHMM>.json.gz` (slot start, UTC) and `lab/macdata/status.json`;
4. commit only `lab/macdata` and push. A failed push is retried on the next run.

By hand: MACFETCH_REPO=<clone> <venv>/bin/python -I macfetch.py [--dry-run]
"""
from __future__ import annotations

import gzip
import json
import os
import re
import ssl
import subprocess
import sys
import time
import urllib.error
import urllib.parse
import urllib.request
from datetime import datetime, timezone
from pathlib import Path

import certifi
from tenacity import retry, retry_if_exception_type, stop_after_attempt, wait_exponential

# Only sources that answer the Mac (Ukrainian IP) but block GitHub's US runners: Binance answers HTTP 451 from US IPs
# (~/agent-hub/platforms/binance.md), Bybit 403 (lab/CHARTER.md, rule 2). Adding a domain takes a code change and a
# reinstall by a session, never just a list edit.
ALLOWED_DOMAINS = ("binance.com", "bybit.com")
# Own pace: at most one request every 2 s per host, at most 40 requests a run.
# - Binance options: REQUEST_WEIGHT 400 a minute per IP (eapi/v1/exchangeInfo "rateLimits", read 2026-11-29). At this
#   pace and weight 5 per call, a run uses at most 150 a minute. The run stops calling a Binance host once its
#   x-mbx-used-weight-1m header passes 90% of that limit.
# - Bybit v5 public data: 600 requests per 5 s per IP (bybit-exchange.github.io/docs/v5/rate-limit, not re-checked).
MIN_GAP_S = 2.0
MAX_REQUESTS_PER_RUN = 40
BINANCE_WEIGHT_STOP = 360
MAX_BYTES = 8_000_000
BAD_PARAM = re.compile(r"key|sign|token|secret|timestamp|recvwindow|password|auth", re.I)
ID = re.compile(r"^[a-z0-9][a-z0-9-]{1,48}$")
HEADERS = {"User-Agent": "paper-lab-macfetch/1", "Accept": "application/json", "Accept-Encoding": "gzip"}
BLOCK_HOST_CODES = ("HTTP 403", "HTTP 418", "HTTP 429", "HTTP 451")


class Transient(Exception):
    pass


class Permanent(Exception):
    pass


class _NoRedirect(urllib.request.HTTPRedirectHandler):
    def redirect_request(self, *a, **k):   # a redirect becomes an HTTPError: the fetcher never follows one
        return None


OPENER = urllib.request.build_opener(urllib.request.HTTPSHandler(context=ssl.create_default_context(
    cafile=certifi.where())), _NoRedirect)
_last_call: dict[str, float] = {}


def utc(t: float) -> str:
    return datetime.fromtimestamp(t, timezone.utc).strftime("%Y-%m-%dT%H:%M:%SZ")


def refusal(e, seen: set) -> str | None:
    """Why an entry of lab/macfetch.json is refused, or None when it is valid."""
    if not isinstance(e, dict):
        return "not an object"
    if not isinstance(e.get("id"), str) or not ID.match(e["id"]):
        return "id: 2-49 characters of a-z, 0-9 and -"
    if e["id"] in seen:
        return "duplicate id"
    if not isinstance(e.get("for"), str) or not e["for"].strip():
        return "'for' must say who needs the data"
    u = urllib.parse.urlsplit(e.get("url") or "")
    if u.scheme != "https" or u.query or u.fragment or u.username or u.password or u.port not in (None, 443):
        return "url: plain https, no query (use params), no user, no port"
    host = (u.hostname or "").lower()
    if not any(host == d or host.endswith("." + d) for d in ALLOWED_DOMAINS):
        return f"host {host} is outside the fetcher's domains {', '.join(ALLOWED_DOMAINS)}"
    p = e.get("params", {})
    if not isinstance(p, dict) or not all(isinstance(k, str) and isinstance(v, (str, int, float)) and
                                          not isinstance(v, bool) for k, v in p.items()):
        return "params: names mapped to strings or numbers"
    if any(BAD_PARAM.search(k) for k in p):
        return "params look like credentials or request signing"
    m = e.get("every_min")
    if isinstance(m, bool) or not isinstance(m, int) or not 30 <= m <= 1440 or 1440 % m:
        return "every_min: a divisor of 1440 from 30 to 1440"
    if e.get("experiment") is not None and not re.fullmatch(r"E\d+", str(e["experiment"])):
        return "experiment: an id such as E7"
    return None


@retry(retry=retry_if_exception_type(Transient), stop=stop_after_attempt(3),
       wait=wait_exponential(multiplier=2, min=2, max=30), reraise=True)
def fetch(url: str) -> tuple[bytes, dict]:
    host = urllib.parse.urlsplit(url).hostname or ""
    wait = MIN_GAP_S - (time.monotonic() - _last_call.get(host, -1e9))
    if wait > 0:
        time.sleep(wait)
    _last_call[host] = time.monotonic()
    try:
        with OPENER.open(urllib.request.Request(url, headers=HEADERS, method="GET"), timeout=30) as r:
            body = r.read(MAX_BYTES + 1)
            hdr = {k.lower(): v for k, v in r.headers.items()}
    except urllib.error.HTTPError as x:
        msg = f"HTTP {x.code}"
        if x.code == 429 or x.code >= 500:
            raise Transient(msg) from x
        raise Permanent(f"{msg}: {x.read(300).decode(errors='replace')}") from x
    except (urllib.error.URLError, TimeoutError, ConnectionError) as x:
        raise Transient(str(x)) from x
    if len(body) > MAX_BYTES:
        raise Permanent(f"response over {MAX_BYTES} bytes")
    if hdr.get("content-encoding") == "gzip":
        body = gzip.decompress(body)
    return body, hdr


def compact(data) -> tuple[str, object]:
    """A list of objects with identical keys is stored as columns and rows (lab/mac.py restores it); else as is."""
    if isinstance(data, list) and data and all(isinstance(r, dict) for r in data):
        cols = list(data[0])
        if all(list(r) == cols for r in data):
            return "cols", {"cols": cols, "rows": [[r[k] for k in cols] for r in data]}
    return "raw", data


def git(repo: Path, *a: str) -> subprocess.CompletedProcess:
    return subprocess.run(["git", "-C", str(repo), "-c", "user.name=mac-fetch",
                           "-c", "user.email=mac-fetch@users.noreply.github.com", *a],
                          capture_output=True, text=True, timeout=180)


def sync(repo: Path) -> str | None:
    """Rebase the clone on origin/main. Returns what failed, or None."""
    r = git(repo, "fetch", "-q", "origin", "main")
    if r.returncode:
        return "git fetch: " + r.stderr.strip()[:200]
    r = git(repo, "rebase", "-q", "origin/main")
    if r.returncode:
        git(repo, "rebase", "--abort")
        return "git rebase: " + r.stderr.strip()[:200]
    return None


def commit(repo: Path, msg: str) -> bool:
    git(repo, "add", "-A", "--", "lab/macdata")
    if git(repo, "diff", "--cached", "--quiet").returncode == 0:
        return False
    return git(repo, "commit", "-q", "-m", msg).returncode == 0


def push(repo: Path) -> str | None:
    r = None
    for _ in range(2):
        r = git(repo, "push", "-q", "origin", "HEAD:main")
        if r.returncode == 0:
            return None
        if (e := sync(repo)):
            return e
    return "git push: " + r.stderr.strip()[:200]


def main() -> int:
    dry = "--dry-run" in sys.argv[1:]
    if not os.environ.get("MACFETCH_REPO"):
        print("MACFETCH_REPO is not set: it must point to the fetcher's own clone of the lab repo", file=sys.stderr)
        return 2
    repo = Path(os.environ["MACFETCH_REPO"]).expanduser()
    if not (repo / ".git").exists():
        print(f"MACFETCH_REPO={repo} is not a git clone", file=sys.stderr)
        return 2
    wall0, mono0 = time.time(), time.monotonic()
    print(f"start {utc(wall0)} pid {os.getpid()} by {os.environ.get('XPC_SERVICE_NAME', '0') if os.environ.get('XPC_SERVICE_NAME', '0') != '0' else 'hand'}"
          f"{' (dry run)' if dry else ''}", flush=True)
    out = repo / "lab" / "macdata"
    errors: list[str] = []
    if not dry:
        for tmp in out.rglob("*.tmp"):        # a run cut mid-write leaves only these; the slot is fetched again
            tmp.unlink()
        commit(repo, f"macfetch: files left by an interrupted run, {utc(wall0)}")
        if (e := sync(repo)):
            errors.append(e)
    try:
        spec = json.loads((repo / "lab" / "macfetch.json").read_text())
        listed = spec.get("entries", []) if isinstance(spec, dict) else []
    except (OSError, ValueError) as x:
        listed = []
        errors.append(f"lab/macfetch.json unreadable: {x}"[:300])
    status_path = out / "status.json"
    try:
        old = json.loads(status_path.read_text())
    except (OSError, ValueError):
        old = {}
    per = {k: dict(v) for k, v in old.get("entries", {}).items()}
    refused, seen, entries = {}, set(), []
    for e in listed:
        why = refusal(e, seen)
        if why:
            refused[str(e.get("id") if isinstance(e, dict) else e)[:60]] = why
        else:
            seen.add(e["id"])
            entries.append(e)
    blocked: set[str] = set()
    calls = files = 0
    for e in entries:
        st = per.setdefault(e["id"], {})
        host = urllib.parse.urlsplit(e["url"]).hostname
        step = e["every_min"] * 60
        slot = int(time.time() // step) * step
        path = out / e["id"] / time.strftime("%Y-%m-%d", time.gmtime(slot)) / (
            time.strftime("%H%M", time.gmtime(slot)) + ".json.gz")
        if path.exists():
            continue
        url = e["url"] + ("?" + urllib.parse.urlencode(sorted(e["params"].items())) if e.get("params") else "")
        if host in blocked or calls >= MAX_REQUESTS_PER_RUN:
            print(f"skip {e['id']}: {'host paused this run' if host in blocked else 'run request cap'}")
            continue
        if dry:
            print(f"would fetch {url} -> {path.relative_to(repo)}")
            continue
        calls += 1
        try:
            body, hdr = fetch(url)
            fetched = time.time()
            fmt, data = compact(json.loads(body))
        except (Transient, Permanent, ValueError) as x:
            st["last_error"] = f"{utc(time.time())} {x}"[:300]
            print(f"fail {e['id']}: {x}"[:300])
            if isinstance(x, Transient) or str(x).startswith(BLOCK_HOST_CODES):
                blocked.add(host)
            continue
        rec = {"id": e["id"], "for": e["for"], "experiment": e.get("experiment"), "url": url, "slot": utc(slot),
               "fetched_at": utc(fetched), "server_date": hdr.get("date"), "format": fmt, "data": data}
        path.parent.mkdir(parents=True, exist_ok=True)
        tmp = path.with_name(path.name + ".tmp")
        with gzip.open(tmp, "wt") as f:
            json.dump(rec, f, separators=(",", ":"))
        tmp.replace(path)
        files += 1
        st.update(last_ok=utc(fetched), last_error=None, last_bytes=path.stat().st_size)
        w = hdr.get("x-mbx-used-weight-1m")
        if w and w.isdigit() and int(w) >= BINANCE_WEIGHT_STOP:
            blocked.add(host)
            print(f"{host}: weight {w} of 400 used this minute, paused for this run")
    for k in list(per):
        if k not in seen:
            per.pop(k)                         # entries removed from the list leave the status too
    new = {"entries": per, "refused": refused, "errors": errors}
    if not dry and (files or new != {k: old.get(k) for k in new}):
        status_path.parent.mkdir(parents=True, exist_ok=True)
        status_path.write_text(json.dumps({"updated": utc(time.time()), **new}, indent=1, ensure_ascii=False) + "\n")
    pushed = None
    if not dry and commit(repo, f"macfetch: {files} file(s), {utc(time.time())}"):
        pushed = push(repo)
        print(pushed or "pushed")
    slept = (time.time() - wall0) - (time.monotonic() - mono0)   # monotonic stops while the Mac sleeps
    print(f"end {utc(time.time())} files {files} calls {calls} refused {len(refused)} errors {len(errors)}"
          f"{f' slept {slept:.0f}s' if slept > 5 else ''}", flush=True)
    for x in errors:
        print("error:", x)
    return 0


if __name__ == "__main__":
    sys.exit(main())
