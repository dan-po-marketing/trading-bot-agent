# Screen S = 41: do Kalshi's hourly price ladders lag the Binance perp by more than a minute?

Director, 2026-12-07, written before any price, quote, trade or outcome of these markets was read. Bar: t ≥ 2.73
(S = 41). Every number the rules use is in `params.json`. Lead directive 6, item 3b: **kind (b)**, a liquid 24/7
market read against a slower one ("crypto strikes on Kalshi ... against the perp between their snapshots, commodity ...
binaries against futures"), with fills at Kalshi's historical 1-minute bid and ask.

## Mechanism
- **Claim.** Kalshi lists hourly "above $K" ladders on crypto coins and on gold, silver and WTI: dozens to hundreds of
  strikes an hour, each its own order book. Each coin and metal trades continuously on Binance's USDⓈ-M perpetual, the
  deepest 24/7 market for it. When the perp moves, a ladder's resting quotes must all be re-priced; slow market makers
  and retail limit orders leave some strikes quoted at the old price for minutes. A taker who reads the perp's move and
  buys the stale side one minute later, at the ask then standing, earns the part of the move the quote has not absorbed.
- **Who pays:** the owners of stale resting quotes on the ladders (slow quoting programs and retail limit orders).
- **The numbers that would show they stopped (written before the data):**
  1. the share of signals whose quote is still there one minute later (`fill_rate`): near zero if quotes catch up
     within the minute;
  2. the mean move of the Kalshi midpoint toward the position in the 5 minutes after the fill (`lag_move_c`, an extra
     gate): at or below zero if the fills were not stale.
- **Why it is new.** No row of `knowledge/strategies.md` tested the latency of a prediction market's quotes behind the
  asset's own continuously trading market:
  - #10 compared a volatility model's level with Polymarket's daily crypto ladders (no lag; decisions daily);
  - #41-43 (Q) bought Polymarket stock binaries while the stock exchange was shut (a closure, not a latency, on another
    venue);
  - #45 looked for crossed strikes inside Kalshi ladders (no outside price);
  - #54 compared two prediction venues during games.
  The model here takes the ladder's own price five minutes earlier as right and adds only the perp's move since, so the
  test is about lag alone, not about a better volatility or basis estimate (#10's failure).
- **Sub-family:** Kalshi price ladders against a perp, a lag. The last two rows of `strategies.md` were Binance perps
  (#56 news shocks, #57 funding settlements).
- **Prior:** about 2% that this screen passes. Kalshi's near-money BTC ladder showed 1¢ quotes with about $1,055 at the
  best ask on 12-03 (`knowledge/reviews/2026-12-04-census-price-markets.md`), which points to fast market makers; the
  smaller coins and the metals showed 2-6¢ quotes and may be slower. #54 found cross-venue gaps gone within a minute
  95% of the time.

## Data
- **Kalshi** (`api.elections.kalshi.com/trade-api/v2`, keyless from a runner; LEARNINGS "Ops"). Historical cutoff
  2026-10-08 (probe, 12-07): settled markets from then are on the live routes.
  - Listing: `/markets?series_ticker=S&status=settled&min_close_ts&max_close_ts&limit=1000` per series and UTC day:
    ticker, event, strike (`floor_strike`, or the ticker's `-T<number>` for `custom` strikes), strike type, open and
    close times, `result`.
  - Quotes: `/markets/candlesticks?market_tickers=<≤100>&start_ts&end_ts&period_interval=1` (at most 10,000
    ticker-minutes a request): 1-minute candles with the yes bid and yes ask at each minute's end. A candle exists only
    for a minute in which something changed, so the quote standing at time t is the close of the last candle ending at
    or before t (from the market's open).
  - Trade tape (information, capacity only): `/markets/trades?ticker&min_ts&max_ts`.
- **Series and perps** (`params.json` `series`): KXBTCD-BTCUSDT, KXETHD-ETHUSDT, KXSOLD-SOLUSDT, KXXRPD-XRPUSDT,
  KXDOGED-DOGEUSDT, KXBNBD-BNBUSDT, KXHYPED-HYPEUSDT (crypto: one event an hour, open 60 minutes, settled on the simple
  average of the CF Benchmarks real-time index over the 60 seconds before the hour), KXGOLDH-XAUUSDT,
  KXSILVERH-XAGUSDT, KXWTIH-CLUSDT (commodities: open 120 minutes, settled on Pyth's 1-minute candle close at the
  hour; about 22 events a weekday). All are `quadratic` fee series, multiplier 1 (probe). Platinum and palladium are
  left out: their Binance perps are the thinnest of the metals, so their last-trade price may itself be stale.
- **Binance** `data.binance.vision` (via its S3 host, keyless from a runner): 1-minute USDⓈ-M kline archives (monthly
  2026-10 and 2026-11, daily 2026-12-01..06) of the 10 perps: each minute's close (last trade) and trade count.
- **Period:** events closing 2026-10-08 00:00 UTC to 2026-12-07 00:00 UTC (60 days). No screen has read these quotes:
  #44 excluded crypto, financials and commodities; #45 read hourly candles of 11-24..11-30 ladders for crossed strikes
  and could not trade the 1-hour crypto ladders.
- **Point in time.** A decision at minute t uses the perp's closes of minutes ending at or before t and Kalshi quotes
  standing at t and t − 5 minutes; the fill uses the quote standing at t + 1 minute. Outcomes are read only to settle.

## Rules
1. **Events.** Every settled event of the 10 series closing in the period. Its close time C is the markets'
   `close_time`. Markets whose strike type is `greater`, `greater_or_equal` or `custom` with an "above" rule (KXDOGED)
   are the strikes; YES pays $1 if the settlement value is above the strike. A market without a `yes`/`no` result is
   dropped.
2. **Strikes read** (fixed before any decision of the event). At R = C − 56 minutes: S_R = the perp's close of the
   minute ending at R, σ_R = the standard deviation of the perp's 1-minute log returns over the 60 minutes ending at R.
   Read the strikes with |ln(K / S_R)| ≤ 4 × σ_R × √60, plus the 2 nearest strikes on each side of S_R; at most the 50
   nearest. Candles are requested from the event's open to C − 3 minutes. An event with no S_R is skipped (counted).
3. **Decision minutes:** each whole minute t from C − 50 to C − 10 minutes (τ = (C − t) in minutes, 10 to 50).
4. **Inputs at t.**
   - x_t and x_a: the log of the perp's close of the minutes ending at t and at a = t − 5 minutes. Both minutes must
     hold at least one trade; otherwise no decision at t (counted).
   - σ: the standard deviation of the perp's 1-minute log returns over the 60 minutes ending at t (at least 50
     returns), floored at 0.00002.
   - Time to settlement in minutes: τ_t = τ − 2/3 and τ_a = τ + 5 − 2/3 for crypto (the 60-second average), τ and
     τ + 5 for commodities.
5. **The model** (the ladder's own price, moved by the perp). For each strike whose quote standing at a is two-sided
   with ask − bid ≤ 10¢ and midpoint m_a in [5¢, 95¢]: d_a = Φ⁻¹(m_a); D = d_a × σ × √τ_a + (x_t − x_a);
   P = Φ(D / (σ × √τ_t)), the probability that the settlement value is above the strike.
6. **Signal.** With the quote standing at t (bid_t, ask_t): the YES edge is P − ask_t when 5¢ ≤ ask_t ≤ 95¢; the NO
   edge is bid_t − P when 5¢ ≤ bid_t ≤ 95¢ (NO costs 1 − bid_t). A signal is the largest edge over the event's strikes
   and sides at t when it is at least 8¢ (the edge threshold of family Q's rules, #41-43 and E6, used unchanged).
7. **Fill.** One minute later, at t + 1: YES at the ask standing then, NO at 1 − the bid standing then, only if that
   price is at most the decision price + 1¢. Otherwise the signal is missed (counted) and the scan goes on at t + 1.
8. **Position:** 25 contracts, at most one an event (the first fill), held to settlement: 25 × ($1 if the side won,
   else 0) − 25 × price − the fee. Events of one series do not overlap between fill and close (a commodity event's next
   window opens 10 minutes after its close), so at most 10 positions are open at once.
9. **Bank:** $250 = 10 series × 25 contracts × $1, the cap on the capital at work (charter, "Pass", condition 1).
   No signal is ever skipped for want of cash.

## Costs
- **Primary:** the fill price is the recorded ask (rule 7), plus Kalshi's taker fee per order, 0.07 × 25 × q × (1 − q)
  rounded up to the cent (`quadratic`, multiplier 1).
- **Stress:** the fill price + 1¢ (a tick worse than the recorded quote), fee at that price.
- Candles carry no sizes, so the stake is checked against the trade tape (information): contracts that takers bought
  on the same side at or under the fill price within 60 seconds of the fill minute, for up to 1,500 positions read
  evenly over the sample.

## Control
- **Luck:** cash. t of the daily P&L (UTC date of the event's close) over dates with a position.
- **Mechanism (information):** a placebo run of rules 3-9 with the perp's move set to zero (P₀ = Φ(d_a × √(τ_a / τ_t)),
  the ladder's own price aged by the clock). If it earns what the rule earns, the gain is not the perp's.
- **Lag (extra gate `lag`):** over filled positions with two-sided quotes at the fill and 5 minutes later, the mean
  move of the midpoint toward the position (YES: m(t + 6) − m(t + 1); NO: the negative), in cents, must be above 0.

## Bar
Gates (`gates.json`), all at primary costs unless named:
- `luck`: t ≥ 2.73 (S = 41);
- `stress`: `stress_pct_month` > 0;
- `money`: `pct_month` ≥ 20 (+20% a month on the $250 bank, about $50 a month);
- `one_bet`: `pct_month_without_best` ≥ 10, the lower of the results without the best date and without the best series;
- `lag`: `lag_move_c` > 0.
- Void: fewer than 30 units; a listing slice that failed; more than 5% of candle requests failed; more than 5% of the
  decision windows' perp minutes absent from the archive.
- "Real, too small": luck passes and money fails with the result above zero.

## Power
- Units are UTC dates: about 60 in the period. The luck gate needs a per-date Sharpe of 2.73 ÷ √60 ≈ 0.35 or more.
- If the lag is real it should show many times a day (10 series × about 22-24 events a day × 41 decision minutes), so a
  real effect gives a per-date Sharpe far above 0.35; if quotes catch up within the minute, the signals are model noise
  and lose the fee.
- The money gate needs about $1.64 a day on the $250 bank: for example 10 fills a day at about +0.7¢ a contract after
  costs.
- A pass on fewer than 50 dates registers nothing (charter, "Small samples").
- If it passes on 50 or more dates, the forward stage reads the same public candles and archives after the fact; its
  length comes from this screen's mean and standard deviation of daily P&L at stress costs, ((2.0 + 0.84) × sd ÷
  mean)² dates.
