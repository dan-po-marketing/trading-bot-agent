"""Director audit of E1 (2026-11-18): run E1's step + metrics twice in a row on a scratch copy of its state (test mode,
forward start simulated 3 days ago) and check that the second run adds nothing. Writes only under E2's cache/."""
from __future__ import annotations

import importlib.util
import shutil

from lab import common as c
from lab.runexp import Ctx

E1 = c.ROOT / "experiments" / "E1-funding-carry"
SCRATCH = c.ROOT / "experiments" / "E2-endgame-favourites" / "cache" / "e1-idempotency"


def main() -> None:
    shutil.rmtree(SCRATCH, ignore_errors=True)
    shutil.copytree(E1 / "state", SCRATCH)
    spec = importlib.util.spec_from_file_location("e1", E1 / "exp.py")
    mod = importlib.util.module_from_spec(spec)
    spec.loader.exec_module(mod)
    for i in (1, 2):
        ctx = Ctx(id="E1", dir=E1, state=SCRATCH, now=c.now(), registered_at=None,
                  params=c.read_json(E1 / "params.json"), test=True)
        st = mod.step(ctx)
        m = mod.metrics(ctx)
        rows = c.read_jsonl(SCRATCH / "days.jsonl")
        keys = {(r["day"], r["book"]) for r in rows}
        print(f"run {i}: step={st} rows={len(rows)} unique={len(keys)} flags={m['flags']} headline={m['headline']}")
    for r in rows:
        print(r["date"], r["book"], "entered", r["entered"], "exited", r["exited"], "liq", r["liquidated"],
              "held", r["held"], f"ret {r['ret_p']:+.5f}")
    dev = c.read_json(SCRATCH / "dev.json")
    print("dev:", dev.get("from"), dev.get("to"), dev.get("days"), "complete" if dev.get("complete") else "INCOMPLETE")


if __name__ == "__main__":
    main()
