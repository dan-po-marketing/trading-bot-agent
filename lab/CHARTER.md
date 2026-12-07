# Lab charter

Daniel set the mission on 2026-11-18, in Russian; this is a translation. Only Daniel changes this file. The same evening he raised the budget and asked that it be spent as an investor would ("Budget" below). On 2026-11-22 he accepted an outside review (Gemini Neon): the "3-5 experiments" target in the quote below is dropped, registration needs the three conditions under "Funnel", and data fetched from his Mac are allowed (hard rule 2). On 2026-11-23 he added when the lab ends ("When the lab ends") and back-to-back screens ("Funnel"). On 2026-11-30 he added Kalshi to the venues an experiment may trade ("Funnel", condition 1). On 2026-12-01, after a review of the lab's first 43 ideas (`knowledge/reviews/2026-12-01-review.md`), he told the Claude session that wrote it: «реализуй то что считаешь нужным. Ты ведешь проект» (implement what you find necessary; you lead the project). Acting on that, the session changed the stage length ("Scale"), added frozen screens and the executable-price rule ("Funnel"), allowed the order-book recorder (hard rule 2), and added the dated answer ("When the lab ends"). No pass condition was loosened. The same day he removed the budget ceilings: «Лимиты отслеживай, но сними любые ограничения» ("Budget"). On 2026-12-04 he said that the +5% a month return is not up for discussion and that everything else is the lead's to decide; the same Claude session then fixed how the bank is set ("Pass", condition 1) and added the closing of families by arithmetic and the book ("Funnel"). Later on 2026-12-04, to a new lead session, he wrote: «мы поднимаем планку до 20%/mo» and «наш hard дедлайн - 1 месяц от сегодняшнего дня» (we raise the bar to 20% a month; our hard deadline is one month from today). That session raised the money bar for everything registered from then on ("Pass", conditions 1 and 3; "Funnel", closed by arithmetic) and added the deadline answer on 2027-01-04 ("When the lab ends"). Both changes tighten; nothing was loosened. The same day he answered the lead's list of other limits: more runs («запускай сколько хочешь»), more experiments at once («можешь сколько хочешь»), multi-agent runs («можешь делать»), a Kalshi account («могу»), and the proof rules («делай как считаешь нужным»). The lead kept every proof rule and widened only the pacing rules under "Scale" and the screen spacing under "Funnel".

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
   - The lab's order-book recorder (added 2026-12-01; `cloud/bookrec/`, a Cloudflare Worker in Daniel's account) reads the same public keyless endpoints every 5 minutes and stores what it saw. Its record, read with `lab/books.py`, counts as public keyless data. It runs forward only, from the day a set of markets is added. Still paper only.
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
1. **Money.** Net return on the bank it uses is at least **+20% per month**, pro-rated over the stage (Daniel, 2026-12-04; it was +5%, his filter from v1). Leverage counts only as the protocol states it, with liquidations simulated.
   - **Experiments frozen under the old bar.** E4 was registered on 2026-12-03 with +5% a month in its frozen protocol, and a frozen file never changes. Its flags still follow its protocol. A result of E4 that meets its own bar and is under +20% a month is recorded as "real, too small", not as a pass.
   - **The bank is fixed before the stage, and is no larger than the rule needs** (added 2026-12-04). The bank is the cap that the frozen protocol sets on the capital at work at one moment: 15 open positions of $25 make a bank of $375. A signal that does not fit under the cap is skipped. The stake behind the cap may not exceed the size the recorded quotes held in the rule's screen or measurement. Until 2026-12-03 every protocol used $1,000 whatever the rule needed. That understated the percent of a rule that left most of it idle, and it overstated the dollars of a rule whose stake was larger than the quotes.
   - **Dollars beside the percent** (added 2026-12-04). Every verdict states the profit in dollars a month next to the percent, and the largest stake the recorded quotes absorbed.
2. **Not luck.** Its t-statistic against its pre-registered control is at least max(2.0, √(2 ln N)). N is the number of experiments ever registered in the lab, killed ones included.
3. **Not one bet.** It still makes at least +10% per month (half the money bar; +2.5% until 2026-12-04) without its single best position, coin or event cluster.
4. **Not just exposure.** If it held market exposure, it beats simply holding that exposure.

A pass moves the experiment to **confirming**: a fresh forward stage of the same length, with code and parameters unchanged. A pass in confirming makes it a **deployable candidate**. The lab then pushes Daniel a message at top priority and keeps the experiment running on paper.

A result that is real but below the money bar (t ≥ the luck bar, net below +20% per month) is recorded as **"real, too small"**. It is useful for the map, but it is not a pass.

