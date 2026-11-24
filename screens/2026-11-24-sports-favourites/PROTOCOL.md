# Screen 2026-11-24 (2): Polymarket sports favourites at 90-98¢, bought at a real ask before the game (family E)

Written by the director on 2026-11-24, before any data from the window below. The probes (`probe.py`, `probe2.py`)
read field meanings, listing shapes, fee schedules and one tape's size, all on games before the window
(10-19..10-21) or still open. They compared no outcome with any price.

This is a development screen (charter, "Funnel"). It never counts toward any bar. It is screen S = 13, so it passes
only at t ≥ max(2, √(2 ln 13)) = 2.26.

The director role cannot run `git commit`. As in screens 26 and 27, every phase of `screen.py` first logs this file's
sha256 with the time, so any later edit would show.

## Why this screen: two revive conditions that now hold
- **Strategy #21** (Kalshi sports favourites at a real 90-98¢ ask, break-even, +0.27% a dollar, t 0.21) was stopped
  only because Kalshi is US-only. Its revive condition: "Daniel can trade the same bias on a venue open to him
  (Polymarket sports)". Its `plain.json` reason is marked cheap, and the charter's end test needs every cheap revive
  tried.
- **Strategy #16** (the same band on Polymarket, all kinds, −5.4% a dollar, sports −8.5%) priced every bet at a
  1-minute midpoint + 1¢, and its sample filter looked ahead (final volume). Its revive condition: "Only with a replay
  that sees spreads, on fresh events". Data API v2 taker rows now show the prices takers actually paid, and this
  screen drops every event #16 sampled.
- **Not an excluded design.** The map excludes single-feature taker rules priced at Polymarket midpoints. Here every
  entry is priced at an ask that a taker actually paid shortly before the decision, never above it at a midpoint.
- **Venue:** Polymarket, which Daniel can use.

## Hypothesis
Sports bettors overpay for long shots and underpay for heavy favourites (the favourite-longshot bias; Bürgi, Deng &
Whelan 2025 found it on Kalshi, with high-priced contracts winning a little more often than priced). If Polymarket's
sports flow carries the same bias, a heavy favourite bought before the game at a real 90-98¢ ask wins more often than
its price plus the taker fee.
- **Who pays:** buyers of the underdog (or sellers of the favourite) who pay for a cheap chance at a big payout.
- **Why they might keep paying:** lottery preference and fandom; thousands of games a month, many in retail-heavy
  leagues.
- **What could kill it:** #16 found Polymarket favourites overpriced at midpoints; #21 found Kalshi's at break-even.

## Data (keyless GET, reachable from a US runner)
- **Games:** gamma `/events?tag_slug=sports&closed=<true|false>&end_date_min&end_date_max`, one UTC day at a time.
  A game event has a `gameId`, its `startTime` equals its `endDate`, and its markets carry `sportsMarketType` and
  `gameStartTime` (probe 1). Games are grouped by `gameId` (one game can span several events). The league is the
  event's `sport.sport`.
- **Markets used:** the game's `moneyline` markets: one two-outcome market (team A, team B) or, in soccer, three Yes/No
  markets (A wins, draw, B wins). Games with any other moneyline shape are skipped and counted.
- **Start S:** the moneyline market's `gameStartTime`.
- **Outcome:** each token's final `outcomePrices` (1, 0, or 0.5 for a void). Unresolved markets are counted and
  dropped.
- **Midpoints:** CLOB `/prices-history?market=<token 0>&fidelity=1` from S − 27 h to S − 1 h.
- **Taker trades:** Data API v2 `/v2/trades?condition=<conditionId>&taker_only=true`, the whole tape newest first,
  until it reaches S − 27 h (no time filter applies, probe 1). A taker row's price is the size-weighted price of the
  levels it took.
- **Fees:** each market's own `feeSchedule` (rate × p(1 − p) a share, exponent 1). Probe 2: almost every moneyline
  market and every open game today is `sports_fees_v3` at 0.05; some NFL/college football markets were at 0.03 and a
  few at 0.
- **Cache:** `experiments/_screens/cache/2026-11-24-sports-favourites/`, which git ignores.

## Universe
Every game with a `gameId`, a moneyline market of a known shape, and S from **2026-11-09 00:00 to 2026-11-23 00:00
UTC** (14 days), all sports and leagues.
- **Fresh events:** a game is dropped if any of its moneyline markets' events has sha256(event id) mod 4 = 0, the
  sample screen #16 used. This drop is independent of outcomes.
- The window is 14 days, not 30, so that the downloads fit one director run.

## Rule (taker), mirroring #21
1. **Decision times:** every full UTC hour T with S − 26 h ≤ T ≤ S − 2 h (pre-game only).
2. **Side** of each moneyline market at T: from the YES-token midpoint m (the last history point at or before T, at
   most 60 minutes old; none, no decision), the side is token 0 if m ≥ 0.5, else token 1. The side's midpoint is m or
   1 − m.
