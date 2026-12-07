"""Notes, 2026-12-07 (director): extract crypto and market headlines from GDELT 2.0 GKG (English, 15-minute files).
Tests no rule and reads no price. Output (git-ignored): logs/news-shock/gkg/<YYYYMMDD>.jsonl.gz, one row per article
whose title names a crypto or market term, plus <YYYYMMDD>.status.json (every batch's status and article count).

    --run screens 2026-12-07-notes-news-shock-source/scan.py 20260617 20261204   # first and last UTC day, inclusive

Resumable: a day is written only when all 96 batches answered (200 or 404). A run stops itself after 17 minutes
(exit 3); rerun the same line until it prints "complete".
"""
from __future__ import annotations

import gzip
import html
import io
import json
import re
import sys
import time
import urllib.error
import urllib.request
import zipfile
from concurrent.futures import ProcessPoolExecutor
from datetime import datetime, timedelta, timezone

from lab import common as c

GD = "http://data.gdeltproject.org/gdeltv2"
OUT = c.ROOT / "logs" / "news-shock" / "gkg"
DEADLINE_S = 17 * 60
STARTED = time.monotonic()
KW_B = re.compile(rb"bitcoin|btc|ether|eth|crypto|stablecoin|tether|binance|coinbase|defi|stock|wall street|s&p|"
                  rb"s&amp;p|nasdaq|dow|equities|yield|market")
CRYPTO_RX = re.compile(r"\b(bitcoins?|btc|ethereum|ether|eth|crypto\w*|stablecoins?|tether|binance|coinbase|defi)\b",
                       re.I)
MARKET_RX = re.compile(r"\b(stocks|stock markets?|wall street|s&p|nasdaq|dow|dow jones|equities|treasury yields?|"
                       r"bond yields?|markets)\b", re.I)
PRECISE = re.compile(rb"<PAGE_PRECISEPUBTIMESTAMP>(\d{14})</PAGE_PRECISEPUBTIMESTAMP>")


def fetch(ts: str) -> bytes | None:
    """GDELT publishes no rate limit for its static files; three processes, one request at a time each."""
    url = f"{GD}/{ts}.gkg.csv.zip"
    for a in range(5):
        try:
            with urllib.request.urlopen(urllib.request.Request(url, headers={"User-Agent": "paper-lab/1"}),
                                        timeout=90) as r:
                return r.read()
        except urllib.error.HTTPError as e:
            if e.code == 404:
                return None
            err = e
        except Exception as e:  # network: retry
            err = e
        time.sleep(2 * 2 ** a)
    raise RuntimeError(f"{ts}: {err!r}")


def scan(ts: str) -> tuple[str, str, int, list[dict]]:
    try:
        data = fetch(ts)
    except RuntimeError as e:
        return ts, f"error {e}"[:200], 0, []
    if data is None:
        return ts, "missing", 0, []
    try:
        z = zipfile.ZipFile(io.BytesIO(data))
        raw = z.read(z.namelist()[0])
    except Exception as e:
        return ts, f"badzip {e!r}"[:200], 0, []
    n, out = 0, []
    for line in raw.split(b"\n"):
        if not line.strip():
            continue
        n += 1
        i = line.find(b"<PAGE_TITLE>")
        if i < 0:
            continue
        j = line.find(b"</PAGE_TITLE>", i)
        tb = line[i + 12:j if j > 0 else None]
        if not KW_B.search(tb.lower()):
            continue
        title = html.unescape(tb.decode("utf-8", "replace")).strip()
        cr, mk = bool(CRYPTO_RX.search(title)), bool(MARKET_RX.search(title))
        if not (cr or mk):
            continue
        f = line.split(b"\t")
        if len(f) < 27:
            continue
        pm = PRECISE.search(f[26])
        try:
            tone = round(float(f[15].split(b",")[0]), 3)
        except ValueError:
            tone = None
        out.append({"b": ts, "dom": f[3].decode("utf-8", "replace").lower(), "url": f[4].decode("utf-8", "replace"),
                    "title": title, "tone": tone, "pub": pm.group(1).decode() if pm else None,
                    "crypto": cr, "market": mk})
    return ts, "ok", n, out


def main() -> None:
    d0 = datetime.strptime(sys.argv[1], "%Y%m%d").replace(tzinfo=timezone.utc)
    d1 = datetime.strptime(sys.argv[2], "%Y%m%d").replace(tzinfo=timezone.utc)
    OUT.mkdir(parents=True, exist_ok=True)
    days = []
    d = d0
    while d <= d1:
        if not (OUT / f"{d:%Y%m%d}.status.json").exists():
            days.append(d)
        d += timedelta(days=1)
    workers = int(sys.argv[3]) if len(sys.argv) > 3 else 3
    print(f"{len(days)} days to scan, {workers} workers", flush=True)
    done = 0
    with ProcessPoolExecutor(workers) as ex:
        for day in days:
            if time.monotonic() - STARTED > DEADLINE_S:
                print(f"deadline: {done} days done this run, {len(days) - done} left", flush=True)
                sys.exit(3)
            tss = [(day + timedelta(minutes=15 * k)).strftime("%Y%m%d%H%M%S") for k in range(96)]
            res = list(ex.map(scan, tss, chunksize=4))
            bad = [r[0] for r in res if not (r[1] in ("ok", "missing"))]
            if bad:
                print(f"{day:%Y%m%d}: {len(bad)} batches failed (first {bad[0]}); day left for a rerun", flush=True)
                continue
            rows = [a for r in res for a in r[3]]
            with gzip.open(OUT / f"{day:%Y%m%d}.jsonl.gz", "wt") as g:
                for a in rows:
                    g.write(json.dumps(a, ensure_ascii=False) + "\n")
            st = {r[0]: {"status": r[1], "articles": r[2]} for r in res}
            (OUT / f"{day:%Y%m%d}.status.json").write_text(json.dumps(st))
            done += 1
            if done % 5 == 0:
                print(f"{day:%Y%m%d} done ({done}/{len(days)}), {time.monotonic() - STARTED:.0f}s; "
                      f"{sum(1 for r in res if r[1] == 'missing')} missing batches; {len(rows)} rows", flush=True)
    left = sum(1 for k in range((d1 - d0).days + 1)
               if not (OUT / f"{d0 + timedelta(days=k):%Y%m%d}.status.json").exists())
    print("complete" if left == 0 else f"{left} days left", flush=True)
    sys.exit(0 if left == 0 else 3)


if __name__ == "__main__":
    main()
