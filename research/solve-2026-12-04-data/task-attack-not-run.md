# Task 2: attack this proposal

You are an independent senior quantitative researcher. Below is a proposal for an autonomous paper-trading lab. Its author is not named and has no say over your answer. Work only from the files in this folder (`STATE.md`, `CHARTER.md`, `strategies.md`, `map.md`, `LEARNINGS.md`, `screens-README.md`, `reports/`).

The owner's bar is fixed: at least +5% a month net return, proven by an honest forward paper test. Everything else may change. Paper only.

## What to write in `answer2.md`
1. For each numbered element of the proposal (1a, 1b, 1c, 2, 3, A1, A2): 
   - its weakest point, with the numbers from the files that show it;
   - the single result that would refute it;
   - your verdict: keep, change (say exactly how) or drop.
2. The order you would do the surviving elements in, and what you would start this week.
3. Your probability of at least one honest first-stage pass within about 6 months if the proposal is adopted as you amended it, and the same probability if nothing changes. Estimates, labelled as such.
4. What the proposal is missing: at most three additions, each with its arithmetic, who pays, and the result that would refute it.

Rules: give the source of every number (file and section); write "not in the files" where they hold none; do not soften conclusions; no web, no shell, no other tools.

---

# The proposal

## Diagnosis in one paragraph
Forty-six ideas were tested as forty-six separate lottery tickets, each against "+5% a month on a $1,000 bank", and every loser was thrown away, including the ones that were real. Only one mechanism made money at a price a taker could pay: a prediction market that settles on a public number, whose quotes go stale for hours while a public reference keeps trading (strategy 41: Polymarket daily stock binaries against 24/7 stock perps, +25% a dollar at evidenced asks, t 2.38). The lab kept sampling new mechanisms at random instead of digging where the money was.

## The solution: three changes
1. **Dig the one vein that paid ("reference lag").**
   - (1a) Widen strategy 41 beyond its frozen first measurement: every daily market with a tradable reference (ETF perps as proxies for indices, commodity perps), a denser decision grid (every 30 minutes, not five times a night), and a stake sized to the depth shown at the ask. Freeze this as a second measurement now, before anyone analyses the recorded books.
   - (1b) Find the same structure in sister markets: other price-settled markets on Polymarket (weekly and monthly price levels) and on Kalshi (daily index and stock markets). Kalshi's history carries bid and ask, so those screens need no waiting.
   - (1c) Stop screens of unrelated mechanisms until this vein is measured (about three weeks).
2. **Measure return on the capital a rule can really deploy.**
   - The bank in a protocol is the capital the rule had at work at recorded quotes (95th percentile of concurrent capital), not a habitual $1,000. A signal that does not fit in the bank is skipped.
   - Every result states dollars a month beside the percent, and the size the quotes could absorb.
   - The +5% a month bar does not move, and neither does the luck test.
3. **Keep what is real: one book.**
   - A real edge that is too small alone (strategies 27 and 33 earn $7-15 a month) is not discarded. It becomes a component of one paper book with a shared bank, and the bar applies to the book.
   - Progress becomes cumulative: each real finding adds dollars instead of being a lost ticket.

## Where 5% a month can come from (to be completed with the recomputed numbers)
- Strategy 41 as screened: 186 positions of $25 at +25.2% a dollar over 7.92 months = +$1,170, about $148 a month; its protocol says at most $425 can be at work, so the same dollars are at least 35% a month on the capital used.
- The open question is size, not percent: the median taker buy behind an entry was $6.68, and the rule lost money in September-November.

## Who pays, and the number that shows they stopped
Makers and holders whose night quotes stay anchored to the last close. The number: fills per trading day at a recorded ask that still leaves 8 cents of edge.

## Probability (my estimate, before outside views)
- At least one honest pass of the +5% bar within 6 months: 12% before these changes, about 25% after.
- In dollars, if it holds: $50-150 a month on a bank of a few hundred dollars. If the vein is empty, the answer is no.

## What would refute this
All three together: the first measurement and the wider one both say NO-GO; a Kalshi screen of the same model at executable quotes is not positive; the census finds no sister family whose books show at least $25 at the best ask. Then the vein is empty and the lab should hibernate until a new model generation.

## Additions under consideration
- **A1. A second experiment on model judgment with a short hold.** Experiment E4 forecasts new Polymarket questions that end 14-150 days later, so its verdict comes around day 135. Register a twin for new questions that end within 1-13 days (same model, same 6-cent rule, same blind prompt, same exclusions), so that a few hundred bets resolve within about two months. If the model has an edge early in a market's life, the twin shows it months sooner and turns the capital several times a month; if it has none, the lab learns that sooner too.
- **A2. Close families by arithmetic.** For every family in `map.md`, compute the ceiling of the monthly return (gain per turn x turns a month x share of capital at work x leverage - costs) from the lab's own numbers. A family whose ceiling is under +5% a month is closed without another screen, and the token budget goes to the families that can reach the bar.
