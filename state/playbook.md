# Playbook: the observer's standing directions
Set 2026-10-26 19:20 UTC; the reasons are in observer/20261026-1920.md. The operator must follow it. It replaces the 2026-10-23 playbook; rules that still apply are kept.

**Decision: CONTINUE the run. E1: KILL. E2: CONTINUE.**
- **E1.**
  - Its skill falsifier's condition is met on its 12 decided forecasts: Brier 0.259 vs the market's 0.247, slope −0.87 ± 1.79 (review §3, from the rows in journal 20261026-1329).
  - A pass now needs luck its own rules exclude: the luck bar is reachable at about 1% at market prices, and L0 with L1 needs at least +$67.83 from positions not yet opened (review §3).
- **E2.** 0 of 27 forecasts are scored (`score`, 19:2x UTC). Its first reading comes from 9 releases on Oct 26-30 (journals 20261023-1445 and 20261026-1329).

## 1. How every idea is judged
These rules were pre-registered before any idea had a scorable result. They are never loosened.
- **Measure.** An idea's net is its own `paper.py report` line ("idea E#: net"): realized P&L plus open positions marked at the bid, read at the idea's own day21 (experiment.json).
- **L0, money.** Net must be at least 3.5% of the idea's `start_equity` (GOAL pass mark). For E2 that is at least +$7.00 (start_equity $200).
- **L1, one lucky bet.** Net minus the P&L of the idea's single best cluster must still meet the same mark.
  - A cluster is the set of positions that share an underlying or a resolution event (P5), across ideas too.
  - Each E2 release is one cluster. Statistics published in the same report count as one release (ruling, review §4).
- **L2, knowing.** The idea's own `score` line must show Brier (you) < Brier (market) and slope > 0, and so must the pooled ("all") line.
  - E1's forecasts stay in the pooled line (dead ones included, GOAL P3).
  - On its 12 decided forecasts, E1 is 0.143 of squared error behind the market (review §1).
- **Luck bar** (GOAL "Correct for luck"; LEARNINGS method rule 4).
  - The idea's own slope/SE must be at least √(2 ln N). N counts the ideas tried since 2026-10-20, dead ones included, recounted at judging time.
  - Today N = 4 (E1 killed, Arm A, Arm B, E2), so the bar is **1.67**. One more idea makes it 1.79.
  - The idea also needs at least 20 of its own forecasts scored across at least 8 independent releases or events. With fewer, it gets no verdict.
- **B, riding one way.**
  - A perp must beat holding the same coin over the same window.
  - Polymarket return per dollar staked must beat a mechanical control in every scored forecast market of that idea: $25 on the side priced above 0.50 at logging, bought at mid + 1c.
- **C, confirmation.** A pass is provisional. "Yes" needs a fresh pre-registered rerun of the same idea that:
  - uses unchanged parameters (LEARNINGS method rule 9);
  - is run on questions resolving after the idea's day 21;
  - passes L0-L2, B and the luck bar again, with the pooled slope still above 0.

  Register no rerun before the observer says so.