3. **Ask evidence (point in time):** the latest taker row in [T − 60 min, T] that bought the side's ask: a taker BUY
   of the side's token at p (ask p), or a taker SELL of the other token at q (ask 1 − q; on Polymarket's merged book
   a sale of the other token takes the side's best ask). Without such a row, no decision for that market at T.
4. **Entry price** a = max(evidenced ask, side midpoint + 0.005), rounded to 0.001. Never below the midpoint plus half
   a cent.
5. **Buy** when 0.90 ≤ a ≤ 0.98 and the side's midpoint is at least 0.70 (a guard against wide books whose history
   point is not a midpoint). At the first decision time where any of the game's markets qualifies, buy the one with
   the lowest a (ties: lowest market id), **$10** of it, and stop for that game. One position per game.
   - Tapes are downloaded only for markets whose side midpoint lies in [0.70, 0.98] at some decision time. Since
     a ≥ midpoint + 0.005, that is every market the rule can buy.
6. **Hold to resolution.** Payout per share = the side token's final price.
7. **Fee:** shares × rate × a × (1 − a), with the market's own rate.

## Bank
$1,000. Positions in time order across games. A position is cut to the money not held in open positions and skipped
when none is free. Money returns at the market's `closedTime`.

## Costs
- **Primary:** the entry price above (an ask a taker actually paid in the hour before T, floored at the midpoint +
  ½¢) and the market's own fee.
- **Stress:** the entry price + 1¢ (capped at 0.999), and the fee at max(own rate, 0.05) × a(1 − a) on that price.

## Control (pre-registered)
**Cash, at 0%** (as #21). The rule's exposure is to game outcomes, not to a market index, so there is no exposure to
hold instead. The t against the control is the t of the mean against 0.

## Statistics
- **Unit:** a position's net per dollar, (shares × payout − cost − fee) ÷ (cost + fee).
- **t:** clustered by game start date (UTC), and by game (one position a game, so iid).
- **Reported:** positions, games, win rate against the mean entry price, net per dollar at primary and stress, the
  bank's P&L, peak open money and monthly return on $1,000, the monthly return without the best date; cuts by
  league (the 10 largest, others pooled), by entry band (0.90-0.93, 0.93-0.96, 0.96-0.98), by hours before the start
  (2-8, 8-20, 20-26), by moneyline shape (two-outcome, soccer three-way), by fee rate, and by half of the window.
- **Information only, not in the gate:** the same positions valued at the bare side midpoint with no fee (how far
  the real ask moves the result).

## Gate (decided now)
**PASS-SCREEN** when all four hold:
1. the mean net per dollar at primary is above 0, with min(t by date, t by game) ≥ 2.26;
2. the mean net per dollar at stress is above 0;
3. it beats the control: the bank's primary P&L is above 0;
4. **money:** the bank's primary monthly return is at least +5%, and at least +2.5% without the best date.

**FAIL** otherwise: a "dev-dead" row in `knowledge/strategies.md`, a reason in `knowledge/plain.json`, and E's P
revised in the map.

**VOID** (no verdict) when more than 10% of the markets whose tape was needed lack a complete tape, or more than 10%
of the universe's midpoint-history requests failed. An empty history (no book) is not a failure: that market simply
has no decision.

**After a PASS,** registration still needs the charter's three conditions: venue (Polymarket), stress net positive
(gate 2) and power within a stage of at most 42 days. The forward version would read the live book's ask at each
tick instead of the ask evidence.

## Power (before data)
- **Supply:** probe 2 counted about 740 game events with a moneyline market on one October day (672 two-outcome,
  70 soccer three-way). Over 14 days, less the quarter #16 sampled, roughly 7,000 games. If 10-20% have a heavy
  favourite at 90-98¢ with a taker in the hour before a pre-game decision, that is about 700-1,400 positions.
- **Per position:** at 94¢ the sd is about √(0.94 × 0.06) ÷ 0.94 ≈ 0.25 a dollar.
- **Detectable edge:** with 1,000 positions the standard error is about 0.8%, so t ≥ 2.26 needs an edge of about
  +1.8% a dollar or more. #21's Kalshi edge was +0.27% (± 1.3%).
- **Money:** at $10 a position and about 70 positions a day, +5% a month on $1,000 needs only about +0.25% a dollar.
  So the t condition binds, not the money condition.

## Known limits, stated before the result
- **The ask is evidenced, not observed.** The book at T is not in history. The latest taker purchase of the side in
  the hour before T shows a real ask, but it may be stale. The floor at the midpoint + ½¢ guards against a price that
  has since risen. A size-weighted taker price is at or above the best level, so it is conservative for a $10 order.
- **Activity filter:** a decision needs a taker purchase of the side in the previous hour. This is known at T, but it
  leaves out quiet markets.
- **Fees:** the listing shows each market's fee schedule now. Where the rate changed during the window, the stress
  run's 0.05 covers it.
- **Window:** 14 days of one season, mostly college basketball, soccer, esports and table tennis by count.

## Files
- `probe.py`, `probe2.py`: field meanings, listing shapes, fees, one tape's size (games outside the window).
- `screen.py`: phases `list`, `hist`, `tapes` and `sim`.
- `results.json`: the result.
