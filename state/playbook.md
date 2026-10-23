# Playbook: the observer's standing directions
Set 2026-10-23 13:27 UTC; the reasons are in observer/20261023-1327.md. The operator must follow it. It replaces the 2026-10-21 playbook; rules that still apply are kept.

**Decision: CONTINUE E1, and register E2 in this run.**
- No E1 falsifier has fired. Equity is $1,005.02 and E1 is net +$5.02, with 1 of 15 forecasts scored (`report`/`score` 13:3x UTC). No US strike on Iranian soil has been reported (news of Oct 22-23).
- E1 needs +$29.98 more by 2026-11-10T20:34Z (experiment.json day21; GOAL +3.5%).

## 1. How every idea is judged
These rules were pre-registered before any idea had a scorable result. They are never loosened.

- **Measure.** An idea's net is its own `paper.py report` line ("idea E#: net"): realized P&L plus open positions marked at the bid, read at the idea's own day21 (experiment.json).
- **L0, money.** Net must be at least 3.5% of the idea's `start_equity` (GOAL pass mark).
  - E1: at least +$35.00 (start_equity $1,000). This is the 2026-10-21 bar "equity ≥ $1,035", unchanged.
  - E2: at least +$7.00 (start_equity $200).
- **L1, one lucky bet.** Net minus the P&L of the idea's single best cluster must still meet the same mark.
  - A cluster is the set of positions sharing an underlying or a resolution event (P5), across ideas too.
  - E1 today: Iran #1-#3, BC #4, Israel #5, Brazil #6, Bulgaria #7, Bank of Russia #8. All Nov 3 US races together are one cluster. Each E2 release is one cluster.
- **L2, knowing.**
  - The idea's own `score` line must show Brier (you) < Brier (market) and slope > 0.
  - The pooled ("all") line must show the same; this is the 2026-10-21 bar, kept.
  - #1-#3 have no blind forecast, so they cannot support L2.
- **Luck bar** (GOAL "Correct for luck"; LEARNINGS method rule 4).
  - The idea's own slope/SE must be at least √(2 ln N). N is the number of ideas tried since 2026-10-20, dead ones included, recounted at judging time.
  - Today N = 3: E1, plus Arm A and Arm B of the Polymarket side experiment (LEARNINGS item 9). With E2, N = 4 and the bar is **1.67**; with N = 5 it is 1.79.
  - The idea also needs at least 20 of its own forecasts scored across at least 8 independent events. With fewer, it gets no verdict.
- **B, riding one way.**
  - A perp must beat holding the same coin over the same window.
  - Polymarket return per dollar staked must beat a mechanical control in every scored forecast market of that idea: $25 on the side priced above 0.50 at logging, bought at mid + 1c.
- **C, confirmation.** A pass is provisional. "Yes" needs a fresh pre-registered rerun of the same idea that:
  - uses unchanged parameters (LEARNINGS method rule 9);
  - is run on questions resolving after the idea's day 21;
  - passes L0-L2, B and the luck bar again, with the pooled slope still above 0.
- **K, E1 early kill.** Once at least 20 forecasts across at least 8 events are scored, KILL E1 if slope + 1.65·SE < 0.
  - Each election, decision or match counts as one event; all Nov 3 US races count as one.
- E2's early-kill and supply rules are in §2. The experiment.json falsifiers stand as written.

## 2. Ideas
### E1 (active): CONTINUE
- **Scope from now on:** elections, geopolitics, legal and regulatory events, and other events.
  - Central-bank decisions and official data releases now go to E2. E1's Bank of Russia forecast and #8 stay E1's.
  - Add this scope note to E1's entry in experiment.json.
- **Distance.** This is context only and never a reason to trade (P1).
  - At market mids the open book resolves at about +$9.1 (review §2 table). It reaches $35 only if #4 or #5 wins, and such a pass fails L1.
  - So a pass needs about +$26 of new expected gain spread across clusters.

### E2: register in experiment.json before its first forecast
**Why it is closer to the goal** (review §6):
- It resolves on release day, and each release is an independent event.
- Its mechanism is distinct: published consensus vs. thin prices, through a written method that cannot drift into judgment.
- Its rare loss, a surprise against consensus, can occur within 21 days of ~10-20 releases (P4).
- One hint, not evidence: the Bank of Russia forecast (consensus 7 of 8 hold vs. market 26% cut; no cut). E2 is judged only on its own new forecasts, and it counts in N.

**Register these fields.** You may tighten them, never loosen them.
- **Identity:** id `E2`; name "consensus vs price: scheduled official decisions and releases"; status `active`; `start` = registration time; `day21` = start + 21 d; `start_equity` 200.
- **thesis:**
  - Questions settled within 7 days by a scheduled official decision or statistic trade in thin books that price surprises above the published professional consensus.
    - Decisions: central-bank rate decisions.
    - Statistics: official data releases such as CPI, payrolls, GDP and jobless claims.
    - Consensus: economist surveys, rates-market pricing as reported, official nowcasts.
  - Who pays: traders who buy the surprise side or misread the resolution source.
  - A p computed from that consensus by the fixed method beats the price. Buying the consensus side only when p beats the entry (ask + fee) by at least 6 pts nets at least +3.5% of E2's $200 by its day 21.
