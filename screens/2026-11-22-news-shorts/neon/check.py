"""Neon vs Claude, step 3: check Neon's committed predictions against the prices v3 already computed, and compare with
Claude on the same headlines (../PROTOCOL-neon.md, "Checks" and "Bar"). Run only after every batch is committed."""
import json, math, statistics as st, pathlib, sys

HERE = pathlib.Path(__file__).resolve().parent
sys.path.insert(0, str(HERE.parent / "v2"))
import evaluate as ev  # noqa: E402  (spearman)


def s(xs):
    if len(xs) < 2:
        return {"n": len(xs)}
    m, sd = st.mean(xs), st.stdev(xs)
    return {"n": len(xs), "mean": round(m, 3), "t": round(m / (sd / math.sqrt(len(xs))), 2) if sd else None, "wins": sum(x > 0 for x in xs)}


def binom_two_sided(k, n):
    """Exact McNemar p-value: discordant pairs k of n under p = 0.5."""
    if n == 0:
        return 1.0
    tail = sum(math.comb(n, i) for i in range(0, min(k, n - k) + 1)) / 2 ** n
    return min(1.0, 2 * tail)


def model_view(rows, key, base):
    P = lambda r: r[key]
    g = [r for r in rows if P(r)["company_move"] and P(r)["direction"] == "down"]
    hit = sum(r["abn_pub"] <= -2 for r in g) / len(g) if g else None
    z = (hit - base["p_down2"]) / math.sqrt(base["p_down2"] * (1 - base["p_down2"]) / len(g)) if g else None
    T = [r for r in rows if P(r)["direction"] == "down" and P(r)["abnormal_24h_pct"] <= -2.0]
    up = [r for r in rows if P(r)["company_move"] and P(r)["direction"] == "up"]
    return {"predicted_down": {"n": len(g), "hit": round(hit, 3) if g else None, "base": base["p_down2"], "z": round(z, 2) if g else None},
            "predicted_up": {"n": len(up), "hit": round(sum(r["abn_pub"] >= 2 for r in up) / len(up), 3) if up else None, "base": base["p_up2"]},
            "spearman": round(ev.spearman([P(r)["abnormal_24h_pct"] for r in rows], [r["abn_pub"] for r in rows]), 3),
            "shorts_hedged_net": s([r["hedged_short"] for r in T]), "shorts_raw_net": s([r["raw_short"] for r in T])}


def correct(p, r):
    """A call is right when the headline moved >= 2% against QQQ and the model called that direction."""
    return p["company_move"] and ((p["direction"] == "down" and r["abn_pub"] <= -2) or (p["direction"] == "up" and r["abn_pub"] >= 2))


def main():
    base = json.loads((HERE.parent / "v3" / "results.json").read_text())["control"]
    sub = json.loads((HERE / "subset.json").read_text())
    ids = [x["id"] for b in sub["batches"] for x in b]
    neon = {json.loads(l)["id"]: json.loads(l) for l in open(HERE / "predictions.jsonl")}
    chk = {json.loads(l)["id"]: json.loads(l) for l in open(HERE.parent / "v3" / "checked.jsonl")}
    unscored = [i for i in ids if i not in neon or neon[i].get("unscored")]
    rows = []
    for i in ids:
        if i in unscored or i not in chk:
            continue
        r = chk[i]
        rows.append({**r, "claude": {k: r[k] for k in ("company_move", "direction", "abnormal_24h_pct")}, "neon": neon[i]})
    res = {"headlines": len(ids), "checked": len(rows), "unscored": len(unscored),
           "neon": model_view(rows, "neon", base), "claude_same_headlines": model_view(rows, "claude", base)}
    moved = [r for r in rows if abs(r["abn_pub"]) >= 2]
    nr = sum(correct(r["neon"], r) and not correct(r["claude"], r) for r in moved)
    cr = sum(correct(r["claude"], r) and not correct(r["neon"], r) for r in moved)
    res["paired_on_moves"] = {"headlines_moved_2pct": len(moved), "neon_right": sum(correct(r["neon"], r) for r in moved),
                              "claude_right": sum(correct(r["claude"], r) for r in moved), "only_neon": nr, "only_claude": cr,
                              "mcnemar_p": round(binom_two_sided(min(nr, cr), nr + cr), 4)}
    res["agreement_direction"] = round(sum(r["neon"]["direction"] == r["claude"]["direction"] for r in rows) / len(rows), 3)
    n = res["neon"]
    sh = n["shorts_hedged_net"]
    money = sh.get("n", 0) > 1 and sh["mean"] > 0 and (sh["t"] or 0) >= 2 and n["shorts_raw_net"].get("mean", -1) > 0
    pdn = n["predicted_down"]
    predicts = pdn["n"] > 0 and (pdn["z"] or 0) >= 2 and pdn["hit"] >= pdn["base"] + 0.10
    void = ["unscored"] if len(unscored) > 0.05 * len(ids) else []
    res["verdict_neon"] = "VOID" if void else ("SIGNAL" if money else ("PREDICTS, NOT TRADABLE" if predicts else "NO"))
    res["verdict_difference"] = "DIFFERENT" if res["paired_on_moves"]["mcnemar_p"] < 0.05 else "NO CLEAR DIFFERENCE"
    (HERE / "results.json").write_text(json.dumps(res, indent=1) + "\n")
    print(json.dumps(res, indent=1))


if __name__ == "__main__":
    main()
