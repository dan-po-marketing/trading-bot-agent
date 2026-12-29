"""Exploration after the verdict: summary of work/positions.json (written by `screen.py sim`).

    .venv/bin/python -I lab/tick.py --run screens 2026-12-29-pm-stock-touch/probe_summary.py

Prints, overall and by side: positions, share won, mean fill price a share (cost without fee ÷ shares), mean model
probability of the side, mean decision midpoint of the side, P&L a dollar staked. Writes nothing."""
from __future__ import annotations

from collections import defaultdict

from lab import common as c

HERE = c.ROOT / "screens" / "2026-12-29-pm-stock-touch"


def main() -> None:
    pos = [q for q in c.read_json(HERE / "work" / "positions.json", []) if q.get("payout") is not None]
    groups = defaultdict(list)
    for q in pos:
        groups["all"].append(q)
        groups[q["side"]].append(q)
        groups[q["side"] + "_" + q["direction"]].append(q)
    for k, qs in sorted(groups.items()):
        sh = sum(q["shares"] for q in qs)
        won = sum(1 for q in qs if q["payout"] >= 0.99)
        fill = sum(q["gross"] for q in qs) / sh
        pm = sum((q["p_touch"] if q["side"] == "YES" else 1 - q["p_touch"]) for q in qs) / len(qs)
        mids = [(q["dec_mid"] if q["side"] == "YES" else 1 - q["dec_mid"]) for q in qs if q["dec_mid"] is not None]
        cost = sum(q["cost"] for q in qs)
        pnl = sum(q["pnl"] for q in qs)
        print(f"{k}: n {len(qs)} won {won} ({100 * won / len(qs):.1f}%) mean fill {fill:.4f} model {pm:.4f} "
              f"mid {sum(mids) / max(1, len(mids)):.4f} pnl {pnl:.2f} per $ {pnl / cost:.4f} staked {cost:.2f}")


if __name__ == "__main__":
    main()
