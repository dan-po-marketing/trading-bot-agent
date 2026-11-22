"""Director check of E2's early-stop code before registration (2026-11-19). Synthetic books only, no market data:
a stage that started 8 days ago, 400 resolved $10 positions at a 0.95 fill in 300 clusters, with three win rates.
Expected: a strong edge raises early_pass, a losing book raises futile, a zero edge raises neither; and a second
checkpoint call on the same day adds no row. Writes only under cache/. Development only."""
from __future__ import annotations

import importlib.util
import random
import shutil
from datetime import timedelta

from lab import common as c
from lab.runexp import Ctx

E2 = next((c.ROOT / "experiments").glob("E2-*"))


def run(name: str, q: float) -> None:
    d = E2 / "cache" / f"e2-early-stop-{name}"
    shutil.rmtree(d, ignore_errors=True)
    d.mkdir(parents=True)
    spec = importlib.util.spec_from_file_location("e2", E2 / "exp.py")
    mod = importlib.util.module_from_spec(spec)
    spec.loader.exec_module(mod)
    p = c.read_json(E2 / "params.json")
    now = c.now()
    start = now - timedelta(days=8)
    c.write_json(d / "stage.json", {"start": c.iso(start)})
    rnd = random.Random(7)
    pos, done = [], []
    for i in range(400):
        at = start + timedelta(hours=rnd.uniform(0, 8 * 24 - 30))
        fill, shares = 0.95, 10 / 0.95
        fee = shares * 0.05 * fill * (1 - fill)
        k = str(i)
        pos.append({"key": k, "at": c.iso(at), "event": str(i % 300), "condition": "x", "token": "t", "end": c.iso(at),
                    "fee_type": "sports_fees_v3", "ask": 0.95, "bid": 0.94, "fill": fill, "shares": shares,
                    "cost": 10.0, "fee": fee, "fee_stress": shares * 0.07 * fill * (1 - fill),
                    "extra_stress": shares * 0.01})
        won = 1.0 if rnd.random() < q else 0.0
        done.append({"key": k, "at": c.iso(at + timedelta(hours=24)), "payout_per_share": won, "payout": won * shares})
    c.append_jsonl(d / "positions.jsonl", pos)
    c.append_jsonl(d / "settled.jsonl", done)
    ctx = Ctx(id="E2", dir=E2, state=d, now=now, registered_at=None, params=p, test=True)
    s, e = mod.stage_window(ctx)
    P, D = mod.first_by_key(pos), mod.first_by_key(done)
    a = mod.checkpoint(ctx, s, e, P, D, {})
    b = mod.checkpoint(ctx, s, e, P, D, {})          # same day again: must add nothing
    rows = c.read_jsonl(d / "checkpoints.jsonl")
    m = mod.metrics(ctx)
    cp = m["checkpoint"]
    print(f"{name:8s} q={q}: first={a} second={b} rows={len(rows)} (days {[r['day'] for r in rows]}) flags={m['flags']}")
    print(f"          net {cp['net_pct']:+.3f} (bar now {cp['money_bar_now']:.4f}), t {cp['t']:.2f} (early bar "
          f"{cp['t_bar_early']:.2f}), mean/$ {cp['mean_per_usd']:+.4f} se {cp['se_per_usd']:.4f}, "
          f"optimistic {cp['optimistic_per_usd']:+.4f}, pace ${cp['staked_per_day']:.0f}/day, "
          f"projected end net {cp['projected_end_net_pct']:+.3f}; headline: {m['headline']}")


if __name__ == "__main__":
    for name, q in (("strong", 0.995), ("losing", 0.90), ("zero", 0.952)):
        run(name, q)
