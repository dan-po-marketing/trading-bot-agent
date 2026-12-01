"""Director probe 2, 2026-11-30 (coverage only; no price compared with any result). Probe 1 showed the global listing is
flooded by multivariate parlay markets (KXMVE..., 366k a week). Does `mve_filter=exclude` remove them, and then how many
settled markets, events and traded contracts does each category have per day, and how long do they live?"""
from __future__ import annotations

import statistics as st
from collections import Counter, defaultdict
from datetime import datetime, timezone

from lab import common as c

K = "https://api.elections.kalshi.com/trade-api/v2"
W0 = int(datetime(2026, 11, 20, tzinfo=timezone.utc).timestamp())
W1 = int(datetime(2026, 11, 27, tzinfo=timezone.utc).timestamp())


def main() -> None:
    ser, cursor = [], None
    for _ in range(30):
        q = {"limit": 1000}
        if cursor:
            q["cursor"] = cursor
        r = c.get(f"{K}/series", **q)
        ser += r.get("series", [])
        cursor = r.get("cursor")
        if not cursor or not r.get("series"):
            break
    cat = {s["ticker"]: s.get("category") or "?" for s in ser}
    ms, cursor, pages = [], None, 0
    for _ in range(300):
        q = {"status": "settled", "limit": 1000, "min_close_ts": W0, "max_close_ts": W1, "mve_filter": "exclude"}
        if cursor:
            q["cursor"] = cursor
        r = c.get(f"{K}/markets", **q)
        pages += 1
        ms += r.get("markets", [])
        cursor = r.get("cursor")
        if not cursor or not r.get("markets"):
            break
    print(f"settled markets closing 11-20..11-27 with mve_filter=exclude: {len(ms)} in {pages} pages;"
          f" KXMVE among them: {sum(1 for m in ms if m['event_ticker'].startswith('KXMVE'))}")
    if not ms:
        return
    close = [m["close_time"] for m in ms]
    print("close range seen:", min(close), max(close))
    n, ev, vol, traded, life = Counter(), defaultdict(set), defaultdict(float), Counter(), defaultdict(list)
    ser_n, ser_vol = Counter(), Counter()
    for m in ms:
        s = m["event_ticker"].split("-")[0]
        k = cat.get(s, "?")
        v = float(m.get("volume_fp") or 0)
        n[k] += 1
        ev[k].add(m["event_ticker"])
        vol[k] += v
        traded[k] += v > 0
        ser_n[(k, s)] += 1
        ser_vol[(k, s)] += v
        try:
            life[k].append((c.parse(m["close_time"]) - c.parse(m["open_time"])).total_seconds() / 86400)
        except Exception:  # noqa: BLE001
            pass
    print("\ncategory: markets, with volume > 0, events, contracts traded, median life (days)")
    for k, x in n.most_common():
        print(f"  {k:24s} {x:7d} {traded[k]:7d} {len(ev[k]):6d} {vol[k]:14.0f} {st.median(life[k]) if life[k] else 0:7.1f}")
    print("\ntop 80 series by contracts traded (category, series): markets, contracts")
    for (k, s), v in ser_vol.most_common(80):
        print(f"  {k:22s} {s:26s} {ser_n[(k, s)]:6d} {v:13.0f}")


if __name__ == "__main__":
    main()
