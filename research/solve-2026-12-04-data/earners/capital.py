"""Capital at work and per-market P&L, rebuilt from a wallet's activity feed and Gamma resolutions.

Rule (an estimate): capital at work at time t = sum over markets of the remaining average-cost basis of the outcome
tokens the wallet holds, counted from the buy/split until the tokens are sold, merged or redeemed, or until the
market resolves (Gamma closedTime), whichever comes first. Splits put half the cash on each outcome; merges and sells
take out cost at average cost. A sell or merge larger than the holding we saw (tokens bought before 2026-04-01 or
received by transfer) is clipped and its dollars are counted as "orphan". Neg-risk CONVERSION rows are ignored.
Primary estimate per half ("cap"): the mean over the half's 60 days of each day's MAXIMUM capital at work (a day with
nothing at work counts as 0). Also returned: the time-weighted average ("cap_tw", tiny for wallets that hold 5-15
minute markets) and the half's single peak ("peak"). Idle cash is never counted.
"""
import json
from datetime import datetime, timezone

T0, T1, T2 = 1785888000, 1791072000, 1796256000


def parse_ts(s):
    if not s:
        return None
    s = str(s).replace(" ", "T")
    if s.endswith("+00"):
        s += ":00"
    try:
        d = datetime.fromisoformat(s.replace("Z", "+00:00"))
    except ValueError:
        return None
    return int((d if d.tzinfo else d.replace(tzinfo=timezone.utc)).timestamp())


def payout(g):
    try:
        p = [float(x) for x in json.loads(g.get("prices") or "[]")]
    except (TypeError, ValueError):
        return None
    if len(p) == 2 and g.get("closed") and all(x in (0.0, 0.5, 1.0) for x in p):
        return p
    return None


def tok_index(g):
    try:
        return {t: i for i, t in enumerate(json.loads(g.get("tokens") or "[]"))}
    except (TypeError, ValueError):
        return {}


