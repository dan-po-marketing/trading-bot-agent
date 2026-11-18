"""Director check of E2's settlement before registration (2026-11-18): call exp.resolve() on markets that resolved in
the last days, once with the winning token and once with the losing one (from gamma's clobTokenIds and final
outcomePrices). Expect 1.0 and 0.0. Also checks one still-open market returns (None, bid). Development only."""
from __future__ import annotations

import importlib.util
import json
from datetime import timedelta

from lab import common as c

E2 = next((c.ROOT / "experiments").glob("E2-*"))
GAMMA = "https://gamma-api.polymarket.com"


def main() -> None:
    spec = importlib.util.spec_from_file_location("e2", E2 / "exp.py")
    mod = importlib.util.module_from_spec(spec)
    spec.loader.exec_module(mod)
    p = c.read_json(E2 / "params.json")
    now = c.now()
    rows = c.get(f"{GAMMA}/markets", closed="true", limit=6, volume_num_min=5000,
                 end_date_min=c.iso(now - timedelta(days=4)), end_date_max=c.iso(now - timedelta(days=1)))
    ok = bad = 0
    for m in rows:
        toks, px = json.loads(m["clobTokenIds"]), [float(v) for v in json.loads(m["outcomePrices"])]
        if sorted(px) != [0.0, 1.0]:
            continue
        win, lose = toks[px.index(1.0)], toks[px.index(0.0)]
        for tok, want in ((win, 1.0), (lose, 0.0)):
            got, bid = mod.resolve(c, {"key": str(m["id"]), "condition": m["conditionId"], "token": tok}, p, now)
            ok += got == want
            bad += got != want
            print(f"{m['slug'][:50]:50s} want {want} got {got} bid {bid}")
    live = c.get(f"{GAMMA}/markets", closed="false", limit=1, volume_num_min=50000,
                 end_date_min=c.iso(now + timedelta(days=2)))
    if live:
        m = live[0]
        got = mod.resolve(c, {"key": str(m["id"]), "condition": m["conditionId"],
                              "token": json.loads(m["clobTokenIds"])[0]}, p, now)
        print(f"open market {m['slug'][:40]}: {got} (expect payout None and a bid)")
    print(f"resolve checks: {ok} right, {bad} wrong")


if __name__ == "__main__":
    main()
