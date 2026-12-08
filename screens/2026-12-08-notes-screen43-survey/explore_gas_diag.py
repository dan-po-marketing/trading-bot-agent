"""After the verdict of screen S = 43 (screens/2026-12-08-gas-trend, FAIL): where the money was lost (lead directive 7).

Information only; it changes no verdict. It reads the screen's positions (work/positions.json.gz) and its listing and
candles (logs/screen-2026-12-08-gas-trend/) through the frozen screen.py's own functions, and reports:
- the result before costs at the fill minute's midpoint (no fee, no half quote) and at the decision minute's midpoint,
  the half quote and the fees, for the rule and the placebo (the class line "above zero before costs" needs it);
- calibration: the model's probability of the bought side, the side's midpoint at the fill and how often it won;
- forecast accuracy over the eligible dates: the trend forecast, the last published value, and the ladder's implied
  median at the first decision hour, each against A(D).
Output: work/gas_diag.json in this notes folder.

Run: .venv/bin/python -I lab/tick.py --run screens 2026-12-08-notes-screen43-survey/explore_gas_diag.py
"""
from __future__ import annotations

import importlib.util
import json
import math
import statistics
from collections import defaultdict
from datetime import date, timedelta

from lab import common as c

SC = c.ROOT / "screens" / "2026-12-08-gas-trend"
spec = importlib.util.spec_from_file_location("gas_screen", SC / "screen.py")
s = importlib.util.module_from_spec(spec)
spec.loader.exec_module(s)
OUT = c.ROOT / "screens" / "2026-12-08-notes-screen43-survey" / "work" / "gas_diag.json"
N = s.N


def side_mid(q, side):
    if q is None:
        return None
    b, a = q
    if b is None or a is None or not (0 < b < a < 1):
        return None
    m = (b + a) / 2
    return m if side == "yes" else 1 - m


def by_date(rows, key) -> dict:
    d = defaultdict(float)
    for r in rows:
        d[r["date"]] += r[key]
    xs = [d[k] for k in sorted(d)]
    m, t = c.mean_t(xs)
    return {"usd": round(sum(xs), 2), "dates": len(xs), "mean_date": m, "t": t}


def arm(pos: list, ev_by: dict) -> dict:
    rows = []
    cache = {}
    for p in pos:
        if p["event"] not in cache:
            cache.clear()
            cache[p["event"]] = s.load_grids([ev_by[p["event"]]])
        g = cache[p["event"]].get(p["ticker"])
        mf = side_mid(s.standing(g, p["t"] + 60), p["side"])
        md = side_mid(s.standing(g, p["t"]), p["side"])
        w = 1.0 if p["won"] else 0.0
        rows.append({"date": p["date"], "side": p["side"], "fill": p["fill"], "fee": p["fee"], "won": w,
                     "pnl": p["pnl"], "p_side": p["p_model_yes"] if p["side"] == "yes" else 1 - p["p_model_yes"],
                     "mid_fill": mf, "mid_dec": md, "edge": p["edge"], "dist_c": abs(p["strike"] - p["F"]) * 100,
                     # before costs: at the fill minute's midpoint; with a one-sided quote then, at the fill price
                     "pre_fill": N * (w - (mf if mf is not None else p["fill"])),
                     "pre_dec": N * (w - (md if md is not None else p["fill"])),
                     "half_usd": N * (p["fill"] - mf) if mf is not None else 0.0})
    n = len(rows)
    if not n:
        return {"n": 0}
    two = [r for r in rows if r["mid_fill"] is not None]
    out = {
        "n": n, "two_sided_at_fill": len(two),
        "after_costs": by_date(rows, "pnl"),
        "before_costs_fill_mid": by_date(rows, "pre_fill"),
        "before_costs_decision_mid": by_date(rows, "pre_dec"),
        "fees_usd": round(sum(r["fee"] for r in rows), 2),
        "half_quote_usd": round(sum(r["half_usd"] for r in rows), 2),
        "per_contract_c": {"after": sum(r["pnl"] for r in rows) / n / N * 100,
                           "before_fill_mid": sum(r["pre_fill"] for r in rows) / n / N * 100,
                           "before_decision_mid": sum(r["pre_dec"] for r in rows) / n / N * 100,
                           "fee": sum(r["fee"] for r in rows) / n / N * 100,
                           "half_quote": sum(r["half_usd"] for r in rows) / n / N * 100},
        "mean_half_quote_c_two_sided": (statistics.mean(r["fill"] - r["mid_fill"] for r in two) * 100) if two else None,
        "calibration": {"model_p_side": statistics.mean(r["p_side"] for r in rows),
                        "mid_at_fill_side": statistics.mean(r["mid_fill"] for r in two) if two else None,
                        "fill": statistics.mean(r["fill"] for r in rows),
                        "won": statistics.mean(r["won"] for r in rows)},
        "strike_distance_from_F_c": {"median": statistics.median(r["dist_c"] for r in rows),
                                     "mean": statistics.mean(r["dist_c"] for r in rows)},
    }
    for name, keyf in (("by_side", lambda r: r["side"]), ("by_month", lambda r: r["date"][:7]),
                       ("by_model_p_side", lambda r: "<0.25" if r["p_side"] < 0.25 else
                        ("0.25-0.5" if r["p_side"] < 0.5 else ("0.5-0.75" if r["p_side"] < 0.75 else ">=0.75")))):
        g = defaultdict(list)
        for r in rows:
            g[keyf(r)].append(r)
        out[name] = {k: {"n": len(v), "after_usd": round(sum(r["pnl"] for r in v), 2),
                         "before_fill_mid_usd": round(sum(r["pre_fill"] for r in v), 2),
                         "model_p_side": round(statistics.mean(r["p_side"] for r in v), 4),
                         "fill": round(statistics.mean(r["fill"] for r in v), 4),
                         "won": round(statistics.mean(r["won"] for r in v), 4)} for k, v in sorted(g.items())}
    return out


