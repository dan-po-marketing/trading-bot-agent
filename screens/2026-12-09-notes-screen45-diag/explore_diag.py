"""Diagnosis of screen 45 (`screens/2026-12-09-kalshi-tick-floor/`), run only after its verdict: the before-costs P&L
at the fill minute's midpoint (no fee), the split of costs into half quote and fee, and where the flips came from
(a real move of the perp across the strike, or the gap between the perp and the settlement index). It reuses the frozen
screen.py's functions and its downloads under logs/, and changes nothing in the screen folder. Director, 2026-12-09.

    --run screens 2026-12-09-notes-screen45-diag/explore_diag.py
"""
from __future__ import annotations

import importlib.util
import json
import math
from collections import Counter, defaultdict
from pathlib import Path

HERE = Path(__file__).resolve().parent
SCREEN = HERE.parent / "2026-12-09-kalshi-tick-floor"
spec = importlib.util.spec_from_file_location("tick_floor_screen", SCREEN / "screen.py")
s = importlib.util.module_from_spec(spec)
spec.loader.exec_module(s)


def two_sided(q) -> bool:
    return q is not None and q[0] is not None and q[1] is not None and 0 < q[0] < q[1] < 1


def main() -> int:
    pos = s.rgz(s.WORK / "positions.json.gz")
    jobs = s.rgz(s.LOGS / "candle_jobs.json.gz")
    where = defaultdict(list)
    for key, k, tks, a, b in jobs:
        for tk in tks:
            where[tk].append((key, k))
    perps = {sym: s.Perp(sym) for sym in sorted({v["perp"] for v in s.SER.values()})}
    n = int(s.P["contracts"])
    adj = float(s.P["settle_adjust_min"])
    cache: dict = {}
    last_close = None
    rows_out = []
    for p in sorted(pos, key=lambda x: (x["close"], x["series"], x["side"])):
        if p["close"] != last_close:   # positions come in close order: keep only one close's candle files in memory
            cache.clear()
            last_close = p["close"]
        raw = []
        for key, k in where.get(p["ticker"], []):
            f = s.cand_file(key, k)
            if f not in cache:
                cache[f] = s.rgz(f) if f.exists() else {}
            raw.extend(cache[f].get(p["ticker"], []))
        C = p["close"]
        g0 = C - s.GRID_FROM_MIN * 60
        grid = s.quote_grid(raw, C)
        q = grid[(p["fill_ts"] - g0) // 60]
        mid = None
        if two_sided(q):
            m = (q[0] + q[1]) / 2
            mid = m if p["side"] == "yes" else 1 - m
        perp = perps[s.SER[p["series"]]["perp"]]
        xt, xc = perp.logp(p["t"]), perp.price(C)
        lnk = math.log(p["strike"])
        perp_side = None if xc is None else ("yes" if math.log(xc) > lnk else "no")
        den = p["sigma"] * math.sqrt(p["tau"] - adj)
        toward_loss = None
        if xt is not None and xc is not None:
            mv = (math.log(xc) - xt) / den
            toward_loss = -mv if p["side"] == "yes" else mv
        rows_out.append({**{k: p[k] for k in ("date", "series", "side", "ticker", "tau", "z", "fill", "win", "fee",
                                               "pnl")},
                         "mid": mid, "bid": q[0] if q else None, "ask": q[1] if q else None,
                         "perp_side_at_close": perp_side, "move_toward_loss_sd": toward_loss})
    ts_ = [r for r in rows_out if r["mid"] is not None]
    before_mid = sum(n * (r["win"] - r["mid"]) for r in ts_)
    half = sum(n * (r["fill"] - r["mid"]) for r in ts_)
    fees_ts = sum(r["fee"] for r in ts_)
    after_ts = sum(r["pnl"] for r in ts_)
    one = [r for r in rows_out if r["mid"] is None]
    before_fill_one = sum(n * (r["win"] - r["fill"]) for r in one)
    fees_one = sum(r["fee"] for r in one)
    flips = [r for r in rows_out if r["win"] == 0]
    basis = [r for r in flips if r["perp_side_at_close"] == r["side"]]
    moved = [r for r in flips if r["perp_side_at_close"] not in (None, r["side"])]
    by_date = defaultdict(Counter)
    for r in flips:
        by_date[r["date"]][r["series"]] += 1
    mv = sorted(r["move_toward_loss_sd"] for r in rows_out if r["move_toward_loss_sd"] is not None)

    def share_over(x: float) -> float:
        return sum(1 for v in mv if v >= x) / len(mv) if mv else 0.0

    out = {
        "positions": len(rows_out),
        "two_sided_at_fill": len(ts_),
        "before_costs_at_mid_usd": round(before_mid, 2),
        "before_costs_at_mid_c_per_contract": round(100 * before_mid / (n * len(ts_)), 4) if ts_ else None,
        "half_quote_usd": round(half, 2), "fees_two_sided_usd": round(fees_ts, 2),
        "after_costs_two_sided_usd": round(after_ts, 2),
        "one_sided_at_fill": len(one),
        "one_sided_before_fee_usd": round(before_fill_one, 2), "one_sided_fees_usd": round(fees_one, 2),
        "one_sided_after_costs_usd": round(sum(r["pnl"] for r in one), 2),
        "mean_mid_two_sided": round(sum(r["mid"] for r in ts_) / len(ts_), 5) if ts_ else None,
        "mean_fill_two_sided": round(sum(r["fill"] for r in ts_) / len(ts_), 5) if ts_ else None,
        "win_rate_two_sided": round(sum(r["win"] for r in ts_) / len(ts_), 5) if ts_ else None,
        "flips": len(flips),
        "flips_perp_crossed": len(moved),
        "flips_perp_still_on_side": len(basis),
        "flips_perp_missing": len(flips) - len(moved) - len(basis),
        "flip_usd": round(sum(r["pnl"] for r in flips), 2),
        "flip_dates": {d: dict(cn) for d, cn in sorted(by_date.items())},
        "move_toward_loss_sd": {"n": len(mv), "share_ge_2": round(share_over(2), 5), "share_ge_3": round(share_over(3), 5),
                                "share_ge_4": round(share_over(4), 5), "share_ge_6": round(share_over(6), 5),
                                "median": mv[len(mv) // 2] if mv else None},
        "flip_rows": flips[:200],
    }
    (HERE / "work").mkdir(parents=True, exist_ok=True)
    (HERE / "work" / "diag.json").write_text(json.dumps(out, indent=1))
    print(json.dumps({k: v for k, v in out.items() if k not in ("flip_rows", "flip_dates")}, indent=1))
    print("flip dates:", json.dumps(out["flip_dates"]))
    return 0


if __name__ == "__main__":
    raise SystemExit(main())