## Funnel and early stops
**Forward time is the scarce resource.**
- A slot holds one experiment for one stage: 21 to 180 days ("Scale", Length).
- Tokens are plentiful.
- So history screens ideas before they get a slot:
  - **Development screen.** When an idea can be replayed honestly on point-in-time history (prices, funding, resolved markets; never LLM judgment on pre-cutoff data), the director replays it first, at zero tokens.
  - **Register an experiment only if all three hold,** and its replay (when one is possible) beats its control:
    1. **Venue.** It trades on a venue Daniel can use: Walt, Binance, Polymarket or Kalshi. On 2026-12-04 Daniel confirmed that he can open a Kalshi account.
    2. **Screen.** The development replay is net positive at the stress costs stated in its protocol, not merely break-even. An idea that cannot be replayed honestly skips this condition.
    3. **Power.** Its power calculation shows the bar's effect is detectable within the stage.
  - **An empty slot is fine.** Neither the number of live experiments nor the chance that one passes is a reason to register.
  - Ideas that fail the screen get a "dev-dead" row in `knowledge/strategies.md` and never get a slot.
  - A development result never counts toward the bar.
  - **Screens run back to back** (Daniel, 2026-11-23). Development screens do not hold a slot. The director runs them back to back: when a screen reaches its verdict, it starts the next-ranked candidate from the map.
    - Screens have no spend ceiling since 2026-12-01 (it was 30% of the weekly limit). Two screen runs start at least 4 hours apart (6 until 2026-12-04). A lead request that names a screen and says the wait is lifted starts it at once (added 2026-12-07; the spacing is a pacing rule, not a proof rule).
    - A screen passes only at t ≥ max(2, √(2 ln S)), where S is the number of screens run so far (`lab/tick.py --status` shows S and the bar).
    - Each screen names a mechanism not yet in `knowledge/strategies.md`, or a revive condition that now holds.
    - The three registration conditions for live experiments do not change.
    - **Frozen before the data run** (added 2026-12-01). `lab/tick.py --freeze-screen` commits the screen's `PROTOCOL.md`, its gates (`gates.json`) and its scripts before any of them reads a price, a trade or an outcome; `--run screens` refuses an unfrozen or changed file. Coverage probes (`probe*.py`: counts, rules text, listing times) may run before the freeze.
    - **The harness gives the verdict** (added 2026-12-01). `lab/tick.py --screen-verdict` computes it from the frozen gates and the numbers the screen wrote. That `VERDICT.json` is the primary record: no report, row or page states another verdict or another cause.
    - **Small samples** (added 2026-12-01). A screen with fewer than 30 independent units is void. A screen that passes on fewer than 50 registers nothing until the same frozen protocol passes again on data it has not used.
- **Closed by arithmetic** (added 2026-12-04). A family's ceiling is its gain per turn × turns a month × the share of the bank at work × leverage, minus costs, all taken from the lab's own records. A family whose ceiling is under the money bar (+20% a month since 2026-12-04; +5% before) is closed without another screen. `knowledge/map.md` holds each family's arithmetic.
- **A book** (added 2026-12-04). An experiment may run several frozen rules on one shared bank; the four pass conditions then apply to its summed result. A rule joins a book only when its own screen failed no gate other than `money` and `one_bet` (the effect is real and small), or its measurement said GO.
- **Paper fills at executable prices** (added 2026-12-01). Ten screens found a gain at the midpoint that was gone at the price a taker pays. So in every experiment registered from 2026-12-01:
  - each paper fill is priced from a quote that could be traded at the decision time: a recorded bid or ask, walked for the whole stake. A midpoint or a last price is allowed only when the protocol adds a cost at least as large as the spread measured at that stake size at decision times, and cites the measurement;
  - on recorded order books the decision uses one snapshot and the fill uses the next one, at least one recording step later: the quote must survive until an order could arrive;
  - a position's stake never exceeds the size recorded at its price;
  - a resting order assumed filled (a paper maker) does not qualify.
- **Early stop.** Every protocol states two rules that `metrics()` checks at each weekly checkpoint:
  - **Early pass (flag `early_pass`):** all four pass conditions hold, with the luck bar raised by 1.0. The experiment then moves to confirming at once.
  - **Futility (flag `futile`):** a mechanical test shows the money bar is out of reach by the end date. The experiment is then killed.
- **No look without a reason.** A checkpoint with no decision flag is recorded as a mechanical continue and costs no tokens.

