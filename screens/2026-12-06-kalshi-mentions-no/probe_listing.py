"""Coverage probe for screen 35 (Kalshi "Mentions" markets, NO on mid-priced words). Listing fields only.

    .venv/bin/python -I lab/tick.py --run screens 2026-12-06-kalshi-mentions-no/probe_listing.py

Reads: /series (category, title, frequency, fee type and multiplier) and, per Mentions series, its settled markets on
both routes with close times in the window: ticker, event, word label, open time, expected and latest expiration,
type, can_close_early, and the event's latest close. It never reads or stores a price, a quote, a volume, a result or
a settlement value, and it prints no statistic of single markets' close times (a word's early close could carry its
result); only the event's latest close (the end of the event) is used.

Writes work/series.json.gz (all series: ticker, category, title, frequency, fee type, fee multiplier) and
work/probe_counts.json, and prints the counts."""
from __future__ import annotations

import gzip
import json
import statistics as st
import time
from collections import Counter, defaultdict
from concurrent.futures import ThreadPoolExecutor

from lab import common as c

HERE = c.ROOT / "screens" / "2026-12-06-kalshi-mentions-no"
WORK = HERE / "work"
K = "https://api.elections.kalshi.com/trade-api/v2"
HOST = "api.elections.kalshi.com"
FROM, TO = "2026-08-16T00:00:00Z", "2026-12-06T00:00:00Z"
FIELDS = ("ticker", "event_ticker", "open_time", "expected_expiration_time", "latest_expiration_time",
          "market_type", "can_close_early")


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
    for g, keys in (("trump", ("trump",)),
                    ("sports", ("nfl", "nba", "ncaa", "college", "football", "basketball", "hockey", "nhl", "mlb",
                                "baseball", "game", "announcer", "broadcast", "super bowl", "ufc", "soccer")),
                    ("earnings", ("earnings", "call")),
                    ("press", ("press", "briefing", "leavitt", "secretary")),
                    ("fed", ("powell", "fed", "fomc")),
                    ("politicians", ("say", "mention", "speech", "rally", "debate", "interview"))):
        if any(k in t for k in keys):
            return g
    return "other"


def list_series_markets(s: dict) -> list[dict]:
    out = {}
    for route, extra in (("historical/markets", {}), ("markets", {"status": "settled"})):
        cur = None
        for _ in range(200):
            q = {"series_ticker": s["ticker"], "limit": 1000, "min_close_ts": ts(FROM), "max_close_ts": ts(TO),
                 **extra}
            if cur:
                q["cursor"] = cur
            r = get_retry(f"{K}/{route}", **q)
            for m in r.get("markets") or []:
                ct = m.get("close_time")
                if not ct or not (ts(FROM) <= ts(ct) < ts(TO)):
                    continue
                row = {k: m.get(k) for k in FIELDS}
                row["route"] = route
                row["_close"] = ts(ct)          # used only for the event's latest close, never printed per market
                out.setdefault(m["ticker"], row)
            cur = r.get("cursor")
            if not cur or not r.get("markets"):
                break
    return list(out.values())


def pct(xs, p):
    return round(sorted(xs)[int(p * (len(xs) - 1))], 1) if xs else None


