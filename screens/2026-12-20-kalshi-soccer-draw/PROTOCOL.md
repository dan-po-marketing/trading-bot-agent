# Screen 50 (2026-12-20): buy the draw before kickoff in Kalshi's soccer game markets

S = 50, screen bar t ≥ 2.80 (√(2 ln 50) = 2.7971, rounded up). Family E (mechanical prediction-market biases), a new sub-family: Kalshi soccer, draw aversion. Kalshi is a charter venue since 11-30. One idea, one rule; any variant is a new screen in a new folder. Numbers: `params.json`. Gates: `gates.json`. Runs: `screen.py list`, `screen.py candles` (repeated until it prints "complete"), `screen.py sim`. The candle and fee code is screen 49's `screen.py`, which ran clean, with the market choice, the signal and the routes changed.

## Why this screen may run (director.md, "next screen")
- **A mechanism not yet in `knowledge/strategies.md`: draw aversion.** No row has bought or sold the draw of a three-way soccer market. The sports rows bought favourites (#16, #21, #28, #29, #32), traded in-game moves (#48, #49, #52, #53, #54), or compared Kalshi with another price (#38, #69). #44 (the YES premium) bought NO on 85-98¢ YES markets; a draw sits at 15-45¢ and is bought here, not sold.
- **Not the closed kind** (map header): the decision is before kickoff, not a taker a minute behind an event.
- **Sub-family rule:** the last two rows of `strategies.md` are #69 (G, Kalshi against the sportsbook line) and #70 (V, Kalshi weather). Neither is this sub-family.

## Mechanism
- **Claim.** About an hour before kickoff, Kalshi's "Tie" market in a soccer game is priced below the chance of a draw by more than a taker's costs (half the quote plus Kalshi's fee, about 2-2.5¢ a contract at 25-30¢).
- **Why it could exist.** Fans and casual bettors back a team to win. A draw is nobody's team. About 80% of Kalshi game-market taker volume buys YES on a team (LEARNINGS, 11-22). Lezana (2026, Journal of Sports Economics 27(5), "Fear of the Draw, Consumption and Mistaken Heuristics") reports abnormal returns on draws and away teams in English Premier League bookmaker odds.
- **Who pays.** The buyers of the two teams' YES whose flow pushes the team prices up and leaves the Tie cheap, and the sellers of the Tie.
- **The number that shows whether they still pay:** the draw rate minus the Tie midpoint at the decision time, over every regular event with a two-sided quote ≤ 4¢ wide (`tie_minus_mid_cents_all_quoted`, with its t), and the Tie's win rate against its fill price over the positions (`win_minus_fill_cents`).
- **Against.**
  - Hegarty and Whelan (Betfair, home/draw/away, 80,000+ matches): a favourite-longshot pattern, with losses on draws near a third similar to those on strong favourites, so no special draw discount.
  - Kalshi's game midpoints were fair in every test (#44), and its pre-game prices matched DraftKings' closing line (#69). Kalshi's soccer books are quoted by market makers who price off sharp books.
  - A taker pays about 2-2.5¢ a contract to cross and in fee, so the bias must be at least that large at the midpoint.
  - Prior about 1.5% that it passes this screen.

## Data
- **Markets** (`screen.py list`):
  - the 142 soccer series in `params.json` `series`: every Kalshi Sports series ending in GAME whose rules text names a soccer game and that holds at least one settled three-way event with one Tie market (probes below). eSoccer (`KXESOCCERGAME`, video-game matches) is excluded;
  - **historical route** `GET /historical/markets?series_ticker=S` (all pages) and **live route** `GET /markets?series_ticker=S&status=settled&min_close_ts&max_close_ts`; a market listed by both counts once;
  - kept when the close is 2025-04-01 00:00 UTC to 2026-12-19 12:00 UTC (`close_from`, `close_to`);
  - kept fields: ticker, event, sub-title, open, close, occurrence and settlement times, result, settlement value.
- **Coverage before the freeze** (probes, listing fields and counts only; no price, quote, volume or result read):
  - `probe_series.py`: 74,191 events in all Sports GAME series that matched soccer words; the historical cutoff is 2026-10-24.
  - `probe_table.py`: the 142 series hold 21,518 settled three-way events with one Tie market (historical route 16,472, live route 5,046), from 2025-04 (2 events) to 2026-12 (1,624); 2026-08..11 about 1,800-2,900 a month. The Tie market's close (when the result was known) came a median 0.75-1.1 hours before its `occurrence_datetime` in every large series (5th percentile about −1.1 to −1.5 hours), so the occurrence time is about kickoff + 2.8-3 hours. Rules text: "If X wins the A vs B professional … soccer game originally scheduled for <date> after 90 minutes plus stoppage time (does not include extra time or penalties)". So a draw after 90 minutes pays the Tie even in a cup game.
- **Quotes** (`screen.py candles`): the Tie market's 1-minute candles (`yes_bid` and `yes_ask` closes) from 6 hours before the decision to 180 s after it. Historical route: `GET /historical/markets/{ticker}/candlesticks?period_interval=1`, one request a market. Live route: `GET /markets/candlesticks?market_tickers=…` in batches of markets whose decision falls in one clock hour (at most 10,000 ticker-minutes a request); a market a batch misses, or a failed batch, is asked one at a time on `GET /series/{S}/markets/{ticker}/candlesticks`. Either route falls back to the other on failure. A market that fails twice counts as failed.
- **Point in time.** The decision uses candles ending at or before the decision time, and the fill uses candles ending at or before the fill time. The result is read only to settle positions. The close time is used only in rule 1's timing filter (it says when the game ended, not who won), to keep postponed and rescheduled games out and every decision before kickoff.

## Rules
1. **Events.** An event of the 142 series is regular when it has exactly three markets, exactly one with sub-title "Tie", the Tie market has an occurrence time and an open time, its close minus its occurrence time is −5,400 s to −1,080 s (`close_minus_occurrence_min_s`, `close_minus_occurrence_max_s`), and it was open at the decision time. Other events are counted by reason and skipped. With a game lasting about 110-120 minutes from kickoff to the final whistle, this puts every decision at least about 35 minutes before kickoff.
2. **Quotes.** A market's quote at time t is the last 1-minute candle ending at or before t, if it ended after t − 21,600 s (`quote_max_age_s`). Its bid and ask are the candle's yes bid and yes ask closes, in dollars. A field named `close_dollars` is read as dollars. A `close` that is an integer, or a string with no decimal point, is read as cents. A decimal `close` is read as dollars when it is at most 1, else as cents. A price is valid when it is strictly between 0 and 1.
3. **Decision time.** T = the Tie market's occurrence time − 14,400 s (`decide_before_occurrence_s`): about an hour before kickoff. One decision an event.
4. **Signal.** At T the Tie has a valid bid and a valid ask, ask − bid ≤ 0.04 (`max_quote_width`), and the ask is 0.15-0.45 (`tie_ask_min`, `tie_ask_max`).
5. **Fill.** At f = T + 60 s (`fill_delay_s`), buy 20 contracts (`contracts`) of the Tie at the ask a of its quote at f. This needs a valid ask at f, a within 0.15-0.45, a ≤ the ask at T + 0.01 (`max_fill_slip`), and the market's close after f. Otherwise the event has no position.
6. **One position an event.** Events are taken in order of T, then event ticker.
7. **Bank.** $400 (`bank_usd`) in 40 slots of $10 (`slot_usd`). 20 contracts at most 45¢ plus the fee cost at most $9.35. A signal is skipped ("cap") while 40 positions are open. A position is open from T to its settlement time, or the close + 43,200 s (`settle_fallback_s`) if none is recorded.
8. **Held to settlement.** The Tie pays $1 a contract when its result is "yes", $0 when "no", and its settlement value when the value is another number in 0-1 (a void game). A position with neither is "unresolved": counted, left out of P&L, and its share is a void condition.
9. **P&L** of a position = 20 × (payout − a) − fee(a). fee(a) = ceil(0.07 × 20 × a × (1 − a)) in cents, per order (Kalshi's taker fee for every one of these series: `quadratic` or `quadratic_with_maker_fees`, multiplier 1, taker 0.07).
10. **Units.** The unit is the decision date (UTC date of T): one P&L per date, the sum of its positions. units = dates with at least one resolved position.
11. **Month and gates.**
    - The window is 627.5 days (`window_days`: 2025-04-01 00:00 to 2026-12-19 12:00 UTC), 20.616 months of 30.4375 days (`month_days`).
    - pct_month = total P&L ÷ $400 ÷ 20.616 × 100; usd_month = total P&L ÷ 20.616; stress_pct_month the same at stress costs.
    - pct_month_without_best: pct_month after removing the largest positive one of: the best position, the best date's sum, the best series' sum.
    - t: the mean of the daily P&L over its standard error, across units.
    - candle_fail_share: regular events whose candles failed twice, over regular events.
    - unresolved_share: unresolved positions over filled positions.
12. **Information** (no gate): the Tie's draw rate minus its midpoint at T, by 5¢ band of the midpoint and in all, over every regular event whose quote passed the width test; the positions at the fill minute's midpoint with no fee; P&L by fill band, route, series and month.

## Costs
- **Primary.**
  - Fill at the recorded Tie ask of the minute after the decision. Charter: decide on one snapshot, fill on the next.
  - Kalshi's taker fee per order, rounded up to the cent: $0.29 for 20 contracts at 28¢ (about 1.45¢ a contract), $0.35 at 45¢, $0.18 at 15¢.
- **Stress** (`stress_add`): every fill 1¢ dearer, with the fee at that price.
- No maker fills, no rebates, no exit before settlement.
- **Capacity.** Not measured: Kalshi's candles carry no sizes. A position stakes at most $9.35. After the verdict, an exploration of the trade tape may count the contracts traded at or under each fill price.

## Control
- **Cash.** t is the mean of the daily P&L over its standard error. Games on one date are mostly independent, but the date is the unit, as in screens 45-49, so that one day's weather of results counts once.
- **Information only, not gates:** the same positions at the fill minute's midpoint with no fee; t by position, and t by position clustered by date; the draw calibration in rule 12.

## Bar
- `gates.json`. VOID if units < 30, candle_fail_share > 0.05, or unresolved_share > 0.05.
- Otherwise PASS only if all hold:
  - luck: t ≥ 2.80;
  - stress: stress_pct_month > 0;
  - money: pct_month ≥ 20;
  - one_bet: pct_month_without_best ≥ 10.
- Else FAIL. `VERDICT.json` is the record. A pass on under 50 units would register nothing until it was repeated on data the screen has not used (charter).

## Power
- **Units.** About 18,000 regular events are expected (rule 1 drops postponed games and odd timings). If 40-60% have a quote ≤ 4¢ wide with the ask in 15-45¢ an hour before kickoff, that is about 7,000-11,000 positions on about 550 decision dates (the first months hold few games).
- **One position.** 20 contracts at 28¢ win $14.40 or lose $5.60 (plus the fee). Its result's sd is about 20 × √(0.28 × 0.72) = $9.0.
- **Luck threshold.** At about 15 positions a date the daily sum's sd is about $35, so the standard error over 550 dates is about $1.49. Luck needs a daily mean of about 2.80 × 1.49 = $4.2: about $0.28 a position, 1.4¢ a contract after costs.
- **Power.** About 80% at (2.80 + 0.84) × 1.49 ÷ 15 = $0.36 a position, 1.8¢ a contract after costs. With the fee (about 1.45¢) and half the quote (about 0.5-1¢), the draw must win about 3.5-4¢ more often than its midpoint says: a 28¢ draw winning about 31.5-32%. The power is under 10% if the true edge after costs is +0.3¢.
- **Money at the luck threshold.** About $4.2 a date × 550 dates ÷ 20.6 months ≈ $112 a month, +28% a month on $400. So luck is the binding gate; stress costs 20¢ a position more (about $3 a date).
- **If it passes.** A forward stage could run in arrears from Kalshi's public candles, deciding on candles that end before each decision time. With about 25-30 dates a month, 50 units take about 2 months.
