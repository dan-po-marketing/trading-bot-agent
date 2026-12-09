# Screen S = 45: does the 1¢ tick floor overprice near-impossible strikes on Kalshi's hourly crypto ladders?

Director, 2026-12-09, written before any price, quote, trade or outcome of these markets was read for this screen. Bar:
t ≥ 2.76 (S = 45). Every number the rules use is in `params.json`. Kind: **other** (lead directive 6, item 4): a floor
built into the venue's price grid, measured against a liquid reference; not a lag and not a sports, weather, mentions or
politics market.

## Mechanism
- **Claim.** Kalshi's hourly crypto ladders (`KXBTCD`, `KXETHD`, `KXSOLD`, `KXXRPD`, `KXDOGED`, `KXBNBD`, `KXHYPED`)
  list 45-300 "above $K" strikes an hour, each its own book, priced in whole cents (probe 12-09: `price_level_structure`
  `linear_cent`, one price range 0-1 in steps of 0.01, on every sampled market of all seven series). In the last half
  hour most strikes are decided in all but name: the coin would have to move four or more of its recent standard
  deviations to flip them. Their unlikely side still cannot trade below 1¢, and buyers of long shots (and holders of cheap
  crash or squeeze protection) rest bids for it at 1-5¢. A taker who buys the near-certain side at 95-99¢ sells them
  that lottery ticket. If the true chance of a flip is well under the price paid for it, the taker keeps the difference:
  at 99¢ the fee is about 0.1¢ a contract (0.07 × q × (1 − q), rounded up per order), so the position breaks even at a
  flip rate of about 0.9%.
- **Who pays:** the holders of the resting 1-5¢ bids on the unlikely side of strikes far from the money.
- **The numbers that would show they stopped (written before the data):**
  1. `floor_share`: of the decision minutes in which some read strike is near-certain (z ≥ 4, rule 5) on a side, the
     share in which one of them is offered at 95-99¢ on that side. Near zero if nobody bids the unlikely side, or if
     faster takers clear those bids at once.
  2. `flip_rate`: the share of positions whose near-certain side lost, against the break-even rate at the prices paid.
- **Why it is new.** No row of `knowledge/strategies.md` bought the near-certain side of a price ladder at the tick floor
  against a reference price:
  - #44 (Kalshi's YES premium) bought NO at 85-98¢ and excluded crypto, financials and commodities;
  - #16, #21, #28, #29 bought sports favourites at 90-98¢; #48 and #53 (T) late-game leaders at 95-98.5¢, where the
    state of a game sets the chance only roughly;
  - #27 and #33 (F) sold weather buckets already ruled out, as resting orders, on Polymarket's 0.1¢ grid;
  - #58 traded the same Kalshi ladders near the money (5-95¢ prices only) on a perp lag; #10 priced Polymarket's daily
    crypto ladders with a volatility model.
  Here the probability comes from the coin's own price, the minutes left and its recent volatility, and the price is
  pinned near the grid's 1¢ floor.
- **Family and sub-family:** E (mechanical prediction-market biases, the favourite-longshot bias), a new sub-family:
  Kalshi's crypto ladders at the tick floor. E is closed (`costs`); its revive condition asks for a bias at the midpoint
  larger than the recorded spread plus the fee. At the floor the fee is about 0.1¢ and the quote is 1¢ wide, so a flip
  rate under about 0.9% is such a bias. The last two rows of `strategies.md` are #60 (R) and #61 (Q).
- **Prior:** about 3% that this screen passes. Against: Kalshi's crypto ladders carry fast quoting programs (#58: 1-6¢
  near-money quotes; the midpoint caught the perp within minutes), and anyone who takes 1¢ bids within the minute leaves
  none for a taker a minute late. Crypto returns have fat tails, so a 4σ move over minutes is far more common than the
  normal law says (a Student t with 4 degrees of freedom puts about 0.25% beyond 4 standard deviations, one side), and a
  few market-wide jumps can flip many positions on one date. For: the 1¢ grid makes the overpricing of a 0.1% outcome
  structural, and Polymarket's persistent small earners include wallets that buy at a median 99¢ and hold about two
  hours (`knowledge/reviews/2026-12-04-earners.md`, cluster "favourites").

