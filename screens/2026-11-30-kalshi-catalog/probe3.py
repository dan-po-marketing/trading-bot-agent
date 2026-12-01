"""Director probe 3, 2026-11-30 (coverage and costs only; no price compared with any result).
1. Market timing by kind of series: open, close, expected expiration, settlement; markets per event.
2. The batch candlestick route (`GET /markets/candlesticks`, up to 100 tickers, 10,000 periods a request): does an
   hourly candle carry the YES bid and ask, also in hours without trades (price null)? How often is a market's quote
   two-sided 24 h before its expected expiration, and how wide is the spread there (a cost, not a result)?"""
from __future__ import annotations

import statistics as st
from collections import Counter
from datetime import datetime, timezone

from lab import common as c

K = "https://api.elections.kalshi.com/trade-api/v2"
W0 = int(datetime(2026, 11, 13, tzinfo=timezone.utc).timestamp())
W1 = int(datetime(2026, 11, 27, tzinfo=timezone.utc).timestamp())
H = 3600
SERIES = ["KXNBAGAME", "KXNBAPTS", "KXNCAAMBSPREAD", "KXNCAAMBTOTAL", "KXNFLFIRSTTD", "KXITFWMATCH", "KXATPCHALLENGERMATCH",
          "KXHIGHNY", "KXRAIN", "KXDANCINGWITHTHESTARS", "KXDSENATESEATS", "KXCS2GAME", "KXNFLRECYDS", "KXESOCCERGAME"]


def ts(s):
    return int(c.parse(s).timestamp())


def list_settled(series):
    out, cursor = [], None
    for _ in range(20):
        q = {"series_ticker": series, "status": "settled", "limit": 1000, "min_close_ts": W0, "max_close_ts": W1}
        if cursor:
            q["cursor"] = cursor
        r = c.get(f"{K}/markets", **q)
        out += r.get("markets", [])
        cursor = r.get("cursor")
        if not cursor or not r.get("markets"):
            break
    return out


def f(x):
    return None if x in (None, "") else float(x)


def main() -> None:
    allm = []
    for s in SERIES:
        ms = list_settled(s)
        if not ms:
            print(f"{s}: none")
            continue
        life = [(ts(m["expected_expiration_time"]) - ts(m["open_time"])) / H for m in ms if m.get("expected_expiration_time")]
        cl = [(ts(m["close_time"]) - ts(m["expected_expiration_time"])) / H for m in ms if m.get("expected_expiration_time")]
        st_ = [(ts(m["settlement_ts"]) - ts(m["expected_expiration_time"])) / H for m in ms
               if m.get("settlement_ts") and m.get("expected_expiration_time")]
        per_ev = Counter(Counter(m["event_ticker"] for m in ms).values())
        print(f"{s}: {len(ms)} markets, {len(set(m['event_ticker'] for m in ms))} events; open->exp h median "
              f"{st.median(life):.1f} (p10 {sorted(life)[len(life) // 10]:.1f}); close-exp h median {st.median(cl):.1f}; "
              f"settle-exp h median {st.median(st_) if st_ else float('nan'):.2f}; markets/event {dict(sorted(per_ev.items())[:8])}")
        m = ms[0]
        print("   e.g.", m["ticker"], "open", m["open_time"], "exp", m.get("expected_expiration_time"), "close",
              m["close_time"], "settled", m.get("settlement_ts"), "|", (m.get("yes_sub_title") or "")[:50])
        for m in ms[:200]:
            if m.get("expected_expiration_time"):
                allm.append((s, m))
    # batch hourly candles for up to 100 markets of each series, over the 100 hours before expected expiration
    print("\nhourly candles via the batch route (quote 24 h before expected expiration):")
    for s in SERIES:
        ms = [m for s0, m in allm if s0 == s][:100]
        if not ms:
            continue
        e_max = max(ts(m["expected_expiration_time"]) for m in ms)
        e_min = min(ts(m["expected_expiration_time"]) for m in ms)
        # keep the request within 10,000 periods: hours spanned x tickers
        span_h = max(1, 10000 // len(ms))
        a = max(e_min - 30 * H, e_max - span_h * H + H)
        try:
            r = c.get(f"{K}/markets/candlesticks", market_tickers=",".join(m["ticker"] for m in ms), start_ts=a,
                      end_ts=e_max, period_interval=60)
        except Exception as e:  # noqa: BLE001
            print(f"  {s}: error {repr(e)[:200]}")
            continue
        got = {x["market_ticker"]: x.get("candlesticks", []) for x in r.get("markets", [])}
        n_c = n_q = n_qonly = n_two = 0
        spreads, at24 = [], 0
        for m in ms:
            cs = got.get(m["ticker"], [])
            n_c += len(cs)
            for x in cs:
                yb = f((x.get("yes_bid") or {}).get("close_dollars"))
                ya = f((x.get("yes_ask") or {}).get("close_dollars"))
                pr = f((x.get("price") or {}).get("close_dollars"))
                if yb is not None or ya is not None:
                    n_q += 1
                    if pr is None:
                        n_qonly += 1
            t24 = (ts(m["expected_expiration_time"]) - 24 * H) // H * H
            last = [x for x in cs if x["end_period_ts"] <= t24]
            if last:
                x = last[-1]
                yb = f((x.get("yes_bid") or {}).get("close_dollars"))
                ya = f((x.get("yes_ask") or {}).get("close_dollars"))
                if yb is not None and ya is not None and 0 < yb < ya < 1:
                    n_two += 1
                    spreads.append(ya - yb)
                at24 += 1
        print(f"  {s:22s} markets {len(ms):3d}, hours asked {(e_max - a) // H}, candles {n_c}, with a quote {n_q}, "
              f"quote but no trade {n_qonly}; a candle by exp-24h {at24}, two-sided there {n_two}, "
              f"spread median {st.median(spreads) if spreads else float('nan'):.3f}")
    # one market: minute vs hourly candles over the same 6 hours
    s, m = next(((s, m) for s, m in allm if s == "KXNBAPTS"), allm[0])
    e = ts(m["expected_expiration_time"])
    a, b = e - 30 * H, e - 24 * H
    r1 = c.get(f"{K}/series/{s}/markets/{m['ticker']}/candlesticks", start_ts=a, end_ts=b, period_interval=1)
    r60 = c.get(f"{K}/series/{s}/markets/{m['ticker']}/candlesticks", start_ts=a, end_ts=b, period_interval=60)
    print(f"\n{m['ticker']}: minute candles {len(r1.get('candlesticks', []))}, hourly {len(r60.get('candlesticks', []))}")
    for x in r60.get("candlesticks", [])[:8]:
        print("   hourly", x["end_period_ts"], (x.get("yes_bid") or {}).get("close_dollars"),
              (x.get("yes_ask") or {}).get("close_dollars"), (x.get("price") or {}).get("close_dollars"), x.get("volume_fp"))


if __name__ == "__main__":
    main()
