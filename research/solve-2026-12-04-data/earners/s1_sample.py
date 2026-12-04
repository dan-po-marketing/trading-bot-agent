"""Step 1: the wallet sample.
Source A: every leaderboard window x ordering (day/week/month/all x PNL/VOLUME, category overall), first 20 pages
          (20,000 rows) of each board. Requests: GET /v2/leaderboard?time_period=&sort_by=&limit=1000, then cursor.
Source B: takers and makers in the full trade tapes of 300 markets drawn at random (seed 20261204) from markets that
          closed in [2026-10-04, 2026-12-03) with Gamma volumeNum in [$1,000, $100,000].
          Requests: GET gamma /markets/keyset?closed=true&end_date_min&end_date_max&volume_num_min=1000
          &volume_num_max=100000&limit=100&include_tag=true (after_cursor); GET /v2/trades?condition=<cid>
          &taker_only=false|true&limit=1000 (cursor).
"""
import json
import random
import sys
from concurrent.futures import ThreadPoolExecutor
from datetime import datetime, timedelta, timezone
from pathlib import Path

sys.path.insert(0, str(Path(__file__).resolve().parent))
import pmc  # noqa: E402

OUT = Path(__file__).resolve().parent / "out"
OUT.mkdir(exist_ok=True)
WIN0 = datetime(2026, 10, 4, tzinfo=timezone.utc)
WIN1 = datetime(2026, 12, 3, tzinfo=timezone.utc)
BOARD_PAGES = 20


def boards():
    res = {}
    for tp in ("day", "week", "month", "all"):
        for sb in ("PNL", "VOLUME"):
            rows, ok = pmc.walk(pmc.DATA + "/leaderboard", {"time_period": tp, "sort_by": sb, "limit": 1000},
                                max_pages=BOARD_PAGES)
            res[f"{tp}-{sb}"] = {"rows": [[r["user_id"].lower(), r["rank"], r["pnl"], r["volume"]] for r in rows],
                                 "complete": ok}
            print("board", tp, sb, len(rows), "complete" if ok else "capped", flush=True)
    return res


def gamma_day(d0: datetime):
    d1 = d0 + timedelta(days=1)
    p = {"closed": "true", "end_date_min": d0.strftime("%Y-%m-%dT%H:%M:%SZ"),
         "end_date_max": d1.strftime("%Y-%m-%dT%H:%M:%SZ"), "volume_num_min": 1000, "volume_num_max": 100000,
         "limit": 100, "include_tag": "true"}
    out, cur = [], None
    while True:
        q = dict(p)
        if cur:
            q["after_cursor"] = cur
        j = pmc.get(pmc.GAMMA + "/markets/keyset", q)
        if "_error" in j:
            print("gamma error", d0, j, flush=True)
            break
        for x in j.get("markets") or []:
            ev = (x.get("events") or [{}])[0]
            out.append({"cid": x.get("conditionId"), "slug": x.get("slug"), "q": (x.get("question") or "")[:120],
                        "end": x.get("endDate"), "closed_time": x.get("closedTime"), "vol": x.get("volumeNum"),
                        "tags": [t.get("slug") for t in (x.get("tags") or [])], "event": ev.get("slug"),
                        "prices": x.get("outcomePrices"), "tokens": x.get("clobTokenIds"),
                        "outcomes": x.get("outcomes"), "neg_risk": x.get("negRisk")})
        cur = j.get("next_cursor")
        if not cur or not j.get("markets"):
            break
    return out


def parse_ct(s):
    if not s:
        return None
    s = str(s).replace(" ", "T")
    if s.endswith("+00"):
        s += ":00"
    try:
        d = datetime.fromisoformat(s.replace("Z", "+00:00"))
    except ValueError:
        return None
    return d if d.tzinfo else d.replace(tzinfo=timezone.utc)


def tape(cid):
    allr, ok1 = pmc.walk(pmc.DATA + "/trades", {"condition": cid, "taker_only": "false", "limit": 1000}, max_pages=150)
    tk, ok2 = pmc.walk(pmc.DATA + "/trades", {"condition": cid, "taker_only": "true", "limit": 1000}, max_pages=150)
    return cid, allr, tk, ok1 and ok2


def main():
    with ThreadPoolExecutor(28) as ex:
        fb = ex.submit(boards)
        days = [datetime(2026, 9, 20, tzinfo=timezone.utc) + timedelta(days=i) for i in range(81)]  # to 12-10
        mk = []
        for r in ex.map(gamma_day, days):
            mk += r
        print("gamma rows", len(mk), flush=True)
        seen, pop = set(), []
        for m in mk:
            ct = parse_ct(m["closed_time"])
            if not m["cid"] or m["cid"] in seen or ct is None or not (WIN0 <= ct < WIN1):
                continue
            if m["vol"] is None or not (1000 <= float(m["vol"]) <= 100000):
                continue
            seen.add(m["cid"])
            pop.append(m)
        pop.sort(key=lambda m: m["cid"])
        print("population", len(pop), flush=True)
        sample = random.Random(20261204).sample(pop, 300)
        json.dump({"population": len(pop), "gamma_rows": len(mk), "sample": sample}, open(OUT / "markets.json", "w"))
        if "--no-tapes" in sys.argv:
            json.dump(fb.result(), open(OUT / "boards.json", "w"))
            print("stopped before tapes", pmc.STATS, flush=True)
            return
        tapes = {}
        for cid, allr, tk, ok in ex.map(tape, [m["cid"] for m in sample]):
            tkeys = {(r["transaction_hash"], r["proxy_wallet"].lower(), r["token_id"], r["side"]) for r in tk}
            rows = []
            for r in allr:
                k = (r["transaction_hash"], r["proxy_wallet"].lower(), r["token_id"], r["side"])
                rows.append([r["proxy_wallet"].lower(), "T" if k in tkeys else "M", r["side"], r["size"], r["price"],
                             r["timestamp"]])
            tapes[cid] = {"rows": rows, "complete": ok, "n_taker_rows": len(tk)}
        bd = fb.result()
    json.dump(bd, open(OUT / "boards.json", "w"))
    json.dump(tapes, open(OUT / "tapes.json", "w"))
    print("done", pmc.STATS, flush=True)


if __name__ == "__main__":
    main()
