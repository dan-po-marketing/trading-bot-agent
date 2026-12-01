"""Print screen 28's information cuts from results.json (after the verdict)."""
import json

from lab import common as c

r = json.loads((c.ROOT / "screens" / "2026-11-30-kalshi-yes-premium" / "results.json").read_text())
i = r["info"]


def f(d):
    keep = ("n", "events", "dates", "per_usd", "t_by_date", "t_by_event", "win", "mean_price")
    return {k: (round(d[k], 4) if isinstance(d.get(k), float) else d.get(k)) for k in keep if k in d}


for k in ("midpoint_no_fee", "mirror_yes_at_ask", "one_per_event"):
    print(k, f(i[k]))
print("supply_per_day", i["supply_per_day"])
for k in ("by_category", "sports_vs_rest", "sports_game_vs_other", "band", "spread", "hours_to_E", "month"):
    print("==", k)
    for g, v in i[k].items():
        print("  ", g, f(v))
print("== top series")
for g, v in list(i["top_series"].items())[:15]:
    print("  ", g, f(v))
