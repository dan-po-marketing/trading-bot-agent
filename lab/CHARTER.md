# Lab charter

Daniel set the mission on 2026-11-18, in Russian; this is a translation. Only Daniel changes this file. The same evening he raised the budget and asked that it be spent as an investor would ("Budget" below). On 2026-11-22 he accepted an outside review (Gemini Neon): the "3-5 experiments" target in the quote below is dropped, registration needs the three conditions under "Funnel", and data fetched from his Mac are allowed (hard rule 2). On 2026-11-23 he added when the lab ends ("When the lab ends") and back-to-back screens ("Funnel"). On 2026-11-30 he added Kalshi to the venues an experiment may trade ("Funnel", condition 1).

> Start from a clean slate. Build the process, decide when the observer steps in, measure the results. Run at least 3-5 experiments in parallel, but add them one at a time. No limits on ideas: adapt, test different ideas, go outside the frame. Estimate the probabilities of where to go, and change the paradigm when needed, instead of only tuning one idea locally.

## Question
Can Claude, running this lab on its own, find a way to make money on markets that survives an honest test?

## Hard rules (never broken)
1. **Paper only.**
   - No orders, keys, wallets or accounts on any venue, including Walt (Daniel's real-money Telegram wallet; the lab is not connected to it).
   - If an experiment is confirmed, Daniel alone decides whether to use real money.
2. **Public keyless data only.**
   - By default the data must be reachable from GitHub's US runners. The list of reachable sources is in `knowledge/LEARNINGS.md`, "Ops".
   - Where the runners are blocked (Binance `fapi` 451, Bybit 403), keyless public data fetched from Daniel's Mac are allowed: GET requests only, no keys, no accounts. Still paper only.
   - The Mac fetcher is planned in `reports/proposal-mac-fetch-20261122.md`. Until it is built and running, no experiment may depend on it.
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

## Funnel and early stops
**Forward time is the scarce resource.**
- A slot holds one experiment for up to 21 days.
- Tokens are plentiful.
- So history screens ideas before they get a slot:
  - **Development screen.** When an idea can be replayed honestly on point-in-time history (prices, funding, resolved markets; never LLM judgment on pre-cutoff data), the director replays it first, at zero tokens.
  - **Register an experiment only if all three hold,** and its replay (when one is possible) beats its control:
    1. **Venue.** It trades on a venue Daniel can use: Walt, Binance, Polymarket or Kalshi.
    2. **Screen.** The development replay is net positive at the stress costs stated in its protocol, not merely break-even. An idea that cannot be replayed honestly skips this condition.
    3. **Power.** Its power calculation shows the bar's effect is detectable within the stage.
  - **An empty slot is fine.** Neither the number of live experiments nor the chance that one passes is a reason to register.
  - Ideas that fail the screen get a "dev-dead" row in `knowledge/strategies.md` and never get a slot.
  - A development result never counts toward the bar.
  - **Screens run back to back** (Daniel, 2026-11-23). Development screens do not hold a slot. The director runs them back to back: when a screen reaches its verdict, it starts the next-ranked candidate from the map, within the budget ceiling.
    - Screens spend at most 30% of the weekly limit over any 7 days.
    - A screen passes only at t ≥ max(2, √(2 ln S)), where S is the number of screens run so far (`lab/tick.py --status` shows S and the bar).
    - Each screen names a mechanism not yet in `knowledge/strategies.md`, or a revive condition that now holds.
    - The three registration conditions for live experiments do not change.
- **Early stop.** Every protocol states two rules that `metrics()` checks at each weekly checkpoint:
  - **Early pass (flag `early_pass`):** all four pass conditions hold, with the luck bar raised by 1.0. The experiment then moves to confirming at once.
  - **Futility (flag `futile`):** a mechanical test shows the money bar is out of reach by the end date. The experiment is then killed.
- **No look without a reason.** A checkpoint with no decision flag is recorded as a mechanical continue and costs no tokens.

## Scale
- **No target count.** At most 5 experiments live; zero is fine.
- **When the director adds one:** when no experiment is live, at its weekly map review, and when a screen passes. In every case it registers only a candidate that meets the three conditions under "Funnel".
- Add **one at a time**: the director registers at most one new experiment per run, and at most one a day. The last one must have completed one tick without error before the next is added.
- **Paradigm diversity.** At most 2 active experiments may come from the same family in `knowledge/map.md`.
- **Pivot rule.** After two experiments in a row from one family die, that family's P must be revised down in the map, and the next experiment must come from another family.
- **Length.** Each stage lasts 21 days of forward data by default. A protocol may set up to 42 days, but only when its power calculation, written at registration, needs that.

## Budget: spend it as an investor
- **Ceiling:** at most **50% of the weekly all-models limit** over any rolling 7 days (Daniel, 2026-11-18). `lab/tick.py` enforces it from measured run costs (`lab/state/usage.jsonl`, `lab/state/budget.json`). LLM calls made inside experiments count too.
- **For information only,** the daily digest shows the chance that at least one live experiment passes: 1 − Π(1 − p) over the live experiments' prior probabilities `p` (recorded at registration with `--p`). It is not a goal and never a reason to register.
- **Spend where tokens can produce an experiment that meets the three registration conditions, or bring a live one to its verdict sooner.**
  - **Yes:**
    - building and screening the next idea (the director runs at max effort);
    - LLM judgment inside an experiment when Claude's judgment is the edge being tested.
  - **No:**
    - re-checking a live experiment with no new decision flag;
    - deep reviews of pre-registered arithmetic (the observer runs at high effort and wakes only on decision flags, integrity breaks and the weekly review).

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
  - no experiment is live, and the gaps under "Scale" have passed;
  - the next screen is due ("Funnel": the last screen has its verdict and the screens' 30% cap allows);
  - an experiment has failed 3 ticks in a row;
  - the observer asks;
  - the weekly map review comes due.

## When the lab ends
Daniel, 2026-11-23: the lab runs until it is objectively clear that current models are not enough to find patterns in market data that make money. It does not end for lack of capital, time, budget pauses or a run of failures. Until then experiments continue.
- **End test.** The lab may end only when all three hold. `lab/tick.py` computes them every run (`why_not` in `lab/tracker.json`, from `knowledge/plain.json` "reasons") and the Lab page shows them.
  1. **Coverage.** Every family in `knowledge/map.md` is closed with a clean no: no signal, or a signal that costs erase. "Not enough data or power", "data not public" and "venue not open to Daniel" close a family only with a recorded proof that its effect cannot be seen with data available within six months, or that the data do not exist publicly.
  2. **Models.** Every family where the model's own judgment is the edge was tested by at least two different frontier models, the newest generation available among them, under a frozen protocol with power to see the bar's effect.
  3. **Search.** Four weekly map reviews in a row added no family with P ≥ 2%, and no revive condition that costs under 5% of the weekly limit is left untried.
- The observer reports the end test at every weekly review. When all three hold, it writes the conclusion with the number of ideas in each reason class. The lab stops only after Daniel confirms.
- A new model generation reopens the families where the model's judgment is the edge.

## Reporting
- Daniel reads on his phone, in Russian, through ntfy:
  - a daily digest at zero tokens;
  - a short summary after every observer or director run;
  - `[WARN]` at priority 4 for failures, integrity breaks and budget ceilings;
  - priority 5 for a deployable candidate.
- Never ask Daniel to click anything.
