"""v3, step 3: check the committed predictions against prices. Run only after predictions.jsonl is committed.
Prices are downloaded here for the first time, into a new cache file. Rules: ../PROTOCOL-v3.md. Usage: check.py NEW_CACHE_DB"""
import sys, json, math, statistics as st, datetime as dt, pathlib
HERE = pathlib.Path(__file__).resolve().parent
sys.path.insert(0, str(HERE.parent / "v2"))
import evaluate as ev   # reuse the Binance 5-minute candle and funding fetchers

COST_RAW, COST_HEDGED = 0.30, 0.40
BN = ev.BN


def ms(s): return int(dt.datetime.strptime(s, "%Y-%m-%d %H:%M").replace(tzinfo=dt.timezone.utc).timestamp() * 1000)


def window(P, ticker, t_ms, hours=24):
    """Return (r_name %, r_QQQ %, max rise %, first bar delay min) from the first 5-minute bar at or after t."""
    try:
        bx, bq = P.klines(ticker, t_ms), P.klines("QQQ", t_ms)
    except Exception:
        return None
    if not bx or not bq or bx[0][0] - t_ms > 3600_000: return None
    q0, end = ev.at(bq, t_ms), t_ms + hours * 3600_000
    x1, q1 = ev.at(bx, end), ev.at(bq, end)
    if not q0 or not x1 or not q1 or x1[0] - end > 3600_000: return None
    return ((x1[1] / bx[0][1] - 1) * 100, (q1[1] / q0[1] - 1) * 100,
            (max(b[2] for b in bx if b[0] < end) / bx[0][1] - 1) * 100)


def s(xs):
    if len(xs) < 2: return {"n": len(xs)}
    m, sd = st.mean(xs), st.stdev(xs)
    return {"n": len(xs), "mean": round(m, 3), "sd": round(sd, 3), "t": round(m / (sd / math.sqrt(len(xs))), 2) if sd else None,
            "wins": sum(x > 0 for x in xs)}


