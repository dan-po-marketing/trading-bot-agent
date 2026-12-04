"""Step 2: each sampled wallet's daily profit curve.
Request: GET /v2/user-pnl?user=<wallet>&interval=max&fidelity=1d (one call; cached reduced to the points from
2026-07-01 on plus the first point). Output out/pnl.json: per wallet the daily grid 2026-08-05..2026-12-03 of
economic_pnl (cumulative, USDC, net of fees, plus rebates/rewards/yield), trade_count and volume_usdc.
"""
import json
import random
import sys
from concurrent.futures import ThreadPoolExecutor
from pathlib import Path

sys.path.insert(0, str(Path(__file__).resolve().parent))
import pmc  # noqa: E402

OUT = Path(__file__).resolve().parent / "out"
KEEP_FROM = 1782864000            # 2026-07-01
T0, T1, T2 = 1785888000, 1791072000, 1796256000   # 2026-08-05, 2026-10-04, 2026-12-03 (00:00 UTC)
DAY = 86400
BOARD_SUBSAMPLE = 6000
TAPE_CAP = 10000


def pnl_reduce(j):
    d = j.get("data") or {}
    pts = d.get("points") or []
    keep = [p for p in pts if p.get("timestamp", 0) >= KEEP_FROM]
    return {"n_points": len(pts), "first": pts[0] if pts else None, "points": keep,
            "proxy_wallet": d.get("proxy_wallet")}


def econ(p):
    if p is None:
        return None
    if p.get("economic_pnl") is not None:
        return p["economic_pnl"]
    return None


def summarize(w):
    j = pmc.get(pmc.DATA + "/user-pnl", {"user": w, "interval": "max", "fidelity": "1d"}, reduce=pnl_reduce)
    if "_error" in j:
        return w, {"error": j["_error"]}
    first = j.get("first")
    if not first:
        return w, {"error": "empty"}
    by_ts = {p["timestamp"]: p for p in j["points"]}
    grid = list(range(T0, T2 + 1, DAY))
    e, tc, vu, dep = [], [], [], []
    for t in grid:
        p = by_ts.get(t)
        if p is None and t < first["timestamp"]:
            e.append(0.0); tc.append(0); vu.append(0.0); dep.append(None)
            continue
        if p is None:   # look for the nearest point within 2 days (grid gaps)
            for dt in (DAY, -DAY, 2 * DAY, -2 * DAY):
                p = by_ts.get(t + dt)
                if p:
                    break
        e.append(econ(p)); tc.append(p.get("trade_count") if p else None)
        vu.append(p.get("volume_usdc") if p else None); dep.append(p.get("cashflow_net") if p else None)
    return w, {"first_ts": first["timestamp"], "n_points": j["n_points"], "econ": e, "tc": tc, "vol": vu,
               "cashflow": dep}


def board_union():
    """Same walks as s1 (all cache hits once s1 has run its boards)."""
    u = set()
    for tp in ("day", "week", "month", "all"):
        for sb in ("PNL", "VOLUME"):
            rows, ok = pmc.walk(pmc.DATA + "/leaderboard", {"time_period": tp, "sort_by": sb, "limit": 1000},
                                max_pages=20)
            u |= {r["user_id"].lower() for r in rows}
    return sorted(u)


def main():
    boards_only = "--boards-only" in sys.argv
    bu = board_union()
    sub = sorted(random.Random(20261204).sample(bu, min(BOARD_SUBSAMPLE, len(bu))))
    if boards_only:
        wallets, tw, tw_all = sub, [], []
    else:
        tapes = json.load(open(OUT / "tapes.json"))
        tw_all = sorted({r[0] for t in tapes.values() for r in t["rows"]})
        # time budget at 4 req/s: at most 10,000 tape wallets, drawn at random (seed 20261205) when there are more
        tw = sorted(random.Random(20261205).sample(tw_all, TAPE_CAP)) if len(tw_all) > TAPE_CAP else tw_all
        wallets = sorted(set(tw) | set(sub))
    print("board union", len(bu), "board subsample", len(sub), "tape wallets", len(tw), "total", len(wallets),
          flush=True)

    def job(w):
        return summarize(w)
    res = {}
    with ThreadPoolExecutor(8) as ex:
        for i, (w, s) in enumerate(ex.map(job, wallets)):
            if s is not None:
                res[w] = s
            if i % 1000 == 0:
                print(i, pmc.STATS, flush=True)
    if boards_only:
        print("boards-only pass done", len(res), pmc.STATS, flush=True)
        return
    json.dump({"tape_wallets": tw, "tape_wallets_all": len(tw_all), "board_sub": sub, "board_union": len(bu), "pnl": res},
              open(OUT / "pnl.json", "w"))
    print("done", pmc.STATS, flush=True)


if __name__ == "__main__":
    main()
