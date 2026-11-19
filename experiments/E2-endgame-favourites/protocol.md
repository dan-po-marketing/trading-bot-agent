# E2: end-game favourites on Polymarket (family E)

Written 2026-11-18 by the director. No outcome of any market traded under these rules had been looked at. Every number below is in `params.json`, frozen with this file.

The folder began as `E2-funding-spread`, created for feasibility work on family I, which that work ruled out. It was renamed before registration (`README.md`). Nothing in the code depends on the folder's name.

## Hypothesis
**The favourite-longshot bias at the top of the price range.** In the last two days before a binary market's scheduled end, the outcome priced at 90-98¢ wins more often than its price says. Buying it at the ask and holding to resolution earns more than the taker fee and the spread.

**Who pays, and why they keep paying:**
- **Longshot buyers** pay for lottery-like payoffs. In a binary market the two sides sum to about $1, so their demand lifts the longshot and depresses the favourite.
- **Holders of the favourite** sell before resolution to free their capital, or to avoid waiting through resolution and disputes.

Both are preferences and capital constraints, not mistakes that arbitrage removes quickly. The capital lock and the tail risk also limit how much yield-seeking money competes the edge away.

**Evidence for:**
- Kalshi: in more than 300,000 contracts, expensive contracts win slightly more often than their price, and 95¢ contracts win about 98% (Bürgi, Deng & Whelan, CEPR/VoxEU).
- Polymarket political markets are priced too close to 50% (Le 2026, slope 1.31).
- The classic favourite-longshot bias in betting markets.

**Evidence against:** the lab's Check A (`knowledge/strategies.md` #14, soft no). On Polymarket, favourites at 60-95¢ won less often than their price, and at 90-95¢ they won 90.2% against a price of 92.7%. But that sample was filtered on final volume, which looks ahead and over-samples upsets. Its revival condition was volume measured before entry, on fresh data.

**What is new against #14:**
- forward data, so every market is fresh and volume is the volume known at entry;
- a different segment, at most 48 h before the end and 90-98¢;
- the Kalshi evidence;
- exact per-market taker fees, published by Polymarket in each market's `feeSchedule`.

## Data
All sources are public and keyless, and all were reached from a GitHub runner on 2026-11-18 by the probes in `dev/`. Each value is read at the decision time and recorded with that time. Order books are live-only, so nothing is reconstructed afterwards.
- **Candidates:** `gamma-api.polymarket.com/markets`, with `closed=false`, `end_date_min` = now, `end_date_max` = now + 48 h and `volume_num_min` = 1,000, in pages of 100. It gives each market's outcomes, outcome prices, CLOB token ids, end date, lifetime volume at that moment, event id, `feesEnabled` and `feeSchedule`.
  - gamma returns at most 2,100 rows per query (offset 2,100 answers 422).
  - So the 48 h window is listed in slices of `listing_slice_hours` (6 h). A slice that fills `max_listing_pages` (21) pages is split in two until each slice fits.
- **Prices:** `clob.polymarket.com/book?token_id=…`, the visible asks and bids at the decision time.
- **Resolution:**
  - `clob.polymarket.com/markets/{conditionId}`: a token with `winner: true` means the market is resolved, and it pays $1 a share.
  - Fallback for 50-50 resolutions: gamma `markets?id=…&closed=true`, with outcome prices exactly 0.5 and 0.5 for at least `settle_fallback_hours` (24) after the market closed.

## Rules
1. **Decision times.** Every lab tick from registration to the stage end. Ticks are irregular, 2-10 hours apart. At each tick the step settles first, then buys.
2. **Settle.** For every open position:
   - if the CLOB market shows a winner token, the position pays $1 a share if its token won and $0 otherwise;
   - otherwise apply the 50-50 fallback in Data, at $0.50 a share;
   - otherwise mark the position at its token's best bid: $0 if the book has no bids, and the previous mark if the book is gone (closed, awaiting its winner flag).
3. **Candidates.** Markets from the candidate query that meet all of these:
   - exactly two outcomes;
   - `enableOrderBook` and `acceptingOrders` both true;
   - end date in (now, now + 48 h];
   - lifetime volume at the decision time ≥ $1,000;
   - not already bought in this experiment. Each market is bought at most once, ever.
