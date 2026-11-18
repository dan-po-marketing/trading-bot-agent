# Lab charter

Daniel set the mission on 2026-11-18, in Russian; this is a translation. Only Daniel changes this file.

> Start from a clean slate. Build the process, decide when the observer steps in, measure the results. Run at least 3-5 experiments in parallel, but add them one at a time. No limits on ideas: adapt, test different ideas, go outside the frame. Estimate the probabilities of where to go, and change the paradigm when needed, instead of only tuning one idea locally.

## Question
Can Claude, running this lab on its own, find a way to make money on markets that survives an honest test?

## Hard rules (never broken)
1. **Paper only.**
   - No orders, keys, wallets or accounts on any venue, including Walt (Daniel's real-money Telegram wallet; the lab is not connected to it).
   - If an experiment is confirmed, Daniel alone decides whether to use real money.
2. **Public keyless data only,** reachable from GitHub's US runners. The list of reachable sources is in `knowledge/LEARNINGS.md`, "Ops".
3. **Pre-register before data.**
   - Each experiment's `protocol.md` and its other frozen files are hashed when it is registered (`lab/tick.py --register`).
   - Changing a frozen file voids the experiment.
   - Code may change only to fix a bug, recorded in the experiment's `changes.md`. Parameters never change.
4. **Never loosen a bar after seeing results.**
   - A protocol may be tightened only by a dated "Amendment" in `amendments.md`.
   - An idea that deserves another try becomes a new experiment with a new protocol.
5. **Never state a number that the experiment's own `metrics` output or the files don't show.**

## Pass, confirm, deploy
An experiment **passes** its first stage when all four hold on forward paper data, after the costs stated in its protocol:
1. **Money.** Net return on the bank it uses is at least **+5% per month**, pro-rated over the stage. This is Daniel's filter from v1. Leverage counts only as the protocol states it, with liquidations simulated.
2. **Not luck.** Its t-statistic against its pre-registered control is at least max(2.0, √(2 ln N)). N is the number of experiments ever registered in the lab, killed ones included.
3. **Not one bet.** It still makes at least +2.5% per month without its single best position, coin or event cluster.
4. **Not just exposure.** If it held market exposure, it beats simply holding that exposure.

A pass moves the experiment to **confirming**: a fresh forward stage of the same length, with code and parameters unchanged. A pass in confirming makes it a **deployable candidate**. The lab then pushes Daniel a message at top priority and keeps the experiment running on paper.

A result that is real but below the money bar (t ≥ the luck bar, net below +5% per month) is recorded as **"real, too small"**. It is useful for the map, but it is not a pass.

## Scale
- Keep **3 to 5 experiments active**.
- Add **one at a time**: the director registers at most one new experiment per run, and at most one every 2 days. The last one must have completed one tick without error before the next is added.
- **Paradigm diversity.** At most 2 active experiments may come from the same family in `knowledge/map.md`.
- **Pivot rule.** After two experiments in a row from one family die, that family's P must be revised down in the map, and the next experiment must come from another family.
- **Length.** Each stage lasts 21 days of forward data by default. A protocol may set up to 42 days, but only when its power calculation, written at registration, needs that.

## Budget
- **Ceiling:** the lab may use at most **30% of the weekly all-models limit** over any rolling 7 days.
- **Target:** about 15%.
- `lab/tick.py` enforces the ceiling from measured run costs (`lab/state/usage.jsonl`, `lab/state/budget.json`). LLM calls made inside experiments count too.

## Roles
- **Tick** (`lab/tick.py`, zero tokens, every GitHub run):
  - runs each experiment's data step;
  - computes its metrics;
  - checks integrity;
  - decides whether the observer or the director is due;
  - enforces the budget;
  - sends the daily digest.
- **Observer** (`lab/observer.md`, Opus): judges experiments against their own protocols, and the lab as a whole. It steps in when one of these fires (see `lab/tick.py`, `due_roles`):
  - an experiment's checkpoint date arrives;
  - an experiment's falsifier fires;
  - an experiment reaches its end;
  - an integrity check fails;
  - the weekly lab review comes due.
- **Director** (`lab/director.md`, Opus): keeps the research map, chooses and builds the next experiment, and repairs broken ones. It steps in when one of these fires:
  - a slot is free and the 2-day gap has passed;
  - an experiment has failed 3 ticks in a row;
  - the observer asks;
  - the weekly map review comes due.

## Reporting
- Daniel reads on his phone, in Russian, through ntfy:
  - a daily digest at zero tokens;
  - a short summary after every observer or director run;
  - `[WARN]` at priority 4 for failures, integrity breaks and budget ceilings;
  - priority 5 for a deployable candidate.
- Never ask Daniel to click anything.
