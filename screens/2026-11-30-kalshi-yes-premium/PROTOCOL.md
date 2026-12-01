# Screen 28 (2026-11-30): the YES premium on Kalshi, NO bought at the real ask on cheap YES contracts

Director, slot-free run (no experiment live), S = 28, so the luck bar is t ≥ √(2 ln 28) = 2.58. Written at 2026-11-30
about 23:10 UTC, before this screen read any price or outcome. Earlier probes in `../2026-11-30-kalshi-catalog/` read
only the catalogue, market times, spreads at one hour and counts; no price was ever compared with a result. The sha256
of this file is appended to `protocol-hashes.jsonl` at the start of every phase of `screen.py`; if the role cannot
commit, that log is the proof of order.

## Why this screen
- **New information:** Kalshi became a charter venue on 2026-11-30 (Daniel). Its public API keeps every market's YES bid
  and ask history (hourly candles through the batch route, up to 100 markets a request), so a taker can be replayed at
  real asks across the whole exchange, which Polymarket's midpoint history never allowed.
- **New mechanism for `knowledge/strategies.md`:** the YES premium, named in map family E as untested. Rows #19, #21 and
  #30 tested the favourite-longshot bias on Polymarket weather, on six Kalshi game series, and a text rule for
  "nothing happens" on Polymarket. None tested Kalshi's YES/NO asymmetry across its categories.

## Mechanism
Kalshi's takers buy YES far more than NO (about 80% of taker volume in the lab's 11-22 probe of game markets), and
cheap YES contracts are bought as lottery tickets. **Who pays:** retail YES takers (Kalshi's app, Robinhood and other
brokers route retail flow to Kalshi). **Why they keep paying:** the preference for long shots and for "yes" framing is
behavioural, not informational.
- **For:** Becker's analysis of 72.1 million Kalshi trades (secondary reports, 2026): NO contracts beat YES contracts at
  69 of 99 price levels; at 1¢, YES returned −41% and NO +23%; the maker-taker gap is 0.17 points in finance, 2.23 in
  sports and above 7 in world events and media. Bürgi, Deng & Whelan (CEPR DP 20631): cheap contracts win far less
  often than priced. Bartlett & O'Hara (41.6 million Kalshi trades): traders systematically overbet YES in markets
  that mostly settle NO.
- **Against:** the lab's three measurements at real prices were at or below break-even (#21 Kalshi game favourites
  +0.27% a dollar; #19 Polymarket weather NO −1.3%; #30 "nothing happens" −8.9%, void). Becker's makers at 1¢ won
  1.57%, so passive bids at the extremes may sit below fair value, and a taker who sells YES at the bid may keep
  nothing.