4. **Favourite.** The outcome whose gamma price is at least `prefilter_lo` (0.85). Its CLOB book is read, and it qualifies only if:
   - its best (lowest) ask a satisfies 0.90 ≤ a ≤ 0.98;
   - its best bid is at most `max_spread` (0.03) below a. A book with no bids, or a wider one, is skipped as "wide".

   The hypothesis concerns the market's consensus price. In a wide book the ask is far from that consensus, and buying there tests the spread rather than the bias. This limit was set from the visible spreads in the 2026-11-18 test run, before any outcome existed: marked at the bid, that run's book stood at −4.1% at once, mostly from 5-6¢ spreads in culture and weather markets.
5. **Order.**
   - Buy `stake_usd` ($10) of the favourite by walking the asks from the best ask, using only levels priced ≤ a + `max_ask_walk` (0.01).
   - If those levels hold less than $10, or the shares would be below the book's `min_order_size`, the market is skipped as "thin".
   - Fill price = the volume-weighted average of the levels taken. Shares = $10 ÷ fill price.
6. **Limits.**
   - Candidates are processed in order of end date, soonest first, then by market id.
   - A buy is skipped if cash is below $10 plus the fee ("no cash").
   - A buy is skipped if the event has already received `max_event_usd` ($30) of stakes in this stage, settled or not ("event cap").
7. **Hold.** Positions are held to resolution. There are no stops and no early exits.
8. **Accounting.**
   - Cash starts at the $1,000 bank.
   - Buying costs stake + fee. Settling pays shares × payout.
   - Equity = cash + Σ shares × mark over open positions.
9. **The stage** runs `forward_days` (28) from registration. Positions are bought only within it.
   - The stage closes at the first tick at or after its end. Positions still open are marked at their best bid then.
   - Resolutions recorded after the close never change the stage's result.
   - A confirming stage repeats the same rules over its own window, read from `confirm_start` in `lab/registry.json`, with only its own positions.

## Costs
- **Fees, primary:** each market's own taker fee, from its `feeSchedule` at the decision time: fee = shares × rate × (p × (1 − p))^exponent, at the fill price p.
  - For exponent 1 this is Polymarket's published formula, fee = C × feeRate × p × (1 − p). The coefficients change on 2026-11-20 23:59 UTC, and reading them per market at each decision applies the schedule actually in force.
  - If `feesEnabled` is false the fee is 0.
  - If the schedule is missing, the rate is `default_fee_rate` (0.05) with exponent 1.
- **Spread and slippage:** paid in full, because every buy fills at the visible asks (rule 5).
- **Stress level:**
  - an extra `stress_extra_per_share` (1¢) on every share bought;
  - fees at `stress_fee_rate` (0.07), the highest pre-change coefficient, with exponent 1.
- **Not charged:** maker rebates and gas. Paper fills need no gas, and rebates require 30-day volume tiers this book would not reach.

## Control
**Cash, at 0%.** If prices are calibrated, each bet's expected net return is minus its fee, so beating 0 is stricter than beating the calibrated-price null.

**The test statistic** is the t of resolved positions' net returns per dollar (payout − cost − fee) ÷ (cost + fee), with standard errors clustered on correlation clusters:
- the event id;
- for markets whose fee type is crypto, the UTC calendar day of the market's end instead, because crypto price markets ending on one day move together.

`metrics` also reports the calibration gap, win rate − average fill price, with the same clustered t.

## Bar
The luck bar is computed with N = the number of experiments ever registered: 2 at registration, so max(2.0, √(2 ln 2)) = 2.0, rising if more are registered before the verdict.

Over the 28-day stage, at primary costs, every condition must hold:
1. **Money:** net return on the $1,000 bank ≥ +4.67% (+5% a month pro-rated over 28 days), with open positions marked at the bid.
2. **Not luck:** the clustered t (Control) ≥ max(2.0, √(2 ln N)).
3. **Not one bet:** net without the single best cluster's total P&L ≥ +2.33% (+2.5% a month pro-rated).
4. **Not just exposure:** no position is a holding of an asset. To show that crypto price markets do not carry the result, `metrics` reports net P&L by fee type. Condition 1 must still hold without the crypto clusters.

**"Real, too small":** clustered t ≥ 2.0 and net > 0 at stress costs, with condition 1 failing.

