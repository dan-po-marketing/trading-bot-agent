"""Exploration after the verdict (lead directive 7's addendum, diagnosis 1): which of screen 32's late-leader positions
lost, by a lead that is safe by score-and-clock arithmetic against one that is not, and whether Kalshi's price already
told them apart. Director, 2026-12-07. Reads only work/positions.json.gz (the screen's own positions); no download.
Never counts toward any bar; a refinement it suggests must be tested on games this screen did not read.

The arithmetic, fixed here before any position was read (seconds left and lead at the decision state):
- basketball (NBA, men's college): Bill James's safe-lead rule without possession, the conservative case:
  safe when lead - 3.5 > 0 and (lead - 3.5)^2 > seconds left;
- football (NFL, college): safe when the lead is three scores (>= 17), or two scores (>= 9) with <= 120 s left;
- hockey (NHL): safe when the lead is >= 3 goals, or 2 goals with <= 120 s left.

    --run screens 2026-12-05-kalshi-late-leader/explore_safe_lead.py
"""
from __future__ import annotations

import gzip
import json
import math
from collections import defaultdict

from lab import common as c

HERE = c.ROOT / "screens" / "2026-12-05-kalshi-late-leader"
BASKET, FOOT, HOCKEY = ("KXNBAGAME", "KXNCAAMBGAME"), ("KXNFLGAME", "KXNCAAFGAME"), ("KXNHLGAME",)


def safe(p: dict) -> bool:
    s, lead, left = p["series"], p["lead"], p["left"]
    if s in BASKET:
        x = lead - 3.5
        return x > 0 and x * x > left
    if s in FOOT:
        return lead >= 17 or (lead >= 9 and left <= 120)
    return lead >= 3 or (lead >= 2 and left <= 120)


def summary(ps: list[dict]) -> dict:
    n = len(ps)
    if not n:
        return {"n": 0}
    losses = sum(1 for p in ps if p["pay"] < 1.0)
    cost = sum(p["cost"] for p in ps)
    usd = sum(p["pnl"] for p in ps)
    q = sum(p["q"] for p in ps) / n
    mids = [p["pnl_mid"] for p in ps if p.get("pnl_mid") is not None]
    m, t = c.mean_t([p["pnl"] for p in ps])
    return {"n": n, "losses": losses, "loss_rate_pct": round(100 * losses / n, 2),
            "mean_fill_cents": round(100 * q, 2), "price_implied_loss_pct": round(100 * (1 - q), 2),
            "win_minus_fill_cents": round(100 * ((n - losses) / n - q), 2),
            "usd": round(usd, 2), "per_dollar_pct": round(100 * usd / cost, 2), "t": round(t, 2) if t else None,
            "before_costs_usd_mid": round(sum(mids), 2) if mids else None}


def main() -> None:
    ps = json.loads(gzip.decompress((HERE / "work" / "positions.json.gz").read_bytes()))
    league = lambda p: p["series"].replace("KX", "").replace("GAME", "")  # noqa: E731
    out = {"positions": len(ps), "rule": __doc__.split("The arithmetic")[1].split("    --run")[0].strip()}
    out["all"] = {"safe": summary([p for p in ps if safe(p)]), "unsafe": summary([p for p in ps if not safe(p)])}
    out["by_league"] = {}
    for lg in sorted({league(p) for p in ps}):
        sub = [p for p in ps if league(p) == lg]
        out["by_league"][lg] = {"safe": summary([p for p in sub if safe(p)]),
                                "unsafe": summary([p for p in sub if not safe(p)])}
    # basketball: lead x clock cells
    cells = defaultdict(list)
    for p in ps:
        if p["series"] in BASKET:
            lb = "1-3" if p["lead"] <= 3 else ("4-6" if p["lead"] <= 6 else ("7-9" if p["lead"] <= 9 else "10+"))
            cb = "0-60s" if p["left"] <= 60 else ("61-180s" if p["left"] <= 180 else "181-300s")
            cells[f"{lb} pts, {cb}"].append(p)
    out["basketball_cells"] = {k: summary(v) for k, v in sorted(cells.items())}
    # does the price tell them apart? fill-price bands, safe vs unsafe
    bands = defaultdict(list)
    for p in ps:
        bands[(round(p["q"] * 100), "safe" if safe(p) else "unsafe")].append(p)
    out["by_fill_cents"] = {f"{k[0]}c {k[1]}": summary(v) for k, v in sorted(bands.items())}
    # the pooled break-even: a loss rate equal to the price-implied one plus the fee
    c.write_json(HERE / "work" / "safe_lead.json", out)
    print(json.dumps({"all": out["all"], "by_league": out["by_league"]}, indent=1))
    print(json.dumps(out["basketball_cells"], indent=1))
    print(json.dumps(out["by_fill_cents"], indent=1))


if __name__ == "__main__":
    main()