def rebuild(rows, gm, probe_ts=()):
    """rows: compact activity rows [ts,type,cid,token,side,size,usdc,price,oi,slug,tx]. Returns dict with capital
    integrals per half, peaks, orphan dollars and per-market records."""
    ev = []
    for r in rows:
        ev.append((r[0], 1, r))
    res_at = {}
    for cid in {r[2] for r in rows if r[2]}:
        g = gm.get(cid)
        if g and g.get("closed"):
            ct = parse_ts(g.get("closed_time"))
            if ct:
                res_at[cid] = ct
                ev.append((ct, 0, ("RES", cid)))
    for pt in probe_ts:
        ev.append((pt, 2, ("PROBE", pt)))
    ev.sort(key=lambda e: (e[0], e[1]))
    probes = {}
    pos = {}          # cid -> {"h": {idx: [shares, cost]}, "done": bool, ...}
    K = 0.0
    last = None
    area = [0.0, 0.0]
    peak = [0.0, 0.0]
    orphan = [0.0, 0.0]
    exits = [0.0, 0.0]
    conv = 0
    halves = ((T0, T1), (T1, T2))
    ndays = (T2 - T0) // 86400
    daymax = [0.0] * ndays

    def integrate(t):
        nonlocal last
        if last is not None and t > last:
            for h, (a, b) in enumerate(halves):
                lo, hi = max(a, last), min(b, t)
                if hi > lo:
                    area[h] += K * (hi - lo)
            if K > 0:   # K was at work through [last, t): it counts toward every day it touched
                d0 = max(0, (last - T0) // 86400)
                d1 = min(ndays - 1, (t - 1 - T0) // 86400)
                for d in range(d0, d1 + 1):
                    if daymax[d] < K:
                        daymax[d] = K
        last = t if last is None else max(last, t)

    def half_of(t):
        return 0 if T0 <= t < T1 else (1 if T1 <= t < T2 else None)

    def cond_cost(p):
        return sum(v[1] for v in p["h"].values())

    for t, kind, r in ev:
        integrate(t)
        if kind == 2:
            probes[r[1]] = K
            continue
        if kind == 0:
            cid = r[1]
            p = pos.get(cid)
            if p and not p["done"]:
                K -= cond_cost(p)
                p["done"], p["exit"], p["exit_kind"] = True, t, "resolved"
            continue
        _, typ, cid, tok, side, size, usdc, price, oi, slug, tx = r
        if typ == "CONVERSION":
            conv += 1
            continue
        if not cid:
            continue
        g = gm.get(cid) or {}
        p = pos.setdefault(cid, {"h": {}, "done": False, "first": None, "exit": None, "cash_out": 0.0,
                                 "cash_in": 0.0, "slug": slug, "buys": [], "n_trades": 0, "exit_kind": None,
                                 "pre_window_orphan": 0.0})
        h = half_of(t)
        if typ == "TRADE":
            p["n_trades"] += 1
        if p["done"]:
            continue            # after resolution/redeem: tokens left are valued at the payout, later cash ignored
        if typ == "TRADE":
            if side == "BUY":
                p["cash_out"] += usdc
                p["buys"].append((t, price, usdc))
            else:
                p["cash_in"] += usdc
        elif typ == "SPLIT":
            p["cash_out"] += usdc
        elif typ in ("MERGE", "REDEEM"):
            p["cash_in"] += usdc
        before = cond_cost(p)
        idx = oi if oi in (0, 1) else tok_index(g).get(tok)
        if typ == "TRADE" and idx is not None:
            v = p["h"].setdefault(idx, [0.0, 0.0])
            if side == "BUY":
                if p["first"] is None:
                    p["first"] = t
                v[0] += size
                v[1] += usdc
            else:
                sold = min(size, v[0])
                if size > v[0] + 1e-6 and h is not None:
                    orphan[h] += usdc * (size - v[0]) / size if size else 0
                if v[0] > 0:
                    v[1] -= v[1] * sold / v[0]
                v[0] -= sold
                if h is not None:
                    exits[h] += usdc
        elif typ == "SPLIT":
            if p["first"] is None:
                p["first"] = t
            for i in (0, 1):
                v = p["h"].setdefault(i, [0.0, 0.0])
                v[0] += size
                v[1] += usdc / 2
        elif typ == "MERGE":
            for i in (0, 1):
                v = p["h"].setdefault(i, [0.0, 0.0])
                m = min(size, v[0])
                if size > v[0] + 1e-6 and h is not None:
                    orphan[h] += (size - v[0]) / 2
                if v[0] > 0:
                    v[1] -= v[1] * m / v[0]
                v[0] -= m
            if h is not None:
                exits[h] += usdc
        elif typ == "REDEEM":
            if before <= 1e-9 and h is not None:
                orphan[h] += usdc
            for v in p["h"].values():
                v[0], v[1] = 0.0, 0.0
            if h is not None:
                exits[h] += usdc
        after = cond_cost(p)
        K += after - before
        if K < 0:
            K = 0.0
        if h is not None:
            peak[h] = max(peak[h], K)
            d = (t - T0) // 86400
            if daymax[d] < K:
                daymax[d] = K
        flat = all(v[0] <= 1e-6 for v in p["h"].values())
        if typ == "REDEEM":
            p["done"], p["exit"], p["exit_kind"] = True, t, "REDEEM"
        elif flat and p["first"] is not None and typ in ("TRADE", "MERGE"):
            p["exit"], p["exit_kind"] = t, "SOLD"        # flat for now; a later buy re-opens it
        elif not flat:
            p["exit"], p["exit_kind"] = None, None
    integrate(T2)
    # per-market P&L where the outcome is known: cash in - cash out + payout of tokens still held at resolution
    recs = []
    for cid, p in pos.items():
        g = gm.get(cid) or {}
        po = payout(g)
        held_val = 0.0
        settled = False
        if p["exit_kind"] == "resolved" and po is not None:
            held_val = sum(v[0] * po[i] for i, v in p["h"].items() if i in (0, 1))
            settled = True
        elif p["exit_kind"] in ("SOLD", "REDEEM"):
            settled = True
        if p["first"] is None:          # entered before 2026-04-01 (or by transfer): cost unknown
            settled = False
        recs.append({"cid": cid, "slug": p["slug"], "first": p["first"], "exit": p["exit"],
                     "exit_kind": p["exit_kind"], "cash_out": p["cash_out"], "cash_in": p["cash_in"],
                     "held_val": held_val, "settled": settled,
                     "pnl": (p["cash_in"] + held_val - p["cash_out"]) if settled else None,
                     "buys": p["buys"], "n_trades": p["n_trades"]})
    dur = [T1 - T0, T2 - T1]
    half_days = ndays // 2
    return {"cap_tw": [area[i] / dur[i] for i in (0, 1)],
            "cap": [sum(daymax[:half_days]) / half_days, sum(daymax[half_days:]) / half_days],
            "active_days": [sum(1 for x in daymax[:half_days] if x > 0), sum(1 for x in daymax[half_days:] if x > 0)],
            "peak": peak, "orphan": orphan, "exits": exits,
            "conversions": conv, "markets": recs, "res_at": res_at, "probes": probes}
