"""Check (a'), no requests: for every selected wallet, H2 profit from user-pnl (economic_pnl difference) against the
sum of our rebuilt per-market P&L for markets that closed (resolved, redeemed or sold flat) inside H2."""
import json
import statistics as st
import sys
from pathlib import Path

sys.path.insert(0, str(Path(__file__).resolve().parent))
import capital  # noqa: E402
import s3_activity  # noqa: E402

OUT = Path(__file__).resolve().parent / "out"
T1, T2 = capital.T1, capital.T2
S = json.load(open(OUT / "wallet_state.json"))
G = json.load(open(OUT / "gamma_slim.json"))
rows = []
for w in S["sel"]:
    rb = capital.rebuild(s3_activity.load(w), G)
    mk = sum(m["pnl"] for m in rb["markets"] if m["settled"] and m["exit"] and T1 <= m["exit"] < T2)
    api = S["W"][w]["profit"][1]
    rows.append((api, mk, w in S["held"]))
same_sign = sum(1 for a, b, _ in rows if (a > 0) == (b > 0)) / len(rows)
diffs = [abs(a - b) / max(abs(a), abs(b), 1) for a, b, _ in rows]
held = [(a, b) for a, b, h in rows if h]
out = {"n": len(rows), "same_sign_share": same_sign, "median_rel_gap": st.median(diffs),
       "share_within_25pct": sum(d <= 0.25 for d in diffs) / len(diffs),
       "held_n": len(held), "held_same_sign": sum(1 for a, b in held if (a > 0) == (b > 0)) / len(held),
       "held_sum_api": sum(a for a, _ in held), "held_sum_rebuild": sum(b for _, b in held)}
json.dump(out, open(OUT / "profit_check.json", "w"), indent=1)
print(json.dumps(out, indent=1))
