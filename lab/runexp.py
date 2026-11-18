"""Run one experiment's step and metrics in its own process (tick.py calls this with secrets removed from the env).

    python -I lab/runexp.py E1 both            # step, then metrics, on the real state (what tick runs)
    python -I lab/runexp.py E1 both --test     # same on experiments/E1-*/state-test/ (gitignored): for building

Prints one JSON line last: {"ok": true, "step": {...}, "metrics": {...}} or {"ok": false, "error": "..."}.
An experiment's exp.py defines step(ctx) -> dict (idempotent catch-up from point-in-time data) and
metrics(ctx) -> dict (see lab/director.md, "Experiment contract").
"""
from __future__ import annotations

import importlib.util
import json
import sys
import traceback
from dataclasses import dataclass
from datetime import datetime
from pathlib import Path

sys.path.insert(0, str(Path(__file__).resolve().parent.parent))   # -I drops the script dir; we need `lab`
from lab import common as c  # noqa: E402


@dataclass
class Ctx:
    id: str
    dir: Path
    state: Path
    now: datetime
    registered_at: datetime | None
    params: dict
    test: bool
    c: object = c


def find(eid: str) -> Path:
    hits = sorted((c.ROOT / "experiments").glob(f"{eid}-*"))
    if len(hits) != 1:
        raise SystemExit(f"expected one folder experiments/{eid}-*, found {[h.name for h in hits]}")
    return hits[0]


def main() -> None:
    eid, what, test = sys.argv[1], sys.argv[2], "--test" in sys.argv
    d = find(eid)
    reg = next((e for e in c.read_json(c.LAB / "registry.json", {"experiments": []}).get("experiments", [])
                if e["id"] == eid), {})
    ctx = Ctx(id=eid, dir=d, state=d / ("state-test" if test else "state"), now=c.now(),
              registered_at=c.parse(reg["registered_at"]) if reg.get("registered_at") and not test else None,
              params=c.read_json(d / "params.json"), test=test)
    ctx.state.mkdir(parents=True, exist_ok=True)
    spec = importlib.util.spec_from_file_location(f"exp_{eid}", d / "exp.py")
    mod = importlib.util.module_from_spec(spec)
    out: dict = {"ok": True}
    try:
        spec.loader.exec_module(mod)
        if what in ("step", "both"):
            out["step"] = mod.step(ctx) or {}
        if what in ("metrics", "both"):
            out["metrics"] = mod.metrics(ctx) or {}
    except BaseException as e:  # report every failure, including SystemExit from the experiment
        out = {"ok": False, "error": f"{e!r}"[:500], "trace": traceback.format_exc()[-1500:]}
    print(json.dumps(out, default=str))


if __name__ == "__main__":
    main()
