"""Development screen of family J (README.md in this folder, written first): sell the BTC 1-day at-the-money straddle on
Deribit at 08:30 UTC, hedge hourly with BTC-PERPETUAL, settle at the next day's 08:00 delivery price. Director,
2026-11-19. Never counts toward any bar.   --run screens 2026-11-19-vrp-probe/screen.py
"""
from __future__ import annotations

import json
import math
import statistics as stats
from datetime import timedelta

from lab import common as c

HIST, LIVE = "https://history.deribit.com/api/v2/public", "https://www.deribit.com/api/v2/public"
CACHE = c.ROOT / "experiments" / "E2-endgame-favourites" / "cache" / "screen-2026-11-19-vrp"   # gitignored
HERE = c.ROOT / "screens" / "2026-11-19-vrp-probe"
FIRST, LAST = c.parse("2025-11-19T00:00:00Z"), c.parse("2026-11-17T00:00:00Z")   # entry days; expiries next day
MON = ["JAN", "FEB", "MAR", "APR", "MAY", "JUN", "JUL", "AUG", "SEP", "OCT", "NOV", "DEC"]
PRIMARY = {"hs_mult": 1.0, "opt_fee": 0.0003, "perp_fee": 0.0005}
STRESS = {"hs_mult": 2.0, "opt_fee": 0.0004, "perp_fee": 0.00075}
DELIVERY_FEE, CAP, TICK = 0.00015, 0.125, 0.0001


def ncdf(x: float) -> float:
    return 0.5 * (1 + math.erf(x / math.sqrt(2)))


def bs(S, K, sig, tau):
    """(call, put, d1) in USD, r = 0."""
    v = sig * math.sqrt(tau)
    d1 = (math.log(S / K) + 0.5 * v * v) / v
    call = S * ncdf(d1) - K * ncdf(d1 - v)
    return call, call - (S - K), d1


def code(d) -> str:
    return f"{d.day}{MON[d.month - 1]}{d:%y}"


def delivery_prices() -> dict:
    out, off = {}, 0
    while True:                                   # the endpoint returns at most 100 records a call (coverage.py)
        r = c.get(f"{LIVE}/get_delivery_prices", index_name="btc_usd", offset=off, count=100)["result"]
        for x in r.get("data", []):
            out[x["date"]] = float(x["delivery_price"])
        off += len(r.get("data", []))
        if off >= r.get("records_total", 0) or not r.get("data") or min(out) < f"{FIRST:%Y-%m-%d}":
            return out


