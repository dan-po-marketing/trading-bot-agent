# Measurement (2026-12-07): do the model's forecasts predict where the price goes? (family D)

Lead directive 9 (`reports/lead-20261207-4.md`). A measurement (`gates.json` kind `measurement`): it tests no profit and does not count in S. No bet is made, and E4 and E5 are not changed: this folder only reads their stored forecasts and Polymarket's public price history after each forecast. Gates: `gates.json`. Runs: `measure.py interim` (a reading now and at each weekly review, information only), then `measure.py final` (the verdict's numbers, once the window is complete).

## Mechanism
- **Claim (closing-line value).** If Claude's early forecasts on new Polymarket questions (E4, E5) carry information the price lacks, the market's midpoint moves toward the forecast over the following days, long before the questions resolve. Bookmakers call this closing-line value. It shows a forecaster's edge in days instead of months.
- **Who would pay.** The traders on the other side of the price, who are slower to absorb what the model read. A bet that is right early earns the move toward the forecast, and an exit before resolution could take it.
- **The number.** The slope of the midpoint's move on the forecast's gap (rule 4). If it is not above zero, the price does not follow the model, and the forecasts' value can only come from resolution.

## Data
- **Forecasts:** `experiments/E4-llm-early/state/forecasts.jsonl` and `experiments/E5-llm-short/state/forecasts.jsonl`, read at each run. Each record holds the event key, its status (bought, no_edge, missed_…), and per forecast market: the YES token, the scheduled end, the model's `p_yes`, and the first book read S1 (`at`, best bid, best ask, midpoint, spread). E4 and E5 keep a market only if its S1 book is two-sided and at most 6¢ wide.
- **Price paths:** Polymarket's CLOB `/prices-history` for the YES token (`market`, `startTs`, `endTs`, `fidelity=10`): the book's midpoint every 10 minutes, or the last trade where the book is wider than 10¢ (LEARNINGS, "Ops"). Keyless, reachable from runners.
- **Point in time.** A forecast's path is requested from its own S1 time on, never before it. A horizon's value is the last history point at or before that horizon. The final reading reads nothing after the window's completion time.

## Rules
1. **Rows.** One row per forecast market with a `p_yes` in [0, 1] and an S1 read with a bid, an ask, a midpoint and a spread above 0. t0 = the S1 time; mid0 = the S1 midpoint; spread0 = the S1 spread (best ask − best bid). gap = p_yes − mid0. A row is a bet if its record's status is "bought" and the pick is this market.
2. **The window (the verdict's sample).** The first 100 events, over both experiments, ordered by their earliest t0 (ties by event key), with all their rows. The window is complete at the 100th event's t0 + 7 days + 1 hour.
3. **Moves.** move_k = (the last history point at or before t0 + k days) − mid0, for k = 1, 3 and 7 days, when t0 + k days has passed and the path has a point by then. A failed fetch leaves the row without moves; failures are counted.
4. **Slope.** For each k, the least-squares slope of move_k on gap with an intercept, over the rows with a move_k. Its t uses a standard error clustered by event ("t by question").
5. **Move against the spread.** For each k, over the rows with |gap| ≥ 6¢ and a move_k: the mean of sign(gap) × move_k in cents (the move toward the forecast), the share with sign(gap) × move_k > 0, and the mean spread0 in cents (the round trip: half a spread to enter and half to leave). move_minus_spread_c = the larger, over k = 3 and k = 7, of (the mean move toward the forecast − the mean round-trip spread), in cents.
6. **Readings.** `interim` computes rules 1, 3, 4 and 5 on every row available at its run time and writes `work/interim-<UTC time>.json`; it is information only and never changes the verdict. `final` exits 3 until the window is complete; then it computes rules 3-5 on the window's rows alone, reading paths only up to the completion time, and writes `results.json`.
7. **Splits and diagnosis (information).** Each k by |gap| band (under 3¢, 3-6¢, 6-12¢, 12¢ or more) and by bet or no bet; rows whose question had ended by the horizon. Directive 9's diagnosis of the records that led to no bet, in counts by status: for `no_edge`, whether no side's S1 walked ask was inside the experiment's 35-92¢ band, or the best edge q − ask − fee was under 6¢; plus the events the ticks skipped before any forecast because no market had a two-sided book at most 6¢ wide.

## Costs
- No position is taken. The round-trip spread (rule 5) is the cost a trader would pay to enter at the ask and leave at the bid at S1's spread. The fee (0.01 × p(1 − p) a share on most of these markets) is not added: the line asks for a move larger than the spread alone.

## Control
- The no-skill line is a slope of zero: a midpoint that moves toward the forecast no more than away from it. The bet / no-bet split shows whether the rows E4 and E5 bought behave like the others.

## Bar
- `gates.json`. VOID if units < 100 (events in the window with a 7-day move).
- Otherwise GO ("worth building on", directive 9's pass line) only if both hold:
  - slope: slope_t_7d ≥ 2 (so the slope is above zero);
  - beats_spread: move_minus_spread_c > 0 (a mean move at +3 or +7 days, on the forecasts with |gap| ≥ 6¢, larger than the round-trip spread).
- Else NO-GO. `VERDICT.json` is the record. A GO builds nothing here: the next step is the lead's (directive 9).

## Power
- **Pace.** On 12-07 at 16:00 UTC, E4 had stored 36 forecast records since 12-03 14:19 and E5 26 since 12-04 14:51: about 15 a day together. So the 100th event comes about 12-09 or 12-10, and the window completes about 12-16 or 12-17 (`interim` prints the projection).
- **What it can see.** E4 and E5 forecast up to 12 markets an event, so the window holds roughly 150-400 rows in 100 clusters. A one-week move of a midpoint between 5¢ and 95¢ has an sd of maybe 5-10¢. With 100 clusters, the slope's standard error is about 0.1-0.2 when the gaps spread over ±10¢, so t ≥ 2 needs a slope of about 0.2-0.4: the price closing a fifth to two fifths of the gap within a week. The spread line needs a mean move toward the forecast above about 2-3¢ (E4's S1 spreads are at most 6¢) on the |gap| ≥ 6¢ rows. A smaller drift is not resolved by this window.
