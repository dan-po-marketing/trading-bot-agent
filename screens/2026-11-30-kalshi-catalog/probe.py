"""Director probe, 2026-11-30 (coverage only; no price compared with any result): what does Kalshi list outside
sports games, now that Kalshi is a charter venue? Series by category, settled markets per day by category over one
recent week, and the fields of one settled market per category (times, volume, fee fields)."""
from __future__ import annotations

import json
from collections import Counter, defaultdict
from datetime import datetime, timezone

from lab import common as c

K = "https://api.elections.kalshi.com/trade-api/v2"
W0 = int(datetime(2026, 11, 20, tzinfo=timezone.utc).timestamp())
W1 = int(datetime(2026, 11, 27, tzinfo=timezone.utc).timestamp())


def tryget(path, **q):
    try:
        return c.get(f"{K}{path}", **q), None
    except Exception as e:  # noqa: BLE001
        return None, repr(e)[:200]


def main() -> None:
    r, err = tryget("/historical/cutoff")
    print("historical cutoff:", err or json.dumps(r)[:300])
    # 1) every series with its category
    ser, cursor = [], None
    for _ in range(30):
        q = {"limit": 1000}
        if cursor:
            q["cursor"] = cursor
        r, err = tryget("/series", **q)
        if err:
            print("series:", err)
            break
        ser += r.get("series", [])
        cursor = r.get("cursor")
        if not cursor or not r.get("series"):
            break
    cat = {s["ticker"]: s.get("category") or "?" for s in ser}
    print(f"\nseries: {len(ser)}; by category: {dict(Counter(cat.values()).most_common())}")
    if ser:
        print("series fields:", sorted(ser[0].keys()))
        fees = Counter((s.get("category"), s.get("fee_type"), s.get("fee_multiplier")) for s in ser)
        print("fee types by category (top 30):")
        for k, v in fees.most_common(30):
            print("  ", k, v)
    # 2) settled markets closing in one week, all series
    ms, cursor, pages = [], None, 0
    for _ in range(400):
        q = {"status": "settled", "limit": 1000, "min_close_ts": W0, "max_close_ts": W1}
        if cursor:
            q["cursor"] = cursor
        r, err = tryget("/markets", **q)
        pages += 1
        if err:
            print("markets:", err)
            break
        ms += r.get("markets", [])
        cursor = r.get("cursor")
        if not cursor or not r.get("markets"):
            break
    print(f"\nsettled markets closing 11-20..11-27: {len(ms)} in {pages} pages")
    if not ms:
        return
    print("market fields:", sorted(ms[0].keys()))
    by_cat = Counter()
    ev_cat = defaultdict(set)
    vol_cat = defaultdict(float)
    ser_ct = Counter()
    sample = {}
    for m in ms:
        s = m.get("series_ticker") or m["event_ticker"].split("-")[0]
        k = cat.get(s, "?")
        by_cat[k] += 1
        ev_cat[k].add(m["event_ticker"])
        vol_cat[k] += float(m.get("volume_fp") or m.get("volume") or 0)
        ser_ct[(k, s)] += 1
        sample.setdefault(k, m)
    print("\nby category: markets / events / contracts traded")
    for k, n in by_cat.most_common():
        print(f"  {k:28s} {n:7d} {len(ev_cat[k]):6d} {vol_cat[k]:14.0f}")
    print("\ntop series by markets (category, series): count")
    for (k, s), n in ser_ct.most_common(60):
        print(f"  {k:24s} {s:28s} {n}")
    print("\none settled market per category (times and sizes only):")
    keep = ("ticker", "event_ticker", "open_time", "close_time", "expected_expiration_time", "expiration_time",
            "latest_expiration_time", "settlement_ts", "status", "market_type", "volume", "volume_fp",
            "open_interest", "liquidity_dollars", "tick_size", "price_level_structure", "yes_sub_title",
            "can_close_early", "early_close_condition", "rules_primary")
    for k, m in sample.items():
        print(" ", k, json.dumps({f: (m.get(f)[:160] if isinstance(m.get(f), str) else m.get(f))
                                   for f in keep if f in m})[:900])


if __name__ == "__main__":
    main()
