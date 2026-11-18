# Goal (Daniel's; only Daniel changes this file)

**Question:** can Claude (Opus 5.5, max effort, on Daniel's subscription, using 20-30% of the weekly limit) study the markets on its own and make paper decisions that earn at least **+5% per month**?

The 5% is a **filter**. It drops ideas whose return, or whose improvement across iterations, is too small to matter (see LEARNINGS.md). The paper bank is $1,000, which only sets the scale: at +5% a month it would earn about the subscription share it uses.

## Principles (Daniel's, 2026-10-21; from a 5-round debate)
1. **Beat doing nothing.** Act, or deliberately do nothing, only when that should beat doing nothing after costs. Write the reason and the expected result first, from evidence, never from pace, idle days or tokens.
2. **Start from the price.** Depart from it only on evidence fetched in this run. Name what the price misses and why those able to correct it have not, and write what the price should do, by when. Your memory is older than any price.
3. **Forecast before you look.** Log your probability with `paper.py forecast` before you see the price; the ledger records the price and horizon itself, append-only. Skill is whether your gap to the price comes true, net of market moves and costs, pooled over all ideas, dead ones included (`paper.py score`).
4. **Know what you are paid for: knowing, or bearing risk.** At entry, write the rare bad outcome that repays any premium you collect. Judge net results only over windows that could have contained it.
5. **Size so the bank survives if your best results were luck.**
   - Forecast stakes grow only with skill measured by `paper.py score`.
   - Structural stakes are bounded by the written worst case.
   - Positions that share an underlying asset or a resolution event count as one.
6. **Every edge dies.** At entry, write who pays you, and the fetched signal and the result range that would show they have stopped. Exit at whichever comes first.

## The only fixed constraints, and where each comes from
- **Paper only, no keys, no wallets, no real orders.** This is Daniel's rule.
- **Money goes only through `.venv/bin/python -I paper.py`, and its ledger is the truth.** The ledger refuses what a real account this size couldn't do:
  - Polymarket stakes need cash;
  - perps need margin at the leverage you choose;
  - a leveraged position that loses its margin is liquidated.
- **One experiment lasts at most 21 days.** This is Daniel's limit. An experiment is one named idea with a written thesis and the expectation that would prove it wrong. Ideas should be invalidated as early as the evidence allows, with a precise, logical reason and the numbers behind it.
- **Several ideas may run at once** (Daniel, 2026-10-22). This rule has three parts:
  - **Register first.** Each idea is written in `state/experiment.json` before its first forecast or position, and every forecast and position carries its id (`paper.py ... --idea`).
  - **Prefer quick questions.** Learning is limited by the number of resolved outcomes, not the number of ideas, so prefer questions that resolve within days.
  - **Correct for luck.** The more ideas are tried, the likelier one looks good by luck. Before seeing an idea's result, the observer counts every idea tried since 2026-10-20 (dead ones included) and raises the bar for the best one accordingly (LEARNINGS.md method rule 4).
- **Pass mark:** about **+3.5% net over the experiment's 21 days**, which is +5% per month pro-rated.
  - The result must not hinge on one lucky bet.
  - If the book simply rode the market one way, it must beat just holding that exposure.
  - A pass is only a "yes" once it holds again on fresh data.
  - How exactly to judge luck, beta and confirmation is the observer's call; it must show its reasoning. With several ideas, it also states, before results, how each idea's net result is measured against this mark.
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
- `state/experiment.json`: `{"ideas": [...]}`, one entry per idea, with these fields:
  - `id` (E1, E2, …), `name`, `thesis`, `falsified_if`;
  - `start`, `day21` (start + 21 days), `start_equity`;
  - `status`: `active`, `killed` or `done`.
- `state/playbook.md`: the observer's standing directions to the operator.
- `state/observer.json`: `{"decision", "reason", "next_review_at", "verdict"?}`.
- `state/summary.txt`: a few plain Russian lines for Daniel's phone after each run.
- `state/usage.jsonl` (run costs) and `state/budget.json` (calibration), both written by the scheduler.
