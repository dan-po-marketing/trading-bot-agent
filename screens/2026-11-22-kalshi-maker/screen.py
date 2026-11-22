"""Screen 2026-11-22 (design in README.md, written before scoring): Kalshi sports game markets, favourite side.
Rule K = resting bid on the expensive side, filled only by trade-through (family K). Rule E = taker at a 0.90-0.98 ask
(family E). Usage: screen.py download   (cached, resumable)   |   screen.py analyze"""
from __future__ import annotations

import json
import math
import sys
import time
from collections import defaultdict
from concurrent.futures import ThreadPoolExecutor
from datetime import datetime, timezone

from lab import common as c

K = "https://api.elections.kalshi.com/trade-api/v2"
SERIES = ["KXNBAGAME", "KXNHLGAME", "KXNCAAMBGAME", "KXNCAAFGAME", "KXNFLGAME", "KXEPLGAME"]
W0 = int(datetime(2026, 10, 23, tzinfo=timezone.utc).timestamp())
W1 = int(datetime(2026, 11, 21, tzinfo=timezone.utc).timestamp())
CACHE = c.ROOT / "experiments" / "E2-endgame-favourites" / "cache" / "screen-2026-11-22-kalshi"
H = 3600
PRE_START, PRE_END = 30 * H, 5 * H          # data window E-30h .. E-5h
FIRST_DECISION = 29 * H                     # decisions from E-29h
STAKE = 20.0
K_LO, K_HI = 0.60, 0.95
E_LO, E_HI = 0.90, 0.98
MAKER, TAKER = 0.0175, 0.07
MAX_PAGES = 150


def ts(s) -> int:
    return int(c.parse(s).timestamp())


def list_markets() -> list[dict]:
    out = []
    for s in SERIES:
        cursor = None
        for _ in range(50):
            q = {"series_ticker": s, "status": "settled", "limit": 1000, "min_close_ts": W0 - 2 * 86400,
                 "max_close_ts": W1 + 2 * 86400}
            if cursor:
                q["cursor"] = cursor
            r = c.get(f"{K}/markets", **q)
            for m in r.get("markets", []):
                m["_series"] = s
                out.append(m)
            cursor = r.get("cursor")
            if not cursor or not r.get("markets"):
                break
    keep = [m for m in out if m.get("result") in ("yes", "no") and m.get("occurrence_datetime")
            and W0 <= ts(m["occurrence_datetime"]) < W1]
    print(f"listed {len(out)} settled markets, kept {len(keep)} in the window", flush=True)
    return keep


def fetch(m: dict) -> str:
    f = CACHE / f"m-{m['ticker']}.json"
    if f.exists():
        return "cached"
    e = ts(m["occurrence_datetime"])
    a, b = max(ts(m["open_time"]), e - PRE_START), e - PRE_END
    if b <= a:
        c.write_json(f, {"market": m, "candles": [], "trades": [], "truncated": False})
        return "empty"
    cs = c.get(f"{K}/series/{m['_series']}/markets/{m['ticker']}/candlesticks", start_ts=a, end_ts=b,
               period_interval=1).get("candlesticks", [])
    candles = [[x["end_period_ts"], (x.get("yes_bid") or {}).get("close_dollars"),
                (x.get("yes_ask") or {}).get("close_dollars")] for x in cs]
    trades, cursor, trunc = [], None, False
    for i in range(MAX_PAGES):
        q = {"ticker": m["ticker"], "limit": 1000, "min_ts": a, "max_ts": b}
        if cursor:
            q["cursor"] = cursor
        r = c.get(f"{K}/markets/trades", **q)
        for t in r.get("trades", []):
            if t.get("is_block_trade"):
                continue
            trades.append([ts(t["created_time"]), t["taker_side"], float(t["yes_price_dollars"]),
                           float(t["count_fp"])])
        cursor = r.get("cursor")
        if not cursor or not r.get("trades"):
            break
        if i == MAX_PAGES - 1:
            trunc = True
    c.write_json(f, {"market": {k: m.get(k) for k in ("ticker", "event_ticker", "_series", "open_time", "close_time",
                                                      "occurrence_datetime", "result", "yes_sub_title")},
                     "candles": candles, "trades": trades, "truncated": trunc})
    return "ok"


