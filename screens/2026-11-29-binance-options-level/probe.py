"""Level probe 2026-11-29 (director, slot-free run): are Binance's option bids rich against realized volatility?

Why: family J (volatility premium) was blocked because Binance option prices were not visible from runners. The Mac
fetcher has recorded them hourly since 2026-11-28 23:00 UTC. Screen #17 measured only BTC 1-day options on Deribit
(1-day IV 37.6% against 41.0% realized). Binance also lists BNB, SOL, XRP, DOGE, gold and silver options, which no
screen has seen. A seller hits the bid, so the question for J is whether Binance's bid IVs sit far above realized
volatility. J's forward power needs about 9+ volatility points of premium after costs (map log 2026-11-19).

What it prints (levels only; no strategy is replayed):
  1. per underlying, at each Mac snapshot, the at-the-money option of the nearest expiry with >= 6 h left:
     bid, ask and mark IV (call and put averaged where both quote), hours to expiry, 24 h trades;
  2. trailing realized volatility from Binance hourly closes (spot, or the perp archive for gold and silver), 7 and
     30 days, annualized with 365 x 24 hours;
  3. for BTC and ETH, Deribit's trade IVs on the same expiry within 1.5% of the index and 30 minutes of the snapshot.

    .venv/bin/python -I lab/tick.py --run screens 2026-11-29-binance-options-level/probe.py
"""
from __future__ import annotations

import csv
import io
import json
import math
import statistics as st
import urllib.error
import urllib.request
import zipfile
from collections import defaultdict
from datetime import datetime, timedelta, timezone
from pathlib import Path

from lab import common as c
from lab import mac

OUT = Path(__file__).resolve().parent / "probe.json"
# history.deribit.com: public, non-matching engine limit about 20 req/s -> 5/s here.
c.set_rate("history.deribit.com", 5.0)

SPOT = {"BTC": "BTCUSDT", "ETH": "ETHUSDT", "BNB": "BNBUSDT", "SOL": "SOLUSDT", "XRP": "XRPUSDT", "DOGE": "DOGEUSDT"}
PERP = {"XAU": "XAUUSDT", "XAG": "XAGUSDT"}


def parse_sym(s: str):
    u, exp, k, side = s.split("-")
    t = datetime.strptime(exp, "%y%m%d").replace(hour=8, tzinfo=timezone.utc)   # Binance options expire 08:00 UTC
    return u, t, float(k), side


def realized(closes: list[float]) -> float | None:
    r = [math.log(b / a) for a, b in zip(closes, closes[1:]) if a > 0 and b > 0]
    if len(r) < 24:
        return None
    return math.sqrt(sum(x * x for x in r) / len(r) * 365 * 24)


def spot_closes(sym: str, end: datetime, days: int) -> list[float]:
    out, start = [], int((end - timedelta(days=days)).timestamp() * 1000)
    while True:
        rows = c.get("https://data-api.binance.vision/api/v3/klines", symbol=sym, interval="1h", startTime=start,
                     limit=1000)
        out += [float(r[4]) for r in rows if r[0] < end.timestamp() * 1000]
        if len(rows) < 1000:
            return out
        start = rows[-1][0] + 1


def perp_closes(sym: str, end: datetime, days: int) -> list[float]:
    out = []
    d = (end - timedelta(days=days)).date()
    while d < end.date():
        url = f"https://data.binance.vision/data/futures/um/daily/klines/{sym}/1h/{sym}-1h-{d}.zip"
        try:
            raw = c._send(urllib.request.Request(url, headers=c.HEADERS))
            z = zipfile.ZipFile(io.BytesIO(raw))
            for row in csv.reader(io.StringIO(z.read(z.namelist()[0]).decode())):
                if row and row[0].isdigit():
                    out.append(float(row[4]))
        except urllib.error.HTTPError:
            pass
        d += timedelta(days=1)
    return out


