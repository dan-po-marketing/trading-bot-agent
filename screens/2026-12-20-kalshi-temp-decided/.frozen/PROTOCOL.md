# Screen 49 (2026-12-20): the NO of a decided favourite in Kalshi's daily high-temperature markets

S = 49, screen bar t ≥ 2.79 (√(2 ln 49) = 2.7899, rounded up). Family V (late-day overconfidence in weather markets). Kalshi is a charter venue since 11-30. One idea, one rule; any variant is a new screen in a new folder. Numbers: `params.json`. Gates: `gates.json`. Runs: `screen.py list`, `screen.py candles` (repeated until it prints "complete"), `screen.py sim`. The code is screen 34's `screen.py`, which ran clean, with the signal and the two routes changed.

## Why this screen may run (director.md, "next screen")
- **A mechanism not yet tested in `knowledge/strategies.md`.** No row bought the near-certain loser's side of a market that looked decided because its settlement source can differ from the data traders watch. #50 tested 70-96¢ favourites that still had a seller. #27 and #33 sold buckets that public reports had already settled; they did not buy the side that the report could still overturn.
- **The one refinement round from a diagnosis** (map header, "Closed kind"; lead directive 7's addendum). Screen 34's `RESULT.md` ("What it says") found that at 21:00 local, 1,402 of 1,454 favourites had no seller below $1. It named this rule as untested: "Whether those 1-3¢ NO prices on decided favourites are too cheap is untested … its only reason would be the settlement detail." This screen runs that rule once, on dates screen 34 did not read: closes before 2026-10-06, and closes from 2026-12-06. It counts in S.
- **Sub-family rule:** the last two rows of `strategies.md` are #68 (Q, forward) and #69 (G). Neither is a dev screen in this sub-family.

## Mechanism
- **Claim.** At 21:00 local on the measured day, four hours before the close, the favoured bracket is bid 90-99¢, mostly with no seller under $1. It loses more often than its NO ask (1 − the yes bid) says, by more than Kalshi's fee.
- **Why it could exist: the settlement source.**
  - Kalshi settles on the station's NWS daily climate report (the rules name it, e.g. CLIAUS). That report's maximum comes from the station's continuous readings, so it can exceed every hourly METAR. It is also kept in whole °F, while the METARs report tenths of a °C.
  - A trader who takes the highest hourly report as the answer is too sure of its bracket. Most of all when that report sits within a degree of a bracket edge.
  - Le (2026, arXiv 2602.19520), on trade prices through 2025: Kalshi weather prices were too extreme near resolution (slope 0.69 at 0-1 h, 0.74 at 3-6 h). At a slope of 0.74, a 98¢ price wins about 95%, so its NO is worth about 5¢.
- **Who pays.** The buyers of the favourite at 97-99¢, who pay up to lock a small gain, and the sellers of its NO at 1-3¢.
- **The number that shows whether they still pay:** the favourite's loss rate against its NO ask over the positions (`no_win_rate` against `mean_no_fill`, metric `win_minus_fill_cents`), and the favourite's loss rate by yes bid at the decision time over all events (information).
- **Against.**
  - NWS offices publish a preliminary climate report for the day in the late afternoon, before 21:00 local. So the market may already know the report's maximum. A late rise after 21:00 is rare.
  - Le's slopes come from trade prices. Noise in a price alone flattens a fitted slope.
  - #27 and #33: weather outcomes that public data settle were harvested within minutes. Kalshi's weather traders read 5-minute data.
  - Prior about 3% that it passes this screen.

## Data
- **Markets** (`screen.py list`):
  - the 24 US daily-high series in `params.json` `series` (screen 34's list);
  - **historical route** `GET /historical/markets?series_ticker=S`, all pages, kept when the close is 2026-05-01 00:00 UTC to 2026-10-06 00:00 UTC (measured dates 04-30..10-04, 158 days);
  - **live route** `GET /markets?series_ticker=S&status=settled&min_close_ts&max_close_ts`, closes 2026-12-06 00:00 UTC to 2026-12-19 12:00 UTC (measured dates 12-05..12-18, 14 days).
  - Kept: ticker, event, bracket label and strikes, close and settlement times, result, settlement value, price level structure.
  - Screen 34 read closes 10-06..12-06 only. The historical cutoff is now 10-24, so this window stops at 10-06.
- **Coverage before the freeze** (probes, listing fields and counts only; no price, quote, volume or result read):
  - `probe_listing.py`: the historical route lists every series from 2026-01..02 or earlier. Each month 05..09 holds about 600-720 events in all. Four series (EWR, SAN, SDF, TTN) start in late August. The live route holds 14 events a series for closes 12-06..12-20 12:00 UTC (336 in all; the 12-19 events had not settled). The series that started in 2024-2026 have 6 markets in every event. Chicago and New York also have older events with 1-5 markets; the rules do not need 6.
  - `probe_candles.py`: the historical candle route `GET /historical/markets/{ticker}/candlesticks?period_interval=1` answered for 18 of 18 markets (3 events in April, July and September), with 22-220 one-minute candles in the 6 hours before the decision, about 0.3 s a request. Candle fields: `yes_bid` and `yes_ask` (open, high, low, close), `price`, `volume`, `open_interest`, `end_period_ts`. The listing route carries `result` and `settlement_value_dollars`.
- **Quotes** (`screen.py candles`): from 6 hours before each decision time to 180 s after it, 1-minute candles. Live events: the batch route `GET /markets/candlesticks?market_tickers=…` (up to 9 events a request). Historical events: one request a market on the historical route. An event that fails twice counts as failed.
- **Point in time.** The decision uses candles ending at or before the decision time, and the fill uses candles ending at or before the fill time. Results are read only to settle positions.

## Rules
1. **Events.** Every event of the 24 series in either window. An event is regular when all its markets share one close time on the hour, its ticker gives the measured date, and one route listed all of them. Irregular events are counted and skipped.
2. **Quotes.** A market's quote at time t is the last 1-minute candle ending at or before t, if it ended after t − 21,600 s (`quote_max_age_s`). Its bid and ask are the candle's yes bid and yes ask closes, in dollars. A field named `close_dollars` is read as dollars. A `close` that is an integer, or a string with no decimal point, is read as cents. A decimal `close` is read as dollars when it is at most 1, else as cents. A price is valid when it is strictly between 0 and 1.
3. **Decision time.** T = the event's close − 14,400 s (`decide_before_close_s`). That is 21:00 local time when the close is 01:00 local. One decision an event.
4. **Favourite.** At T, the event's market with the highest valid yes bid. Ties go to the higher valid yes ask (an invalid ask counts as 0), then to the first ticker in alphabetical order.
5. **Signal.** The favourite's yes bid at T is 0.90-0.99 (`fav_bid_min`, `fav_bid_max`). There is no condition on its yes ask: a decided favourite often has none.
6. **Fill.** At f = T + 60 s (`fill_delay_s`), buy 100 contracts (`contracts`) of the favourite's NO at its NO ask q = 1 − the yes bid of its quote at f. This needs a valid yes bid at f, q of 0.001-0.10 (`no_ask_min`, `no_ask_max`), and the market still open at f. Otherwise the event has no position.
7. **One position an event,** at most one decision. Events are taken in order of T, then event ticker.
8. **Bank.** $264 (`bank_usd`) in 24 slots of $11 (`slot_usd`): one slot a city. 100 contracts at most 10¢ plus the fee cost at most $10.63. A signal is skipped ("cap") while 24 positions are open. A position is open from T to its market's settlement time, or the close + 43,200 s (`settle_fallback_s`) if none is recorded.
9. **Held to settlement.** NO pays $1 a contract when the market's result is "no", $0 when it is "yes", and 1 − the settlement value when the value is another number in 0-1. A position with neither is "unresolved". It is counted and left out of P&L, and the share of unresolved positions is a void condition.
10. **P&L** of a position = 100 × (NO payout − q) − fee(q). fee(q) = ceil(0.07 × 100 × q × (1 − q)) in cents, per order.
11. **Units.** The unit is the measured date: one P&L per date, the sum of its positions. units = measured dates with at least one resolved position.
12. **Month and gates.**
    - The window is 172 days (`window_days`: 158 + 14), which is 5.651 months of 30.4375 days (`month_days`).
    - pct_month = total P&L ÷ $264 ÷ 5.651 × 100; usd_month = total P&L ÷ 5.651; stress_pct_month the same at stress costs.
    - pct_month_without_best: pct_month after removing the largest positive one of: the best position, the best measured date's sum, the best series' sum.
    - t: the mean of the daily P&L over its standard error, across units.
    - candle_fail_share: regular events whose candles failed twice, over regular events.
    - unresolved_share: unresolved positions over filled positions.

## Costs
- **Primary.**
  - Fill at the recorded NO ask (1 − yes bid) of the minute after the decision. Charter: decide on one snapshot, fill on the next.
  - Kalshi's taker fee per order, ceil(0.07 × 100 × q × (1 − q)) to the cent: $0.07 at q = 1¢, $0.14 at 2¢, $0.63 at 10¢ (fee type "quadratic", multiplier 1, screen 34's probe).
- **Stress** (`stress_add`): every fill 1¢ dearer, with the fee at that price. At a 2¢ NO this is a 50% dearer fill.
- No maker fills, no rebates, no exit before settlement.
- **Capacity.** Not measured: Kalshi's candles carry no sizes. A position stakes at most $10.63. After the verdict, an exploration of the trade tape may count the contracts traded at or under each fill price.

## Control
- **Cash.** t is the mean of the daily P&L over its standard error. Cities on one date share weather systems, so the date, not the city-day, is the unit.
- **Information only, not gates:**
  - the same positions at the fill minute's midpoint with no fee, where an ask exists;
  - the favourite's loss rate at T by yes bid (0.90, 0.91, … 0.99, and under 0.90), over all events with a favourite and a result: the number in Mechanism;
  - t by position, and t by position clustered by date;
  - P&L by NO-ask band (≤ 1¢, 1-2¢, 2-4¢, 4-10¢), route (historical or live), series, month, and price level structure.

## Bar
- `gates.json`. VOID if units < 30, candle_fail_share > 0.05, or unresolved_share > 0.05.
- Otherwise PASS only if all hold:
  - luck: t ≥ 2.79;
  - stress: stress_pct_month > 0;
  - money: pct_month ≥ 20;
  - one_bet: pct_month_without_best ≥ 10.
- Else FAIL. `VERDICT.json` is the record. A pass on under 50 units would register nothing until it was repeated on data the screen has not used (charter).

## Power
- **Units.** 172 measured dates. Screen 34 found 1,402 of 1,454 favourites at 21:00 local with no seller under $1. So about 15-22 positions a date are expected, about 2,500-3,800 in all, at NO asks mostly of 1-3¢.
- **One position.** At a 2¢ NO, 100 contracts pay $98 with probability p and lose $2 otherwise. At p = 2-4% the result's sd is about 100 × √(p(1 − p)) = $14-20.
- **Luck threshold.** At about 18 positions a date the daily sum's sd is about $60 (if the cities are close to independent), so the standard error over 172 dates is about $4.6. Luck needs a daily mean of about 2.79 × 4.6 ≈ $12.8, which is +0.71¢ a contract after the fee. With a fee of about 0.14¢, the NO must win about 0.85¢ a contract more often than its ask: about 2.9% against a 2¢ ask.
- **Power.** About 80% at +0.93¢ a contract net, which is (2.79 + 0.84) × 4.6 ÷ 18. That is a favourite losing about 1.5 times as often as its price says. Le's 0.74 slope would give several times that. The power is under 10% if the true edge is +0.2¢.
- **Money at the luck threshold.** About $12.8 a date × 30.44 ≈ $390 a month, +148% a month on $264. So luck is the binding gate. Stress adds $1 a position (about $18 a date), which would erase an edge at the luck threshold: the stress gate needs about +1.15¢ a contract net.
- **If it passes.** A forward stage could run in arrears from Kalshi's public candles. Each tick would replay the decisions since the last one, deciding on candles that end before each decision time. With about 30 dates a month, 50 units take about 2 months.
