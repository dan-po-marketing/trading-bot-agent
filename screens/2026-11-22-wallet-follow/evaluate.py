"""Screen L1, stage 4: follow the signals at a delay, at the taker's price, to resolution; compare with the control.
Rules: PROTOCOL.md ("Test", "Statistics", "Bar"). Usage: evaluate.py CACHE_DB [WORKERS]"""
import sys, json, math, random, statistics as st, pathlib, time, concurrent.futures as cf
sys.path.insert(0, str(pathlib.Path(__file__).resolve().parent))   # python -I drops the script's folder
import pm  # noqa: E402

HERE = pathlib.Path(__file__).resolve().parent
cache = pm.Cache(sys.argv[1])
W = int(sys.argv[2]) if len(sys.argv) > 2 else 12
DELAYS = {"1h": 3600, "6h": 21600}
COSTS = {"primary": 0.01, "stress": 0.02}
NOW = int(time.time())


def signals(rows):
    """Group one wallet's taker buys of a token within 60 minutes of the group's first fill."""
    out, open_ = [], {}
    for w, side, tok, cid, size, price, t, slug, ev, title in sorted(rows, key=lambda r: r[6]):
        g = open_.get(tok)
        if g and t - g["t0"] <= 3600:
            g["usd"] += size * price
            continue
        g = {"wallet": w, "token": tok, "cid": cid, "t0": t, "usd": size * price, "slug": slug, "title": title}
        open_[tok] = g
        out.append(g)
    return out


def welch(a, b):
    if len(a) < 2 or len(b) < 2:
        return None
    va, vb = st.variance(a) / len(a), st.variance(b) / len(b)
    return (st.mean(a) - st.mean(b)) / math.sqrt(va + vb) if va + vb > 0 else None


def summary(units):
    xs = [u["ret"] for u in units]
    if not xs:
        return {"n": 0}
    m, t = pm.c.clustered_t(xs, [u["event"] for u in units])
    ev = {}
    for u in units:
        ev[u["event"]] = ev.get(u["event"], 0.0) + u["ret"]
    best = max(ev, key=ev.get)
    rest = [u["ret"] for u in units if u["event"] != best]
    return {"n": len(xs), "events": len(ev), "wallets": len({u["wallet"] for u in units}), "mean": round(m, 4),
            "t": round(t, 2) if t is not None else None, "wins": sum(x > 0 for x in xs),
            "mean_without_best_event": round(st.mean(rest), 4) if rest else None, "best_event": best}


def event_means(units):
    ev = {}
    for u in units:
        ev.setdefault(u["event"], []).append(u["ret"])
    return [st.mean(v) for v in ev.values()]