def main() -> None:
    # Kalshi basic tier: 20 reads a second published (docs.kalshi.com, rate limits); listings drew HTTP 429 above
    # about 4 a second (LEARNINGS, 2026-11-30), so 4 a second.
    c.set_rate(HOST, 4.0)
    t0 = time.monotonic()
    allser, cur = [], None
    for _ in range(100):
        q = {"limit": 1000}
        if cur:
            q["cursor"] = cur
        r = get_retry(f"{K}/series", **q)
        allser += [{"ticker": s["ticker"], "category": s.get("category") or "", "title": s.get("title") or "",
                    "frequency": s.get("frequency") or "", "fee_type": s.get("fee_type") or "",
                    "fee_multiplier": s.get("fee_multiplier")} for s in r.get("series", [])]
        cur = r.get("cursor")
        if not cur or not r.get("series"):
            break
    WORK.mkdir(parents=True, exist_ok=True)
    (WORK / "series.json.gz").write_bytes(gzip.compress(json.dumps(allser).encode()))
    ment = [s for s in allser if s["category"] == "Mentions"]
    print("all series", len(allser), "| Mentions", len(ment))
    print("Mentions fee settings:", dict(Counter((s["fee_type"], s["fee_multiplier"]) for s in ment)))
    print("Mentions series by group:", dict(Counter(group(s["title"]) for s in ment)))
    rows = []
    with ThreadPoolExecutor(max_workers=6) as ex:
        for s, ms in zip(ment, ex.map(list_series_markets, ment)):
            for m in ms:
                m["series"] = s["ticker"]
                m["group"] = group(s["title"])
                m["fm"] = s["fee_multiplier"]
                rows.append(m)
    print("markets listed in window", len(rows), "| minutes", round((time.monotonic() - t0) / 60, 1))
    ev = defaultdict(list)
    for m in rows:
        ev[m["event_ticker"]].append(m)
    end = {k: max(x["_close"] for x in v) for k, v in ev.items()}
    out = {"window": [FROM, TO], "series_mentions": len(ment), "markets": len(rows), "events": len(ev)}
    out["events_by_group"] = dict(Counter(v[0]["group"] for v in ev.values()))
    out["markets_by_group"] = dict(Counter(m["group"] for m in rows))
    out["markets_by_route"] = dict(Counter(m["route"] for m in rows))
    out["market_types"] = dict(Counter(m.get("market_type") for m in rows))
    out["can_close_early"] = dict(Counter(str(m.get("can_close_early")) for m in rows))
    out["fee_multiplier_of_markets"] = dict(Counter(str(m["fm"]) for m in rows))
    keep = {k: v for k, v in ev.items() if v[0]["group"] != "trump"}
    out["events_not_trump"] = len(keep)
    out["markets_not_trump"] = sum(len(v) for v in keep.values())
    mon = Counter(time.strftime("%Y-%m", time.gmtime(end[k])) for k in keep)
    out["events_not_trump_by_month_of_end"] = dict(sorted(mon.items()))
    mpe = [len(v) for v in keep.values()]
    out["markets_per_event_not_trump"] = {"median": st.median(mpe) if mpe else None, "p90": pct(mpe, 0.9),
                                          "max": max(mpe) if mpe else None}
    # event timing: hours from each market's open to the event's end; from the event's first open to its end
    life_m = [(end[k] - ts(x["open_time"])) / 3600 for k, v in keep.items() for x in v if x.get("open_time")]
    life_e = [(end[k] - min(ts(x["open_time"]) for x in v if x.get("open_time"))) / 3600 for k, v in keep.items()
              if any(x.get("open_time") for x in v)]
    exp_m = [(ts(x["expected_expiration_time"]) - ts(x["open_time"])) / 3600 for v in keep.values() for x in v
             if x.get("open_time") and x.get("expected_expiration_time")]
    end_vs_exp = [(end[k] - ts(v[0]["expected_expiration_time"])) / 3600 for k, v in keep.items()
                  if v[0].get("expected_expiration_time")]
    q = lambda xs: {p: pct(xs, p) for p in (0.05, 0.1, 0.25, 0.5, 0.75, 0.9)}  # noqa: E731
    out["hours_market_open_to_event_end"] = q(life_m)
    out["hours_event_first_open_to_end"] = q(life_e)
    out["hours_open_to_expected_expiration"] = q(exp_m)
    out["hours_event_end_minus_expected_expiration"] = q(end_vs_exp)
    for h in (2, 6, 12, 24, 48):
        out[f"share_markets_event_end_within_{h}h_of_open"] = round(sum(x <= h for x in life_m) / max(1, len(life_m)), 3)
    out["events_by_group_not_trump_by_month"] = {g: dict(sorted(Counter(
        time.strftime("%Y-%m", time.gmtime(end[k])) for k, v in keep.items() if v[0]["group"] == g).items()))
        for g in sorted({v[0]["group"] for v in keep.values()})}
    out["events_per_series_top15"] = Counter(v[0]["series"] for v in keep.values()).most_common(15)
    out["minutes"] = round((time.monotonic() - t0) / 60, 1)
    (WORK / "probe_counts.json").write_text(json.dumps(out, indent=1))
    print(json.dumps(out, indent=1))


if __name__ == "__main__":
    main()