def accuracy(events: list) -> dict:
    A = {e["date"]: e["A"] for e in events if e["A"] is not None}
    by = {e["date"]: e for e in events}
    et, er, el, both_t, both_l = [], [], [], [], []
    for e in events:
        d = e["date"]
        inp = s.inputs(A, d, True)
        if isinstance(inp, str) or e["A"] is None:
            continue
        a_prev = A[(date.fromisoformat(d) - timedelta(days=1)).isoformat()]
        et.append((e["A"] - inp[0]) * 100)
        er.append((e["A"] - a_prev) * 100)
        prev = by.get((date.fromisoformat(d) - timedelta(days=1)).isoformat())
        hrs = s.decision_hours(e, prev)
        if hrs:
            km = s.implied_median(e["strikes"], s.load_grids([e]), hrs[0])
            if km is not None:
                el.append((e["A"] - km) * 100)
                both_t.append(et[-1])
                both_l.append(el[-1])

    def st(xs):
        return {"n": len(xs), "rmse_c": math.sqrt(sum(x * x for x in xs) / len(xs)) if xs else None,
                "mae_c": statistics.mean(abs(x) for x in xs) if xs else None,
                "mean_c": statistics.mean(xs) if xs else None}
    return {"trend_forecast": st(et), "last_value": st(er), "ladder_median_first_hour": st(el),
            "trend_on_ladder_dates": st(both_t)}


def main() -> None:
    events, _ = s.build_events(s.rgz(s.LOGS / "listing.json.gz"))
    ev_by = {e["event"]: e for e in events}
    pos = s.rgz(SC / "work" / "positions.json.gz")
    out = {"rule": arm(pos["rule"], ev_by), "placebo": arm(pos["placebo"], ev_by), "accuracy": accuracy(events)}
    c.write_json(OUT, out)
    for k in ("rule", "placebo"):
        o = out[k]
        print(k, json.dumps({x: o[x] for x in ("n", "two_sided_at_fill", "after_costs", "before_costs_fill_mid",
                                                "before_costs_decision_mid", "fees_usd", "half_quote_usd",
                                                "per_contract_c", "mean_half_quote_c_two_sided", "calibration",
                                                "strike_distance_from_F_c")}, default=str))
        print(k, "by_side", json.dumps(o["by_side"]))
        print(k, "by_model_p_side", json.dumps(o["by_model_p_side"]))
    print("rule by_month", json.dumps(out["rule"]["by_month"]))
    print("accuracy", json.dumps(out["accuracy"]))


if __name__ == "__main__":
    main()
