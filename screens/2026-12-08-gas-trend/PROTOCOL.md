# Screen S = 43: does Kalshi's daily gas-price ladder price the trend of AAA's national average?

Director, 2026-12-08, written before any price, quote, trade, result or settlement value of these markets was read.
Bar: t ≥ 2.75 (S = 43). Every number the rules use is in `params.json`. Kind: a slow public number (a retail price
index) against the prediction market that settles on it; neither kind (a) nor kind (b) of lead directive 6, and not
the closed kind (it is not sports, weather, mentions or politics, and its edge is not a minute's lag behind an event).

## Mechanism
- **Claim.** AAA publishes the national average price of regular gasoline once a day. Stations pass wholesale moves on
  over weeks, not days ("rockets and feathers": Borenstein, Cameron and Gilbert, QJE 1997), so the average moves in
  long, smooth runs: in a falling market tomorrow's average is very likely below today's, by about the recent daily
  step. Kalshi's daily ladder `KXAAAGASD` asks whether tomorrow's average will be strictly above each of about 17
  strikes 0.5¢ apart. It opens at 08:00-09:00 ET the day before and closes at midnight ET; Kalshi settles it from AAA's
  number at 10:00 ET. If the ladder is priced around the last published number (the anchor the strikes are built
  around, and the number AAA's page shows), the strikes that lie between today's value and today's value plus the
  recent trend are mispriced. A taker who buys the side the trend favours, when a trend model's probability beats the
  recorded ask by at least 8¢, collects the part of the trend the ladder does not price.
- **Who pays:** bettors who price tomorrow's average from the last published number, and any quoting program that
  centres the ladder on it.
- **The numbers that would show they stopped (written before the data):**
  1. `price_trend_slope`: across decision events, the slope of the ladder's implied move (the strike where the YES
     midpoint crosses 50¢, interpolated, minus the last published value) on the model's trend. About 1 means the
     ladder prices the trend; about 0 means it is anchored. Information.
  2. The placebo arm (a model with the trend set to zero) should earn nothing; if it earns what the rule earns, the
     gain is not the trend's. Information.
  3. `trend_corr`: the correlation of the model's trend with the next day's actual change over all eligible dates. If
     it is near zero, the series has no momentum and the mechanism is absent. Information.
- **Why it is new.** No row of `knowledge/strategies.md` used the momentum of a published price index against a
  market that settles on it. Family R (#46) built the part of a week already published plus last year's weekdays and
  compared it with Kalshi's TSA quotes; family O (#18) compared a weather model with Polymarket's buckets; #58 and #59
  were lags of a quote behind a live traded price. Here the outcome is a level one day ahead and the signal is the
  index's own published path. It revives no strategy. **Family:** R (published numbers against Kalshi's quotes), as a
  second sub-family; all 26 one-letter family names are in use and `lab/tick.py` parses one-letter families only.
- **Sub-family:** Kalshi + the trend of a published daily index. The last two rows of `strategies.md` are #58 (Kalshi
  ladders against a perp) and #59 (Binance stock perps against their stock).
- **Prior:** about 2% that this screen passes. Against it: AAA's page shows yesterday's and last week's averages, and
  GasBuddy publishes a live national average, so attentive traders see the trend; R's TSA screen found Kalshi's quotes
  already carried the published days and more. For it: the series is niche, daily, and its strikes are 0.5¢ apart, so a
  ladder centred on the last value can be wrong by several strikes in a trending week.