## Data
- **Kalshi** (`api.elections.kalshi.com/trade-api/v2`, keyless from a runner; LEARNINGS "Ops"). Historical cutoff
  2026-10-09 00:00 UTC (probe, 12-09): settled markets from then are on the live routes.
  - Listing: `/markets?series_ticker=S&status=settled&min_close_ts&max_close_ts&limit=1000`, one request chain per series
    and UTC day: ticker, event, strike (`floor_strike`, or the ticker's `-T<number>` for `custom` strikes), strike type,
    `result`, open and close times.
  - Quotes: `/markets/candlesticks?market_tickers=<≤100>&start_ts&end_ts&period_interval=1` (at most 10,000
    ticker-minutes a request): 1-minute candles with the yes bid and the yes ask at each minute's end. A candle exists
    only for a minute in which something changed, so the quote standing at time t is the close of the last candle ending
    at or before t, read from the market's open. Candles carry no sizes.
  - Trade tape (information, capacity only): `/markets/trades?ticker&min_ts&max_ts`.
- **Binance** `data.binance.vision` (via its S3 host, keyless from a runner): 1-minute USDⓈ-M kline archives (monthly
  2026-10 and 2026-11, daily 2026-12-01..07) of BTCUSDT, ETHUSDT, SOLUSDT, XRPUSDT, DOGEUSDT, BNBUSDT and HYPEUSDT:
  each minute's close (last trade) and trade count.
- **Settlement.** The seven series settle on the simple average of CF Benchmarks' real-time index over the 60 seconds
  before the hour (census 12-04, B2). The perp trades in USDT and the index in USD; rule 5's basis margin (0.1%) covers
  the gap between them.
- **Period:** events closing 2026-10-09 00:00 UTC to 2026-12-08 00:00 UTC (60 days). #58 read the quotes of these ladders
  (events closing 10-08..12-07) but traded only 5-95¢ prices near the money; no screen has traded or summarised quotes
  of 95-99¢ on these ladders.
- **Point in time.** A decision at minute t uses the perp's closes of minutes ending at or before t and the Kalshi quote
  standing at t; the fill uses the quote standing at t + 1 minute. Outcomes (`result`) are read only to settle.

## Rules
1. **Events.** Every settled event of the seven series closing in the period whose window (close − open) is at most 120
   minutes (the hourly events; the 5 p.m. ET events that open 25 hours or 7 days ahead are excluded and counted). Its
   close time C is the markets' `close_time`. Markets of strike type `greater`, `greater_or_equal` or `custom` (KXDOGED's
   "above" rule) with a `yes`/`no` result are the strikes; YES pays $1 if the settlement value is above the strike.
2. **Strikes read** (fixed before any decision of the event). At R = C − 31 minutes: S_R = the perp's close of the
   minute ending at R, σ_R = rule 4's σ at R. Read the strikes with |ln(K / S_R)| ≤ 40 × σ_R, plus the 2 nearest strikes
   on each side of S_R; at most the 60 nearest. An event with no S_R or σ_R is skipped (counted). Candles are requested
   from the event's open to C − 1 minute; the rules read only quotes standing at C − 30 to C − 2 minutes.
3. **Decision minutes:** each whole minute t from C − 30 to C − 3 minutes (τ = (C − t) in minutes, 3 to 30).
4. **Inputs at t.**
   - x_t: the log of the perp's close of the minute ending at t; that minute must hold at least one trade, otherwise no
     decision at t (counted).
   - σ = max(σ₆₀, σ₁₄₄₀, 0.00002): σ₆₀ and σ₁₄₄₀ are the standard deviations of the perp's 1-minute log returns over the
     60 and 1,440 minutes ending at t (at least 50 and 1,200 returns). Taking the larger guards against a calm hour
     before a jump. Without both, no decision at t (counted).
   - Time to settlement: τ_e = τ − 2/3 minutes (the settlement averages the last 60 seconds).
5. **Near-certain strikes.** With d = x_t − ln K and the basis margin b = 0.001:
   - the YES side of strike K is near-certain when z = (d − b) / (σ × √τ_e) ≥ 4;
   - the NO side is near-certain when z = (−d − b) / (σ × √τ_e) ≥ 4.
