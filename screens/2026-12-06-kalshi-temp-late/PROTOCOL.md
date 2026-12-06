# Screen 34 (2026-12-06): late-evening overconfidence in Kalshi's daily high-temperature markets

S = 34, screen bar t ≥ 2.66 (√(2 ln 34) = 2.656, rounded up). New family V, late-day overconfidence in weather markets (map, added 12-06). Kalshi is a charter venue since 11-30. One idea, one rule; any variant is a new screen in a new folder. Numbers: `params.json`. Gates: `gates.json`. Runs: `screen.py list`, `screen.py candles` (repeated until it prints "complete"), `screen.py sim`.

## Mechanism
- **Claim.** Four hours before a Kalshi daily high-temperature event closes (about 21:00 local time on the measured day), the bracket the market favours at 70-96¢ wins less often than its price says. Buying its NO at the ask a minute later pays more than Kalshi's taker fee.
- **Why it could exist.**
  - Le (2026, arXiv 2602.19520): 292 million trades on Kalshi and Polymarket, cut-off 2025-12-31. Kalshi weather prices were too extreme close to resolution. Logistic recalibration slopes by time to resolution were 0.69 (0-1 h), 0.84 (1-3 h), 0.74 (3-6 h), 0.87 (6-12 h), 0.91 (12-24 h) and 0.97 (24-48 h); 1 is calibrated. At 0.74 a 90¢ price wins about 84%. Sports, crypto and finance sat near 1.
  - **A settlement detail.** Kalshi settles these markets on the station's NWS daily climate report (the rules name the report, e.g. CLIAUS). That maximum comes from the station's continuous readings, so it can exceed every hourly report. Polymarket's temperature markets settle on the highest routine hourly report (LEARNINGS). A trader who reads the hourly maximum as the answer is too sure of its bracket, most of all when it sits near a bracket edge.
