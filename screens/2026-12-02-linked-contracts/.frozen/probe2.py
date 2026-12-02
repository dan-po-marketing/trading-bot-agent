"""Coverage probe 2 for the linked-contracts screen (family F): lifetimes, ladder sizes, rules text and fee settings of
Kalshi's nested "above X" / "below X" ladders, to fix the protocol's pairing rule and size the download.

Coverage only: listing fields (tickers, strike fields, open/close times, titles, rules text) and series fee settings.
It reads no price, bid, ask, volume, trade or result field, and prints none. Output: work/probe2.json.

Run: .venv/bin/python -I lab/tick.py --run screens 2026-12-02-linked-contracts/probe2.py
"""
from __future__ import annotations

import json
import math
import re
import time
from collections import Counter, defaultdict
from datetime import datetime, timezone

from lab import common as c

HERE = c.ROOT / "screens" / "2026-12-02-linked-contracts"
API = "https://api.elections.kalshi.com/trade-api/v2"
# Kalshi basic tier: 20 reads a second published (docs.kalshi.com, rate limits); the market listing drew 429s above
# about 4 a second (LEARNINGS, 2026-11-30), so 3.5 a second here.
c.set_rate("api.elections.kalshi.com", 3.5)
UP = {"greater", "greater_or_equal"}
DOWN = {"less", "less_or_equal"}
NUM = re.compile(r"[-+]?\$?\d[\d,]*(?:\.\d+)?")
KEEP = ("ticker", "event_ticker", "strike_type", "floor_strike", "cap_strike", "open_time", "close_time",
        "expected_expiration_time", "title", "yes_sub_title", "rules_primary", "custom_strike", "market_type",
        "can_close_early")


def ts(s: str | None) -> float | None:
    if not s:
        return None
    return datetime.fromisoformat(s.replace("Z", "+00:00")).timestamp()


def series_fees() -> dict[str, dict]:
    out, cur = {}, None
    for _ in range(50):
        q = {"limit": 1000} if not cur else {"limit": 1000, "cursor": cur}
        j = c.get(f"{API}/series", **q)
        for s in j.get("series") or []:
            out[s.get("ticker")] = {"cat": s.get("category"), "fee_type": s.get("fee_type"),
                                    "mult": s.get("fee_multiplier"), "freq": s.get("frequency")}
        cur = j.get("cursor")
        if not cur:
            break
    return out


def settled(t0: int, t1: int) -> list[dict]:
    rows, cur = [], None
    for _ in range(400):
        q = {"status": "settled", "mve_filter": "exclude", "min_close_ts": t0, "max_close_ts": t1, "limit": 1000}
        if cur:
            q["cursor"] = cur
        j = c.get(f"{API}/markets", **q)
        for m in j.get("markets") or []:
            rows.append({k: m.get(k) for k in KEEP})
        cur = j.get("cursor")
        if not cur or not j.get("markets"):
            break
    return rows


def norm(rule: str | None) -> str:
    return NUM.sub("#", rule or "").strip()