def main() -> None:
    marks = list(mac.records("binance-options-mark"))
    ticks = {r["fetched_at"][:13]: r for r in mac.records("binance-options-ticker")}
    snaps = defaultdict(list)   # underlying -> rows per snapshot
    for m in marks:
        t = c.parse(m["fetched_at"])
        tk = ticks.get(m["fetched_at"][:13])
        if not tk:
            continue
        trow = {r["symbol"]: r for r in tk["rows"]}
        by_u = defaultdict(list)
        for r in m["rows"]:
            u, exp, k, side = parse_sym(r["symbol"])
            x = trow.get(r["symbol"])
            if not x:
                continue
            by_u[u].append((exp, k, side, r, x))
        for u, rows in by_u.items():
            idx = float(rows[0][4]["exercisePrice"])
            exps = sorted({e for e, *_ in rows if (e - t).total_seconds() >= 6 * 3600})
            if not exps:
                continue
            e0 = exps[0]
            ks = sorted({k for e, k, *_ in rows if e == e0}, key=lambda k: abs(k - idx))
            k0 = ks[0]
            legs = [(side, r, x) for e, k, side, r, x in rows if e == e0 and k == k0]
            bid = [float(r["bidIV"]) for _, r, _ in legs if float(r["bidIV"] or 0) > 0]
            ask = [float(r["askIV"]) for _, r, _ in legs if float(r["askIV"] or 0) > 0]
            mk = [float(r["markIV"]) for _, r, _ in legs if float(r["markIV"] or 0) > 0]
            trades = sum(int(x["tradeCount"] or 0) for e, k, side, r, x in rows if e == e0)
            snaps[u].append({"t": m["fetched_at"], "exp": e0.strftime("%m-%d"), "h_left": round((e0 - t).total_seconds() / 3600, 1),
                             "index": idx, "strike": k0, "bid_iv": st.mean(bid) if bid else None,
                             "ask_iv": st.mean(ask) if ask else None, "mark_iv": st.mean(mk) if mk else None,
                             "trades_24h_expiry": trades})
    end = c.now().replace(minute=0, second=0, microsecond=0)
    rv = {}
    for u in list(SPOT) + list(PERP):
        try:
            cl = spot_closes(SPOT[u], end, 30) if u in SPOT else perp_closes(PERP[u], end, 31)
        except Exception as e:  # noqa: BLE001 - a probe reports every failure
            print(u, "realized: error", repr(e)[:160])
            continue
        rv[u] = {"rv7": realized(cl[-7 * 24:]), "rv30": realized(cl[-30 * 24:]), "hours": len(cl)}
    # Deribit trades near each snapshot, same expiry, strike within 1.5% of the index
    der = defaultdict(list)
    for u in ("BTC", "ETH"):
        for s in snaps.get(u, []):
            t = c.parse(s["t"])
            try:
                r = c.get("https://history.deribit.com/api/v2/public/get_last_trades_by_currency_and_time",
                          currency=u, kind="option", count=1000,
                          start_timestamp=int((t - timedelta(minutes=30)).timestamp() * 1000),
                          end_timestamp=int((t + timedelta(minutes=30)).timestamp() * 1000))
            except Exception as e:  # noqa: BLE001
                print(u, s["t"], "deribit error", repr(e)[:160])
                continue
            want = datetime.strptime("26" + s["exp"].replace("-", ""), "%y%m%d").strftime("%-d%b%y").upper()
            ivs = []
            for tr in r.get("result", {}).get("trades", []):
                parts = tr["instrument_name"].split("-")
                if len(parts) == 4 and parts[1] == want and abs(float(parts[2]) / s["index"] - 1) <= 0.015:
                    ivs.append(float(tr["iv"]))
            der[u].append({"t": s["t"], "n": len(ivs), "iv_median": st.median(ivs) if ivs else None})
    out = {"snaps": snaps, "realized": rv, "deribit": der}
    OUT.write_text(json.dumps(out, indent=1, default=str))
    print("realized vol (annualized, hourly closes):")
    for u, v in rv.items():
        print(f"  {u:5s} rv7 {v['rv7'] and round(100 * v['rv7'], 1)}%  rv30 {v['rv30'] and round(100 * v['rv30'], 1)}%  hours {v['hours']}")
    print("Binance ATM nearest expiry (>= 6 h), per snapshot: bid / mark / ask IV %, hours left, trades on that expiry 24 h")
    for u, rows in snaps.items():
        print(f"== {u}")
        for s in rows:
            f = lambda v: "  -  " if v is None else f"{100 * v:5.1f}"
            print(f"  {s['t'][5:16]} exp {s['exp']} h {s['h_left']:5.1f} K {s['strike']:>9} idx {s['index']:>10.4f}  "
                  f"{f(s['bid_iv'])} / {f(s['mark_iv'])} / {f(s['ask_iv'])}  trades {s['trades_24h_expiry']}")
        b = [s["bid_iv"] for s in rows if s["bid_iv"]]
        mk = [s["mark_iv"] for s in rows if s["mark_iv"]]
        a = [s["ask_iv"] for s in rows if s["ask_iv"]]
        rvv = rv.get(u, {})
        print(f"  median bid {b and round(100 * st.median(b), 1)}  mark {mk and round(100 * st.median(mk), 1)}  "
              f"ask {a and round(100 * st.median(a), 1)}  (quoted bids {len(b)}/{len(rows)})  "
              f"rv7 {rvv.get('rv7') and round(100 * rvv['rv7'], 1)}  rv30 {rvv.get('rv30') and round(100 * rvv['rv30'], 1)}")
    print("Deribit trade IV, same expiry, strike within 1.5% of index, +-30 min:")
    for u, rows in der.items():
        for d in rows:
            print(f"  {u} {d['t'][5:16]} n {d['n']:3d} median {d['iv_median']}")


main()
