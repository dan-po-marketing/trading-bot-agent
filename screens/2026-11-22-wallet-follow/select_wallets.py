"""Screen L1, stage 2: score the pool on formation data only and pick the followed and control wallets
(PROTOCOL.md, "Selection"). Writes wallets.json, to be committed before any trade after 2026-09-30 is requested.
Usage: select_wallets.py CACHE_DB"""
import sys, json, math, random, pathlib
sys.path.insert(0, str(pathlib.Path(__file__).resolve().parent))   # python -I drops the script's folder
import pm  # noqa: E402

cache = pm.Cache(sys.argv[1])
OUT = pathlib.Path(__file__).resolve().parent / "wallets.json"


def score(rows, gm):
    """Per-event returns of one wallet from its formation fills [side, token, cid, size, price, ts, slug, ev, title]."""
    per = {}
    for side, tok, cid, size, price, t, slug, ev, title in rows:
        if t > pm.F_END or pm.excluded(slug, title):
            continue
        m = per.setdefault(cid, {"cost": 0.0, "proc": 0.0, "sh": {}})
        if side == "BUY":
            m["cost"] += size * price
            m["sh"][tok] = m["sh"].get(tok, 0.0) + size
        else:
            m["proc"] += size * price
            m["sh"][tok] = m["sh"].get(tok, 0.0) - size
    ev_pnl, ev_cost = {}, {}
    for cid, m in per.items():
        g = gm.get(cid)
        pay = pm.resolved_payout(g, pm.F_END)
        if pay is None or pm.excluded(g["slug"], g["q"]):
            continue
        pnl = m["proc"] - m["cost"] + sum(s * pay.get(tok, 0.0) for tok, s in m["sh"].items())
        e = g["event"]
        ev_pnl[e] = ev_pnl.get(e, 0.0) + pnl
        ev_cost[e] = ev_cost.get(e, 0.0) + m["cost"]
    rets = [ev_pnl[e] / ev_cost[e] for e in ev_pnl if ev_cost[e] > 0]
    tot_cost, tot_pnl = sum(ev_cost.values()), sum(ev_pnl.values())
    n = len(rets)
    t = None
    if n >= 2:
        mu = sum(rets) / n
        sd = math.sqrt(sum((x - mu) ** 2 for x in rets) / (n - 1))
        t = mu / (sd / math.sqrt(n)) if sd > 0 else None
    return {"events": n, "cost": round(tot_cost, 2), "pnl": round(tot_pnl, 2),
            "mean_ret": round(sum(rets) / n, 4) if n else None, "t": round(t, 3) if t is not None else None}


def main():
    pool = cache.get("pool")
    stats, bots, failed = {}, 0, 0
    for w in pool:
        rec = cache.get(f"rec:{w}")
        if rec.get("error"):
            failed += 1
            continue
        if not rec["complete"]:
            bots += 1
            continue
        cids = sorted({r[2] for r in rec["rows"]})
        gm = {cid: (cache.get(f"gmc:{cid}") or None) for cid in cids}
        stats[w] = score(rec["rows"], gm)
    elig = [w for w, s in stats.items() if s["events"] >= 20 and s["cost"] >= 1000 and s["pnl"] > 0 and s["t"] is not None]
    ranked = sorted(elig, key=lambda w: (-stats[w]["t"], w))
    followed = ranked[:50]
    control = random.Random(pm.SEED_CONTROL).sample(ranked[100:], min(50, max(0, len(ranked) - 100)))
    out = {"written": "selection from fills up to 2026-09-30 23:59:59 UTC only; no later trade was requested",
           "pool": len(pool), "bots_over_20k_fills": bots, "record_request_failed": failed, "scored": len(stats), "eligible": len(elig),
           "followed": [{"wallet": w, **stats[w]} for w in followed],
           "control": [{"wallet": w, **stats[w]} for w in control]}
    OUT.write_text(json.dumps(out, indent=1) + "\n")
    print(json.dumps({k: v for k, v in out.items() if k not in ("followed", "control")}, indent=1))
    print("followed t range", followed and (stats[followed[-1]]["t"], stats[followed[0]]["t"]))


if __name__ == "__main__":
    main()
