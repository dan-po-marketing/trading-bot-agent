"""Director probe 5, 2026-11-30 (timing only): how long does one settled-markets-by-series request take, and does
Kalshi answer 429? Plain urllib, no retries, 15 sequential requests."""
from __future__ import annotations

import time
import urllib.error
import urllib.request

from lab import common as c

K = "https://api.elections.kalshi.com/trade-api/v2"
SER = ["KXHIGHNY", "KXRAIN", "KXNBAPTS", "KXHIGHCHI", "KXHIGHMIA", "KXNCAAMBTOTAL", "KXCS2GAME", "KXITFWMATCH",
       "KXNFLRECYDS", "KXHIGHAUS", "KXHIGHDEN", "KXHIGHLAX", "KXHIGHPHIL", "KXNHLGAME", "KXNBAGAME"]


def main() -> None:
    for s in SER:
        url = (f"{K}/markets?series_ticker={s}&status=settled&limit=1000&min_close_ts=1762214400"
               f"&max_close_ts=1764374400")
        t0 = time.monotonic()
        try:
            with urllib.request.urlopen(urllib.request.Request(url, headers=c.HEADERS), timeout=60,
                                        context=c.CTX) as r:
                n = len(r.read())
                code = r.status
        except urllib.error.HTTPError as e:
            n, code = 0, e.code
        print(f"{s:16s} HTTP {code} {n:9d} bytes {time.monotonic() - t0:5.2f} s", flush=True)


if __name__ == "__main__":
    main()
