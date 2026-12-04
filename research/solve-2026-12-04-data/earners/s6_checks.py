"""Step 6: sanity checks.
(a) one wallet, one closed market: profit from its raw fills (GET /v2/trades?user=&condition=&taker_only=false) and
    Gamma's resolution, against the API's per-position numbers (GET /v2/positions?user=&condition=&status=CLOSED|OPEN).
(c) held-up wallets that look like one operator: hour-of-day profile cosine >= 0.9 AND >= 25% of one wallet's H2
    trades within 5 minutes of the other's trade in the same market.
(d) capital estimate against GET /v2/positions/snapshot?user=&date=2026-11-15 (one walk per 30 s, so a few wallets):
    remaining cost basis of positions not settled at the cut vs our estimate at 2026-11-16 00:00 UTC.
"""
import bisect
import json
import math
import random
import sys
import time
from collections import defaultdict
from pathlib import Path

sys.path.insert(0, str(Path(__file__).resolve().parent))
import pmc  # noqa: E402
import capital  # noqa: E402
import s3_activity  # noqa: E402

OUT = Path(__file__).resolve().parent / "out"
T0, T1, T2 = capital.T0, capital.T1, capital.T2
CUT = 1794787200   # 2026-11-16 00:00 UTC, the cut of the 2026-11-15 snapshot


def check_a(w, A, G):
    rb = capital.rebuild(A[w]["rows"], G)
    cands = [m for m in rb["markets"] if m["settled"] and m["exit_kind"] == "resolved" and m["first"]
             and T1 <= m["exit"] < T2 and 3 <= m["n_trades"] <= 40 and m["cash_out"] > 20]
    if not cands:
        return None
    m = random.Random(7).choice(sorted(cands, key=lambda x: x["cid"]))
    cid = m["cid"]
    tr, ok = pmc.walk(pmc.DATA + "/trades", {"user": w, "condition": cid, "taker_only": "false", "limit": 1000})
    g = G[cid]
    po = capital.payout(g)
    toks = json.loads(g["tokens"])
    sh = defaultdict(float)
    cash = 0.0
    for r in tr:
        i = toks.index(r["token_id"]) if r["token_id"] in toks else r.get("outcome_index")
        if r["side"] == "BUY":
            sh[i] += r["size"]; cash -= r["size"] * r["price"]
        else:
            sh[i] -= r["size"]; cash += r["size"] * r["price"]
    raw = cash + sum(v * po[i] for i, v in sh.items() if i in (0, 1))
    api = []
    for status in ("CLOSED", "OPEN"):
        rows, _ = pmc.walk(pmc.DATA + "/positions", {"user": w, "condition": cid, "status": status, "limit": 100})
        for p in rows:
            api.append({"status": status, "outcome": p.get("outcome"), "realized_pnl": p.get("realized_pnl"),
                        "unrealized_pnl": p.get("unrealized_pnl"), "total_pnl": p.get("total_pnl"),
                        "entry_fees_usdc": p.get("entry_fees_usdc"), "current_value": p.get("current_value"),
                        "total_cost_usdc": p.get("total_cost_usdc")})
    return {"wallet": pmc.short(w), "market": g.get("slug"), "fills": len(tr), "payout": po,
            "raw_fills_pnl": raw, "activity_rebuild_pnl": m["pnl"], "api_positions": api,
            "api_total_pnl_sum": sum(p["total_pnl"] or 0 for p in api),
            "api_fees": sum(p["entry_fees_usdc"] or 0 for p in api)}