## Universe and data (Kalshi public API, keyless, `https://api.elections.kalshi.com/trade-api/v2`)
- **Series:** every series in `GET /series` whose `category` is not Crypto, Financials, Commodities or Exotics. Those
  four are priced off hedgeable underlyings or are parlays (Becker's finance gap 0.17 points); they are excluded before
  the data.
- **Markets:** for each series, `GET /markets?series_ticker=S&status=settled&min_close_ts=2026-11-04&max_close_ts=2026-11-29`
  (all pages); keep `market_type` binary with `expected_expiration_time` E in [2026-11-06 00:00, 2026-11-28 00:00) UTC.
  Outcome: `result` yes or no; a scalar settlement pays `settlement_value_dollars` per YES contract. Markets with neither
  are dropped and counted.
- **Fees:** the series' `fee_type` and `fee_multiplier` (probe 1: nearly all `quadratic`, multiplier 1).
- **Quotes:** `GET /markets/candlesticks?market_tickers=…&period_interval=60` (hourly candles, ≤ 100 tickers and
  ≤ 10,000 periods a request). The quote at hour T is the `yes_bid.close_dollars` and `yes_ask.close_dollars` of the
  last candle with T − 24 h < end ≤ T. Probe 3 showed candles also in hours without trades (quote changes), so the
  last candle is the standing quote. A candle closes at its end, so it is known at T.

## Rules
1. **Decision hour.** For each market, T = the first full UTC hour at or after max(`open_time` + 1 h, E − 24 h). The
   market is a candidate only if T ≤ E − 6 h and T < `close_time` (it was open at T). E − 6 h keeps sports decisions
   before the game (E is the expected end).
2. **Quote.** yb, ya at T (Data). Skip unless 0 < yb < ya < 1 and ya − yb ≤ $0.05.
3. **Eligible.** The NO ask a = 1 − yb is within [0.85, 0.98].
4. **Buy** 5 NO contracts at a on every eligible market (every one, not one per event). Fee (primary): Kalshi's taker
   fee rounded up to the cent per order, ceil(100 × 0.07 × m × 5 × a × (1 − a)) ÷ 100, with m the series'
   `fee_multiplier` (0 if the series charges none).
5. **Hold** to settlement: 5 × (1 if the result is no, 0 if yes, 1 − settlement value if scalar).
6. **The bank ($1,000).** Positions are taken in order of T, ties in order of sha256(ticker); at most 200 open at once
   (5 contracts cost at most $4.90, so 200 fit the bank). A position is open from T to its `settlement_ts`. An eligible
   market met when 200 are open is skipped by the bank (it still counts in the unconstrained book below).

## Costs
- **Primary:** fills at a, fee as rule 4.
- **Stress:** the NO price is a + 1¢ (one tick worse), with the fee recomputed at that price and rounded up.

## Control
**Cash, at 0%.** Under calibrated prices a taker loses its half-spread and fee, so beating zero is stricter than the
calibrated null. Information (no gate): YES bought at ya on the same markets (the mirror), and NO at the midpoint
1 − (yb + ya) ÷ 2 with no fee (the premium before costs).

## Statistics and bar
- **The unconstrained book:** every eligible position, 5 contracts each. Unit: the UTC date of T. A date's P&L is the
  sum of its positions' net. t = mean ÷ sd × √n over dates with positions. Also reported: t clustered by event.
- **The bank:** rule 6, its P&L assigned to the date of T.
- **Pass needs all five:**
  1. luck: the unconstrained book's t by date ≥ 2.58;
  2. stress: the bank's total P&L at stress > 0;
  3. money: the bank's total P&L ÷ $1,000 ÷ months ≥ +5% a month, months = (last − first date of T + 1 day) ÷ 30.44;
  4. not one bet: the bank ≥ +2.5% a month without its best date, without its best series and without its best event;
  5. beats the control: the unconstrained book's net a dollar > 0.
- **Void:** fewer than 1,000 eligible positions, fewer than 15 dates with positions, or more than 3% of quote requests
  failed after retries.
- **Screen power (before data):** the per-dollar standard deviation of a NO bought at 93¢ is about 0.27. With a few
  hundred eligible positions a day over about 22 dates, an edge of about +1% a dollar gives a per-date Sharpe of 0.5 or
  more if events were independent, so t ≥ 2.58 needs an edge of roughly +1% a dollar or more; correlation inside an
  event raises that.

## Registration test (applies only to a PASS)
Projected t in a 42-day stage = the bank's per-date Sharpe × √42 must be ≥ 2.84 (80% power at t 2.0). A pass below it
is recorded as a real effect a stage cannot confirm.

## Information (no gate)
By category, sports against the rest, game-winner series against other sports series, band (85-90¢, 90-95¢, 95-98¢),
spread (1¢, 2-3¢, 4-5¢), hours from T to E, and month; one position per event (the eligible market with the lowest NO
ask) as a robustness check; the mirror and midpoint arms above; supply per day.

## After the verdict
A fail gets a "dev-dead" row in `knowledge/strategies.md`, and family E's map entry records the Kalshi measurement. A
void gets an "untested" row. A pass that meets the registration test becomes an experiment that replays these decisions
forward from the hourly candles, with the same rules and the bank of rule 6.
