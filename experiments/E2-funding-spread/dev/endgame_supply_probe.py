"""Director probe for map family E, 2026-11-18: how many Polymarket markets are in the "end-game favourite" state right
now (binary, ending within 48 h, favourite's best ask 0.90-0.98), how many distinct events, and how deep is the ask?
Answers the power question "will there be enough independent units by the end date?". Development only."""
from __future__ import annotations

import json
from collections import Counter
from datetime import timedelta

from lab import common as c

GAMMA, CLOB = "https://gamma-api.polymarket.com", "https://clob.polymarket.com"


def markets_ending(hours: int) -> list[dict]:
    """Gamma pages hold at most 100 rows and deep offsets answer 422, so split the window until each slice fits."""
    now = c.now()
    out, stack, full = {}, [(now, now + timedelta(hours=hours))], 0
    while stack:
        a, b = stack.pop()
        rows = c.get(f"{GAMMA}/markets", closed="false", limit=100, end_date_min=c.iso(a), end_date_max=c.iso(b))
        if len(rows) >= 100 and (b - a) > timedelta(minutes=2):
            mid = a + (b - a) / 2
            stack += [(a, mid), (mid, b)]
            continue
        full += len(rows) >= 100
        out.update({r["id"]: r for r in rows})
    if full:
        print(f"warning: {full} slices still held 100 rows (same end minute); counts are a floor")
    return list(out.values())


def jl(x):
    return json.loads(x) if isinstance(x, str) else (x or [])


def main() -> None:
    ms = markets_ending(48)
    print(f"open markets with endDate in the next 48 h: {len(ms)} ({len({m['id'] for m in ms})} unique)")
    print("fee fields (sample):", Counter((str(m.get("feeType")), str(m.get("feesEnabled")),
                                           json.dumps(m.get("feeSchedule"))[:80]) for m in ms).most_common(6))
    binary = [m for m in ms if len(jl(m.get("outcomes"))) == 2 and m.get("enableOrderBook") and m.get("acceptingOrders")]
    print(f"binary, order book on, accepting orders: {len(binary)}")
    band, vol_rows = [], []
    for m in binary:
        px = [float(p) for p in jl(m.get("outcomePrices"))]
        if len(px) != 2:
            continue
        fav = max(range(2), key=lambda i: px[i])
        v = float(m.get("volumeNum") or m.get("volume") or 0)
        vol_rows.append(v)
        if 0.90 <= px[fav] <= 0.98:
            ev = (m.get("events") or [{}])[0]
            band.append({"m": m, "fav": fav, "p": px[fav], "vol": v, "event": ev.get("id"), "slug": m.get("slug"),
                         "end": m.get("endDate"), "cat": m.get("category") or (ev.get("category") if ev else None),
                         "tok": jl(m.get("clobTokenIds"))[fav] if jl(m.get("clobTokenIds")) else None})
    for vmin in (0, 1_000, 10_000, 100_000):
        sel = [b for b in band if b["vol"] >= vmin]
        print(f"favourite at 0.90-0.98, lifetime volume >= ${vmin:,}: {len(sel)} markets in {len({b['event'] for b in sel})} events")
    print("hours to end (band, vol >= $1k):", Counter(int((c.parse(b["end"]) - c.now()).total_seconds() // 21600) * 6
                                                       for b in band if b["vol"] >= 1000))
    print("slug prefixes (band, vol >= $1k):", Counter(b["slug"].split("-")[0] for b in band if b["vol"] >= 1000).most_common(15))
    # ask depth for a sample
    sample = sorted([b for b in band if b["vol"] >= 1000 and b["tok"]], key=lambda b: -b["vol"])[:25]
    fills = []
    for b in sample:
        try:
            book = c.get(f"{CLOB}/book", token_id=b["tok"])
        except Exception as e:  # noqa: BLE001
            print("book failed", b["slug"], repr(e)[:120])
            continue
        asks = sorted((float(a["price"]), float(a["size"])) for a in book.get("asks", []))
        bids = sorted(((float(x["price"]), float(x["size"])) for x in book.get("bids", [])), reverse=True)
        if not asks:
            continue
        best = asks[0][0]
        usd_at_best = sum(p * s for p, s in asks if p <= best + 1e-9)
        usd_1tick = sum(p * s for p, s in asks if p <= best + 0.01 + 1e-9)
        fills.append(usd_1tick)
        print(f"  {b['slug'][:60]:60s} gamma {b['p']:.3f} ask {best:.3f} bid {bids[0][0] if bids else None} "
              f"${usd_at_best:,.0f} at ask, ${usd_1tick:,.0f} within 1c, vol ${b['vol']:,.0f}, end {b['end']}")
    if fills:
        print(f"sample: {sum(x >= 20 for x in fills)}/{len(fills)} books show >= $20 within one cent of the best ask")


if __name__ == "__main__":
    main()
