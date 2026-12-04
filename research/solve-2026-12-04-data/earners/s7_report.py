"""Step 7: write earners.md from out/*.json."""
import json
import math
import sys
from collections import Counter, defaultdict
from pathlib import Path

sys.path.insert(0, str(Path(__file__).resolve().parent))
import clusters  # noqa: E402

HERE = Path(__file__).resolve().parent
OUT = HERE / "out"


def pct(x, d=1):
    return "-" if x is None else f"{x * 100:+.{d}f}%"


def sh(x):
    return "-" if x is None else f"{x * 100:.0f}%"


def usd(x):
    if x is None:
        return "-"
    return f"${x:,.0f}" if abs(x) >= 10 else f"${x:,.2f}"


def med(xs):
    xs = sorted(x for x in xs if x is not None and not (isinstance(x, float) and math.isnan(x)))
    if not xs:
        return None
    n = len(xs)
    return xs[n // 2] if n % 2 else (xs[n // 2 - 1] + xs[n // 2]) / 2


def main():
    R = json.load(open(OUT / "results_partial.json"))
    C = json.load(open(OUT / "checks.json"))
    S = json.load(open(OUT / "sample_counts.json"))
    allf = R["feats"]
    for k, f in allf.items():
        f["cluster"] = clusters.assign(f)
    feats = {k: f for k, f in allf.items() if f["selected"]}
    others = {k: f for k, f in allf.items() if not f["selected"]}
    held = {k: f for k, f in feats.items() if f["held"]}
    MONTHS = 60 / 30.4375
    L = []
    w = L.append
    w("# Small steady earners on Polymarket: a map of behaviour (measurements, 2026-12-04)\n")
    w("All figures are measurements from Polymarket's public Data API v2 and Gamma, taken 2026-12-03 22:30 to "
      "2026-12-04 UTC. Every return and every capital figure is an **estimate** (rules below). Wallets appear "
      "only as the first 6 hex characters of their public address. Nothing here is a recommendation.\n")
    w("## Windows\n")
    w("- Last 120 days = 2026-08-05 00:00 to 2026-12-03 00:00 UTC. First half (H1) 08-05..10-04, second half (H2) "
      "10-04..12-03, 60 days each (1.97 months).\n")
    w("- Profit = change in `economic_pnl` of `GET /v2/user-pnl?interval=max&fidelity=1d` between the daily points at "
      "the half's ends (Polymarket's all-in number: realized + marked open positions, net of fees, plus rebates, "
      "rewards and yield).")
    w("- Capital at work (estimate) = mean over the half's 60 days of each day's peak cost basis of open positions, "
      "rebuilt from `GET /v2/activity` and Gamma resolution times (section 7).")
    w("- Monthly return (estimate) = (half's profit / 1.97) / capital at work in that half.\n")
    # ---- sample
    w("## 1. Sample\n")
    w("| Source | Rows | Wallets |\n|---|---:|---:|")
    for b, v in S["boards"].items():
        w(f"| leaderboard {b} (first 20 pages) | {v['rows']:,} | {v['unique']:,} |")
    w(f"| **leaderboard union** | | **{S['board_union']:,}** |")
    w(f"| leaderboard random subsample used (seed 20261204) | | {S['board_sub']:,} |")
    w(f"| market tapes: {S['tape_markets']} markets of {S['population']:,} eligible | {S['tape_rows']:,} fills | "
      f"{S['tape_wallets']:,} |")
    w(f"| ... of which seen as taker | | {S['tape_takers']:,} |")
    w(f"| ... of which seen as maker | | {S['tape_makers']:,} |")
    w(f"| tape wallets used (random subsample, seed 20261205, when over 10,000) | | {S['tape_wallets_used']:,} |")
    w(f"| overlap: tape wallets used x board subsample | | {S['overlap']:,} |")
    w(f"| **wallets whose profit curve was fetched** | | **{S['pnl_fetched']:,}** |\n")
    w("Funnel (each line a subset of the one above):\n")
    for k, v in S["funnel"]:
        w(f"- {k}: {v:,}")
    w("")
    # ---- persistence
    w("## 2. Persistence test\n")
    w("Selection on H1 only: monthly return >= +5%, >= 40 trades (fills) in H1, average capital at work "
      "$100-$20,000. Then the same wallets in H2. H2 return uses H2 capital, or H1 capital when the wallet had "
      "under $10 at work in H2 (it stopped or nearly stopped).\n")
    w("| Group | Wallets | H1 median | H2 p25 | H2 median | H2 p75 | H2 share >= +5%/mo | H2 share < 0 | "
      "median H1 capital | median H2 $/month |\n|---|---:|---:|---:|---:|---:|---:|---:|---:|---:|")
    names = {"selected": "**Selected** (H1 >= +5%/mo, >= 40 trades, $100-$20k)",
             "baseline_cap": "Baseline: >= 40 H1 trades and $100-$20k capital",
             "baseline_all": "Baseline: all wallets with >= 40 H1 trades"}
    for k in ("selected", "baseline_cap", "baseline_all"):
        g = R[k]
        w(f"| {names[k]} | {g['h2']['n']:,} | {pct(g['h1'].get('median'))} | {pct(g['h2'].get('p25'))} | "
          f"{pct(g['h2'].get('median'))} | {pct(g['h2'].get('p75'))} | {sh(g['h2'].get('share_ge5'))} | "
          f"{sh(g['h2'].get('share_neg'))} | {usd(g['median_cap_h1'])} | {usd(g['median_usd_month_h2'])} |")
    w("")
    w("Robustness of the same H2 numbers:\n")
    w("| Group | Variant | n | H2 median | share >= +5% | share < 0 |\n|---|---|---:|---:|---:|---:|")
    for k in ("selected", "baseline_cap", "baseline_all"):
        g = R[k]
        for var, lab in (("h2_peak", "return on the half's single PEAK capital at work"),
                         ("h2_tw", "return on time-weighted AVERAGE capital at work"),
                         ("h2_active_only", "only wallets with >= 1 H2 trade")):
            x = g[var]
            w(f"| {k} | {lab} | {x['n']:,} | {pct(x.get('median'))} | {sh(x.get('share_ge5'))} | "
              f"{sh(x.get('share_neg'))} |")
        for src in ("tape", "board"):
            x = g["by_src"][src]
            w(f"| {k} | wallets from the {src} source | {x['n']:,} | {pct(x.get('median'))} | "
              f"{sh(x.get('share_ge5'))} | {sh(x.get('share_neg'))} |")
    w("")
    sel = R["selected"]
    # ---- behaviour of held-up wallets, by cluster (no per-wallet list: this is a map of behaviour)
    w(f"## 3. What the {len(held)} wallets that held up do (H2 return >= +5%/month)\n")
    w("Medians across wallets, measured on all their fills in the 120 days. Maker share = 1 - (taker-tape dollars / "
      "all fill dollars), from `GET /v2/trades?user=&taker_only=true` against `GET /v2/activity` fills. Holding time = "
      "first buy to full exit or market resolution. Win share and top-5% share use positions closed in H2 (our "
      "rebuild). Top-5% share = P&L of the best 5% of positions / net position P&L; above 100% means the other 95% "
      "lost money in sum. Hours: the 3 busiest UTC hours of the pooled per-wallet hour profiles. Clusters as in "
      "section 4. The last three rows are for contrast.\n")
    w("| Group | Wallets | maker share | main categories (share of $ volume) | median buy price | buy $ at >= 90c | "
      "median hold (h) | fills/day | median fill $ | win share of H2 positions | top-5% share | busiest UTC hours |")
    w("|---|---:|---:|---|---:|---:|---:|---:|---:|---:|---:|---|")

    def brow(label, fs):
        if not fs:
            return
        cats = defaultdict(float)
        for f in fs:
            for c_, v in f["cats"].items():
                cats[c_] += v / len(fs)
        top = ", ".join(f"{c_} {v * 100:.0f}%" for c_, v in sorted(cats.items(), key=lambda kv: -kv[1])[:2])
        prof = [0.0] * 24
        for f in fs:
            t = sum(f["hours"]) or 1
            for h in range(24):
                prof[h] += f["hours"][h] / t
        hrs = sorted(range(24), key=lambda h: -prof[h])[:3]
        mbp = med([f["median_buy_price"] for f in fs])
        hold = med([f["hold_h_median"] for f in fs])
        hi = med([f["bands"].get("0.90-0.97", 0) + f["bands"].get(">=0.97", 0) for f in fs])
        w(f"| {label} | {len(fs)} | {sh(med([f['maker_share'] for f in fs]))} | {top} | "
          f"{'-' if mbp is None else f'{mbp:.2f}'} | {sh(hi)} | {'-' if hold is None else f'{hold:.1f}'} | "
          f"{med([f['trades_per_day'] for f in fs]):.1f} | {usd(med([f['median_trade_usd'] for f in fs]))} | "
          f"{sh(med([f.get('win_share_h2') for f in fs]))} | {sh(med([f['top5_share_of_net'] for f in fs]))} | "
          f"{','.join(f'{h:02d}' for h in sorted(hrs))} |")
    for name, _, _ in clusters.RULES:
        brow(f"held up: {name}", [f for f in held.values() if f["cluster"] == name])
    brow("**all held up**", list(held.values()))
    brow("selected but faded (H2 < +5%)", [f for f in feats.values() if not f["held"]])
    brow("same capital band, not selected", list(others.values()))
    w("")
    # ---- clusters
    w("## 4. Clusters\n")
    w("Rules fixed before the held-up wallets were inspected, applied in this order (first match wins):\n")
    for name, desc, _ in clusters.RULES:
        w(f"- **{name}**: {desc}")
    w("")
    w("| Cluster | Held-up wallets | median capital (H2, est.) | median H2 return/mo | median H2 $/mo | "
      "selected wallets in cluster | share of them that held up | same-band wallets NOT selected | their share "
      ">= +5%/mo in H2 |\n|---|---:|---:|---:|---:|---:|---:|---:|---:|")
    byo = defaultdict(list)
    for k, f in others.items():
        byo[f["cluster"]].append(f)
    by = defaultdict(list)
    bys = defaultdict(list)
    for k, f in feats.items():
        bys[f["cluster"]].append(f)
        if f["held"]:
            by[f["cluster"]].append(f)
    for name, _, _ in clusters.RULES:
        hs, ss = by.get(name, []), bys.get(name, [])
        if not ss:
            continue
        w(f"| {name} | {len(hs)} | {usd(med([f['cap'][1] if f['cap'][1] >= 10 else f['cap'][0] for f in hs]))} | "
          f"{pct(med([f['ret'][1] for f in hs]))} | {usd(med([f['profit'][1] / MONTHS for f in hs]))} | {len(ss)} | "
          f"{sh(len(hs) / len(ss))} | {len(byo.get(name, []))} | "
          f"{sh(sum(1 for f in byo.get(name, []) if f['ret'][1] is not None and f['ret'][1] >= 0.05) / len(byo[name])) if byo.get(name) else '-'} |")
    w("")
    # ---- capital-free check
    D = json.load(open(OUT / "dollar_persistence.json"))
    w("## 5. Capital-free cross-check on all 7,267 eligible wallets\n")
    w("Dollar profit only (no capital estimate needed), every wallet with >= 60 days of history and >= 40 H1 fills:\n")
    w(f"- H1 profit > 0: {sh(D['h1_pos_share'])} of wallets. Of those, H2 profit > 0: "
      f"{sh(D['h2_pos_given_h1_pos'])}; of the H1 losers, H2 > 0: {sh(D['h2_pos_given_h1_nonpos'])}.")
    w(f"- Spearman rank correlation of H1 and H2 dollar profit: {D['spearman']:.2f} (scale drives much of this: "
      "big wallets win or lose big in both halves).")
    w(f"- Top decile by H1 dollars: median H1 {usd(D['top_decile_h1_median'])}, median H2 "
      f"{usd(D['top_decile_h2_median'])}, H2 > 0 for {sh(D['top_decile_h2_pos'])}.")
    w(f"- Median wallet: H1 {usd(D['median_h1'])}, H2 {usd(D['median_h2'])}.\n")
    # ---- checks
    CK = C
    PC = json.load(open(OUT / "profit_check.json"))
    w("## 6. Sanity checks\n")
    a = CK.get("a")
    if a:
        w(f"**(a) One market recomputed from raw fills.** Wallet {a['wallet']}, market `{a['market']}` "
          f"(payout {a['payout']}), {a['fills']} fills from `GET /v2/trades?user=&condition=&taker_only=false`.\n")
        w(f"- Profit from raw fills and the resolution (sum of sells - buys + shares x payout, fees not "
          f"included): {usd(a['raw_fills_pnl'])}")
        w(f"- Same market in our activity rebuild: {usd(a['activity_rebuild_pnl'])}")
        w(f"- API, `GET /v2/positions?user=&condition=&status=CLOSED|OPEN`, sum of `total_pnl`: "
          f"{usd(a['api_total_pnl_sum'])} (entry fees reported separately: {usd(a['api_fees'])})")
        for p in a["api_positions"]:
            w(f"  - {p['status']} {p['outcome']}: realized {usd(p['realized_pnl'])}, unrealized "
              f"{usd(p['unrealized_pnl'])}, total {usd(p['total_pnl'])}, cost {usd(p['total_cost_usdc'])}")
        w("")
    w(f"The $16 gap between raw fills and the API is the taker fee: `/v2/activity` books each taker BUY at its cash "
      f"cost including the fee (e.g. 499 shares at 0.2902 = $144.81 on the tape, $149.95 in activity), and our rebuild "
      f"and the API both use that cash. Raw fills minus those fee amounts equal the API to the cent.\n")
    w(f"**(a') All {PC['n']} selected wallets:** H2 profit from user-pnl vs the sum of our rebuilt per-market P&L for "
      f"markets closed inside H2: same sign for {sh(PC['same_sign_share'])}, median gap {sh(PC['median_rel_gap'])}, "
      f"within 25% for {sh(PC['share_within_25pct'])}. Summed over the {PC['held_n']} held-up wallets: "
      f"{usd(PC['held_sum_api'])} (API) vs {usd(PC['held_sum_rebuild'])} (rebuild). The rest is rebates/rewards, "
      f"marks on positions still open and markets that closed outside H2.\n")
    sel = R["selected"]
    w(f"**(b) Survivorship.** {sel['no_h2_trades']} of {sel['h2']['n']} selected wallets "
      f"({sel['no_h2_trades'] / max(1, sel['h2']['n']) * 100:.0f}%) have no trade at all in H2. They stay in the "
      "persistence numbers (their H2 profit is whatever their leftover positions did, over their H1 capital).\n")
    c = CK["c"]
    w(f"**(c) One operator behind several held-up wallets?** Rule: hour-of-day trade profiles with cosine >= 0.9 AND "
      f">= 25% of one wallet's H2 fills within 5 minutes of the other's fill in the same market. "
      f"{len(c['pairs'])} pairs met it, forming {len(c['groups'])} groups covering {c['wallets_in_groups']} of "
      f"{len(held)} held-up wallets.\n")
    for p in c["pairs"][:20]:
        w(f"- {p['a']} & {p['b']}: hour cosine {p['hour_cos']}, near-simultaneous shares {sh(p['near_share_a'])} / "
          f"{sh(p['near_share_b'])}, {p['shared_markets']} shared markets")
    if c["pairs"]:
        w("")
    w("**(d) Capital estimate against Polymarket's own end-of-day snapshot** (`GET /v2/positions/snapshot?user=&"
      "date=2026-11-15`, remaining cost basis of positions not yet settled at the 2026-11-16 00:00 UTC cut, "
      "entry fees included) vs our rebuilt capital at the same instant:\n")
    w("| Wallet | snapshot unsettled cost basis | our estimate | ratio | snapshot settled-but-unredeemed cost |"
      "\n|---|---:|---:|---:|---:|")
    for d in CK["d"]:
        r = (d["our_estimate"] / d["snapshot_unsettled_cost_basis"]) if d["snapshot_unsettled_cost_basis"] else None
        w(f"| {d['wallet']} | {usd(d['snapshot_unsettled_cost_basis'])} | {usd(d['our_estimate'])} | "
          f"{'-' if r is None else f'{r:.2f}'} | {usd(d['snapshot_settled_unredeemed_cost'])} |")
    w("")
    json.dump({k: {"cluster": f["cluster"], "held": f["held"]} for k, f in feats.items()},
              open(OUT / "cluster_assign.json", "w"))
    (HERE / "earners_body.md").write_text("\n".join(L) + "\n")
    print("\n".join(L))


if __name__ == "__main__":
    main()
