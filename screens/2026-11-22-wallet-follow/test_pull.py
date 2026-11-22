"""Screen L1, stage 3: the followed and control wallets' taker buys from 2026-10-01 to 2026-11-07 (PROTOCOL.md, "Test").
Refuses to run unless wallets.json is committed and unchanged, so the selection provably came first.
Usage: test_pull.py CACHE_DB [WORKERS]"""
import sys, json, subprocess, pathlib, concurrent.futures as cf
sys.path.insert(0, str(pathlib.Path(__file__).resolve().parent))   # python -I drops the script's folder
import pm  # noqa: E402

HERE = pathlib.Path(__file__).resolve().parent
cache = pm.Cache(sys.argv[1])
W = int(sys.argv[2]) if len(sys.argv) > 2 else 8


def committed() -> bool:
    f = str(HERE / "wallets.json")
    logged = subprocess.run(["git", "log", "--oneline", "--", f], capture_output=True, text=True, cwd=HERE).stdout.strip()
    dirty = subprocess.run(["git", "status", "--porcelain", "--", f], capture_output=True, text=True, cwd=HERE).stdout.strip()
    return bool(logged) and not dirty


def pull(w: str) -> int:
    k = f"sig:{w}"
    v = cache.get(k)
    if v is None:
        rows, complete = pm.walk_trades(50, user=w, taker_only="true", side="BUY", start=pm.T_START, end=pm.T_END)
        v = {"complete": complete, "rows": rows}
        cache.put(k, v)
    return len(v["rows"])


def main():
    if not committed():
        raise SystemExit("refused: commit wallets.json first (the selection must precede any test-window data)")
    sel = json.loads((HERE / "wallets.json").read_text())
    ws = [x["wallet"] for x in sel["followed"] + sel["control"]]
    with cf.ThreadPoolExecutor(W) as ex:
        n = list(ex.map(pull, ws))
    print(f"{len(ws)} wallets, {sum(n)} taker buys in the test window")


if __name__ == "__main__":
    main()
