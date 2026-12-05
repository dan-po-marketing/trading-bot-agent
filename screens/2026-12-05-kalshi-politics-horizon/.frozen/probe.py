"""Coverage probe (counts only) for a screen of Kalshi politics favourites bought 7-28 days before expiry.

    --run screens 2026-12-05-kalshi-politics-horizon/probe.py series      # all series: counts by category
    --run screens 2026-12-05-kalshi-politics-horizon/probe.py sample N    # N random Politics/Elections series
    --run screens 2026-12-05-kalshi-politics-horizon/probe.py shape DAYS  # the sample's events at a DAYS-back rule
    --run screens 2026-12-05-kalshi-politics-horizon/probe.py keys        # field names only, both routes

Reads only listing fields: tickers, categories, frequencies, market type, open / close / expected-expiration times.
It never reads or stores a price, a quote, a volume, a result or a settlement value. Output goes to work/."""
from __future__ import annotations

import gzip
import json
import random
import sys
import time
from collections import Counter
from concurrent.futures import ThreadPoolExecutor

from lab import common as c

HERE = c.ROOT / "screens" / "2026-12-05-kalshi-politics-horizon"
WORK = HERE / "work"
K = "https://api.elections.kalshi.com/trade-api/v2"
HOST = "api.elections.kalshi.com"
H, D = 3600, 86400
CATS = {"Politics", "Elections"}
E0, E1 = int(c.parse("2025-01-01T00:00:00Z").timestamp()), int(c.parse("2026-12-01T00:00:00Z").timestamp())
KEEP = ("ticker", "event_ticker", "market_type", "open_time", "close_time", "expected_expiration_time", "strike_type")


def wgz(path, obj) -> None:
    path.parent.mkdir(parents=True, exist_ok=True)
    tmp = path.with_suffix(path.suffix + ".tmp")
    tmp.write_bytes(gzip.compress(json.dumps(obj, separators=(",", ":")).encode()))
    tmp.replace(path)


def rgz(path):
    return json.loads(gzip.decompress(path.read_bytes()))


def ts(s) -> int:
    return int(c.parse(s).timestamp())


def get_retry(url, **q):
    for k in range(6):
        try:
            return c.get(url, **q)
        except Exception:  # noqa: BLE001 - retried in place
            if k == 5:
                raise
            time.sleep(5 * (k + 1))


def series_all() -> list[dict]:
    p = WORK / "series.json.gz"
    if p.exists():
        return rgz(p)
    out, cur = [], None
    for _ in range(60):
        q = {"limit": 1000}
        if cur:
            q["cursor"] = cur
        r = get_retry(f"{K}/series", **q)
        out += [{"t": s["ticker"], "cat": s.get("category") or "", "freq": s.get("frequency") or "",
                 "fm": s.get("fee_multiplier"), "ft": s.get("fee_type") or ""} for s in r.get("series", [])]
        cur = r.get("cursor")
        if not cur or not r.get("series"):
            break
    wgz(p, out)
    return out