def download() -> None:
    CACHE.mkdir(parents=True, exist_ok=True)
    ms = list_markets()
    c.write_json(CACHE / "markets.json", [{k: m.get(k) for k in ("ticker", "event_ticker", "_series")} for m in ms])
    t0, done = time.monotonic(), defaultdict(int)
    with ThreadPoolExecutor(8) as ex:
        for i, r in enumerate(ex.map(lambda m: _safe(m), ms)):
            done[r] += 1
            if i % 250 == 0:
                print(f"{i}/{len(ms)} {dict(done)} {time.monotonic() - t0:.0f}s", flush=True)
    print("done", dict(done), f"{time.monotonic() - t0:.0f}s")


def _safe(m):
    try:
        return fetch(m)
    except Exception as e:  # noqa: BLE001
        return "err:" + type(e).__name__


# ---------------- analysis ----------------

def quote_at(candles, t):
    """YES bid/ask of the last candle ending at or before t (point in time)."""
    lo, hi, best = 0, len(candles) - 1, None
    while lo <= hi:
        mid = (lo + hi) // 2
        if candles[mid][0] <= t:
            best, lo = mid, mid + 1
        else:
            hi = mid - 1
    if best is None:
        return None
    yb, ya = candles[best][1], candles[best][2]
    if yb is None or ya is None:
        return None
    yb, ya = float(yb), float(ya)
    if yb <= 0 or ya >= 1 or ya <= yb:
        return None
    return yb, ya


def side_quote(yb, ya):
    if (yb + ya) / 2 >= 0.5:
        return "yes", yb, ya
    return "no", round(1 - ya, 4), round(1 - yb, 4)


def fee(rate, n, p):
    return rate * n * p * (1 - p)


def pnl(won, n, p, f, stress=False):
    if stress:
        f = math.ceil(f * 100 - 1e-9) / 100 + 0.01 * n
    cost = n * p + f
    return (n * (1.0 if won else 0.0) - cost), cost