- **Who pays.** Late-evening buyers of the favoured bracket, and holders of the adjacent brackets who sell them cheaply.
- **The number that shows whether they still pay:** the favoured bracket's win rate against its yes bid at the decision time (information, `favourite_calibration_at_decision_by_bid_decile`).
- **Against.**
  - Le's slopes are fitted on trade prices, which are noisy around the true quote; noise in the price alone flattens a fitted slope below 1. So part or all of the effect may vanish at the ask.
  - The sample ends in 2025, and weather traders on Kalshi have grown since.
  - The lab's screens found midpoints about fair and a taker paying the cross (strategies 19, 21, 29, 41, 44). Its weather screens found Polymarket's prices sharper than a forecast model (#18), long shots about 1¢ dear a day ahead (#19), and harvests within minutes of each hourly report (#27, #33).
  - Prior about 5%.

## Data
- **Markets** (`screen.py list`): Kalshi's live route `GET /markets?series_ticker=S&status=settled&min_close_ts&max_close_ts` for the 24 US daily-high series in `params.json` `series`, closes 2026-10-06 00:00 UTC to 2026-12-06 00:00 UTC (measured dates 2026-10-05..2026-12-04). Each event is one city-day with 6 markets: two tails and four 2°F brackets. Kept: ticker, event, bracket label and strikes, close and settlement times, result and settlement value.
- **Quotes** (`screen.py candles`): `GET /markets/candlesticks?market_tickers=…&start_ts&end_ts&period_interval=1` (1-minute candles with the yes bid and yes ask, at most 10,000 ticker-minutes a request), from 3 hours before each decision time to 180 s after it. Markets the batch route refuses are read one by one on `/historical/markets/{ticker}/candlesticks`. An event that fails twice counts as failed.
- **Coverage before the freeze** (`probe_listing.py`, listing fields only: no price, quote, volume, result or settlement value read): 24 series with 61 events each (Houston 60), 1,463 events and 8,778 markets, 23-24 events a measured date. All markets close 01:00 local time on the next calendar day, except Phoenix at 00:00 MST. Each series closed at the same UTC hour on every date of one daylight-saving regime. So no event closed early, and the close was known from the listing. Markets open about 40 h before the close and settle about 6.2 h after it.
- **Point in time.** The decision uses candles ending at or before the decision time. The fill uses candles ending at or before the fill time. Results are read only to settle positions.

## Rules
1. **Events.** Every event of the 24 series in the window. An event is regular when all its markets share one close time on the hour and its ticker gives the measured date. Irregular events are counted and skipped.
2. **Quotes.** A market's quote at time t is the last 1-minute candle ending at or before t, if it ended after t − 10,800 s (`quote_max_age_s`). A candle exists for a minute in which the quote or a trade changed, so the last one is the standing quote. Its bid and ask are the candle's yes bid and yes ask closes. A price is valid when strictly between 0 and 1.
3. **Decision time.** T = the event's close − 14,400 s (`decide_before_close_s`): 21:00 local time (20:00 in Phoenix) on the measured day. One decision an event.
4. **Favourite.** At T, the event's market with the highest valid yes bid. Ties go to the higher yes ask, then to the first ticker in alphabetical order.
5. **Signal.** The favourite's yes bid at T is 0.70-0.96 (`fav_bid_min`, `fav_bid_max`), its yes ask at T is valid, and the ask minus the bid is at most 0.05 (`spread_max`).
6. **Fill.** At f = T + 60 s (`fill_delay_s`), buy 100 contracts (`contracts`) of the favourite's NO at its NO ask, 1 − the yes bid of the quote at f. This needs a valid yes bid at f, a NO ask of 0.04-0.30 (`no_ask_min`, `no_ask_max`), and the market still open at f. Otherwise the event has no position.
7. **One position an event,** at most one decision. Events are taken in order of T, then event ticker.
8. **Bank.** $768 (`bank_usd`) in 24 slots of $32 (`slot_usd`). That is one slot a city: 100 contracts at most 30¢ plus the fee cost at most $31.47. A signal is skipped ("cap") while 24 positions are open. A position is open from T to its market's settlement time, or the close + 43,200 s (`settle_fallback_s`) if none is recorded.
9. **Held to settlement.** NO pays $1 a contract when the market's result is "no", $0 when "yes", and 1 − the settlement value when it is another value in 0-1. A position with neither is "unresolved": counted, and left out of P&L.
10. **P&L** of a position = 100 × (NO payout − q) − fee(q), where q is the NO ask paid.
11. **Units.** The unit is the measured date: one P&L per date, the sum of its positions. units = measured dates with at least one resolved position.
12. **Month and gates.**
    - The window is 61 days (`window_days`) = 2.004 months of 30.4375 days (`month_days`).
    - pct_month = total P&L ÷ $768 ÷ 2.004 × 100; usd_month = total P&L ÷ 2.004; stress_pct_month the same at stress costs.
    - pct_month_without_best: pct_month after removing the largest of these, if positive: the best position, the best measured date's sum, the best series' sum.
    - t: the mean of the daily P&L over its standard error, across units.
    - candle_fail_share: regular events whose candles failed twice, divided by regular events.

## Costs
- **Primary.**
  - Fill at the recorded NO ask (1 − yes bid) of the minute after the decision. Charter: decide on one snapshot, fill on the next.
  - Plus Kalshi's taker fee per order: ceil(0.07 × 100 × q × (1 − q)) to the cent (series fee type "quadratic", multiplier 1, from the coverage probe). That is $0.63 (0.63¢ a contract) at q = 10¢.
- **Stress** (`stress_add`): every fill 1¢ dearer, with the fee at that price.
- No maker fills, no rebates, no exit before settlement.
- **Capacity.** Not measured: Kalshi's candles carry no sizes. After the verdict, an exploration of the trade tape may report the contracts takers traded at or under each fill price.

## Control
- **Cash.** t is the mean of the daily P&L over its standard error. Cities on one date share weather and attention, so the date, not the city-day, is the unit.
- **Information only, not gates:**
  - the same positions at the fill minute's midpoint with no fee: the overconfidence before costs;
  - the mirror: the favourite's yes bought at its ask at f, on the same events;
  - the favourite's win rate against its yes bid and midpoint at T, in deciles of the bid, over all events with a favourite (the number in Mechanism);
  - t by position, and t by position clustered by date;
  - P&L by NO-ask band, series, month, and half of the window (before or after 11-05).

## Bar
- `gates.json`. VOID if units < 30 or candle_fail_share > 0.05.
- Otherwise PASS only if all hold:
  - luck: t ≥ 2.66;
  - stress: stress_pct_month > 0;
  - money: pct_month ≥ 20;
  - one_bet: pct_month_without_best ≥ 10.
- Else FAIL. `VERDICT.json` is the record. A pass on under 50 units would register nothing until repeated on data the screen has not used (charter).

## Power
- **Units.** 61 measured dates. Expected positions: about 8-15 a date (the favourite must sit at 70-96¢ with a tight quote at 21:00 local), about 500-900 in all.
- **Luck threshold.**
  - One position's result at a NO price near 10¢ has an sd of about 100 × 0.3 = $30.
  - At about 10 positions a date the daily sum's sd is about $95, so the standard error over 61 dates is about $12.2. Luck needs a daily mean of about 2.66 × 12.2 ≈ $32: about +3.2¢ a contract after the fee.
  - With a fee of about 0.6¢, the favourite's NO must win about 3.9¢ a contract more often than its ask.
- **Power.** About 50% at +3.2¢ a contract net, and about 80% at +4.3¢ net. Le's slope of 0.74 at a 90¢ favourite implies about +6.4¢ at the midpoint, so about +4.3¢ at the ask after half a 3¢ quote and the fee. The power is under 10% if the true effect is +1¢.
- **Money at the luck threshold.** About $32 a date × 30.4 ≈ $970 a month, +127% a month on $768, so luck is the binding gate. The stress cost ($1 a position, about $10 a date) leaves it positive.
- **If it passes.** A forward stage can run in arrears from Kalshi's public candles. Each tick replays the decisions since the last one, deciding on candles ending before each decision time, which is a design the lab has used for history but not yet forward. Such a stage from about 12-08 to 2027-01-03 would hold about 25 measured dates. That is under 80% power for the experiment's luck bar of about 2.04. The deadline-stage rule allows it if the protocol says so.