def decision_hour(op: int, e: int, cl: int):
    """The candidate rule's decision time: the first full hour at or after max(open + 24 h, E - 28 d), kept only if
    it is at least 7 days before E and before the market's close."""
    base = max(op + 24 * H, e - 28 * D)
    t = -(-base // H) * H
    return t if (t <= e - 7 * D and t < cl) else None


def list_series(s: str) -> dict:
    p = WORK / "list" / f"{s}.json.gz"
    if p.exists():
        return rgz(p)
    rows = {}
    for route, extra in (("historical/markets", {}), ("markets", {"status": "settled"})):
        cur = None
        for _ in range(100):
            q = {"series_ticker": s, "limit": 1000, **extra}
            if cur:
                q["cursor"] = cur
            r = get_retry(f"{K}/{route}", **q)
            for m in r.get("markets") or []:
                rows.setdefault(m["ticker"], {**{k: m.get(k) for k in KEEP}, "route": route})
            cur = r.get("cursor")
            if not cur or not r.get("markets"):
                break
    out = {"series": s, "markets": list(rows.values())}
    wgz(p, out)
    return out


def cmd_series() -> None:
    c.set_rate(HOST, 4.0)   # Kalshi's listing routes drew HTTP 429 above about 4 a second (LEARNINGS, 2026-11-30)
    ss = series_all()
    by = Counter(s["cat"] for s in ss)
    pol = [s for s in ss if s["cat"] in CATS]
    print("series", len(ss), "| by category", dict(by.most_common(14)))
    print("politics+elections", len(pol), "| by frequency", dict(Counter(s["freq"] for s in pol).most_common()))
    print("fee multipliers", dict(Counter(str(s["fm"]) for s in pol).most_common()),
          "| fee types", dict(Counter(s["ft"] for s in pol).most_common()))


def cmd_sample(n: int) -> None:
    c.set_rate(HOST, 4.0)
    pol = sorted((s for s in series_all() if s["cat"] in CATS), key=lambda s: s["t"])
    rnd = random.Random(20261205)
    pick = rnd.sample(pol, min(n, len(pol)))
    t0 = time.monotonic()
    res = []
    with ThreadPoolExecutor(max_workers=4) as ex:
        for out in ex.map(lambda s: list_series(s["t"]), pick):
            res.append(out)
            if time.monotonic() - t0 > 17 * 60:
                print("time limit near; stopping (rerun to resume)")
                break
    cnt, by_q, by_route, ev, ser_hit = Counter(), Counter(), Counter(), set(), 0
    hold = []
    for out in res:
        hit = False
        for m in out["markets"]:
            cnt["markets_listed"] += 1
            if (m.get("market_type") or "binary") != "binary":
                cnt["not_binary"] += 1
                continue
            if not (m.get("expected_expiration_time") and m.get("open_time") and m.get("close_time")):
                cnt["missing_times"] += 1
                continue
            e = ts(m["expected_expiration_time"])
            if not (E0 <= e < E1):
                cnt["E_outside_window"] += 1
                continue
            cnt["E_in_window"] += 1
            t = decision_hour(ts(m["open_time"]), e, ts(m["close_time"]))
            if t is None:
                cnt["no_decision_hour"] += 1
                continue
            cnt["with_decision_hour"] += 1
            hit = True
            ev.add(m["event_ticker"])
            y = c.iso(c.parse(m["expected_expiration_time"]))[:7]
            by_q[y[:4] + "Q" + str((int(y[5:7]) - 1) // 3 + 1)] += 1
            by_route[m["route"]] += 1
            hold.append((min(ts(m["close_time"]), e) - t) / D)
        ser_hit += hit
    hold.sort()
    print("sampled series", len(res), "of", len(pick), "| with a candidate market", ser_hit,
          "| minutes", round((time.monotonic() - t0) / 60, 1))
    print("counts", dict(cnt))
    print("candidate events", len(ev), "| by quarter of E", dict(sorted(by_q.items())), "| by route", dict(by_route))
    if hold:
        print("days from decision to the earlier of close and E: median", round(hold[len(hold) // 2], 1),
              "p10", round(hold[len(hold) // 10], 1), "p90", round(hold[9 * len(hold) // 10], 1))
    tot = len([s for s in series_all() if s["cat"] in CATS])
    if res:
        f = tot / len(res)
        print(f"scaled to all {tot} series: about {cnt['with_decision_hour'] * f:.0f} candidate markets in "
              f"{len(ev) * f:.0f} events")


def cmd_shape(days_back: int) -> None:
    """From the cached sample listings only (no network): with the decision at the first full hour at or after
    max(open + 24 h, E - days_back), kept if at least 7 days before E and before the close, count candidate events,
    their decision months, and how many are open at once (from the event's decision hour to the earliest close among
    its candidate markets), scaled to all Politics and Elections series."""
    tot = len([s for s in series_all() if s["cat"] in CATS])
    files = sorted((WORK / "list").glob("*.json.gz"))
    ev = {}
    for p in files:
        for m in rgz(p)["markets"]:
            if (m.get("market_type") or "binary") != "binary":
                continue
            if not (m.get("expected_expiration_time") and m.get("open_time") and m.get("close_time")):
                continue
            e = ts(m["expected_expiration_time"])
            if not (E0 <= e < E1):
                continue
            op, cl = ts(m["open_time"]), ts(m["close_time"])
            base = max(op + 24 * H, e - days_back * D)
            t = -(-base // H) * H
            if not (t <= e - 7 * D and t < cl):
                continue
            k = m["event_ticker"]
            if k not in ev or t < ev[k][0]:
                ev[k] = [t, min(cl, e), 1]
            elif t == ev[k][0]:
                ev[k][1] = min(ev[k][1], min(cl, e))
                ev[k][2] += 1
    f = tot / max(len(files), 1)
    by_m = Counter(c.iso(datetime_utc(v[0]))[:7] for v in ev.values())
    holds = sorted((v[1] - v[0]) / D for v in ev.values())
    # open events at each day boundary over the window
    lo = min(v[0] for v in ev.values())
    hi = max(v[1] for v in ev.values())
    opens = []
    d = lo
    while d <= hi:
        opens.append(sum(1 for v in ev.values() if v[0] <= d < v[1]))
        d += D
    opens.sort()
    q = lambda xs, a: xs[min(len(xs) - 1, int(a * len(xs)))]
    print(f"days_back {days_back}: sampled series {len(files)} of {tot} (scale x{f:.1f})")
    print("candidate events", len(ev), "scaled", round(len(ev) * f), "| markets per event at T, median",
          sorted(v[2] for v in ev.values())[len(ev) // 2])
    print("decision month counts (sample)", dict(sorted(by_m.items())))
    print("hold days to the earliest close or E: p10/p50/p90", round(q(holds, .1), 1), round(q(holds, .5), 1),
          round(q(holds, .9), 1))
    print("open candidate events at once (sample): p25/p50/p75/p90/max", q(opens, .25), q(opens, .5), q(opens, .75),
          q(opens, .9), opens[-1], "| scaled p50", round(q(opens, .5) * f), "p75", round(q(opens, .75) * f),
          "p90", round(q(opens, .9) * f))


def cmd_keys() -> None:
    """Field names only (no values) of one settled market row on each route, and of one candle on each route."""
    c.set_rate(HOST, 4.0)
    for p in sorted((WORK / "list").glob("*.json.gz")):
        ms = rgz(p)["markets"]
        h = [m for m in ms if m["route"] == "historical/markets"]
        lv = [m for m in ms if m["route"] == "markets"]
        if h and lv:
            s = rgz(p)["series"]
            for route, m, extra in (("historical/markets", h[0], {}), ("markets", lv[0], {"status": "settled"})):
                r = get_retry(f"{K}/{route}", series_ticker=s, limit=5, **extra)
                row = next((x for x in r.get("markets") or [] if x["ticker"] == m["ticker"]), (r.get("markets") or [{}])[0])
                print(route, "market keys:", sorted(row.keys()))
                cl = ts(m["close_time"])
                url = (f"{K}/historical/markets/{m['ticker']}/candlesticks" if route.startswith("historical")
                       else f"{K}/series/{s}/markets/{m['ticker']}/candlesticks")
                j = get_retry(url, start_ts=cl - 30 * D, end_ts=cl, period_interval=60)
                cds = j.get("candlesticks") or []
                print(route, "candles:", len(cds), "| candle keys:", sorted(cds[0].keys()) if cds else None,
                      "| yes_ask keys:", sorted((cds[0].get("yes_ask") or {}).keys()) if cds else None)
            return
    print("no series in the sample has markets on both routes")


def datetime_utc(t: int):
    from datetime import datetime, timezone
    return datetime.fromtimestamp(t, timezone.utc)


if __name__ == "__main__":
    a = sys.argv[1:]
    if a and a[0] == "series":
        cmd_series()
    elif a and a[0] == "sample":
        cmd_sample(int(a[1]))
    elif a and a[0] == "shape":
        cmd_shape(int(a[1]))
    elif a and a[0] == "keys":
        cmd_keys()
    else:
        print(__doc__)
