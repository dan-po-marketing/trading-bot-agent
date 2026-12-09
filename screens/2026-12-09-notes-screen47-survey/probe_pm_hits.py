"""Notes survey for screen S = 47 (director, 2026-12-09): how far back Polymarket's crypto "hit" ladders go.

Families (titles): daily "What price will <Coin> hit on <Month D>?", weekly "What price will <Coin> hit <Mon d>-<Mon d>?",
monthly "What price will <Coin> hit in <Month>?". Coverage only: event titles, start and end dates, the number of
markets per event, the markets' question text, `groupItemTitle` labels, fee schedule and one event's rules text.
It reads no price, bid, ask, volume, trade, outcome or resolution field. Output: work/pm_hits.json.

Run: .venv/bin/python -I lab/tick.py --run screens 2026-12-09-notes-screen47-survey/probe_pm_hits.py
"""
from __future__ import annotations

import json
import re
import time
from collections import Counter, defaultdict
from datetime import datetime, timedelta, timezone

from lab import common as c

HERE = c.ROOT / "screens" / "2026-12-09-notes-screen47-survey"
G = "https://gamma-api.polymarket.com"
# Gamma publishes no per-IP limit for /events; the lab has used 4 a second without errors (LEARNINGS, 2026-11-27).
c.set_rate("gamma-api.polymarket.com", 4.0)
UTC = timezone.utc
FAM = [("daily", re.compile(r"^What price will (.+?) hit on ([A-Z][a-z]+ \d{1,2})\??$")),
       ("weekly", re.compile(r"^What price will (.+?) hit ([A-Z][a-z]+ \d{1,2}) ?[-–] ?([A-Z][a-z]+ )?(\d{1,2})\??$")),
       ("monthly", re.compile(r"^What price will (.+?) hit in ([A-Z][a-z]+)( \d{4})?\??$"))]
KEEP = ("question", "groupItemTitle", "startDate", "endDate", "createdAt", "feeSchedule", "feesEnabled",
        "orderPriceMinTickSize", "orderMinSize", "negRisk", "enableOrderBook", "acceptingOrdersTimestamp")
DEADLINE_S = 15 * 60


def fam_of(title: str):
    for name, rx in FAM:
        m = rx.match((title or "").strip())
        if m:
            return name, m.group(1)
    return None, None


# The 5-minute, 15-minute and 4-hour up/down tags (ids from the 12-04 census, `knowledge/reviews/`), excluded so a
# window stays under Gamma's 2,100-row cap.
EXCLUDE = "&".join(f"exclude_tag_id={t}" for t in (102892, 102467, 102531))


def window(d0: datetime, d1: datetime) -> list[dict]:
    out, off = [], 0
    while True:
        q = {"tag_slug": "crypto-prices", "closed": "true", "limit": 100, "offset": off,
             "end_date_min": d0.strftime("%Y-%m-%dT%H:%M:%SZ"), "end_date_max": d1.strftime("%Y-%m-%dT%H:%M:%SZ")}
        url = f"{G}/events?" + "&".join(f"{k}={v}" for k, v in q.items()) + "&" + EXCLUDE
        try:
            got = c.get(url)
        except Exception as e:  # noqa: BLE001  a refusing window is reported, not fatal
            print("  window error", d0.date(), off, repr(e)[:100])
            break
        if not isinstance(got, list) or not got:
            break
        out += got
        off += len(got)
        if len(got) < 100 or off >= 2000:
            if off >= 2000:
                print("  row cap reached", d0.date(), d1.date())
            break
    return out


def main() -> None:
    t0 = time.monotonic()
    start = datetime(2025, 1, 1, tzinfo=UTC)
    stop = datetime(2026, 12, 9, tzinfo=UTC)
    seen, rows = set(), []
    by_month = defaultdict(Counter)
    coins = defaultdict(Counter)
    mpe = defaultdict(Counter)
    examples = {}
    d = start
    step = timedelta(days=1)
    while d < stop:
        if time.monotonic() - t0 > DEADLINE_S:
            print("deadline: stopped at", d.date())
            break
        evs = window(d, min(d + step, stop))
        for e in evs:
            if e.get("id") in seen:
                continue
            seen.add(e.get("id"))
            f, coin = fam_of(e.get("title"))
            if not f:
                continue
            ms = e.get("markets") or []
            end = (e.get("endDate") or "")[:7]
            by_month[f][end] += 1
            coins[f][coin] += 1
            mpe[f][len(ms)] += 1
            row = {"id": e.get("id"), "family": f, "coin": coin, "title": e.get("title"),
                   "startDate": e.get("startDate"), "endDate": e.get("endDate"), "creationDate": e.get("creationDate"),
                   "n_markets": len(ms), "labels": [m.get("groupItemTitle") for m in ms][:40]}
            rows.append(row)
            if f not in examples and ms:
                m0 = ms[0]
                examples[f] = {"event_title": e.get("title"), "description": (e.get("description") or "")[:2500],
                               "market": {k: m0.get(k) for k in KEEP}}
        d += step
    out = {"families": {f: {"events": sum(by_month[f].values()), "by_end_month": dict(sorted(by_month[f].items())),
                            "coins": dict(coins[f]), "markets_per_event": dict(mpe[f].most_common(12))}
                        for f in by_month},
           "examples": examples, "seconds": round(time.monotonic() - t0, 1)}
    for f, v in out["families"].items():
        print(f, "events", v["events"], "coins", v["coins"])
        print("   by end month", v["by_end_month"])
        print("   markets per event", v["markets_per_event"])
    for f, ex in examples.items():
        print("EXAMPLE", f, ex["event_title"], json.dumps(ex["market"])[:600])
        print("   rules:", ex["description"][:900].replace("\n", " "))
    (HERE / "work").mkdir(parents=True, exist_ok=True)
    (HERE / "work" / "pm_hits.json").write_text(json.dumps({"summary": out, "events": rows}, indent=1))
    print("seconds", out["seconds"])


if __name__ == "__main__":
    main()
