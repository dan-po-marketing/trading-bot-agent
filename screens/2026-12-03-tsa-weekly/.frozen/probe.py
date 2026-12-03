"""Coverage probe for family R (partly published outcomes), Kalshi's weekly TSA series KXTSAW.

Coverage only. It prints and stores:
- the series' fee settings, settlement sources and rules text; the markets' listing fields (tickers, strike fields,
  open/close/expiration times, titles, rules text). No price, bid, ask, volume, result or settlement value;
- counts of hourly candles (all, and those with both a bid and an ask) and of trades for a sample of markets, on the
  live and the historical routes. No candle or trade value;
- for the open week's markets, the contracts resting at the best YES bid and the best NO bid (sizes only, no price);
- tsa.gov: HTTP status, table row counts and first/last dates of each yearly page, and the page's own text about when
  it is updated. No passenger number;
- Wayback Machine listing times for the TSA page (snapshot counts by year, weekday and hour), and for a sample of
  snapshots the latest date their table lists (a publication time). No passenger number.

Output: work/probe.json.
Run: .venv/bin/python -I lab/tick.py --run screens 2026-12-03-tsa-weekly/probe.py
"""
from __future__ import annotations

import html
import json
import random
import re
import statistics as st
import time
import urllib.parse
from collections import Counter, defaultdict
from datetime import datetime, timedelta, timezone
from zoneinfo import ZoneInfo

from lab import common as c

HERE = c.ROOT / "screens" / "2026-12-03-tsa-weekly"
K = "https://api.elections.kalshi.com/trade-api/v2"
ET = ZoneInfo("America/New_York")
# Kalshi basic tier: 20 reads a second published (docs.kalshi.com, rate limits); listings drew 429s above about 4 a
# second (LEARNINGS, 2026-11-30), so 3.5 a second here.
c.set_rate("api.elections.kalshi.com", 3.5)
# tsa.gov publishes no API limit; one request a second is polite for a handful of pages.
c.set_rate("www.tsa.gov", 1.0)
# web.archive.org publishes no fixed read limit for CDX and snapshots; it throttles bursts, so 0.8 a second.
c.set_rate("web.archive.org", 0.8)
KEEP = ("ticker", "event_ticker", "strike_type", "floor_strike", "cap_strike", "open_time", "close_time",
        "expected_expiration_time", "latest_expiration_time", "title", "subtitle", "yes_sub_title", "no_sub_title",
        "rules_primary", "rules_secondary", "can_close_early", "market_type", "functional_strike")
DATE = re.compile(r"\b(\d{1,2})/(\d{1,2})/(\d{4})\b")


def ts(s) -> float | None:
    return c.parse(s).timestamp() if s else None


def et(s) -> datetime | None:
    return c.parse(s).astimezone(ET) if s else None


def listing() -> list[dict]:
    rows: dict[str, dict] = {}
    for route, extra in (("markets", {"status": "settled"}), ("markets", {"status": "open"}),
                         ("markets", {}), ("historical/markets", {})):
        cur = None
        for _ in range(40):
            q = {"series_ticker": "KXTSAW", "limit": 1000, **extra}
            if cur:
                q["cursor"] = cur
            try:
                j = c.get(f"{K}/{route}", **q)
            except Exception as e:  # noqa: BLE001 - a refusal is reported
                print("listing", route, extra, "error", repr(e)[:100])
                break
            for m in j.get("markets") or []:
                r = {k: m.get(k) for k in KEEP}
                r["route"] = route
                r["is_open"] = (m.get("status") in ("active", "open", "initialized"))
                rows.setdefault(r["ticker"], r)
            cur = j.get("cursor")
            if not cur or not j.get("markets"):
                break
    return list(rows.values())


def candle_counts(tk: str, a: int, b: int) -> dict:
    out = {}
    for name, url in (("live", f"{K}/series/KXTSAW/markets/{tk}/candlesticks"),
                      ("historical", f"{K}/historical/markets/{tk}/candlesticks")):
        try:
            j = c.get(url, start_ts=a, end_ts=b, period_interval=60)
            cs = j.get("candlesticks") or []
            both = 0
            for cd in cs:
                yb, ya = cd.get("yes_bid") or {}, cd.get("yes_ask") or {}
                bc = yb.get("close_dollars", yb.get("close"))
                ac = ya.get("close_dollars", ya.get("close"))
                both += (bc not in (None, "") and ac not in (None, ""))
            out[name] = {"candles": len(cs), "with_bid_and_ask": both,
                         "keys": sorted((cs[0] or {}).keys()) if cs else []}
        except Exception as e:  # noqa: BLE001
            out[name] = {"error": repr(e)[:120]}
    return out


