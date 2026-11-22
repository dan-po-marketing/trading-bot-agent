"""Director check of E2 before registration (2026-11-18): run step + metrics twice in a row on an EMPTY scratch state
(test mode), then audit every bought position against protocol.md's rules. Writes only under cache/. Development only."""
from __future__ import annotations

import importlib.util
import shutil
from collections import Counter

from lab import common as c
from lab.runexp import Ctx

E2 = next((c.ROOT / "experiments").glob("E2-*"))
SCRATCH = E2 / "cache" / "e2-double-run"


def main() -> None:
    shutil.rmtree(SCRATCH, ignore_errors=True)
    SCRATCH.mkdir(parents=True)
    spec = importlib.util.spec_from_file_location("e2", E2 / "exp.py")
    mod = importlib.util.module_from_spec(spec)
    spec.loader.exec_module(mod)
    p = c.read_json(E2 / "params.json")
    for i in (1, 2):
        ctx = Ctx(id="E2", dir=E2, state=SCRATCH, now=c.now(), registered_at=None, params=p, test=True)
        st = mod.step(ctx)
        m = mod.metrics(ctx)
        rows = c.read_jsonl(SCRATCH / "positions.jsonl")
        print(f"run {i}: step={st}")
        print(f"        rows={len(rows)} unique={len({r['key'] for r in rows})} flags={m['flags']} head={m['headline']}")
    print("ticks:", c.read_jsonl(SCRATCH / "ticks.jsonl"))
    rows = c.read_jsonl(SCRATCH / "positions.jsonl")
    bad = []
    for r in rows:
        if not (p["band_lo"] - 1e-9 <= r["ask"] <= p["band_hi"] + 1e-9):
            bad.append(("band", r["key"]))
        if r["ask"] - r["bid"] > p["max_spread"] + 1e-9:
            bad.append(("spread", r["key"]))
        if not (0 < r["hours_to_end"] <= p["max_hours_to_end"]):
            bad.append(("hours", r["key"]))
        if r["volume"] < p["min_volume_usd"]:
            bad.append(("volume", r["key"]))
        if r["fill"] > r["ask"] + p["max_ask_walk"] + 1e-9 or abs(r["cost"] - p["stake_usd"]) > 1e-3:
            bad.append(("fill", r["key"]))
        if r["fee"] < 0 or r["fee"] > r["shares"] * 0.25 * r["fill"] * (1 - r["fill"]):
            bad.append(("fee", r["key"]))
    per_event = Counter(r["event"] for r in rows)
    bad += [("event_cap", e) for e, n in per_event.items() if n * p["stake_usd"] > p["max_event_usd"] + 1e-9]
    spent = sum(r["cost"] + r["fee"] for r in rows)
    print(f"positions {len(rows)}, events {len(per_event)}, spent ${spent:.2f} (bank ${p['bank']}), rule violations: {bad}")
    print("fee types:", Counter(str(r.get("fee_type")) for r in rows).most_common())
    print("fill band:", Counter(round(r["fill"], 2) for r in rows).most_common())
    print("hours to end:", Counter(int(r["hours_to_end"] // 12) * 12 for r in rows))
    print("mean spread at entry: %.4f, mean fee per $: %.4f" % (
        sum(r["ask"] - r["bid"] for r in rows) / max(1, len(rows)), sum(r["fee"] for r in rows) / max(1e-9, spent)))


if __name__ == "__main__":
    main()
