"""Print the information fields of results.json (no new computation of P&L)."""
import json

from lab import common as c

r = c.read_json(c.ROOT / "screens" / "2026-11-27-pm-perps-carry" / "results.json")
a, b = r["A"]["primary"], r["B"]["primary"]
keys = ["info_mean_abs_s", "info_share_abs_s_ge_enter", "info_pair_days", "positions", "liquidations",
        "sharpe_day", "sharpe_week", "weeks", "aug_oct_usd", "aug_oct_monthly_pct", "best_usd",
        "void_funding_share", "held_pair_hours", "pm_funding_hours_missing_in_signals"]
print("A:", json.dumps({k: a.get(k) for k in keys}))
print("A by category:", json.dumps({k: round(v, 2) for k, v in a["by_category_usd"].items()}))
print("A by month:", json.dumps({k: round(v, 2) for k, v in a["by_month_usd"].items()}))
print("A by pair:", json.dumps({k: round(v, 2) for k, v in list(a["by_pair_usd"].items())}))
print("A entries:", json.dumps(a["entries"][:60]))
print("A stress:", json.dumps({k: r["A"]["stress"].get(k) for k in ("total_usd", "monthly_pct", "t_week")}))
print("B:", json.dumps({k: b.get(k) for k in ("info_mean_abs_g", "info_names_weekends", "positions",
                                               "weekends_with_positions", "total_usd")}))
print("B by weekend:", json.dumps(b["by_weekend"]))
print("B by pair:", json.dumps({k: round(v, 2) for k, v in b["by_pair_usd"].items()}))
print("identity:", json.dumps(r["identity"]), "| estimator:", json.dumps(r["estimator_oct"]),
      "| BN estimated:", r["bn_estimated_settlements"])
