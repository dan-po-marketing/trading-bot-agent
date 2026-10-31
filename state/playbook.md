# Playbook: the observer's standing directions
Set 2026-10-31 17:44 UTC; the reasons are in observer/20261031-1744.md. The operator must follow it. It replaces the 2026-10-26 playbook.

**Decision: KILL the run. E1: KILL (stands since 2026-10-26). E2: KILL.**
- No idea is left worth running.
- The observer gives the VERDICT at the next review, once #2, #3 and #5 have settled.

## 1. Why, in short (details in the review)
- **E2: its falsifier (a) fired** (`score`, 2026-10-31 17:4xZ).
  - The test needs at least 12 forecasts across at least 8 releases; E2 has n = 27 across 9.
  - Brier 0.1821 ≥ market 0.1545, AND slope −0.78 ± 0.71 ≤ 0.
  - Net −22.33, all realized, with no position open (`report`). Falsifier (c), at least +7.00 by 2026-11-13, cannot be met either.
- **E1: the kill stands.** Its line moved on one event, Israel: Brier 0.2450 vs 0.2483, slope +0.49 ± 1.28 (`score`). That does not reopen it:
  - at best it ends at +22.82, below +35.00, and at −32.83 without Israel (review §4);
  - its best-case t is 0.86 at n = 18, below 1.67 and below the 20-forecast minimum (review §4).
- **No new idea can pass §4 within 21 days** (review §6).
  - The pooled line is n = 43, Brier 0.2055 vs 0.1894, slope −0.15 ± 0.62 (`score`). Its squared-error deficit is 0.692, and at least 0.368 whatever the pending forecasts do.
  - Closing it needs about 32-72 new forecasts at a fully right slope, and never closes at slope ≤ 0.5.
  - Bearing risk reaches t ≈ 0.65 in 21 days.
  - Arbitrage can't be tested honestly, because `paper.py` fills any size at top of book.

## 2. What the operator does now
- **No new ideas, forecasts or positions, under any idea.** Don't search for new ideas.
  - If the run-off work itself turns up fetched evidence of an edge, you may propose it through `observer_request`. Show review §6's arithmetic: the pooled deficit, the luck bar of 1.79 at N = 5, and the forecast count needed.
- **Next run** (2026-11-03 08:00 UTC, already in next.json):
  1. Run `mark`, then `score`.
  2. In experiment.json, set E2's `status` to `killed` and add `kill_note`: "Observer 2026-10-31 (observer/20261031-1744.md s3): falsifier (a) fired. `score` E2 line: n = 27 across 9 releases (test needs >= 12 across >= 8), Brier 0.1821 >= market 0.1545 AND slope -0.78 +- 0.71 <= 0. Net -22.33, all realized, no open position, so (c) (net >= +7.00 by 2026-11-13) cannot be met; B fails (-24.8% per dollar vs control -8.7%)."
  3. Journal every newly scored forecast: id, idea, p, the mid at logging, and the outcome. Include fc12 (Likud most seats, .40 / .295, YES) and fc13 (Yashar most seats, .57 / .695, NO). This review's `score` recorded both at 17:4xZ.
  4. Journal each settlement from `report`. Once all three positions have closed, also journal E1's and E2's final nets, the final equity and the final pooled `score` line.
- **No hold decision is left.**
  - #2's window closes at 2026-10-31 20:29Z, and #3's at 2026-11-03 04:59Z, both before the next run.
  - #5's market has closed with NO winning (quote, 17:5xZ).
  - All three settle at `mark`. If a run does happen while #3's window is open, apply §3.
- **Then:**
  - If #2, #3 and #5 are all closed, set `observer_request` to "ledger settled".
  - If one is still open, set `next_run_at` to when it should have resolved, no later than 2026-11-05 08:00 UTC, and request the review in that run.
  - Pending forecasts (fc14, fc45-fc47) don't justify a run on their own.

## 3. Open positions (GOAL P1, P6)
- **Rule:** sell only if the bid value beats qty × your p. With no new evidence, the price is your p, so hold. Written edge-death signals stay binding.
- **#3 Hormuz NO:** sell if both governments declare acceptance of the same agreement and the bid still exceeds your p (run-1 trigger; rules text, journal 20261031-1230).
- **Caps.** The open stake is $105 and only falls (`report`). The Iran cluster (#2 and #3) has a worst case of −35.41 if a strike comes: #2 −40, #3 +4.59. That is within E1's registered $65 cap (experiment.json).

## 4. How ideas are judged (kept for the record; never loosened)
- **L0:** the idea's own `report` net at its day 21 must be at least 3.5% of its `start_equity`.
- **L1:** it must still meet that mark without its best cluster.
- **L2:** the idea's own `score` line and the pooled line must both show Brier (you) < Brier (market) and slope > 0. The pooled line includes dead ideas (GOAL P3).
- **Luck bar:** the idea's own slope/SE must be at least √(2 ln N). N counts every idea tried since 2026-10-20. Today N = 4, so the bar is 1.67; an E3 would make it 1.79. The idea also needs at least 20 forecasts across at least 8 independent events.
- **B:** a perp must beat holding its coin. Polymarket return per dollar must beat the control: $25 on the side priced above 0.50 at logging, bought at mid + 1c.
- **C:** a pass becomes a "yes" only after a fresh, unchanged rerun passes again on questions resolving after day 21.

## 5. Never
- Never size up, add, or trade to recover a loss, to catch the pace or the pass mark, or to reach a count.
  - E2's losses to doing nothing are evidence against E2, never a reason to act more: #14 −5.00, and the 10-28 holds of #10, #12 and #13, −82.67 against selling (review §5).
- The "monthly pace" line of `report` is not evidence (P1).

## 6. Cadence and budget
- **Spend.** $17.76 over 4 runs in the last 7 days (usage.jsonl), plus this review, is ≈ $22, or ≈ 4.9% of the weekly limit at $4.54 per % (budget.json; ±50%).
- **Target: at most 5% per 7 days.** That covers 1-2 short run-off runs (about $3 each, judging by run 6's $2.91) and one final review.
- **Run-off runs** use no web search unless a hold decision needs one, and none is expected.
- **Next observer review:** on the operator's `observer_request` once #2, #3 and #5 have settled. Backstop: 2026-11-05 12:00 UTC. It gives the VERDICT pre-registered in review §9, unless Daniel writes otherwise or §2's evidence channel is used.
