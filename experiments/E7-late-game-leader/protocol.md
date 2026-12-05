# E7: the late-game leader, bought at 95-98.5¢ in the last five minutes, forward on the game record (family T)

Written 2026-12-05 by the director at the request of lead directive 5 (`reports/lead-20261205.md`), before
registration and before any forward data.
- **No price, size or result of the game record was read to build it.** The format probes
  (`screens/2026-12-05-notes-e7-build/probe_*.py`) read the game state, how many book levels each row holds, the fee
  schedule, the timing of snapshots, and the field names and close times of 8 finished games on Gamma and the CLOB.
  They printed no price, no size and no outcome.
- `power.py` in the same folder is arithmetic on assumed numbers. It reads no data.
- The tests are synthetic (`selftest.py`) or start at the moment they run, so they read no recorded snapshot.
- **When it registers:** in the first director run at least 6 hours after E6, once E6 has completed one tick without
  error (charter, "Scale"), and by 2026-12-13.

**Where the rule comes from.** Rules 1-10 are the lead's rule, frozen as written. The directive left two questions
open, and the first option is taken for both: overtime counts (`OT`), and the fill waits one recorded minute. The
directive did not settle four other points. Each is marked "(choice)" below and explained where it is used:
- the decision time of a snapshot (rule 2);
- the order's size when free cash is under $100 (rule 7);
- where the time a result was published comes from (rule 11);
- the luck statistic (Control).

**Why this is not a repeat of a dead strategy.** None of the dead favourite rules looked at the game while it was
played:
- #16 bought favourites at 90-98¢ in a market's last 48 hours, priced at the midpoint + 1¢, with a final-volume
  filter that looked ahead;
- #21, #28 and #29 bought before the game.

This rule decides on the score, the period and the clock as they are shown at the decision. There is new information
of two kinds:
- the lead's survey of persistent taker wallets (counts from their own fills), which found late-game buys of the
  leader winning;
- the game record (from 2026-12-04), which makes a test at executable prices possible.

The late-game step in Kalshi prices reported by Moshrefi (map log, 2026-12-04) was rejected because it measures time
to the game's actual end, which a trader cannot know. This rule uses only the clock shown at the decision.

