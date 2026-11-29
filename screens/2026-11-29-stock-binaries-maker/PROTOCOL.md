# Screen 26 (2026-11-29): maker bids at the midpoint of Polymarket's daily stock binaries, outside exchange hours

Director, `next screen: S = 26, bar t >= 2.55`. Written at 2026-11-29 about 09:20 UTC, before any price, midpoint,
trade or outcome of these markets, or any perp price, was read for this screen. Its sha256 is appended to
`protocol-hashes.jsonl` at the start of every phase of `screen.py`; the role cannot commit, so that log is the proof of
order.

## Why this screen: a revive condition that now holds
- Strategy #41 (screen 25, family Q) is dev-dead on its luck gate alone. Its revive condition (`knowledge/plain.json`
  reasons 41, marked cheap): "only with entries near the midpoint, where the gap stayed in every month (a bid at the
  midpoint filled by trade-through, a new screen), and enough units for a stage". This screen is exactly that.
- Screen 25 found the gap at the quoted midpoint (Brier t 3.54 by date; the midpoint + 1¢ version +32.2% a dollar on
  836 positions, t 5.42), while a taker paying the evidenced ask made −5.7% a dollar from September. Three maker
  screens (#20, #26, #32) lost most of a midpoint premium to adverse selection. The open question is whether resting
  bids keep this gap.
- **Seen data.** Screen 25 used the 17 own-perp tickers on target days 04-01..11-27, so their midpoint gap is known.
  Fills, the full tapes and maker outcomes were never read. SPX, NDX and RUT were never examined; they are reported
  apart.

## Mechanism
- Polymarket lists "<Name> (<TICKER>) Up or Down on <date>", resolved Up if the official close on that date beats the
  previous trading day's close, about 32 h ahead, so it trades while the exchange is shut. Binance's stock perps trade
  24/7 and show the overnight move as it happens.
- **Bet:** while the exchange is shut, the quoted midpoint lags the perp. A bid at the favoured side's midpoint, resting
  for an hour, is filled by takers who buy the other side at the book's ask or sell ours below it.
- **Who pays:** those takers, and the stale makers whose quotes they would otherwise have hit. **Against:** fills come
  when someone wants the other side; if those people read the perp too, fills are adversely selected (#20, #26, #32).

## Universe (fixed before data)
Markets in screen 25's listing (`../2026-11-28-stock-binaries/work/list-probe2.json.gz`; condition ids, tokens, times,
no prices) with outcomes [Up, Down], a target day D (the ET date of `end`) that is a trading day, and one of:
- own perp (Binance USDⓈ-M, 11-22 snapshot): AAPL, AMZN, COIN, EWY, GOOGL, HOOD, META, MSFT, MU, NFLX, NVDA, PLTR, QQQ,
  RKLB, SPY, TSLA, TTWO;
- an index tracked by an ETF perp: SPX by SPYUSDT, NDX by QQQUSDT, RUT by IWMUSDT (onboard 2026-06-08).
Left out: DJIA and NYA (no perp of the same index; Binance's DIAUSDT is a crypto token), OPEN (Binance's OPENUSDT is a
crypto token), ABNB (no perp), SPCX (screen 35 classed Binance's SPCX as pre-IPO), foreign indices, commodities, DXY.

## Data (every value used at decision time t is stamped before t)
- **Perp price M_t:** close of the Binance 1-minute bar ending at t (`data.binance.vision` monthly 1m klines 2026-02..10,
  daily 11-01..11-27); if missing, the latest bar ending within the 10 minutes before t; else none.
- **Midpoint at t:** CLOB `/prices-history` (fidelity 1) of the Up token, the last point at or before t and at most
  10 minutes old. Down's midpoint is 1 − Up's.
- **Full tape:** Data API v2 `/v2/trades?condition=<id>&taker_only=false`, walked newest first until older than the
  first decision time; rows [token, side, price, size, time].
- **Outcome:** CLOB `/markets/<id>` `tokens[].winner`, read only in the `sim` phase.
- **Calendar:** NYSE holidays 02-16, 04-03, 05-25, 06-19, 07-03, 09-07, 11-26; ET = UTC − 4 from 03-08 07:00 UTC to
  11-01 06:00 UTC, else UTC − 5. C = 16:00 ET on the last trading day before D.

## Rules
1. **σ and model (unchanged from screen 25):** σ = sd of the perp's log returns between consecutive 16:00 ET values over
   the 20 returns ending at C (≥ 15 required). r = ln(M_t / M_C); h = hours from C to t; T = hours from C to 09:30 ET
   on D; f = 0.75 + 0.25 × (1 − h / T); P_up = Φ(r / (σ √f)); P_down = 1 − P_up.
2. **Decision times:** every full hour from 17:00 ET on C to 09:00 ET on D, nights, weekends and holidays included.
   A market needs M_t, M_C, σ and the midpoint at t, else it is skipped at t.
3. **Quote:** for side k, b_k = the side's midpoint rounded down to the cent (tick 0.01), 0.01 ≤ b_k ≤ 0.98. If
   P_k − b_k ≥ θ = 0.08, rest a bid on side k at b_k for the market's remaining stake (cap below), from t until the
   next full hour (the 09:00 bid until 09:30 ET). At most one side qualifies at a time.
4. **Fill (trade-through, #32's rule):** a full-tape row strictly after t and no later than the bid's end counts when it
   is a BUY of token k at a price < b_k, or a SELL of the other token at a price > 1 − b_k. Filled shares =
   min(shares bid, the sum of those rows' sizes). Price paid b_k; makers pay no fee; the 25% rebate is not counted.
5. **Stake:** at most $50 of cost per market (both sides together), accumulated over hours; positions held to the
   result ($1 a share if the side wins). **Bank:** $1,000; in time order, a fill is cut so that the cost of fills whose
   market has not yet closed (D's `end`) stays within $1,000.

## Costs
- **Primary:** rule 4 at b_k, no fee.
- **Stress:** a separate replay where only rows at least 1¢ beyond count (BUY of k at ≤ b_k − 0.01; SELL of the other at
  ≥ 1 − b_k + 0.01) and the price paid is b_k + 0.5¢.

## Control
- **Gate control: cash** (the strategy's P&L against zero), as in screens 25 and 32.
- **Unselected baseline (gate 5):** the same machinery on a side fixed per market by a coin flip (first byte of
  sha256(condition id) even → Up), bid at every decision time where the strategy's inputs exist, with no θ condition;
  same cap, fills and bank, replayed separately.

## Statistics and bar
- **Unit:** the target date; a date's P&L is the sum of its markets' fills. t = mean ÷ sd × √n over dates with fills.
- **Pass needs all five:** (1) luck: t ≥ 2.55; (2) stress: total P&L at stress > 0; (3) money: total P&L ÷ $1,000 ÷
  months ≥ +5% a month, months = (last − first target date with an eligible market + 1 day) ÷ 30.44; (4) not one bet:
  ≥ +2.5% a month without the best date, and without the best ticker; (5) the strategy's net a dollar exceeds the
  unselected baseline's.
- **Void:** fewer than 150 filled markets, fewer than 40 dates with fills, or more than 2% of eligible markets with an
  incomplete tape.
- **Screen power (stated before data):** at a per-dollar sd of about 1 and about 2 filled markets a date, an edge of
  +15% a dollar gives t about 2.2-2.7 over 120-150 dates; +25% gives about 4.

## Registration test (applies only to a PASS)
A 42-day forward stage holds about 28 trading dates. Projected units = 28 × (dates with fills ÷ trading days in the
window); projected t = (mean ÷ sd of the date P&L at primary costs) × √(projected units). Registration needs projected
t ≥ 2.84 (80% power for t ≥ 2.0), i.e. a per-date Sharpe of about 0.54 or more. For scale, screen 25's unexecutable
midpoint + 1¢ version had 0.43. A pass below that line is recorded as a real effect a stage cannot confirm.

## Information (no gate)
Fill rate (markets filled ÷ markets quoted); fills a trading day; per-dollar return at the first quote's price of
quoted markets that filled against those never filled (adverse selection); by decision hour, month, kind (stock, ETF,
index), and the 17 seen tickers against SPX, NDX and RUT; the model's and the midpoint's Brier at every hourly decision
on SPX, NDX and RUT (never examined); the strategy at θ 5¢ and 12¢.

## After the verdict
A pass that meets the registration test becomes an experiment that replays its hourly decisions forward from
`data.binance.vision` daily klines (published about a day later), the CLOB midpoint history and the full tape. A fail
gets a "dev-dead" row in `knowledge/strategies.md`; a void an "untested" row.
