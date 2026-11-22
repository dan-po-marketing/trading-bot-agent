"""Director's feasibility check for map family I (cross-venue funding spreads), 2026-11-18. Development only: it decides
whether the family can plausibly reach the lab bar; it never counts toward any bar.

Question: on coins listed as perpetuals on OKX, Gate and Hyperliquid, how large is the funding spread between the
highest- and lowest-paying venue, how much of a trailing spread survives into the next day, and what would a
delta-neutral pair book (short the high venue, long the low venue) net after taker costs?
Ignored here (both would only lower the result): basis P&L between the two perps, and liquidations.
"""
from __future__ import annotations

import json
import time

from lab import common as c

OKX, GATE, HL = "https://www.okx.com/api/v5", "https://api.gateio.ws/api/v4", "https://api.hyperliquid.xyz/info"
# Hyperliquid: 1,200 weight per minute per IP; fundingHistory weighs 20 plus 1 per 20 rows returned (500 rows: ~45).
# 90% of 1,200 / 45 = 24 calls a minute = 0.4/s.
c.set_rate("api.hyperliquid.xyz", 0.4)
DAY, H = 86_400_000, 3_600_000
CACHE = c.ROOT / "experiments" / "E2-endgame-favourites" / "cache"
FEE = {"okx": 0.0005, "gate": 0.0005, "hl": 0.00045}       # taker, perpetuals, regular tier
SLIP = 0.0005                                               # per leg and side, primary
DAYS_BACK = 62
N_COINS = 30


def hl_name(n: str) -> str:
    return n[1:] if n.startswith("k") and n[1:].isupper() else n


def universe() -> tuple[list[str], dict]:
    meta, ctxs = c.post(HL, {"type": "metaAndAssetCtxs"})
    hl = {}
    for u, x in zip(meta["universe"], ctxs):
        if not u.get("isDelisted"):
            hl[hl_name(u["name"])] = {"raw": u["name"], "vol": float(x.get("dayNtlVlm") or 0)}
    okx = {}
    for t in c.get(f"{OKX}/market/tickers", instType="SWAP")["data"]:
        if t["instId"].endswith("-USDT-SWAP"):
            okx[t["instId"][:-10]] = float(t.get("volCcy24h") or 0) * float(t.get("last") or 0)
    gate = {}
    for t in c.get(f"{GATE}/futures/usdt/tickers"):
        if t["contract"].endswith("_USDT"):
            gate[t["contract"][:-5]] = float(t.get("volume_24h_quote") or t.get("volume_24h_settle") or 0)
    both = [k for k in hl if k in okx and k in gate and k not in ("USDC", "USDT", "USDE", "FDUSD")]
    ranked = sorted(both, key=lambda k: -min(hl[k]["vol"], okx[k], gate[k]))
    info = {k: {"hl_vol": hl[k]["vol"], "okx_vol": okx[k], "gate_vol": gate[k], "hl_raw": hl[k]["raw"]} for k in ranked}
    print(f"listed on all three: {len(both)}; taking the top {N_COINS} by the thinnest venue's 24h volume")
    return ranked[:N_COINS], info


def okx_funding(coin: str, since: int) -> list[tuple[int, float]]:
    out, after = [], None
    while True:
        q = {"instId": f"{coin}-USDT-SWAP", "limit": 100, **({"after": after} if after else {})}
        rows = c.get(f"{OKX}/public/funding-rate-history", **q)["data"]
        if not rows:
            break
        out += [(int(r["fundingTime"]), float(r.get("realizedRate") or r["fundingRate"])) for r in rows]
        after = min(int(r["fundingTime"]) for r in rows)
        if after <= since or len(rows) < 100:
            break
    return sorted({x for x in out if x[0] >= since})