def trade_counts(tk: str) -> dict:
    out = {}
    for name, url in (("live", f"{K}/markets/trades"), ("historical", f"{K}/historical/trades")):
        n, cur = 0, None
        try:
            for _ in range(20):
                q = {"ticker": tk, "limit": 1000}
                if cur:
                    q["cursor"] = cur
                j = c.get(url, **q)
                n += len(j.get("trades") or [])
                cur = j.get("cursor")
                if not cur or not j.get("trades"):
                    break
            out[name] = {"trades": n}
        except Exception as e:  # noqa: BLE001
            out[name] = {"error": repr(e)[:120]}
    return out


def book_sizes(tk: str) -> dict:
    """Contracts resting at the best YES bid and at the best NO bid; prices are not kept."""
    try:
        j = c.get(f"{K}/markets/{tk}/orderbook")
    except Exception as e:  # noqa: BLE001
        return {"error": repr(e)[:120]}
    ob = j.get("orderbook_fp") or j.get("orderbook") or {}
    out = {}
    for side in ("yes", "no"):
        lv = ob.get(f"{side}_dollars") or ob.get(side) or []
        lv = [(float(p), float(s)) for p, s in lv]
        if lv:
            best = max(lv)            # the best bid is the highest price; only its size is kept
            out[f"{side}_best_size"] = best[1]
            out[f"{side}_levels"] = len(lv)
        else:
            out[f"{side}_best_size"] = None
            out[f"{side}_levels"] = 0
    return out


def strip(t: str) -> str:
    t = re.sub(r"(?is)<(script|style).*?</\1>", " ", t)
    return html.unescape(re.sub(r"\s+", " ", re.sub(r"<[^>]+>", " ", t)))


def table_dates(page: str) -> list[datetime]:
    out = []
    for cell in re.findall(r"(?is)<td[^>]*>(.*?)</td>", page):
        m = DATE.fullmatch(strip(cell).strip())
        if m:
            mo, d, y = map(int, m.groups())
            out.append(datetime(y, mo, d))
    return out


def tsa_pages() -> dict:
    out = {}
    for y in ("", "/2026", "/2025", "/2024", "/2023", "/2022", "/2021", "/2020", "/2019"):
        url = f"https://www.tsa.gov/travel/passenger-volumes{y}"
        try:
            t = c.get_text(url)
            ds = table_dates(t)
            out[y or "current"] = {"status": 200, "bytes": len(t), "rows": t.count("<tr"), "dates": len(ds),
                                   "first": min(ds).date().isoformat() if ds else None,
                                   "last": max(ds).date().isoformat() if ds else None}
            if not y:
                txt = strip(t)
                snips = []
                for m in re.finditer(r"(?i)(updat|9 ?a\.?m|weekend|holiday|business day|daily)", txt):
                    # every digit is masked: the text may run into the table, whose numbers decide outcomes
                    s = re.sub(r"\d", "#", txt[max(0, m.start() - 160): m.end() + 160])
                    if not any(s[40:120] in x for x in snips):
                        snips.append(s)
                out["schedule_text"] = snips[:8]
        except Exception as e:  # noqa: BLE001
            out[y or "current"] = {"error": repr(e)[:120]}
    return out


def cdx(url: str, y: int) -> list[tuple[str, str]]:
    q = urllib.parse.urlencode({"url": url, "output": "json", "fl": "timestamp,digest", "filter": "statuscode:200",
                                "from": str(y), "to": str(y)})
    try:
        txt = c.get_text(f"https://web.archive.org/cdx/search/cdx?{q}")
        j = json.loads(txt) if txt.strip() else []
        return [(r[0], r[1]) for r in j[1:]]
    except Exception as e:  # noqa: BLE001
        print("cdx", url, y, "error", repr(e)[:100])
        return []


