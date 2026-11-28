"""EXPLORATORY, written after screen 25's verdict (FAIL); never counts toward any bar.

Question for the map: does the midpoint lag the perps in recent months too? By month and by decision hour:
the model's Brier gain over the midpoint (mean of mid's minus model's squared error, t by date), the share of
decisions with an evidenced ask, and the main rule's P&L a dollar.
"""
import importlib.util
import json
import math
import statistics
from collections import defaultdict

from lab import common as c

HERE = c.ROOT / "screens" / "2026-11-28-stock-binaries"
spec = importlib.util.spec_from_file_location("scr", HERE / "screen.py")
s = importlib.util.module_from_spec(spec)
spec.loader.exec_module(s)

ms = s.markets()
perps = {}
for tk in s.UNIVERSE:
    f = s.LOGS / "perps" / f"{tk}.json.gz"
    if f.exists():
        z = s.gz_read(f)
        perps[tk] = dict(zip(z["t"], z["c"]))
rows = s.build(ms, perps)
outs = {x["m"]["cid"]: json.loads((s.LOGS / "outcomes" / f"{x['m']['cid']}.json").read_text())
        for x in rows if (s.LOGS / "outcomes" / f"{x['m']['cid']}.json").exists()}

gain = defaultdict(lambda: defaultdict(list))      # key -> date -> [gain]
evid = defaultdict(lambda: [0, 0])
for x in rows:
    o = outs.get(x["m"]["cid"])
    if not o or o["winner_token"] is None:
        continue
    y = 1.0 if o["winner_token"] == str(x["m"]["tokens"][0]) else 0.0
    for dc in x["decs"]:
        g = (dc["mid"] - y) ** 2 - (dc["pu"] - y) ** 2
        from datetime import datetime, timezone, timedelta
        t = datetime.fromtimestamp(dc["ts"], timezone.utc)
        hr = (t - timedelta(hours=s.et_off(t))).hour
        for key in (("month", x["m"]["D"][:7]), ("hour", hr), ("kind", "etf" if x["m"]["ticker"] in s.ETFS else "stock")):
            gain[key][x["m"]["D"]].append(g)
        k = ("month", x["m"]["D"][:7])
        evid[k][0] += 1
        evid[k][1] += any(a is not None for a in dc["asks"])

out = {}
for key in sorted(gain, key=str):
    per_date = [statistics.mean(v) for v in gain[key].values()]
    n = sum(len(v) for v in gain[key].values())
    out[f"{key[0]}={key[1]}"] = {"decisions": n, "dates": len(per_date),
                                 "brier_gain_x1000": round(1000 * statistics.mean(per_date), 2),
                                 "t_by_date": round(s.tstat(per_date) or 0, 2),
                                 "evidenced_share": round(evid[key][1] / evid[key][0], 3) if key in evid else None}
done = s.score(s.entries(rows, s.P["theta"]), outs)
mid1 = s.score(s.entries(rows, s.P["theta"], "mid"), outs)
for name, dd in (("main", done), ("mid_plus_1c", mid1)):
    g = defaultdict(list)
    for p in dd:
        g[p["D"][:7]].append(p["pnl"] / s.P["stake"])
    out[name + "_by_month"] = {k: {"n": len(v), "per_usd": round(statistics.mean(v), 3)} for k, v in sorted(g.items())}
late = [p["pnl"] / s.P["stake"] for p in done if p["D"] >= "2026-09-01"]
early = [p["pnl"] / s.P["stake"] for p in done if p["D"] < "2026-09-01"]
out["main_early_vs_late"] = {"early_n": len(early), "early": round(statistics.mean(early), 3), "late_n": len(late),
                             "late": round(statistics.mean(late), 3),
                             "welch_z": round((statistics.mean(early) - statistics.mean(late)) / math.sqrt(
                                 statistics.variance(early) / len(early) + statistics.variance(late) / len(late)), 2)}
print(json.dumps(out, indent=1))
c.write_json(HERE / "explore.json", out)
