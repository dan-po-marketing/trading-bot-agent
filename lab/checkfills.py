"""Check an experiment's paper fills against the order-book record (the observer's fill check, lab/observer.md).

    python -I lab/checkfills.py E6           # every k-th position, k = number of positions // 10 (at least 1)
    python -I lab/checkfills.py E6 --all     # every position

Read-only. For an experiment whose params.json names a book set ("set") and whose positions carry the decision and
fill snapshots (ts_d, ts_f), it rebuilds both snapshots from lab/bookdata/ and re-applies the experiment's own frozen
book functions (side_asks, walk, stake_and_ask from its exp.py):
  - the fill snapshot is later than the decision snapshot;
  - the decision snapshot's stake and ask equal the recorded stake and ask_d;
  - the stake can be bought at the fill snapshot (enough size), at the recorded price.
Prints one line per checked position and a JSON summary last: {"checked": n, "ok": m, "problems": [...]}.
Exit code 0 when every checked position passes, 1 otherwise, 2 when the check does not apply to the experiment.
"""
from __future__ import annotations

import importlib.util
import json
import sys
from pathlib import Path

sys.path.insert(0, str(Path(__file__).resolve().parent.parent))   # -I drops the script dir; we need `lab`
from lab import books  # noqa: E402
from lab import common as c  # noqa: E402

TOL = 1e-6


def snapshot(set_id: str, ts: int) -> dict:
    for s in books.raw(set_id, ts, ts):
        if s["ts"] == ts:
            return {int(r[0]): {"bids": r[2], "asks": r[3]} for r in s["rows"]}
    return {}


def main(argv: list[str]) -> int:
    if not argv:
        raise SystemExit(__doc__)
    eid, every = argv[0], "--all" in argv[1:]
    hits = sorted((c.ROOT / "experiments").glob(f"{eid}-*"))
    if len(hits) != 1:
        raise SystemExit(f"expected one folder experiments/{eid}-*, found {[h.name for h in hits]}")
    d = hits[0]
    params = json.loads((d / "params.json").read_text()) if (d / "params.json").exists() else {}
    set_id = params.get("set")
    if not set_id:
        print(json.dumps({"applies": False, "why": f"{d.name}/params.json names no book set: not a book-record experiment"}))
        return 2
    spec = importlib.util.spec_from_file_location(f"exp_{eid}", d / "exp.py")
    exp = importlib.util.module_from_spec(spec)
    spec.loader.exec_module(exp)
    if hasattr(exp, "init"):
        exp.init(params)
    if not all(hasattr(exp, f) for f in ("side_asks", "walk", "stake_and_ask")):
        print(json.dumps({"applies": False, "why": "exp.py has no side_asks/walk/stake_and_ask: write a check for this format"}))
        return 2
    pos = [json.loads(x) for x in (d / "state" / "positions.jsonl").read_text().splitlines() if x.strip()] \
        if (d / "state" / "positions.jsonl").exists() else []
    need = ("market", "side", "stake", "price", "ts_d", "ts_f")
    if pos and not all(k in pos[0] for k in need):
        print(json.dumps({"applies": False, "why": f"positions lack {[k for k in need if k not in pos[0]]}"}))
        return 2
    k = 1 if every else max(1, len(pos) // 10)
    chosen = pos[::k]
    problems = []
    for p in chosen:
        side = 0 if str(p["side"]).lower() == "up" else 1
        mid, why = int(p["market"]), []
        if p.get("ts_f") is None or p["ts_f"] <= p["ts_d"]:
            why.append(f"fill snapshot {p.get('ts_f')} not after decision snapshot {p['ts_d']}")
        row_d = snapshot(set_id, p["ts_d"]).get(mid)
        if row_d is None:
            why.append("market absent from the decision snapshot")
        else:
            sa = exp.stake_and_ask(exp.side_asks(row_d, side))
            if sa is None:
                why.append("no stake and ask at the decision snapshot")
            else:
                if abs(sa[0] - p["stake"]) > TOL:
                    why.append(f"stake {p['stake']} != book {sa[0]:.6f}")
                if "ask_d" in p and abs(sa[1] - p["ask_d"]) > TOL:
                    why.append(f"ask_d {p['ask_d']} != book {sa[1]:.6f}")
        row_f = snapshot(set_id, p["ts_f"]).get(mid) if p.get("ts_f") else None
        if row_f is None:
            why.append("market absent from the fill snapshot")
        else:
            a = exp.walk(exp.side_asks(row_f, side), p["stake"])
            if a is None:
                why.append("fill snapshot too thin for the stake")
            elif abs(a - p["price"]) > TOL:
                why.append(f"price {p['price']} != walked {a:.6f}")
        print(f"{p.get('key', mid)}: {'ok' if not why else '; '.join(why)}")
        if why:
            problems.append({"key": p.get("key", mid), "why": why})
    print(json.dumps({"applies": True, "experiment": d.name, "positions": len(pos), "every": k,
                      "checked": len(chosen), "ok": len(chosen) - len(problems), "problems": problems}))
    return 0 if not problems else 1


if __name__ == "__main__":
    sys.exit(main(sys.argv[1:]))
