# Screen 2026-11-26: resting bids on heavy sports favourites before the game (Polymarket, family K)

Written by the director on 2026-11-26, about 01:10 UTC, before any data from the window below were downloaded. No
probe was run for this screen. The field meanings come from screens #26, #28 and #29 (`LEARNINGS.md`, "Ops").

This is a development screen (charter, "Funnel"). It never counts toward any bar. It is screen S = 16, so it passes
only at t ≥ max(2, √(2 ln 16)) = 2.35.

The director role cannot run `git commit`. Every phase of `screen.py` therefore first appends this file's sha256 and
the time to `protocol-hashes.jsonl` in this folder, which the workflow commits, so any later edit would show.

## Why this screen
- **#29's revive condition holds for a maker.** #29 (3,065 games, 08-01..11-08) found that heavy sports favourites
  were cheap at the bare midpoint: they won 92.4% against a 90.7¢ midpoint (+2.1% a dollar, t 4.54). #28 found the
  same on 400 November games (+4.6%, t 3.16). A taker cannot keep this, because the ask sits about 2¢ above the
  midpoint. #29's revive condition reads: "Only with entries near the midpoint". A resting bid just below the midpoint
  is the only way to enter there.
- **A new argument for family K.** Both earlier maker screens died of adverse selection, but neither had a measured
  premium at the midpoint to protect:
  - #20 bid on Kalshi's 60-95¢ favourites, where the touch itself was overpriced;
  - #26 sold weather long shots, whose premium was about 1¢.
  - Here the premium is about 2¢, with t above 3 in two samples.
- **Not an excluded design.** The map excludes single-feature *taker* rules on Polymarket midpoints. This is a maker
  rule, and every fill is evidenced by a real trade.
- **Venue:** Polymarket, which Daniel can use.
- **Rank:** after H closed (2026-11-26), G (1.0), C (0.67) and J (0.5) rank higher, but none has a design that passes
  the director's five rules and the power condition (report `director-20261126-0045.md`). K is the best of the
  0.33 group that can be replayed at zero tokens with honest fills.

## Hypothesis
Sports bettors overpay for long shots, so heavy favourites trade a little cheap (the favourite-longshot bias).
- **The trade:** a maker who rests a bid ½-1½¢ below the favourite's midpoint before the game earns that premium. It
  also earns part of the spread instead of paying it.
- **Who pays:** people who sell the favourite or buy the underdog across the spread: fans and lottery buyers.
- **Why they might keep paying:** lottery preference and fandom, over thousands of games a month. Makers must carry
  the game's risk.
- **What could kill it:** adverse selection. A resting bid on the favourite fills when someone sells it, and that
  happens more often when news hurts the favourite (injuries, line-ups). That killed #20 and #26.

