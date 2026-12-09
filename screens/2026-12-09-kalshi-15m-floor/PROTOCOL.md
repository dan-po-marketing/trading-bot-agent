# Screen S = 46: Kalshi's 15-minute coin race against a five-coin model (director, 2026-12-09)

Bar: t ≥ 2.77 (S = 46, √(2 ln 46) = 2.767, rounded up). Kind: `screen`. Family Q (stale or naive prices against a liquid
reference), a fifth sub-family: Kalshi's 15-minute coin race against the five Binance perps. Lead directive 6, item 3b,
kind (b): a liquid market (the perps) against an illiquid one (the race). Not the closed kind (no sports, weather,
mentions or politics).

**Why this candidate.** No revive condition in `knowledge/plain.json` holds today (#62 needs ≥ 30 dates from 12-08,
#58 dates from 12-07, #57 and #59 months from 2026-12, #61 nights from 12-01, #54 30 new games of record). Q is the
best-ranked open family (rank 1.0; D 0.38, held by the lead until directive 9's measurement). The candidate names a
mechanism not yet in `knowledge/strategies.md`: no row priced a contest between several assets. #58 moved one ladder's
own midpoint by one perp's move (a latency), #10 compared a volatility model's level with Polymarket's daily ladders,
#41 one stock's binary with its perp, #62 the tick floor. Sub-families: the last two screens were #61 (Q, leveraged-ETF
perps) and #62 (E, the tick floor), so this is not a third in a row.

**Folder name.** The folder was opened for a first idea, the tick floor (#62's revive on fresh products) on Kalshi's
15-minute crypto up/down markets. `probe_series.py` (coverage only) found those markets on a `tapered_deci_cent` grid
(0.1¢ steps below 10¢ and above 90¢), so they have no 1¢ floor; that idea was dropped before any freeze. The same
probe found the coin race (`KXCRYPTOLEAD15M`), the subject of this screen. One idea is frozen here.

Probes run before the freeze, all coverage or synthetic: `probe_series.py` (series list, settled market counts a day,
tick structures, rules text; `work/probe_series.json`), `probe_lead.py` (the race's series record and rules text of
three events; `work/probe_lead.json`; it also found that numpy is not installed), `probe_selftest.py` (screen.py on
synthetic numbers).

## Mechanism

Kalshi lists a "Coin Race 15 minutes" event every 15 minutes, around the clock: five markets, one per coin, each of
which resolves Yes "If <coin> has the highest return out of BTC (Bitcoin), ETH (Ethereum), SOL (Solana), XRP (Ripple),
and HYPE (Hyperliquid) from Dec 7 - 7:00AM EST to 7:15AM EST" (rules text read by the probe). The return of each coin is
(end − start) ÷ start, where start and end are the time-weighted averages of CF Benchmarks' spot rate over the 60
seconds before the window's start and end, rounded to 0.001%; tied leaders each pay $1 ÷ (number tied), rounded down to
the cent. The markets open at the window's start and close at its end (fee: quadratic, multiplier 1; 1¢ grid,
`linear_cent`).

The fair price of each coin is the chance that its move is the largest of five correlated moves: it depends on the five
volatilities, their correlations, and the moves since the start. That is arithmetic a person picking a coin cannot do by
eye. Two errors follow, both against the person who prices by feel: (1) variance neglect, since the most volatile coin
(usually HYPE) wins the race far more often than one in five and the least volatile (usually BTC, tied to ETH) far less;
(2) leader misjudgment, since a lead of a few hundredths of a percent with 12 minutes left is worth less, or more, than
it looks, depending on the five volatilities. The liquid reference is the five Binance USDⓈ-M perps, which trade every
second and give both the volatilities and the moves. Who pays: race bettors who choose a coin by name or by its current
lead, and any quote that does not follow the joint law. A model built from the perps should then beat the race's quotes
by more than the half quote and the fee.

## Data

- **Kalshi** (keyless, `api.elections.kalshi.com/trade-api/v2`): every settled `KXCRYPTOLEAD15M` market whose close is in
  [2026-10-12 00:00, 2026-12-08 00:00) UTC, listed by UTC day of the close (`/markets?series_ticker=…&status=settled`,
  57 slices; the probe counted 6,360 events from 10-03 to 12-08, 95 a day, 5 markets an event). The start leaves two
  days after the historical cutoff the probe saw (`market_settled_ts` 2026-10-10). Kept per market: ticker, event,
  result, open and close times. 1-minute candles of every market of every event (`/markets/candlesticks`, batch of
  consecutive events, at most 10,000 ticker-minutes and 100 tickers a request): the closing yes bid and yes ask of each
  minute from the open + 1 minute to the close.
- **Binance** (`data.binance.vision`, through its S3 host): 1-minute USDⓈ-M klines (open, high, low, close, trade count)
  of BTCUSDT, ETHUSDT, SOLUSDT, XRPUSDT and HYPEUSDT, monthly files for 2026-10 and 2026-11 and daily files
  2026-12-01..07, from 2026-10-11 00:00 UTC (the covariance needs 240 minutes before the first decision).
- **Unit:** the UTC date of the event's close (57 dates at most).
- Nothing of either source was read before this freeze except the coverage above.

## Rules

1. **Events.** A listed event counts if it has exactly the five coins (by the ticker's last part: BTC, ETH, SOL, XRP,
   HYPE), one open and one close 900 seconds apart, closing in the period, every result `yes` or `no`, and at least one
   `yes`. A coin settled yes pays $1 ÷ the number of coins settled yes, rounded down to the cent; settled no pays 0 (the
   rules' tie clause). A NO contract pays $1 minus the YES payout.
2. **Moves so far.** At a decision minute t (a whole minute, the end of a 1-minute bar), each coin's move is
   x = ln(the perp's close of the minute ending at t) − ln(start reference), with the start reference = (open + high +
   low + close) ÷ 4 of the perp's minute ending at the window's start (a proxy for the 60-second average before the
   start). The decision is skipped (counted as `perp_absent`) if any of the five perps lacks that minute or the start
   minute, or either holds no trade.
3. **Model.** Σ = the sample covariance of the synchronous 1-minute log returns of the five perps over the 240 minutes
   ending at t (at least 200 minutes with all five returns; otherwise skipped). The final log moves are modelled as
   x + √v · L z with L the Cholesky factor of Σ (skipped if not positive definite), z standard normal, and
   v = τ − 2/3 + 1/3 minutes, where τ = minutes from t to the close: the last 60-second average removes 2/3 of a
   minute of variance, and 1/3 of a minute is added for the start reference's proxy error and the perp's basis to CF
   Benchmarks' index (both set here, before any data). P(coin i wins) = the share of draws in which coin i has the
   largest final move, over 4,000 fixed draws (2,000 seeded normal 5-vectors, seed 20261209, and their negatives), the
   same for every decision. Ties at 0.001% are ignored by the model; the payout uses the settlement.
4. **Decision minutes.** t = the window's start + 1, 2, 3, 4 and 5 minutes (τ = 14 to 10 minutes).
5. **Price of a side.** The quote standing at minute t is the last candle ending at or before t (and after the open):
   YES is offered at its yes ask, NO at 1 − the yes bid; a side is not offered without that quote, or at $1.
6. **Signal.** For each coin not yet held in the event, a side is a signal at t if its price a is in [2¢, 98¢] and
   model probability of the side − a − fee(a) ÷ 20 ≥ 5¢ (fee per rule Costs, for 20 contracts). If both sides qualify,
   the larger edge. The first signal of a coin counts; a missed signal leaves the coin open for later decision minutes.
7. **Fill.** The position is bought at the side's price standing at t + 1 minute, if it is offered, in [2¢, 98¢], and at
   most 1¢ above a; otherwise the signal is missed. 20 contracts; at most one position per coin per event (YES or NO);
   held to settlement. Events do not overlap (each opens when the previous closes), so at most 5 positions of at most
   $19.60 each are at work at one moment: **bank $100**.

## Costs

- Kalshi's taker fee: 0.07 × 20 × p × (1 − p) per order, rounded up to the cent (series record: `fee_type` quadratic,
  `fee_multiplier` 1). Paid in the primary result.
- The fill is the standing ask (or 1 − bid) one minute after the decision: the half quote is paid.
- **Stress:** the fill 1¢ worse (one tick), with the fee at the worse price.
- No resting order is assumed filled; no rebate; settlement is free.

## Control

- **Cash** (the luck gate's null: zero).
- **Before costs:** each position at the side's midpoint standing at the fill minute, no fee (`before_costs_usd`, its t
  by date), and the half quote and fees that separate it from the result (`half_quote_usd`, `fees_usd`).
- **The market as forecaster:** the Brier score of the model minus that of the standing midpoint over every coin with a
  two-sided quote at every decision minute (per date mean, t by date: `brier_model_minus_mid`, `brier_t_by_date`;
  negative means the model forecast better).
- **Variance neglect itself:** at the first decision minute, per coin, the mean model probability, the mean midpoint and
  the share won (`calibration_minute1_by_coin`).
- **Lag:** the side's midpoint 3 minutes after the fill minute minus at the fill minute (`mid_move_after_fill_c`).
- The sum of the five asks and of the five midpoints minus $1 at the first decision minute (information).
- Trade tape (information): for up to 300 positions sampled evenly (150 s at most), the contracts takers bought on the
  position's side at or under its fill price within 60 s of the fill minute.

## Bar

- **luck:** t ≥ 2.77 of the daily dollar result over the UTC dates with a position.
- **stress:** stress `pct_month` > 0.
- **money:** `pct_month` ≥ 20 (net per month on the $100 bank, at primary costs: +$20 a month), with the month 30.4375
  days and the period 57 days.
- **one_bet:** `pct_month_without_best` ≥ 10, the lower of the result without its best date and without its best coin.
- **Void** if units < 30, any listing slice failed, more than 5% of candle requests failed, or more than 5% of decision
  minutes lack a perp minute (rule 2).
- PASS needs every gate. A PASS on ≥ 50 units is a candidate for registration only under the charter's three conditions;
  a FAIL is recorded with its class.

## Power

A race position of 20 contracts at a price p has a result sd of about 20 × √(p(1 − p)) dollars, about $8 at 20-50¢.
With n positions a date (positions within a date taken as independent), the date's sd is about $8 √n, and t ≥ 2.77 on
57 dates needs a mean of 2.77 × 8 √n ÷ √57 ≈ $2.94 √n a date, that is about 14.7 ÷ √n cents a contract after costs:
1.5¢ at 100 positions a date, 2.9¢ at 25, 4.6¢ at 10, 6.6¢ at 5. The money gate (+$20 a month, $0.66 a date) binds
only below one position a date, so the luck gate decides. The model needs to see a 5¢ edge after the fee at the
decision quote; a market priced by feel with errors of 5-10¢ would give many signals a date and pass easily, a market
priced by a model gives few signals, chiefly from model error, and fails. The 57 dates clear the void line (30) and
the registration line (50). The prior is low (about 3%): #58 found Kalshi's crypto quotes near a perp model, with
about 3.2¢ of half quote and fee against a 2.1¢ gap.
