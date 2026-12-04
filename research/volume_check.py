"""Post-hoc diagnostic for Check A (not pre-registered): does the favourite miss depend on final volume?

The market filter used final lifetime volume, which includes the trading after an upset (PROTOCOL-2026-11-18.md,
"Biases"). If that look-ahead drives the miss, the miss grows with final volume: upsets move markets into the higher
buckets. Development data only; the hold-out is never read. Writes results/favourites-volume-check.md.

    python3 research/volume_check.py
"""
import math
import time

import favourites as fv
import pm

EDGES = [1e4, 3e4, 1e5, 1e6, math.inf]
NAMES = ["$10k-30k", "$30k-100k", "$100k-1M", "$1M+"]


def row(label: str, sub: list[dict]) -> str:
    if len(sub) < 30:
        return f"| {label} | {len(sub)} | | | |"
    g, d = fv.stat(sub, "gap"), fv.stat(sub, "dog")
    return (f"| {label} | {g['n']} / {g['events']} | {g['mean'] * 100:+.2f} pts (t {g['t']:+.2f}) | "
            f"{d['mean']:+.1%} (t {d['t']:+.2f}) |")


def main() -> None:
    cfg = pm.load_config()
    f = cfg.favourites
    c = fv.db(readonly=True)
    bs = fv.bets(c, f, pm.ts(f.dev_from), pm.ts(f.holdout_from), ["all"])
    vol = dict(c.execute("SELECT id, volume FROM markets").fetchall())
    for b in bs:
        b["bucket"] = next(n for n, lo, hi in zip(NAMES, EDGES, EDGES[1:]) if lo <= vol[b["id"]] < hi)
        b["gap"] = b["pay"] - b["fav"]
        b["dog"] = fv.ret(1 - b["pay"], 1 - b["fav"] + f.cost_primary, b["fee"])
    head = "| final volume | bets / events | favourite wins minus price | underdog per dollar @1c |\n|---|---|---|---|"
    out = [f"# Check A, post-hoc: favourite miss by final lifetime volume (development only)",
           f"Written {pm.iso(time.time())} by `research/volume_check.py`. Not pre-registered; it changes no verdict.",
           "Final volume counts trading after the result is known, so these buckets are themselves look-ahead: "
           "a gradient is what the filter bias predicts, not proof of a real effect."]
    for h in f.horizons_days:
        out += ["", f"## All categories, {h} d", head]
        out += [row(n, [b for b in bs if b["h"] == h and b["bucket"] == n]) for n in NAMES]
    for cat in [*f.categories, "other"]:
        out += ["", f"## {cat}, {f.primary_horizon_days} d", head]
        out += [row(n, [b for b in bs if b["h"] == f.primary_horizon_days and b["cat"] == cat
                        and b["bucket"] == n]) for n in NAMES]
    path = pm.RESULTS / "favourites-volume-check.md"
    path.write_text("\n".join(out) + "\n")
    print(path.read_text())


if __name__ == "__main__":
    main()