## Scale
- **No target count.** At most 8 experiments live (5 until 2026-12-04); zero is fine.
- **When the director adds one:** when no experiment is live, at its weekly map review, and when a screen passes. In every case it registers only a candidate that meets the three conditions under "Funnel".
- Add **one at a time**: the director registers at most one new experiment per run, and two registrations are at least 6 hours apart (one a day until 2026-12-04). The last one must have completed one tick without error before the next is added.
- **Paradigm diversity.** At most 3 active experiments (2 until 2026-12-04) may come from the same family in `knowledge/map.md`.
- **Pivot rule.** After two experiments in a row from one family die, that family's P must be revised down in the map, and the next experiment must come from another family.
- **Length** (changed 2026-12-01; it was 21 days, 42 at most). A stage lasts as long as its power calculation needs: at least 21 days of forward data, at most 180.
  - The protocol's Power section shows the arithmetic before registration: the independent units the stage will hold, and the mean and standard deviation of one unit's result at stress costs. Both come from the screen, or from a recorded measurement when the idea cannot be replayed.
  - The stage must hold at least ((luck bar + 0.84) × standard deviation ÷ mean)² units. That gives an 80% chance to reach the luck bar if the effect is real.
  - An idea that needs more than 180 days fails registration condition 3.
  - **Deadline stages** (added 2026-12-04). Until 2026-12-13 an experiment whose stage ends by 2027-01-03 may be registered with less than an 80% chance to reach the luck bar, or with that chance unknown, if its protocol states the number or says why it is unknown. This changes only how often a real effect is missed. The four pass conditions and the luck bar are unchanged.
  - Why: a 42-day stage can confirm only a strategy with a yearly Sharpe ratio above 8 (`knowledge/reviews/2026-12-01-review.md`, section 4.1).
  - Only forward data count, as before. A confirming stage has the same length as the first.

## Budget: spend it as an investor
- **No ceiling** (Daniel, 2026-12-01: «Лимиты отслеживай, но сними любые ограничения», "track the limits, but remove every restriction"). Until then the lab stopped at 50% of the weekly all-models limit over 7 days, and its screens at 30%. Now the only limits are the subscription's own: the weekly limit and the 5-hour limit.
  - `lab/tick.py` still measures every run's cost (`lab/state/usage.jsonl`, `lab/state/budget.json`). LLM calls made inside experiments count too.
  - It tells Daniel's phone when the lab's 7-day spend passes 50%, 75% and 90% of the weekly limit. These marks inform; they stop nothing.
  - A role run that hits a subscription limit fails, and the lab retries that role 3 hours later.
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
  - measures the spend and reports it (no ceiling since 2026-12-01);
  - sends the daily digest.
- **Observer** (`lab/observer.md`, Opus): judges experiments against their own protocols, and the lab as a whole. It steps in when one of these fires (see `lab/tick.py`, `due_roles`):
  - an experiment's checkpoint date arrives;
  - an experiment's falsifier fires;
  - an experiment reaches its end;
  - an integrity check fails;
  - the weekly lab review comes due.
- **Director** (`lab/director.md`, Opus): keeps the research map, chooses and builds the next experiment, and repairs broken ones. It steps in when one of these fires:
  - no experiment is live, and the gaps under "Scale" have passed;
  - the next screen is due ("Funnel": the last screen has its verdict and 6 hours have passed since the last screen run);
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
- **Deadline answer** (added 2026-12-04; Daniel: «наш hard дедлайн - 1 месяц от сегодняшнего дня»). The deadline is **2027-01-04**.
  - A first stage lasts at least 21 days ("Scale", Length), so an experiment can finish a stage by the deadline only if it is registered by **2026-12-13**. An experiment registered later is still allowed; its protocol states that its verdict comes after the deadline.
  - On 2027-01-04 the lead session, or the observer at its first run on or after that day, records the answer against the +20% a month bar, from `lab/registry.json` and the experiments' own `metrics` alone: **yes** (an experiment passed a first stage at +20% a month or more), **running** (none passed; at least one live experiment is at or above +20% a month so far, with its t-statistic and its units stated beside it), or **no so far**. The answer goes first in the summary for Daniel's phone, with the dollars a month beside every percent.
  - No rule may be loosened to change this answer: not the luck bar, not the 21-day minimum, not the executable-price rule.
  - The lab keeps running after it unless Daniel stops it.
- **Dated answer** (added 2026-12-01). Changing the rules is itself a way to fit the result, so the rules as changed on 2026-12-01 get one fixed date. At its first weekly review on or after **2027-07-01**, the observer writes the lab's answer to the charter's question as it stands that day, from `lab/registry.json` alone:
  - **yes:** at least one experiment is a deployable candidate;
  - **open:** none is, but at least one experiment has passed its first stage;
  - **no so far:** anything else.
  - The observer puts the answer first in its summary for Daniel's phone, with four counts: screens run (`lab/tick.py --status`), experiments registered, stages finished, passes.
  - The lab keeps running unless Daniel stops it; the end test above still decides the end.
  - From that day no pass condition, bar or stage rule may be loosened again. Only Daniel can reopen that.

## Reporting
- Daniel reads on his phone, in Russian, through ntfy:
  - a daily digest at zero tokens;
  - a short summary after every observer or director run;
  - `[WARN]` at priority 4 for failures, integrity breaks and the spend marks (50%, 75% and 90% of the weekly limit);
  - priority 5 for a deployable candidate.
- Never ask Daniel to click anything.
