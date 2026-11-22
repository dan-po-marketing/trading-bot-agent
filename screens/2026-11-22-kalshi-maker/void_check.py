"""Robustness check of rule E, written after the screen's result: the download dropped markets whose result was not
yes/no (void games settled at a scalar value). A forward test would hold them. Would rule E have bought any, and at
what settlement value? Same decision grid and band as screen.py."""
from __future__ import annotations

from lab import common as c

import importlib.util
spec = importlib.util.spec_from_file_location("scr", c.ROOT / "screens" / "2026-11-22-kalshi-maker" / "screen.py")
S = importlib.util.module_from_spec(spec)
spec.loader.exec_module(S)

out = []
for s in S.SERIES:
    cursor = None
    for _ in range(50):
        q = {"series_ticker": s, "status": "settled", "limit": 1000, "min_close_ts": S.W0 - 2 * 86400,
             "max_close_ts": S.W1 + 2 * 86400}
        if cursor:
            q["cursor"] = cursor
        r = c.get(f"{S.K}/markets", **q)
        out += [dict(m, _series=s) for m in r.get("markets", []) if m.get("result") not in ("yes", "no")]
        cursor = r.get("cursor")
        if not cursor or not r.get("markets"):
            break
print("non yes/no settled markets:", len(out))
for m in out:
    if not m.get("occurrence_datetime"):
        continue
    e = S.ts(m["occurrence_datetime"])
    if not (S.W0 <= e < S.W1):
        continue
    a, b = max(S.ts(m["open_time"]), e - S.PRE_START), e - S.PRE_END
    cs = c.get(f"{S.K}/series/{m['_series']}/markets/{m['ticker']}/candlesticks", start_ts=a, end_ts=b,
               period_interval=1).get("candlesticks", []) if b > a else []
    candles = sorted([x["end_period_ts"], (x.get("yes_bid") or {}).get("close_dollars"),
                      (x.get("yes_ask") or {}).get("close_dollars")] for x in cs)
    hit = None
    for t in range(((e - S.FIRST_DECISION) // S.H + 1) * S.H, e - S.PRE_END + 1, S.H):
        if t < S.ts(m["open_time"]) or t > S.ts(m["close_time"]):
            continue
        q = S.quote_at(candles, t)
        if q:
            side, bs, as_ = S.side_quote(*q)
            if S.E_LO <= as_ <= S.E_HI:
                hit = (c.iso(t), side, as_)
                break
    print(m["ticker"], m.get("result"), "settlement", m.get("settlement_value_dollars"), "| rule E would buy:", hit)