## Data
- **Kalshi** (`api.elections.kalshi.com/trade-api/v2`, keyless from a runner; LEARNINGS "Ops"). Historical cutoff
  2026-10-09 (probe, 12-08): markets settled before it are under `/historical/...`.
  - Listing: `/markets?series_ticker=KXAAAGASD&status=settled` and `/historical/markets?series_ticker=KXAAAGASD`
    (pages of 1,000): ticker, event, `floor_strike`, `strike_type`, `open_time`, `close_time`,
    `expected_expiration_time`, `result`, `expiration_value`. The series' fee fields from `/series/KXAAAGASD`.
  - **The published value A(d)** of date d is the `expiration_value` of the event for d (AAA's national average that
    Kalshi settled on; the probe found the field present on all 4,602 markets). If an event's markets disagree, the
    median is used and the disagreement counted. The field is read as the first number in it, in dollars like the
    strikes; a number above 20 is read as cents and divided by 100 (the probe read only its presence, not its form).
  - Quotes: 1-minute candles (yes bid and yes ask at each minute's end): `/markets/candlesticks?market_tickers=…&
    period_interval=1` for live-route markets (at most 10,000 ticker-minutes a request), `/historical/markets/{ticker}/
    candlesticks?period_interval=1` for the others, each from the market's open to its close. A candle exists only for
    a minute in which something changed, so the quote standing at time t is the close of the last candle ending at or
    before t.
  - Trade tape (information, capacity only): `/markets/trades?ticker&min_ts&max_ts` around filled positions.
- **Period:** events whose date D (in the ticker, `KXAAAGASD-26DEC07` is D = 2026-12-07) lies in 2026-03-26 to
  2026-12-07, the series' one continuous daily run (probe, 12-08: 257 dates; earlier events are scattered days in 2023
  and 2024 and are not used). No screen has read these markets: #44 excluded financials and commodities and read only
  hourly quotes of 23 November days; #46 read the weekly TSA series.
- **Point in time.** A decision on event D at time t uses A(d) only for d ≤ D − 1 and only when t is at least
  `after_prev_expiration_min` (30) minutes after the `expected_expiration_time` of the event for D − 1, when Kalshi had
  settled it from AAA's published number (AAA publishes once a day, overnight, before that time). The fill uses the
  quote standing one minute after t. Results and A(D) are read only to settle.

## Rules
1. **Events.** Every settled `KXAAAGASD` event with date D in the period. Its markets with strike type `greater` are
   the strikes: YES pays $1 if A(D) is strictly greater than the strike. Markets without a `yes`/`no` result are
   dropped (counted).
2. **Trend.** μ(D) = (A(D − 1) − A(D − 8)) ÷ 7 (`trend_days`), the mean daily change over the last 7 days. The
   forecast is F(D) = A(D − 1) + μ(D). It needs A on all 8 dates D − 8 … D − 1; otherwise the event is skipped
   (counted).
3. **Errors and probability (no fitted distribution).** For each earlier date d with all inputs, the forecast error is
   e(d) = A(d) − F(d). For event D take the errors of the 42 most recent such dates d ≤ D − 1 (`error_window_days`),
   at least 28 (`error_min_count`; otherwise skipped, counted). For a strike K the model's probability is
   P(K) = (number of those errors e with F(D) + e > K, plus 0.5) ÷ (their number + 1).
4. **Decision times:** each whole UTC hour t with t ≥ the event's `open_time` + 60 minutes, t ≥ the D − 1 event's
   `expected_expiration_time` + 30 minutes, and t ≤ the event's `close_time` − 60 minutes.
5. **Signal at t.** For each strike, with the quote standing at t (bid, ask): the YES edge is P(K) − ask when
   0.05 ≤ ask ≤ 0.95; the NO edge is bid − P(K) when 0.05 ≤ 1 − bid ≤ 0.95 (NO costs 1 − bid). A one-sided quote
   gives only the side it quotes. A crossed or locked quote (0 < ask ≤ bid < 1) gives neither side (counted). The
   signal is the largest edge over the event's strikes and both sides at t, if it is at least 0.08 (`edge_min`, the
   edge threshold of family Q's rules #41-43 and of #58, used unchanged); equal edges go to the strike nearest F(D).
6. **Fill.** At t + 1 minute: YES at the ask standing then, NO at 1 − the bid standing then, only if that price is at
   most the decision price + 1¢ (`fill_slack`) and within 0.05-0.95. Otherwise the signal is missed (counted) and the
   scan goes on at the next decision hour.
7. **Position:** 20 contracts (`contracts`), at most one an event (the first fill), held to settlement:
   20 × ($1 if the side won, else 0) − 20 × price − the fee.
8. **Bank:** $20 = 20 contracts × $1, the cap on the capital at work: a position of event D settles at D's
   `expected_expiration_time`, and event D + 1 cannot decide before 30 minutes after it (rule 4), so at most one
   position is open at a time. No signal is skipped for want of cash.

## Costs
- **Primary:** the fill price is the recorded ask (YES) or 1 − the recorded bid (NO) one minute after the decision
  (rule 6), plus Kalshi's taker fee per order, 0.07 × 20 × q × (1 − q) rounded up to the cent (the series' fee type is
  read from `/series/KXAAAGASD` and reported; the rules assume `quadratic`, multiplier 1, and a different fee type is
  reported in `results.json` as `fee_type`).
- **Stress:** the fill price + 1¢ (`stress_add`), with the fee at that price.
- Candles carry no sizes, so the stake is checked against the trade tape (information): contracts that takers bought
  on the position's side at or under the fill price within 60 seconds after the fill minute, for up to 300 positions.

## Control
- **Luck:** cash. t of the per-date P&L (the event date D) over dates with a position (`c.mean_t`).
- **Placebo (information):** rules 2-8 with μ set to 0 (the forecast is the last published value; its errors are those
  of that forecast). If it earns what the rule earns, the gain is not the trend's.
- **Mechanism numbers (information):** `price_trend_slope`, `trend_corr` (Mechanism), the model's Brier score against
  the ladder's midpoint at the decision of every position, and the fill against the decision price.

## Bar
Gates (`gates.json`), all at primary costs unless named:
- `luck`: t ≥ 2.75 (S = 43);
- `stress`: `stress_pct_month` > 0;
- `money`: `pct_month` ≥ 20 (+20% a month on the $20 bank, $4 a month at 20 contracts; the percent does not depend on
  the stake except through the fee's rounding);
- `one_bet`: `pct_month_without_best` ≥ 10, the result without the best date.
- Void: fewer than 30 units; a listing route that failed; more than 5% of candle requests failed; more than 10% of the
  period's events without A(D) (`value_missing_share`).
- Months = the number of eligible event dates (rule 2-3) ÷ 30.4375.
- "Real, too small": luck passes and money fails with the result above zero.

## Power
- Units are event dates: about 257 in the period, minus 8 for the first trend and about 28 more for the first error
  window, so about 220 eligible dates if every one is listed.
- The luck gate needs a per-date Sharpe of 2.75 ÷ √220 ≈ 0.19 over the dates with a position. A position bought at q
  that wins with probability p has a mean of p − q − fee and an sd of √(p(1 − p)): at q = 0.50, p = 0.62 (a 12¢ edge,
  1.75¢ fee) the Sharpe is about 0.21; at q = 0.80, p = 0.92 it is about 0.41. If the ladder is anchored, the signals
  sit at strikes the trend has nearly decided, so a real effect gives a per-date Sharpe well above 0.19; if the ladder
  prices the trend, the signals are model noise and lose the fee.
- The money gate needs $4 a month on the $20 bank, about $0.13 a day: one position a day of 20 contracts at about
  +0.7¢ a contract after costs. The luck gate is the binding one.
- A pass on fewer than 50 dates registers nothing (charter, "Small samples").
- If it passes on 50 or more dates, the forward stage reads the same public candles and settlements a day after the
  fact; its length comes from this screen's mean and standard deviation of per-date P&L at stress costs,
  ((2.0 + 0.84) × sd ÷ mean)² dates, at most 180.