def wayback() -> dict:
    out = {"years": {}}
    snaps_all = []
    for url in ("www.tsa.gov/travel/passenger-volumes", "www.tsa.gov/coronavirus/passenger-throughput"):
        for y in range(2021, 2027):
            s = cdx(url, y)
            days = Counter(x[0][:8] for x in s)
            digests = len(set(x[1] for x in s))
            out["years"][f"{url.split('/')[-1]} {y}"] = {
                "snapshots": len(s), "distinct_contents": digests, "days_with_snapshot": len(days),
                "median_a_day": st.median(days.values()) if days else 0}
            snaps_all += [(x[0], url) for x in s]
    # hours (UTC) and weekdays of snapshots in 2022-2026
    recent = [x for x in snaps_all if x[0][:4] >= "2022"]
    out["recent_by_hour_utc"] = dict(sorted(Counter(int(x[0][8:10]) for x in recent).items()))
    out["recent_by_weekday"] = dict(Counter(datetime.strptime(x[0][:8], "%Y%m%d").strftime("%a") for x in recent))
    # publication times: the latest date each sampled snapshot lists (dates only). Sample: weekday snapshots between
    # 08:00 and 14:00 ET (when the stated 9 a.m. update lands), plus weekend snapshots, seeded at random.
    morning, weekend = [], []
    for tstamp, url in recent:
        d = datetime.strptime(tstamp, "%Y%m%d%H%M%S").replace(tzinfo=timezone.utc).astimezone(ET)
        if d.weekday() < 5 and 8 <= d.hour < 14:
            morning.append((tstamp, url))
        elif d.weekday() >= 5:
            weekend.append((tstamp, url))
    rnd = random.Random(20261203)
    sample = rnd.sample(morning, min(70, len(morning))) + rnd.sample(weekend, min(16, len(weekend)))
    out["sample_pool"] = {"weekday_08_14_et": len(morning), "weekend": len(weekend)}
    rows = []
    t0 = time.monotonic()
    for tstamp, url in sample:
        if time.monotonic() - t0 > 9 * 60:
            break
        try:
            page = c.get_text(f"https://web.archive.org/web/{tstamp}id_/https://{url}")
            ds = table_dates(page)
            snap = datetime.strptime(tstamp, "%Y%m%d%H%M%S").replace(tzinfo=timezone.utc)
            if ds:
                last = max(ds)
                end_et = datetime(last.year, last.month, last.day, tzinfo=ET) + timedelta(days=1)
                s_et = snap.astimezone(ET)
                # the newest day TSA should have published by then under "Monday through Friday by 9 a.m."
                ref = s_et if s_et.hour >= 9 else s_et - timedelta(days=1)
                while ref.weekday() >= 5:
                    ref -= timedelta(days=1)
                expect = (ref - timedelta(days=1)).date()
                rows.append({"snapshot_utc": snap.isoformat(), "snapshot_et": s_et.strftime("%Y-%m-%d %a %H:%M"),
                             "latest_date": last.date().isoformat(), "latest_weekday": last.strftime("%a"),
                             "expected_by_schedule": expect.isoformat(),
                             "days_behind_schedule": (expect - last.date()).days,
                             "hours_after_day_end": round((snap - end_et).total_seconds() / 3600, 1)})
            else:
                rows.append({"snapshot_utc": snap.isoformat(), "dates": 0})
        except Exception as e:  # noqa: BLE001
            rows.append({"snapshot": tstamp, "error": repr(e)[:100]})
    out["publication_sample"] = rows
    return out


