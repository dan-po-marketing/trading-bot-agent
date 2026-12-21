# Screen 52 (2026-12-21): the NO of the afternoon favourite in Kalshi's daily high-temperature markets

S = 52, screen bar t ≥ 2.82 (√(2 ln 52) = 2.8111, rounded up). Family V (late-day overconfidence in weather markets). Kalshi is a charter venue since 11-30. One idea, one rule; any variant is a new screen in a new folder. Numbers: `params.json`. Gates: `gates.json`. Runs: `screen.py list`, `screen.py candles` (repeated until it prints "complete"), `screen.py sim`. The code is screen 49's `screen.py`, which ran clean, with the routes, the decision time, the signal and the fill check changed.

## Why this screen may run (director.md, "next screen")
- **A revive condition that now holds.** `knowledge/plain.json` "reasons" 50 (screen 34): «Только если найдётся час, когда фаворит ещё стоит 70–96 центов, хотя бы в 30 новых днях; в 21:00 исход уже почти всегда решён» (only with an hour at which the favourite still stands at 70-96¢, on at least 30 new days). The map's V row says the same: "a decision time at which 70-96¢ favourites are common, on ≥ 30 measured dates no screen has used".
  - **The hour:** 14:00 local clock time on the measured day. That is about 10 hours before the close (the close is about midnight to 01:00 local in 2025-2026; probe below), inside Le's 6-12 h band, and before the usual time of the daily maximum, so the market should not yet have decided.
  - **The new days:** measured dates 2025-01-01..2026-04-29. Screen 34 read closes 2026-10-06..12-06, and screen 49 read closes 2026-05-01..10-06 and 2026-12-06..12-19. No screen read any date in this window.
- **Not a variant of the closed kind** (map header): there is no event to be behind. The rule decides at a fixed clock time on a calibration claim, and the claim's size (about 3¢ at the midpoint) is set in Mechanism before the data.
- **Sub-family rule:** the last two rows of `strategies.md` are #71 (E, draw aversion in Kalshi soccer) and #72 (E, the over in Kalshi game totals). Neither is family V.

## Mechanism
- **Claim.** At 14:00 local on the measured day, a favoured bracket bid 70-96¢ wins less often than its price says, by more than the half quote and Kalshi's fee. So its NO, bought at the NO ask (1 − the yes bid), is cheap.
- **Why it could exist.** Le (2026, arXiv 2602.19520), on Kalshi trade prices through 2025: weather prices were too extreme, with a fitted calibration slope (in log-odds) of 0.87 at 6-12 hours before resolution, against near 1 in sports, crypto and finance. At a slope of 0.87, a favourite priced 85¢ wins about 82% and one priced 75¢ about 72%: its NO is worth about 3¢ more than its midpoint. Retail buyers read an app's forecast high as the answer and pay up for the bracket it names, while the daily maximum is still hours away.
- **Who pays.** The buyers of the favoured bracket at 70-96¢ in the early afternoon, and the sellers of its NO.
- **The number that shows whether they still pay:** over every event whose favourite at 14:00 local is bid 70-96¢ with a quote at most 5¢ wide, the favourite's win rate minus its decision midpoint (metric `fav_win_minus_mid_cents`, t by date). The claim needs it at about −2¢ or lower. At zero or above, nobody pays.
- **Against.**
  - #19: Polymarket weather midpoints were calibrated within about 1¢ in every band.
  - #70: at 21:00 local, 2,619 of 2,619 favourites bid 99¢ won. So Le's steep slopes at 0-6 hours (0.69-0.84) did not describe Kalshi's quotes in 2026. Noise in trade prices flattens a fitted slope, and that may explain the 0.87 too.
  - #27 and #33: Kalshi's weather traders read 5-minute station data and public model forecasts.
  - About 2025: Le's sample ends 2025-12-31, so 2025 lies inside it. Le measured trade prices, and this screen fills at quotes. 2026 lies outside Le's sample, and the result by year is reported.
  - Prior about 1% that it passes this screen.

