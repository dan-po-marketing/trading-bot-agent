"""Director's feasibility check for map family I, part 2 (2026-11-18). Development only; never counts.
Part 1 (feasibility.py) used the 30 most liquid coins. Large funding gaps live in thinner coins under squeeze, so this
part takes every coin with a perpetual on OKX, Gate and Hyperliquid and at least $300k of 24h volume on each, over the
last 30 days, and asks: how often is the trailing 24 h gap between two venues large, does it persist into the next
day, and what would a threshold pair book net (funding only; basis P&L and liquidations ignored, both would lower it)?"""
from __future__ import annotations

import json

import feasibility as f
from lab import common as c

DAY, H = f.DAY, f.H
MIN_VOL = 300_000
DAYS_BACK = 32


def universe_wide() -> tuple[list[str], dict]:
    _, info = f.universe()
    coins = [k for k, x in info.items() if min(x["hl_vol"], x["okx_vol"], x["gate_vol"]) >= MIN_VOL]
    print(f"coins with >= ${MIN_VOL / 1e3:.0f}k on every venue: {len(coins)}")
    return coins, info


def day_view(data: dict, d: int, look_h: int = 24):
    out = {}
    for coin, ev in data.items():
        tr = {v: f.window(ev[v], d - look_h * H, d) for v in ev}
        nx = {v: f.window(ev[v], d, d + DAY, closed_right=True) for v in ev}
        ok = [v for v in ev if tr[v] is not None and nx[v] is not None]
        if len(ok) >= 2:
            t = {v: tr[v] for v in ok}
            hi, lo = max(t, key=t.get), min(t, key=t.get)
            out[coin] = {"trail": t, "next": {v: nx[v] for v in ok}, "hi": hi, "lo": lo, "gap": t[hi] - t[lo]}
    return out


def book(views: list[tuple[int, dict]], theta: float, cap: float, slip: float, k: int = 5) -> dict:
    held: dict[str, tuple[str, str]] = {}
    units, gross, costs, entries = [], 0.0, 0.0, 0
    n = 1.0 / (k * cap)
    by_coin: dict[str, float] = {}
    for d, v in views:
        new = {}
        for coin, (hi, lo) in held.items():       # keep while the held pair's trailing gap stays positive
            x = v.get(coin)
            if x and hi in x["trail"] and lo in x["trail"] and x["trail"][hi] - x["trail"][lo] > 0:
                new[coin] = (hi, lo)
        for coin in sorted(v, key=lambda q: -v[q]["gap"]):
            if len(new) >= k or v[coin]["gap"] < theta:
                break
            if coin not in new:
                new[coin] = (v[coin]["hi"], v[coin]["lo"])
        pnl = 0.0
        for coin, (hi, lo) in held.items():
            if new.get(coin) != (hi, lo):
                cst = n * (f.FEE[hi] + f.FEE[lo] + 2 * slip)
                costs += cst; pnl -= cst; by_coin[coin] = by_coin.get(coin, 0) - cst
        for coin, (hi, lo) in new.items():
            if held.get(coin) != (hi, lo):
                cst = n * (f.FEE[hi] + f.FEE[lo] + 2 * slip)
                costs += cst; pnl -= cst; entries += 1; by_coin[coin] = by_coin.get(coin, 0) - cst
            g = n * (v[coin]["next"][hi] - v[coin]["next"][lo])
            gross += g; pnl += g; by_coin[coin] = by_coin.get(coin, 0) + g
        units.append(pnl)
        held = new
    nd = len(views)
    best = max(by_coin, key=by_coin.get) if by_coin else None
    _, t = c.mean_t(units)
    return {"days": nd, "net_month_pct": round((gross - costs) * 30 / nd, 4), "gross_pct": round(gross, 4),
            "costs_pct": round(costs, 4), "entries_per_day": round(entries / nd, 2), "t_daily": t and round(t, 2),
            "best_coin": best, "net_wo_best_month_pct": round((gross - costs - by_coin.get(best, 0)) * 30 / nd, 4),
            "invested_days_share": round(sum(1 for u in units if u != 0) / nd, 2)}


def main() -> None:
    now = c.now()
    since = int(c.day_start(now).timestamp() * 1000) - DAYS_BACK * DAY
    coins, info = universe_wide()
    data = f.load(coins, info, since)
    last = int(c.day_start(now).timestamp() * 1000) - DAY
    days = list(range(since + 2 * DAY, last + 1, DAY))
    views = [(d, day_view(data, d)) for d in days]
    print(f"days {c.iso(days[0] / 1000)[:10]} .. {c.iso(days[-1] / 1000)[:10]} ({len(days)}), coins {len(data)}")
    # persistence of large trailing gaps: next-day gap on the same venue pair
    for lo_b, hi_b in ((0.0, 0.001), (0.001, 0.003), (0.003, 0.01), (0.01, 1.0)):
        xs = [(x["gap"], x["next"][x["hi"]] - x["next"][x["lo"]]) for _, v in views for x in v.values()
              if lo_b <= x["gap"] < hi_b]
        if xs:
            m_next = sum(b for _, b in xs) / len(xs)
            print(f"trailing 24h gap {lo_b:.1%}-{hi_b:.1%}/day: {len(xs):5d} coin-days, {len(xs) / len(views):5.1f}/day, "
                  f"mean trailing {sum(a for a, _ in xs) / len(xs):.3%}, mean next-day {m_next:.3%}/day")
    top = sorted(((x["gap"], c.iso(d / 1000)[:10], coin, x["hi"], x["lo"], x["next"][x["hi"]] - x["next"][x["lo"]])
                  for d, v in views for coin, x in v.items()), reverse=True)[:15]
    print("largest trailing gaps (gap, day, coin, high venue, low venue, next-day gap):")
    for g in top:
        print(f"  {g[0]:.2%} {g[1]} {g[2]:10s} {g[3]}-{g[4]} next {g[5]:+.2%}")
    for theta in (0.001, 0.003, 0.01):
        for slip in (0.001, 0.003):
            for cap in (1.0, 2.0):
                r = book(views, theta, cap, slip)
                print(f"threshold {theta:.1%}/day, slip {slip:.1%}/leg/side, capital/notional {cap}: {json.dumps(r)}")


if __name__ == "__main__":
    main()
