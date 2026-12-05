"""Ops diagnosis for screen 32's candle phase (not a screen, no rule replayed).

Some college football games failed the batch candle request. For three failed events this prints the series, ESPN's
start, Kalshi's close, the request window the screen used, and the HTTP status and error text of the same request. It
prints only counts of candles, never a bid, an ask, a price, a score or a result."""
from __future__ import annotations

import gzip
import json
import urllib.error
import urllib.request

from lab import common as c

SCR = c.ROOT / "screens" / "2026-12-05-kalshi-late-leader"
K = "https://api.elections.kalshi.com/trade-api/v2"


def main() -> None:
    games = json.loads(gzip.decompress((SCR / "work" / "games.json.gz").read_bytes()))
    failed = json.loads((SCR / "work" / "candles" / "failed.json").read_text())
    by_ev = {g["event"]: g for g in games}
    out = {"failed": len(failed), "failed_by_series": {}}
    for e in failed:
        s = by_ev[e]["series"]
        out["failed_by_series"][s] = out["failed_by_series"].get(s, 0) + 1
    rows = []
    for e in list(failed)[:3]:
        g = by_ev[e]
        end = g["close"] + 120
        start = c.parse(g["start"]).timestamp() + 1800 if g.get("start") else end - 5 * 3600
        start = int(max(start, end - 8 * 3600))
        start -= start % 60
        r = {"event": e, "start": g.get("start"), "close": c.iso(g["close"]), "window_min": round((end - start) / 60),
             "tickers": sorted(g["markets"])}
        url = (f"{K}/markets/candlesticks?market_tickers={','.join(sorted(g['markets']))}&start_ts={start}"
               f"&end_ts={end}&period_interval=1")
        try:
            with urllib.request.urlopen(urllib.request.Request(url, headers=c.HEADERS), timeout=60,
                                        context=c.CTX) as resp:
                raw = resp.read()
                if resp.headers.get("Content-Encoding") == "gzip":
                    raw = gzip.decompress(raw)
                j = json.loads(raw)
                r["status"] = 200
                r["candles"] = {m["market_ticker"]: len(m.get("candlesticks") or []) for m in j.get("markets", [])}
        except urllib.error.HTTPError as ex:
            r["status"] = ex.code
            r["error"] = ex.read().decode(errors="replace")[:300]
        rows.append(r)
    out["examples"] = rows
    print(json.dumps(out, indent=1))


if __name__ == "__main__":
    main()
