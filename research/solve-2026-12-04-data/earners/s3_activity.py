"""Step 3: activity of every wallet that passes the history and H1-trade filters, and Gamma facts for every market it
touched.
Requests: GET /v2/activity?user=<w>&type=TRADE,SPLIT,MERGE,REDEEM,CONVERSION&start=1783296000 (2026-07-06)
          &end=1796255999&limit=1000 (cursor, newest first, at most 15 pages); cached reduced to compact rows.
Time budget at 4 req/s: the 7,267 eligible wallets would need ~45,000 pages (3+ hours) even at 10 pages each, so a
random 2,600 of them (seed 20261206) are measured.
          GET gamma /markets?condition_ids=<100 ids>&closed=true|false&limit=100&include_tag=true.
"""
import json
import random
import sys
from concurrent.futures import ThreadPoolExecutor
from pathlib import Path

sys.path.insert(0, str(Path(__file__).resolve().parent))
import pmc  # noqa: E402

OUT = Path(__file__).resolve().parent / "out"
T0, T1, T2 = 1785888000, 1791072000, 1796256000
FETCH0 = 1783296000   # 2026-07-06: 30 days of carry-in before the window
N_SAMPLE = 2600
MAX_PAGES = 15


def act_reduce(j):
    """Compact rows [ts, type, condition, token (only when the outcome index is unknown), side, size, usdc, price,
    outcome_index, "", ""] (slug and tx hash dropped to keep the cache small)."""
    rows = []
    for r in j.get("data") or []:
        oi = r.get("outcome_index")
        rows.append([r["timestamp"], r["type"], r.get("condition_id") or "",
                     "" if oi in (0, 1) else (r.get("token_id") or ""), r.get("side") or "",
                     r.get("size") or 0, r.get("usdc_size") or 0, r.get("price") or 0, oi, "", ""])
    return {"data": rows, "pagination": j.get("pagination")}


def activity(w):
    rows, ok = pmc.walk(pmc.DATA + "/activity", {"user": w, "type": "TRADE,SPLIT,MERGE,REDEEM,CONVERSION",
                                                  "start": FETCH0, "end": T2 - 1, "limit": 1000},
                        max_pages=MAX_PAGES, reduce=act_reduce)
    return w, rows, ok


def gm_reduce(j):
    out = []
    for x in j if isinstance(j, list) else []:
        out.append({"cid": x.get("conditionId"), "slug": x.get("slug"), "closed": x.get("closed"),
                    "closed_time": x.get("closedTime"), "end": x.get("endDate"), "start": x.get("startDate"),
                    "prices": x.get("outcomePrices"), "tokens": x.get("clobTokenIds"),
                    "tags": [t.get("slug") for t in (x.get("tags") or [])], "neg_risk": x.get("negRisk"),
                    "fee": (x.get("feeSchedule") or {}).get("rate") if x.get("feesEnabled") else 0,
                    "event": ((x.get("events") or [{}])[0]).get("slug"), "q": (x.get("question") or "")[:100]})
    return out


def gamma_batch(cids, closed="true"):
    found = {}
    q = [("condition_ids", c) for c in cids] + [("closed", closed), ("limit", 100), ("include_tag", "true")]
    j = pmc.get(pmc.GAMMA + "/markets", q, reduce=gm_reduce)
    if isinstance(j, dict) and "_error" in j:
        print("gamma err", j, flush=True)
        return found
    for x in j:
        found[x["cid"]] = x
    return found


def gamma_all(ex, cl):
    gm = {}
    for f in ex.map(gamma_batch, [cl[i:i + 100] for i in range(0, len(cl), 100)]):
        gm.update(f)
    rest = sorted(set(cl) - set(gm))
    for f in ex.map(lambda b: gamma_batch(b, "false"), [rest[i:i + 100] for i in range(0, len(rest), 100)]):
        gm.update(f)
    return gm


def eligible(s):
    if "error" in s or s["tc"][0] is None:
        return False
    i1 = (T1 - T0) // 86400
    if s["first_ts"] > T1:          # under 60 days of history at the end of the window
        return False
    a, b = s["tc"][0], s["tc"][i1]
    return a is not None and b is not None and (b - a) >= 40


def main():
    P = json.load(open(OUT / "pnl.json"))["pnl"]
    el = sorted(w for w, s in P.items() if eligible(s))
    ws = sorted(random.Random(20261206).sample(el, min(N_SAMPLE, len(el))))
    json.dump({"eligible": len(el), "sampled": ws}, open(OUT / "activity_sample.json", "w"))
    print("eligible wallets", len(el), "sampled", len(ws), flush=True)
    meta, cids, queued = {}, set(), set()
    gfut = []
    with ThreadPoolExecutor(8) as ex, ThreadPoolExecutor(4) as gx:
        for i, (w, rows, ok) in enumerate(ex.map(activity, ws)):
            meta[w] = {"complete": ok, "n": len(rows), "min_ts": min((r[0] for r in rows), default=None)}
            cids.update(r[2] for r in rows if r[2] and len(r[2]) == 66)
            new = sorted(cids - queued)
            while len(new) >= 100:            # look Gamma up while activity is still being fetched (other host)
                b, new = new[:100], new[100:]
                queued.update(b)
                gfut.append(gx.submit(gamma_batch, b))
            if i % 500 == 0:
                print("act", i, len(cids), pmc.STATS, flush=True)
        json.dump(meta, open(OUT / "activity_meta.json", "w"))
        rest = sorted(cids - queued)
        for i in range(0, len(rest), 100):
            gfut.append(gx.submit(gamma_batch, rest[i:i + 100]))
        gm = {}
        for f in gfut:
            gm.update(f.result())
        print("conditions", len(cids), "found closed", len(gm), flush=True)
        miss = sorted(cids - set(gm))
        for f in gx.map(lambda b: gamma_batch(b, "false"), [miss[i:i + 100] for i in range(0, len(miss), 100)]):
            gm.update(f)
    json.dump(gm, open(OUT / "gamma.json", "w"))
    print("done", len(gm), "of", len(cids), pmc.STATS, flush=True)


def load(w):
    """A wallet's compact activity rows from the cache (no request once s3 has run)."""
    return activity(w)[1]


if __name__ == "__main__":
    main()