def gate_funding(coin: str, since: int) -> list[tuple[int, float]]:
    out, to = set(), int(time.time())
    while True:
        rows = c.get(f"{GATE}/futures/usdt/funding_rate", contract=f"{coin}_USDT", limit=1000,
                     **{"from": since // 1000, "to": to})
        out |= {(int(r["t"]) * 1000, float(r["r"])) for r in rows}
        if len(rows) < 1000:
            break
        to = min(int(r["t"]) for r in rows) - 1
        if to * 1000 < since:
            break
    return sorted(x for x in out if x[0] >= since)


def hl_funding(raw: str, since: int) -> list[tuple[int, float]]:
    out, start = [], since
    while True:
        rows = c.post(HL, {"type": "fundingHistory", "coin": raw, "startTime": start})
        if not rows:
            break
        out += [(int(r["time"]), float(r["fundingRate"])) for r in rows]
        start = max(int(r["time"]) for r in rows) + 1
        if len(rows) < 500:
            break
    return sorted(set(out))


def load(coins: list[str], info: dict, since: int) -> dict:
    path = CACHE / f"funding-{c.iso(since / 1000)[:10]}.json"
    have = c.read_json(path, {})
    for k in coins:
        if k in have:
            continue
        have[k] = {"okx": okx_funding(k, since), "gate": gate_funding(k, since), "hl": hl_funding(info[k]["hl_raw"], since)}
        c.write_json(path, have)
    return {k: {v: [tuple(x) for x in have[k][v]] for v in ("okx", "gate", "hl")} for k in coins}


def window(ev, lo, hi, closed_right=False) -> float | None:
    xs = [r for t, r in ev if (lo < t <= hi if closed_right else lo <= t < hi)]
    return sum(xs) if xs else None


def run(data: dict, days: list[int], look_h: int, cap: float, k: int = 5, keep_rank: int = 10,
        min_spread: float = 0.0, oracle: bool = False) -> dict:
    held: dict[str, tuple[str, str]] = {}
    gross = costs = 0.0
    entries, units, trail_sel, next_sel = 0, [], [], []
    for d in days:
        trail, nxt = {}, {}
        for coin, ev in data.items():
            tr = {v: window(ev[v], d - look_h * H, d) for v in ev}
            nx = {v: window(ev[v], d, d + DAY, closed_right=True) for v in ev}
            ok = [v for v in ev if tr[v] is not None and nx[v] is not None]
            if len(ok) < 2:
                continue
            trail[coin], nxt[coin] = {v: tr[v] for v in ok}, {v: nx[v] for v in ok}
        def best(coin, src):
            t = src[coin]
            hi, lo = max(t, key=t.get), min(t, key=t.get)
            return t[hi] - t[lo], hi, lo
        src = nxt if oracle else trail
        ranked = sorted(src, key=lambda x: -best(x, src)[0])
        rank = {x: i for i, x in enumerate(ranked)}
        new_held = {}
        for coin, (hi, lo) in held.items():
            if coin in rank and rank[coin] < keep_rank and hi in src[coin] and lo in src[coin] \
                    and src[coin][hi] - src[coin][lo] > 0:
                new_held[coin] = (hi, lo)
        for coin in ranked:
            if len(new_held) >= k:
                break
            s, hi, lo = best(coin, src)
            if coin not in new_held and s > min_spread:
                new_held[coin] = (hi, lo)
        n = 1.0 / (k * cap)                       # notional per pair, as a share of the bank
        day_pnl = 0.0
        for coin, (hi, lo) in held.items():       # exits
            if new_held.get(coin) != (hi, lo):
                costs += n * (FEE[hi] + FEE[lo] + 2 * SLIP)
                day_pnl -= n * (FEE[hi] + FEE[lo] + 2 * SLIP)
        for coin, (hi, lo) in new_held.items():
            if held.get(coin) != (hi, lo):        # entries
                costs += n * (FEE[hi] + FEE[lo] + 2 * SLIP)
                day_pnl -= n * (FEE[hi] + FEE[lo] + 2 * SLIP)
                entries += 1
            g = n * (nxt[coin][hi] - nxt[coin][lo])
            gross += g
            day_pnl += g
            trail_sel.append(trail[coin][hi] - trail[coin][lo] if coin in trail and hi in trail[coin] and lo in trail[coin] else 0)
            next_sel.append(nxt[coin][hi] - nxt[coin][lo])
        units.append(day_pnl)
        held = new_held
    nd = len(days)
    m, t = c.mean_t(units)
    return {"days": nd, "gross_pct": gross, "costs_pct": costs, "net_pct": gross - costs,
            "net_month_pct": (gross - costs) * 30 / nd, "entries_per_day": entries / nd, "t_daily": t,
            "sel_trail_apr": (sum(trail_sel) / len(trail_sel)) * 365 / (look_h / 24) if trail_sel else None,
            "sel_next_apr": (sum(next_sel) / len(next_sel)) * 365 if next_sel else None}


def main() -> None:
    now = c.now()
    since = int(c.day_start(now).timestamp() * 1000) - DAYS_BACK * DAY
    coins, info = universe()
    for k in coins:
        x = info[k]
        print(f"  {k:8s} vol24h  HL ${x['hl_vol'] / 1e6:8.1f}M  OKX ${x['okx_vol'] / 1e6:8.1f}M  Gate ${x['gate_vol'] / 1e6:8.1f}M")
    data = load(coins, info, since)
    last = int(c.day_start(now).timestamp() * 1000) - DAY
    days = list(range(since + 15 * DAY, last + 1 - DAY + DAY, DAY))
    days = [d for d in days if d + DAY <= int(now.timestamp() * 1000) - 2 * H]
    print(f"days {c.iso(days[0] / 1000)[:10]} .. {c.iso(days[-1] / 1000)[:10]} ({len(days)})")
    # 1) systematic venue gaps, coin-days where both venues have a full day
    for a, b in (("hl", "okx"), ("hl", "gate"), ("gate", "okx")):
        diffs = []
        for coin, ev in data.items():
            for d in days:
                x, y = window(ev[a], d, d + DAY, True), window(ev[b], d, d + DAY, True)
                if x is not None and y is not None:
                    diffs.append(x - y)
        m, t = c.mean_t(diffs)
        pos = sum(v > 0 for v in diffs) / len(diffs)
        print(f"{a}-{b}: mean {m * 365:+.1%} APR over {len(diffs)} coin-days, {pos:.0%} positive, t {t:.1f}; "
              f"mean |gap| {sum(abs(v) for v in diffs) / len(diffs) * 365:.1%} APR")
    # 2) per-coin average daily funding by venue (APR)
    print("per-coin mean funding, APR (okx / gate / hl), over the window:")
    for coin, ev in data.items():
        row = []
        for v in ("okx", "gate", "hl"):
            xs = [window(ev[v], d, d + DAY, True) for d in days]
            xs = [x for x in xs if x is not None]
            row.append(f"{sum(xs) / len(xs) * 365:+7.1%}" if xs else "    n/a")
        print(f"  {coin:8s} " + " / ".join(row))
    # 3) the pair book
    for look_h in (72, 336):
        for cap in (1.0, 2 / 3):
            r = run(data, days, look_h, cap)
            print(f"pair book, lookback {look_h} h, capital/notional {cap:.2f}: " + json.dumps(
                {k: (round(v, 4) if isinstance(v, float) else v) for k, v in r.items()}))
    r = run(data, days, 72, 1.0, oracle=True)
    print("ORACLE (perfect next-day foresight, cap 1.0): " + json.dumps({k: (round(v, 4) if isinstance(v, float) else v)
                                                                         for k, v in r.items()}))
    # 4) E1 audit: spot vs swap daily highs on OKX for the coins the E1 test window liquidated
    for coin in ("BREV", "MMT", "HUMA"):
        for inst in (f"{coin}-USDT", f"{coin}-USDT-SWAP"):
            rows = c.get(f"{OKX}/market/history-candles", instId=inst, bar="1Dutc", limit=5)["data"]
            print(inst, [(c.iso(int(r[0]) / 1000)[5:10], "o", r[1], "h", r[2], "c", r[4]) for r in rows[1:4]])


if __name__ == "__main__":
    main()
