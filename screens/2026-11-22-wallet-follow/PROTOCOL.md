# Screen L1: following Polymarket wallets that were good before (family L)

Written 2026-11-22, before any data below was downloaded. Zero LLM tokens: compute only, run from Daniel's Mac.
A development screen: it never counts toward the lab's bar (charter, "Funnel"). It decides whether family L earns
a forward experiment under the charter's three registration conditions.

## Why now
Family L has the map's highest P (5%) and was blocked only by data. On 2026-11-22 the "block" turned out to be
Polymarket retiring Data API v1. Data API v2 answers keyless from the Mac and from a US runner (`knowledge/LEARNINGS.md`,
"Ops"). Daniel's Orchestrator session asked for the next direction under the new charter; this is it.

## Hypothesis
Some Polymarket wallets know more than the price, or trade better (faster news, better models, insiders). If their
skill persists, a follower who buys what they buy, after a delay and at the taker's price, keeps part of their edge.
Who pays: the other side of their trades, mostly retail. Why it could last: the follower is small and late, so it
does not compete with the wallets it follows.

## Order, and what it proves
1. **This commit:** this protocol and all code in this folder. No wallet, trade or price data has been downloaded.
2. **The selected wallets** (`wallets.json`), chosen only from trades up to 2026-09-30 23:59:59 UTC and markets
   resolved by then. They are committed before any trade after 2026-09-30 is requested.
3. **The result**, from the test window's trades and prices.

## Data (all keyless GET)
- Gamma `/markets` (market list, `conditionId`, `endDate`, `closedTime`, `outcomePrices`, `feeSchedule`, event slug).
- Data API v2 `/v2/trades` (fills with `proxy_wallet`, `side`, `size`, `price`, `token_id`, `timestamp`).
- Data API v2 `/v2/prices-history` with `as_of` (the latest observation at or before an instant).
- Every response is cached in SQLite in the session scratchpad, so a rerun costs nothing.

## Formation: who counts as skilled (`formation.py`, `select_wallets.py`)
**Markets.** Gamma markets with `endDate` from 2026-07-01 to 2026-09-30, `closedTime` on or before 2026-09-30,
`volumeNum` ≥ $50,000, resolved to prices of 0, 0.5 or 1. Excluded: the short crypto "Up or Down" series (slug
containing `updown` or `up-or-down`, or a title containing "Up or Down"), because a delayed follower cannot trade them.

**Candidate pool.**
- A fixed-seed sample (seed 20261122) of 1,000 of those markets. Their tapes (`/v2/trades?condition=...&taker_only=false`),
  up to 300 pages of 1,000 fills each, newest first.
- Fills after 2026-09-30 23:59:59 UTC are dropped.
- A wallet enters the pool if it has fills in at least 3 of the sampled markets. The pool is capped at the 4,000
  wallets with the most sampled markets (ties by address).

**Each pool wallet's formation record.**
- `/v2/trades?user=W&taker_only=false&start=2026-07-01&end=2026-09-30 23:59:59`, up to 20 pages of 1,000.
- A wallet with more than 20,000 fills in the window is excluded: an automated market maker that cannot be followed.
- A wallet whose record request still fails after 3 attempts (timeouts; added 2026-11-23 during the download, before
  any scoring) is excluded and counted in `wallets.json`.
- PnL per wallet and market, for markets resolved by 2026-09-30 and not in the excluded series (any volume): sell
  proceeds − buy cost + net shares × payout. Payout per token comes from Gamma's `clobTokenIds` and `outcomePrices`.
  Splits and merges cancel out of this formula, and fees are ignored here.
- Markets not resolved by 2026-09-30 are left out of formation.

**Selection.**
- Eligible: at least 20 distinct events (Gamma event slug) with a resolved position, total buy cost ≥ $1,000, and
  total PnL > 0.
- Score: the t-statistic of the wallet's per-event return (event PnL ÷ event buy cost, each event weighted equally).
- **Followed:** the 50 eligible wallets with the highest score.
- **Control:** 50 wallets drawn with seed 20261123 from the eligible wallets ranked below 100th, the unselected baseline.

## Test: following them (`test_pull.py`, `evaluate.py`)
**Signals.**
- Each followed and control wallet's taker buys from 2026-10-01 00:00 to 2026-11-07 23:59:59 UTC
  (`/v2/trades?user=W&taker_only=true&side=BUY&start&end`).
- Buys of the same token by the same wallet within 60 minutes of the first form one signal, at the first fill's time t0.
- Dropped: excluded series (as above); markets whose `endDate` is before t0 + delay.

**Entry.**
- Price p = `/v2/prices-history?token_id=...&as_of=t0+delay`.
- Skipped if p is missing, older than 60 minutes at t0 + delay, p ≤ 0.01, or p + h ≥ 0.99.
- Cost per share: half-spread h, plus the market's taker fee `rate × (p(1 − p))^exponent` from its `feeSchedule`
  (0 when fees are off).
  - Primary: h = 1¢.
  - Stress: h = 2¢.
- Stake: $1 per signal.

**Exit.** Held to resolution. A market still unresolved on 2026-11-22 is marked at `as_of` 2026-11-22 00:00 UTC.
The share of signals marked this way is reported.

**Delays.** 1 hour (primary) and 6 hours (the GitHub runner's cadence).

**Return per signal:** payout × shares − 1, where shares = 1 ÷ (p + h + fee).

## Statistics
- Mean return per $1, t clustered by event (`common.clustered_t`).
- The same for the control wallets; the difference with Welch's t on event-level means.
- Without the single best event.
- **Monthly on a bank** (for the money bar), for information: net PnL per calendar month ÷ the peak dollars at risk
  at once.
- **Validation of the entry price:** for 100 fixed-seed signals, the median price of other taker buys of that token
  within ±10 minutes of t0 + delay, against p.

## Bar (fixed here)
**PASS-SCREEN** when all of these hold at the 1-hour delay and stress costs:
1. the followed wallets' mean return per $1 is above 0 with clustered t ≥ 2.0 (the first L test: max(2, √(2 ln 1)));
2. it beats the control: followed minus control is above 0 with Welch t ≥ 1.0;
3. without its best event the mean stays above 0.

**FAIL** otherwise. A FAIL gives strategy row "dev-dead" and L's P goes down in the map.

**After a PASS-SCREEN**, registration still needs the charter's power condition. The forward units per 21 days are
estimated from the test window's signal rate, and n = (2.84 × sd ÷ effect)² must fit within a 42-day stage. If it
does not, the result is "real, not forward-testable", and the lab does not register it.

**VOID** if fewer than 25 followed wallets have any signal, or if more than 30% of signals lack an entry price.

## Power (before data)
- A $1 bet at price p pays 1/p − 1 or −1, so its sd is about √((1 − p)/p): about 1 at p = 0.5.
- t ≥ 2 at 80% power needs n ≈ (2.84 ÷ edge)² independent events: about 3,200 for a 5% edge per $1, and about 800 for
  10%.
- The test window is 38 days. 50 wallets need about 20 signals each on distinct events to see a 10% edge. Fewer
  signals mean only a larger edge is visible, and the report says which.

## Cost
- Zero LLM tokens.
- Time: about 1,000 market tapes plus up to 4,000 wallet records, about 2.4 s a page.
  That is a few hours in the background on the Mac.
- Data API v2's published limit is 1,000 requests per 10 s; the screen stays at or below 25 per second (raised
  from 8 on 2026-11-23 for the price step; a quarter of the limit). Gamma stays at
  4 per second (`polymarket.md` #18).
