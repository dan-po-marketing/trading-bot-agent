"""Coverage probe (after the freeze, added by --fix): why do some live events fail on the batch candle route?

    .venv/bin/python -I lab/tick.py --run screens 2026-12-20-kalshi-temp-decided/probe_routes.py

For up to 3 events in work/candles/failed.json and 1 live event that downloaded, it asks the batch route
(`/markets/candlesticks`, one event), the per-market live route (`/series/{s}/markets/{t}/candlesticks`) and the
historical route for one market each, and prints only the HTTP status, the first 200 characters of an error body, and
the number of candles returned. It never prints or stores a price, a volume, or a result."""
from __future__ import annotations

import gzip
import json
import urllib.error
import urllib.parse

from lab import common as c

HERE = c.ROOT / "screens" / "2026-12-20-kalshi-temp-decided"
WORK = HERE / "work"
K = "https://api.elections.kalshi.com/trade-api/v2"


def tryget(label, url, **q):
    try:
        r = c.get(url, **q)
        if "markets" in r:
            n = sum(len(m.get("candlesticks") or []) for m in r["markets"])
            print(f"  {label}: ok, markets {len(r['markets'])}, candles {n}")
        else:
            print(f"  {label}: ok, candles {len(r.get('candlesticks') or [])}")
    except urllib.error.HTTPError as e:
        body = ""
        try:
            body = e.read().decode()[:200]
        except Exception:  # noqa: BLE001
            pass
        print(f"  {label}: HTTP {e.code} {body}")
    except Exception as e:  # noqa: BLE001
        print(f"  {label}: error {str(e)[:200]}")


def main() -> None:
    c.set_rate("api.elections.kalshi.com", 3.5)  # basic tier 20/s published; 429s above about 4/s (LEARNINGS 11-30)
    evs = {e["event"]: e for e in json.loads(gzip.decompress((WORK / "events.json.gz").read_bytes()))}
    failed = json.loads((WORK / "candles" / "failed.json").read_text())
    live_failed = sorted(k for k in failed if evs[k]["route"] == "live")
    print("failed events by route:", {r: sum(1 for k in failed if evs[k]["route"] == r) for r in ("hist", "live")})
    print("live failed by date:", sorted({evs[k]["date"] for k in live_failed}))
    done = set()
    for p in sorted((WORK / "candles_live").glob("part-*.json.gz")):
        done |= set(json.loads(gzip.decompress(p.read_bytes())))
    print("live done by date:", sorted({evs[k]["date"] for k in done if k in evs}))
    from collections import Counter
    from datetime import datetime, timezone
    reg = Counter()
    for e in evs.values():
        closes = Counter(m["close"] for m in e["markets"].values())
        why = "regular" if e["regular"] else (
            "several closes" if len(closes) > 1 else
            ("close off the hour %s" % datetime.fromtimestamp(e["close"], timezone.utc).strftime("%M")
             if e["close"] % 3600 else "other"))
        reg[(e["route"], e["date"][:7] if e["route"] == "hist" else e["date"], why)] += 1
    for k, v in sorted(reg.items()):
        print("events", k, v)
    if "--counts" in __import__("sys").argv:
        return
    picks = live_failed[:2] + live_failed[-1:] + sorted(done)[:1]
    for k in picks:
        e = evs[k]
        a, b = e["T"] - 21600, e["T"] + 180
        tks = sorted(e["markets"])
        print(k, "failed" if k in failed else "done", "T", e["T"])
        tryget("batch, one event", f"{K}/markets/candlesticks", market_tickers=",".join(tks), start_ts=a, end_ts=b,
               period_interval=1)
        tryget("batch, one event, 3 h", f"{K}/markets/candlesticks", market_tickers=",".join(tks), start_ts=b - 10800,
               end_ts=b, period_interval=1)
        tryget("live per market", f"{K}/series/{e['series']}/markets/{urllib.parse.quote(tks[0], safe='')}/candlesticks",
               start_ts=a, end_ts=b, period_interval=1)
        tryget("historical per market", f"{K}/historical/markets/{urllib.parse.quote(tks[0], safe='')}/candlesticks",
               start_ts=a, end_ts=b, period_interval=1)


if __name__ == "__main__":
    main()