def analyze() -> None:
    files = sorted(CACHE.glob("m-*.json"))
    ev = defaultdict(list)
    trunc = 0
    for f in files:
        d = c.read_json(f)
        if not d.get("market"):
            continue
        trunc += bool(d.get("truncated"))
        d["candles"].sort()
        d["trades"].sort()
        ev[d["market"]["event_ticker"]].append(d)
    print(f"events {len(ev)}, markets {sum(len(v) for v in ev.values())}, truncated trade lists {trunc}")
    K_rows, E_rows = [], []
    for et, ms in ev.items():
        ms.sort(key=lambda d: d["market"]["ticker"])
        e = ts(ms[0]["market"]["occurrence_datetime"])
        series = ms[0]["market"]["_series"]
        hours = range(((e - FIRST_DECISION) // H + 1) * H, e - PRE_END + 1, H)
        k_done = e_done = False
        for t in hours:
            if k_done and e_done:
                break
            best_fill = None
            e_cands = []
            for d in ms:
                m = d["market"]
                if t < ts(m["open_time"]) or t > ts(m["close_time"]):
                    continue
                q = quote_at(d["candles"], t)
                if not q:
                    continue
                s, bs, as_ = side_quote(*q)
                won = m["result"] == s
                if not e_done and E_LO <= as_ <= E_HI:
                    e_cands.append((as_, m["ticker"], s, won))
                if k_done or not (K_LO <= bs <= K_HI):
                    continue
                b = round(min(bs + 0.01, as_ - 0.01), 4)
                need, got, first = STAKE / b, 0.0, None
                for (tt, tside, yp, cnt) in d["trades"]:
                    if tt <= t:
                        continue
                    if tt > t + H or tt > e - PRE_END:
                        break
                    sp = yp if s == "yes" else round(1 - yp, 4)
                    if tside != s and sp < b - 1e-9:
                        got += cnt
                        first = first or tt
                        if got >= need:
                            break
                if got > 0 and (best_fill is None or first < best_fill["first"]):
                    best_fill = {"first": first, "ticker": m["ticker"], "s": s, "b": b, "n": min(got, need),
                                 "won": won, "ask": as_, "t": t, "spread": round(as_ - bs, 4)}
            if not e_done and e_cands:
                as_, tk, s, won = sorted(e_cands)[0]
                n = STAKE / as_
                f = fee(TAKER, n, as_)
                p, cost = pnl(won, n, as_, f)
                ps, costs = pnl(won, n, as_, f, stress=True)
                E_rows.append({"event": et, "series": series, "t": t, "e": e, "p": as_, "won": won, "pnl": p,
                               "cost": cost, "r": p / cost, "r_stress": ps / costs})
                e_done = True
            if best_fill and not k_done:
                bf = best_fill
                n, b = bf["n"], bf["b"]
                f = fee(MAKER, n, b)
                p, cost = pnl(bf["won"], n, b, f)
                ps, costs = pnl(bf["won"], n, b, f, stress=True)
                nt = STAKE / bf["ask"]
                ft = fee(TAKER, nt, bf["ask"])
                pt, costt = pnl(bf["won"], nt, bf["ask"], ft)
                K_rows.append({"event": et, "series": series, "t": bf["t"], "fill_ts": bf["first"], "e": e,
                               "p": b, "won": bf["won"], "n": n, "pnl": p, "cost": cost, "r": p / cost,
                               "r_stress": ps / costs, "r_ctrl": pt / costt, "spread": bf["spread"],
                               "full": abs(n - STAKE / b) < 1e-6})
                k_done = True
    out = {"K": summarize(K_rows, ctrl=True), "E": summarize(E_rows)}
    print(json.dumps(out, indent=1))
    c.write_json(c.ROOT / "screens" / "2026-11-22-kalshi-maker" / "results.json", out)


def summarize(rows, ctrl=False):
    if not rows:
        return {"n": 0}
    def block(rs):
        m, t = c.mean_t([r["r"] for r in rs])
        ms, ts_ = c.mean_t([r["r_stress"] for r in rs])
        o = {"n": len(rs), "win": round(sum(r["won"] for r in rs) / len(rs), 4),
             "avg_price": round(sum(r["p"] for r in rs) / len(rs), 4),
             "net_per_usd": round(m, 5) if m is not None else None, "t": round(t, 2) if t else None,
             "net_stress": round(ms, 5) if ms is not None else None, "t_stress": round(ts_, 2) if ts_ else None,
             "pnl_usd": round(sum(r["pnl"] for r in rs), 2), "staked_usd": round(sum(r["cost"] for r in rs), 2)}
        if ctrl:
            mc, tc = c.mean_t([r["r_ctrl"] for r in rs])
            md, td = c.mean_t([r["r"] - r["r_ctrl"] for r in rs])
            o.update(ctrl_net_per_usd=round(mc, 5) if mc is not None else None, ctrl_t=round(tc, 2) if tc else None,
                     diff=round(md, 5) if md is not None else None, diff_t=round(td, 2) if td else None,
                     full_fill_share=round(sum(r["full"] for r in rs) / len(rs), 3),
                     avg_spread=round(sum(r["spread"] for r in rs) / len(rs), 4))
        return o
    res = {"all": block(rows)}
    res["by_series"] = {s: block([r for r in rows if r["series"] == s]) for s in sorted({r["series"] for r in rows})}
    bands = [(0.6, 0.7), (0.7, 0.8), (0.8, 0.9), (0.9, 0.96)]
    res["by_band"] = {f"{a:.2f}-{b:.2f}": block([r for r in rows if a <= r["p"] < b])
                      for a, b in bands if any(a <= r["p"] < b for r in rows)}
    mid = sorted(r["e"] for r in rows)[len(rows) // 2]
    res["halves"] = {"first": block([r for r in rows if r["e"] < mid]), "second": block([r for r in rows if r["e"] >= mid])}
    # daily book on a $1,000 bank: realized at each game's expected end; capital in use from decision to end
    day = defaultdict(float)
    for r in rows:
        day[datetime.fromtimestamp(r["e"], timezone.utc).strftime("%Y-%m-%d")] += r["pnl"]
    ds = sorted(day)
    dm, dt = c.mean_t([day[d] / 1000 for d in ds])
    ev = sorted([(r["t"], r["cost"]) for r in rows] + [(r["e"], -r["cost"]) for r in rows])
    use, peak = 0.0, 0.0
    for _, x in ev:
        use += x
        peak = max(peak, use)
    res["bank"] = {"days": len(ds), "net_pct_total": round(sum(day.values()) / 1000 * 100, 2),
                   "monthly_pct": round(sum(day.values()) / 1000 * 100 * 30 / max(len(ds), 1), 2),
                   "daily_t": round(dt, 2) if dt else None, "peak_capital_usd": round(peak, 2),
                   "best_day_usd": round(max(day.values()), 2)}
    by_ev = sorted(rows, key=lambda r: -r["pnl"])
    res["wo_best_event_pnl"] = round(sum(r["pnl"] for r in by_ev[1:]), 2)
    return res


if __name__ == "__main__":
    {"download": download, "analyze": analyze}[sys.argv[1]]()
