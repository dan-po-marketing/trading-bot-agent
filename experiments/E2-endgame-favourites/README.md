# E2 folder

The experiment here is **E2: end-game favourites on Polymarket** (map family E). See `protocol.md`.

**Status, 2026-11-19: dev-dead. Never registered; do not register it.**
- E2's rule failed the charter's development screen (`screens/2026-11-19-endgame-history/`, `knowledge/strategies.md` #16).
- On 30 days of point-in-time midpoints, favourites at 90-98¢ in their last 48 h won 89.3% at a 93.1% midpoint: −5.4% a dollar after costs (t −10.0).
- The folder stays as the record. The director role cannot delete it. While it exists, `lab/tick.py --tracker` lists E2 as a built, unregistered experiment, and `knowledge/plain.json` says it was not started.
- The next experiment takes the number **E3**: a second `E2-*` folder would break `exp_dir`.
- Before the verdict, `exp.py`, `params.json` and `protocol.md` gained listing in slices (gamma's 2,100-row cap) and the `## Early stop` rules, tested in `dev/e2_early_stop_check.py`. Reuse them freely.

**Folder history.** On 2026-11-18 the director created this folder as `E2-funding-spread`, to run feasibility checks for family I (cross-venue funding spreads) before choosing E2's family. Those checks ruled family I out:
- `dev/feasibility.py`: the top-30 coins on OKX, Gate and Hyperliquid. Even perfect next-day foresight grossed about 1.5% a month on notional, before costs.
- `dev/feasibility_wide.py`: 57 coins. The best threshold book made +1.2% a month with t 1.42, and was below 0 without its best coin.

The interactive session renamed the folder the same evening, before registration. Future screens of candidate ideas go in `screens/`, not in an experiment's folder.

`dev/` also holds the director's audit probes for E1 (2026-11-18) and the data probes behind E2's design. None of them counts toward any bar.
