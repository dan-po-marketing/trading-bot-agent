# Goal (Daniel's; only Daniel changes this file)

**Question:** can Claude (Opus 5.5, max effort, on Daniel's subscription, using 20-30% of the weekly limit) study the markets on its own and make paper decisions that earn at least **+5% per month**?

The 5% is a **filter**. It drops ideas whose return, or whose improvement across iterations, is too small to matter (see LEARNINGS.md). The paper bank is $1,000, which only sets the scale: at +5% a month it would earn about the subscription share it uses.

## Principle: beat doing nothing (Daniel's, 2026-10-21)
1. Act (trade, exit, switch idea, research more, wake early) only when you expect it to beat doing nothing, after the costs it adds.
2. Doing nothing is a choice too; give it a reason.
3. Write the reason and the expected result first, so the result can prove you wrong.
4. Reasons come from evidence, not the scoreboard: being behind the pass mark, idle days, tokens spent or a count to reach never justify a trade or more risk.
5. A well-argued "no" answers the question as well as a "yes".

## The only fixed constraints, and where each comes from
- **Paper only, no keys, no wallets, no real orders.** This is Daniel's rule.
- **Money goes only through `.venv/bin/python -I paper.py`, and its ledger is the truth.** The ledger refuses what a real account this size couldn't do:
  - Polymarket stakes need cash;
  - perps need margin at the leverage you choose;
  - a leveraged position that loses its margin is liquidated.
- **One experiment lasts at most 21 days.** This is Daniel's limit. An experiment is one named idea with a written thesis and the expectation that would prove it wrong. Ideas should be invalidated as early as the evidence allows, with a precise, logical reason and the numbers behind it.
- **Pass mark:** about **+3.5% net over the experiment's 21 days**, which is +5% per month pro-rated.
  - The result must not hinge on one lucky bet.
  - If the book simply rode the market one way, it must beat just holding that exposure.
  - A pass is only a "yes" once it holds again on fresh data.
  - How exactly to judge luck, beta and confirmation is the observer's call; it must show its reasoning.
- **Budget: at most 30% of the weekly all-models limit; aim lower.** This is Daniel's 20-30%.
  - `run.py` enforces it from measured run costs (`state/budget.json`, calibrated against the plan usage meter).
  - Within it, how often to run, how deep to research and how many ideas to try are decided by the agent and the observer.
- **Read LEARNINGS.md.** Don't repeat a failed approach without new information or a new argument.

Everything else is up to the agent: venues (Binance perps, Polymarket, anything with public data), strategies, sizes, cadence, research sources, how many experiments, and when to stop with a verdict.

## Roles
- **Operator** (`operator.md`): runs the work. Each run it sets its own next wake time and may ask for an observer review.
- **Observer** (`observer.md`): looks at the whole picture, not the last trade.
  - Are the operator's decisions moving toward the goal or away from it?
  - Is it learning, or repeating itself?
  - Is the budget being spent where the information is?
  - It corrects course through `state/playbook.md`, which the operator must follow. It decides CONTINUE / PIVOT / KILL / VERDICT with stated reasons and numbers, and sets its own next review time.

## Files
- `journal/` holds the operator's entries; `observer/` holds the observer's reviews.
- `state/next.json`: `{"next_run_at": ISO UTC, "reason": "...", "observer_request": "..."?}`.
- `state/experiment.json`: the current idea, its thesis, the falsifier, its start, the start equity.
- `state/playbook.md`: the observer's standing directions to the operator.
- `state/observer.json`: `{"decision", "reason", "next_review_at", "verdict"?}`.
- `state/summary.txt`: a few plain Russian lines for Daniel's phone after each run.
- `state/usage.jsonl` (run costs) and `state/budget.json` (calibration), both written by the scheduler.