def main() -> None:
    res = {}
    # 1. series
    s = c.get(f"{K}/series/KXTSAW").get("series") or {}
    res["series"] = {k: s.get(k) for k in ("ticker", "title", "category", "frequency", "fee_type", "fee_multiplier",
                                           "settlement_sources", "contract_url", "contract_terms_url", "tags")}
    print("series", json.dumps(res["series"])[:800])
    # 2. markets
    ms = listing()
    ev = defaultdict(list)
    for m in ms:
        ev[m["event_ticker"]].append(m)
    print("markets", len(ms), "events", len(ev), "routes", dict(Counter(m["route"] for m in ms)))
    per_ev = Counter(len(v) for v in ev.values())
    res["markets"] = {"n": len(ms), "events": len(ev), "markets_per_event": dict(sorted(per_ev.items())),
                      "strike_types": dict(Counter(m["strike_type"] for m in ms)),
                      "open_now": sum(m["is_open"] for m in ms)}
    fmt = lambda d: d.strftime("%a %H:%M") if d else None  # noqa: E731
    res["markets"]["open_et"] = dict(Counter(fmt(et(m["open_time"])) for m in ms).most_common(8))
    res["markets"]["close_et"] = dict(Counter(fmt(et(m["close_time"])) for m in ms).most_common(8))
    res["markets"]["exp_et"] = dict(Counter(fmt(et(m["expected_expiration_time"])) for m in ms).most_common(8))
    life = [(ts(m["close_time"]) - ts(m["open_time"])) / 3600 for m in ms if m["open_time"] and m["close_time"]]
    res["markets"]["life_h"] = {"p10": sorted(life)[len(life) // 10], "p50": st.median(life),
                                "p90": sorted(life)[(9 * len(life)) // 10]} if life else None
    res["markets"]["events_by_close_year"] = dict(sorted(Counter(
        (max(v, key=lambda m: m["close_time"] or "")["close_time"] or "")[:4] for v in ev.values()).items()))
    evs = sorted(ev.values(), key=lambda v: v[0]["close_time"] or "")
    ex_old, ex_new = evs[0][0], evs[-1][0]
    res["examples"] = [{k: m.get(k) for k in KEEP} for m in (ex_old, evs[len(evs) // 2][0], ex_new)]
    for m in res["examples"]:
        print("example", m["event_ticker"], m["strike_type"], m["open_time"], m["close_time"],
              m["expected_expiration_time"], "|", (m["title"] or "")[:90])
        print("   rules:", (m["rules_primary"] or "")[:700])
        print("   secondary:", (m["rules_secondary"] or "")[:500])
    # strikes per event over time (counts only)
    res["strikes_by_year"] = {}
    for y in sorted(set((v[0]["close_time"] or "")[:4] for v in evs)):
        n = [len(v) for v in evs if (v[0]["close_time"] or "")[:4] == y]
        res["strikes_by_year"][y] = {"events": len(n), "median_markets": st.median(n)}
    print("strikes by year", res["strikes_by_year"])
    # 3. candles and trades for a sample: one event per year (the middle one), its middle market
    samp = []
    for y in sorted(res["strikes_by_year"]):
        vv = [v for v in evs if (v[0]["close_time"] or "")[:4] == y and not any(m["is_open"] for m in v)]
        if vv:
            v = sorted(vv[len(vv) // 2], key=lambda m: m["floor_strike"] or m["cap_strike"] or 0)
            samp.append(v[len(v) // 2])
    res["coverage_sample"] = []
    for m in samp:
        a, b = int(ts(m["open_time"])), int(ts(m["close_time"]))
        row = {"ticker": m["ticker"], "life_h": round((b - a) / 3600), "candles": candle_counts(m["ticker"], a, b),
               "trades": trade_counts(m["ticker"])}
        res["coverage_sample"].append(row)
        print("coverage", json.dumps(row)[:400])
    # 4. live book sizes on the open week
    op = [m for m in ms if m["is_open"]]
    res["open_book_sizes"] = {m["ticker"]: book_sizes(m["ticker"]) for m in op[:20]}
    print("open books", json.dumps(res["open_book_sizes"])[:900])
    # 5. tsa.gov
    res["tsa"] = tsa_pages()
    print("tsa", json.dumps(res["tsa"])[:2500])
    # 6. wayback listing times
    res["wayback"] = wayback()
    print("wayback years", json.dumps(res["wayback"]["years"]))
    print("wayback hours", res["wayback"]["recent_by_hour_utc"], res["wayback"]["recent_by_weekday"])
    for r in res["wayback"]["publication_sample"]:
        print("  pub", r)
    (HERE / "work").mkdir(parents=True, exist_ok=True)
    (HERE / "work" / "probe.json").write_text(json.dumps(res, indent=1, default=str))


if __name__ == "__main__":
    main()