def main():
    sel = json.loads((HERE / "wallets.json").read_text())
    groups = {"followed": [x["wallet"] for x in sel["followed"]], "control": [x["wallet"] for x in sel["control"]]}
    sigs = []
    for g, ws in groups.items():
        for w in ws:
            v = cache.get(f"sig:{w}")
            for s in signals(v["rows"]):
                if s["t0"] < pm.T_START or s["t0"] > pm.T_END:
                    continue
                s["group"] = g
                sigs.append(s)
    gm = pm.gamma_lookup(cache, sorted({s["cid"] for s in sigs}))
    jobs = []
    for s in sigs:
        m = gm.get(s["cid"])
        s["event"] = (m or {}).get("event") or s["cid"]
        s["excluded"] = pm.excluded(s["slug"], s["title"]) or (m is not None and pm.excluded(m["slug"], m["q"]))
        for d, sec in DELAYS.items():
            end = pm.parse_time((m or {}).get("end"))
            if s["excluded"] or (end is not None and end < s["t0"] + sec):
                continue
            jobs.append((s["token"], s["t0"] + sec))
        jobs.append((s["token"], pm.MARK_AT))
    with cf.ThreadPoolExecutor(W) as ex:
        list(ex.map(lambda j: pm.price_as_of(cache, *j), sorted(set(jobs))))

    res = {"signals_raw": len(sigs), "excluded_series": sum(s["excluded"] for s in sigs)}
    units = {}
    for d, sec in DELAYS.items():
        elig = missing = marked = 0
        for s in sigs:
            m = gm.get(s["cid"])
            end = pm.parse_time((m or {}).get("end"))
            if s["excluded"] or (end is not None and end < s["t0"] + sec):
                continue
            elig += 1
            at = s["t0"] + sec
            px = pm.price_as_of(cache, s["token"], at) if m else None
            if not px or at - px[1] > 3600:
                missing += 1
                continue
            p = px[0]
            pay = pm.resolved_payout(m, NOW)
            if pay is not None:
                out = pay.get(s["token"])
            else:
                mk = pm.price_as_of(cache, s["token"], pm.MARK_AT)
                out = mk[0] if mk else None
                marked += 1
            if out is None:
                missing += 1
                continue
            fee = m["fee_rate"] * (p * (1 - p)) ** m["fee_exp"]
            for cname, h in COSTS.items():
                if p <= 0.01 or p + h >= 0.99:
                    continue
                r = out / (p + h + fee) - 1
                units.setdefault((d, cname, s["group"]), []).append(
                    {"ret": r, "event": s["event"], "wallet": s["wallet"], "t_entry": at, "p": p, "fee": fee,
                     "payout": out, "exit_t": pm.parse_time(m.get("closed_time")) if pay is not None else pm.MARK_AT,
                     "token": s["token"], "cid": s["cid"]})
        res[f"delay_{d}"] = {"eligible": elig, "missing_price": missing, "marked_at_11_22": marked,
                             "missing_share": round(missing / elig, 3) if elig else None}
        for cname in COSTS:
            f, k = units.get((d, cname, "followed"), []), units.get((d, cname, "control"), [])
            res[f"delay_{d}"][cname] = {"followed": summary(f), "control": summary(k),
                                         "welch_t_followed_minus_control": (round(welch(event_means(f), event_means(k)), 2)
                                                                            if welch(event_means(f), event_means(k)) is not None else None)}

    # monthly on a bank, for information: primary delay, stress costs, followed wallets
    U = units.get(("1h", "stress", "followed"), [])
    if U:
        edges = sorted([(u["t_entry"], 1) for u in U] + [(max(u["exit_t"] or pm.MARK_AT, u["t_entry"] + 1), -1) for u in U])
        open_, peak = 0, 0
        for _, x in edges:
            open_ += x
            peak = max(peak, open_)
        months = {}
        for u in U:
            k = time.strftime("%Y-%m", time.gmtime(u["t_entry"]))
            months[k] = months.get(k, 0.0) + u["ret"]
        res["bank"] = {"peak_dollars_at_risk": peak,
                       "monthly_pct_on_peak": {k: round(100 * v / peak, 2) for k, v in sorted(months.items())}}

    # validation of the entry price against other takers' buys within +-10 minutes
    val = []
    for u in random.Random(20261124).sample(U, min(100, len(U))):
        rows, _ = pm.walk_trades(40, condition=u["cid"])
        near = [r[5] for r in rows if r[2] == u["token"] and r[1] == "BUY" and abs(r[6] - u["t_entry"]) <= 600]
        if near:
            val.append(st.median(near) - u["p"])
    res["entry_validation"] = {"checked": len(val), "median_taker_minus_p": round(st.median(val), 4) if val else None,
                               "mean_taker_minus_p": round(st.mean(val), 4) if val else None}

    # bar
    P = res["delay_1h"]["stress"]
    f, wt = P["followed"], P["welch_t_followed_minus_control"]
    void = []
    if f.get("wallets", 0) < 25:
        void.append("fewer than 25 followed wallets with signals")
    if (res["delay_1h"]["missing_share"] or 0) > 0.30:
        void.append("more than 30% of signals lack an entry price")
    ok = (f.get("n", 0) > 1 and f["mean"] > 0 and (f["t"] or 0) >= 2.0 and (wt or 0) >= 1.0
          and P["control"].get("n", 0) > 1 and f["mean"] > P["control"]["mean"] and (f["mean_without_best_event"] or 0) > 0)
    res["void"] = void
    res["verdict"] = "VOID" if void else ("PASS-SCREEN" if ok else "FAIL")
    if f.get("t"):
        res["power"] = {"t_needed_for_42_day_stage": round(2.84 * math.sqrt(38 / 42), 2),
                        "forward_testable": f["t"] >= 2.84 * math.sqrt(38 / 42)}
    (HERE / "results.json").write_text(json.dumps(res, indent=1) + "\n")
    with open(HERE / "units.jsonl", "w") as fo:
        for (d, cname, g), us in sorted(units.items()):
            for u in us:
                fo.write(json.dumps({"delay": d, "cost": cname, "group": g, **{k: (round(v, 5) if isinstance(v, float) else v)
                                     for k, v in u.items() if k not in ("token",)}}) + "\n")
    print(json.dumps(res, indent=1))


if __name__ == "__main__":
    main()
