"""Stage 1 of the v2 screen: find news stories mechanically, blind to prices and to any LLM output.
Reads the GKG headline DB written by news_scan.py and writes stories.jsonl and placebo.jsonl next to this file.
Rules are in ../PROTOCOL.md ("Stories"). Usage: detect.py NEWS_DB"""
import sys, json, sqlite3, random, statistics, datetime as dt, pathlib, collections
sys.path.insert(0, str(pathlib.Path(__file__).resolve().parent))
from universe import build

HERE = pathlib.Path(__file__).resolve().parent
SEED = 20261122
WIN_START, WIN_END = dt.datetime(2026, 7, 1), dt.datetime(2026, 11, 14, 23, 59)
WARM_END = dt.datetime(2026, 7, 1)
WINDOW = dt.timedelta(hours=6)
BASE = dt.timedelta(days=14)
COOLDOWN = dt.timedelta(days=5)
MIN_DOMAINS, MULT = 4, 4.0
CAP = 500
P = lambda s: dt.datetime.strptime(s, "%Y%m%d%H%M%S")


def main():
    U = build()
    raw = json.load(open(HERE.parent / "notes" / "universe_raw_20261122.json"))
    con = sqlite3.connect(sys.argv[1])
    rows = con.execute("select ts, domain, ticker, tone, title from art where tone is not null").fetchall()
    warm = sorted(r[3] for r in rows if P(r[0]) < WARM_END)
    neg_tone = warm[len(warm) // 4]                      # 25th percentile of warm-up tone
    by_t = collections.defaultdict(list)
    for ts, dom, t, tone, title in rows:
        by_t[t].append((P(ts), dom, tone, title))
    stories, all_triggers = [], collections.defaultdict(list)
    for t, arts in by_t.items():
        arts.sort()
        neg = [(x[0], x[1]) for x in arts if x[2] <= neg_tone]
        times = sorted({x[0] for x in neg})
        last = None
        i0 = j0 = k = 0
        for now in times:                                  # a trigger can only fire when a new file adds articles
            while neg[i0][0] <= now - WINDOW: i0 += 1        # window (now-6h, now]
            while neg[j0][0] <= now - WINDOW - BASE: j0 += 1  # baseline (now-6h-14d, now-6h]
            while k < len(neg) and neg[k][0] <= now: k += 1
            cur = {d for (s, d) in neg[i0:k]}
            base_n = sum(1 for (s, d) in neg[j0:i0])
            base = base_n / (BASE / WINDOW)
            if len(cur) >= max(MIN_DOMAINS, MULT * base) and (last is None or now - last >= COOLDOWN):
                last = now
                all_triggers[t].append(now)
                entry = now + dt.timedelta(minutes=15)
                listed = U[t]["binance"]
                if not (WIN_START <= entry <= WIN_END) or not listed or entry < dt.datetime.fromisoformat(listed) + dt.timedelta(days=1):
                    continue
                ctx = [x for x in arts if entry - dt.timedelta(hours=48) <= x[0] <= now]
                seen, lines = set(), []
                for x in sorted(ctx, key=lambda x: x[0], reverse=True):
                    if x[3] in seen: continue
                    seen.add(x[3]); lines.append([x[0].strftime("%Y-%m-%d %H:%M"), x[1], x[3]])
                    if len(lines) == 40: break
                lt = U[t].get("lighter")
                stories.append({"id": f"{t}-{now:%Y%m%d%H%M}", "ticker": t, "name": raw.get(t, {}).get("name") or U[t]["aliases"][0],
                                "trigger": now.strftime("%Y-%m-%d %H:%M"), "entry": entry.strftime("%Y-%m-%d %H:%M"),
                                "domains_6h": len(cur), "base_6h": round(base, 2),
                                "walt": bool(lt and dt.datetime.fromisoformat(lt) + dt.timedelta(days=1) <= entry),
                                "headlines": lines})
    stories.sort(key=lambda s: s["entry"])
    rnd = random.Random(SEED)
    scored = set(s["id"] for s in stories) if len(stories) <= CAP else set(s["id"] for s in rnd.sample(stories, CAP))
    for s in stories:
        s["to_score"] = s["id"] in scored
    # placebo: same ticker, random time 3-30 days before entry, no trigger within 2 days, inside the window
    rnd = random.Random(SEED + 1)
    plac = []
    for s in stories:
        e = dt.datetime.strptime(s["entry"], "%Y-%m-%d %H:%M")
        for _ in range(50):
            q = e - dt.timedelta(minutes=15 * rnd.randint(3 * 96, 30 * 96))
            if q < max(WIN_START, dt.datetime.fromisoformat(U[s["ticker"]]["binance"]) + dt.timedelta(days=1)):
                continue
            if any(abs(q - g) < dt.timedelta(days=2) for g in all_triggers[s["ticker"]]):
                continue
            plac.append({"id": f"P-{s['id']}", "ticker": s["ticker"], "entry": q.strftime("%Y-%m-%d %H:%M")})
            break
    with open(HERE / "stories.jsonl", "w") as f:
        for s in stories: f.write(json.dumps(s, ensure_ascii=False) + "\n")
    with open(HERE / "placebo.jsonl", "w") as f:
        for p in plac: f.write(json.dumps(p) + "\n")
    months = collections.Counter(s["entry"][:7] for s in stories)
    summary = {"neg_tone_p25_warmup": neg_tone, "articles": len(rows), "stories": len(stories),
               "to_score": len(scored), "placebo": len(plac), "walt_stories": sum(s["walt"] for s in stories),
               "by_month": dict(sorted(months.items())),
               "top_tickers": collections.Counter(s["ticker"] for s in stories).most_common(15)}
    json.dump(summary, open(HERE / "stories_summary.json", "w"), indent=1)
    print(json.dumps(summary))


if __name__ == "__main__":
    main()
