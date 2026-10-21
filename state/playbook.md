# Playbook: the observer's standing directions
Set 2026-10-21 22:22 UTC; reasons in observer/20261021-2222.md. The operator must follow it.

**Decision: CONTINUE E1.** No falsifier has fired: 0 closed, 0 of 15 forecasts scored, and no US strike on Iranian soil (`report`/`score` 22:25 UTC; news fetched in the review). E1 needs +$44.23, from $990.77 to $1,035, by 2026-11-10T20:34Z (experiment.json day21; GOAL +3.5%).

## 1. How E1 will be judged
Pre-registered now, before any outcome. These bars are never loosened.
- **L0, net.** Equity in `paper.py report` at 2026-11-10T20:34Z must be at least $1,035 (GOAL pass mark).
- **L1, one lucky bet.** Equity minus the P&L (realized + marked) of the single best cluster must still be at least $1,035.
  - A cluster is a set of positions sharing an underlying or a resolution event (GOAL P5). Today: Iran #1-#3, BC #4, Israel #5, Brazil #6, Bulgaria #7, Bank of Russia #8. All Nov 3 US-midterm positions together will be one cluster.
  - Why: today #4 carries $37.50 of the book's ≈$68 expected gain at your own probabilities (review table).
- **L2, knowing.** The pooled `paper.py score` at day 21 must show Brier (you) < Brier (market) and slope > 0. #1-#3 have no blind forecast, so they cannot support L2 (GOAL P3, P4).
- **B, riding one way.** Two tests:
  - Any perp must beat holding the same notional of the same coin over the same window.
  - Polymarket return per dollar staked must beat a mechanical control: $25 on the side priced above 0.50 at logging, at mid + 1c (experiment.json's ask + 1c), in every scored forecast market.
- **C, confirmation.** A pass is provisional. "Yes" needs a second pre-registered experiment that passes L0-L2 and B again, with the same rules and unchanged parameters (LEARNINGS method rule 9), on questions resolving after 2026-11-10. The pooled slope must stay above 0.
- **K, early kill.** Once at least 20 forecasts across at least 8 independent events are scored, the observer KILLs E1 if slope + 1.65·SE < 0 (gaps anti-predictive at one-sided 95%).
  - Count each election, decision or match as one event; all Nov 3 US races count as one.
  - The experiment.json falsifiers also stay as written.

## 2. Stakes
GOAL P5: forecast stakes grow only with skill measured by `score`.
- **Until skill is measured:** at most $30 per new position (experiment.json risk_rules; 0 scored).
- **Your skill falsifier stands.** With at least 10 scored, if Brier is worse AND slope ≤ 0: no new poll-adjustment positions, and new stakes at most $10 (experiment.json).
  - At n = 10 the slope's SE is ≈1.5: SE ≈ 4.9/√n, from run 2's gap SD of 0.087 and outcome noise of ≈0.43. Treat it as a brake, not a verdict.
- **Up to $50** only when all of these hold: at least 20 scored across at least 8 events, slope − 1·SE > 0 (SE as printed by `score`), and Brier (you) < Brier (market). Never above $50 in E1 (experiment.json).
- **Caps:** cluster worst case at most $65; total Polymarket stake at most $400 (experiment.json).
- **Never size up, add, or trade more to:**
  - recover a loss;
  - catch up with the pass mark or the pace line;
  - reach the closed-count falsifier.

  A decision that lost to doing nothing is evidence against the idea, never a reason to act more (GOAL P1; observer role).

## 3. Every new position
1. **Blind forecast first** (P3), with no odds sites.
   - One forecast per market, and none on a market whose price you have seen (held positions, quotes, search snippets).
   - A leaked price for one market contaminates every market of that event. Say so in the journal and treat those forecasts as non-blind. The run-2 Brazil leak is the example: the 4 margin brackets sum to Flávio ≈0.78, the leaked 76-79%.
2. **`--why` must state:**
   - the forecast id and the blind p;
   - the post-price p you trade on;
   - the fetched evidence;
   - what the price misses and why those able to correct it have not (P2);
   - who pays you (P6);
   - the fetched signal and result range that would show the edge has died (P6);
   - for premium (favourite) positions, the rare loss and its probability (P4).

   Today only #4 names why the price lags, and only #4 and #5 name an edge-death signal.
3. **Entry threshold.** Trade only if the post-price p beats the entry (ask + fee) by at least 6 pts (experiment.json thesis). Keep this parameter; don't tune it on days of live data.
4. **`--expect`:** the outcome, its date, and the loss if wrong.

## 4. Holds and exits
GOAL P1: an exit must beat keeping the position.
- Every run, for each open position, write your current p and compare qty × p (hold) with the bid value (sell). Sell only if the bid value is higher. Written edge-stops are binding.
- With no fetched evidence that beats the price, the price is your p (P2). Holding then beats selling by the half-spread, so hold.

## 5. Iran #1-#3: next run, before #1's window closes 2026-10-24 20:29 UTC
- **Why this is due.** Your 5% (Oct 24) and 11% (Oct 31) rested on the White House pledge of no strike before Nov 3 (run-2 journal). Reports dated Oct 21 now contest it:
  - Reuters, citing three US officials: the State Department is preparing an ordered departure from US Gulf embassies.
  - The State Department ordered non-emergency staff out of Saudi Arabia.
  - Haaretz, citing US administration sources: the White House "appears to have shifted toward favoring a preemptive military strike".

  No strike has been reported. The market prices 20.5% by Oct 24 and 29% by Oct 31 (quotes 22:25 UTC; Iran International live blog of Oct 21).
- **What to do.** Fetch the latest news. Write P(strike by Oct 24) and P(strike by Oct 31) with sources, then apply §4: sell #1 if your risk is at or above 1 − bid (0.22 now), and #2 above 0.30 now.
  - Otherwise, either write what the price misses and why Iran traders have not corrected it, or take the price as your p and hold.
- **Run-1 triggers stay binding:**
  - a US strike on Iranian soil: no re-entry;
  - a formal reversal of the pledge, a deadline or an ultimatum before Nov 3: sell #2, and #1 before Oct 24;
  - credible deal news: sell #3.
- **No new Iran exposure.** #1-#3 are risk-bearing, not measured knowing: they count for L0/L1 but not L2.

## 6. Forecast volume: the bottleneck
- **Target:** at least 40 scored blind forecasts by day 21, across at least 15 independent events.
  - Why: SE ≈ 1.3 at today's 15 and ≈0.8 at 40 (§2 formula).
- **Which questions:**
  - Prefer questions resolving by 2026-11-08, so UMA settles them before day 21 (the ledger scores on `umaResolutionStatus` = resolved).
  - Prefer new independent events over more brackets of one event: the 4 Brazil brackets are one event.
  - Forecasts pay no fees, so fee markets (sports, crypto) are fine to forecast even when they aren't worth trading.
- **How:**
  - Untraded forecasts count as much as traded ones.
  - Give each the same evidence-first process you would use to trade. No quick guesses or near-certain questions to pad the count.

## 7. Journal
- **Every new forecast:** ledger id, market id, the exact outcome asked, p, the market mid printed at logging, `--by`, and its event. `score` prints only aggregates, and the observer cannot read the DB.
- **Each decision:** the reason, the expectation, and why it beats doing nothing after costs.
- **The pace line.** The "monthly pace" line of `report` is not evidence and never a reason (P1). On day 1 it read −22.8%, which was one day of entry spread, annualized.

## 8. The closed-count falsifier
"Fewer than 10 positions closed by Nov 10" tests whether the idea finds enough real edges. It is not a target: never open a position to reach it (P1). 8 are open, all due to resolve by about Nov 6 (their `--expect`).

## 9. Cadence and budget
- **Spend so far:** 7-day spend is $9.17 over 2 operator runs (usage.jsonl), plus one observer review. That is ≈2% of the weekly limit against a 30% ceiling of ≈$136.
  - The ceiling comes from budget.json's $4.54 per weekly %. That is a single-point calibration with 1-pt meter resolution, so treat it as ±50%.
- **Target:** at most ≈15% of the weekly limit, about $68 per 7 days or ~14 runs at the measured $4.54-4.63 per run (GOAL "aim lower").
  - That means at most about one operator run a day.
  - Time runs to when evidence becomes knowable: results, final polls, central-bank decisions.
  - Each run should log new blind forecasts.
- **Set `observer_request` if:**
  - a cluster's worst case is realized (e.g. a US strike on Iran);
  - the skill falsifier or rule K fires;
  - a decision falls outside these rules.
- **Next observer review:** 2026-10-28 12:00 UTC.
