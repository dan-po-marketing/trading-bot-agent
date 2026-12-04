"""Step 5: returns, persistence test, behaviour of the wallets that held up, clusters, checks. Writes out/results.json.
Extra requests (cached): GET /v2/trades?user=<w>&taker_only=true&start=1785888000&end=1796255999&limit=1000 (cursor)
for every selected wallet, to split its volume into taker and maker.
"""
import json
import math
import statistics as st
import sys
from collections import Counter, defaultdict
from concurrent.futures import ThreadPoolExecutor
from pathlib import Path

sys.path.insert(0, str(Path(__file__).resolve().parent))
import pmc  # noqa: E402
import capital  # noqa: E402
import s3_activity  # noqa: E402

OUT = Path(__file__).resolve().parent / "out"
T0, T1, T2 = capital.T0, capital.T1, capital.T2
MONTHS = (T1 - T0) / 86400 / 30.4375          # 60 days = 1.971 months per half
I1, I2 = (T1 - T0) // 86400, (T2 - T0) // 86400


def q(xs, f):
    xs = sorted(x for x in xs if x is not None and not math.isnan(x))
    if not xs:
        return None
    k = (len(xs) - 1) * f
    lo, hi = math.floor(k), math.ceil(k)
    return xs[lo] + (xs[hi] - xs[lo]) * (k - lo)


def stats(rets):
    r = [x for x in rets if x is not None]
    n = len(r)
    if not n:
        return {"n": 0}
    return {"n": n, "p25": q(r, .25), "median": q(r, .5), "p75": q(r, .75),
            "share_ge5": sum(x >= 0.05 for x in r) / n, "share_neg": sum(x < 0 for x in r) / n}


def taker_rows(w):
    rows, ok = pmc.walk(pmc.DATA + "/trades", {"user": w, "taker_only": "true", "start": T0, "end": T2 - 1,
                                               "limit": 1000}, max_pages=60, reduce=tk_reduce)
    return w, rows, ok


def tk_reduce(j):
    return {"data": [[r["timestamp"], r.get("condition_id"), r.get("side"), r.get("size") or 0, r.get("price") or 0,
                      r.get("transaction_hash")] for r in (j.get("data") or [])], "pagination": j.get("pagination")}


CAT_ORDER = ["sports", "crypto", "weather", "politics", "finance", "culture", "other"]


def category(tags, slug):
    t = set(tags or [])
    s = slug or ""
    if t & {"sports", "nba", "nfl", "nhl", "mlb", "soccer", "tennis", "esports", "ncaa", "cbb", "cfb", "ufc",
            "games", "epl", "golf", "cricket", "f1", "boxing", "mma", "basketball", "football", "baseball",
            "hockey", "la-liga", "champions-league", "serie-a", "bundesliga", "ligue-1", "wnba", "college-football",
            "college-basketball"}:
        return "sports"
    if t & {"crypto", "crypto-prices", "bitcoin", "ethereum", "solana", "xrp"} or any(
            k in s for k in ("bitcoin", "ethereum", "solana", "-btc-", "-eth-", "xrp-")):
        return "crypto"
    if t & {"weather", "temperature", "climate"} or "temperature" in s:
        return "weather"
    if t & {"politics", "elections", "geopolitics", "world", "us-politics", "global-elections", "trump",
            "world-elections", "middle-east", "ukraine", "foreign-policy"}:
        return "politics"
    if t & {"finance", "economy", "business", "stocks", "equities", "fed", "economics", "daily-close",
            "finance-updown", "forex", "commodities", "tech", "ai"}:
        return "finance"
    if t & {"culture", "pop-culture", "entertainment", "movies", "music", "tweet-markets", "mentions",
            "celebrities", "youtube", "awards", "tv"}:
        return "culture"
    return "other"


