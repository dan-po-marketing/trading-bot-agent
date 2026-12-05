# Screen 31: Kalshi politics favourites two weeks before the expected end

Frozen before any price, quote or result of these markets was read. The probe (`probe.py`) read listing fields only:
series categories and fee multipliers, market tickers, types, and open, close and expected-expiration times.
Numbers: `params.json`. Unit: an event (one position at most). S = 31, luck bar t ≥ 2.63.

## Mechanism
- **The idea.** Two weeks before a political question settles, the favourite (the side priced 60-85¢) is cheap: it
  wins more often than its ask says, by more than Kalshi's fee and the spread. Le (2026) found political prediction
  prices too close to 50% (calibration slope 1.31). The lab's check A (#14) found the opposite on Polymarket 1-7 days
  before the end (favourites won 80.1% at 81.3%; the 1-day and 7-day entries looked the same). This screen asks the
  question where compression should be largest and the lab has never looked: two weeks out, on Kalshi.
- **Who pays.** Buyers of the long-shot side weeks before the outcome (cheap tickets on a change in the news), and the
  lack of patient sellers against them: a 72¢ favourite ties up 72¢ for two weeks to earn 28¢. The 2026-12-04 earners
  review found Polymarket politics wallets that bought near 63¢ and held about 15 days kept their profit out of sample
  more often than other wallets (12 of 24, against 30%).
- **The number that shows they stopped:** the favourites' win rate minus their mean fill price, in cents
  (`win_minus_ask_cents` in `results.json`). The rule needs it above about +9¢ (fee and stress included) to clear
  the money gate; near 0 means the long-shot buyers are not paying.
- **What is new.** No row of `knowledge/strategies.md` tests a two-week horizon or Kalshi political favourites at
  60-85¢: #14 is Polymarket 1-7 days before the end, #44 is cheap YES at 85-98¢ within days on Kalshi, #21 and E3 are
  sports favourites at 90-98¢. It is a new mechanism (time to resolution), filed as a new map family S.
- **Sub-family rule.** The last two rows are #45 (Kalshi linked contracts, F) and #46 (Kalshi TSA, R): other
  mechanisms.

## Data
- **Kalshi public API**, keyless from a runner, base `https://api.elections.kalshi.com/trade-api/v2`.
- **Series:** `/series` read on 2026-12-05: category and fee multiplier (5,397 series in Politics or Elections;
  multiplier 1 on 5,388, 0 on 9). The category and the multiplier are today's values, not point-in-time.
