# Screen 25 (2026-11-28): Polymarket's daily stock "Up or Down" markets against 24/7 stock perps, outside exchange hours

Director, `next screen: S = 25, bar t >= 2.54`. Written at 2026-11-28 about 20:50 UTC, before any price, midpoint,
trade price or outcome of these markets or of the perps was read. Its sha256 is appended to `protocol-hashes.jsonl` at
the start of every phase of `screen.py`.

## Mechanism (new: no row of `knowledge/strategies.md` names it)
- Polymarket lists a daily market "<Name> (<TICKER>) Up or Down on <date>" for about 30 stocks, ETFs, indices and
  commodities. It resolves "Up" if the official close on that date is higher than the close of the most recent prior
  trading day. It is listed about 32 hours before its end, so it trades through the hours when the exchange is shut.
- Binance's stock perpetuals trade around the clock, so they show overnight and pre-market moves (news, earnings after
  the close, foreign sessions for EWY) as they happen.
- **Bet:** in the hours between the previous close and the next open, Polymarket's prices lag those moves. A buyer at
  the real ask of the side the perp's move favours then collects the gap at the close.
- **Who pays, and why they keep paying:** makers and holders whose quotes stay anchored to the last close while few
  traders watch stock perps at night; makers paid by liquidity rewards quote around the book's own midpoint.
- **Against:** every Polymarket mechanism the lab measured at a real ask was efficient (strategies 16, 19, 28-29, 38);
  a model against crypto price ladders lost to the market (10); CME index futures trade overnight, so the index ETFs
  have a live signal any maker can read.
- **Coverage probes before this protocol** (`probe.py`, `probe2.py`; counts, rules text, listing times and trade
  counts only): 4,964 such markets with end dates 2026-04-01..11-27 on 166 trading days (median 30 a day), every one
  with outcomes [Up, Down] and the previous-close rule (4,963 of 4,964 say so in the text); median volume $1,800 a
  market; fee schedule 0.05 × p(1 − p) for takers (rebate 25% to makers) on every month. In 80 sampled November
  markets, 57 had taker trades between 04:00 and 09:30 ET and 43 between 20:00 and 04:00 ET.

## Universe (fixed before data)
Tickers with a Binance USDⓈ-M perpetual of the same instrument in the 11-22 snapshot
(`screens/2026-11-22-news-shorts/notes/binance_equity_perps_20261122.json`): AAPL, AMZN, COIN, EWY, GOOGL, HOOD, META,
MSFT, MU, NFLX, NVDA, PLTR, QQQ, RKLB, SPY, TSLA, TTWO. SPCX is left out (screen 35 classified Binance's SPCX as
pre-IPO). Indices, commodities, OPEN and ABNB have no same-instrument perp and are left out.

## Data
- **Markets:** the listing of `probe2.py` (`work/list-probe2.json.gz`: condition ids, token ids, outcomes, times; no
  prices). The target day D is the ET date of the market's `endDate`; D's close is `endDate`.
- **Calendar:** NYSE trading days; 2026 holidays in the window 04-03, 05-25, 06-19, 07-03, 09-07, 11-26. C, the
  previous close, is 16:00 ET on the last trading day before D. ET = UTC − 4 until 2026-11-01 06:00 UTC, then UTC − 5.
- **Perp price at time t (M_t):** the close of the Binance 1-minute bar that ends at t (open time t − 60 s), from
  `data.binance.vision` monthly 1m klines (2026-02..2026-10) and daily ones (November). If that bar is missing, the
  latest bar ending within the 10 minutes before t; otherwise none.
- **Midpoint at t:** CLOB `/prices-history` (fidelity 1) of the Up token: the last point at or before t and at most
  10 minutes old; Down's midpoint is 1 − Up's.
- **Taker buys:** Data API v2 `/v2/trades?condition=<id>&taker_only=true`, the whole tape; a row with side BUY on a
  token is a taker buying that outcome at `price`.
- **Outcome:** CLOB `/markets/<condition id>`, `tokens[].winner`, read only in the `sim` phase.
- Every value used at decision time t is time-stamped before t.

## Rules
1. **σ:** the standard deviation of the perp's log returns between consecutive trading-day closes (M at 16:00 ET) over
   the 20 returns ending at C. At least 15 returns are required, else the market is skipped.
2. **Decision times t:** 17:00, 21:00, 01:00, 05:00 and 09:00 ET, from C + 1 h through 09:00 ET on D (five a weeknight;
   more before a Monday or after a holiday). Roughly the lab's tick spacing.
3. **Model:** r = ln(M_t / M_C); h = hours from C to t; T = hours from C to 09:30 ET on D;
   f = 0.75 + 0.25 × (1 − h / T); P_up = Φ(r / (σ √f)); P_down = 1 − P_up. (A quarter of a day's variance is
   assumed to fall while the exchange is shut, spread evenly over those hours; no drift.)
4. **Ask of a side at t:** the price of the latest taker BUY of that side's token in [t − 60 min, t), but at least the
   side's midpoint at t + 0.5¢. With no such taker buy, the side cannot be bought at t.
5. **Entry:** at the first decision time where a side's edge e = P_side − ask ≥ 0.08 (8¢), buy that side: $25, shares
   = 25 / ask, taker fee = shares × 0.05 × ask × (1 − ask). One position per market, held to the result
   ($1 a share if the side wins). Markets with no M_t, no M_C or no midpoint at t are skipped at that t.
6. **Bank:** $1,000; each position's stake comes back at D's close. At most 17 positions are open at once ($425), so
   the bank never binds.

## Costs
- **Primary:** the evidenced ask (rule 4) plus the taker fee. The 25% maker rebate is not counted (we take).
- **Stress:** the ask + 1¢ (and the fee at that price) for every position.

## Control
Cash: the strategy's own P&L against zero. Information only (no gate): the model's and the midpoint's Brier and log
scores at every decision time where both exist and the outcome is known; the rule at θ = 5¢, 12¢ and 20¢; results by
decision hour, ticker, month, and single stocks against ETFs; positions at the midpoint + 1¢ without trade evidence.

## Statistics and bar
- **Unit:** the target date. Each date's P&L is the sum of its positions; t = mean ÷ sd × √n over dates with positions.
- **Pass** needs all four:
  1. **Luck:** t ≥ 2.54.
  2. **Stress:** total P&L at stress costs > 0.
  3. **Money:** total P&L ÷ $1,000 ÷ months ≥ +5% a month; months = (last − first target date with an eligible market
     + 1 day) ÷ 30.44.
  4. **Not one bet:** ≥ +2.5% a month without the best date, and without the best ticker.
- **Void:** fewer than 100 positions or fewer than 40 dates with positions.
- **Power:** with a per-position sd of about 0.9 a dollar, 100 positions see only an edge of about 23% a dollar at t
  2.54, and 300 positions about 13%. A stale market would leave gaps of that size; an efficient one leaves noise.

## After the verdict
- A pass that also meets the three registration conditions becomes an experiment whose forward stage reads a live
  24/7 stock perp keyless from runners (Lighter or Polymarket Perps; Binance `fapi` answers 451) and the live CLOB
  book at each tick. The perp venue differs from the screen's; screen 37 measured cross-venue stock-perp gaps of
  0.12% on average.
- A fail gets a "dev-dead" row; a void an "untested" row.