def main():
    PJ = json.load(open(OUT / "pnl.json"))
    P = PJ["pnl"]
    AM = json.load(open(OUT / "activity_meta.json"))
    G = json.load(open(OUT / "gamma_slim.json"))
    tape_w = set(PJ["tape_wallets"])
    board_w = set(PJ["board_sub"])
    W = {}
    for w, am in AM.items():
        s = P[w]
        if not am["complete"] and (am["min_ts"] is None or am["min_ts"] > T0 - 7 * 86400):
            W[w] = {"bad": "activity cut by the 15-page cap before the window start"}
            continue
        a = {"rows": s3_activity.load(w), "complete": am["complete"]}
        e, tc = s["econ"], s["tc"]
        if None in (e[0], e[I1], e[I2], tc[0], tc[I1], tc[I2]):
            W[w] = {"bad": "null pnl point"}
            continue
        rb = capital.rebuild(a["rows"], G, probe_ts=())
        trades_act = [sum(1 for r in a["rows"] if r[1] == "TRADE" and lo <= r[0] < hi) for lo, hi in ((T0, T1), (T1, T2))]
        prof = [e[I1] - e[0], e[I2] - e[I1]]
        trades = [tc[I1] - tc[0], tc[I2] - tc[I1]]
        cap = rb["cap"]
        ret1 = (prof[0] / MONTHS) / cap[0] if cap[0] >= 1 else None
        den2 = cap[1] if cap[1] >= 10 else cap[0]
        ret2 = (prof[1] / MONTHS) / den2 if den2 >= 1 else None
        vol = [s["vol"][I1] - s["vol"][0], s["vol"][I2] - s["vol"][I1]] if None not in (s["vol"][0], s["vol"][I1], s["vol"][I2]) else [None, None]
        W[w] = {"src": "both" if (w in tape_w and w in board_w) else ("tape" if w in tape_w else "board"),
                "in_tape": w in tape_w, "in_board": w in board_w, "profit": prof, "trades": trades, "trades_act": trades_act,
                "cap": cap, "peak": rb["peak"], "orphan": rb["orphan"], "exits": rb["exits"], "ret": [ret1, ret2],
                "ret_peak": [(prof[i] / MONTHS) / rb["peak"][i] if rb["peak"][i] >= 1 else None for i in (0, 1)],
                "cap_tw": rb["cap_tw"], "active_days": rb["active_days"],
                "ret_tw": [(prof[i] / MONTHS) / rb["cap_tw"][i] if rb["cap_tw"][i] >= 1 else None for i in (0, 1)],
                "vol": vol, "complete": a["complete"] or (bool(a["rows"]) and min(r[0] for r in a["rows"]) <= T0 - 7 * 86400),
                "truncated": not a["complete"], "h2_den": "h2" if cap[1] >= 10 else "h1",
                "first_ts": s["first_ts"]}
        if trades[0] >= 40 and 100 <= cap[0] <= 20000 and ret1 is not None:
            W[w]["_rb"] = rb
    # user-pnl describes the whole account when the wallet is an account's active wallet; if its trade count runs
    # well above this wallet's own fills, profit and capital would come from different wallets: drop it.
    for w, x in W.items():
        if "bad" not in x:
            x["multi"] = any(x["trades"][i] > 1.1 * x["trades_act"][i] + 5 for i in (0, 1))
    ok = {w: x for w, x in W.items() if "bad" not in x and x["complete"] and not x["multi"]}
    base_all = [w for w, x in ok.items() if x["trades"][0] >= 40 and x["ret"][0] is not None]
    base_cap = [w for w in base_all if 100 <= ok[w]["cap"][0] <= 20000]
    sel = [w for w in base_cap if ok[w]["ret"][0] >= 0.05]
    held = [w for w in sel if ok[w]["ret"][1] is not None and ok[w]["ret"][1] >= 0.05]
    res = {"counts": {"activity_fetched": len(AM), "null_pnl": sum(1 for x in W.values() if x.get("bad") == "null pnl point"),
                      "cut_by_page_cap": sum(1 for x in W.values() if str(x.get("bad", "")).startswith("activity cut")),
                      "truncated_activity": sum(1 for w, x in W.items() if "bad" not in x and not x["complete"]),
                      "pnl_covers_other_wallets": sum(1 for w, x in W.items() if "bad" not in x and x["multi"]),
                      "baseline_all": len(base_all), "baseline_cap": len(base_cap), "selected": len(sel),
                      "held_up": len(held)}}
    for name, grp in (("baseline_all", base_all), ("baseline_cap", base_cap), ("selected", sel)):
        res[name] = {"h1": stats([ok[w]["ret"][0] for w in grp]), "h2": stats([ok[w]["ret"][1] for w in grp]),
                     "h2_peak": stats([ok[w]["ret_peak"][1] for w in grp]),
                     "h2_tw": stats([ok[w]["ret_tw"][1] for w in grp]),
                     "median_cap_tw_h1": q([ok[w]["cap_tw"][0] for w in grp], .5),
                     "median_peak_h1": q([ok[w]["peak"][0] for w in grp], .5),
                     "median_active_days_h1": q([ok[w]["active_days"][0] for w in grp], .5),
                     "h2_active_only": stats([ok[w]["ret"][1] for w in grp if ok[w]["trades"][1] > 0]),
                     "no_h2_trades": sum(1 for w in grp if ok[w]["trades"][1] == 0),
                     "h2_den_h1": sum(1 for w in grp if ok[w]["h2_den"] == "h1"),
                     "by_src": {"tape": stats([ok[w]["ret"][1] for w in grp if ok[w]["in_tape"]]),
                                "board": stats([ok[w]["ret"][1] for w in grp if ok[w]["in_board"]])},
                     "n_by_src": {"tape": sum(ok[w]["in_tape"] for w in grp), "board": sum(ok[w]["in_board"] for w in grp)},
                     "median_cap_h1": q([ok[w]["cap"][0] for w in grp], .5),
                     "median_usd_month_h2": q([ok[w]["profit"][1] / MONTHS for w in grp], .5)}
    # behaviour of selected wallets (held-up and not), taker/maker split from the taker tape
    with ThreadPoolExecutor(8) as ex:
        TK = {w: (rows, okk) for w, rows, okk in ex.map(taker_rows, base_cap)}
    feats = {}
    for w in base_cap:
        x = ok[w]
        rb = x["_rb"]
        rows = [r for r in s3_activity.load(w) if r[1] == "TRADE" and T0 <= r[0] < T2]
        vol_tot = sum(r[6] for r in rows)
        tk = TK[w][0]
        vol_tk = sum(r[3] * r[4] for r in tk)
        buys = [r for r in rows if r[4] == "BUY"]
        sells = [r for r in rows if r[4] == "SELL"]
        bvol = sum(r[6] for r in buys) or 1e-9
        price_band = Counter()
        for r in buys:
            p = r[7]
            band = "<0.10" if p < .10 else "0.10-0.40" if p < .40 else "0.40-0.60" if p < .60 else "0.60-0.90" if p < .90 else "0.90-0.97" if p < .97 else ">=0.97"
            price_band[band] += r[6]
        cats = Counter()
        for r in rows:
            g = G.get(r[2]) or {}
            cats[g.get("cat") or "other"] += r[6]
        hours = Counter(int((r[0] % 86400) // 3600) for r in rows)
        mk = [m for m in rb["markets"] if m["first"] is not None and m["exit"] and T0 <= m["exit"] < T2]
        hold = [(m["exit"] - m["first"]) / 3600 for m in mk if m["exit"] >= m["first"]]
        pn = sorted([m["pnl"] for m in rb["markets"] if m["settled"] and m["exit"] and T1 <= m["exit"] < T2], reverse=True)
        k = max(1, math.ceil(0.05 * len(pn))) if pn else 0
        top = sum(pn[:k]) if pn else None
        net = sum(pn) if pn else None
        wins = sum(v for v in pn if v > 0) if pn else None
        to_res = sum(1 for m in mk if m["exit_kind"] in ("resolved", "REDEEM")) / len(mk) if mk else None
        sides = defaultdict(set)
        for r in buys:
            sides[r[2]].add(r[8])
        both = sum(1 for s in sides.values() if len(s) > 1) / len(sides) if sides else 0
        feats[w] = {"maker_share": (1 - vol_tk / vol_tot) if vol_tot else None, "taker_complete": TK[w][1],
                    "vol": vol_tot, "cats": {c: v / vol_tot for c, v in cats.items()} if vol_tot else {},
                    "bands": {b: v / bvol for b, v in price_band.items()},
                    "median_buy_price": q([r[7] for r in buys], .5),
                    "hold_h_median": q(hold, .5), "to_resolution_share": to_res,
                    "trades_per_day": len(rows) / ((T2 - T0) / 86400),
                    "median_trade_usd": q([r[6] for r in rows], .5),
                    "sell_to_buy": sum(r[6] for r in sells) / bvol,
                    "both_sides_share": both,
                    "hours": [hours.get(h, 0) for h in range(24)],
                    "n_positions_h2": len(pn), "win_share_h2": (sum(v > 0 for v in pn) / len(pn)) if pn else None,
                    "median_position_pnl_h2": q(pn, .5) if pn else None, "top5_share_of_net": (top / net) if net and net > 0 else None,
                    "top5_share_of_wins": (top / wins) if wins and wins > 0 else None}
    res["feats"] = {}
    sel_set = set(sel)
    for w in base_cap:
        k = pmc.short(w)
        while k in res["feats"]:          # two wallets sharing 6 hex characters
            k += "'"
        res["feats"][k] = {**feats[w], "held": w in held, "selected": w in sel_set, "cap": ok[w]["cap"], "ret": ok[w]["ret"],
                           "profit": ok[w]["profit"], "trades": ok[w]["trades"], "src": ok[w]["src"],
                           "ret_peak": ok[w]["ret_peak"], "orphan": ok[w]["orphan"], "exits": ok[w]["exits"],
                           "cap_tw": ok[w]["cap_tw"], "peak": ok[w]["peak"], "active_days": ok[w]["active_days"]}
    json.dump(res, open(OUT / "results_partial.json", "w"), default=str)
    # keep full wallet keys for the later checks (not printed anywhere)
    json.dump({"sel": sel, "held": held, "base_all": base_all, "base_cap": base_cap,
               "W": {w: {k: v for k, v in x.items() if k != "_rb"} for w, x in W.items()}},
              open(OUT / "wallet_state.json", "w"), default=str)
    print(json.dumps(res["counts"]), flush=True)
    for name in ("baseline_all", "baseline_cap", "selected"):
        print(name, json.dumps(res[name]["h2"]), flush=True)


if __name__ == "__main__":
    main()
