"""v3, step 1: pick news headlines by a fixed rule, blind to prices. Reads the GKG headline DB written by
../v2/news_scan.py; writes news.jsonl and control.jsonl here. Rules: ../PROTOCOL-v3.md. Usage: select.py NEWS_DB"""
import sys, json, re, random, sqlite3, datetime as dt, pathlib, collections
HERE = pathlib.Path(__file__).resolve().parent
sys.path.insert(0, str(HERE.parent / "v2"))
from universe import build

SEED, N = 20261123, 5000          # N above the pool size: every eligible headline is used
START, END = dt.datetime(2026, 7, 1), dt.datetime(2026, 11, 19, 23, 59)
NEG_TONE = -0.869565217391304        # v2's warm-up 25th percentile, reused unchanged
OUTLETS = {"reuters.com", "bloomberg.com", "cnbc.com", "wsj.com", "ft.com", "apnews.com", "nytimes.com",
           "washingtonpost.com", "theverge.com", "techcrunch.com", "businessinsider.com", "marketwatch.com",
           "theinformation.com", "axios.com", "fortune.com", "bbc.com", "bbc.co.uk", "theguardian.com", "wired.com",
           "arstechnica.com", "engadget.com", "semafor.com", "politico.com", "latimes.com", "barrons.com",
           "nbcnews.com", "cbsnews.com", "cnn.com", "npr.org"}
PRICE = re.compile(r"\b(shares?|stocks?|stock's|price targets?|valuations?|market (cap|value)|investors?|"
                   r"Wall Street|Nasdaq|Dow|S&P|sell-?offs?|downgrades?d?|upgrades?d?|buy|"
                   r"plunge[sd]?|tumble[sd]?|slump(s|ed)?|sinks?|sank|soar(s|ed)?|surge[sd]?|rall(y|ies|ied)|"
                   r"slides?|slid|jump(s|ed)?|rebounds?|rebounded)\b|\d+(\.\d+)?\s?%", re.I)
P = lambda s: dt.datetime.strptime(s, "%Y%m%d%H%M%S")


def main():
    U = build()
    raw = json.load(open(HERE.parent / "notes" / "universe_raw_20261122.json"))
    con = sqlite3.connect(sys.argv[1])
    rows = con.execute("select ts, pub, domain, url, title, tone, ticker from art where tone <= ? order by ts", (NEG_TONE,)).fetchall()
    seen_titles, per_day, pool = set(), set(), []
    for ts, pub, dom, url, title, tone, t in rows:
        seen = P(ts)
        p = P(pub) if pub and P(pub) <= seen else seen
        if not (START <= p <= END) or dom not in OUTLETS or PRICE.search(title):
            continue
        listed = U[t]["binance"]
        if not listed or p < dt.datetime.fromisoformat(listed) + dt.timedelta(days=1):
            continue
        key = title.strip().lower()
        if key in seen_titles or (t, p.date()) in per_day:
            continue
        seen_titles.add(key); per_day.add((t, p.date()))
        pool.append({"ticker": t, "name": raw.get(t, {}).get("name") or U[t]["aliases"][0], "title": title, "domain": dom,
                     "url": url, "pub": p.strftime("%Y-%m-%d %H:%M"), "seen": seen.strftime("%Y-%m-%d %H:%M"),
                     "entry": (seen + dt.timedelta(minutes=15)).strftime("%Y-%m-%d %H:%M"),
                     "walt": bool(U[t].get("lighter") and dt.datetime.fromisoformat(U[t]["lighter"]) + dt.timedelta(days=1) <= p)})
    rnd = random.Random(SEED)
    news = sorted(rnd.sample(pool, min(N, len(pool))), key=lambda x: x["pub"])
    for i, x in enumerate(news):
        x["id"] = f"N{i + 1:03d}-{x['ticker']}"
    # control: the same name at a random 15-minute time 3-30 days before publication, inside the window, after listing
    rnd = random.Random(SEED + 1)
    ctrl = []
    for x in news:
        p = dt.datetime.strptime(x["pub"], "%Y-%m-%d %H:%M")
        lo = max(START, dt.datetime.fromisoformat(U[x["ticker"]]["binance"]) + dt.timedelta(days=1))
        for _ in range(50):
            q = p - dt.timedelta(minutes=15 * rnd.randint(3 * 96, 30 * 96))
            if q >= lo:
                ctrl.append({"id": "C-" + x["id"], "ticker": x["ticker"], "pub": q.strftime("%Y-%m-%d %H:%M")}); break
    with open(HERE / "news.jsonl", "w") as f:
        for x in news: f.write(json.dumps(x, ensure_ascii=False) + "\n")
    with open(HERE / "control.jsonl", "w") as f:
        for c in ctrl: f.write(json.dumps(c) + "\n")
    s = {"pool": len(pool), "sampled": len(news), "control": len(ctrl), "walt": sum(x["walt"] for x in news),
         "outlets": collections.Counter(x["domain"] for x in news).most_common(10),
         "tickers": collections.Counter(x["ticker"] for x in news).most_common(10)}
    json.dump(s, open(HERE / "news_summary.json", "w"), indent=1)
    print(json.dumps(s))


if __name__ == "__main__":
    main()
