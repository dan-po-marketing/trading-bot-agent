"""Stage 3 of the v2 screen: prices, returns, controls and the verdict. Runs on the Mac (Binance futures answer
HTTP 451 to US runners). Reads stories.jsonl, placebo.jsonl and scores.jsonl; writes results.json.
Rules: ../PROTOCOL.md ("Returns", "Costs", "Control", "Bar", "Falsifier"). Usage: evaluate.py CACHE_DB"""
import sys, json, math, time, sqlite3, random, statistics as st, datetime as dt, pathlib, ssl, urllib.request, collections
import certifi

HERE = pathlib.Path(__file__).resolve().parent
CTX = ssl.create_default_context(cafile=certifi.where())
H = {"24h": 24, "72h": 72, "120h": 120}
COST = {"primary": 0.40, "stress": 1.20}        # % per hedged unit, round trip, fees + spread (both legs)
COST_RAW = {"primary": 0.30, "stress": 1.00}    # % per unhedged short
TRIG = -2.0
BN = {b["sym"].replace("USDT", ""): b for b in json.load(open(HERE.parent / "notes" / "binance_equity_perps_20261122.json"))}


def get(url):
    for a in range(4):
        try:
            return json.loads(urllib.request.urlopen(urllib.request.Request(url, headers={"User-Agent": "lab-research-probe/1.0"}), timeout=30, context=CTX).read())
        except urllib.error.HTTPError as e:
            if e.code in (400, 401, 403, 404, 451) or a == 3: raise
        except Exception:
            if a == 3: raise
        time.sleep(2 * 2 ** a)


class Prices:
    def __init__(self, db):
        self.con = sqlite3.connect(db)
        self.con.execute("create table if not exists k(sym text, start int, data text, primary key(sym, start))")
        self.con.execute("create table if not exists f(sym text, start int, data text, primary key(sym, start))")

    def klines(self, sym, start_ms):
        r = self.con.execute("select data from k where sym=? and start=?", (sym, start_ms)).fetchone()
        if r: return json.loads(r[0])
        d = get(f"https://fapi.binance.com/fapi/v1/klines?symbol={sym}USDT&interval=5m&startTime={start_ms}&limit=1500")
        d = [[x[0], float(x[1]), float(x[2]), float(x[3])] for x in d]   # open time, open, high, low
        self.con.execute("insert or replace into k values (?,?,?)", (sym, start_ms, json.dumps(d))); self.con.commit()
        time.sleep(0.15)
        return d

    def funding(self, sym, start_ms, end_ms):
        r = self.con.execute("select data from f where sym=? and start=?", (sym, start_ms)).fetchone()
        if r: return json.loads(r[0])
        d = get(f"https://fapi.binance.com/fapi/v1/fundingRate?symbol={sym}USDT&startTime={start_ms}&endTime={end_ms}&limit=100")
        d = [[x["fundingTime"], float(x["fundingRate"])] for x in d]
        self.con.execute("insert or replace into f values (?,?,?)", (sym, start_ms, json.dumps(d))); self.con.commit()
        time.sleep(0.15)
        return d


def at(bars, t_ms):
    for b in bars:
        if b[0] >= t_ms: return b
    return None


def unit(P, ticker, entry):
    """Short returns in % for one entry time, or None when prices are missing."""
    e = dt.datetime.strptime(entry, "%Y-%m-%d %H:%M").replace(tzinfo=dt.timezone.utc)
    s_ms = int(e.timestamp() * 1000)
    try:
        bx, bq = P.klines(ticker, s_ms), P.klines("QQQ", s_ms)
    except Exception:
        return None
    if not bx or not bq or bx[0][0] - s_ms > 3600_000: return None
    px0, pq0 = bx[0][1], at(bq, s_ms)
    if not pq0: return None
    out = {}
    for name, h in H.items():
        t = s_ms + h * 3600_000
        x1, q1 = at(bx, t), at(bq, t)
        if not x1 or not q1 or x1[0] - t > 3600_000: return None
        out[f"raw_{name}"] = -(x1[1] / px0 - 1) * 100
        out[f"hedged_{name}"] = -((x1[1] / px0 - 1) - (q1[1] / pq0[1] - 1)) * 100
    end = s_ms + 120 * 3600_000
    try:
        fr = P.funding(ticker, s_ms, end)
    except Exception:
        fr = []
    out["funding_120h"] = sum(r for (t, r) in fr if s_ms < t <= end) * 100      # shorts receive positive funding
    out["max_up_120h"] = (max(b[2] for b in bx if b[0] < end) / px0 - 1) * 100
    return out


