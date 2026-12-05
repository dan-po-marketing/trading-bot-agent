"""Coverage probe (counts only) for screen 32: Kalshi game markets of the five E7 leagues.

    --run screens 2026-12-05-kalshi-late-leader/probe_kalshi.py

Reads listing fields only: the historical cutoff, each series' fee settings, and per settled market its ticker, event,
team label (`yes_sub_title`), open / close / expected-expiration / settlement times. It never reads or stores a price,
a quote, a volume, a result or a settlement value. Writes work/listing.json.gz and prints counts."""
from __future__ import annotations

import gzip
import json
import time
from collections import Counter, defaultdict

from lab import common as c

HERE = c.ROOT / "screens" / "2026-12-05-kalshi-late-leader"
WORK = HERE / "work"
K = "https://api.elections.kalshi.com/trade-api/v2"
HOST = "api.elections.kalshi.com"
SERIES = ["KXNBAGAME", "KXNHLGAME", "KXNFLGAME", "KXNCAAFGAME", "KXNCAAMBGAME"]
FROM, TO = "2026-09-01T00:00:00Z", "2026-12-05T00:00:00Z"
KEEP = ("ticker", "event_ticker", "yes_sub_title", "open_time", "close_time", "expected_expiration_time",
        "settlement_ts", "status", "market_type")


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


def main() -> None:
    # Kalshi basic tier: 20 reads a second published; listings drew 429 above about 4 a second (LEARNINGS 11-30).
    c.set_rate(HOST, 4.0)
    out: dict = {"cutoff": get_retry(f"{K}/historical/cutoff")}
    fees = {}
    for s in SERIES:
        r = get_retry(f"{K}/series/{s}").get("series", {})
        fees[s] = {"fee_type": r.get("fee_type"), "fee_multiplier": r.get("fee_multiplier"), "title": r.get("title")}
    out["fees"] = fees
    rows = []
    for s in SERIES:
        cur = None
        for _ in range(200):
            q = {"series_ticker": s, "status": "settled", "limit": 1000,
                 "min_close_ts": ts(FROM), "max_close_ts": ts(TO)}
            if cur:
                q["cursor"] = cur
            r = get_retry(f"{K}/markets", **q)
            for m in r.get("markets", []):
                rows.append({"series": s, **{k: m.get(k) for k in KEEP}})
            cur = r.get("cursor")
            if not cur or not r.get("markets"):
                break
    WORK.mkdir(parents=True, exist_ok=True)
    (WORK / "listing.json.gz").write_bytes(gzip.compress(json.dumps(rows).encode()))
    ev = defaultdict(list)
    for m in rows:
        ev[(m["series"], m["event_ticker"])].append(m)
    per_series = Counter(k[0] for k in ev)
    per_week = defaultdict(Counter)
    mk_per_ev = Counter(len(v) for v in ev.values())
    dur = defaultdict(list)       # close - open, hours (listing times)
    exp_gap = defaultdict(list)   # close - expected expiration, minutes
    for (s, e), ms in ev.items():
        cl = max(ts(m["close_time"]) for m in ms if m.get("close_time"))
        per_week[s][c.iso(cl)[:10][:8] + ("1" if int(c.iso(cl)[8:10]) <= 15 else "2")] += 1
        for m in ms[:1]:
            if m.get("expected_expiration_time"):
                exp_gap[s].append(round((cl - ts(m["expected_expiration_time"])) / 60))
    out["markets"] = len(rows)
    out["events_per_series"] = dict(per_series)
    out["markets_per_event"] = dict(mk_per_ev)
    out["events_by_half_month"] = {s: dict(sorted(v.items())) for s, v in per_week.items()}
    out["close_minus_expected_expiration_min_quartiles"] = {
        s: (sorted(v)[len(v) // 4], sorted(v)[len(v) // 2], sorted(v)[3 * len(v) // 4]) for s, v in exp_gap.items() if v}
    out["sample_labels"] = {s: [m["yes_sub_title"] for m in rows if m["series"] == s][:6] for s in SERIES}
    out["sample_events"] = {s: [k[1] for k in list(ev) if k[0] == s][:3] for s in SERIES}
    out["status_counts"] = dict(Counter(m.get("status") for m in rows))
    out["type_counts"] = dict(Counter(m.get("market_type") for m in rows))
    out["close_range"] = {s: (min(m["close_time"] for m in rows if m["series"] == s),
                              max(m["close_time"] for m in rows if m["series"] == s)) for s in SERIES
                          if any(m["series"] == s for m in rows)}
    (WORK / "kalshi_summary.json").write_text(json.dumps(out, indent=1, default=str))
    print(json.dumps(out, indent=1, default=str))


if __name__ == "__main__":
    main()
