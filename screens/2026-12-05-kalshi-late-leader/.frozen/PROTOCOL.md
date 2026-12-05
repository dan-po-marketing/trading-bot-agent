# Screen 32: the late-game leader on Kalshi, bought at 95-98.5¢ in the last five minutes (family T)

Frozen before any price, quote, trade, score or result of these games was read. The probes read listing fields and
coverage only (`probe_kalshi.py`: tickers, team labels, open / close / expected-expiration / settlement times, fee
settings; `probe_espn.py`: ESPN team names and start times, which Kalshi games match which ESPN games, how many plays
carry a wall clock, the clock's format, and ESPN's last play time against Kalshi's close time). They printed no score,
winner, price or result. Numbers: `params.json`. Unit: a game (one position at most). S = 32, luck bar t ≥ 2.64.

## Mechanism
- **The idea** (family T, `knowledge/map.md`; lead directive 5). In the last five minutes of regulation, or in
  overtime, the team ahead on the score is offered at 95-98.5¢ more cheaply than its chance to win: it wins more often
  than its ask plus the fee says.
- **Who pays.** Holders of the leader who sell a near-certain claim a few cents early to free cash before settlement,
  and late backers of the trailing side. They keep paying because each game is a new market and an hour of tied-up
  cash has a use elsewhere.
- **The number that shows they stopped:** fills a day at or under 98.5¢ (`fills_per_day`), and the leaders' win rate
  minus their mean fill price in cents (`win_minus_ask_cents`). Near or below 0, the sellers are not paying.
- **What is new.** No row of `knowledge/strategies.md` looks at a game while it is played: #16 bought 90-98¢
  favourites in a market's last 48 h at the midpoint + 1¢ with a look-ahead volume filter, #21 / E3, #28, #29 and #44
  bought before the game or outside sports. E7 (built 12-05, not yet registered) runs the same rule forward on
  Polymarket's recorded books; no history holds those. This screen replays the mechanism on Kalshi, a charter venue,
  where 1-minute bid/ask candles of settled games exist, with the game state from ESPN's play-by-play. The map log of
  2026-12-04 rejected Moshrefi's late-game step because it measured time to the game's actual end; this rule uses only
  the clock shown before the decision.
- **Sub-family rule.** The last two rows are #46 (Kalshi TSA weekly, R) and #47 (Kalshi political favourites, S):
  other mechanisms.

## Data
All keyless and public, from a GitHub runner.
- **Kalshi** (`api.elections.kalshi.com/trade-api/v2`; basic tier 20 reads a second published, used at 4 a second):
  - `/markets?series_ticker=S&status=settled&min_close_ts&max_close_ts` for the five series in `params.json`: ticker,
    event, team label (`yes_sub_title`), close time, settlement time, `result`, `settlement_value_dollars`. The live
    route lists games settled after Kalshi's historical cutoff (2026-10-06 on 12-05); the window starts there.
  - `/series/{S}`: fee type and multiplier (all five: `quadratic_with_maker_fees`, multiplier 1, read 12-05).
  - `/markets/candlesticks?market_tickers=A,B&start_ts&end_ts&period_interval=1`: 1-minute candles of both teams'
    markets. A candle exists for a minute in which the quote or a trade changed; its `yes_bid` and `yes_ask` closes
    are the best bid and ask at the minute's end (`end_period_ts`). Candles carry no sizes.
  - `/markets/trades?ticker&min_ts&max_ts`: the trade tape, read only after the positions are fixed, for the
    capacity evidence (information).
- **ESPN's public site API** (`site.api.espn.com/apis/site/v2/sports/<path>/scoreboard?dates=YYYYMMDD[&groups=g]` and
  `/summary?event=<id>`; no published rate limit, so the lab's default 0.4 requests a second): each game's start
  time, teams, home and away, and every play's wall clock (`wallclock`, UTC), period, clock and both scores.
  - **Clock format (probe):** basketball and football show the time left in the period (`M:SS`, or seconds with a
    decimal in the last minute); the NHL shows the time elapsed in the period (`MM:SS`, 20:00 at a period's end; the
    regular season's overtime is 5:00, period 5 is the shootout).
  - **Coverage (probe, 12-05):** 349 of 355 Kalshi games on 8 sample dates matched an ESPN game by names (rule 2);
    43 of 44 summaries looked at carried a wall clock on every play (one college basketball game had no plays).
    Kalshi's close came a median of 88 s after ESPN's last play (−128 s to +768 s over 43 games).
- **Point in time.** The decision at minute T uses ESPN plays stamped at least 120 s before T (rule 4), and Kalshi's
  quote at T. The fill uses the quote at T + 60 s. Kalshi's close time is used only to require the market to be open
  at T + 60 s, which was known then. Results and the trade tape are read only to score positions already fixed.
  Because ESPN's plays are re-read after the games, the screen checks ESPN's clock against the market (rule 13): if
  ESPN's stamps run ahead of the market's reaction by more than the lag, the screen is VOID.

## Rules
1. **Universe.** Every settled market in the five series of `params.json` with a close time in
   [2026-10-06 00:00, 2026-12-05 00:00) UTC. An event (a game) is kept when it has exactly two markets.
2. **Matching to ESPN.** For each kept event, the ESPN scoreboard of its league for the date in its event ticker
   (`…-26NOV22…`), with each listed `groups` value (college football 80 and 81, men's college basketball 50).
   - Names are normalized (lower case; `&` → `and`; dots, apostrophes, brackets and dashes → spaces; `st` and
     `saint` → `state`). A Kalshi team label scores against an ESPN team: 1.0 if equal to its location, display
     name, short name, nickname, abbreviation or location + nickname; 0.95 if the ticker's team code equals the ESPN
     abbreviation; 0.9 if one is a prefix of the other; else the best `difflib` ratio.
   - A game's score is the lower of its two teams' scores in the better orientation. The best-scoring ESPN game is
     the match if its score is ≥ 0.8 (`match_min`) and beats the next game by ≥ 0.1 (`match_margin`). An ESPN game
     claimed by two events matches neither. The ESPN game must be flagged completed.
   - Each Kalshi market is then tied to ESPN's home or away team.
3. **Plays.** From the matched game's summary: every play with a wall clock, in ESPN's order, with its period,
   clock and both scores. Football's plays are read from its drives. A game with no wall-clocked play is excluded
   (`no_wallclock`); a summary that fails to download after retries counts as `espn_failed`.
4. **State at minute T** (T on whole UTC minutes). Let m_i be the latest wall clock among plays 1..i (ESPN's order).
   The state is play i\* = the last i with m_i ≤ T − 120 s (`state_lag_s`). No state if none, or if
   T − m_i\* > 300 s (`state_max_age_s`: the feed showed nothing new for that long).
5. **Seconds left** in the state's period: from the clock (`M:SS` = 60·M + S; a decimal without a colon is seconds).
   NHL (clock elapsed): 1,200 − elapsed in periods 1-3, 300 − elapsed in period 4; period 5 (the shootout) has none.
6. **Eligible at T:** the state's period is the final regulation period (`final_period`: 4; men's college basketball
   2; NHL 3) or later (NHL at most 4), its seconds left are > 0 and ≤ 300 (`clock_max_s`), and the scores differ.
   The game has no position yet.
7. **Leader:** the team ahead in the state; its Kalshi market.
8. **Quote at a time t:** the leader market's last candle ending at or before t and after t − 600 s
   (`quote_max_age_s`); its ask a is valid if 0 < a < 1.
9. **Signal at T:** an eligible minute whose leader ask at T is in [95¢, 98.5¢] (tolerance 10⁻⁹).
10. **Cash (bank $1,000 = 10 slots of $100, `slot_usd`).** A signal is sent only if fewer than 10 positions are open
    at T. A position is open from its decision time T to its settlement time (`settlement_ts`; else close + 1 h). A
    signal refused for cash is recorded as `cap`; the game may signal again later.
11. **Fill at F = T + 60 s** (`fill_delay_s`): only if the market's close is after F and the leader's quote at F has a
    valid ask q ≤ 98.5¢ (`price_limit`; a limit order at 98.5¢ takes the best ask, however low). Then 100 contracts
    at q (`contracts`). Otherwise no position (`no_quote_at_fill`, `above_limit`, `closed`), and the game may signal
    again at a later minute. One position a game: the first signal that fills. Minutes are taken in time order
    across all games.
12. **Payout** per contract: $1 if the leader market's `result` is "yes", 0 if "no"; otherwise its
    `settlement_value_dollars` (a void game).
13. **ESPN clock check** (`align_*`): for every play in a final period or overtime that hands the lead to the other
    team (one team strictly ahead before it, the other strictly ahead after it) when the old leader's quote midpoint
    120 s before its wall clock W was ≥ 60¢, the delay is the first candle end t in (W − 300 s, W + 300 s] at which
    that midpoint is ≤ 50¢, minus W. `align_median_s` is the median delay. ESPN's stamps lead the market by more than
    the lag when it is above 150 s.
14. **Results** (`sim`): the metrics below over the positions, at primary and stress costs.

## Costs
- **Primary:** the ask at F (top of book), plus Kalshi's taker fee per order, ceil(0.07 × m × 100 × q × (1 − q) × 100)
  ÷ 100 dollars, m the series multiplier (1). No other fee; settlement is free; interest on balances is not counted.
- **Stress:** every fill 1¢ worse (q + 0.01, `stress_add`), the fee recomputed at that price. This also stands for
  walking past the top level: candles carry no sizes.

## Control
Cash: the luck gate's t is against zero. Beating 0 after the ask and the fee means beating the market's own price.
Information only, not gates: the same positions at the midpoint of F's quote with no fee (the gain before costs), P&L
by league, by fill price, by seconds left and by the tape's evidence of size, and the trade-tape capacity.

## Bar
- **Unit:** a game with a position. **VOID** if any of these holds:
  - units < 100;
  - `mismatch_share` > 0.03: among matched games with plays and a yes/no result, the share whose last ESPN play's
    leader is not the team Kalshi settled as the winner (a sign of wrong matches or broken play lists);
  - `align_bad` ≥ 1: fewer than 20 lead changes for rule 13, or `align_median_s` > 150;
  - `espn_failed_share` > 0.05 or `candles_failed_share` > 0.05 (downloads that failed after retries, over matched
    games).
- **luck:** t ≥ 2.64, where t is the smaller of two numbers over the positions (E7's statistic):
  1. the t of the per-game P&L in dollars at primary costs against zero;
  2. the z of an exact binomial test of the losses: each position's break-even loss rate is its win ÷ (win + loss),
     q\* is their stake-weighted mean, a loss is a position that paid less than its cost, p = P(Binomial(n, q\*) ≤
     losses), z = Φ⁻¹(1 − p).
- **stress:** stress_pct_month > 0.
- **money:** pct_month ≥ 20.0: total primary P&L ÷ $1,000 ÷ months × 100, months = 60 days (the close window,
  10-06..12-04, `window_days`) ÷ 30.4375 = 1.971. Idle time counts.
- **one_bet:** pct_month_without_best ≥ 10.0: the lowest pct_month after removing the best game, the best US Eastern
  date (its total) or the best ISO week (its total).
- **Real, too small:** luck passes, money fails, P&L above zero.
- `results.json` also reports `usd_month`, `bank_usd`, every count of rules 1-13, the win rate, the mean fill,
  `win_minus_ask_cents`, losses, q\*, both luck numbers, t clustered by date, fills a day, the splits named under
  Control, and the capacity: for each position, the contracts that YES takers bought at or under q in F ± 60 s.

## Power
- **Supply (probes):** 3,531 games in the window (NBA 392, NHL 459, NFL 133, college football 1,046, men's college
  basketball 1,501); about 98% matched ESPN in the probe and 43 of 44 summaries carried wall clocks. The share of games
  whose leader is offered at 95-98.5¢ in an eligible minute is unknown before the data; at 35-50% expect about
  1,100-1,700 units, fewer where the 10 slots are full.
- **One unit:** 100 contracts at about 97¢ ($97) win about $2.8 after the fee or lose about $97; break-even is a loss
  rate of about 2.8%. At a true loss rate q the mean is about (2.8% − q) × $100 and the sd about √(q(1 − q)) × $100.
- **Detectable (the binomial z binds):** z ≈ (q\* − q) × √n ÷ √(q\*(1 − q\*)) with q\* ≈ 2.8%. For an 80% chance at
  t ≥ 2.64: q = 0.5% needs about 630 units, q = 1% about 1,000, q = 1.5% about 2,200. So the screen answers firmly for
  loss rates up to about 1.2%, roughly at 1.5%, and not at 2% (+0.8% a dollar).
- **Money:** at q = 1.5% and 1,200 units, about $1,560 over 1.97 months on $1,000, about +80% a month: the money gate
  binds only if the units are far fewer or the edge is near zero.
- **Forward, if it passes:** units needed = ((bar + 0.84) × sd ÷ mean)² with the screen's own mean and sd at stress
  costs, at the screen's fills a day, within 180 days; a Kalshi experiment would read the same candles and plays in
  arrears. A pass on fewer than 50 units registers nothing.
