"""Coverage probe (no prices read): Polymarket's daily stock / index binaries.

Question for the director's choice: do Polymarket markets on single US stocks or indices
("Up or Down on <date>", "close above $K") exist in numbers, how are they defined (against the
open or the previous close), when are they listed, and how much do they trade?
Prints counts, rules text and volumes only. No midpoint, trade price or outcome is read.
"""
import collections
import json
import sys

from lab import common as c

G = "https://gamma-api.polymarket.com"

# 1. tags that could hold stock / index markets
tags = []
for off in range(0, 6000, 100):
    try:
        page = c.get(f"{G}/tags", limit=100, offset=off)
    except Exception as e:  # noqa: BLE001
        print("tags error", e)
        break
    if not page:
        break
    tags += page
    if len(page) < 100:
        break
keys = ("stock", "equit", "earning", "nasdaq", "s-p", "spx", "sp500", "finance", "dow-jones",
        "nvidia", "tesla", "big-tech", "mag7", "ticker", "up-or-down", "daily-close", "indices")
cand = {t.get("slug") for t in tags if t.get("slug") and any(k in t["slug"].lower() for k in keys)}
cand |= {"stocks", "equities", "finance", "earnings", "indices", "up-or-down", "economy", "business"}
cand = sorted(cand)
print("tags total", len(tags), "candidates", len(cand))
print(cand[:80])

# 2. closed events per candidate tag, ending 11-01..11-27
win = dict(closed="true", end_date_min="2026-11-01T00:00:00Z", end_date_max="2026-11-27T23:59:59Z")
summary = {}
for slug in cand[:40]:
    evs = []
    for off in range(0, 2100, 100):
        try:
            page = c.get(f"{G}/events", tag_slug=slug, limit=100, offset=off, **win)
        except Exception as e:  # noqa: BLE001
            print("events error", slug, e)
            break
        evs += page
        if len(page) < 100:
            break
    if not evs:
        continue
    nm = sum(len(e.get("markets") or []) for e in evs)
    vol = sorted(float(m.get("volumeNum") or m.get("volume") or 0) for e in evs for m in (e.get("markets") or []))
    med = vol[len(vol) // 2] if vol else 0
    summary[slug] = (len(evs), nm, round(sum(vol)), round(med))
    print(f"\n== {slug}: {len(evs)} events, {nm} markets, volume sum ${sum(vol):,.0f}, median ${med:,.0f}")
    words = collections.Counter()
    for e in evs:
        t = (e.get("title") or "")
        words[" ".join(w for w in t.split() if not any(ch.isdigit() for ch in w))[:60]] += 1
    for w, n in words.most_common(12):
        print(f"   {n:4d}  {w}")

# 3. rules text and timing for a few "up or down" style markets
print("\n== samples")
seen = 0
for slug in summary:
    page = c.get(f"{G}/events", tag_slug=slug, limit=100, offset=0, **win)
    for e in page:
        t = (e.get("title") or "").lower()
        if seen >= 6:
            break
        if "up or down" in t or "close" in t or "above" in t:
            m = (e.get("markets") or [{}])[0]
            print(json.dumps({"tag": slug, "title": e.get("title"), "created": m.get("createdAt"),
                              "start": m.get("startDate"), "end": m.get("endDate"),
                              "n_markets": len(e.get("markets") or []),
                              "vol": m.get("volumeNum"), "fee": (m.get("feeSchedule") or m.get("feeType")),
                              "desc": (m.get("description") or "")[:600]}, ensure_ascii=False))
            seen += 1
    if seen >= 6:
        break
print("\nsummary", json.dumps(summary))
sys.stdout.flush()