## Falsifier
From stage day 7, `metrics` sets the falsified flag if all three hold:
- at least `falsifier_min_resolved` (150) positions have resolved;
- the bank's net is below 0;
- resolved favourites won less often than their average fill price.

That is the opposite of the hypothesis, after enough units to see it.

## Early stop
`step` records both tests once per weekly checkpoint, in `state/checkpoints.jsonl`.
- **When:** the first tick at or after stage days 7, 14 and 21 (`checkpoint_days`).
- **On what:** the book as it stands then, at primary costs, with open positions at their best bid.
- `metrics` raises the flags from the latest checkpoint of the current stage. A confirming stage keeps its own rows.

**Early pass (`early_pass`):** at a checkpoint with e days elapsed, all of these hold:
- net on the $1,000 bank ≥ +5% × e ÷ 30 (`money_bar_month`);
- the same net without the crypto clusters ≥ +5% × e ÷ 30;
- net without the single best cluster ≥ +2.5% × e ÷ 30 (`wo_best_bar_month`);
- the clustered t (Control) ≥ max(2.0, √(2 ln N)) + 1.0 (`early_pass_luck_add`), with N the number of experiments ever registered at that moment.

**Futility (`futile`):** evaluated only with at least 30 resolved clusters (`futility_min_clusters`):
- m is the clustered mean per-dollar net of resolved positions, and se is its clustered standard error;
- the optimistic edge is e⁺ = m + 1.3 × se (`futility_z`);
- the pace is the dollars staked so far ÷ the days elapsed;
- the projected end net = (realized P&L of resolved positions + e⁺ × (stakes in open positions + pace × days left)) ÷ $1,000;
- the flag is raised if the projected end net is below +4.67%, the stage's money bar.

Money is not the binding condition here (Power), so this test fires only when the resolved edge is clearly negative. In a synthetic check (`dev/e2_early_stop_check.py`, 400 positions over 8 days):
- a 90% win rate at a 0.95 fill raised `futile`;
- a 95.2% win rate raised nothing;
- a 99.5% win rate raised `early_pass`.

## Power
- **Units:** resolved positions, grouped into correlation clusters.
- **Supply, measured with this code** (test run on an empty state, 2026-11-18 21:10 UTC, `dev/e2_double_run_check.py`):
  - 807 markets listed; 109 with the favourite's ask in band, 37 of them skipped as wide;
  - 72 bought, in 50 events. Mean spread at entry 1.4¢; mean fee 0.26% a dollar;
  - a second run 51 s later bought 1 new market and duplicated none.
- **Capacity:** the stock of eligible markets turns over about daily, so about 70 new eligible markets a day. The $1,000 bank carries about 80 positions a day at $10 each, holding about 1.2 days. Ticks 2-10 h apart will miss short band entries, so expect 40-70 positions a day: over 28 days roughly 1,100-2,000 positions in roughly 700-1,300 clusters.
- **Noise:** a $1 bet at fill price p has a per-dollar standard deviation of √(p(1 − p)) ÷ p, about 0.22 over the observed fills (0.90-0.98, mean about 0.95). With about 900 clusters the standard error is about 0.22 ÷ √900 ≈ 0.75%.
- **Detectable edge:** t = 2 needs about +1.5% a dollar, and 80% power needs about +2.1%.
  - Kalshi's 98% wins at 95¢ is +3.2% before fees (about +2.9% after), detected with about 95% power.
  - The band-average edge the Kalshi curve implies, about +2% after fees, is detected with about 75% power.
- **Why 28 days and not the 21-day default:** 21 days would give about 650 clusters and a standard error of about 0.87%. That is only about 60% power at +2%. The charter allows up to 42 days when the power calculation needs it, and 28 days is the shortest stage that reaches about 75%.
- **What it cannot detect:** an edge of about +1% a dollar or less. That would show as "real, too small" at best, or "done".
- **Money is not the binding condition.** About $700 deployed, turning over every 1.2 days, earns about +0.6% of the bank a day per 1% of edge, so +4.67% in 28 days needs only about +0.3% a dollar. The t is the binding condition.

## Stop
- The stage ends 28 days after registration, with checkpoints after days 7, 14 and 21.
- The observer judges at the checkpoints and at the end, against the Bar.
- A pass starts a 28-day confirming stage with the same files.
- Otherwise the experiment closes, and open positions stay marked at the bid as of the close.
