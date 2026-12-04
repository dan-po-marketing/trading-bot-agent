"""Exploration only (not the experiment): run exp.step twice on live listings and books with a stand-in forecast, so
the choice, second book read, fill, marking and metrics code paths run without the model (the role's sandbox has no
model login). The stand-in puts a side 20 points above its S1 ask, and the wait is 5 s, not 300. State goes to a
temporary folder that is deleted at the end; nothing here is a result. E4's dryrun.py with a different stand-in.
Run: .venv/bin/python -I lab/tick.py --run E5 dryrun.py
"""
import importlib.util
import json
import tempfile
from pathlib import Path
from types import SimpleNamespace

from lab import common as c

D = Path(__file__).resolve().parent
spec = importlib.util.spec_from_file_location("e5exp", D / "exp.py")
E = importlib.util.module_from_spec(spec)
spec.loader.exec_module(E)


def fake(ctx, ev, mk):
    """A stand-in 20 points above the S1 ask of a side inside the 0.35-0.92 band (E4's stand-in used the midpoint,
    which on E5's lopsided short-dated markets left no side in the band, so the buy path did not run)."""
    p = {}
    for x in mk:
        y, n = x["s1"]["yes"], x["s1"]["no"]
        if y is not None and 0.35 <= y <= 0.92:
            p[x["id"]] = min(0.99, y + 0.20)
        elif n is not None and 0.35 <= n <= 0.92:
            p[x["id"]] = max(0.01, 1 - n - 0.20)
        else:
            p[x["id"]] = x["s1"]["mid"]
    return {"ok": True, "p_yes": p, "cost_usd": 0.0, "error": ""}


def main() -> None:
    E.ask_model = fake
    E.ensure_cli = lambda: True
    params = json.loads((D / "params.json").read_text())
    params.update({"fill_wait_s": 5, "test_forecasts": 3, "forecasts_per_tick": 3})
    with tempfile.TemporaryDirectory() as tmp:
        for i in range(2):
            ctx = SimpleNamespace(id="E5", dir=D, state=Path(tmp), now=c.now(), registered_at=None, params=params,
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
