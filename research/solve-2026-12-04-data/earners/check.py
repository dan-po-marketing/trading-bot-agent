"""The lead's independent recomputation of earners.md, sections 2 and 4, from out/results_partial.json.

Usage: python -I check.py [earners dir] [--live]
With out/wallet_state.json and out/pnl.json present (they are not kept beside the report: full wallet addresses and
66 MB of profit curves), it also checks that the stored profits equal the cached curves, recomputes the dollar
persistence of the wallets cut by the page cap, and with --live fetches three held-up wallets' profit curves again
from the Data API (no cache write) and prints them beside the cached boundary values.
"""
import json
import math
import random
import sys
from pathlib import Path

args = [a for a in sys.argv[1:] if not a.startswith("--")]
E = Path(args[0]) if args else Path(__file__).resolve().parent
sys.path.insert(0, str(E))
import clusters  # noqa: E402

MONTHS = 60 / 30.4375
T0, T1, T2 = 1785888000, 1791072000, 1796256000   # 2026-08-05, 2026-10-04, 2026-12-03 (00:00 UTC)
NAMES = ["maker", "favourites", "crypto", "weather", "sports", "politics", "longshots", "in-and-out", "mixed"]


def q(xs, f):
    xs = sorted(x for x in xs if x is not None)
    if not xs:
        return None
    k = (len(xs) - 1) * f
    lo, hi = math.floor(k), math.ceil(k)
    return xs[lo] + (xs[hi] - xs[lo]) * (k - lo)


def ge5(vs):
    return sum(v["ret"][1] is not None and v["ret"][1] >= .05 for v in vs) / len(vs)


def cap2(v):
    return v["cap"][1] if v["cap"][1] >= 10 else v["cap"][0]


def usd2(v):
    return v["profit"][1] / MONTHS


F = json.load(open(E / "out/results_partial.json"))["feats"]
CA0 = json.load(open(E / "out/cluster_assign.json"))
CA = {k: clusters.assign(v) for k, v in F.items()}
print("wallets in the capital band", len(F), "| cluster file agrees with the rules:",
      all(CA[k] == v["cluster"] for k, v in CA0.items()))
band = {k: v for k, v in F.items() if v["trades"][0] >= 40 and 100 <= v["cap"][0] <= 20000 and v["ret"][0] is not None}
sel = {k: v for k, v in band.items() if v["ret"][0] >= 0.05}
held = {k: v for k, v in sel.items() if v["ret"][1] is not None and v["ret"][1] >= 0.05}
uns = {k: v for k, v in band.items() if k not in sel}
print("band", len(band), "selected", len(sel), "held up", len(held), "not selected", len(uns),
      "| stored flags agree:", all(v["selected"] == (k in sel) and v["held"] == (k in held) for k, v in F.items()))
for name, grp in (("selected", sel), ("not selected", uns), ("whole band", band)):
    r = [v["ret"][1] for v in grp.values()]
    print("%-12s H2 return/month: p25 %.3f median %.4f p75 %.3f | >= +5%% %.3f | < 0 %.3f | median $/month %.2f"
          % (name, q(r, .25), q(r, .5), q(r, .75), ge5(list(grp.values())),
             sum(x is not None and x < 0 for x in r) / len(r), q([usd2(v) for v in grp.values()], .5)))
ps, pu = len(held) / len(sel), ge5(list(uns.values()))
pp = (len(held) + pu * len(uns)) / len(band)
print("selected %.3f against not selected %.3f: z %.2f (wallets treated as independent)"
      % (ps, pu, (ps - pu) / math.sqrt(pp * (1 - pp) * (1 / len(sel) + 1 / len(uns)))))
pb = ge5(list(band.values()))
print("by luck alone %.1f wallets clear the bar in both halves (%.3f x %.3f x %d); %d did; excess %.1f = %.1f%% of the band"
      % (len(sel) * pb, len(sel) / len(band), pb, len(band), len(held), len(held) - len(sel) * pb,
         100 * (len(held) - len(sel) * pb) / len(band)))
hv = list(held.values())
print("held up: median capital H2 %.0f | return %.3f | $/month %.0f (p25 %.0f, p75 %.0f) | maker share %.2f | hold %.1f h"
      % (q([cap2(v) for v in hv], .5), q([v["ret"][1] for v in hv], .5), q([usd2(v) for v in hv], .5),
         q([usd2(v) for v in hv], .25), q([usd2(v) for v in hv], .75), q([v["maker_share"] for v in hv], .5),
         q([v["hold_h_median"] for v in hv], .5)))

print("\ncluster    | held | capital H2 | return H2 | $/month | selected | held share | not selected | their >= +5%")
for name in NAMES:
    h, s, u = ([v for k, v in d.items() if CA[k] == name] for d in (held, sel, uns))
    if s or u:
        print("%-10s | %4d | %10.0f | %9.3f | %7.0f | %8d | %10.2f | %12d | %.2f" % (
            name, len(h), q([cap2(v) for v in h], .5) or 0, q([v["ret"][1] for v in h], .5) or 0,
            q([usd2(v) for v in h], .5) or 0, len(s), len(h) / len(s) if s else 0, len(u), ge5(u) if u else 0))
print("\ncluster    | all band wallets | >= +5% in H2 | median H2 $/month")
for name in NAMES:
    b = [v for k, v in band.items() if CA[k] == name]
    if b:
        print("%-10s | %16d | %12.2f | %.0f" % (name, len(b), ge5(b), q([usd2(v) for v in b], .5)))

if (E / "out/wallet_state.json").exists() and (E / "out/pnl.json").exists():
    WS = json.load(open(E / "out/wallet_state.json"))
    P = json.load(open(E / "out/pnl.json"))["pnl"]
    cut = [w for w, x in WS["W"].items() if str(x.get("bad", "")).startswith("activity cut")]
    xs = [(P[w]["econ"][60] - P[w]["econ"][0], P[w]["econ"][120] - P[w]["econ"][60]) for w in cut
          if None not in (P[w]["econ"][0], P[w]["econ"][60], P[w]["econ"][120])]
    pos = [x for x in xs if x[0] > 0]
    print("\nwallets cut by the page cap: %d; H1 profit > 0: %d; of those H2 > 0: %.3f"
          % (len(xs), len(pos), sum(x[1] > 0 for x in pos) / len(pos)))
    bad = sum(1 for w in WS["sel"] if abs(WS["W"][w]["profit"][0] - (P[w]["econ"][60] - P[w]["econ"][0])) > 1e-6
              or abs(WS["W"][w]["profit"][1] - (P[w]["econ"][120] - P[w]["econ"][60])) > 1e-6)
    print("selected wallets whose stored profit differs from the cached curve:", bad)
    if "--live" in sys.argv:
        import pmc
        for w in random.Random(7).sample(sorted(WS["held"]), 3):
            j = pmc._fetch(pmc.url_of(pmc.DATA + "/user-pnl", {"user": w, "interval": "max", "fidelity": "1d"}))
            pts = {p["timestamp"]: p.get("economic_pnl") for p in (j.get("data") or {}).get("points") or []}
            first = min(pts) if pts else None
            live = [pts.get(t, 0.0 if (first is not None and t < first) else None) for t in (T0, T1, T2)]
            e = P[w]["econ"]
            print("live", pmc.short(w), [None if x is None else round(x, 2) for x in live],
                  "cached", [round(e[0], 2), round(e[60], 2), round(e[120], 2)])