## Data
- **Markets** (`screen.py list`): the 20 US daily-high series in `params.json` `series` (screen 49's list without the four series that start in August 2026: EWR, SAN, SDF, TTN). Historical route `GET /historical/markets?series_ticker=S`, all pages. An event is kept when its ticker's measured date is 2025-01-01..2026-04-29 (`date_from`, `date_to`). Kept fields: ticker, event, bracket label and strikes, close and settlement times, result, settlement value, price level structure.
- **Coverage before the freeze** (probes; listing fields and candle row counts only; no price, quote, volume or result was read):
  - `probe_listing.py`: the historical cutoff covers closes to late October 2026. AUS, CHI, MIA and NY have events from 2021-2023, and DEN and PHIL from 2024-11. LAX starts 2025-01-06. The 13 "KXHIGHT" series start 2026-01-15..02-12. In 2025, 625-644 events a quarter; in 2026 Q1, 1,418. Every series has one close time in every event, and 6 markets an event from 2025 on.
  - Candle rows, 2 events a month, in the 6 hours before close − 12 h: in 2023-2024 often 0-50 rows a market (thin); from 2025-03, about 100-360 rows a market. 2025-01..02 were thinner (2-220 rows). That is why the window starts in 2025 and not earlier.
  - `probe_summary.py`: closes fall at minute :59 (older series, most events) or :00 (KXHIGHT series and some events), at 03-08 UTC depending on the zone and the season. So the decision time is set on the local clock, not as an offset from the close. Settlement came a median 5.6-10 hours after the close in 2025-2026 (90th percentile 7-12 hours).
- **Quotes** (`screen.py candles`): 1-minute candles from 6 hours before each decision time to 180 s after it, on the historical route `GET /historical/markets/{ticker}/candlesticks?period_interval=1`, one request a market. An event that fails twice counts as failed.
- **Point in time.** The decision uses candles ending at or before the decision time. The fill uses candles ending at or before the fill time. Results are read only to settle positions.

## Rules
1. **Events.** Every event of the 20 series with a measured date in the window. An event is regular when all its markets share one close time, its ticker gives the measured date, and the decision time is at least 3,600 s (`min_before_close_s`) before the close. Irregular events are counted and skipped.
2. **Quotes.** A market's quote at time t is the last 1-minute candle ending at or before t, if it ended after t − 21,600 s (`quote_max_age_s`). Its bid and ask are the candle's yes bid and yes ask closes, in dollars. A field named `close_dollars` is read as dollars. A `close` that is an integer, or a string with no decimal point, is read as cents. A decimal `close` is read as dollars when it is at most 1, else as cents. A price is valid when it is strictly between 0 and 1.
3. **Decision time.** T = 14:00 (`decide_local_hour`) local clock time on the measured date, in the series' zone (`series`: standard UTC offset and whether it keeps US daylight time). Daylight time runs from the second Sunday of March to the day before the first Sunday of November. Phoenix keeps none. One decision an event.
4. **Favourite.** At T, the event's market with the highest valid yes bid. Ties go to the higher valid yes ask (an invalid ask counts as 0), then to the first ticker in alphabetical order.
5. **Signal.** The favourite's yes bid at T is 0.70-0.96 (`fav_bid_min`, `fav_bid_max`), and its quote at T is two-sided, with a valid yes ask at most 0.05 above the bid (`fav_width_max`).
6. **Fill.** At f = T + 60 s (`fill_delay_s`), buy 50 contracts (`contracts`) of the favourite's NO at its NO ask q = 1 − the yes bid of its quote at f. This needs: a valid yes bid at f; q of 0.04-0.30 (`no_ask_min`, `no_ask_max`); q at most 0.01 (`worse_max`) above the NO ask at T (1 − the yes bid at T); and the market still open at f. Otherwise the event has no position.
7. **One position an event,** at most one decision. Events are taken in order of T, then event ticker.
8. **Bank.** $320 (`bank_usd`) in 20 slots of $16 (`slot_usd`): one slot a series. 50 contracts at most 30¢ plus the fee cost at most $15.74. A signal is skipped ("cap") while 20 positions are open. A position is open from T to its market's settlement time, or the close + 43,200 s (`settle_fallback_s`) if none is recorded.
9. **Held to settlement.** NO pays $1 a contract when the market's result is "no", $0 when it is "yes", and 1 − the settlement value when the value is another number in 0-1. A position with neither is "unresolved". It is counted and left out of P&L, and the share of unresolved positions is a void condition.
10. **P&L** of a position = 50 × (NO payout − q) − fee(q). fee(q) = ceil(0.07 × 50 × q × (1 − q)) in cents, per order.
11. **Units.** The unit is the measured date: one P&L per date, the sum of its positions. units = measured dates with at least one resolved position.
12. **Month and gates.**
    - The window is 484 days (`window_days`: 2025-01-01..2026-04-29), which is 15.901 months of 30.4375 days (`month_days`).
    - pct_month = total P&L ÷ $320 ÷ 15.901 × 100; usd_month = total P&L ÷ 15.901; stress_pct_month the same at stress costs.
    - pct_month_without_best: pct_month after removing the largest positive one of: the best position, the best measured date's sum, the best series' sum.
    - t: the mean of the daily P&L over its standard error, across units.
    - candle_fail_share: regular events whose candles failed twice, over regular events.
    - unresolved_share: unresolved positions over filled positions.

## Costs
- **Primary.**
  - Fill at the recorded NO ask (1 − yes bid) of the minute after the decision. Charter: decide on one snapshot, fill on the next.
  - Kalshi's taker fee per order, ceil(0.07 × 50 × q × (1 − q)) to the cent: $0.14 at q = 4¢, $0.45 at 15¢, $0.74 at 30¢ (fee type "quadratic", multiplier 1, as in screens 34 and 49).
- **Stress** (`stress_add`): every fill 1¢ dearer, with the fee at that price.
- No maker fills, no rebates, no exit before settlement.
- **Capacity.** Not measured: Kalshi's candles carry no sizes. A position stakes at most $15.74. After the verdict, an exploration of the trade tape may count the contracts traded at or under each fill price.

## Control
- **Cash.** t is the mean of the daily P&L over its standard error. Cities on one date share weather systems, so the date, not the city-day, is the unit.
- **Information only, not gates:**
  - the same positions at the fill minute's midpoint with no fee, where an ask exists;
  - the mirror: the favourite's YES at its ask at the fill minute, with the fee, on the same events;
  - the mechanism's number (`fav_win_minus_mid_cents`, t by date) and the favourite's win rate by decision midpoint in 5¢ bins;
  - t by position, and t by position clustered by date;
  - P&L by NO-ask band (4-10¢, 10-20¢, 20-30¢), year, month, series and price level structure.

## Bar
- `gates.json`. VOID if units < 30, candle_fail_share > 0.05, or unresolved_share > 0.05.
- Otherwise PASS only if all hold:
  - luck: t ≥ 2.82;
  - stress: stress_pct_month > 0;
  - money: pct_month ≥ 20;
  - one_bet: pct_month_without_best ≥ 10.
- Else FAIL. `VERDICT.json` is the record. A pass on under 50 units would register nothing until it was repeated on data the screen has not used (charter).

## Power
- **Units.** 484 measured dates and about 4,500 events: 7 series through 2025 (about 2,540 events) and 20 by 2026-02-12 (about 2,000 events in 2026-01..04). If 30-50% of events give a position, that is about 1,400-2,300 positions, about 3 a date in 2025 and 6-10 in 2026.
- **One position.** 50 NO contracts at about 15¢: the payout's sd is about 50 × √(0.15 × 0.85) ≈ $18.
- **Luck threshold.** At about 4 positions a date (cities close to independent) the daily sum's sd is about $38, so the standard error over about 470 dates is about $1.75. Luck needs a daily mean of about 2.82 × 1.75 ≈ $4.9: about $1.24 a position, or +2.5¢ a contract after the half quote and the fee.
- **Power.** About 80% at +3.2¢ a contract net: (2.82 + 0.84) × 1.75 ÷ 4 ÷ 50. Le's 0.87 slope gives about +3¢ against the midpoint at an 85¢ favourite, less about 1¢ of half quote and 0.9¢ of fee: about +1.2¢ net. At that size the expected t is about 1.35 and the power about 13%. So the screen sees an effect about two to three times Le's, and a fail at Le's size would read `no_answer`.
- **Money at the luck threshold.** About $4.9 a date × 30.44 ≈ $149 a month, +47% a month on $320. So luck is the binding gate. Stress adds $0.50 a position (about $2 a date), which an edge at the luck threshold survives.
- **If it passes.** A forward stage could run in arrears from Kalshi's public candles: each tick would replay the decisions since the last one, deciding on candles that end before each decision time. At about 30 dates a month, 50 units take about 2 months.
