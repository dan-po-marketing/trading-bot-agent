# Screen S = 47: do Kalshi's 15-minute "at least" windows pay YES while the underlying's market is shut?

Director, 2026-12-10, written before any quote, trade, settlement value or outcome of these markets was read. The only
probe (`probe_rules.py`, output `work/rules.json`) read listing fields and rules text: fee type, the rules' wording with
every number masked, the strike type, how many decimals the strikes carry (counts only, no strike was kept), and the
UTC hours and weekdays at which windows open. Bar: t ≥ 2.78 (S = 47). Every number the rules use is in `params.json`.
Kind: **other** (lead directive 6, item 4): a fallback clause in the contract's rules, not a lag between two markets and
not a sports, weather, mentions or politics market.

## Mechanism
- **Claim.** Kalshi lists a new 15-minute "up or down" market every quarter hour on 19 series outside crypto: oil,
  gas, metals, currencies, Treasury yields and the S&P 500 (`KXWTI15M`, `KXGOLD15M`, ..., `KXINX15M`). Each settles
  YES if the close of the reference's 1-minute candle at the window's end "is at least" the close of the 1-minute candle
  at its start (strike type `greater_or_equal` on every sampled market of all 19 series; `has_at_least` 1,000 of 1,000
  sampled rules). The rules add: "If no data is published by the specified source agency for the specified time, then
  the most recently available published data will be used to resolve the market." So a window that starts and ends
  while the reference publishes nothing settles on the same number twice, a tie, and a tie pays YES.
  - Kalshi lists such windows. The probe found `KXWTI15M`, `KXNATGAS15M` and `KXBRENT15M` windows opening at 22:00-22:45
    UTC (17:00-17:45 ET, CME Globex's daily break for energy) on weekdays, and 40 windows each on Saturdays UTC (Friday
    evening ET, after the futures' weekly close) in the newest 1,000 markets of each. The metals, currencies, yields and
    the S&P 500 had no windows at 22:00 UTC and none on Saturday UTC.
  - Whether the reference really stands still then is not known before the data: the settlement source is Pyth's
    feed (`PYTHOIL`, `BRENT`, `NATGAS`), whose publishers may include venues that trade around the clock. The rule
    therefore does not use any exchange schedule. It uses the strikes alone: the strike of each window is the value
    that settled the window before it, so two equal strikes mean that window tied, and three equal strikes in a row mean
    the reference stood still for 30 minutes. That is public at the window's open.
- **Who pays:** takers who buy NO in a window whose outcome is already fixed by the fallback clause, treating it as a
  coin flip, and quoters who keep a two-sided market around 50¢ in it.
- **The numbers that would show they stopped (written before the data):**
  1. `offered_share`: of the qualifying windows (rule 2), the share in which YES was offered at 98¢ or less at a fill
     minute (rule 5). Near zero if quoters price a standing reference at 99¢ or more, or pull their quotes.
  2. `tie_rate`: of the qualifying windows, the share that tied themselves (the next window's strike equals this one's,
     or the settlement value equals the strike). Near zero if the reference moves in these hours after all.
  3. `won_share` against `mean_fill`: how often the YES positions won against what they cost.
- **Why it is new.** No row of `knowledge/strategies.md` traded a contract's own fallback clause:
  - #27 and #33 (F) sold weather buckets an airport report had already ruled out: an outcome settled by a published
    observation, on Polymarket, against fast takers;
  - #58 and #63 (Q) bought Kalshi ladders and a coin race that lagged a moving perp; here nothing moves;
  - #62 (E) bought near-certain sides at Kalshi's 1¢ floor, priced by a volatility model;
  - #44 (E) tested Kalshi's YES premium and excluded financials and commodities.
- **Family and sub-family:** F (outcomes already settled by public data), a new sub-family: Kalshi's 15-minute windows
  while the reference is shut. F is closed (`small`): settlement lag was real but small, and takers a minute late paid
  99.8-99.9¢ (#33). Its arithmetic does not bind here: a 15-minute window turns the stake 4 times an hour, so +20% a
  month on the $100 bank ($20) needs about 1.1 positions a day at 2¢ a contract after the fee (Power). The last two rows
  of `strategies.md` are #62 (E, the tick floor) and #63 (Q, the coin race).
- **Prior:** about 5% that this screen passes. Against: anyone who reads the rules sees the clause, these markets carry
  heavy volume (`KXWTI15M` a median 119,752 contracts a window, census 12-04), and a quoter who knows the CME schedule
  quotes YES at 99¢ or leaves the book; Pyth may publish oil prices from around-the-clock venues, so the windows may not
  tie at all; and the window after a standing half hour can be the first one after the futures reopen (18:00-18:15 ET),
  a coin flip the rule buys at its price. For: Kalshi listed these windows for months on a schedule that ignores the
  futures' breaks, its own rules foresee "no data", and a quoter who prices a 15-minute window from recent volatility
  alone sees no reason to leave 50¢.

## Data
- **Kalshi** (`api.elections.kalshi.com/trade-api/v2`, keyless from a runner; LEARNINGS "Ops"). Historical cutoff
  2026-10-10 00:00 UTC (probe, 12-10): settled markets from then are on the live routes.
  - Listing: `/markets?series_ticker=S&status=settled&min_close_ts&max_close_ts&limit=1000`, one request chain per series
    and 5-day slice of close times: ticker, open and close times, `floor_strike`, strike type, `result`,
    `expiration_value`, `price_level_structure`.
  - Quotes: `/markets/candlesticks?market_tickers=<≤100>&start_ts&end_ts&period_interval=1` (at most 10,000
    ticker-minutes a request; `params.json` caps a request at 9,000): 1-minute candles with the yes bid and the yes ask
    at each minute's end, read from the window's open to 7 minutes after it. A candle exists only for a minute in which
    something changed, so the quote standing at time t is the close of the last candle ending at or before t and after
    the open. Candles carry no sizes.
  - Trade tape (information, capacity only): `/markets/trades?ticker&min_ts&max_ts`.
- **Period:** windows closing 2026-10-11 00:00 UTC to 2026-12-10 00:00 UTC (60 days). No screen has read these
  series' quotes or outcomes.
- **Point in time.** A window's strike is set at its open from the reference's candle at that time, and it equals the
  settlement value of the window that closed then. The decision at minute t ≥ open + 60 s uses the strikes of this
  window and the two before it and the quote standing at t; the fill uses the quote standing at t + 60 s. `result` and
  `expiration_value` are read only to settle and to measure `tie_rate`.

## Rules
1. **Windows.** Every settled market of the 19 series in `params.json` closing in the period with strike type
   `greater_or_equal`, close − open = 900 s, a `result` of `yes` or `no` and a `floor_strike`. Others are counted and
   dropped.
2. **Qualifying window.** Window k of a series qualifies when the market of the same series closing at k's open (k − 1)
   and the market closing at k − 1's open (k − 2) both exist, and the three strikes are equal after rounding to 6
   decimals (`previous_ties_required` = 2: windows k − 2 and k − 1 both tied, so the reference stood still for the 30
   minutes before k opened). Every other window is not traded.
3. **Kalshi's pause.** A decision or fill minute inside Kalshi's weekly trading pause (Thursday 03:00-05:00 ET, from
   its exchange schedule) is not used (counted); the scan goes on at the next decision minute.
4. **Signal.** At decision minutes t = open + 60 × j, j = 1 to 5: the first j at which the standing YES ask is from
   2¢ to 98¢.
5. **Fill.** At t + 60 s, the YES ask standing then, only if it is from 2¢ to 98¢ and at most 1¢ above the signal's
   ask. Otherwise the signal is missed (counted) and the scan goes on at j + 1 (the last fill minute is open + 6
   minutes).
6. **Position:** 20 contracts of YES, one per window at most, held to settlement: 20 × ($1 if `result` is `yes`, else
   0) − 20 × the fill price − the fee. No NO is ever bought (the mirror NO below is information).
7. **Bank:** $100 = 5 positions × 20 contracts × $1, the cap on the capital at work (charter, "Pass", condition 1). A
   position is open from its fill to its window's close. A fill that would make a sixth position open at once is
   skipped (counted); fills are taken in order of fill time, then the series order of `params.json`.

## Costs
- **Primary:** the recorded YES ask at the fill minute plus Kalshi's taker fee per order, 0.07 × 20 × q × (1 − q)
  rounded up to the cent (`quadratic`, multiplier 1 on all 19 series; probe 12-10).
- **Stress:** the fill price + 1¢ a contract (an offer that is gone and taken a tick worse), fee at that price.
- Candles carry no sizes, so the stake is checked against the trade tape (information): contracts that takers bought
  YES at or under the fill price within 60 seconds of the fill minute, for up to 300 positions read evenly over the
  sample.

## Control
- **Luck:** cash. t of the daily P&L (UTC date of the window's close) over dates with a position.
- **Mechanism (information):** `offered_share`, `tie_rate`, `won_share` against `mean_fill` (Mechanism); the mirror NO
  (bought at 1 − the yes bid at the same fill minute, same size and fee) in the same windows; the same rule with one
  previous tie instead of two (windows k − 1 tied only), as information; splits by series, by UTC hour and weekday, by
  fill price (2-50¢, 50-90¢, 90-98¢), by month, and by whether the window's last minute falls in CME Globex's energy
  closure (Monday-Thursday 17:00-18:00 ET, Friday from 17:00 ET, Saturday, Sunday before 18:00 ET), which the rules do
  not use.

## Bar
Gates (`gates.json`), all at primary costs unless named:
- `luck`: t ≥ 2.78 (S = 47);
- `stress`: `stress_pct_month` > 0;
- `money`: `pct_month` ≥ 20 (+20% a month on the $100 bank, $20 a month);
- `one_bet`: `pct_month_without_best` ≥ 10, the lower of the results without the best date and without the best
  series.
- Void: fewer than 30 units; a listing slice that failed; more than 5% of candle requests failed.
- "Real, too small": luck passes and money fails with the result above zero.

## Power
- Units are UTC dates. The period (Sunday 10-11 to Wednesday 12-09) holds 60 dates: 35 Monday-Thursday dates with a
  CME daily break (22:00-23:00 UTC in winter time), 8 Fridays and 8 Saturdays (Friday evening ET falls on both UTC
  dates), about 51 that could hold a position. The luck gate needs a per-date Sharpe of about 2.78 ÷ √51 ≈ 0.39.
- What the rule can see, if the energy references stand still in their breaks: on a Monday-Thursday about 2 standing
  windows a series (the third and fourth quarter hours of the break) and the first live window after it (a coin flip);
  on a Friday evening up to about 26 standing windows a series until Kalshi stops listing. Chance ties in live hours
  rarely come twice in a row (the 2-decimal oil strikes move several cents in 15 minutes).
- Example, if standing windows are offered at a mean 90¢ and tie 99% of the time: +$1.67 a position (20 × 9¢ less the
  13¢ fee); a weekday with 4 such and 2 coin flips at about 50¢ (each about −$0.60 expected, sd about $10) has a mean
  of about +$5.5 and an sd of about $14, a per-date Sharpe of about 0.39, and Fridays add tens of positions. At a mean
  of 98¢ a standing window makes about +$0.17 and the coin flips decide the luck gate: the screen then answers that
  the clause is priced.
- The money gate needs about $0.66 a day: about 2 standing windows a day at 90¢, or 4 at 96¢.
- A pass on fewer than 50 dates registers nothing (charter, "Small samples"). If it passes on 50 or more, the forward
  stage reads the same public listing and candles a day late; its length comes from this screen's mean and standard
  deviation of daily P&L at stress costs: ((luck bar + 0.84) × sd ÷ mean)² dates.