def main() -> None:
    t_start = time.monotonic()
    fees = series_fees()
    print("series", len(fees), "fee types", dict(Counter((v["fee_type"], v["mult"]) for v in fees.values()).most_common(8)))
    t1 = int(datetime(2026, 12, 1, tzinfo=timezone.utc).timestamp())
    t0 = t1 - 86400
    ms = settled(t0, t1)
    print("settled markets closing 11-30 (no parlays)", len(ms), "minutes", round((time.monotonic() - t_start) / 60, 1))
    by_ev = defaultdict(list)
    for m in ms:
        by_ev[m["event_ticker"]].append(m)
    stats = defaultdict(lambda: Counter())
    samples = {}
    life_hist = Counter()
    req_est = 0.0
    n_groups_hist = Counter()
    ladder_markets = 0
    events_ok = 0
    per_series = defaultdict(lambda: {"events": 0, "markets": 0, "groups": 0, "life_h": []})
    for e, xs in by_ev.items():
        groups = defaultdict(list)
        for m in xs:
            st = m["strike_type"]
            if st in UP and m["floor_strike"] is not None:
                groups[(st, norm(m["rules_primary"]))].append(m)
            elif st in DOWN and m["cap_strike"] is not None:
                groups[(st, norm(m["rules_primary"]))].append(m)
        lad = {k: v for k, v in groups.items()
               if len({(x["floor_strike"] if k[0] in UP else x["cap_strike"]) for x in v}) >= 2}
        if not lad:
            continue
        s = (e or "").split("-")[0]
        cat = (fees.get(s) or {}).get("cat", "?")
        n_groups_hist[min(len(lad), 10)] += 1
        nm = sum(len(v) for v in lad.values())
        ladder_markets += nm
        opens = [ts(x["open_time"]) for v in lad.values() for x in v if x["open_time"]]
        closes = [ts(x["close_time"]) for v in lad.values() for x in v if x["close_time"]]
        if not opens or not closes:
            continue
        life = (max(closes) - min(opens)) / 3600
        life_hist[("<2h" if life < 2 else "2-6h" if life < 6 else "6-24h" if life < 24 else "1-3d" if life < 72
                   else "3-8d" if life < 192 else ">8d")] += 1
        if life >= 2:
            events_ok += 1
            hours = max(2, math.ceil(life) + 1)
            per_req = max(1, min(100, 10000 // hours))
            req_est += nm / per_req
        ps = per_series[s]
        ps["events"] += 1
        ps["markets"] += nm
        ps["groups"] += len(lad)
        ps["life_h"].append(round(life, 1))
        stats[cat]["events"] += 1
        stats[cat]["markets"] += nm
        if cat not in samples or (len(lad) > 1 and len(samples[cat]["groups"]) == 1):
            g = []
            for (st, _), v in list(lad.items())[:3]:
                v = sorted(v, key=lambda x: (x["floor_strike"] if st in UP else x["cap_strike"]))
                g.append({"strike_type": st, "n": len(v),
                          "first": {k: v[0][k] for k in ("ticker", "title", "yes_sub_title", "floor_strike",
                                                         "cap_strike", "custom_strike", "rules_primary")},
                          "second": {k: v[1][k] for k in ("ticker", "title", "yes_sub_title", "floor_strike",
                                                          "cap_strike", "custom_strike", "rules_primary")}})
            samples[cat] = {"event": e, "series": s, "groups": g}
    print("ladder events", sum(n_groups_hist.values()), "ladder markets", ladder_markets,
          "events with life >= 2h", events_ok)
    print("groups per event", dict(sorted(n_groups_hist.items())))
    print("event life", dict(life_hist))
    print("by category", {k: dict(v) for k, v in stats.items()})
    print("estimated hourly batch-candle requests for this day:", round(req_est))
    top = sorted(per_series.items(), key=lambda kv: -kv[1]["markets"])[:30]
    for s, v in top:
        lh = sorted(v["life_h"])
        print(f"  {s:24s} {(fees.get(s) or {}).get('cat', '?'):22s} ev {v['events']:4d} mk {v['markets']:6d} "
              f"groups {v['groups']:4d} life med {lh[len(lh) // 2]:7.1f}h fee {(fees.get(s) or {}).get('fee_type')}"
              f" x{(fees.get(s) or {}).get('mult')}")
    out = {"day_close": [t0, t1], "settled": len(ms), "ladder_events": sum(n_groups_hist.values()),
           "ladder_markets": ladder_markets, "events_life_ge_2h": events_ok, "groups_per_event": n_groups_hist,
           "life": life_hist, "by_category": {k: dict(v) for k, v in stats.items()},
           "requests_est": round(req_est), "samples": samples,
           "series": {s: {"events": v["events"], "markets": v["markets"], "groups": v["groups"],
                          "life_med_h": sorted(v["life_h"])[len(v["life_h"]) // 2],
                          **(fees.get(s) or {})} for s, v in per_series.items()}}
    (HERE / "work").mkdir(parents=True, exist_ok=True)
    (HERE / "work" / "probe2.json").write_text(json.dumps(out, indent=1, default=dict))
    print("minutes", round((time.monotonic() - t_start) / 60, 1))


if __name__ == "__main__":
    main()
