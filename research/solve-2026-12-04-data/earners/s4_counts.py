"""Sample and funnel counts for the report (no requests)."""
import json
from pathlib import Path

OUT = Path(__file__).resolve().parent / "out"
T0, T1, T2 = 1785888000, 1791072000, 1796256000
I1 = (T1 - T0) // 86400


def main():
    B = json.load(open(OUT / "boards.json"))
    M = json.load(open(OUT / "markets.json"))
    TP = json.load(open(OUT / "tapes.json"))
    P = json.load(open(OUT / "pnl.json"))
    S = json.load(open(OUT / "wallet_state.json"))
    boards = {k: {"rows": len(v["rows"]), "unique": len({r[0] for r in v["rows"]}), "complete": v["complete"]}
              for k, v in B.items()}
    tw = set(P["tape_wallets"])
    takers = {r[0] for t in TP.values() for r in t["rows"] if r[1] == "T"}
    makers = {r[0] for t in TP.values() for r in t["rows"] if r[1] == "M"}
    pn = P["pnl"]
    ok_pnl = {w: s for w, s in pn.items() if "error" not in s}
    hist = {w: s for w, s in ok_pnl.items() if s["first_ts"] <= T1}
    tr40 = {w: s for w, s in hist.items() if s["tc"][0] is not None and s["tc"][I1] is not None
            and s["tc"][I1] - s["tc"][0] >= 40}
    W = S["W"]
    AS = json.load(open(OUT / "activity_sample.json"))
    good = [x for x in W.values() if "bad" not in x]
    funnel = [
        ("profit curves fetched (GET /v2/user-pnl)", len(pn)),
        ("curve returned (no error, non-empty)", len(ok_pnl)),
        (">= 60 days of history (first point on or before 2026-10-04)", len(hist)),
        (">= 40 fills in H1 (user-pnl trade_count difference) = eligible", len(tr40)),
        ("activity fetched for a random sample of the eligible (seed 20261206; time budget)", len(W)),
        ("activity not cut by the 15-page cap before the window start (drops high-frequency wallets)",
         sum(1 for x in W.values() if not str(x.get("bad", "")).startswith("activity cut"))),
        ("no null profit point at the half boundaries", len(good)),
        ("profit series is this wallet's own (trade count within 10% of its fills)",
         sum(1 for x in good if not x["multi"])),
        ("H1 capital at work >= $1, so a return exists = baseline (all)", len(S["base_all"])),
        ("H1 capital $100-$20,000 = baseline (capital band)", len(S["base_cap"])),
        ("H1 return >= +5%/month = selected", len(S["sel"])),
        ("H2 return >= +5%/month = held up", len(S["held"])),
    ]
    out = {"boards": boards, "board_union": P["board_union"], "board_sub": len(P["board_sub"]),
           "population": M["population"], "gamma_rows": M["gamma_rows"], "tape_markets": len(TP),
           "tape_complete": sum(1 for t in TP.values() if t["complete"]),
           "tape_rows": sum(len(t["rows"]) for t in TP.values()), "tape_wallets": len(takers | makers),
           "tape_wallets_used": len(tw),
           "tape_takers": len(takers), "tape_makers": len(makers), "overlap": len(tw & set(P["board_sub"])),
           "pnl_fetched": len(pn), "funnel": funnel}
    json.dump(out, open(OUT / "sample_counts.json", "w"), indent=1)
    print(json.dumps(out, indent=1))


if __name__ == "__main__":
    main()