- **Markets:** per series, `/historical/markets?series_ticker=S` (settled before Kalshi's historical cutoff) and
  `/markets?series_ticker=S&status=settled` (after it): ticker, event, type, open, close and expected-expiration
  times, `result`, `settlement_value_dollars`, `settlement_ts`.
- **Quotes:** hourly candles, `/historical/markets/{ticker}/candlesticks` or
  `/series/{S}/markets/{ticker}/candlesticks` (the other route on 404 or 400), `period_interval=60`, from T − 7 days
  to T + 1 hour. A candle exists for an hour in which the quote or a trade changed; its `yes_bid` and `yes_ask`
  closes are the best bid and ask at the hour's end. Candles carry no sizes, so the screen cannot measure capacity;
  a position is 10 contracts (under $9), small against a top-of-book level and large enough that the fee's
  rounding up to the cent costs little.
- **Point in time.** T uses the open time and the expected expiration only. The expected expiration is the market's
  scheduled end; the probe saw candidate events whose close came more than 7 days before it (the 10th percentile of
  the hold was 6.6 days), which an expiration moved to the actual end would not show. The close time is used only to
  require the market to be open at T and at T + 1 hour, which was known then.

## Rules
1. **Universe.** Every series whose category is Politics or Elections. Its binary markets on either route with an
   expected expiration E from 2025-01-01 to 2026-12-01 (excluded) and open, close and expiration times. The window
   starts in 2025, so the 2024 US election, which dominated Le's sample, is not in it.
2. **Market decision hour.** T_m = the first full UTC hour at or after the later of (open + 24 hours) and
   (E − 14 days). The market is kept only if T_m ≤ E − 7 days and T_m is before its close.
3. **Event decision hour.** T = the earliest T_m among the event's kept markets. Its candidate markets are those with
   T_m = T.
4. **Standing quote at a time t:** the last hourly candle ending at or before t and after t − 7 days. It is two-sided
   when 0 < bid < ask < 1.
5. **Favourite side** of a candidate market at T, when its quote is two-sided and ask − bid ≤ 5¢: YES at the ask a if
   60¢ ≤ a ≤ 85¢; else NO at 1 − bid if 60¢ ≤ 1 − bid ≤ 85¢. (With a spread of 5¢ or less at most one side fits.)
   A market with neither does not qualify.
6. **One choice per event:** among the qualifying markets, the narrowest spread, then the higher favourite ask, then
   the ticker in alphabetical order.
7. **Fill at T + 1 hour:** only if the market's close is after T + 1 hour, its standing quote at T + 1 hour is
   two-sided, and the chosen side's ask there (the ask, or 1 − bid for NO) is at most the decision ask + 1¢. The fill
   price q is that ask. Otherwise the event gets no position (no second choice).
8. **Size:** 10 contracts. Cost = 10 × q + fee(q).
9. **Bank: $80**, the cap on the cost of open positions at one moment. Events are taken in order of T, then event
   ticker. A filled position is taken only if the cost of the positions still open at T + 1 hour plus its own cost is
   at most $80; otherwise it is skipped. A position is open from T + 1 hour to its settlement time (`settlement_ts`;
   else the later of its close and E).
10. **Payout** per contract: $1 to the side the `result` names ("yes" or "no"); else, with a settlement value v in
    dollars, v to YES and 1 − v to NO; else the position is refunded (P&L 0, counted).
11. **Results** (`sim`): the metrics below over the taken positions, at primary and stress costs.

## Costs
- **Primary:** the standing ask at T + 1 hour (best price, top of book) plus Kalshi's taker fee per order,
  ceil(0.07 × m × 10 × q × (1 − q) × 100) ÷ 100 dollars, with m the series' fee multiplier. Kalshi charges nothing
  else (no funding, free settlement). Interest Kalshi may pay on balances is not counted.
- **Stress:** every fill 2¢ worse (q + 0.02, at most 0.99), with the fee recomputed at that price.

## Control
Cash: the luck gate's t is against zero. Information only, not gates: the same positions filled at the midpoint
with no fee (the gain before costs, for the "costs" class), and the mirror placebo (the other side of the same market
at its own ask at T + 1 hour, with the fee).

## Bar
- **Unit:** an event with a taken position. **VOID** if units < 100, or if more than 5% of the candidate markets have
  no candles because both routes refused them (`missing_share`).
- **luck:** t ≥ 2.63, where t is the lowest of three t-statistics of the primary P&L in dollars against zero: over
  the positions (one an event), clustered by series (`lab/common.py` `clustered_t`), and over the weekly sums by the
  UTC ISO week of the settlement time.
- **stress:** stress_pct_month > 0.
- **money:** pct_month ≥ 20.0, where pct_month = total primary P&L ÷ $80 ÷ months × 100 and months = 2024-12-18 to
  2026-12-01 (713 days, the span of possible decision hours) ÷ 30.4375 = 23.43. Idle time counts.
- **one_bet:** pct_month_without_best ≥ 10.0: the lowest pct_month after removing the best event, the best series
  (its total), or the best settlement week (its total).
- **Real, too small:** luck passes, money fails, P&L above zero.
- `results.json` also reports `usd_month`, `bank_usd`, every count of rules 1-10, the win rate, the mean fill and
  `win_minus_ask_cents`, the quote ages, all qualifying events without the bank (information), splits by half-year,
  category, price band and December decisions, the gain at the midpoint, the mirror placebo, and the forward power.

## Power
- **Supply (probe, listing times only):** about 2,100 events with a decision hour over the window (118 in a sample of
  300 of 5,397 series), a median of 2 candidate markets an event, and clusters around year-ends. Holds to the close
  or E: 6.6 / 13.6 / 14.0 days (10th / 50th / 90th percentile).
- **Units:** the bank holds about 10 positions of about $7.4, so it can take about 22 a month (30.4 ÷ 13.6 days × 10),
  at most about 520 over 23.4 months. The share of events with a two-sided quote 5¢ wide or less and a favourite at
  60-85¢ is unknown; at 20-40% of 2,100 events and the bank's limit, expect about 250-450 units.
- **One unit:** 10 contracts at about 72¢ pay with an sd of about $4.5 (10 × √(0.72 × 0.28)).
- **Detectable:** at 350 units, t ≥ 2.63 needs a mean of about $0.63 a position (about +8.5% a dollar). The money
  gate needs $16 a month × 23.43 = $375, about $1.07 a position at 350 units (+14.5% a dollar) or $0.72 at 520
  (+9.8%): the money gate, not luck, is the binding one.
- **Forward, if it passes:** units needed = ((bar + 0.84) × sd ÷ mean)²; at the money gate's edge ($1.07, sd $4.5)
  that is about 140 at bar 2.0 and 210 at 2.63. Registration needs those units within 180 days at the forward bank's
  pace, from the measured sd, mean and supply; otherwise a pass registers nothing.