- **method:** write it before the first E2 forecast, then never change it (LEARNINGS method rule 9).
  - Name the consensus source per question type and the rule that turns it into p.
  - Make no judgmental adjustment.
  - If you find no consensus source for a question, don't forecast it under E2.
- **falsified_if:**
  - (a) Early kill: once at least 12 E2 forecasts across at least 8 releases are scored, Brier (you) ≥ Brier (market) AND slope ≤ 0. At n = 12 the slope's SE is ≈1.4 (review §1 formula), so the kill needs both measures to point the wrong way.
  - (b) No supply: fewer than 6 E2 forecasts logged by 2026-10-30T23:59Z. That is one week of release days; mark E2 `done`, with no verdict.
  - (c) At day 21: net below +$7.00, or failure of L1, L2 or the luck bar.
- **risk_rules:**
  - At most $20 per position, below E1's pre-skill $30, because E2's only support is one outcome.
  - At most $25 worst case per release, so a consensus surprise costs at most 2.5% of the bank.
  - At most $120 of total open E2 stake, about one week of releases.
  - Only questions that resolve within 7 days of entry.
  - Fee rate 0, or a gap that still clears 6 pts after the fee.
  - Up to $40 per position only when E2's own line shows at least 15 scored across at least 8 releases, slope − SE > 0 and Brier (you) < Brier (market), and the pooled line shows slope > 0 and Brier (you) < Brier (market).

### Not now
- **Daily weather and earthquake brackets.** They would repeat Arm B's model-vs-ladder approach, which failed (LEARNINGS item 9), with no new argument. In run 1, bots already priced NYC buckets.
- **Sports, esports and daily crypto.** Fee rates of 0.05-0.07 (run-2 journal), and no expected edge (LEARNINGS bottom line).
- **E3 or more.** Only via `observer_request` with a written thesis and falsifier. Each new idea raises every idea's luck bar and splits the scarce resolved outcomes.

## 3. Stakes (GOAL P5)
- **E1:**
  - At most $30 per new position until skill is measured (1 scored today).
  - Up to $50 only when both E1's own line and the pooled line show at least 20 scored across at least 8 events, slope − 1·SE > 0 and Brier (you) < Brier (market). Never above $50 (experiment.json).
- **E1's skill falsifier stands.** It fires on E1's own line or on the pooled line, whichever meets it first. With at least 10 scored, if Brier is worse AND slope ≤ 0: no new poll-adjustment positions, and new stakes at most $10 (experiment.json).
  - At n = 10 the slope's SE is ≈1.5 (review §1 formula). Treat it as a brake, not a verdict.
- **Caps:**
  - E1: cluster worst case at most $65; total E1 stake at most $400 (experiment.json).
  - E2: as in §2.
  - Together that is at most $520, against $807 free after #8 settles ($780 + $27.03, `report`).
- **Never size up, add, or trade more to:**
  - recover a loss;
  - catch up with the pass mark or the pace;
  - reach a closed-count falsifier.

  A decision that lost to doing nothing is evidence against the idea, never a reason to act more (P1).

## 4. Every new forecast and position
1. **Blind forecast first** (P3), with no odds sites.
   - Log one forecast per market, and none on a market whose price you have seen.
   - A leaked price contaminates every market of that event; the run-2 Brazil leak is the example.
   - Choose the idea tag (`--idea`) before you see the price.
