"""Screen L1, stage 1: formation data, all up to 2026-09-30 23:59:59 UTC (PROTOCOL.md, "Formation").
Usage: formation.py CACHE_DB [WORKERS]. Idempotent: every finished market, wallet and lookup is cached."""
import sys, pathlib, json, random, time, datetime as dt, concurrent.futures as cf
sys.path.insert(0, str(pathlib.Path(__file__).resolve().parent))   # python -I drops the script's folder
import pm  # noqa: E402

cache = pm.Cache(sys.argv[1])
W = int(sys.argv[2]) if len(sys.argv) > 2 else 12


def log(*a):
    print(time.strftime("%H:%M:%S"), *a, flush=True)


def market_list() -> list[dict]:
    """Gamma markets with endDate 07-01..09-30, volume >= $50k, closed and resolved by 09-30, not excluded."""
    v = cache.get("markets")
    if v is not None:
        return v
    seen = {}
    d = dt.date(2026, 7, 1)
    while d <= dt.date(2026, 9, 30):
        off = 0
        while True:
            page = pm.c.get(pm.GAMMA, closed="true", end_date_min=f"{d}T00:00:00Z", end_date_max=f"{d}T23:59:59Z",
                            volume_num_min=50000, limit=100, offset=off)
            for x in page:
                m = pm.market_min(x)
                if pm.excluded(m["slug"], m["q"]) or pm.resolved_payout(m, pm.F_END) is None:
                    continue
                seen[m["cid"]] = m
            if len(page) < 100 or off >= 1900:
                break
            off += 100
        d += dt.timedelta(days=1)
    out = sorted(seen.values(), key=lambda m: m["cid"])
    cache.put("markets", out)
    return out


def tape_wallets(cid: str) -> list:
    """Wallets with fills (both sides) in one market up to F_END."""
    k = f"tape:{cid}"
    v = cache.get(k)
    if v is None:
        rows, complete = pm.walk_trades(300, condition=cid, taker_only="false")
        v = {"w": sorted({r[0] for r in rows if r[6] <= pm.F_END}), "n": len(rows), "complete": complete}
        cache.put(k, v)
    return v["w"]


def wallet_record(w: str) -> dict:
    k = f"rec:{w}"
    v = cache.get(k)
    if v is None:
        try:
            rows, complete = pm.walk_trades(20, user=w, taker_only="false", start=pm.F_START, end=pm.F_END)
            v = {"complete": complete, "rows": [r[1:] for r in rows] if complete else [], "n": len(rows)}
        except pm.c.Transient as e:          # 3 attempts failed: excluded and counted (PROTOCOL.md)
            v = {"complete": False, "rows": [], "n": None, "error": str(e)[:120]}
        cache.put(k, v)
    return v


def main():
    mk = market_list()
    log(f"{len(mk)} formation markets")
    sample = random.Random(pm.SEED_SAMPLE).sample([m["cid"] for m in mk], min(1000, len(mk)))
    count = {}
    with cf.ThreadPoolExecutor(W) as ex:
        for i, ws in enumerate(ex.map(tape_wallets, sample)):
            for w in ws:
                count[w] = count.get(w, 0) + 1
            if i % 100 == 99:
                log(f"tapes {i + 1}/{len(sample)}, wallets so far {len(count)}")
    pool = sorted((w for w, n in count.items() if n >= 3), key=lambda w: (-count[w], w))[:4000]
    cache.put("pool", pool)
    log(f"pool {len(pool)} wallets (>= 3 sampled markets: {sum(n >= 3 for n in count.values())})")
    cids = set()
    with cf.ThreadPoolExecutor(W) as ex:
        for i, rec in enumerate(ex.map(wallet_record, pool)):
            cids |= {r[2] for r in rec["rows"] if not pm.excluded(r[6], r[8])}   # excluded series need no lookup
            if i % 250 == 249:
                log(f"records {i + 1}/{len(pool)}, markets touched {len(cids)}")
    log(f"looking up {len(cids)} markets on Gamma")
    cl = sorted(cids)
    chunks = [cl[i:i + 1000] for i in range(0, len(cl), 1000)]
    with cf.ThreadPoolExecutor(4) as ex:
        for i, _ in enumerate(ex.map(lambda ch: pm.gamma_lookup(cache, ch, closed_only=True), chunks)):
            if i % 25 == 24:
                log(f"gamma {min(len(cl), (i + 1) * 1000)}/{len(cl)}")
    log("formation data complete")


if __name__ == "__main__":
    main()
