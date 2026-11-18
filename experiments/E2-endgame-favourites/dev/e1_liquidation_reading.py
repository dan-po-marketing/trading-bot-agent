"""Director audit of E1 (2026-11-18): how much does the liquidation price of the spot leg matter?
Reading A (code): spot leg closed at the spot's own daily high, swap leg at the swap's daily high.
Reading B (literal "the pair is closed at that high"): both legs closed at the swap's daily high.
Replays E1's own rules over its development window both ways. Development only; never counts."""
from __future__ import annotations

import importlib.util
import json
import types

from lab import common as c

E1 = c.ROOT / "experiments" / "E1-funding-carry"
DAY = 86_400_000


def module(src: str, name: str):
    mod = types.ModuleType(name)
    exec(compile(src, name, "exec"), mod.__dict__)
    return mod


def main() -> None:
    src = (E1 / "exp.py").read_text()
    old = 'pnl = pos["q"] * (sh - pos["spot_ref"]) - pos["q"] * (wh - pos["swap_ref"])'
    assert src.count(old) == 1
    a = module(src, "e1_a")
    b = module(src.replace(old, 'pnl = pos["q"] * (wh - pos["spot_ref"]) - pos["q"] * (wh - pos["swap_ref"])'), "e1_b")
    p = c.read_json(E1 / "params.json")
    coins = json.loads((E1 / "universe.json").read_text())["coins"]
    s0 = int(c.day_start(c.now()).timestamp() * 1000) - DAY        # replay through yesterday (complete)
    d0 = s0 - p["dev_days"] * DAY
    data = a.load(c, coins, d0)
    for name, mod in (("A code", a), ("B literal", b)):
        _, rows = mod.simulate(data, p, list(range(d0, s0, DAY)))
        s = mod.summarize(rows, p)
        for book in ("carry", "all"):
            x = s[book]
            print(f"{name:10s} {book:5s} net {x['net_pct']:+.2%} price_pnl ${x['price_pnl']:+.2f} funding ${x['funding']:.2f} "
                  f"fees ${x['fees_p']:.2f} liquidations {x['liquidations']}")
    print("liquidation days (both legs' highs vs the references):")
    _, rows = a.simulate(data, p, list(range(d0, s0, DAY)))
    for r in rows:
        for coin in r["liquidated"]:
            sp, sw = data[coin]["spot"][r["day"]], data[coin]["swap"][r["day"]]
            print(f"  {r['date'] if 'date' in r else c.iso(r['day'] / 1000)[:10]} {r['book']:5s} {coin:6s} spot o/h {sp[0]:.6g}/{sp[1]:.6g} "
                  f"swap o/h {sw[0]:.6g}/{sw[1]:.6g} spot_high/swap_high {sp[1] / sw[1]:.3f} pair P&L(A) ${r['by_coin'][coin]:+.2f}")


if __name__ == "__main__":
    main()