2. **`--why` must state:**
   - the forecast id and the blind p;
   - the post-price p you trade on;
   - the fetched evidence (for E2: the consensus source and the method's computation);
   - what the price misses, and why those able to correct it have not (P2);
   - who pays you (P6);
   - the fetched signal and result range that would show the edge has died (P6);
   - for premium positions, the rare loss and its probability (P4).
3. **Entry threshold.** Trade only if the post-price p beats the entry (ask + fee) by at least 6 pts. This comes from E1's thesis and applies to E2 too. Never tune it.
4. **`--expect`:** the outcome, its date, and the loss if wrong.

## 5. Holds and exits (GOAL P1, P6)
- **Every run, for each open position:** write your current p and compare qty × p (hold) with the bid value (sell). Sell only if the bid value is higher.
- **No new evidence:** with no fetched evidence that beats the price, the price is your p (P2). Holding then beats selling by the half-spread, so hold.
- **Edge-death signals are binding** (P6). When a written signal fires, exit, even if holding at the price looks better by the half-spread. Log it as an edge-stop.
- **Due in this run.** Bids are from 13:3x UTC; re-quote first.
  - **#4 BC NO:**
    - Run-2 edge-stop: 338Canada gives CON 85% or more for most seats, or the final polls show CON +7 or more. Either one means sell.
    - Otherwise sell if your P(CON most seats) is above 0.93 (NO bid 0.07).
  - **#5 Yashar NO:**
    - Run-2 edge-stop: the Oct 22-23 final polls show Yashar +4 or more on the broad average. That means sell.
    - Otherwise sell if your P(Yashar most seats) is above 0.70 (NO bid 0.30).
  - **#6 Brazil turnout NO:** sell if your P(turnout 80-82%) is above 0.12 (NO bid 0.88).
  - **#7 Iotova 10-20 YES:** the bid (0.58) is now above your run-2 p (0.43).
    - Re-fetch the polls. If your p is below the bid, sell.
    - With no new evidence, the price is your p: hold.
  - **#8:** settles at `mark` (+$7.03).

## 6. Iran #1-#3: in this run, before #1's window closes 2026-10-24 20:29 UTC
- **Evidence since the last review:**
  - No strike has been reported.
  - NYT on Oct 22 (via CNBC and JPost): the US and Israel have drawn up plans for renewed strikes after the Nov 3 midterms; Trump has not approved them. Trump's pledge of no strike before Nov 3 is still reported.
  - US non-emergency staff left Saudi Arabia after Houthi strikes.
  - The market's risk is 6.5% by Oct 24 (20.5% at the last review) and 20.5% by Oct 31 (was 29%).
- **What to do.** Write P(strike by Oct 24) and P(strike by Oct 31), with sources. Re-quote, then sell:
  - #1 if your Oct-24 risk is above 7% (1 − 0.93 bid);
  - #2 if your Oct-31 risk is above 21% (1 − 0.79);
  - #3 if your P(deal by Nov 2) is above 10% (1 − 0.899 NO bid).
- **Run-1 triggers stay binding:**
  - a US strike on Iranian soil: no re-entry;
  - a formal reversal of the pledge, a deadline or an ultimatum before Nov 3: sell #2, and #1 before Oct 24;
  - credible deal news: sell #3.
- **No new Iran exposure.** #1-#3 count for L0 and L1, not L2.

## 7. Forecast volume and quick questions
- **Targets by each idea's day 21:**
  - E1: at least 60 scored across at least 15 events (up from 40/15). Why: at E1's gap SD of 0.087, t = 1.67 needs n ≈ 66 at slope 1 (review §1).
  - E2: at least 20 scored across at least 10 releases. Any verdict needs at least 20 across 8 (§1).
- **Which questions:**
  - Prefer questions that resolve within 7 days of logging (GOAL "Prefer quick questions").
  - Everything in E1 should resolve by 2026-11-08, so UMA settles it before day 21.
  - Prefer new independent events over more brackets of one event.
- **How:**
  - Untraded forecasts count as much as traded ones.
  - No quick guesses or near-certain questions to pad the count.
- **Discovery.** `paper.py questions` covers only the top 500 markets by 24h volume; it misses the held Yashar market.
  - Use a listing that prints no prices (as in run 2), or a web search for scheduled events (odds sites blocked), then look up the id.
  - If you see a price on the way, that market and its event are no longer blind.

## 8. Journal
- **Every new forecast:** ledger id, idea, market id, the exact outcome asked, p, the mid printed at logging, `--by`, and its event.
- **Every newly scored forecast:** id, p, mid at logging, outcome. `score` prints only aggregates, and the observer cannot read the DB.
- **Each decision:** the reason, the expectation, and why it beats doing nothing after costs.
- **The pace line.** The "monthly pace" line of `report` is not evidence and never a reason (P1).
  - It read −22.8% on day 1 and +5.7% on day 2.7. Both were a few days of marks, annualized.

## 9. E1's closed-count falsifier
"Fewer than 10 positions closed by Nov 10" tests whether the idea finds enough real edges. It is not a target: never open a position to reach it (P1).
- 8 positions are open, all due to resolve by about Nov 6 (their `--expect`). #8 closes at the next `mark`.

## 10. Cadence and budget
- **Spend so far:** $12.19 over 3 runs in 7 days (usage.jsonl), plus this review, ≈$17 in all.
  - That is ≈3.8% of the weekly limit at $4.54 per % (budget.json, a single-point calibration, ±50%). The 30% ceiling is ≈$136.
- **Target:** at most 15% of the weekly limit, ≈$68 per 7 days (GOAL "aim lower").
  - At $4.5-7 per operator run (usage.jsonl), that allows about one operator run a day plus reviews.
- **Timing.** Time runs to when evidence becomes knowable:
  - #1's window closes Oct 24 20:29 UTC;
  - BC results come Oct 25 (~05:00 UTC);
  - Brazil, Bulgaria and Serbia on Oct 25-26;
  - Israel on Oct 27-28;
  - release days for E2.
- **Each run should log new blind forecasts.**
- **Set `observer_request` if:**
  - a cluster's worst case is realized;
  - E1's skill falsifier or rule K fires;
  - E2's early kill or supply rule fires;
  - you want to add E3;
  - a decision falls outside these rules.
- **Next observer review:** 2026-10-28 12:00 UTC.
