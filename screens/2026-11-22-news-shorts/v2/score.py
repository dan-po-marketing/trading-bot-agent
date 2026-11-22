"""Stage 2 of the v2 screen: Claude scores each story from its headlines only. Runs on a GitHub runner
(workflow screen.yml), because the lab's Claude token lives there. It never reads prices.
Idempotent: stories already in scores.jsonl are skipped, so a rerun continues. Rules: ../PROTOCOL.md ("Scorer")."""
import sys, json, time, pathlib, threading, concurrent.futures as cf, re

HERE = pathlib.Path(__file__).resolve().parent
ROOT = HERE.parents[2]
sys.path.insert(0, str(ROOT / "lab"))
import common as c  # noqa: E402

EID = "screen-M-news-v2"
GUARD_N, GUARD_USD = 20, 0.15          # stop if the first 20 calls average above $0.15
TOTAL_USD = 77.0                       # 17% of the weekly limit at $4.54 per 1%
DEADLINE_S = 140 * 60                  # leave time for the save step inside the 170-minute job
WORKERS = 4

PROMPT = """You are judging company news for a stock-market study. Use only the headlines below and what you knew before they were published. Do not guess what happened after.

Company: {name} (ticker {ticker}). It trades as a perpetual future around the clock.
Decision time: {entry} UTC. Headlines naming the company in the 48 hours before that, newest first (time UTC, outlet, headline):
{lines}

Questions:
1. Do these headlines report a NEW negative development for this company itself (for example a scandal around its leaders, a product that critics or users pan, a lawsuit, probe or fine, a lost customer or deal, an outage or breach, weak results or guidance)? Headlines that only report the share price moving, or news about the whole market or sector, do not count.
2. From the decision time, over the next 5 days (120 hours), what return do you expect for this company's perpetual MINUS the Nasdaq-100 (QQQ) return, in percent? Consider how much the price has likely already moved on this news by the decision time.

Answer with one JSON object and nothing else:
{{"new_negative": true or false, "kind": "leadership|product|legal|business|results|safety|other|none", "abnormal_5d_pct": <number>, "p_down_3pct": <probability 0-1 that it trails QQQ by 3% or more>, "why": "<at most 25 words>"}}"""


def prompt(s):
    lines = "\n".join(f"{t} | {d} | {h}" for t, d, h in s["headlines"])
    return PROMPT.format(name=s["name"], ticker=s["ticker"], entry=s["entry"], lines=lines)


def parse(text):
    m = re.search(r"\{.*\}", text or "", re.S)
    if not m: return None
    try:
        j = json.loads(m.group(0))
        return {"new_negative": bool(j["new_negative"]), "kind": str(j.get("kind", "")),
                "abnormal_5d_pct": float(j["abnormal_5d_pct"]), "p_down_3pct": float(j["p_down_3pct"]),
                "why": str(j.get("why", ""))[:300]}
    except (ValueError, KeyError, TypeError):
        return None


def main():
    stories = [json.loads(l) for l in open(HERE / "stories.jsonl")]
    out = HERE / "scores.jsonl"
    done = {json.loads(l)["id"] for l in open(out)} if out.exists() else set()
    todo = [s for s in stories if s["to_score"] and s["id"] not in done]
    print(f"{len(todo)} stories to score, {len(done)} done", flush=True)
    lock, costs, stop = threading.Lock(), [], threading.Event()
    t0 = time.time()

    def one(s):
        if stop.is_set() or time.time() - t0 > DEADLINE_S:
            return
        res, spent = None, 0.0
        for attempt in range(2):
            r = c.llm(prompt(s), eid=EID, model="claude-opus-5-5", effort="medium", tools="", budget_usd=0.5, timeout_s=600)
            spent += r["cost_usd"] or 0
            res = parse(r["text"]) if r["ok"] else None
            if res: break
        with lock:
            costs.append(spent)
            row = {"id": s["id"], "cost_usd": round(spent, 4), **(res or {"unscored": True})}
            with open(out, "a") as f: f.write(json.dumps(row) + "\n")
            n, tot = len(costs), sum(costs)
            if n == GUARD_N and tot / n > GUARD_USD:
                print(f"COST GUARD: first {n} calls averaged ${tot / n:.3f} > ${GUARD_USD}; stopping", flush=True); stop.set()
            if tot > TOTAL_USD:
                print(f"BUDGET STOP: ${tot:.2f} spent", flush=True); stop.set()
            if n % 20 == 0:
                print(f"{n} scored, ${tot:.2f}, {time.time() - t0:.0f}s", flush=True)

    with cf.ThreadPoolExecutor(WORKERS) as ex:
        list(ex.map(one, todo))
    print(f"done: {len(costs)} calls this run, ${sum(costs):.2f}", flush=True)


if __name__ == "__main__":
    main()
