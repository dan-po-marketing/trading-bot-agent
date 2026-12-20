# Screen 51 (2026-12-20): buy the under before the start in Kalshi's game totals

S = 51, screen bar t ≥ 2.81 (√(2 ln 51) = 2.8040, rounded up as `lab/tick.py --status` states). Family E (mechanical prediction-market biases), a new sub-family: Kalshi game totals, the bettors' preference for the over. Kalshi is a charter venue since 11-30. One idea, one rule; any variant is a new screen in a new folder. Numbers: `params.json`. Gates: `gates.json`. Runs: `screen.py list`, `screen.py candles` (repeated until it prints "complete"), `screen.py sim`. The candle, quote and fee code is screen 50's `screen.py`, which ran clean, with the market choice, the side and the window changed.

## Why this screen may run (director.md, "next screen")
- **A mechanism not yet in `knowledge/strategies.md`: the preference for the over.** No row has traded a game total. The sports rows bought favourites (#16, #21, #28, #29, #32), the draw (#71), traded in-game moves (#48, #49, #52, #53, #54), or compared Kalshi with another price (#38, #69). #44 (the YES premium) sold YES at 2-15¢ across all categories 24 hours before expiry, a long-shot test; the line nearest even, where the over preference is said to sit, is a 35-65¢ market that no row has read.
- **Not the closed kind** (map header): the decision is before the start, not a taker a minute behind an event.
- **Sub-family rule:** the last two rows of `strategies.md` are #70 (V, Kalshi weather) and #71 (E, Kalshi soccer draw). This is E's family with another mechanism and another set of markets (totals, not three-way results), so it is another sub-family, and the rule does not bind.

## Mechanism
- **Claim.** About an hour before the start, the NO of Kalshi's "Over X" line nearest even (the under) is priced below its chance by more than a taker's costs (half the quote plus Kalshi's fee, about 2-2.75¢ a contract at 50¢).
- **Why it could exist.** Casual bettors prefer to root for scoring: in sportsbook totals markets the public bets the over, and Paul and Weinbach (2002, Journal of Economics and Business; 2005 on NBA totals) reported that betting the under on high totals won more often than the vig needs. On Kalshi the over is the YES side ("Over X points scored"), and about 80% of Kalshi's game-market taker volume buys YES (LEARNINGS, 11-22). If that flow lifts the over, the under is left cheap.
- **Who pays.** The buyers of the over's YES whose flow pushes it above its chance, and the market makers who lean their quotes toward that flow.
- **The number that shows whether they still pay:** the under's win rate minus its midpoint (1 − the YES midpoint) at the decision time, over every regular event whose line nearest even was quoted ≤ 3¢ wide with a midpoint in 35-65¢ (`under_minus_mid_cents_all_quoted`, with its t), and the under's win rate against its fill price over the positions (`win_minus_fill_cents`).
- **Against.**
  - Kalshi's midpoints were fair in every test (#44 across 96% sports markets, mostly props, spreads and totals), the draw was fair (#71), and Kalshi's pre-game prices matched DraftKings' closing line (#69). Kalshi's totals are quoted by market makers who price off sharp books, and modern studies find totals close to efficient.
  - A taker pays about 2-2.75¢ a contract to cross and in fee at 50¢, so the bias must be at least that large at the midpoint.
  - Prior about 1% that it passes this screen.

## Data
- **Markets** (`screen.py list`):
  - the 117 whole-game total series in `params.json` (`series_4h`: 27 basketball, hockey and football series; `series_5h`: 90 soccer series). They are every Kalshi Sports series with a whole-game total title (not a team, half, quarter, period or inning total), all YES sub-titles starting "Over", and at least 20 settled events on the live route closing 2026-10-25..12-19, less six named in `params.json` "about" (two tennis series, one esports series, two range ladders of hundreds of strikes, and one soccer cup series whose timing unlike every other soccer series). The probes below chose them from listing fields only;
  - **live route** `GET /markets?series_ticker=S&status=settled&min_close_ts&max_close_ts`, closes 2026-10-25 12:00 to 2026-12-20 00:00 UTC (`list_close_from`, `list_close_to`). The historical cutoff is earlier (about 10-24), so these markets are on the live route;
  - kept fields: ticker, event, YES sub-title, floor strike, open, close, occurrence and settlement times, result, settlement value.
- **Coverage before the freeze** (probes, listing fields and counts only; no price, quote, volume or result read):
  - `probe_series.py`: the Sports series whose ticker holds TOTAL, with their markets on both routes;
  - `probe_table.py` and `probe_pick.py`: 123 candidate series with 12,104 events and 217,309 markets on the live route (decision dates 2026-10-23..12-19, 58 dates). The latest close of an event minus its occurrence time has a median of about −2.0 h in every soccer series and −1.1 to +0.4 h in the others; with games of about 1 h 55 min (soccer), 2-2.5 h (basketball, hockey) and 3-3.5 h (football), the occurrence time is about the start + 4 h in soccer and the start + 2.7-3.1 h elsewhere. Events open a median 9-172 hours before their occurrence. The rules text: "If over X total points are scored in the A vs B … game originally scheduled for <date>, then the market resolves to Yes" (soccer: "after 90 minutes plus stoppage time").
- **Quotes** (`screen.py candles`): every market of each regular event that was open at the decision time, 1-minute candles (`yes_bid` and `yes_ask` closes) from 2 hours before the decision's clock hour to 3 minutes after its end. Live route `GET /markets/candlesticks?market_tickers=…`, batches of markets whose decision falls in one clock hour (at most 10,000 ticker-minutes and 100 tickers a request); a market a batch misses, or a failed batch, is asked one at a time on `GET /series/{S}/markets/{ticker}/candlesticks`, then on the historical route. A market that fails twice counts as failed. Only two candles a market are stored: the last ending at or before T and the last ending at or before f.
- **Point in time.** The decision uses candles ending at or before the decision time T, and the fill uses candles ending at or before the fill time f. Results are read only to settle positions. No close time enters the choice of events or lines: in a totals ladder the closes depend on the score (a strike that is passed closes early), so a close filter would select on the result. A market's own close enters only as "it is still open at f", which a trader sees at f.

## Rules
1. **Events.** An event of the 117 series is regular when every one of its markets has a YES sub-title starting "Over", all its markets carry one and the same occurrence time, its decision time T (rule 3) falls in 2026-10-27 00:00 .. 2026-12-19 00:00 UTC (`decide_from`, `decide_to`), and at least one of its markets was open at T (open time ≤ T < close time). Only the markets open at T are used. Other events are counted by reason and skipped.
2. **Quotes.** A market's quote at time t is the last 1-minute candle ending at or before t, if it ended after t − 7,200 s (`quote_max_age_s`). Its bid and ask are the candle's YES bid and YES ask closes, in dollars. A field named `close_dollars` is read as dollars. A `close` that is an integer, or a string with no decimal point, is read as cents. A decimal `close` is read as dollars when it is at most 1, else as cents. A price is valid when it is strictly between 0 and 1.
3. **Decision time.** T = the occurrence time − 14,400 s for `series_4h` (`decide_before_occurrence_4h_s`) and − 18,000 s for `series_5h` (`decide_before_occurrence_5h_s`): about an hour before the start in both groups. One decision an event.
4. **The line.** At T, among the event's markets with a valid bid and a valid ask, ask ≥ bid and ask − bid ≤ 0.03 (`max_quote_width`), take the one whose midpoint is nearest 0.50 (ties: the lower floor strike, then the ticker). The event has a signal when that midpoint is 0.35-0.65 (`line_mid_min`, `line_mid_max`).
5. **Fill.** At f = T + 60 s (`fill_delay_s`), buy 20 contracts (`contracts`) of that market's NO at its ask n = 1 − the YES bid of the quote at f. This needs a valid YES bid at f, n within 0.30-0.70 (`no_fill_min`, `no_fill_max`), n ≤ (1 − the YES bid at T) + 0.01 (`max_fill_slip`), and the market's close after f. Otherwise the event has no position.
6. **One position an event.** Events are taken in order of T, then event ticker.
7. **Bank.** $750 (`bank_usd`) in 50 slots of $15 (`slot_usd`). 20 contracts at most 70¢ plus the fee cost at most $14.30. A signal is skipped ("cap") while 50 positions are open. A position is open from T to its market's settlement time, or the close + 43,200 s (`settle_fallback_s`) if none is recorded.
8. **Held to settlement.** The NO pays $1 a contract when the market's result is "no", $0 when "yes", and 1 − its settlement value when the value is another number in 0-1 (a void game). A position with neither is "unresolved": counted, left out of P&L, and its share is a void condition.
9. **P&L** of a position = 20 × (NO payout − n) − fee(n). fee(n) = ceil(0.07 × 20 × n × (1 − n)) in cents, per order (Kalshi's taker fee for these series: `quadratic` or `quadratic_with_maker_fees`, multiplier 1, taker 0.07).
10. **Units.** The unit is the decision date (UTC date of T): one P&L per date, the sum of its positions. units = dates with at least one resolved position.
11. **Month and gates.**
    - The window is 53.0 days (`window_days`: decisions 2026-10-27 00:00 to 2026-12-19 00:00 UTC), 1.7413 months of 30.4375 days (`month_days`).
    - pct_month = total P&L ÷ $750 ÷ 1.7413 × 100; usd_month = total P&L ÷ 1.7413; stress_pct_month the same at stress costs.
    - pct_month_without_best: pct_month after removing the largest positive one of: the best position, the best date's sum, the best series' sum.
    - t: the mean of the daily P&L over its standard error, across units.
    - candle_fail_share: regular events with a market whose candles failed twice, over regular events.
    - unresolved_share: unresolved positions over filled positions.
12. **Information** (no gate): the under's win rate minus its midpoint at T over every regular event whose line passed rule 4, in all and by sport; the positions at the fill minute's midpoint with no fee; the over (YES) bought at its ask at f on the same positions; P&L by sport, series and month.

## Costs
- **Primary.**
  - Fill at the recorded NO ask (1 − the YES bid) of the minute after the decision. Charter: decide on one snapshot, fill on the next.
  - Kalshi's taker fee per order, rounded up to the cent: $0.35 for 20 contracts at 50¢ (1.75¢ a contract), $0.32 at 35¢ or 65¢, $0.30 at 30¢ or 70¢.
- **Stress** (`stress_add`): every fill 1¢ dearer, with the fee at that price.
- No maker fills, no rebates, no exit before settlement.
- **Capacity.** Not measured: Kalshi's candles carry no sizes. A position stakes at most $14.30. After the verdict, an exploration of the trade tape may count the contracts traded at or under each fill price.

## Control
- **Cash.** t is the mean of the daily P&L over its standard error. The date is the unit, as in screens 45-50, so that one evening's run of high or low scoring counts once.
- **Information only, not gates:** the same positions at the fill minute's midpoint with no fee; the opposite side (the over at its ask) on the same positions; t by position, and t by position clustered by date; the under calibration in rule 12.

## Bar
- `gates.json`. VOID if units < 30, candle_fail_share > 0.05, or unresolved_share > 0.05.
- Otherwise PASS only if all hold:
  - luck: t ≥ 2.81;
  - stress: stress_pct_month > 0;
  - money: pct_month ≥ 20;
  - one_bet: pct_month_without_best ≥ 10.
- Else FAIL. `VERDICT.json` is the record. A pass on under 50 units would register nothing until it was repeated on data the screen has not used (charter).

## Power
- **Units.** About 11,400 events in the 117 series hold a decision in the window. If 40-60% have a line nearest even quoted ≤ 3¢ wide at 35-65¢ an hour before the start, and the fill holds, that is about 4,500-6,800 positions on about 53 decision dates, about 85-130 a date (busy college-basketball evenings hit the 50-position cap).
- **One position.** 20 contracts at 50¢ win or lose $10 (less the fee). Its result's sd is about 20 × √(0.5 × 0.5) = $10.
- **Luck threshold.** At about 90 positions a date the daily sum's sd is about $95, so the standard error over 53 dates is about $13. Luck needs a daily mean of about 2.81 × 13 = $37: about $0.41 a position, 2.0¢ a contract after costs.
- **Power.** About 80% at (2.81 + 0.84) × 13 ÷ 90 = $0.53 a position, 2.6¢ a contract after costs. With the fee (1.75¢) and half the quote (about 0.5-1¢), the under must win about 5-5.5¢ more often than its midpoint says: a 50¢ under winning about 55%. That is about the size the older sportsbook papers reported on high totals, and larger than anything the lab has measured at a Kalshi midpoint. The power is under 10% if the true edge after costs is +0.3¢.
- **Money at the luck threshold.** About $37 a date × 53 dates ÷ 1.74 months ≈ $1,130 a month, +150% a month on $750. So luck is the binding gate; stress costs 20¢ a position more (about $18 a date).
- **If it passes.** A pass on 50 or more units could register a forward stage run in arrears from Kalshi's public candles, deciding on candles that end before each decision time. With about 30 dates a month, 50 units take about 2 months. A pass on fewer than 50 units is first repeated on dates after 12-19.