def perp_hours() -> dict:
    """{epoch seconds of a full hour: last perpetual price before that hour} from hourly candles."""
    out, a = {}, FIRST - timedelta(days=1)
    while a < LAST + timedelta(days=2):
        b = a + timedelta(days=30)
        r = c.get(f"{LIVE}/get_tradingview_chart_data", instrument_name="BTC-PERPETUAL", resolution="60",
                  start_timestamp=int(a.timestamp() * 1000), end_timestamp=int(b.timestamp() * 1000))["result"]
        for t, cl in zip(r.get("ticks", []), r.get("close", [])):
            out[int(t // 1000) + 3600] = float(cl)      # a candle opening at t closes at t + 1 h
        a = b
    return out


def day_trades(d) -> list[dict]:
    f = CACHE / f"trades-{d:%Y-%m-%d}.json"
    if f.exists():
        return json.loads(f.read_text())
    t0 = d + timedelta(hours=8)
    r = c.get(f"{HIST}/get_last_trades_by_currency_and_time", currency="BTC", kind="option",
              start_timestamp=int(t0.timestamp() * 1000), end_timestamp=int((t0 + timedelta(hours=1)).timestamp() * 1000),
              count=1000, sorting="asc")["result"]
    nxt = code(d + timedelta(days=1))
    keep = [{k: x.get(k) for k in ("instrument_name", "price", "mark_price", "iv", "index_price", "direction")}
            for x in r.get("trades", []) if x["instrument_name"].split("-")[1] == nxt]
    f.write_text(json.dumps(keep))
    return keep


def one_day(d, tr: list[dict], deliv: dict, P: dict, cost: dict) -> dict | None:
    if not tr:
        return None
    S = stats.median(float(x["index_price"]) for x in tr)
    near = [x for x in tr if abs(float(x["instrument_name"].split("-")[2]) / S - 1) <= 0.02 and x.get("iv")]
    if not near:
        return None
    sig = stats.median(float(x["iv"]) for x in near) / 100
    sells = [float(x["mark_price"]) - float(x["price"]) for x in near if x.get("direction") == "sell"]
    hs = stats.median(sells) if sells else stats.median(abs(float(x["mark_price"]) - float(x["price"])) for x in near)
    hs = max(hs, TICK) * cost["hs_mult"]
    strikes = sorted({float(x["instrument_name"].split("-")[2]) for x in tr})
    K = min(strikes, key=lambda k: abs(k - S))
    exp = d + timedelta(days=1, hours=8)
    t_entry = d + timedelta(hours=8, minutes=30)
    tau0 = (exp - t_entry).total_seconds() / (365 * 86400)
    call, put, _ = bs(S, K, sig, tau0)
    legs = [max(call - hs * S, 0.0), max(put - hs * S, 0.0)]          # sold at the model price less a half-spread
    fees = sum(min(cost["opt_fee"] * S, CAP * max(p, 0.0)) for p in legs)
    ST = deliv.get(f"{exp:%Y-%m-%d}")
    if ST is None:
        return None
    pay = abs(ST - K)
    dfee = min(DELIVERY_FEE * ST, CAP * pay) if pay > 0 else 0.0
    # hourly hedge from 09:00 to 07:00 on expiry day, closed at 08:00
    hours = [int((d + timedelta(hours=h)).timestamp()) for h in range(9, 24 + 9)]   # 09:00 .. 08:00 next day
    if any(h not in P for h in hours):
        return None
    hedge, hcost, prev = 0.0, 0.0, 0.0
    for i, h in enumerate(hours[:-1]):
        tau = (exp.timestamp() - h) / (365 * 86400)
        _, _, d1 = bs(P[h], K, sig, tau)
        pos = 2 * ncdf(d1) - 1
        hcost += cost["perp_fee"] * abs(pos - prev) * P[h]
        hedge += pos * (P[hours[i + 1]] - P[h])
        prev = pos
    hcost += cost["perp_fee"] * abs(prev) * P[hours[-1]]
    net = sum(legs) - fees - pay - dfee + hedge - hcost
    return {"day": f"{d:%Y-%m-%d}", "S": S, "K": K, "iv": sig, "hs_btc": hs, "premium": sum(legs), "fees": fees,
            "payoff": pay, "hedge": hedge, "hedge_cost": hcost, "net_usd": net, "r": net / S,
            "move": math.log(ST / S)}


def summary(rows: list[dict]) -> dict:
    r = [x["r"] for x in rows]
    if len(r) < 2:
        return {"days": len(r)}
    m, sd = stats.mean(r), stats.stdev(r)
    rv = math.sqrt(365 * stats.mean(x["move"] ** 2 for x in rows))
    return {"days": len(r), "mean_daily_r": round(m, 6), "sd_daily_r": round(sd, 6), "t": round(m / sd * math.sqrt(len(r)), 2),
            "daily_sharpe": round(m / sd, 3), "worst_day_r": round(min(r), 5), "best_day_r": round(max(r), 5),
            "mean_iv": round(stats.mean(x["iv"] for x in rows), 4), "realized_vol_to_delivery": round(rv, 4),
            "mean_premium_r": round(stats.mean(x["premium"] / x["S"] for x in rows), 5),
            "mean_cost_r": round(stats.mean((x["fees"] + x["hedge_cost"]) / x["S"] for x in rows), 5),
            "leverage_for_5pct_month": round(0.05 / (30 * m), 2) if m > 0 else None}


def main() -> None:
    CACHE.mkdir(parents=True, exist_ok=True)
    c.set_rate("history.deribit.com", 5.0)      # no separate published limit; far below www.deribit.com's ~20/s
    deliv, P = delivery_prices(), perp_hours()
    print(f"delivery prices {len(deliv)}, perpetual hours {len(P)}")
    days, d = [], FIRST
    while d <= LAST:
        days.append(d)
        d += timedelta(days=1)
    trades = {x: day_trades(x) for x in days}
    out = {}
    for name, cost in (("primary", PRIMARY), ("stress", STRESS)):
        rows = [y for y in (one_day(x, trades[x], deliv, P, cost) for x in days) if y]
        half = [y for y in rows if y["day"] >= "2026-05-19"]
        months = {}
        for y in rows:
            months.setdefault(y["day"][:7], []).append(y["r"])
        out[name] = {"all": summary(rows), "last_6_months": summary(half),
                     "by_month_mean_r": {k: round(stats.mean(v), 5) for k, v in sorted(months.items())}}
        if name == "primary":
            worst = sorted(rows, key=lambda y: y["r"])[:3]
            out["worst_days"] = [{k: (round(v, 5) if isinstance(v, float) else v) for k, v in y.items()} for y in worst]
    p = out["primary"]["all"]
    out["_gate"] = {"rule": "mean daily net > 0 and daily Sharpe >= 0.31 at primary costs",
                    "mean_daily_r": p.get("mean_daily_r"), "daily_sharpe": p.get("daily_sharpe"),
                    "pass": bool(p.get("mean_daily_r", -1) > 0 and p.get("daily_sharpe", -1) >= 0.31)}
    (HERE / "results.json").write_text(json.dumps(out, indent=1))
    print(json.dumps(out, indent=1))


if __name__ == "__main__":
    main()