def main():
    P = ev.Prices(sys.argv[1])
    news = {json.loads(l)["id"]: json.loads(l) for l in open(HERE / "news.jsonl")}
    pred = {json.loads(l)["id"]: json.loads(l) for l in open(HERE / "predictions.jsonl")}
    ctrl = [json.loads(l) for l in open(HERE / "control.jsonl")]
    rows, missing, unscored = [], 0, 0
    for i, x in news.items():
        p = pred.get(i, {"unscored": True})
        if p.get("unscored"): unscored += 1; continue
        a = window(P, x["ticker"], ms(x["pub"]))           # reaction from publication (accuracy)
        b = window(P, x["ticker"], ms(x["entry"]))         # tradable: from seen + 15 min
        if a is None or b is None: missing += 1; continue
        e = ms(x["entry"])
        try:
            fr = P.funding(x["ticker"], e, e + 24 * 3600_000)
        except Exception:
            fr = []
        fund = sum(r for (t, r) in fr if e < t <= e + 24 * 3600_000) * 100
        rows.append({**x, **p, "abn_pub": a[0] - a[1], "qqq_pub": a[1], "raw_short": -b[0] + fund - COST_RAW,
                     "hedged_short": -(b[0] - b[1]) + fund - COST_HEDGED, "max_up": b[2]})
    crow = [w for c_ in ctrl if (w := window(P, c_["ticker"], ms(c_["pub"]))) is not None]
    c_abn = [w[0] - w[1] for w in crow]
    base_down = sum(a <= -2 for a in c_abn) / len(c_abn)
    base_up = sum(a >= 2 for a in c_abn) / len(c_abn)
    base_mkt = sum(abs(w[1]) >= 1 for w in crow) / len(crow)
    res = {"headlines": len(news), "checked": len(rows), "missing_prices": missing, "unscored": unscored,
           "control": {"n": len(c_abn), "mean_abn": round(st.mean(c_abn), 3), "t": round(st.mean(c_abn) / (st.stdev(c_abn) / math.sqrt(len(c_abn))), 2),
                       "p_down2": round(base_down, 3), "p_up2": round(base_up, 3), "p_qqq_move1": round(base_mkt, 3)}}
    # accuracy, from publication
    def acc(direction, base):
        g = [r for r in rows if r["company_move"] and r["direction"] == direction]
        if not g: return {"n": 0}
        hit = sum((r["abn_pub"] <= -2) if direction == "down" else (r["abn_pub"] >= 2) for r in g) / len(g)
        z = (hit - base) / math.sqrt(base * (1 - base) / len(g)) if 0 < base < 1 else None
        return {"n": len(g), "hit": round(hit, 3), "base": round(base, 3), "z": round(z, 2) if z is not None else None,
                "mean_abn_pub": round(st.mean(r["abn_pub"] for r in g), 3)}
    res["predicted_down"], res["predicted_up"] = acc("down", base_down), acc("up", base_up)
    no = [r for r in rows if not r["company_move"]]
    res["predicted_no_move"] = {"n": len(no), "moved_2pct": round(sum(abs(r["abn_pub"]) >= 2 for r in no) / max(1, len(no)), 3)}
    pm = [r for r in rows if r["market_move"]]
    res["market_predicted_yes"] = {"n": len(pm), "qqq_moved_1pct": round(sum(abs(r["qqq_pub"]) >= 1 for r in pm) / max(1, len(pm)), 3), "base": round(base_mkt, 3)}
    res["spearman_pred_vs_abn_pub"] = round(ev.spearman([r["abnormal_24h_pct"] for r in rows], [r["abn_pub"] for r in rows]), 3)
    # money: short the predicted drops
    T = [r for r in rows if r["direction"] == "down" and r["abnormal_24h_pct"] <= -2.0]
    res["shorts_hedged_net"], res["shorts_raw_net"] = s([r["hedged_short"] for r in T]), s([r["raw_short"] for r in T])
    res["shorts_walt_raw_net_0.38"] = s([r["raw_short"] + COST_RAW - 0.38 for r in T if r["walt"]])
    lev = lambda r, mm, c: -100.0 if r["max_up"] >= 10 - mm else max(-100.0, 10 * (r["raw_short"] + COST_RAW - c))
    res["lev10_binance_usd"] = s([lev(r, float(BN.get(r["ticker"], {}).get("maint") or 2.5), COST_RAW) for r in T])
    res["lev10_binance_liquidated"] = sum(r["max_up"] >= 10 - float(BN.get(r["ticker"], {}).get("maint") or 2.5) for r in T)
    W = [r for r in T if r["walt"]]
    res["lev10_walt_usd"], res["lev10_walt_liquidated"] = s([lev(r, 6.0, 0.38) for r in W]), sum(r["max_up"] >= 4 for r in W)
    # verdict
    void = []
    if missing / max(1, len(news)) > 0.15: void.append("missing prices")
    if unscored / max(1, len(news)) > 0.05: void.append("unscored")
    if abs(res["control"]["mean_abn"]) > 1 and abs(res["control"]["t"]) > 2: void.append("control drift")
    sh, pdn = res["shorts_hedged_net"], res["predicted_down"]
    money = sh.get("n", 0) > 1 and sh["mean"] > 0 and (sh["t"] or 0) >= 2 and res["shorts_raw_net"]["mean"] > 0
    predicts = pdn.get("n", 0) > 0 and (pdn["z"] or 0) >= 2 and pdn["hit"] >= pdn["base"] + 0.10
    res["void"] = void
    res["verdict"] = "VOID" if void else ("SIGNAL" if money else ("PREDICTS, NOT TRADABLE" if predicts else "NO"))
    res["examples_shorts"] = [{k: (round(r[k], 2) if isinstance(r[k], float) else r[k]) for k in ("id", "pub", "title", "abnormal_24h_pct", "abn_pub", "raw_short")} for r in sorted(T, key=lambda r: r["pub"])][:60]
    json.dump(res, open(HERE / "results.json", "w"), indent=1, ensure_ascii=False)
    with open(HERE / "checked.jsonl", "w") as f:
        for r in rows: f.write(json.dumps(r, ensure_ascii=False) + "\n")
    print(json.dumps({k: v for k, v in res.items() if k != "examples_shorts"}, indent=1))


if __name__ == "__main__":
    main()