def check_c(held, A):
    prof, trades = {}, {}
    for w in held:
        rows = [r for r in A[w]["rows"] if r[1] == "TRADE" and T1 <= r[0] < T2]
        h = [0] * 24
        for r in rows:
            h[(r[0] % 86400) // 3600] += 1
        prof[w] = h
        bym = defaultdict(list)
        for r in rows:
            bym[r[2]].append(r[0])
        for v in bym.values():
            v.sort()
        trades[w] = (rows, bym)

    def cos(a, b):
        na, nb = math.sqrt(sum(x * x for x in a)), math.sqrt(sum(x * x for x in b))
        return sum(x * y for x, y in zip(a, b)) / (na * nb) if na and nb else 0

    pairs = []
    hw = sorted(held)
    for i, a in enumerate(hw):
        for b in hw[i + 1:]:
            cs = cos(prof[a], prof[b])
            if cs < 0.9:
                continue
            ra, ma = trades[a]
            rb_, mb = trades[b]
            shared = set(ma) & set(mb)
            if not shared:
                continue

            def near(rows, other):
                n = 0
                for r in rows:
                    ts = other.get(r[2])
                    if not ts:
                        continue
                    k = bisect.bisect_left(ts, r[0] - 300)
                    if k < len(ts) and ts[k] <= r[0] + 300:
                        n += 1
                return n / len(rows) if rows else 0
            fa, fb = near(ra, mb), near(rb_, ma)
            if max(fa, fb) >= 0.25:
                pairs.append({"a": pmc.short(a), "b": pmc.short(b), "hour_cos": round(cs, 3),
                              "near_share_a": round(fa, 3), "near_share_b": round(fb, 3),
                              "shared_markets": len(shared)})
    # groups (connected components)
    parent = {}

    def f(x):
        parent.setdefault(x, x)
        while parent[x] != x:
            x = parent[x]
        return x
    for p in pairs:
        parent[f(p["a"])] = f(p["b"])
    groups = defaultdict(list)
    for p in pairs:
        for x in (p["a"], p["b"]):
            groups[f(x)].append(x)
    groups = [sorted(set(v)) for v in groups.values()]
    return {"pairs": pairs, "groups": groups, "wallets_in_groups": sum(len(g) for g in groups)}


def check_d(ws, A, G):
    out = []
    for w in ws:
        t = time.time()
        rows, ok = pmc.walk(pmc.DATA + "/positions/snapshot", {"user": w, "date": "2026-11-15", "limit": 1000},
                            max_pages=20)
        unsettled = sum(r.get("cost_basis") or 0 for r in rows if r.get("price_source") != "settlement")
        settled_cb = sum(r.get("cost_basis") or 0 for r in rows if r.get("price_source") == "settlement")
        est = capital.rebuild(A[w]["rows"], G, probe_ts=[CUT])["probes"].get(CUT)
        out.append({"wallet": pmc.short(w), "snapshot_unsettled_cost_basis": unsettled,
                    "snapshot_settled_unredeemed_cost": settled_cb, "positions": len(rows), "complete": ok,
                    "our_estimate": est})
        print("snapshot", out[-1], flush=True)
        if pmc.STATS["miss"]:
            time.sleep(max(0, 31 - (time.time() - t)))   # one new snapshot walk per 30 s (docs)
    return out


def main():
    S = json.load(open(OUT / "wallet_state.json"))
    A = {w: {"rows": s3_activity.load(w)} for w in set(S["held"]) | set(S["sel"])}
    G = json.load(open(OUT / "gamma_slim.json"))
    held, sel = S["held"], S["sel"]
    res = {}
    # (a): first held-up wallet (sorted) with a suitable market, else a selected one
    for w in sorted(held) + sorted(sel):
        r = check_a(w, A, G)
        if r:
            res["a"] = r
            break
    res["c"] = check_c(held, A)
    rnd = random.Random(20261204)
    pool = sorted(held) if len(held) >= 8 else sorted(sel)
    res["d"] = check_d(rnd.sample(pool, min(8, len(pool))), A, G)
    json.dump(res, open(OUT / "checks.json", "w"), default=str, indent=1)
    print(json.dumps(res.get("a"), default=str)[:1500])
    print(json.dumps(res["c"], default=str)[:1500])


if __name__ == "__main__":
    main()
