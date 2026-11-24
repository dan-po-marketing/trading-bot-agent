"""Exploratory, written AFTER the screen's verdict (FAIL, gate 4) and never part of its gate: how fast the harvest
happens. From the cached tapes only (no new data): NO bought by takers on ruled-out buckets (primary rule), by delay
after the time stamp of the report that ruled the bucket out, with the mean price paid, the dollars, and the gain a
dollar at resolution. Also the YES that takers sold in the same windows (the other way to take NO's side).
"""
from __future__ import annotations

import importlib.util
import json
from collections import defaultdict

from lab import common as c

spec = importlib.util.spec_from_file_location("scr", c.ROOT / "screens" / "2026-11-24-dead-buckets" / "screen.py")
scr = importlib.util.module_from_spec(spec)
spec.loader.exec_module(scr)

EDGES = [("before_report", 0), ("0-2m", 120), ("2-5m", 300), ("5-10m", 600), ("10-15m", 900), ("15-30m", 1800),
         ("30-60m", 3600), ("1-6h", 6 * 3600), ("gt6h", 10 ** 9)]


def main() -> None:
    evs, _ = scr.all_events()
    p = scr.RUNS["primary"]
    agg = defaultdict(lambda: {"no_shares": 0.0, "no_usd": 0.0, "trades": 0})
    pre = defaultdict(lambda: {"no_shares": 0.0, "no_usd": 0.0})
    per_day = defaultdict(float)
    n_buckets = 0
    for pe in evs:
        for b, t_rep, _ in scr.dead_buckets(pe, p["margin"], p["latency"]):
            f = scr.CACHE / "tapes" / f"{b['id']}.json"
            if not f.exists():
                continue
            n_buckets += 1
            for tok, side, px, size, ts, _, _ in json.loads(f.read_text())["taker"]:
                if ts > pe["closed"] or not (tok == 1 and side == "B"):
                    continue
                dt = ts - t_rep
                if -3600 <= dt <= 0:
                    pre["last_hour_before_report"]["no_shares"] += size
                    pre["last_hour_before_report"]["no_usd"] += size * px
                    continue
                if dt < 0:
                    continue
                k = next(name for name, lim in EDGES if dt <= lim)
                agg[k]["no_shares"] += size
                agg[k]["no_usd"] += size * px
                agg[k]["trades"] += 1
                if dt <= 900:
                    per_day[str(pe["d"])] += size * (1 - px)
    out = {}
    for name, _ in EDGES:
        v = agg.get(name)
        if not v or v["no_shares"] <= 0:
            continue
        mean_px = v["no_usd"] / v["no_shares"]
        out[name] = {"trades": v["trades"], "no_usd": round(v["no_usd"], 0), "mean_no_price": round(mean_px, 5),
                     "gain_per_usd": round((1 - mean_px) / mean_px, 5),
                     "gross_gain_usd": round(v["no_shares"] - v["no_usd"], 0)}
    v = pre["last_hour_before_report"]
    if v["no_shares"] > 0:
        out["last_hour_before_report"] = {"no_usd": round(v["no_usd"], 0),
                                          "mean_no_price": round(v["no_usd"] / v["no_shares"], 5)}
    days = sorted(per_day)
    out["_first_15m_gain_usd_per_day"] = round(sum(per_day.values()) / max(len(days), 1), 0)
    out["_buckets"] = n_buckets
    (scr.HERE / "results-delay.json").write_text(json.dumps(out, indent=1))
    for k, v in out.items():
        print(f"{k:28s} {json.dumps(v)}")


if __name__ == "__main__":
    main()