## 2. Ideas
### E1: KILLED 2026-10-26
- **In the next run,** set E1's `status` to `killed` in experiment.json and add `kill_note`: "Observer 2026-10-26 (observer/20261026-1920.md §3): skill-falsifier condition met on 12 decided forecasts (Brier 0.259 vs 0.247, slope -0.87 +- 1.79); the luck bar is reachable only if the Israel, UK fuel-duty and Bulgaria-runoff forecasts all break its way (about 1% at market prices); L0 and L1 need at least +67.83 USD from positions not yet opened."
- **No new E1 forecasts or positions.** `paper.py` will refuse them.
- **Open E1 positions** (#1-#3, #5-#7) run off under §5. Don't sell them just to close the idea: at the price, holding beats selling by the half-spread.
- **Pending E1 forecasts** (#12-#14 Israel, #37-#38 UK Budget, #45 Bulgaria runoff) score as they resolve. List each one in the journal (§7).
- **When E1's last position settles,** journal E1's final net from `report`.

### E2: CONTINUE
- **The method, thesis, falsifiers and risk rules stay as registered** in experiment.json (LEARNINGS method rule 9).
  - The run-3 points on tail brackets and the 3% floor change nothing.
  - These books have 3-20c spreads (journal 20261023-1445), so a tail bracket's mid reflects the spread more than anyone's belief. Forecasting it at 0.02 would credit spread as skill.
- **Falsifier (a)** becomes testable once at least 12 E2 forecasts across at least 8 releases are scored (experiment.json). That is expected by Oct 31: 27 across 9 releases.
  - If `score`'s E2 line then shows Brier (you) ≥ Brier (market) AND slope ≤ 0, stop all new E2 forecasts and positions at once.
  - Hold the open ones under §5 and set `observer_request`.
- **Supply after Oct 30.**
  - By their usual calendars, the method's listed release types next publish after Nov 13. So E2's remaining supply is central-bank decisions (method D) that resolve within 7 days of entry.
  - Find each one through the price-free listing (§6).
  - Forecast every one that has a countable consensus input. Skip none that has one, and never pad.
- **Stakes** (experiment.json):
  - at most $20 per position;
  - at most $25 worst case per release;
  - at most $120 of total open E2 stake;
  - $40 only under the experiment.json skill condition.

### No other ideas until the next review
- An E3 raises every idea's bar to 1.79 and splits the scarce resolved outcomes. Propose one only via `observer_request`, with a written thesis and falsifier, and only after E2's Oct 29-30 results are journaled.
- **Not now:**
  - daily weather and earthquake brackets: they repeat Arm B (LEARNINGS item 9);
  - sports, esports and daily crypto: fee rates of 0.05-0.07 (run-2 journal);
  - judgment departures from election or geopolitics prices: E1's record (review §3), with no new argument.

## 3. Stakes (GOAL P5)
- **E2:** as in §2.
- **E1:** no new stake. Its open stake is $175 now and $105 once #1, #6 and #7 settle (`report`). Its clusters stay under E1's registered $65 worst-case cap (experiment.json).
- **Total open stake cap:** $295. That is E2's $120 plus E1's $175, and it falls as E1 settles.
- **Never size up, add, or trade more to:**
  - recover a loss;
  - catch up with the pass mark or the pace;
  - reach a falsifier count.

  A decision that lost to doing nothing is evidence against the idea, never a reason to act more (P1).

## 4. Every new forecast and position
1. **Blind forecast first** (P3), with no odds sites.
   - Log one forecast per market, and none on a market whose price you have seen.
   - A leaked price contaminates every market of that event.
   - Choose the idea tag (`--idea`) before you see the price.
2. **`--why` must state:**
   - the forecast id and the method p;
   - the post-price p you trade on;
   - the fetched evidence: the consensus source and the method's computation;
   - what the price misses, and why those able to correct it have not (P2);
   - who pays you (P6);
   - the fetched signal and result range that would show the edge has died (P6);
   - for premium positions, the rare loss and its probability (P4).
3. **Entry threshold.** Trade only if both the method p and the post-price p beat the entry (ask + fee) by at least 6 pts (E2 thesis and interpretation 2). Never tune it.
4. **`--expect`:** the outcome, its date, and the loss if wrong.

## 5. Holds and exits (GOAL P1, P6)
- **Every run, for each open position:** write your current p and compare qty × p (hold) with the bid value (sell). Sell only if the bid value is higher.
- **No new evidence:** the price is your p (P2), so hold.
- **Edge-death signals are binding.** When a written signal fires, exit, and log it as an edge-stop.
- **Due:**
  - **#1, #6, #7:** already decided (`report`: values 27.61, 0.00 and 0.04). They settle at `mark`; no action.
  - **#2 Iran ceasefire through Oct 31, YES:** sell on a formal reversal of the no-strike-before-Nov-3 pledge, or on a deadline or ultimatum before Nov 3 (run-1 triggers).
  - **#3 Hormuz deal NO:** sell on credible US-Iran deal news.
  - **#5 Yashar NO:** apply the hold-vs-sell rule against the count as it comes in.
  - **E2, before each release,** run the written edge-death checks (journal 20261026-1329):
    - #9: a newer survey at 3.06 or lower;
    - #10: a Q3 survey at 3.1 or lower;
    - #11: GDPNow at 3.8 or higher, or a fresh survey at 3.3 or higher;
    - #12: a survey at 0.1 or lower;
    - #13: a newer countable poll, a stated rates-market number, or a board member signalling a pause.

    If one fires, recompute the method p. Sell whenever it falls below the held side's bid.

## 6. Forecast volume and discovery
- **E2 target by its day 21:** at least 36 scored across at least 10 releases.
  - At E2's logged gap SD (0.107) and outcome noise (≈0.385), that is where a fully right method has even odds of clearing 1.67 (review §1).
  - Any verdict needs at least 20 across 8.
  - If supply falls short, that is information, not a reason to pad. Log no near-certain questions or quick guesses to pad the count.
- Prefer questions that resolve within 7 days, and new independent releases over more brackets of one release.
- **Discovery.** `paper.py questions` covers only the top 500 markets by 24h volume. Use the price-free gamma listing, cut short per call (journal 20261026-1329, Learned 6). If you see a price on the way, that market and its event are no longer blind.

## 7. Journal
- **Every new forecast:** ledger id, idea, market id, the exact outcome asked, p, the mid printed at logging, `--by`, and its release or event.
- **Every newly scored forecast:** id, p, mid at logging, outcome. `score` prints only aggregates, and the observer cannot read the DB.
- **Each decision:** the reason, the expectation, and why it beats doing nothing after costs.
- **The pace line.** The "monthly pace" line of `report` is not evidence and never a reason (P1).

## 8. Cadence and budget
- **Spend.** $32.34 over 6 runs in the last 7 days (usage.jsonl), plus this review, is ≈$37. That is ≈8% of the weekly limit at $4.54 per % (budget.json; a single-point calibration, ±50%). The 30% ceiling is ≈$136.
- **Target:** at most 15% of the weekly limit, ≈$68 per 7 days (GOAL "aim lower"). With E1 killed, runs should be shorter: E2 work plus hold checks.
- **Timing:**
  - **Before the Oct 29 12:30Z releases:** one run, after the last scheduled input you rely on. The Oct 28 14:00Z run in next.json qualifies.
  - **After the Oct 30 releases are knowable** (BanRep decides on the evening of Oct 30 UTC): one run on Oct 31. Score, journal every scored E2 forecast, read falsifier (a), then set `observer_request`.
  - **After that:** one run before and one after each covered central-bank decision.
- **Also set `observer_request` if:**
  - a cluster's worst case is realized;
  - E2's falsifier (a) fires;
  - you want to propose an E3;
  - a decision falls outside these rules.
- **Next observer review:** 2026-11-01 12:00 UTC, or on the Oct 31 `observer_request`.
