"""v3, step 2: blind predictions. Claude reads one headline at a time and predicts whether it moves the company
and the market. Runs on a GitHub runner (workflow screen.yml, input v3). It never reads prices. Idempotent:
headlines already in predictions.jsonl are skipped. Rules: ../PROTOCOL-v3.md."""
import sys, json, time, pathlib, threading, concurrent.futures as cf, re

HERE = pathlib.Path(__file__).resolve().parent
ROOT = HERE.parents[2]
sys.path.insert(0, str(ROOT / "lab"))
import common as c  # noqa: E402

EID = "screen-M-news-v3"
GUARD_N, GUARD_USD = 20, 0.15
TOTAL_USD = 40.0
DEADLINE_S = 140 * 60
WORKERS = 4

PROMPT = """You are judging one news headline for a stock-market study. Use only the headline and what you knew before it was published. Do not guess what happened after.

Company: {name} (ticker {ticker}). It trades as a perpetual future around the clock (for a private company, a pre-IPO contract).
Published: {pub} UTC by {domain}.
Headline: "{title}"

The headline may not really be about this company (a name can mean something else). If so, say it will not move it.

Predict, from the moment of publication:
1. Will this news move the company's price relative to the Nasdaq-100 (QQQ) by 2% or more within 24 hours? Which way, and about how much?
2. Will this news by itself move the whole US stock market (QQQ) by 1% or more within 24 hours?

Answer with one JSON object and nothing else:
{{"company_move": true or false, "direction": "down|up|none", "abnormal_24h_pct": <expected company return minus QQQ return over 24 hours, in percent>, "market_move": true or false, "why": "<at most 20 words>"}}"""


def parse(text):
    m = re.search(r"\{.*\}", text or "", re.S)
    if not m: return None
    try:
        j = json.loads(m.group(0))
        d = str(j["direction"]).lower()
        if d not in ("down", "up", "none"): return None
        return {"company_move": bool(j["company_move"]), "direction": d, "abnormal_24h_pct": float(j["abnormal_24h_pct"]),
                "market_move": bool(j["market_move"]), "why": str(j.get("why", ""))[:300]}
    except (ValueError, KeyError, TypeError):
        return None


def main():
    news = [json.loads(l) for l in open(HERE / "news.jsonl")]
    out = HERE / "predictions.jsonl"
    done = {json.loads(l)["id"] for l in open(out)} if out.exists() else set()
    todo = [x for x in news if x["id"] not in done]
    print(f"{len(todo)} headlines to predict, {len(done)} done", flush=True)
    lock, costs, stop = threading.Lock(), [], threading.Event()
    t0 = time.time()

    def one(x):
        if stop.is_set() or time.time() - t0 > DEADLINE_S:
            return
        res, spent = None, 0.0
        for attempt in range(2):
            r = c.llm(PROMPT.format(**x), eid=EID, model="claude-opus-5-5", effort="medium", tools="", budget_usd=0.5, timeout_s=600)
            spent += r["cost_usd"] or 0
            res = parse(r["text"]) if r["ok"] else None
            if res: break
        with lock:
            costs.append(spent)
            with open(out, "a") as f: f.write(json.dumps({"id": x["id"], "cost_usd": round(spent, 4), **(res or {"unscored": True})}) + "\n")
            n, tot = len(costs), sum(costs)
            if n == GUARD_N and tot / n > GUARD_USD:
                print(f"COST GUARD: first {n} calls averaged ${tot / n:.3f}; stopping", flush=True); stop.set()
            if tot > TOTAL_USD:
                print(f"BUDGET STOP: ${tot:.2f}", flush=True); stop.set()
            if n % 50 == 0:
                print(f"{n} predicted, ${tot:.2f}, {time.time() - t0:.0f}s", flush=True)

    with cf.ThreadPoolExecutor(WORKERS) as ex:
        list(ex.map(one, todo))
    print(f"done: {len(costs)} calls this run, ${sum(costs):.2f}", flush=True)


if __name__ == "__main__":
    main()
