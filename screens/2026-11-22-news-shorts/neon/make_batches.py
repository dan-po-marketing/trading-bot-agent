"""Neon vs Claude, step 1: the fixed headline subset and its batches (../PROTOCOL-neon.md, "Headlines").
Reads only v3/news.jsonl (headlines, no prices). Writes subset.json with 10 batches; each company appears at most once
per batch, so a later headline about a company cannot reveal what an earlier one did."""
import json, random, pathlib

HERE = pathlib.Path(__file__).resolve().parent
SEED, CAP, NB = 20261125, 10, 10


def main():
    news = [json.loads(l) for l in open(HERE.parent / "v3" / "news.jsonl")]
    by = {}
    for x in news:
        by.setdefault(x["ticker"], []).append(x)
    rnd = random.Random(SEED)
    batches = [[] for _ in range(NB)]
    for t in sorted(by):
        xs = sorted(by[t], key=lambda x: x["id"])
        pick = rnd.sample(xs, min(CAP, len(xs)))
        for i, x in enumerate(pick):
            batches[i].append({k: x[k] for k in ("id", "ticker", "name", "pub", "domain", "title")})
    for b in batches:
        rnd.shuffle(b)
    out = {"seed": SEED, "cap_per_company": CAP, "n": sum(map(len, batches)), "batches": batches}
    (HERE / "subset.json").write_text(json.dumps(out, indent=1, ensure_ascii=False) + "\n")
    print(out["n"], [len(b) for b in batches])


if __name__ == "__main__":
    main()