def tstat(xs):
    if len(xs) < 2: return None
    sd = st.stdev(xs)
    return st.mean(xs) / (sd / math.sqrt(len(xs))) if sd > 0 else None


def welch(a, b):
    if len(a) < 2 or len(b) < 2: return None
    return (st.mean(a) - st.mean(b)) / math.sqrt(st.variance(a) / len(a) + st.variance(b) / len(b))


def spearman(x, y):
    def rank(v):
        o = sorted(range(len(v)), key=lambda i: v[i]); r = [0] * len(v)
        i = 0
        while i < len(o):
            j = i
            while j + 1 < len(o) and v[o[j + 1]] == v[o[i]]: j += 1
            for k in range(i, j + 1): r[o[k]] = (i + j) / 2
            i = j + 1
        return r
    rx, ry = rank(x), rank(y)
    mx, my = st.mean(rx), st.mean(ry)
    num = sum((a - mx) * (b - my) for a, b in zip(rx, ry))
    den = math.sqrt(sum((a - mx) ** 2 for a in rx) * sum((b - my) ** 2 for b in ry))
    return num / den if den else None


def winsor(xs, lo=0.025, hi=0.975):
    s = sorted(xs); a, b = s[int(lo * (len(s) - 1))], s[int(hi * (len(s) - 1))]
    return [min(max(x, a), b) for x in xs]


def summ(xs):
    if not xs: return {"n": 0}
    return {"n": len(xs), "mean": round(st.mean(xs), 3), "sd": round(st.stdev(xs), 3) if len(xs) > 1 else None,
            "t": round(tstat(xs), 2) if tstat(xs) is not None else None, "wins": sum(x > 0 for x in xs)}


def lev10(u, mm_pct, cost):
    """$ result of a $100-margin short at 10x: liquidated (lose the margin) if the price rose by 10% - mm."""
    if u["max_up_120h"] >= 10 - mm_pct: return -100.0
    return max(-100.0, 10 * (u["raw_120h"] + u["funding_120h"] - cost))


