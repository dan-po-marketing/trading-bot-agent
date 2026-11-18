# E2 folder

The experiment here is **E2: end-game favourites on Polymarket** (map family E). See `protocol.md`.

**The slug `funding-spread` is a leftover.** On 2026-11-18 the director created this folder to run feasibility checks for family I (cross-venue funding spreads) before choosing E2's family. Those checks ruled family I out:
- `dev/feasibility.py`: the top-30 coins on OKX, Gate and Hyperliquid. Even perfect next-day foresight grossed about 1.5% a month on notional, before costs.
- `dev/feasibility_wide.py`: 57 coins. The best threshold book made +1.2% a month with t 1.42, and was below 0 without its best coin.

The director's role cannot rename folders: its Bash is limited to `lab/tick.py` commands. Nothing in `exp.py` depends on the folder name, so a rename by hand is safe at any time.

`dev/` also holds the director's audit probes for E1 (2026-11-18) and the data probes behind E2's design. None of them counts toward any bar.
