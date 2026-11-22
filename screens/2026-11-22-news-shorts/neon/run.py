"""Neon vs Claude, step 2: Gemini 4 Neon's blind predictions through the Cursor CLI (../PROTOCOL-neon.md).
Each call runs in an empty folder, so Neon sees no repo file, key or price. Batches run one at a time; after each
batch its raw answer and parsed predictions are committed and pushed before the next starts. No automatic retry:
any failure, or a Cursor message about limits or quota, stops the run.
Usage: run.py probe | run.py batches EMPTY_DIR"""
import sys, json, re, subprocess, pathlib, tempfile, time

HERE = pathlib.Path(__file__).resolve().parent
MODEL = "gemini-4-neon-medium"
TIMEOUT_S = 75 * 60
STOP_WORDS = re.compile(r"usage limit|rate limit|quota|out of (requests|credits)|upgrade your plan|too many requests", re.I)

PROMPT = """You are judging news headlines for a stock-market study. You have no tools. Use only each headline and what you knew before it was published. Do not guess what happened after.

Judge every headline separately, as if it were the only one you saw. Each company trades as a perpetual future around the clock (for a private company, a pre-IPO contract). A headline may not really be about its company (a name can mean something else); if so, say it will not move it.

For each headline, predict from the moment of publication:
1. Will this news move the company's price relative to the Nasdaq-100 (QQQ) by 2% or more within 24 hours? Which way, and about how much?
2. Will this news by itself move the whole US stock market (QQQ) by 1% or more within 24 hours?

Answer with exactly one JSON object per line, one line per headline, in any order, and nothing else:
{{"id": "<id>", "company_move": true or false, "direction": "down|up|none", "abnormal_24h_pct": <expected company return minus QQQ return over 24 hours, in percent>, "market_move": true or false, "why": "<at most 20 words>"}}

Headlines ({n}):
{lines}"""

PROBE = """Answer from your own knowledge only. You have no tools. If you do not know something, write "unknown". Do not guess.

1. What is the latest month for which you have reliable knowledge of world events?
2. Bitcoin's daily close in US dollars (UTC) on each date, as a number or "unknown": 2026-03-20, 2026-05-20, 2026-07-20, 2026-08-20, 2026-09-20, 2026-10-20.
3. For each headline below, do you know how the company's stock moved over the 24 hours after it was published? Answer "unknown", or the direction and the approximate percent.
{lines}
4. Name up to three notable world events from August to October 2026 that you know of, each with its date, or "unknown".

Answer as a numbered list."""


def cursor(prompt: str, empty: pathlib.Path) -> tuple[int, str]:
    assert empty.is_dir() and not any(empty.iterdir()), f"{empty} must be an empty folder"
    p = subprocess.run(["cursor-agent", "-p", "--mode", "ask", "--model", MODEL, "--trust", "--workspace", str(empty), prompt],
                       capture_output=True, text=True, timeout=TIMEOUT_S, cwd=empty)
    return p.returncode, (p.stdout or "") + ("\n[stderr]\n" + p.stderr if p.stderr else "")


def parse(text: str) -> dict:
    out = {}
    for m in re.finditer(r"\{[^{}]*\"id\"[^{}]*\}", text):
        try:
            j = json.loads(m.group(0))
            d = str(j["direction"]).lower()
            if d not in ("down", "up", "none"):
                continue
            out[str(j["id"])] = {"company_move": bool(j["company_move"]), "direction": d,
                                 "abnormal_24h_pct": float(j["abnormal_24h_pct"]), "market_move": bool(j["market_move"]),
                                 "why": str(j.get("why", ""))[:300]}
        except (ValueError, KeyError, TypeError):
            continue
    return out


def git(*args):
    return subprocess.run(["git", *args], cwd=HERE, capture_output=True, text=True)


def commit(msg: str, *paths):
    git("add", *map(str, paths))
    if git("diff", "--cached", "--quiet").returncode:
        git("commit", "-q", "-m", msg + "\n\nCo-Authored-By: Claude Opus 5.5 <noreply@anthropic.com>")
        git("pull", "-q", "--rebase")
        git("push", "-q")


def main():
    if sys.argv[1] == "probe":
        probe_items = json.loads((HERE / "probe_headlines.json").read_text())
        lines = "\n".join(f"   - {x['name']} ({x['ticker']}), {x['pub']} UTC, {x['domain']}: \"{x['title']}\"" for x in probe_items)
        with tempfile.TemporaryDirectory() as d:
            code, text = cursor(PROBE.format(lines=lines), pathlib.Path(d))
        (HERE / "probe_answer.txt").write_text(f"exit {code}\n{text}")
        print(text)
        return
    empty = pathlib.Path(sys.argv[2])
    sub = json.loads((HERE / "subset.json").read_text())
    raw = HERE / "raw"
    raw.mkdir(exist_ok=True)
    pred = HERE / "predictions.jsonl"
    for k, batch in enumerate(sub["batches"]):
        rf = raw / f"batch_{k:02d}.txt"
        if rf.exists():
            continue
        lines = "\n".join(f"- id {x['id']} | {x['name']} (ticker {x['ticker']}) | published {x['pub']} UTC by {x['domain']} | \"{x['title']}\""
                          for x in batch)
        t0 = time.time()
        code, text = cursor(PROMPT.format(n=len(batch), lines=lines), empty)
        rf.write_text(f"exit {code}, {time.time() - t0:.0f}s\n{text}")
        got = parse(text)
        ids = {x["id"] for x in batch}
        with open(pred, "a") as f:
            for x in batch:
                f.write(json.dumps({"id": x["id"], "batch": k, **(got.get(x["id"]) or {"unscored": True})}) + "\n")
        print(f"batch {k}: exit {code}, {len(got.keys() & ids)}/{len(batch)} parsed, {time.time() - t0:.0f}s", flush=True)
        commit(f"Neon vs Claude: batch {k} predictions (before any price check)", rf, pred)
        # A limit or quota message replaces the answer, so a short parse is the stop signal; a headline that merely
        # mentions "rate limits" must not stop the run.
        if code != 0 or len(got.keys() & ids) < 0.9 * len(batch):
            hint = STOP_WORDS.search(text)
            print(f"STOP after batch {k}: exit {code}{', Cursor said: ' + hint.group(0) if hint else ''}; see {rf.name}", flush=True)
            return
    print("all batches done", flush=True)


if __name__ == "__main__":
    main()