def main():
    P = Prices(sys.argv[1])
    stories = [json.loads(l) for l in open(HERE / "stories.jsonl")]
    plac = [json.loads(l) for l in open(HERE / "placebo.jsonl")]
    scores = {}
    for l in open(HERE / "scores.jsonl"):
        r = json.loads(l); scores[r["id"]] = r
    S = [s for s in stories if s["to_score"]]
    rows, missing = [], 0
    for s in S:
        u = unit(P, s["ticker"], s["entry"])
        sc = scores.get(s["id"], {"unscored": True})
        if u is None: missing += 1; continue
        trig = (not sc.get("unscored")) and sc["new_negative"] and sc["abnormal_5d_pct"] <= TRIG
        rows.append({**{k: s[k] for k in ("id", "ticker", "entry", "walt")}, **u, **{k: sc.get(k) for k in ("new_negative", "kind", "abnormal_5d_pct", "p_down_3pct", "why", "unscored")}, "trigger": bool(trig)})
    unscored = sum(1 for s in S if scores.get(s["id"], {"unscored": True}).get("unscored"))
    prow = [u for p in plac if (u := unit(P, p["ticker"], p["entry"])) is not None]

    def net(r, h="120h", c="primary"): return r[f"hedged_{h}"] + (r["funding_120h"] if h == "120h" else 0) - COST[c]
    def netraw(r, c="primary"): return r["raw_120h"] + r["funding_120h"] - COST_RAW[c]
    T = [r for r in rows if r["trigger"]]
    N = [r for r in rows if not r["trigger"] and not r.get("unscored")]
    tn, nn = [net(r) for r in T], [net(r) for r in N]
    res = {"stories_scored_set": len(S), "priced": len(rows), "missing_prices": missing, "unscored": unscored,
           "trigger": summ(tn), "non_trigger": summ(nn), "welch_t_trigger_vs_non": round(welch(tn, nn), 2) if welch(tn, nn) is not None else None,
           "all_stories_mechanical": summ([net(r) for r in rows]),
           "placebo_gross_hedged_120h": summ([p["hedged_120h"] for p in prow]),
           "trigger_raw_net_120h": summ([netraw(r) for r in T]),
           "trigger_stress": summ([net(r, c="stress") for r in T]),
           "trigger_24h": summ([net(r, "24h") for r in T]), "trigger_72h": summ([net(r, "72h") for r in T]),
           "trigger_winsorized": summ(winsor(tn)) if len(tn) > 2 else None,
           "trigger_without_best": summ(sorted(tn)[:-1]) if tn else None,
           "spearman_pred_vs_realized": round(spearman([-r["abnormal_5d_pct"] for r in rows if r.get("abnormal_5d_pct") is not None], [r["hedged_120h"] for r in rows if r.get("abnormal_5d_pct") is not None]), 3) if rows else None,
           "walt_trigger": summ([net(r) for r in T if r["walt"]]),
           "walt_trigger_raw_net": summ([r["raw_120h"] + r["funding_120h"] - 0.38 for r in T if r["walt"]]),
           "by_kind": {k: summ([net(r) for r in T if r["kind"] == k]) for k in sorted({r["kind"] for r in T})},
           }
    # 10x readouts on the raw short: Binance (its own maintenance margin) and Walt/Lighter (6%)
    res["lev10_binance_usd"] = summ([lev10(r, float(BN.get(r["ticker"], {}).get("maint") or 2.5), COST_RAW["primary"]) for r in T])
    res["lev10_binance_liquidated"] = sum(1 for r in T if r["max_up_120h"] >= 10 - float(BN.get(r["ticker"], {}).get("maint") or 2.5))
    W = [r for r in T if r["walt"]]
    res["lev10_walt_usd"] = summ([lev10(r, 6.0, 0.38) for r in W])
    res["lev10_walt_liquidated"] = sum(1 for r in W if r["max_up_120h"] >= 4.0)
    # calibration of p_down_3pct
    cal = collections.defaultdict(list)
    for r in rows:
        if r.get("p_down_3pct") is not None:
            cal[min(int(r["p_down_3pct"] * 5), 4)].append(r["hedged_120h"] >= 3)
    res["calibration_p_down_3pct"] = {f"{b / 5:.1f}-{(b + 1) / 5:.1f}": [len(v), round(sum(v) / len(v), 2)] for b, v in sorted(cal.items())}
    # falsifier and bar
    pl = res["placebo_gross_hedged_120h"]
    void = []
    if pl["n"] > 1 and abs(pl["mean"]) > 1 and abs(pl["t"] or 0) > 2: void.append("placebo")
    if S and missing / len(S) > 0.15: void.append("missing prices")
    if S and unscored / len(S) > 0.05: void.append("unscored")
    first, last = min(s["entry"] for s in S), max(s["entry"] for s in S)
    months = (dt.datetime.fromisoformat(last) - dt.datetime.fromisoformat(first)).days / 30.4
    tr = res["trigger"]
    bar = {"break_even": tr.get("n", 0) > 0 and tr["mean"] >= 0,
           "beats_control": (res["welch_t_trigger_vs_non"] or 0) > 0}
    if tr.get("n", 0) > 1 and tr["mean"] > 0:
        need = (2.84 * tr["sd"] / tr["mean"]) ** 2
        per_42d = tr["n"] / months * 42 / 30.4
        bar["forward_n_needed"], bar["forward_n_per_42d"] = round(need), round(per_42d)
        bar["testable_forward"] = need <= per_42d
    else:
        bar["testable_forward"] = False
    res["bar"], res["void"] = bar, void
    res["verdict"] = "VOID" if void else ("PASS" if all(bar[k] for k in ("break_even", "beats_control", "testable_forward")) else "FAIL")
    res["book_month_pct"] = round(tr.get("n", 0) / months * (tr.get("mean") or 0) / 10, 2) if months > 0 else None  # $100 shorts on $1,000
    res["openai_events"] = [{k: r[k] for k in ("id", "trigger", "abnormal_5d_pct", "raw_120h", "hedged_120h", "why")} for r in rows if r["ticker"] == "OPENAI"]
    json.dump(res, open(HERE / "results.json", "w"), indent=1)
    with open(HERE / "units.jsonl", "w") as f:
        for r in rows: f.write(json.dumps(r) + "\n")
    print(json.dumps(res, indent=1))


if __name__ == "__main__":
    main()
