"""Notes probe (coverage only): the shape of Kalshi's "Mentions" markets, for the S = 33 screen choice.

    .venv/bin/python -I lab/tick.py --run screens 2026-12-06-notes-mentions-shape/probe_mentions.py

Reads listing fields only: series in category Mentions (title, fee settings, frequency), and per settled market its
ticker, event, word label, open / close / expected-expiration times and the first 300 characters of its rules text.
It never reads or stores a price, a quote, a volume, a result or a settlement value. Writes work/listing.json.gz and
prints counts: events and markets by series group, markets per event, the gap between the close and the expected
expiration, and the close's hour of day (ET)."""
from __future__ import annotations

import gzip
import json
import re
import statistics as st
import time
from collections import Counter, defaultdict

from lab import common as c

HERE = c.ROOT / "screens" / "2026-12-06-notes-mentions-shape"
WORK = HERE / "work"
K = "https://api.elections.kalshi.com/trade-api/v2"
HOST = "api.elections.kalshi.com"
FROM, TO = "2026-10-06T00:00:00Z", "2026-12-05T00:00:00Z"
KEEP = ("ticker", "event_ticker", "yes_sub_title", "open_time", "close_time", "expected_expiration_time",
        "latest_expiration_time", "status", "market_type", "can_close_early")


def ts(s) -> int:
    return int(c.parse(s).timestamp())


def get_retry(url, **q):
    for k in range(6):
        try:
            return c.get(url, **q)
        except Exception:  # noqa: BLE001
            if k == 5:
                raise
            time.sleep(5 * (k + 1))


def group(title: str) -> str:
    t = (title or "").lower()
    for g, keys in (("sports", ("nfl", "nba", "ncaa", "college", "football", "basketball", "hockey", "nhl", "mlb",
                                "baseball", "game", "announcer", "broadcast", "super bowl", "ufc", "soccer")),
                    ("earnings", ("earnings", "call")),
                    ("trump", ("trump",)),
                    ("press", ("press", "briefing", "leavitt", "secretary")),
                    ("fed", ("powell", "fed", "fomc")),
                    ("politicians", ("say", "mention", "speech", "rally", "debate", "interview"))):
        if any(k in t for k in keys):
            return g
    return "other"


def main() -> None:
    # Kalshi basic tier: 20 reads a second published; listings drew 429 above about 4 a second (LEARNINGS 11-30).
    c.set_rate(HOST, 4.0)
    series = []
    cur = None
    for _ in range(50):
        q = {"category": "Mentions", "limit": 1000}
        if cur:
            q["cursor"] = cur
        r = get_retry(f"{K}/series", **q)
        series += r.get("series", [])
        cur = r.get("cursor")
        if not cur or not r.get("series"):
            break
    print("mention series:", len(series))
    fees = Counter((s.get("fee_type"), s.get("fee_multiplier")) for s in series)
    print("fee settings:", dict(fees))
    print("frequency:", dict(Counter(s.get("frequency") for s in series)))
    rows = []
    t0 = time.time()
    for i, s in enumerate(series):
        cur = None
        for _ in range(50):
            q = {"series_ticker": s["ticker"], "status": "settled", "limit": 1000,
                 "min_close_ts": ts(FROM), "max_close_ts": ts(TO)}
            if cur:
                q["cursor"] = cur
            r = get_retry(f"{K}/markets", **q)
            for m in r.get("markets", []):
                row = {"series": s["ticker"], "series_title": s.get("title"), "group": group(s.get("title")),
                       **{k: m.get(k) for k in KEEP}}
                row["rules"] = (m.get("rules_primary") or "")[:300]
                rows.append(row)
            cur = r.get("cursor")
            if not cur or not r.get("markets"):
                break
        if time.time() - t0 > 480:
            print(f"stopped after {i + 1} of {len(series)} series (time)")
            break
    WORK.mkdir(parents=True, exist_ok=True)
    (WORK / "listing.json.gz").write_bytes(gzip.compress(json.dumps(rows).encode()))
    print("settled markets in window:", len(rows))
    ev = defaultdict(list)
    for m in rows:
        ev[m["event_ticker"]].append(m)
    print("events:", len(ev))
    by_group_ev = Counter(ms[0]["group"] for ms in ev.values())
    by_group_mk = Counter(m["group"] for m in rows)
    print("events by group:", dict(by_group_ev))
    print("markets by group:", dict(by_group_mk))
    mpe = [len(v) for v in ev.values()]
    if mpe:
        print("markets per event: median", st.median(mpe), "p90", sorted(mpe)[int(0.9 * len(mpe))], "max", max(mpe))
    # timing: close - expected expiration (minutes); close - open (hours); close hour ET
    for g in sorted(by_group_ev):
        gaps, life, hours = [], [], Counter()
        for e, ms in ev.items():
            if ms[0]["group"] != g:
                continue
            m = ms[0]
            if m.get("close_time") and m.get("expected_expiration_time"):
                gaps.append((ts(m["close_time"]) - ts(m["expected_expiration_time"])) / 60)
            if m.get("close_time") and m.get("open_time"):
                life.append((ts(m["close_time"]) - ts(m["open_time"])) / 3600)
            if m.get("close_time"):
                hours[(c.parse(m["close_time"]).hour - 5) % 24] += 1
        q = lambda xs, p: round(sorted(xs)[int(p * (len(xs) - 1))], 1) if xs else None  # noqa: E731
        print(f"[{g}] events {by_group_ev[g]}: close - expected exp (min) p10/p50/p90 "
              f"{q(gaps, .1)}/{q(gaps, .5)}/{q(gaps, .9)}; life (h) p10/p50/p90 {q(life, .1)}/{q(life, .5)}/"
              f"{q(life, .9)}; close hour ET top {hours.most_common(5)}")
    # events per series (top 25) and a few rules texts
    per_series = Counter(ms[0]["series"] for ms in ev.values())
    print("events per series, top 25:", per_series.most_common(25))
    seen = set()
    for m in rows:
        if m["series"] in seen or len(seen) >= 12:
            continue
        seen.add(m["series"])
        print("--", m["series"], "|", m["series_title"], "|", m["group"], "| close", m["close_time"],
              "| exp", m["expected_expiration_time"], "| can_close_early", m.get("can_close_early"))
        print("   rules:", re.sub(r"\s+", " ", m["rules"])[:260])


if __name__ == "__main__":
    main()