6. **Signal.** For each side separately: among the read strikes whose side is near-certain at t and is offered at t at a
   price from 95¢ to 99¢ (YES: the yes ask; NO: 1 − the yes bid), take the one with the smallest z (the nearest to the
   money). An offer under 95¢ on a near-certain side is not traded (counted as information).
7. **Fill.** At t + 1, the same strike and side at the price offered then, only if it is from 95¢ to 99¢. Otherwise the
   signal is missed (counted) and the scan of that side goes on at t + 1.
8. **Position:** 20 contracts, at most one per event and side (the first fill), held to settlement: 20 × ($1 if the
   side won, else 0) − 20 × price − the fee. Events of one series do not overlap in time, so at most 14 positions (7
   series × 2 sides) are open at once.
9. **Bank:** $280 = 7 series × 2 sides × 20 contracts × $1, the cap on the capital at work (charter, "Pass",
   condition 1). No signal is ever skipped for want of cash.

## Costs
- **Primary:** the fill price is the recorded offer (rule 7), plus Kalshi's taker fee per order, 0.07 × 20 × q × (1 − q)
  rounded up to the cent (`quadratic`, multiplier 1; probe 12-09).
- **Stress:** the fill price + 0.5¢ a contract, fee at that price. At the floor a full tick worse is $1, a price at which
  the trade is not made at all, so the stress charges half a tick: the cost of an offer that is gone and filled later
  at a worse moment.
- Candles carry no sizes, so the stake is checked against the trade tape (information): contracts that takers bought on
  the same side at or under the fill price within 60 seconds of the fill minute, for up to 1,000 positions read evenly
  over the sample.

## Control
- **Luck:** cash. t of the daily P&L (UTC date of the event's close) over dates with a position.
- **Mechanism (information):** `floor_share` and `flip_rate` (Mechanism); the win rate against the normal law's chance at
  each position's z; splits by fill price (95-98¢ against 99¢), by z (4-6, 6-10, 10 and over), by minutes left, by side,
  by series and by month; the count of near-certain offers under 95¢.

## Bar
Gates (`gates.json`), all at primary costs unless named:
- `luck`: t ≥ 2.76 (S = 45);
- `stress`: `stress_pct_month` > 0;
- `money`: `pct_month` ≥ 20 (+20% a month on the $280 bank, about $56 a month);
- `one_bet`: `pct_month_without_best` ≥ 10, the lower of the results without the best date and without the best series.
- Void: fewer than 30 units; a listing slice that failed; more than 5% of candle requests failed; more than 5% of the
  decision minutes' perp minutes absent from the archive.
- "Real, too small": luck passes and money fails with the result above zero.

## Power
- Units are UTC dates: 60 in the period. The luck gate needs a per-date Sharpe of 2.76 ÷ √60 ≈ 0.36 or more.
- A position at 99¢ makes 1¢ a contract less the fee (0.1¢) less the flip rate × $1: +0.8¢ a contract (+16¢ on 20
  contracts) at a 0.1% flip rate, 0 at 0.9%. At 95¢ the break-even flip rate is about 4.65%.
- The money gate needs about $1.84 a day on the $280 bank: about 12 positions a day at +0.8¢ a contract. The rule can
  take up to 7 series × 23 hourly events × 2 sides ≈ 320 positions a day, so money binds only if offers in the band are
  rare.
- The luck gate binds through the jumps. Example: 100 positions a day at 99¢. A date without a flip makes
  100 × (20¢ − 2¢) = +$18; a flip costs $19.82, so a date on which a jump flips one position on each of the 7 coins
  makes 93 × 18¢ − 7 × $19.82 ≈ −$122. Over 60 dates, two such dates give t ≈ 4.1, three t ≈ 2.8, four t ≈ 1.9
  (flip rates 0.23%, 0.35% and 0.47%), while the money gate passes in all three. So the screen answers whether the
  bids at the floor are there for a taker a minute late, and whether jumps eat the floor's cent.
- A pass on fewer than 50 dates registers nothing (charter, "Small samples").
- If it passes on 50 or more dates, the forward stage reads the same public candles and archives a day late. Its length
  comes from this screen's mean and standard deviation of daily P&L at stress costs: ((luck bar + 0.84) × sd ÷ mean)²
  dates.
