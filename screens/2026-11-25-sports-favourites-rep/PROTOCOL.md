# Screen 2026-11-25: replication of #28 on unseen games (Polymarket sports favourites at a real 90-98¢ ask, family E)

Written by the director on 2026-11-25, about 06:10 UTC, before any data from the window below. The probe
(`probe.py`) read July 2026 games, before the window: their fields, history spacing (1 point a minute), tape sizes and
fee schedules (0.05 × p(1 − p)). It read no outcome and compared no outcome with any price.

This is a development screen (charter, "Funnel"). It never counts toward any bar. It is screen S = 14, so it passes
only at t ≥ max(2, √(2 ln 14)) = 2.30.

The director role cannot run `git commit`. As in screens 26-28, every phase of `screen.py` first logs this file's
sha256 with the time, so any later edit would show.

## Why this screen: #28's revive condition holds
- **#28** (the same rule on games starting 11-09..11-22) made +1.34% a dollar on 400 positions (t 0.94 by date, 1.21
  by game). It failed only its luck gate, and it had 400 positions against the 700-1,400 planned.
- **Its revive condition** (`knowledge/strategies.md`, row 28; `knowledge/plain.json`, marked cheap): "a replication of
  the same rule on games no screen has used (10-09..11-08 less #16's quarter, or after 11-23), with about 1,500
  positions".
- **This screen** applies #28's rule unchanged to games starting 08-01..11-08. The window reaches back to 08-01 because
  10-09..11-08 alone would give only about 700 positions.
- **No other screen scored these games:**
  - Check A's sports hold-out (end dates 08-01..11-10) was never looked at (`LEARNINGS.md`, item 11);
  - screen #16's sampled quarter and its fully replayed pipeline day are dropped (Universe, below);
  - #28's window starts at 11-09.
- **Venue:** Polymarket, which Daniel can use. Every entry is priced at an ask a taker actually paid, never at a bare
  midpoint, so this is not an excluded design.

## Hypothesis (as #28)
Sports bettors overpay for long shots and underpay for heavy favourites (the favourite-longshot bias). If Polymarket's
sports flow carries it, a heavy favourite bought before the game at a real 90-98¢ ask wins more often than its price
plus the taker fee.
- **Who pays:** buyers of the underdog (or sellers of the favourite) who pay for a cheap chance at a big payout.
- **Why they might keep paying:** lottery preference and fandom, over thousands of games a month.
- **What could kill it:** #21 (Kalshi) found break-even at real asks, and #28's own estimate (+1.34% ± 1.4%) is
  consistent with zero.

## Data (keyless GET, reachable from a US runner), as #28
- **Games:** gamma `/events?tag_slug=sports&closed=<true|false>&end_date_min&end_date_max`, one UTC day at a time,
  in 6-hour slices split further when a slice fills. Games are grouped by `gameId`; the league is `sport.sport`.
- **Listing reach:** end dates from 2026-08-01 to 2026-11-19, ten days past the window. An event's `endDate` can lie
  7-8 days after the game's start (the probe saw MLB and pickleball; #28's `diag_window.py` saw tennis, table tennis
  and darts). Only the start decides membership (below).
- **Markets used:** the game's `moneyline` markets: one two-outcome market, or soccer's three Yes/No markets. Any other
  shape is skipped and counted.
- **Start S:** the moneyline market's `gameStartTime`.
- **Outcome:** each token's final `outcomePrices` (1, 0, or 0.5 for a void). Unresolved markets are counted and dropped.
- **Midpoints:** CLOB `/prices-history?market=<token 0>&fidelity=1` from S − 27 h to S − 1 h. To keep the cache small,
  each market's history is stored only as the rule reads it: for each decision time T, the last point at or before T,
  if it is at most 60 minutes old.
- **Taker trades:** Data API v2 `/v2/trades?condition=<conditionId>&taker_only=true`, the whole tape newest first,
  until it reaches S − 27 h. Rows from S − 27 h to S − 2 h are kept.
- **Fees:** each market's own `feeSchedule` (rate × p(1 − p) a share).
- **Cache:** `experiments/_screens/cache/2026-11-25-sports-favourites-rep/`, which git ignores.

