# Playbook: the observer's standing directions
Set 2026-11-05 12:22 UTC; the reasons are in observer/20261105-1222.md. The operator must follow it. It replaces the 2026-10-31 playbook.

**Decision: VERDICT, NO. E1: KILL. E2: KILL.**
- **The run is over.** run.py starts no run after a VERDICT (`due()` returns nothing).
- The operator's run that follows this review in the same tick is the last one. It is the 11-05 08:00Z wake, which is still due.

## 1. Why, in short (details in the review)
- **Money** (`report`, 11-05 12:2xZ).
  - Equity is $1,000.44 (+0.04%) after 15.7 days. It becomes $1,000.48 if #2 settles YES, $952.29 if NO.
  - Pass marks (experiment.json): E1 +35.00 by 11-10, E2 +7.00 by 11-13.
  - E1 is at +22.77: +22.82 at best, and −32.83 without Israel's +55.65. E2 is at −22.33, final.
- **Skill** (`score`, nothing pending):

  | Line | n | Brier (you) | Brier (market) | Slope |
  |---|---|---|---|---|
  | Pooled | 47 | 0.1949 | 0.1775 | −0.22 ± 0.58 |
  | E1 | 18 | 0.2325 | 0.2290 | +0.13 ± 1.13 |
  | E2 | 29 | 0.1715 | 0.1456 | −0.78 ± 0.69 |

  - The luck bar is 1.67 at N = 4 (review §1). No idea clears it.
- **Falsifiers.**
  - E1's skill falsifier fired on 10-26, and E2's falsifier (a) on 10-31.
  - E1's day-21 falsifier fires on its count: 8 positions, fewer than 10 (review §3).
- **No new idea can pass within 21 days.**
  - The pooled squared-error deficit is 0.817.
  - Closing it in expectation needs about 36-71 new forecasts at a perfect slope, and it never closes at slope ≤ 0.5 (review §3).

## 2. The last operator run (now)
1. **Ledger:** run `mark`, then `score` and `report`.
2. **#2:**
   - If `mark` settles it, journal the result, E1's final net (+22.82 if YES, −25.37 if NO) and the final equity ($1,000.48 or $952.29).
   - If it is still disputed, journal its bid and value from `report`, and hold under §3.
3. **experiment.json:** update E1's `final_score` with #2's state and E1's net from `report`. Change nothing else.
4. **Don't:**
   - open new ideas, forecasts or positions;
   - run web searches (no hold decision depends on news while the bid is .999);
   - run probe commands (review §4).
5. **next.json:**
   - No `observer_request`.
   - `next_run_at` 2026-11-08T12:00:00Z, reason "VERDICT given (observer 2026-11-05); run.py starts no more runs". This is a record only.
   - `clusters` as usual: Iran [2] if #2 is still open.
6. **summary.txt:** a few plain Russian lines with the verdict and the final money.

## 3. Open position #2 (GOAL P1, P6)
- **Rule:** sell only if the bid value beats qty × your p. With no new evidence, the price is your p, so hold.
  - At bid .999 and mid .9995 (gamma, 12:19Z), holding beats selling by the half-spread.
- **Edge-death trigger,** as ruled in review §4:
  - **What counts:** a qualifying US strike on Iranian land by Oct 31 11:59 PM Iran time, in an official US or Iranian account.
  - **Then:** sell only if the bid still exceeds your p.
  - **Not the trigger:** strikes after the window.
- **Cap:** the worst case is −40 (a $40 stake, `report`), within E1's $65 cluster cap (experiment.json).

## 4. How ideas were judged (kept for the record; never loosened)
- **L0:** the idea's own `report` net at its day 21 must be at least 3.5% of its `start_equity` (E1 $35.00, E2 $7.00).
- **L1:** it must still meet that mark without its best cluster.
- **L2:** Brier (you) < Brier (market) and slope > 0, on the idea's own line and on the pooled line. The pooled line includes dead ideas (GOAL P3).
- **Luck bar:** the idea's own slope/SE must be at least √(2 ln N). At N = 4 that is 1.67. The idea also needs at least 20 forecasts across at least 8 independent events.
- **B:** a perp must beat holding its coin. Polymarket return per dollar must beat the favourite control ($25 at mid + 1c).
- **C:** a pass becomes a "yes" only after a fresh, unchanged rerun passes again.

## 5. Never
- Never size up, add, or trade to recover a loss, to catch the pace or the pass mark, or to reach a count.
- Losses to doing nothing are evidence against the idea, never a reason to act more.
- The "monthly pace" line of `report` is not evidence (P1).

## 6. Budget
- **Last 7 days:** $8.51 over 3 runs (usage.jsonl). That is ≈ 1.9% of the weekly limit at $4.54 per % (budget.json, ±50%).
- **Target:** at most 5% per 7 days. With this review and the last run, spend comes to ≈ 3%.
- **The last run should be short.** Run 7 cost $1.94.
