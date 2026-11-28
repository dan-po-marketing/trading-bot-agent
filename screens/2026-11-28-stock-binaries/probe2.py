"""Coverage probe 2 (no prices, no outcomes read): Polymarket's daily stock "Up or Down" markets.

- how far back they go, how many a day, which tickers, how early they are listed;
- when takers trade them, by session (counts of trades and shares only, never prices);
- which tickers have a Binance stock perp (11-22 snapshot).
The listing kept in work/ holds ids, tokens, times, fees and volume only (outcomePrices dropped).
"""
import collections
import gzip
import json
import random
import re
import statistics
from concurrent.futures import ThreadPoolExecutor
from datetime import datetime, timedelta, timezone

from lab import common as c

HERE = c.ROOT / "screens" / "2026-11-28-stock-binaries"
G = "https://gamma-api.polymarket.com"
DATA = "https://data-api.polymarket.com/v2"
# Data API v2 /v2/trades: 300 requests per 10 s published (docs.polymarket.com); 18/s used by screens 29-39.
c.set_rate("data-api.polymarket.com", 18.0)
RX = re.compile(r"\(([A-Z][A-Z.]{0,6})\) Up or Down on ([A-Z][a-z]+ \d{1,2})")
SNAP = c.ROOT / "screens" / "2026-11-22-news-shorts" / "notes" / "binance_equity_perps_20261122.json"


def pt(s):
    if not s:
        return None
    s = s.replace("Z", "+00:00").replace(" ", "T")
    if "+" not in s[10:] and "-" not in s[10:]:
        s += "+00:00"
    return datetime.fromisoformat(s)


def jl(x):
    return json.loads(x) if isinstance(x, str) else x


rows, seen = [], set()
d0, d1 = datetime(2026, 4, 1, tzinfo=timezone.utc), datetime(2026, 11, 28, tzinfo=timezone.utc)
for tag in ("finance-updown", "daily-close", "equities"):
    d = d0
    while d < d1:
        e = min(d + timedelta(days=4), d1)
        for off in range(0, 2100, 100):
            try:
                page = c.get(f"{G}/events", tag_slug=tag, closed="true", limit=100, offset=off,
                             end_date_min=d.strftime("%Y-%m-%dT%H:%M:%SZ"),
                             end_date_max=e.strftime("%Y-%m-%dT%H:%M:%SZ"))
            except Exception as ex:  # noqa: BLE001
                print("err", tag, d.date(), off, repr(ex)[:80])
                break
            for ev in page:
                mt = RX.search(ev.get("title") or "")
                if not mt or "Opens" in (ev.get("title") or ""):
                    continue
                for m in ev.get("markets") or []:
                    cid = m.get("conditionId")
                    if not cid or cid in seen:
                        continue
                    seen.add(cid)
                    rows.append({"tag": tag, "ticker": mt.group(1), "title": ev.get("title"), "cid": cid,
                                 "tokens": jl(m.get("clobTokenIds")), "outcomes": jl(m.get("outcomes")),
                                 "created": m.get("createdAt"), "start": m.get("startDate"),
                                 "end": m.get("endDate"), "closed": m.get("closedTime"),
                                 "vol": float(m.get("volumeNum") or 0), "fee": m.get("feeSchedule"),
                                 "desc_prev_close": "most recent prior trading day" in (m.get("description") or "")})
            if len(page) < 100:
                break
            if off == 2000:
                print("slice full", tag, d.date())
        d = e
print("markets", len(rows))
(HERE / "work").mkdir(exist_ok=True)
(HERE / "work" / "list-probe2.json.gz").write_bytes(gzip.compress(json.dumps(rows).encode()))

bym = collections.Counter(pt(r["end"]).strftime("%Y-%m") for r in rows if r["end"])
print("by end month", sorted(bym.items()))
days = collections.Counter(pt(r["end"]).date() for r in rows if r["end"])
print("days", len(days), "first", min(days), "last", max(days), "per day median", statistics.median(days.values()))
tick = collections.Counter(r["ticker"] for r in rows)
print("tickers", len(tick), tick.most_common(60))
lead = [(pt(r["end"]) - pt(r["created"])).total_seconds() / 3600 for r in rows if r["end"] and r["created"]]
print("hours listed before end: q10/50/90", [round(sorted(lead)[int(len(lead) * q)]) for q in (0.1, 0.5, 0.9)])
v = sorted(r["vol"] for r in rows)
print("volume q25/50/75/90 $", [round(v[int(len(v) * q)]) for q in (0.25, 0.5, 0.75, 0.9)], "sum", round(sum(v)))
print("rules vs previous close:", sum(r["desc_prev_close"] for r in rows), "of", len(rows))
print("outcomes", collections.Counter(tuple(r["outcomes"] or []) for r in rows).most_common(3))
fees = collections.Counter((pt(r["end"]).strftime("%Y-%m"), json.dumps(r["fee"], sort_keys=True)) for r in rows)
print("fees", fees.most_common(8))
snap = json.loads(SNAP.read_text())
bn = {u["sym"].removesuffix("USDT"): u["onboard"] for u in snap}
print("tickers with a Binance perp:", sum(1 for t in tick if t in bn), "of", len(tick),
      "| without:", [t for t in tick if t not in bn][:30])

# trade timing by session, counts only
random.seed(20261128)
nov = [r for r in rows if r["end"] and pt(r["end"]) >= datetime(2026, 11, 2, tzinfo=timezone.utc)]
sample = random.sample(nov, min(80, len(nov)))


def tape(r):
    out, cur = [], None
    for _ in range(30):
        q = {"condition": r["cid"], "taker_only": "true", "limit": 1000}
        if cur:
            q["cursor"] = cur
        j = c.get(f"{DATA}/trades", **q)
        data = j.get("data") or []
        out += [(int(x["timestamp"]), float(x["size"])) for x in data]
        cur = (j.get("pagination") or {}).get("next_cursor")
        if not cur or not data:
            break
    return r, out


def session(ts, end):
    """end = target day's close (16:00 ET). Open = end - 6.5 h."""
    t = datetime.fromtimestamp(ts, timezone.utc)
    opn = end - timedelta(hours=6.5)
    if t >= opn:
        return "regular"
    if t >= opn - timedelta(hours=5.5):
        return "pre 04-09:30"
    if t >= opn - timedelta(hours=13.5):
        return "overnight 20-04"
    if t >= opn - timedelta(hours=17.5):
        return "post 16-20 prior"
    return "earlier"


cnt, shares, mk = collections.Counter(), collections.Counter(), collections.Counter()
with ThreadPoolExecutor(8) as ex:
    for r, tr in ex.map(tape, sample):
        end = pt(r["end"])
        ss = set()
        for ts, sz in tr:
            s = session(ts, end)
            cnt[s] += 1
            shares[s] += sz
            ss.add(s)
        for s in ss:
            mk[s] += 1
print("sample", len(sample), "taker trades by session", dict(cnt))
print("shares by session", {k: round(v) for k, v in shares.items()})
print("markets with >=1 taker trade in session", dict(mk))