## Data (keyless GET, reachable from a US runner)
- **Games:** gamma `/events?tag_slug=sports&closed=<true|false>&end_date_min&end_date_max`, one UTC day at a time, in
  6-hour slices split further when a slice fills (as #29). Games are grouped by `gameId`; the league is
  `sport.sport`.
- **Listing reach:** end dates from 2026-10-01 to 2026-12-04, ten days past the window, because an event's `endDate`
  can lie up to 8 days after the start. Only the start decides membership.
- **Markets used:** the game's `moneyline` markets: one two-outcome market, or soccer's three Yes/No markets. Any other
  shape is skipped and counted.
- **Start S:** the moneyline market's `gameStartTime`.
- **Tick:** the market's `orderPriceMinTickSize` (0.01 when missing).
- **Outcome:** each token's final `outcomePrices` (1, 0, or 0.5 for a void). Unresolved markets are counted and
  dropped.
- **Midpoints:** CLOB `/prices-history?market=<token 0>&fidelity=1` from S − 27 h to S − 1 h. Each market's history
  is stored as the rule reads it: for each decision time T, the last point at or before T, if at most 60 minutes old.
- **Trades:** Data API v2 `/v2/trades?condition=<conditionId>&taker_only=false`, the whole tape newest first by cursor,
  until it reaches S − 27 h. It holds every fill, taker rows and maker rows. Rows from S − 26 h to S − 1 h are kept.
- **Cache:** `experiments/_screens/cache/2026-11-26-sports-maker/`, which git ignores.

## Universe
Every game with a `gameId`, a moneyline market of a known shape, all markets resolved, and S from **2026-10-01 00:00
to 2026-11-24 00:00 UTC** (54 days), all sports and leagues.
- **Why this window:** the most recent 54 days whose games have all resolved. Their sports mix (college and
  professional basketball, ice hockey, American football, soccer, tennis, esports) is closest to a December forward
  stage. The length fits one director run.
- **Known overlap:** #29 (to 11-08) and #28 (11-09..11-22) measured the midpoint premium on part of these games. So
  this screen tests whether a maker's fills keep the premium, not whether the premium exists. A forward stage would
  run on fresh games.

## Rule (maker)
1. **Decision times:** every full UTC hour T with S − 26 h ≤ T ≤ S − 2 h (pre-game only).
2. **Side** of each moneyline market at T: from the token-0 midpoint m (the last history point at or before T, at most
   60 minutes old; none, no order), the side is token 0 if m ≥ 0.5, else token 1. The side's midpoint is
   sm = m or 1 − m.
3. **Eligible:** 0.88 ≤ sm ≤ 0.97. At each T, a game without a position quotes one market: the eligible one with the
   highest sm (ties: the lowest market id).
4. **Order:** a bid for the side's token at b = sm − 0.005, rounded down to the market's tick, for **$10**, which is
   10 ÷ b shares. It rests for one hour, (T, T + 1 h].
5. **Fill (trade-through):** count the rows of the full tape in (T, T + 1 h] that show a seller reaching below our
   price:
   - a BUY of the side's token at a price below b, or
   - a SELL of the other token at a price above 1 − b.
   - Either row means a sell order at a price below b met a buyer, so our better bid at b would have filled first.
     This holds whether the row is the taker's or a maker's. A taker BUY below b means an ask below b was resting; when
     it was posted, it would have crossed our bid.
   - Filled shares = min(10 ÷ b, the sum of those rows' sizes). If anything filled, that is the game's position: the
     filled shares at b. The game gets no further orders. Otherwise the next hour's order replaces this one, at the
     new midpoint.
6. **Hold** to resolution. A share pays the side token's final price.

## Bank
$1,000. Positions in time order across games. A position is cut to the money not held in open positions, and skipped
when none is free. Money returns at the market's `closedTime`.

## Costs
- **Primary:** no fee. Polymarket charges makers nothing. Maker rebates and liquidity rewards are left out.
- **Stress:** a separate replay with two changes:
  - fills count only from rows at least 1¢ beyond the bid (a BUY of the side at b − 0.01 or less, or a SELL of the
    other token at 1 − b + 0.01 or more);
  - 0.5¢ a share is added to the price.

## Control (pre-registered)
**Cash, at 0%.** The rule's exposure is to game outcomes, not to a market index. The t against the control is the t
of the mean against 0.

Reported for information, not in the gate:
- **Taker baseline:** every eligible game at its first eligible hour, bought at sm + 0.02 (the ask gap #29 measured)
  plus the market's own fee, rate × p(1 − p) a share.
- **Unselected midpoint baseline:** the same games and hours at sm, no fee.
- **Adverse selection:** the midpoint return at the first eligible hour for games that filled against games that
  never filled.

## Statistics
- **Unit:** a position's net per dollar, (shares × payout − cost) ÷ cost.
- **t:** clustered by game start date (UTC), and by game (one position a game).
- **Reported:** positions, games eligible and the share that filled, the win rate against the mean price, net a dollar
  at primary and stress, bank P&L, peak open money, monthly return on $1,000 with and without the best date. Cuts by
  league (10 largest, others pooled), price band (87-90¢, 90-93¢, 93-97¢), hours before the start, moneyline shape and
  halves (start before or after 2026-10-28).

## Gate (decided now)
**PASS-SCREEN** when all four hold:
1. the mean net per dollar at primary is above 0, with min(t by date, t by game) ≥ 2.35;
2. the mean net per dollar at stress is above 0;
3. it beats the control: the bank's primary P&L is above 0;
4. **money:** the bank's primary monthly return is at least +5% on $1,000, and at least +2.5% without the best date.

**FAIL** otherwise: a "dev-dead" row in `knowledge/strategies.md`, a reason in `knowledge/plain.json`, and K's P
revised in the map.

**VOID** (no verdict) when there are fewer than 500 primary positions, or more than 10% of the markets whose tape was
needed lack a complete tape, or more than 10% of the universe's midpoint-history requests failed. An empty history is
not a failure.

**Unfinished downloads:** the screen is scored only on the whole window. If the downloads cannot finish in this run,
the next director run finishes them and scores. Nothing is scored on part of the window.

**After a PASS,** registration still needs the charter's three conditions: venue (Polymarket), stress net positive
(gate 2), and power within a stage of at most 42 days. The forward version would run this exact rule, catching up
each tick from the same public sources.

## Power (before data)
- **Supply:** #29 found about 31 taker positions a day, which needed a taker in the hour before. A maker needs only an
  eligible midpoint, so more games quote, but only some fill. Expect about 15-45 fills a day, so 800-2,400 positions
  over 54 days.
- **Per position:** at about 91¢ the sd is about 0.3 a dollar. In #28, clustering by date inflated the variance by
  about 1.66, so the date se is about 1.3 times the game se.
- **What the screen can see:** with 1,500 positions the date se is about 1.0% a dollar. The bar (t ≥ 2.35) is reached
  at about +2.4% a dollar, with 80% power at about +3.3%.
- **What the hypothesis expects:** the 2¢ premium plus the ½-1½¢ below the midpoint is about +3.3% a dollar before
  adverse selection. So the screen passes only if adverse selection takes little of it.
- **Forward, if it passes:** a 42-day stage gives about 1,000-1,700 positions, a date se of about 1.0-1.3%, and so
  about 60-80% power at the effect a passing screen implies.
- **Money:** at about 30 positions a day of $10, held under a day, +5% a month on $1,000 needs about +0.6% a dollar.
  The t condition binds, not the money condition.

## Known limits, stated before the result
- **Trade-through is conservative on fill count,** because a real bid at the touch fills without it. It also selects
  adverse fills, which is the honest direction for this question.
- **Our own order's effect on others is ignored,** because the size is small.
- **Wide books:** where a book is wider than 10¢, the history point may show the last trade instead of the midpoint
  (`LEARNINGS.md`). That moves only where the bid sits. A fill still needs a real trade beyond it.
- **No rewards or rebates are counted,** so a real maker would earn more.
- **Disputes** are settled at the final `outcomePrices`.

## Files
- `screen.py`: phases `list`, `hist`, `tapes` (they can run at the same time, each waiting for the one before) and
  `sim`.
- `protocol-hashes.jsonl`: this file's sha256 at the start of each phase.
- `results.json`, `RESULT.md`: the result.