## Hypothesis
- **The market.** Polymarket's moneyline markets on US games: NBA, NHL, NFL, college football (`cfb`) and men's college
  basketball (`cbb`). Each pays $1 a share to the winning team's token once Polymarket publishes the result: 15 minutes
  to 3 hours after the end in 8 games looked at on 2026-12-05 (Gamma `closedTime` against the record's `ended_seen`).
- **The claim.** In the last five minutes of regulation, or in overtime, the team ahead on the score is offered at
  95-98.5¢ more cheaply than its chance to win.
- **Who pays:**
  - holders of the leader who sell a near-certain claim a few cents early, to free cash before the result is
    published;
  - late backers of the trailing side.

  They keep paying because each game is a new market and cash tied up for an hour has a use elsewhere.
- **The evidence** (lead directive 5, from the wallets' own fills, no rule replayed): in the second half of 120 days,
  persistent taker wallets bought the leader in the last 0-2 minutes before Gamma's finish time on 137 games at a mean
  97.5¢, none lost, +2.54% a dollar (t 4.5); 2-5 minutes, 104 games at 98.2¢, none lost, +1.78% (t 3.7).
- **The number that shows whether they still pay:** fills a day at or under the price limit (`fills_per_day`), and
  the share of signals that fill (`fill_share`). If the sellers stop offering the leader at or under 98.5¢ a minute
  after the signal, fills fall toward zero, and the flow falsifier fires (Falsifier).
- **Against:**
  - 0 lost of about 240 still allows a true loss rate of about 1.2%, and break-even is about 2.4% at 97.5¢.
  - Gamma's finish time may lag the whistle, so some of the wallets' "0-2 minute" buys may have come after the end.
  - The sellers at 97.5¢ may know what the score does not show.
  - The wallets were chosen for earning, and they act within seconds; this rule acts a minute later at what is left.

## Data
All are keyless and public; the decision uses only what was recorded or published before it.
- **The game record:** `lab/gamedata/`, written by `lab/gamepull.py` from the Worker `lab-gamerec`
  (`cloud/gamerec/README.md`; the Worker reads only Polymarket's public Gamma and CLOB answers).
  - One snapshot a minute while a game is recorded: `ts` (when the CLOB's book answer arrived), `state_ts` (when Gamma's
    state answer arrived), `rows`.
  - A row is `[game_id, score, period, elapsed, live, ended, book_ts_ms, bids, asks, last_trade_price, state_upd]`.
    `bids` and `asks` are the best 10 levels of the first outcome's token as `[price, shares]`. The second outcome's
    asks are 1 − the first's bids, with the same sizes. `state_upd` is the event's `updatedAt` (rows from 2026-12-05
    03:10 UTC on).
  - `games.json` holds each game's league, slug, outcomes (first, second), tokens `t0` and `t1`, fee schedule, start
    and `ended_seen` (when the record first saw the game ended).
  - `status.json` holds `last_ts`, the newest snapshot pulled.
  - **Format, from the probes of 2026-12-05 (577 snapshots, 2026-12-04 20:55 to 2026-12-05 06:31 UTC):**
    - every gap between snapshots was 60 seconds;
    - `score` is `A-B`, and A is the first outcome (the lead: 31 of 31 finished games agree with the settled price);
    - `period` is `Q1`-`Q4`, `H1`/`H2`, `P1`-`P3`, `OT`, `End …`, `HT`, `FT`, `VFT`;
    - `elapsed` is the clock left in the period, `MM:SS` including the last minute, or empty at a break;
    - `live` and `ended` are booleans;
    - after the 03:10 UTC fix, a live state was 22-36 seconds old at the median and 96-97 at the 90th percentile;
    - all 253 games carry the fee schedule `{"exponent": 1, "rate": 0.05, "takerOnly": true}`, with fees enabled.
  - **How the record reaches the lab.** Until the secret `GAMEREC_KEY` exists, the lead's session pulls the Worker and
    pushes `lab/gamedata/` about every 3 hours. The experiment reads only the files in the repository. It never
    calls the Worker.
- **Results:** Gamma `GET /markets?slug=<slug>&closed=true` (without `closed` when that answers nothing) gives the
  market's `conditionId` and `closedTime`. Then CLOB `GET /markets/<conditionId>` gives each token's `winner` flag, as
  in E6. On 2026-12-05 all 8 finished games looked at answered on both routes, with token ids and outcomes equal to
  the record's.
- **Why each value is known at the decision:**
  - a snapshot's state and book arrived at `state_ts` and `ts`, which differ by at most 2 seconds, and the decision
    time is the later of the two;
  - the fill uses a later snapshot;
  - the cash rule (rule 7) uses only results whose publication time (Gamma `closedTime`) is at or before the decision.
- **Decisions are computed in arrears, point in time.** The record reaches the repository hours later. So the step
  processes each snapshot once the record holds the snapshot that could fill it (rule 12), and the decision at T
  still uses only what was recorded or published by T. Every decision time is after registration.

## Rules
1. **Universe:** every game in the record of the leagues `nba`, `nhl`, `nfl`, `cfb` and `cbb` (`leagues`). One market
   a game, its moneyline.
2. **Decision times:** every recorded snapshot with a decision time after the stage's start and before its end.
   - (choice) A snapshot's decision time T is the later of its `ts` and `state_ts`.
   - Within a snapshot, games are taken in increasing game id.
3. **Eligible:** a game is eligible at a snapshot when all of these hold:
   - it has no position yet;
   - `live` is true and `ended` is false;
   - `period` is exactly `Q4`, `H2`, `P3` or `OT` (`last_periods`). So `2OT`, `End Q4` and `SO` do not count;
   - `elapsed` matches `M:SS` or `MM:SS` and is at most 5:00 (`clock_max_s` 300);
   - the row holds `state_upd`, and `state_ts − state_upd` is at most 120 seconds (`state_max_age_s`);
   - `score` matches `A-B` with whole numbers, and A ≠ B.
4. **Side:** the team ahead on the score: the first outcome when A > B, else the second.
   - The leader's asks are taken from the row's book: the first outcome's asks, or 1 − its bids with the same sizes for
     the second outcome.
   - Only levels with a price strictly between 0 and 1 and a positive size count, cheapest first.
   - A row with no book (`book_ts_ms` null) has no asks.
5. **Price limit 98.5¢ (`price_limit`); floor 95¢ (`price_floor`).**
6. **Signal:** at an eligible snapshot, the leader's best ask is at least 95¢ and at most 98.5¢ (float tolerance
   10⁻⁹).
7. **Order and cash.** At a signal an order is sent for min($100, free cash), where $100 is `stake_usd`.
   - Free cash at T is the bank ($1,000) less:
     - the stakes of positions decided before T whose results were not published by T;
     - the orders already sent at this snapshot.
   - If the order would be under $5 (`stake_min_usd`), no order is sent; the signal is recorded as `cap`.
   - Results are read for this only when free cash would be under $100 without them. A position whose game the record
     had not yet seen ended by T (`ended_seen`), or, without `ended_seen`, that was decided less than 3 hours before T,
     counts as unpublished without a read: a result is published only after the game ends.
   - (choice) The order takes what free cash is left, down to $5, rather than skipping, because the directive opens a
     position "only with free cash" and lets a stake be "less" than $100.
8. **Fill** at the fill snapshot: the first recorded snapshot after T, at most 120 seconds after it
   (`fill_max_lag_s`).
   - Walk the leader's asks in that snapshot's row of the game, cheapest first, only the levels at or under 98.5¢,
     until the order's dollars are spent. A position is the dollars bought (the stake), the shares, and the average
     price = stake ÷ shares.
   - The score is not looked at again: an order sent a minute after the signal would not look either.
   - **No position** (the game may signal again at a later snapshot) when any of these holds:
     - there is no fill snapshot (`no_fill_snapshot`);
     - the game is absent from it (`absent_at_fill`);
     - its row has no book (`no_book_at_fill`);
     - no ask is at or under 98.5¢ (`no_ask_at_limit`);
     - the levels at or under 98.5¢ hold less than $5 (`thin`).
9. **Stake:** $100 a game, less when the asks under the limit hold less, or when free cash is less (rule 7), and at
   least $5. One position a game: the first signal that fills.
10. **Fee:** from the game's fee schedule in the record: shares × rate × (price × (1 − price))^exponent, at the
    position's average price, as E6 computes it.
    - It is 0 when the schedule says fees are not enabled.
    - A missing rate is 0.05, and a missing exponent is 1.
    - The record's games all show rate 0.05 and exponent 1: $0.125 on a $100 position at 97.5¢.
11. **Exit:** none. Each position is held to the result.
    - **The result** is read from Gamma and the CLOB (Data), from 10 minutes after the record's `ended_seen`, or 3
      hours after the decision when `ended_seen` is missing. At most 200 reads are made a tick.
    - **The payout:**
      - 1 a share when the bought token is flagged `winner`, and 0 when the other token is;
      - 0.5 a share when the market is closed with neither token flagged, both prices at 0.5 and orders no longer
        accepted;
      - otherwise the position stays unresolved and is never scored as lost.
    - The bought token is matched by its id (`t0` or `t1`), else by its outcome name.
    - (choice) **The publication time**, which returns cash in rule 7, is Gamma's `closedTime`. If Gamma gives none,
      it is the time the experiment first read the result, which is later than or equal to the true time.
12. **Processing.** A snapshot is processed once, in time order, when its decision time T + 120 seconds
    (`fill_max_lag_s`) is at or before the record's `last_ts`.
    - Any snapshot that could fill it is then already in the record.
    - When rule 7 needs a result to know whether cash was free, and that read fails, processing stops before that
      snapshot and resumes at the next tick.
13. **Unit:** one game (one position).
14. **Stage:** from registration to **2027-01-03 12:00 UTC** (`stage_end`).
    - That is 28 days if registered on 2026-12-06 at 12:00 UTC.
    - A confirming stage lasts as long as the first, from `confirm_start` in `lab/registry.json`.

## Costs
- **Primary:** the walked asks of the fill snapshot, so every buy pays the spread in full, plus the record's taker fee
  (rule 10). Makers' rebates are not counted.
- **Stress:** every fill 1¢ worse (`stress_add`), with the fee at that price.
- **Funding:** none (paper cash). **Model calls:** none.

## Control
**Cash, at 0.** Beating 0 after the ask and the fee means beating the market's own price, which has zero expected
profit if it is fair. The unit is a game; the games are separate events.

**The luck statistic `t`** (choice) is the smaller of two numbers, over the resolved positions:
1. **the t of the per-game P&L in dollars:** mean ÷ (sd ÷ √n);
2. **the z of an exact binomial test of the losses:**
   - Every position's break-even loss rate is its win per dollar ÷ (win + loss per dollar).
   - The pooled break-even rate q\* weights them by stake. It is the loss rate at which the book's expected P&L is
     zero.
   - Losses are the positions that paid less than $1 a share, so a 0.5 payout counts as a loss here.
   - p = P(Binomial(n, q\*) ≤ the losses seen), and z = Φ⁻¹(1 − p).

Why the second number: a position wins about $2.4 or loses about $100. Over a run of wins the sd of the P&L is only
the spread of the small wins, so (1) can be very large while the loss rate is still unknown. At 97.5¢, 112 wins in a
row pass (1) easily, yet a strategy that loses 2.38% of the time, which is break-even, produces such a run 7% of the
time. The binomial test asks how unlikely the losses seen are if the true loss rate were break-even. Taking the
smaller of the two only makes the test stricter.

**Reported for information, not part of the bar:**
- (1) and (2) separately, with q\*, the losses, and the loss rate;
- P&L by league;
- at stress costs;
- signals and why signals did not fill;
- the depth under the limit at each fill, and the P&L had each position been $600 (`capacity_probe_usd`).

## Bar
**The luck bar** uses N = the number of experiments ever registered: 6 with this one if E6 registers first (E1, E3,
E4, E5, E6, E7), so max(2.0, √(2 ln 6)) = 2.0. It stays 2.0 up to N = 7.

Over the stage of D days (D = (stage end − registration) ÷ 1 day; 28 if registered on 2026-12-06 at 12:00 UTC), at
primary costs, all four must hold:
1. **Money:** net on the $1,000 bank ≥ +20% a month pro-rated: **$1,000 × 0.20 × D ÷ 30** ($186.67 at D = 28,
   `money_bar_usd`). `metrics` reports `net_usd` and `usd_month` beside `net_pct`, the largest stake the quotes
   absorbed, and the dollars the asks under the limit held at each fill.
2. **Not luck:** `t` (Control) ≥ max(2.0, √(2 ln N)).
3. **Not one bet:** net without the single best game ≥ +10% a month pro-rated, **$1,000 × 0.10 × D ÷ 30** ($93.33 at
   D = 28). Each game is its own event, so the best game is the best event cluster.
4. **Not just exposure:** each position is a bet on one game's winner, held about an hour. It holds no asset that
   could simply be held instead, and the control is cash.

**"Real, too small":** t ≥ 2.0 and net > 0 at stress costs, with condition 1 failing.

## Falsifier
`metrics` sets `falsified` if either holds:
- **The sellers stopped paying (the mechanism's number):** once the processed record spans at least 7 days from the
  stage's start (`falsifier_flow_days`), fills ÷ processed days < 2.0 (`falsifier_flow_min_per_day`). A day the record
  missed counts as a day with no fills.
- **The bets lose:** at least 3 (`falsifier_loss_max`) of the first 60 positions by decision time
  (`falsifier_loss_first_n`) resolved as lost. That is 5%, twice break-even.

## Early stop
`step` records both tests once per checkpoint, in `state/checkpoints.jsonl`:
- **When:** at the first tick at or after stage day 7, 14, 21 and 28 (`checkpoint_days`).
- **On what:** the book as it stands, at primary costs.
- **Minimum:** at least 30 resolved positions (`min_units_for_flags`).

**Early pass (`early_pass`):** at a checkpoint with e days elapsed, all of these hold:
- net on the bank ≥ +20% × e ÷ 30;
- net without the best game ≥ +10% × e ÷ 30;
- t (Control) ≥ max(2.0, √(2 ln N)) + 1.0, which is 3.0 while N ≤ 7. With no loss at 97.5¢ this needs about 275 games.

**Futility (`futile`):**
- The optimistic game is m + 1.3 × se (`futility_se_mult`), where m is the mean P&L of a resolved game and se its
  standard error.
- The projected end net is (realized P&L + the optimistic game × the fills a processed day so far × the days left to
  the end) ÷ $1,000.
- The flag is raised if that projection is below the money bar of the whole stage.

## Power
This is a deadline stage (charter, "Scale", Length, added 2026-12-04): it registers by 2026-12-13 and ends by
2027-01-03. **Its chance to reach the luck bar is unknown**, because no screen or measurement of this rule's fills
exists:
- the game record began on 2026-12-04;
- no history holds in-game books with sizes;
- the wallets' fills are not this rule's.

The charter allows registration on these terms when the protocol says why the chance is unknown. What can be said
now:
- **Units:** the stage's games with a position, about 28 × the fills a day. The lead guessed 8 a day (about 224); the
  record's universe is about 40-80 games a day in December. The flow is what the stage measures first.
- **One unit at the lead's prices** (97.5¢, fee $0.125 a $100 position):
  - a win pays +2.44% of the stake, and a loss costs 100.1%;
  - break-even is a loss rate of 2.38%;
  - at a true loss rate q, the mean is (1 − q) × 2.44% − q × 100.1% a dollar, and the sd about √(q(1 − q)) × 1.03.
- **At stress costs** (every fill 1¢ worse: 98.5¢):
  - a win pays +1.45%, and break-even is a loss rate of 1.43%;
  - at q = 1%, the mean is +0.43% a dollar and the sd 0.101;
  - units needed = ((2.0 + 0.84) × 0.101 ÷ 0.0043)² ≈ 4,400 games. No stage of 180 days holds that.
- **At primary costs:**
  - q = 1%: mean +1.41% a dollar, sd 0.102, units needed ((2.84 × 0.102) ÷ 0.0141)² ≈ 420;
  - q = 0.5%: mean +1.93%, sd 0.073, units needed about 115.

  These use the ordinary t. The binomial guard asks for more.
- **The chance of a pass, by simulation** (`screens/2026-12-05-notes-e7-build/power.py`, 20,000 stages a cell):
  - all four conditions above with this protocol's `t`;
  - $100 positions filled at 97.5¢, over 28 days:

  | True loss rate | 4 fills a day | 8 a day | 12 a day | 16 a day |
  |---|---|---|---|---|
  | 0% | 0% | 100% | 100% | 100% |
  | 0.5% | 0% | 32% | 76% | 92% |
  | 1.0% | 0% | 10% | 34% | 53% |
  | 1.5% | 0% | 3% | 12% | 20% |
  | 2.0% | 0% | 1% | 4% | 5% |

  At 4 fills a day even a rule that never loses fails: 112 wins in a row do not reach z ≥ 2.0 against a break-even
  loss rate of 2.4%, and about 160 are needed. Fills spread over 95-98¢ (mean 96.5¢) widen the margin: at q = 1%,
  59% at 8 a day and 75% at 12 (same file).
- **So the stage answers firmly whether the fills exist at one minute and at what price.** It answers the loss rate
  only roughly, as the lead wrote. A real effect at q ≈ 1% with 8 fills a day would most likely end as "not
  confirmed".
- **The money bar:** at q = 1% and $100 fills at 97.5¢, $186.67 over 28 days needs about 133 games (4.7 a day). The
  stake shrinks where the asks under the limit hold less than $100.
- **Bank: $1,000**, set by the lead before any book was read: the cap on the capital at work at one moment (rule 7),
  ten full $100 positions. A position's capital is at work from its decision to the publication of its result.

## Stop
- The stage ends at 2027-01-03 12:00 UTC, with checkpoints on days 7, 14, 21 and 28.
- The observer judges at the flags and at the end, against the Bar. The lab's deadline answer on 2027-01-04 reads
  E7's `metrics`.
  - Results of the last games are published within hours of the end; `metrics` shows open positions
    (`open_positions`), and how far the record has been processed (`processed_through`, `record_through`).
  - The result is final when they are all resolved and the record is processed to the end.
- A pass starts a confirming stage of the same length with the same files.
- Otherwise the experiment closes.
