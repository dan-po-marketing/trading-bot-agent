"""Exploration only (not the experiment): run exp.step twice on live listings and books with a stand-in forecast, so
the choice, second book read, fill, marking and metrics code paths run without the model (the role's sandbox has no
model login). The stand-in puts p_yes 25 points away from each market's S1 midpoint, and the wait is 5 s, not 300.
State goes to a temporary folder that is deleted at the end; nothing here is a result.
Run: .venv/bin/python -I lab/tick.py --run E4 dryrun.py
"""
import importlib.util
import json
import tempfile
from pathlib import Path
from types import SimpleNamespace

from lab import common as c

D = Path(__file__).resolve().parent
spec = importlib.util.spec_from_file_location("e4exp", D / "exp.py")
E = importlib.util.module_from_spec(spec)
spec.loader.exec_module(E)


def fake(ctx, ev, mk):
    p = {x["id"]: (min(0.99, x["s1"]["mid"] + 0.25) if x["s1"]["mid"] < 0.6 else max(0.01, x["s1"]["mid"] - 0.25))
         for x in mk}
    return {"ok": True, "p_yes": p, "cost_usd": 0.0, "error": ""}


def main() -> None:
    E.ask_model = fake
    E.ensure_cli = lambda: True
    params = json.loads((D / "params.json").read_text())
    params.update({"fill_wait_s": 5, "test_forecasts": 3, "forecasts_per_tick": 3})
    with tempfile.TemporaryDirectory() as tmp:
        for i in range(2):
            ctx = SimpleNamespace(id="E4", dir=D, state=Path(tmp), now=c.now(), registered_at=None, params=params,
                                  test=True, c=c)
            print("step", i + 1, json.dumps(E.step(ctx)))
        m = E.metrics(ctx)
        print("metrics", json.dumps({k: m[k] for k in ("headline", "positions", "open_usd", "staked_usd", "net_pct",
                                                        "net_stress_pct", "forecast_status", "flags")}))
        for f in ("positions.jsonl", "forecasts.jsonl", "marks.json"):
            p = Path(tmp) / f
            print(f, p.read_text()[:1500] if p.exists() else "missing")


if __name__ == "__main__":
    main()