## Universe
Every game with a `gameId`, a moneyline market of a known shape, and S from **2026-08-01 00:00 to 2026-11-09 00:00
UTC** (100 days), all sports and leagues.
- **Dropped, independent of outcomes** (games another screen used): a game is dropped if any of its moneyline markets
  - has sha256(event id) mod 4 = 0 and a market `endDate` in [2026-10-16, 2026-11-16), or no `endDate` (screen #16's
    sample: closed markets ending in that range, a quarter of events by that hash); or
  - has a market `endDate` on 2026-10-16 (#16's pipeline check replayed every event of that day).

## Rule (taker), identical to #28
1. **Decision times:** every full UTC hour T with S − 26 h ≤ T ≤ S − 2 h (pre-game only).
2. **Side** of each moneyline market at T: from the YES-token midpoint m (the last history point at or before T, at
   most 60 minutes old; none, no decision), the side is token 0 if m ≥ 0.5, else token 1. The side's midpoint is m or
   1 − m.
3. **Ask evidence (point in time):** the latest taker row in [T − 60 min, T] that bought the side's ask: a taker BUY
   of the side's token at p (ask p), or a taker SELL of the other token at q (ask 1 − q). Without such a row, no
   decision for that market at T.
4. **Entry price** a = max(evidenced ask, side midpoint + 0.005), rounded to 0.001.
5. **Buy** when 0.90 ≤ a ≤ 0.98 and the side's midpoint is at least 0.70. At the first decision time where any of the
   game's markets qualifies, buy the one with the lowest a (ties: lowest market id), **$10** of it, and stop for that
   game. One position per game. Tapes are downloaded only for markets whose side midpoint lies in [0.70, 0.98] at some
   decision time, which is every market the rule can buy.
6. **Hold to resolution.** Payout per share = the side token's final price.
7. **Fee:** shares × rate × a × (1 − a), with the market's own rate.

## Bank
$1,000. Positions in time order across games. A position is cut to the money not held in open positions, and skipped
when none is free. Money returns at the market's `closedTime`.

## Costs (as #28)
- **Primary:** the entry price above and the market's own fee.
- **Stress:** the entry price + 1¢ (capped at 0.999), and the fee at max(own rate, 0.05) × a(1 − a) on that price.

## Control (pre-registered)
**Cash, at 0%.** The rule's exposure is to game outcomes, not to a market index. The t against the control is the t of
the mean against 0.

## Statistics
- **Unit:** a position's net per dollar, (shares × payout − cost − fee) ÷ (cost + fee).
- **t:** clustered by game start date (UTC), and by game (one position a game).
- **Reported:** as #28 (positions, win rate against mean entry, net a dollar at primary and stress, bank P&L, peak
  open money, monthly return on $1,000 with and without the best date), and cuts by league (10 largest, others
  pooled), entry band, hours before the start, moneyline shape, fee rate, halves (start before or after 2026-09-20)
  and calendar month.
- **Information only, not in the gate:**
  - the same positions at the bare side midpoint with no fee;
  - this screen pooled with #28's 400 positions (t by date and by game), read from #28's cached positions.

## Gate (decided now; #28's gate with this screen's bar)
**PASS-SCREEN** when all four hold:
1. the mean net per dollar at primary is above 0, with min(t by date, t by game) ≥ 2.30;
2. the mean net per dollar at stress is above 0;
3. it beats the control: the bank's primary P&L is above 0;
4. **money:** the bank's primary monthly return is at least +5%, and at least +2.5% without the best date.

**FAIL** otherwise: a "dev-dead" row in `knowledge/strategies.md`, a reason in `knowledge/plain.json`, and E's P
revised in the map.

**VOID** (no verdict) when more than 10% of the markets whose tape was needed lack a complete tape, or more than 10%
of the universe's midpoint-history requests failed. An empty history is not a failure.

**Unfinished downloads:** the screen is scored only on the whole window. If the downloads cannot finish in this
director run, the next `next screen` run finishes them and scores; nothing is scored on part of the window.

**After a PASS,** registration still needs the charter's three conditions: venue (Polymarket), stress net positive
(gate 2) and power within a stage of at most 42 days. The forward version would read the live book's ask at each tick
instead of the ask evidence.

## Power (before data)
- **Supply:** #28 found 400 positions in 14 November days (about 29 a day), 39% of them in college basketball, whose
  season starts in November. August to October lack college basketball, and the NBA and NHL until late October. Expect
  about 12-22 positions a day: about 1,200-2,000 over 100 days, after the drops.
- **Per position:** at 94¢ the sd is about 0.25 a dollar. In #28, clustering by date inflated the variance by about
  1.66.
- **Detectable edge:** with 1,500 positions the standard error is about 0.65% by game and 0.85% by date. So the bar
  (t ≥ 2.30 on both) is reached at an edge of about +2.0% a dollar, with 80% power at about +2.7%. #28's point
  estimate (+1.34%) would give t ≈ 1.6 and fail.
- **Why that is enough:** a 42-day forward stage (about 1,200 positions) could not confirm +1.34% either (t ≈ 1.5 by
  date against its bar of 2.0). So a screen that misses an edge that small loses nothing the lab could register.
- **Money:** at about 15 positions a day, +5% a month on $1,000 needs about +1.1% a dollar, so the t condition binds.

## Known limits, stated before the result
- **The ask is evidenced, not observed** (as #28): the latest taker purchase of the side in the hour before T, floored
  at the midpoint + ½¢. A size-weighted taker price is at or above the best level, so it is conservative for $10.
- **Activity filter:** a decision needs a taker purchase of the side in the previous hour. It is known at T.
- **Fees:** the listing shows each market's fee schedule now; the stress run's 0.05 covers any change.
- **Season mix:** baseball, American football, soccer, tennis, esports and others; college basketball only in the last
  week. A pass would need a forward stage in December, whose mix is closer to #28's.

## Files
- `probe.py`: fields, history spacing, tape sizes and fees on July games (before the window).
- `screen.py`: phases `list`, `hist`, `tapes` (they can run at the same time, each waiting for the one before) and
  `sim`.
- `results.json`, `RESULT.md`: the result.
