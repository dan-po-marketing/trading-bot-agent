# Reference-lag census: Polymarket and Kalshi price/level markets

Census only: facts, counts and sources. No strategy, no backtest; no outcome or resolution field was read, and no quote
was compared with a reference price. Made 2026-12-03 between 22:24 and 23:20 UTC (Thursday 17:24-18:20 ET, after the
US close) from Daniel's Mac (not a US IP). All scripts and raw outputs are in this folder
(`/private/tmp/claude-501/-Users-endless-Documents-Trading-Bot/00993f8f-82b2-4fdf-bd0a-5a33cd2f2fa0/scratchpad/solve/census/`).

## How it was made (re-run recipe)

- **HTTP:** the lab's `lab/common.py` `get`/`post` (3 attempts, exponential backoff 2 s → 30 s on 429/5xx), wrapped in
  `h.py` with a cap of 4 requests a second per host (Hyperliquid 0.9/s) and a gzip file cache (`cache/`); every network
  request is logged with its time in `requests.log`. Python: `agent/.venv/bin/python -I`.
- **Kalshi host.** `https://api.elections.kalshi.com/trade-api/v2/...` answered **HTTP 403 from this Mac** with a
  CloudFront page saying the distribution "is configured to block access from your country" (checked twice between
  22:30 and 23:00 UTC on 2026-12-03). Kalshi's docs list `https://external-api.kalshi.com/trade-api/v2` first, as the "Production Trade API
  server" (docs.kalshi.com OpenAPI `servers`, fetched 2026-12-03); it answered 200 keyless, and **every Kalshi row below
  comes from it**. The block on the other host is a signal that Kalshi may not serve this country; that is not settled
  here. From a GitHub US runner the lab reaches `api.elections` normally (LEARNINGS).
- **Polymarket families** are title regexes in `fam.py` (first match wins).
  - Open-market sweep (`p3_sweep.py`): `GET https://gamma-api.polymarket.com/events/keyset?closed=false&limit=100&after_cursor=…`,
    172 pages, 22:24-22:26 UTC: 17,134 open events / 265,598 markets; **4,658 events / 8,314 markets** fall in the families.
  - Weekly listings (`p12_listings.py`, `p15_crypto.py`): `GET /events/keyset?tag_slug=finance&start_date_min=2026-11-05T22:40:00Z&limit=100`
    (88 pages) and `tag_slug=crypto-prices&exclude_tag_id=102892&exclude_tag_id=102467&exclude_tag_id=102531` (tags
    5M, 15M, 4h excluded; 65 pages); crypto 5M/15M/4h listings for one full UTC day per week (Wednesdays 11-11, 11-18,
    11-25, 12-02) with `tag_slug=<5M|15M|4h>&start_date_min=<day>T00:00:00Z&start_date_max=<day>T23:59:59Z`, multiplied
    by 7 (**estimate**). Weeks run 11-05 22:40 → 11-12 22:40 UTC (W1) … 11-26 22:40 → 12-03 22:40 UTC (W4); a market
    counts in the week of its event's `startDate` (listing time).
  - Tags and title patterns tried: tags `finance`, `crypto-prices`, `up-or-down`, `daily-close`, `finance-updown`,
    `equities`, `stocks`, `commodities`, `forex`, `indicies`, `economy`, `earnings`, `hit-price`, `pyth-finance`,
    `equity-hit`, `weekly`, `daily`, `5M`, `15M`, `1H`, `4h`, `crypto`, `bitcoin`, `ethereum` (the full tag list,
    7,665 tags, is in `tags.json.gz`); title patterns: everything in `fam.py`, plus a keyword scan (`p8_rest.py`:
    `(TICKER)`, `close(s|d) above`, `Up or Down`, `S&P`, `Nasdaq`, `Treasury`, `yield`, `EUR/USD`, `gold`, `oil`,
    `Bitcoin`, `ETF`, `index`, …) over the 11,922 open events outside those tags, which found no further price family.
    Every family is covered by `finance` ∪ `crypto-prices` (`a3_tags.py`).
  - Books (`p14_snapshot.py`): **one** pass of `POST https://clob.polymarket.com/books` with `[{"token_id": <first
    outcome token>}]`, 15 batches of ≤ 500, 7,476 tokens, 22:41:29-22:43:06 UTC (17:41 ET, after the US close). The
    second outcome's book is the exact mirror (gotcha #22): NO ask = 1 − YES bid, same size. "$ at best ask" = price ×
    size at the best ask; "within 3¢" sums levels up to best ask + 3¢; both sides pooled. "Quoted" = two-sided with
    spread ≤ 10¢; "near-money" = midpoint 10-90¢.
- **Kalshi series** (`k1_series.py`, `k2_markets.py`, `k2b_settled_only.py`, `k3_summary.py`):
  `GET /series?category=<Financials|Crypto|Commodities|Economics>&limit=1000` (1,637 / 306 / 204 / 959 series); 624
  candidates (frequency fifteen_min/hourly/daily/weekly/monthly, plus Economics titles with treasury/yield);
  `GET /events?series_ticker=S&status=open&with_nested_markets=true&limit=200` at 22:44-22:54 UTC (17:44-17:54 ET), and
  `…&status=settled&min_close_ts=<now − lookback>` with lookback 1 d (15-min), 2 d (hourly), 7 d (daily), 28 d
  (weekly), 62 d (monthly). **296 series** had an open event or a settlement in the lookback (Financials 153, Economics
  52, Commodities 47, Crypto 44). Quotes come from the market rows (`yes_bid_dollars`, `yes_ask_dollars`,
  `yes_bid_size_fp`, `yes_ask_size_fp`): $ at best ask = YES ask × size, NO ask = (1 − YES bid) × YES-bid size, pooled;
  volumes are in contracts (`volume_fp`, `volume_24h_fp`).
- **References** (`r1_refs.py`, `r3_inspect.py`, `r4_weekend.py`, `r5_cover.py`): one listing request per venue
  (22:45-22:48 UTC) and one 1-hour-candle request per instrument over Sat 2026-11-28 00:00 → Mon 2026-11-30 00:00 UTC.
- **Off-hours staleness** (`d1_poly.py`, `k4_stale.py`, `k4b_weekend.py`): Polymarket `GET https://clob.polymarket.com/prices-history?market=<token>&startTs&endTs&fidelity=1`;
  Kalshi `GET /markets/candlesticks?market_tickers=<≤100>&start_ts&end_ts&period_interval=60`.
- Tables are generated by `gen_tables.py`, `gen_d.py` and `build_census.py` from the saved data.
  `list_<tag>.json.gz` files other than `list_finance.json.gz` are empty placeholders that made `p12_listings.py` skip
  tags already covered by `finance` ∪ `crypto-prices`.

## Headline facts

- **Largest by markets/day × median $ at the best ask (quoted, near-money), both venues:** all five are Kalshi hourly
  crypto ladders that open one hour before they settle: KXBTCD (4,128 markets/day × $1,055), KXSOLD (6,375 × $176),
  KXHYPE (6,340 × $159), KXSOLE (6,375 × $156), KXHYPED (6,340 × $93). Polymarket's biggest is crypto intraday
  Up or Down (≈ 3,300 markets/day now, $61). The "markets a day" factor counts strikes: one Kalshi hourly event holds
  70-290 strikes, so events/day (22 for each) is the count of independent units.
- **Largest with an underlying whose primary market closes** (the screen-25 structure): Polymarket commodity intraday
  Up or Down (242/day × $208), Kalshi 15-minute GBP/USD (88/day × $89, one market measured), Polymarket GPU rental
  (a one-off batch of 470 long-dated markets on 11-23/11-26, $291), Kalshi weekly copper (6.4/day × $260), Polymarket
  stock weekly "hit" ladders (95/day × $17).
- **New families since mid-November on Polymarket:** stock and index intraday Up or Down (15-minute and 1-hour windows
  on Chainlink regular-hours streams): 0 / 0 / 63 / 369 and 0 / 0 / 37 / 174 markets per week. Commodity intraday grew
  904 → 2,260 a week.
- **Books after the US close** (Polymarket 17:41 ET): stock and index intraday books for the next session and the FX
  daily books held only placeholder 1¢/99¢ quotes (271 of 279, 135 of 144, 10 of 11). Kalshi's S&P and Nasdaq-100
  above/below books for the next day had near-money median spreads of 20-37¢ overnight and over the weekend, against
  2-4¢ during the 12-03 session (section D).

## A. Polymarket

The daily stock/ETF/index/commodity "Up or Down" family that `cloud/bookrec` already records is kept as the row
`stock_updown_daily_RECORDED` for comparison only. Two daily Up or Down families are **not** recorded by bookrec: FX
(`(USD/MXN)` contains "/", which the bookrec ticker regex excludes) and "Opens Up or Down" (bookrec drops "Opens");
crypto daily Up or Down has no ticker in parentheses either.

### A1. Size, listing flow, life, volume, fees

Sources: open sweep (2026-12-03 22:24 UTC), listings (11-05 → 12-03), Gamma fields `startDate`, `endDate`,
`volume24hr` (event), `volumeNum` (market), `feeSchedule {rate, exponent, takerOnly, rebateRate}`. Families listed
before 11-05 (yearly and long-dated) have no weekly count. Gamma leaves `volumeNum` out for many closed markets
(field absent, not zero; e.g. commodity intraday 2,444 of 7,408, stock weekly hit 579 of 2,296, all stock/index
intraday), so final volumes cover only markets that report it. The 24-hour volume of the intraday families is near
zero because most of their open events are tomorrow's windows (listed about 24 h ahead).

| Family | Title pattern · tags | Open events / markets (2026-12-03 22:25Z) | Markets listed per week, 4 weeks oldest→newest | Markets/day (4-wk mean) | Median life (h) | 24h volume per open event, median / P90 ($) | Final volume per market closed in last 7 d, median / P90 ($) [n] | Taker fee schedule (rate × p(1−p), maker rebate) |
|---|---|---|---|---|---|---|---|---|
| `crypto_updown_intraday` | `<Coin> Up or Down - <Date>, <h:mm>-<h:mm> ET`; tags up-or-down, crypto-prices, 5M/15M/1H/4h | 3,390 / 3,390 | 39,104 / 38,903 / 23,016 / 23,016 (5m/15m/4h: one Wednesday ×7, estimate) | 4,430.0 | 24 | 2 / 760 | 769 / 34,133 [9214] | rate 0.01, rebate 0.2 |
| `crypto_above_hourly` | `Bitcoin / Ethereum above ___ on <Date>, <h>PM ET?`; crypto-prices, 1H, multi-strikes | 4 / 72 | 6,048 / 6,084 / 6,048 / 6,048 | 865.3 | 2 | 559 / 712 | 10 / 302 [3288] | rate 0.01, rebate 0.2 |
| `cmdty_updown_intraday` | `Gold / Silver / WTI Crude Oil / Natural Gas Up or Down - <Date>, <window> ET`; finance, up-or-down, 15M/1H | 452 / 452 | 904 / 1,642 / 1,958 / 2,260 | 241.6 | 24 | 23 / 700 | 111 / 825 [1566] | rate 0.01, rebate 0.2 |
| `stock_hit_weekly` | `What will <Name> (<TICKER>) hit Week of <Date>?`; finance, hit-price, finance-updown, pyth-finance | 25 / 604 | 695 / 689 / 706 / 574 | 95.1 | 166 | 620 / 4,423 | 170 / 1,172 [592] | rate 0.05, rebate 0.25 |
| `crypto_hit_daily` | `What price will Bitcoin hit on <Date>?`; crypto-prices | 4 / 50 | 350 / 350 / 350 / 350 | 50.0 | 24 | 67,193 / 599,135 | 2,080 / 56,642 [359] | rate 0.01, rebate 0.2 |
| `crypto_above_daily` | `<Coin> above ___ on <Date>?` (BTC, ETH, SOL, XRP); crypto-prices, weekly, multi-strikes | 28 / 308 | 308 / 308 / 308 / 308 | 44.0 | 168 | 7,703 / 175,609 | 2,710 / 119,333 [304] | rate 0.01, rebate 0.2 |
| `crypto_price_range_daily` | `<Coin> price on <Date>?` (BTC, ETH, SOL, XRP); crypto-prices, neg-risk | 28 / 308 | 308 / 308 / 308 / 308 | 44.0 | 168 | 5,302 / 28,432 | 702 / 15,915 [308] | rate 0.01, rebate 0.2 |
| `stock_close_above_daily` | `<Name> (<TICKER>) closes above ___ on <Date>?` (AAPL, AMZN, GOOGL, META, MSFT, NVDA, TSLA, SPY); finance, stocks, daily | 10 / 62 | 274 / 230 / 184 / 230 | 32.8 | 32 | 10 / 4,795 | 148 / 2,384 [225] | rate 0.05, rebate 0.25 |
| `stock_finish_week_above` | `Will <Name> (<TICKER>) finish week of <Date> above___?`; finance, stocks | 12 / 150 | 151 / 150 / 151 / 150 | 21.5 | 166 | 33 / 136 | 20 / 1,073 [150] | rate 0.05, rebate 0.25 |
| `stock_updown_daily_RECORDED` | `<Name> (<TICKER>) Up or Down on <Date>?`; daily-close (already recorded by `cloud/bookrec`) | 38 / 38 | 154 / 150 / 120 / 150 | 20.5 | 32 | 37 / 6,330 | 193 / 5,650 [142] | rate 0.05, rebate 0.25 |
| `stock_close_week_range` | `<Name> (<TICKER>) closes week of <Date> at ___?`; finance, stocks, neg-risk | 12 / 132 | 132 / 132 / 132 / 132 | 18.9 | 166 | 92 / 271 | 20 / 141 [132] | rate 0.05, rebate 0.25 |
| `stock_hit_monthly` | `What will <Name> (<TICKER>) hit in <Month> 2026?`; finance, stocks | 25 / 495 | 0 / 0 / 475 / 20 | 17.7 | 888 | 540 / 2,364 | 140 / 588 [65] | rate 0.05, rebate 0.25 |
| `gpu_rental` | `H100 / H200 / B200 / B300 average rental price in <Month>?`, `GPU rental prices (H100) end of 2026?`; finance (one batch listed 11-23/11-26) | 43 / 558 | 0 / 0 / 470 / 0 | 16.8 | 5,260 | 10,419 / 129,775 | – / – [0] | rate 0, rebate 0 |
| `stock_updown_intraday` | `<Name> (<TICKER>) Up or Down - <Date>, <window> ET`; finance, stocks, 15M/1H (ANT, CRCL, GOOGL, INTC, MSTR, MU, NVDA, SPCX, TSLA) | 279 / 279 | 0 / 0 / 63 / 369 | 15.4 | 18 | – / – | – / – [0] | rate 0.01, rebate 0.2 |
| `crypto_hit_weekly` | `What price will Bitcoin hit <Mon d>-<Mon d>?`; crypto-prices | 4 / 73 | 89 / 81 / 78 / 73 | 11.5 | 168 | 155,642 / 1,099,781 | 6,017 / 158,494 [90] | rate 0.01, rebate 0.2 |
| `index_updown_intraday` | `USA 500 / Tech 100 / Industrial 30 / Japan 225 / Korea 200 Up or Down - <Date>, <window>`; finance, indicies, 15M/1H | 144 / 144 | 0 / 0 / 37 / 174 | 7.5 | 7 | – / – | – / – [0] | rate 0.01, rebate 0.2 |
| `fx_updown_daily` | `US Dollar / <Ccy> (USD/XXX) Up or Down on <Date>?`, EUR/USD, GBP/USD; finance, forex, daily-close (not recorded: bookrec's ticker regex excludes '/') | 23 / 23 | 55 / 55 / 44 / 55 | 7.5 | 33 | 10 / 10 | 10 / 10 [43] | rate 0.05, rebate 0.25 |
| `crypto_updown_daily` | `<Coin> Up or Down on <Date>?`; crypto-prices, up-or-down | 14 / 14 | 43 / 45 / 49 / 49 | 6.6 | 48 | 262 / 7,510 | 1,062 / 48,552 [49] | rate 0.01, rebate 0.2 |
| `stock_close_above_eom` | `Will <Name> (<TICKER>) close above ___ end of <Month>?`; finance, stocks | 12 / 150 | 0 / 0 / 0 / 150 | 5.4 | 814 | 445 / 1,610 | – / – [0] | rate 0.05, rebate 0.25 |
| `crypto_hit_monthly` | `What price will <Coin> hit in <Month>?`; crypto-prices | 9 / 125 | 0 / 0 / 0 / 125 | 4.5 | 744 | 7,195 / 527,978 | 17,497 / 48,686 [9] | rate 0.01, rebate 0.2 |
| `crypto_weekly_derived` | `Best performing coin: week of <Date>?`, `Bitcoin green days week of <Date>?` | 6 / 48 | 16 / 16 / 16 / 16 | 2.3 | 499 | 221 / 221 | 25 / 45 [16] | rate 0.01, rebate 0.2 |
| `fear_greed_daily` | `Fear & Greed Index on <Date>?`; finance, economy, stocks | 8 / 56 | 0 / 0 / 63 / 0 | 2.2 | 893 | 309 / 309 | 4,076 / 32,286 [7] | rate 0.01, rebate 0.25 |
| `earnings_beat` | `Will <Name> (<TICKER>) beat quarterly earnings?`; finance, earnings | 26 / 26 | 0 / 0 / 42 / 0 | 1.5 | 238 | 192 / 478 | 1,356 / 3,249 [17] | rate 0.01, rebate 0.25 |
| `index_opens_updown` | `S&P 500 (SPX) / SPY Opens Up or Down on <Date>?`; finance, up-or-down (not recorded: bookrec drops "Opens") | 3 / 3 | 10 / 10 / 8 / 10 | 1.4 | 32 | 4,835 / 4,835 | 25 / 5,847 [9] | rate 0.05, rebate 0.25 |
| `vol_index` | `What will the Bitcoin (Implied) Volatility Index hit in 2026?` | 3 / 23 | 0 / 0 / 0 / 18 | 0.6 | 734 | 6,003 / 8,868 | 687 / 3,491 [9] | rate 0.01, rebate 0.2 |
| `index_hit_monthly` | `What will S&P 500 (SPX) hit by end of <Month>?`; finance, monthly | 1 / 19 | listed before 11-05 (not counted) | – | – | 5,960 / 5,960 | – / – [0] | rate 0.05, rebate 0.25 (open markets) |
| `crypto_milestone` | `When will <Coin> hit $X?`, `<Coin> all time high by ___?` | 16 / 80 | listed before 11-05 (not counted) | – | – | 789 / 4,179 | – / – [0] | rate 0.01, rebate 0.2 (open markets) |
| `crypto_hit_yearly` | `What price will <Coin> hit in 2026?`; crypto-prices, yearly, hit-price | 22 / 429 | listed before 11-05 (not counted) | – | – | 1,946 / 127,592 | – / – [0] | rate 0.01, rebate 0.2 (open markets) |
| `cmdty_hit_monthly` | `What will Gold (GC) hit__ by end of <Month>?`; finance, commodities | 1 / 12 | listed before 11-05 (not counted) | – | – | 26,243 / 26,243 | – / – [0] | rate 0.05, rebate 0.25 (open markets) |
| `fx_hit_yearly` | `Will EUR/USD / USD/JPY / GBP/USD / USD/KRW / USD/CAD hit __ in 2026?`; finance, forex | 6 / 73 | listed before 11-05 (not counted) | – | – | 193 / 275 | – / – [0] | rate 0.05, rebate 0.25 (open markets) |
| `cmdty_ath` | `Crude Oil all time high by...?`; finance, oil | 1 / 10 | listed before 11-05 (not counted) | – | – | 43,703 / 43,703 | – / – [0] | rate 0.05, rebate 0.25 (open markets) |
| `ust_yield_hilo` | `How high/low will 10-year Treasury yield go before 2027?`; finance, economy | 8 / 102 | listed before 11-05 (not counted) | – | – | 2,304 / 3,145 | – / – [0] | rate 0.01, rebate 0.25 (open markets) |
| `index_close_yearly` | `What will S&P 500 (SPX) close at end of 2026?`; finance | 1 / 6 | listed before 11-05 (not counted) | – | – | 2,386 / 2,386 | – / – [0] | rate 0.05, rebate 0.25 (open markets) |

### A2. Settlement rules

From one market's `description` per family (Gamma, 2026-12-03; `a2.out` holds 1,100 characters of each). Fragments in
quotes are verbatim.

| Family | Settlement source | Rule, key clause (quoted fragments from one market's rules) | Strike fixed before off-hours? |
|---|---|---|---|
| `crypto_updown_intraday` | Chainlink data stream (e.g. ETH/USD) | Up if the price at the end of the window "is greater than or equal to the price at the beginning" | no: strike set at window start |
| `crypto_above_hourly` | Binance BTC/USDT 1h candle | "Close" of the Binance 1-hour candle ending at the stated hour above the strike | 24/7 underlying |
| `cmdty_updown_intraday` | Chainlink data stream (XAU/USD etc.) | same rule as crypto intraday, on the Chainlink commodity stream | no: strike set at window start |
| `stock_hit_weekly` | Pyth 1m candles (regular hours) | any 1-minute "High" or "Low" price "equal to or beyond" the strike; RTH only | yes: strike fixed for the week; overnight moves are off-book |
| `crypto_hit_daily` | Binance BTC/USDT 1m High/Low | any Binance 1-minute High (Low) on the date reaching the strike | 24/7 underlying |
| `crypto_above_daily` | Binance <COIN>/USDT 1m candle | close of the Binance 1-minute candle "closing at 12:00 in the ET timezone (noon)" above the strike | 24/7 underlying; strike fixed ~7 d ahead |
| `crypto_price_range_daily` | Binance <COIN>/USDT 1m candle | same noon-ET Binance close, in brackets | 24/7 underlying; strike fixed ~7 d ahead |
| `stock_close_above_daily` | Pyth 1m candle close | Pyth "Close" of the 1-minute candle of the final regular-hours minute above the strike | yes: listed ~32 h ahead, trades overnight |
| `stock_finish_week_above` | Pyth 1m candle close | Friday's Pyth close above the strike | yes |
| `stock_updown_daily_RECORDED` | official close (WSJ etc.) | official close vs the most recent prior close | yes (the screen-25 mechanism) |
| `stock_close_week_range` | Pyth 1m candle close | Friday's Pyth close, in brackets | yes |
| `stock_hit_monthly` | Pyth 1m candles (regular hours) | same as weekly hit, for the month; Pyth fixed_rate@1000ms feed only | yes |
| `gpu_rental` | Ornn OCPI index (data.ornn.com) | "the arithmetic mean of the finalized daily settled values" of the Ornn index in the month | yes: daily index, 24/7 GPU perps exist |
| `stock_updown_intraday` | Chainlink regular-hours equity stream | "the value published in the mid field" at the exact second; regular session only | no: windows inside the session |
| `crypto_hit_weekly` | Binance 1m High/Low | any 1-minute High (Low) in the week reaching the strike | 24/7 underlying |
| `index_updown_intraday` | Chainlink index stream (e.g. 225.JP/JPY) | mid field of the stream at the two exact seconds; "Only values published while the stream marks the market as open count" | no: windows inside the session |
| `fx_updown_daily` | Pyth FX 1m candle | Pyth close of the 1-minute candle "timestamped 4:59 PM ET" vs the prior reference day | yes: FX trades 24/5 |
| `crypto_updown_daily` | Chainlink BTC/USD TWAP stream | TWAP at 12:00 PM ET vs the TWAP 24 h earlier | 24/7 underlying |
| `stock_close_above_eom` | Pyth 1m candle close | last trading day's Pyth close above the strike | yes |
| `crypto_hit_monthly` | Binance 1m High/Low | any 1-minute High (Low) in the month | 24/7 underlying |
| `crypto_weekly_derived` | Binance 1-week candle CHANGE | finalized Binance 1-week candle change | 24/7 underlying |
| `fear_greed_daily` | CNN Fear & Greed | CNN's closing value for the date, brackets | no keyless reference |
| `earnings_beat` | company release / SeekingAlpha | non-GAAP EPS above the consensus at listing; not a price | n/a (EPS, not a price) |
| `index_opens_updown` | official open (WSJ) | official open vs prior official close | yes |
| `vol_index` | Volmex BVIV 1m | any 1-minute High of BVIV reaching the level | 24/7 underlying |
| `index_hit_monthly` | Yahoo Finance ^GSPC 1m | any regular-hours 1-minute High (Low) reaching the strike | yes |
| `crypto_milestone` | Binance 1m High | any 1-minute High by the date | 24/7 underlying |
| `crypto_hit_yearly` | Binance 1m High/Low | any 1-minute High (Low) to year end | 24/7 underlying |
| `cmdty_hit_monthly` | CME GC active-month settlement | official CME settlement of the active month at or beyond the strike | yes |
| `fx_hit_yearly` | Investing.com hourly candles | any finalized hourly candle High (Low) reaching the strike | yes |
| `cmdty_ath` | CME CL front-month daily high | official daily high above $147.27 | yes |
| `ust_yield_hilo` | US Treasury daily par yield curve | daily "10 Yr" par yield at or beyond the strike on any date | yes (daily published number) |
| `index_close_yearly` | Yahoo ^GSPC close | official close on the last December trading day, brackets | yes |

### A3. One live book snapshot (2026-12-03 22:41:29-22:43:06 UTC, 17:41 ET Thursday)

Sorted by markets/day × median $ at the best ask. "–" means no quoted near-money book at that moment, not zero depth.

| Family | Markets in snapshot | Quoted (two-sided, spread ≤ 10¢) | Placeholder books (spread ≥ 90¢) | Quoted near-money (mid 10–90¢) | Median spread, quoted near-money | Median $ at best ask, quoted near-money | Median $ within 3¢ of best ask, quoted near-money | Markets/day × median $ at best ask |
|---|---|---|---|---|---|---|---|---|
| `crypto_updown_intraday` | 3,311 | 3,238 | 27 | 3,226 | 2.0¢ | 61 | 168 | 271,114 |
| `cmdty_updown_intraday` | 452 | 450 | 2 | 450 | 2.0¢ | 208 | 753 | 50,286 |
| `crypto_above_daily` | 308 | 296 | 0 | 100 | 3.7¢ | 164 | 2,709 | 7,228 |
| `crypto_price_range_daily` | 308 | 277 | 0 | 95 | 5.0¢ | 141 | 398 | 6,193 |
| `gpu_rental` | 544 | 531 | 0 | 365 | 1.0¢ | 291 | 3,132 | 4,885 |
| `crypto_above_hourly` | 72 | 13 | 10 | 5 | 9.0¢ | 5 | 7 | 4,499 |
| `stock_hit_weekly` | 367 | 153 | 34 | 28 | 6.5¢ | 17 | 152 | 1,579 |
| `stock_close_above_daily` | 46 | 24 | 2 | 18 | 5.0¢ | 29 | 136 | 963 |
| `stock_close_week_range` | 132 | 48 | 5 | 33 | 8.0¢ | 42 | 74 | 783 |
| `crypto_hit_monthly` | 109 | 67 | 10 | 31 | 2.0¢ | 175 | 2,883 | 781 |
| `crypto_hit_daily` | 34 | 20 | 0 | 1 | 5.6¢ | 15 | 2,295 | 755 |
| `stock_updown_daily_RECORDED` | 31 | 17 | 11 | 17 | 4.0¢ | 35 | 143 | 717 |
| `stock_hit_monthly` | 388 | 110 | 21 | 40 | 7.0¢ | 21 | 37 | 367 |
| `stock_finish_week_above` | 150 | 38 | 5 | 28 | 5.0¢ | 13 | 88 | 286 |
| `crypto_hit_weekly` | 57 | 56 | 0 | 12 | 1.0¢ | 25 | 693 | 282 |
| `stock_close_above_eom` | 150 | 22 | 4 | 13 | 8.0¢ | 42 | 152 | 222 |
| `earnings_beat` | 18 | 7 | 1 | 6 | 8.0¢ | 42 | 68 | 63 |
| `crypto_updown_daily` | 14 | 11 | 0 | 11 | 5.0¢ | 3 | 15 | 19 |
| `stock_updown_intraday` | 279 | 0 | 271 | 0 | – | – | – | – |
| `index_updown_intraday` | 144 | 0 | 135 | 0 | – | – | – | – |
| `fx_updown_daily` | 11 | 0 | 10 | 0 | – | – | – | – |
| `crypto_weekly_derived` | 48 | 0 | 35 | 0 | – | – | – | – |
| `fear_greed_daily` | 56 | 0 | 0 | 0 | – | – | – | – |
| `index_opens_updown` | 2 | 0 | 1 | 0 | – | – | – | – |
| `vol_index` | 10 | 4 | 1 | 0 | – | – | – | – |
| `index_hit_monthly` | 11 | 11 | 0 | 0 | – | – | – | – |
| `crypto_milestone` | 56 | 56 | 0 | 26 | 3.0¢ | 17 | 272 | – |
| `crypto_hit_yearly` | 222 | 205 | 1 | 18 | 4.4¢ | 15 | 521 | – |
| `cmdty_hit_monthly` | 10 | 10 | 0 | 1 | 5.0¢ | 40 | 766 | – |
| `fx_hit_yearly` | 58 | 45 | 0 | 0 | – | – | – | – |
| `cmdty_ath` | 7 | 5 | 0 | 1 | 9.0¢ | 95 | 1,053 | – |
| `ust_yield_hilo` | 65 | 59 | 0 | 14 | 5.3¢ | 23 | 179 | – |
| `index_close_yearly` | 6 | 5 | 0 | 2 | 9.0¢ | 46 | 70 | – |

Other facts from the same data:
- Crypto intraday listings were doubled on 11-11 and 11-18: 4,032 five-minute events against 3,500 distinct titles
  (e.g. two events titled "Dogecoin Up or Down - November 11, 6:55PM-7:00PM ET", ids 1360068 and 1366032); 11-25 and
  12-02 had 2,304 events for 2,304 titles (8 coins × 288 windows).
- Fee schedules (per-market `feeSchedule`): stock, index, FX and commodity-settlement families rate 0.05 with a 25%
  maker rebate (`finance_prices_fees`); crypto and all intraday Up or Down families rate 0.01 with a 20% rebate
  (`crypto_fees_v2`); earnings, Fear & Greed, Treasury families 0.01 / 25% (`economics_fees`); GPU rental 0
  (`zero_fees`). `~/agent-hub/platforms/polymarket.md` #5 lists crypto at 0.07 (docs, 2026-10-20); the live field now
  says 0.01 with `exponent` 1.
- GPU rental is not a recurring flow: all 470 listed markets in the window came on 11-23 and 11-26 (months to 2028).

## B. Kalshi

Exchange hours: `GET /exchange/schedule` (2026-12-03, ~23:00 UTC) gives standard hours 00:00-24:00 every day except Thursday, open
00:00-03:00 and 05:00-24:00; the docs page "Maintenance and Pauses" says the Thursday 3:00-5:00 AM ET window is a
trading pause (orders can be cancelled, not placed). So Kalshi books stay open when the US cash market is shut; whether
anyone quotes in them is section D. Market life below is `close_time − open_time` of settled markets in the lookback;
"spanning a US overnight" = the market was open across a whole 16:00 → 09:30 ET gap, "a weekend" = across Friday
16:00 → Monday 09:30 ET.

### B1. Series (the 16 largest by markets/day × $ at best ask, then the requested index, commodity, FX, yield and 15-minute series)

Snapshot of quotes 22:44-22:54 UTC (17:44-17:54 ET), quoted = spread ≤ 10¢, near-money = midpoint 10-90¢. Series
with no open event at that moment (gold, silver, platinum hourly and 15-minute; the snapshot fell inside CME's
17:00-18:00 ET daily break, the likely reason, not checked) have counts from settled events only and no quote.

| Series | Title · category · frequency | Example event (ticker pattern) | Open events / markets | Markets/day (settled in lookback) | Markets per week, 4 wk (weekly/monthly series) | Median life (h) · share spanning a US overnight / a weekend | Final volume per market (contracts), median / P90 | Quoted near-money: n · median spread · median $ at best ask | Markets/day × $ | Fee |
|---|---|---|---|---|---|---|---|---|---|---|
| KXBTCD | Bitcoin price Above/below · Crypto · hourly | `KXBTCD-26DEC0318` | 2 / 258 | 4,128.0 (2 d) | – | 1.0 · 0.02 / 0.00 | 0 / 11,193 | 17 · 1.0¢ · 1,055 | 4,355,070 | quadratic x1 |
| KXSOLD | SOL Directional · Crypto · hourly | `KXSOLD-26DEC0318` | 2 / 350 | 6,375.0 (2 d) | – | 1.0 · 0.01 / 0.00 | 0 / 0 | 10 · 4.0¢ · 176 | 1,121,299 | quadratic x1 |
| KXHYPE | Hype · Crypto · hourly | `KXHYPE-26DEC0318` | 2 / 350 | 6,340.0 (2 d) | – | 1.0 · 0.01 / 0.00 | 0 / 0 | 3 · 6.0¢ · 159 | 1,008,060 | quadratic x1 |
| KXSOLE | SOL Range · Crypto · hourly | `KXSOLE-26DEC0318` | 2 / 350 | 6,375.0 (2 d) | – | 1.0 · 0.01 / 0.00 | 0 / 0 | 3 · 5.0¢ · 156 | 996,922 | quadratic x1 |
| KXHYPED | Hype Directional · Crypto · hourly | `KXHYPED-26DEC0318` | 2 / 350 | 6,340.0 (2 d) | – | 1.0 · 0.01 / 0.00 | 0 / 0 | 11 · 5.0¢ · 93 | 589,620 | quadratic x1 |
| KXETHD | Ethereum price Above/below · Crypto · hourly | `KXETHD-26DEC0318` | 2 / 350 | 6,340.0 (2 d) | – | 1.0 · 0.01 / 0.00 | 0 / 0 | 6 · 1.5¢ · 85 | 539,312 | quadratic x1 |
| KXXRPD | XRP Price above/below · Crypto · hourly | `KXXRPD-26DEC0318` | 2 / 125 | 1,615.0 (2 d) | – | 1.0 · 0.02 / 0.00 | 0 / 0 | 6 · 3.5¢ · 324 | 523,034 | quadratic x1 |
| KXETH | Ethereum range · Crypto · hourly | `KXETH-26DEC0318` | 2 / 350 | 6,340.0 (2 d) | – | 1.0 · 0.01 / 0.00 | 0 / 0 | 6 · 2.5¢ · 73 | 461,552 | quadratic x1 |
| KXBTC | Bitcoin range · Crypto · hourly | `KXBTC-26DEC0318` | 2 / 238 | 4,028.0 (2 d) | – | 1.0 · 0.02 / 0.00 | 0 / 35 | 2 · 4.0¢ · 81 | 325,559 | quadratic x1 |
| KXXRP | XRP Range · Crypto · hourly | `KXXRP-26DEC0318` | 2 / 125 | 1,615.0 (2 d) | – | 1.0 · 0.02 / 0.00 | 0 / 0 | 4 · 6.0¢ · 194 | 312,664 | quadratic x1 |
| KXBNB | BNB · Crypto · hourly | `KXBNB-26DEC0318` | 2 / 125 | 1,615.0 (2 d) | – | 1.0 · 0.02 / 0.00 | 0 / 0 | 4 · 5.5¢ · 173 | 279,072 | quadratic x1 |
| KXBNBD | BNB Directional · Crypto · hourly | `KXBNBD-26DEC0318` | 2 / 125 | 1,615.0 (2 d) | – | 1.0 · 0.02 / 0.00 | 0 / 0 | 8 · 5.5¢ · 159 | 256,785 | quadratic x1 |
| KXDOGED | Dogecoin price Above/below · Crypto · hourly | `KXDOGED-26DEC0318` | 2 / 81 | 1,016.0 (2 d) | – | 1.0 · 0.03 / 0.00 | 0 / 0 | 1 · 4.0¢ · 156 | 158,933 | quadratic x1 |
| KXDOGE | Dogecoin range · Crypto · hourly | `KXDOGE-26DEC0318` | 2 / 81 | 1,016.0 (2 d) | – | 1.0 · 0.03 / 0.00 | 0 / 0 | 2 · 5.5¢ · 71 | 72,343 | quadratic x1 |
| KXGBPUSD15M | 15-minute GBPUSD · Financials · fifteen_min | `KXGBPUSD15M-26DEC031800` | 1 / 1 | 88.0 (1 d) | – | 0.2 · 0.00 / 0.00 | 10,962 / 27,762 | 1 · 7.0¢ · 89 | 7,810 | quadratic x1 |
| KXSHIBAD | Shiba price Above/below · Crypto · daily | `KXSHIBAD-26DEC0417` | 1 / 25 | 25.0 (7 d) | – | 25.0 · 1.00 / 0.14 | 0 / 0 | 1 · 4.0¢ · 156 | 3,900 | quadratic x1 |
| KXINX | S&P 500 range · Financials · daily | `KXINX-26DEC04H1600` | 1 / 30 | 17.1 (7 d) | – | 41.5 · 0.50 / 0.00 | 0 / 2,832 | 2 · 9.0¢ · 23 | 400 | quadratic x1 |
| KXINXU | S&P 500 above/below · Financials · hourly | `KXINXU-26DEC04H1000` | 7 / 420 | 475.0 (2 d) | – | 21.0 · 0.88 / 0.00 | 0 / 3,978 | 0 · – · – | – | quadratic x1 |
| KXNASDAQ100 | Nasdaq range · Financials · daily | `KXNASDAQ100-26DEC04H1600` | 1 / 30 | 21.4 (7 d) | – | 17.5 · 0.40 / 0.00 | 0 / 358 | 0 · – · – | – | quadratic x1 |
| KXNASDAQ100U | Nasdaq above/below · Financials · hourly | `KXNASDAQ100U-26DEC04H1000` | 7 / 2800 | 2,800.0 (2 d) | – | 21.0 · 1.00 / 0.00 | 0 / 0 | 0 · – · – | – | quadratic x1 |
| KXINX15M | S&P 500 15-minute · Financials · fifteen_min | `KXINX15M-26DEC031600` | 0 / 0 | 25.0 (1 d) | – | 0.2 · 0.00 / 0.00 | 51,890 / 69,423 | 0 · – · – | – | quadratic x1 |
| KXINXMAXMON | Inx Max Monthly · Financials · monthly | `KXINXMAXMON-26DEC31` | 1 / 26 | 1.0 (62 d) | 0 / 0 / 0 / 36 | 260.8 · 1.00 / 0.97 | 10 / 4,025 | 21 · 2.0¢ · 529 | 529 | quadratic x1 |
| KXINXMINMON | INX Min Monthly · Financials · monthly | `KXINXMINMON-26DEC31` | 1 / 26 | 0.6 (62 d) | 0 / 0 / 0 / 36 | 209.0 · 1.00 / 1.00 | 0 / 1,810 | 0 · – · – | – | quadratic x1 |
| KXNASDAQ100MAXMON | NASDAQ 100 Max Monthly · Financials · monthly | `KXNASDAQ100MAXMON-26DEC31` | 1 / 40 | 1.1 (62 d) | 0 / 0 / 0 / 30 | 261.2 · 1.00 / 0.87 | 143 / 1,030 | 28 · 9.0¢ · 279 | 315 | quadratic x1 |
| KXGOLDD | Gold Daily · Commodities · daily | `KXGOLDD-26DEC0217` | 0 / 0 | 17.1 (7 d) | – | 36.0 · 0.67 / 0.00 | 319 / 7,918 | 0 · – · – | – | quadratic x1 |
| KXGOLDH | Gold Hourly · Commodities · hourly | `KXGOLDH-26DEC0316` | 0 / 0 | 1,452.5 (2 d) | – | 2.0 · 0.00 / 0.00 | 0 / 553 | 0 · – · – | – | quadratic x1 |
| KXGOLD15M | Gold 15-minute · Commodities · fifteen_min | `KXGOLD15M-26DEC031700` | 0 / 0 | 83.0 (1 d) | – | 0.2 · 0.00 / 0.00 | 600,390 / 822,331 | 0 · – · – | – | quadratic x1 |
| KXGOLDW | Gold Weekly price · Commodities · weekly | `KXGOLDW-26DEC0417` | 1 / 40 | 5.7 (28 d) | 40 / 40 / 40 / 40 | 168.0 · 1.00 / 0.25 | 970 / 11,854 | 9 · 4.0¢ · 154 | 878 | quadratic x1 |
| KXGOLDMON | Gold Monthly Price · Commodities · monthly | `KXGOLDMON-26DEC3117` | 1 / 40 | 1.3 (62 d) | 0 / 0 / 0 / 40 | 707.0 · 1.00 / 1.00 | 636 / 7,511 | 17 · 8.0¢ · 172 | 223 | quadratic x1 |
| KXSILVERW | Silver Weekly Price · Commodities · weekly | `KXSILVERW-26DEC0417` | 1 / 40 | 5.7 (28 d) | 40 / 40 / 40 / 40 | 168.0 · 1.00 / 0.25 | 0 / 5,838 | 3 · 4.0¢ · 260 | 1,486 | quadratic x1 |
| KXCOPPERW | Copper Weekly Price · Commodities · weekly | `KXCOPPERW-26DEC0417` | 1 / 50 | 6.4 (28 d) | 50 / 40 / 40 / 50 | 168.0 · 1.00 / 0.22 | 21 / 1,170 | 9 · 4.0¢ · 260 | 1,671 | quadratic x1 |
| KXWTI | WTI oil on day · Commodities · daily | `KXWTI-26DEC0414` | 1 / 30 | 17.1 (7 d) | – | 79.0 · 1.00 / 0.25 | 1,602 / 13,072 | 8 · 3.0¢ · 90 | 1,543 | quadratic x1 |
| KXWTIH | WTI Hourly · Commodities · hourly | `KXWTIH-26DEC0318` | 2 / 145 | 1,489.0 (2 d) | – | 2.0 · 0.00 / 0.00 | 0 / 31 | 0 · – · – | – | quadratic x1 |
| KXWTI15M | WTI 15-minute · Commodities · fifteen_min | `KXWTI15M-26DEC031800` | 1 / 1 | 88.0 (1 d) | – | 0.2 · 0.00 / 0.00 | 119,752 / 172,974 | 0 · – · – | – | quadratic x1 |
| KXWTIW | WTI oil weekly range · Commodities · weekly | `KXWTIW-26DEC0414` | 1 / 27 | 3.9 (28 d) | 27 / 27 / 27 / 27 | 163.0 · 1.00 / 0.00 | 1,278 / 7,392 | 5 · 1.0¢ · 98 | 377 | quadratic x1 |
| KXBRENTW | Brent Oil · Commodities · weekly | `KXBRENTW-26DEC0417` | 1 / 30 | 2.9 (28 d) | 20 / 20 / 20 / 20 | 168.0 · 1.00 / 0.25 | 1,746 / 13,765 | 2 · 1.5¢ · 123 | 352 | quadratic x1 |
| KXNATGASW | Natural Gas Weekly · Commodities · weekly | `KXNATGASW-26DEC0417` | 1 / 40 | 5.7 (28 d) | 40 / 40 / 40 / 40 | 168.0 · 1.00 / 0.25 | 1 / 4,258 | 4 · 3.0¢ · 145 | 830 | quadratic x1 |
| KXEURUSD | EUR/USD daily range · Financials · daily | `KXEURUSD-26DEC0410` | 1 / 15 | 10.7 (7 d) | – | 24.0 · 1.00 / 0.20 | 0 / 125 | 4 · 7.0¢ · 107 | 1,146 | quadratic x1 |
| KXEURUSDAW | EURUSD weekly · Financials · weekly | `KXEURUSDAW-26DEC04` | 1 / 20 | 2.9 (28 d) | 20 / 20 / 20 / 20 | 103.5 · 1.00 / 0.00 | 78 / 578 | 5 · 7.0¢ · 107 | 306 | quadratic x1 |
| KXEURUSD15M | 15-minute EURUSD · Financials · fifteen_min | `KXEURUSD15M-26DEC031800` | 1 / 1 | 88.0 (1 d) | – | 0.2 · 0.00 / 0.00 | 19,782 / 45,263 | 0 · – · – | – | quadratic x1 |
| KXUSDJPY | USD/JPY daily range · Financials · daily | `KXUSDJPY-26DEC0410` | 1 / 15 | 10.7 (7 d) | – | 24.0 · 1.00 / 0.20 | 0 / 421 | 3 · 7.0¢ · 106 | 1,136 | quadratic x1 |
| KX10YRRATEH | US 10Y Treasury yield hourly · Financials · hourly | `KX10YRRATEH-03DEC2617` | 0 / 0 | 507.5 (2 d) | – | 1.0 · 0.00 / 0.00 | 0 / 0 | 0 · – · – | – | quadratic x1 |
| KX10YRRATE15M | 10-year Treasury yield 15-minute · Financials · fifteen_min | `KX10YRRATE15M-26DEC031700` | 0 / 0 | 49.0 (1 d) | – | 0.2 · 0.00 / 0.00 | 7,909 / 20,383 | 0 · – · – | – | quadratic x1 |
| KXUST10A | UST 10 Year Weekly · Financials · daily | `KXUST10A-26DEC04` | 1 / 25 | 3.6 (7 d) | – | 166.5 · 1.00 / 0.60 | 117 / 773 | 0 · – · – | – | quadratic x1 |
| KX10YRDIRHW | 10Y how high weekly · Financials · weekly | `KX10YRDIRHW-26DEC04H` | 1 / 20 | 3.2 (28 d) | 20 / 30 / 20 / 20 | 164.4 · 1.00 / 0.00 | 101 / 557 | 0 · – · – | – | quadratic x1 |
| KX10YRDIRHM | 10Y how high monthly · Financials · monthly | `KX10YRDIRHM-26DEC31H` | 2 / 42 | 1.6 (62 d) | 0 / 0 / 0 / 30 | 711.5 · 0.88 / 0.86 | 431 / 2,995 | 16 · 10.0¢ · 54 | 88 | quadratic x1 |
| KXBTC15M | BTC 15 min · Crypto · fifteen_min | `KXBTC15M-26DEC031800` | 1 / 1 | 88.0 (1 d) | – | 0.2 · 0.00 / 0.00 | 6,073,183 / 7,479,443 | 0 · – · – | – | quadratic x1 |
| KXETH15M | ETH 15 min · Crypto · fifteen_min | `KXETH15M-26DEC031800` | 1 / 1 | 88.0 (1 d) | – | 0.2 · 0.00 / 0.00 | 316,143 / 447,137 | 0 · – · – | – | quadratic x1 |

### B2. Settlement rules and hours (first market of an open or settled event, `rules_primary`)

| Series | Rule (first market's `rules_primary`; open event, else a settled one) | Settlement source (series) | Market open → close (example) |
|---|---|---|---|
| KXBTCD | If the simple average of the sixty seconds of CF Benchmarks' Bitcoin Real-Time Index (BRTI) before 6 PM EST is above 48099.99 at 6 PM EST on Dec 3, 2026, then the market resolves to Yes. | CF Benchmarks | 2026-12-03T22:00:00Z → 2026-12-03T23:00:00Z |
| KXSOLD | If the simple average of the sixty seconds of CF Benchmarks' SOLUSD_RTI before 6 PM EST is above $32.4999 at 6 PM EST on Dec 3, 2026, then the market resolves to Yes. | CF Benchmarks | 2026-12-03T22:00:00Z → 2026-12-03T23:00:00Z |
| KXHYPE | If the simple average of the sixty seconds of CF Benchmarks' HYPEUSD_RTI before 6 PM EST is below $28.75 at 6 PM EST on Dec 3, 2026, then the market resolves to Yes. | CF Benchmarks | 2026-12-03T22:00:00Z → 2026-12-03T23:00:00Z |
| KXSOLE | If the simple average of the sixty seconds of CF Benchmarks' SOLUSD_RTI before 6 PM EST is below $32.75 at 6 PM EST on Dec 3, 2026, then the market resolves to Yes. | CF Benchmarks | 2026-12-03T22:00:00Z → 2026-12-03T23:00:00Z |
| KXHYPED | If the simple average of the sixty seconds of CF Benchmarks' HYPEUSD_RTI before 6 PM EST is above $28.4999 at 6 PM EST on Dec 3, 2026, then the market resolves to Yes. | CF Benchmarks | 2026-12-03T22:00:00Z → 2026-12-03T23:00:00Z |
| KXETHD | If the simple average of the sixty seconds of CF Benchmarks' Ethereum Real-Time Index (ERTI) before 6 PM EST is above 899.99 at 6 PM EST on Dec 3, 2026, then the market resolves to Yes. | CF Benchmarks | 2026-12-03T22:00:00Z → 2026-12-03T23:00:00Z |
| KXXRPD | If the simple average of the sixty seconds of CF Benchmarks' Ripple-Dollar Real Time Index (XRPUSD_RTI) before 6 PM EST is above 0.1599 at 6 PM EST on Dec 3, 2026, then the market resolves to Yes. | CF Benchmarks | 2026-12-03T22:00:00Z → 2026-12-03T23:00:00Z |
| KXETH | If the simple average of the sixty seconds of CF Benchmarks' Ethereum Real-Time Index (ERTI) before 6 PM EST is below 905 at 6 PM EST on Dec 3, 2026, then the market resolves to Yes. | CF Benchmarks | 2026-12-03T22:00:00Z → 2026-12-03T23:00:00Z |
| KXBTC | If the simple average of the sixty seconds of CF Benchmarks' Bitcoin Real-Time Index (BRTI) before 6 PM EST is below 50200 at 6 PM EST on Dec 3, 2026, then the market resolves to Yes. | CF Benchmarks | 2026-12-03T22:00:00Z → 2026-12-03T23:00:00Z |
| KXXRP | If the simple average of the sixty seconds of CF Benchmarks' Ripple-Dollar Real Time Index (XRPUSD_RTI) before 6 PM EST is below 0.18000 at 6 PM EST on Dec 3, 2026, then the market resolves to Yes. | CF Benchmarks | 2026-12-03T22:00:00Z → 2026-12-03T23:00:00Z |
| KXBNB | If the simple average of the sixty seconds of CF Benchmarks' BNBUSD_RTI before 6 PM EST is below $380 at 6 PM EST on Dec 3, 2026, then the market resolves to Yes. | CF Benchmarks | 2026-12-03T22:00:00Z → 2026-12-03T23:00:00Z |
| KXBNBD | If the simple average of the sixty seconds of CF Benchmarks' BNBUSD_RTI before 6 PM EST is above $374.99 at 6 PM EST on Dec 3, 2026, then the market resolves to Yes. | CF Benchmarks | 2026-12-03T22:00:00Z → 2026-12-03T23:00:00Z |
| KXDOGED | If there is a 60 second average of CF Benchmarks' Dogecoin Real-Time Index (DOGEUSD_RTI) before 6 PM EST is above 0.0049999 at 6 PM EST on Dec 3, 2026, then the market resolves to Yes. | CF Benchmarks | 2026-12-03T22:00:00Z → 2026-12-03T23:00:00Z |
| KXDOGE | If there is a 60 second average of CF Benchmarks' Dogecoin Real-Time Index (DOGEUSD_RTI) before 6 PM EST is below 0.0100000 at 6 PM EST on Dec 3, 2026, then the market resolves to Yes. | CF Benchmarks | 2026-12-03T22:00:00Z → 2026-12-03T23:00:00Z |
| KXGBPUSD15M | If the value of the GBP/USD exchange rate is at least the value of the GBP/USD exchange rate as published by Pyth Network at 5:45 PM EST on December 3, 2026 At 6:00 PM EST on Dec 3, 2026, then the market resolves to Yes. | Pyth - GBPUSD | 2026-12-03T22:45:00Z → 2026-12-03T23:00:00Z |
| KXSHIBAD | If the simple average of the 60 seconds of CF Benchmarks' Shiba Inu-Dollar Spot Rate (SHIBUSD_RTI) before 5 PM EST is above 0.000000499 at 5 PM EST on Dec 4, 2026, then the market resolves to Yes. | CF Benchmarks | 2026-12-03T21:00:00Z → 2026-12-04T22:00:00Z |
| KXINX | If the end-of-day S&P 500 index value on December 04, 2026 is below 6825, then the market resolves to Yes. | S&P Dow Jones Indices - S&P 500 | 2026-11-28T03:30:00Z → 2026-12-04T21:00:00Z |
| KXINXU | If the S&P 500 index value on Dec 4, 2026 at 10am EST is above 7249.9999, then the market resolves to Yes. | S&P Dow Jones Indices - S&P 500 | 2026-12-03T21:00:00Z → 2026-12-04T15:00:00Z |
| KXNASDAQ100 | If the end-of-day Nasdaq 100 index value on December 04, 2026 is below 24600, then the market resolves to Yes. | For example, Google Finance | 2026-11-28T03:30:00Z → 2026-12-04T21:00:00Z |
| KXNASDAQ100U | If the Nasdaq 100 index value on Dec 4, 2026 at 10am EST is above 25299.99, then the market resolves to Yes. | For example, Google Finance | 2026-12-03T21:00:00Z → 2026-12-04T15:00:00Z |
| KXINX15M | If the value of the S&P 500 index, as calculated by S&P Dow Jones Indices, on Dec 3, 2026 at 4:00 PM EST is at least the close price of the 1-minute candlestick for the S&P 500 at 3:45 PM EST on December 3, 2026, then the market r | S&P Dow Jones Indices - S&P 500 | 2026-12-03T20:45:00Z → 2026-12-03T21:00:00Z |
| KXINXMAXMON | If the S&P 500 value is above 7400.00 at any point after issuance and before 4:00 PM ET on December 31, 2026, then the market resolves to Yes. | S&P Dow Jones Indices - S&P 500 | 2026-12-01T18:26:00Z → 2026-12-02T15:00:00Z |
| KXINXMINMON | If the S&P 500 value is below 7300.00 at any point after issuance and before 4:00 PM ET on December 31, 2026, then the market resolves to Yes. | S&P Dow Jones Indices - S&P 500 | 2026-12-01T18:26:00Z → 2026-12-31T21:00:00Z |
| KXNASDAQ100MAXMON | If the Nasdaq 100 value is above 27300.00 at any point after issuance and before 4:00 PM ET on December 31, 2026, then the market resolves to Yes. | For example, Google Finance | 2026-12-01T18:26:00Z → 2026-12-02T15:00:00Z |
| KXGOLDD | If the close price of the 1-minute candlestick for gold on December 02, 2026 at 5:00 PM EST is above 3451 USD/t.oz, then the market resolves to Yes. | Pyth - Gold | 2026-12-01T10:01:00Z → 2026-12-02T22:00:00Z |
| KXGOLDH | If the close price of the 1-minute candlestick for gold on December 03, 2026 at 4:00 PM EST is above 3579.99 USD/ounce, then the market resolves to Yes. | Pyth - Gold | 2026-12-03T19:00:00Z → 2026-12-03T21:00:00Z |
| KXGOLD15M | If the close price of the 1-minute candlestick for Gold on Dec 3, 2026 at 5:00 PM EST is at least the close price of the 1-minute Pyth GOLD candlestick at 4:45 PM EST on December 3, 2026 USD/t.oz, then the market resolves to Yes. | Pyth - Gold | 2026-12-03T21:45:00Z → 2026-12-03T22:00:00Z |
| KXGOLDW | If the close price of the 1-minute candlestick for gold on December 04, 2026 at 5:00 PM EST is above 3164.99 USD/t.oz, then the market resolves to Yes. | Pyth - Gold | 2026-11-27T22:00:00Z → 2026-12-04T22:00:00Z |
| KXGOLDMON | If the close price of the 1-minute candlestick for gold on December 31, 2026 at 5:00 PM EST is above 2846.99 USD/t.oz, then the market resolves to Yes. | Pyth - Gold | 2026-12-01T11:01:00Z → 2026-12-31T22:00:00Z |
| KXSILVERW | If the close price of the 1-minute candlestick for silver on December 04, 2026 at 5:00 PM EST is above 20.99 USD/t.oz, then the market resolves to Yes. | Pyth - Silver | 2026-11-27T22:00:00Z → 2026-12-04T22:00:00Z |
| KXCOPPERW | If the close price of the 1-minute candlestick for copper on December 04, 2026 at 5:00 PM EST is above 4.39 USD/Lbs, then the market resolves to Yes. | Pyth - Copper | 2026-11-27T22:00:00Z → 2026-12-04T22:00:00Z |
| KXWTI | If the daily settlement price for WTI crude oil(January 2027 contract) on December 04, 2026 is above 79.49 USD/Bbl, then the market resolves to Yes. | ICE | 2026-12-03T00:30:00Z → 2026-12-04T19:30:00Z |
| KXWTIH | If the close price of the 1-minute candlestick for WTI Oil on December 03, 2026 at 6:00 PM EST is above 82.29 USD/barrel, then the market resolves to Yes. | Pyth - WTI | 2026-12-03T21:05:00Z → 2026-12-03T23:00:00Z |
| KXWTI15M | If the close price of the 1-minute candlestick for WTI Oil on Dec 3, 2026 at 6:00 PM EST is at least the close price of the 1-minute Pyth PYTHOIL candlestick at 5:45 PM EST on December 3, 2026 USD/Bbl, then the market resolves to  | Pyth - WTI | 2026-12-03T22:45:00Z → 2026-12-03T23:00:00Z |
| KXWTIW | If the daily settlement price for WTI crude oil(January 2027 contract) on December 04, 2026 is below 71.00 USD/Bbl, then the market resolves to Yes. | ICE | 2026-11-28T00:31:00Z → 2026-12-04T19:30:00Z |
| KXBRENTW | If the close price of the 1-minute candlestick for brent crude oil on December 04, 2026 at 5:00 PM EST is above 51.99 USD/Bbl, then the market resolves to Yes. | Pyth - Brent | 2026-11-29T06:30:00Z → 2026-12-04T22:00:00Z |
| KXNATGASW | If the close price of the 1-minute candlestick for natural gas on December 04, 2026 at 5:00 PM EST is above 1.999 USD/MMBtu, then the market resolves to Yes. | Pyth - NATGAS | 2026-11-27T22:00:00Z → 2026-12-04T22:00:00Z |
| KXEURUSD | If the open price of the Euro/Dollar for December 04, 2026 is below 1.07000 at 10 AM EST, then the market resolves to Yes. | ICE  | 2026-12-03T15:00:00Z → 2026-12-04T15:00:00Z |
| KXEURUSDAW | If the value of the EURUSD opening candlestick is Above 1.069 at 5pm ET on Dec 4, 2026, then the market resolves to Yes. | Pyth - EURUSD | 2026-11-30T14:30:00Z → 2026-12-04T22:00:00Z |
| KXEURUSD15M | If the value of the EUR/USD exchange rate is at least the value of the EUR/USD exchange rate as published by Pyth Network at 5:45 PM EST on December 3, 2026 At 6:00 PM EST on Dec 3, 2026, then the market resolves to Yes. | Pyth | 2026-12-03T22:45:00Z → 2026-12-03T23:00:00Z |
| KXUSDJPY | If the open price of the Dollar/Yen for December 04, 2026 is below 158.750 at 10 AM EST, then the market resolves to Yes. | ICE  | 2026-12-03T15:00:00Z → 2026-12-04T15:00:00Z |
| KX10YRRATEH | If the Pyth security yield for the 10-Year U.S. Treasury Note is above 4.79% at Dec 3, 2026 at 5:00pm ET, the market resolves to Yes. | Pyth - 10Y UST | 2026-12-03T21:00:00Z → 2026-12-03T21:59:00Z |
| KX10YRRATE15M | If the close yield (%) of the 1-minute Pyth candlestick for 10-year U.S. Treasury ending at 5:00 PM EST on Dec 3, 2026 is at least the opening target yield, then the market resolves to Yes. | Pyth - 10Y UST | 2026-12-03T21:45:00Z → 2026-12-03T22:00:00Z |
| KXUST10A | If the par yield for the 10Y U.S. Treasury is above 4.70% on Dec 4, 2026, then the market resolves to Yes. | U.S. Department of the Treasury | 2026-11-27T20:30:00Z → 2026-12-04T20:30:00Z |
| KX10YRDIRHW | If the daily published par yield for the 10Y U.S. Treasury is above 4.95% on any business day between Nov 27, 2026 and Dec 4, 2026, then the market resolves to Yes. | U.S. Department of the Treasury | 2026-11-28T00:05:00Z → 2026-12-04T20:30:00Z |
| KX10YRDIRHM | If the daily published par yield for the 10-year U.S. Treasury is above 4.94% on any business day between Dec 1, 2026 and Dec 31, 2026, then the market resolves to Yes. | U.S. Department of the Treasury | 2026-12-01T05:00:00Z → 2026-12-01T21:59:24Z |
| KXBTC15M | If the simple average of the sixty seconds of CF Benchmarks' BRTI before 6:00 PM EST on Dec 3, 2026 is at least the simple average of the sixty seconds of CF Benchmarks' BRTI before 5:45 PM EST on December 3, 2026, then the market | CF Benchmarks | 2026-12-03T22:45:00Z → 2026-12-03T23:00:00Z |
| KXETH15M | If the simple average of the sixty seconds of CF Benchmarks' ETHUSDRTI before 6:00 PM EST on Dec 3, 2026 is at least the simple average of the sixty seconds of CF Benchmarks' ETHUSDRTI before 5:45 PM EST on December 3, 2026, then  | CF Benchmarks | 2026-12-03T22:45:00Z → 2026-12-03T23:00:00Z |

How the main index series are listed (market rows, `open_time` / `close_time`):
- `KXINXU` (S&P 500 above/below, 60-90 strikes) and `KXNASDAQ100U` (Nasdaq-100 above/below, 400 strikes): one event
  per hour from 10:00 to 16:00 ET, all opened at 16:00 ET the trading day before (21:00 UTC); Monday 11-30's events
  opened Friday 11-27 18:00 UTC (NDX) and Saturday 11-28 01:10 UTC (S&P), so they traded through the weekend.
- `KXINX` / `KXNASDAQ100` (daily ranges, 30 brackets): the 12-04 event opened 11-28 03:30 UTC (about a week ahead),
  closes 16:00 ET on the day.
- `KXWTI`: WTI settlement price on the day, opened 1-3 days ahead (median life 79 h); `KXGOLDW`, `KXCOPPERW`: weekly, open a week, settle on
  a Pyth 1-minute candle close at 17:00 ET Friday.
- No single-stock price series was found among Kalshi's 15-minute to monthly series (company series are KPIs, EPS,
  CEO changes). Kalshi's docs mention "single-stock perps" (margin docs, corporate actions); not examined.

### B3. Do hourly candles carry yes_bid / yes_ask for past days? (`k5_history.py`)

`GET /historical/cutoff` (2026-12-03, ~23:05 UTC): `market_settled_ts` 2026-10-04, `trades_created_ts` 2026-10-04,
`orders_updated_ts` 2026-11-19. Markets settled before the cutoff are served by `/historical/markets/{ticker}/candlesticks`,
later ones by `/series/{S}/markets/{T}/candlesticks`; both return `yes_bid` and `yes_ask` OHLC (`*_dollars` strings on
the live route, plain strings on the historical one). Candles exist only for hours in which something changed.

| Series | Events listed (all time) · first event date | Live route: hourly candles for a settled market (yes_bid/yes_ask present / candles) | Historical route: market, close, candles with yes_bid/yes_ask |
|---|---|---|---|
| KXINXU | 3,590 · 2022-08-09 | `KXINXU-26DEC02H1000-T7349.9999`: 18/18 | `KXINXU-25DEC31H1000-T7644.9999` (2025-12-31, historical): 1/1 |
| KXNASDAQ100U | 3,590 · 2022-08-09 | `KXNASDAQ100U-26DEC02H1000-T26999.99`: 18/18 | `KXNASDAQ100U-25DEC31H1000-T26989.99` (2025-12-31, historical): 1/1 |
| KXINX | 1,173 · 2022-04-28 | `KXINX-26NOV27H1300-B7187`: 45/45 | `KXINX-25DEC31H1600-B6912` (2025-12-31, historical): 10/10 |
| KXNASDAQ100 | 1,188 · 2022-04-26 | `KXNASDAQ100-26NOV27H1300-B26550`: 48/48 | `KXNASDAQ100-25DEC31H1600-B25550` (2025-12-31, historical): 10/10 |
| KXWTI | 895 · 2022-09-09 | `KXWTI-26NOV2714-T81.99`: 46/46 | `KXWTI-25NOV26-B59.5` (2025-11-26, historical): 0/0 |
| KXGOLDW | 39 · 2026-03-13 | `KXGOLDW-26NOV0617-T4007.99`: 49/49 | `KXGOLDW-26MAR1317-T5119.99` (2026-03-13, historical): 43/43 |
| KXEURUSD | 1,279 · 2022-08-11 | `KXEURUSD-26NOV2710-B1.097`: 24/24 | `KXEURUSD-25DEC3110-B1.179` (2025-12-31, historical): 0/0 |
| KXCOPPERW | 33 · 2026-04-24 | `KXCOPPERW-26NOV0617-T6.84`: 29/29 | `KXCOPPERW-26APR2417-T5.96` (2026-04-24, historical): 47/47 |
| KXBTCD | 14,008 · 2024-03-18 | `KXBTCD-26DEC0118-T58999.99`: 1/1 | `KXBTCD-25DEC3100-T86999.99` (2025-12-31, historical): 1/1 |
| KXBTC15M | 30,000 (listing capped at 30,000) · 2026-01-22 | `KXBTC15M-26DEC021800-00`: 1/1 | `KXBTC15M-26JAN222345-45` (2026-01-23, historical): 0/0 |

So a history screen at executable prices (bid/ask, hourly or 1-minute) is possible on Kalshi from the public API; for
the index series the event list goes back to 2022, and bid/ask candles were verified on a 2025-12-31 market. KXWTI and
KXEURUSD's sampled old markets had no candles in their last 48 hours (deep brackets), so bid/ask on those two
historical routes is not verified.

## C. References that trade while the primary market is shut

Verified = a request this session; "listed" = present in the venue's instrument list (one request), trading hours not
checked. Weekend check: hours with volume > 0 out of 48 (Sat 11-28 00:00 → Mon 11-30 00:00 UTC), 1-hour candles.

| Underlying (families) | Binance USD-M (`fapi/v1/exchangeInfo`, from this non-US Mac) | Hyperliquid HIP-3 (`POST /info meta, dex=…`) | Polymarket Perps (`/v1/info/instruments`) | Bybit (`/v5/market/instruments-info`) | OKX (`/api/v5/public/instruments`) | Lighter (`/api/v1/orderBooks`) | Other |
|---|---|---|---|---|---|---|---|
| US single stocks and ETFs (PM stock families, daily Up or Down, stock intraday) | 209 EQUITY `TRADIFI_PERPETUAL`; SPYUSDT, QQQUSDT, NVDAUSDT **48/48 verified**; covers 21 of 24 stock-hit underlyings (none: ABNB, DXY, OPEN) | `xyz:` 152 assets (+ `cash:`, `km:`, `io:`); `xyz:NVDA` **48/48** | 39 equity; NVDA **47/48** | 254 `stock` + 66 `ETF`; NVDAUSDT, SPYUSDT **48/48** | AAPL, NVDA, TSLA, META, GOOGL, COIN, MSTR, CRCL, HOOD, SPY, QQQ swaps; SPY **48/48** | AAPL, NVDA, TSLA, SPY, QQQ, … listed; candles answered 403 | Pyth Hermes feed list reachable (`hermes.pyth.network/v2/price_feeds?query=AAPL`): regular-hours schedule for AAPL |
| US indices (S&P 500, Nasdaq-100, Dow, Russell; PM index families, KXINX*, KXNASDAQ100*) | no index perp; SPY/QQQ/IWM ETF perps (SPY, QQQ 48/48) | `xyz:SP500`, `xyz:XYZ100` **48/48**; `km:US500`, `km:USTECH`, `km:SMALL2000` listed | SP500 **44/48**, NAS100 **48/48** | – | US500 **44/48**, US100 listed | US500, US100, DIA, IWM listed | CME ES futures via Yahoo `v8/finance/chart/ES=F` reachable (last bar 21:59 UTC = CME daily break; delay not checked); closed weekends |
| Japan 225, Korea 200 (PM index intraday) | EWJUSDT, KODEX200USDT, EWYUSDT listed | `xyz:JP225`, `xyz:KR200`, `km:JPN225` listed | EWY | – | – | EWY, KRCOMP listed | – |
| Gold, silver, WTI, Brent, natural gas, copper, platinum, palladium (PM commodity families; Kalshi KXGOLD*, KXWTI*, …) | XAU, XAG, XPT, XPD, CL, BZ, NATGAS, COPPER (8 COMMODITY perps); XAUUSDT, CLUSDT **48/48** | `xyz:GOLD` **48/48**; SILVER, CL, BRENTOIL, NATGAS, COPPER, PLATINUM, PALLADIUM listed | GOLD **48/48**, SILVER, WTIOIL, BRENTOIL | XAUUSDT **48/48**; XAG, CL, BZ | XAU **48/48**, XAG, CL | XAU, XAG, WTI, BRENTOIL, NATGAS, XCU, XPT, XPD listed | – |
| FX majors (PM FX daily/yearly; Kalshi EUR/USD, USD/JPY, GBP/USD, … 15-min/hourly/daily/weekly) | USDBRLUSDT only | `xyz:EUR` **48/48**; `xyz:JPY`, `xyz:GBP`, `xyz:KRW`, `xyz:DXY` listed | – | EURUSD, GBPUSD, USDJPY, USDBRL listed | – | EURUSD, GBPUSD, USDJPY, USDKRW, USDCHF, USDCAD, AUDUSD, NZDUSD listed | none found for MXN, NOK, SEK, TRY, ZAR (PM) or HUF, PLN, CZK, PHP, IDR, TWD, CNH (Kalshi). Spot FX itself closes Fri 17:00 → Sun 17:00 ET |
| US Treasury yields (PM 10-year hit; Kalshi KX*YRRATE*, KXUST*, KX*YRDIR*) | – | `para:10Y`, `para:2Y`, `para:30Y`, `km:USBOND` listed | – | – | – | US10Y listed | – (5-year: none) |
| GPU rental index (PM `gpu_rental`, Ornn OCPI) | – | `xyz:H100`, `para:H100`, `io:H100` listed | H100 **48/48**, B200, B300 | – | – | H100 listed | whether these perps track Ornn's index: not checked |
| Crypto (all crypto families on both venues) | 701 coin perps | `hyna:` and core coins | 41 crypto | yes | yes | yes | the settlement sources trade 24/7 themselves (Binance spot for PM ladders and hits, Chainlink streams for PM intraday, CF Benchmarks RTI for Kalshi) |
| CNN Fear & Greed, EPS beats, Volmex BVIV | – | `mkts:BVIV` listed | – | – | – | – | none for Fear & Greed or EPS |

`data.binance.vision` daily 1-minute archives answered HTTP 200 to `HEAD` for SPYUSDT, NVDAUSDT, XAUUSDT, QQQUSDT
(file `…/daily/klines/<SYM>/1m/<SYM>-1m-2026-12-02.zip`, 50-61 KB); no archive was downloaded. Per-family underlying
coverage counts are in `refs_cover.json`; weekend counts in `refs_weekend.json`; the request log in `refs_requests.json`.

## D. Off-hours quote changes, no outcomes

Windows: **US overnight** Wed 2026-12-02 16:00 ET → Thu 12-03 09:00/09:30 ET (it contains Kalshi's Thursday
03:00-05:00 ET trading pause), and **weekend** (Polymarket: Fri 11-27 13:00 ET, the Black Friday early close, → Mon
11-30 09:30 ET; Kalshi: Fri 21:00 ET → Mon 09:00 ET, the first hour all three series' Monday markets were open). Hours
are hour-of-day in ET (UTC − 5); over the weekend each hour-of-day row pools up to three days.

### D1. Polymarket (`/prices-history`, midpoint points, fidelity 1)

Families: the three largest (by markets/day × $ at best ask) whose strike is fixed before the off-hours and whose
markets live through them. Skipped: intraday Up or Down families (the strike is set at the window start, so a quote
before the window carries no stale-strike information), `crypto_price_range_daily` (the twin of `crypto_above_daily`)
and `crypto_above_hourly` (each market lives about 2 hours). Per market-hour: "unchanged close-to-close" = the last point in the
hour equals the last point before it; "no change at all" = no point in or entering the hour differs. Near-money = the
midpoint at the first counted hour was 10-90¢ (a quote, not an outcome). Markets are counted only in hours they were
listed.

Summary over all near-money market-hours (unchanged close-to-close / no change at all):

| Family | Overnight 12-02 → 12-03 | Weekend 11-27 → 11-30 |
|---|---|---|
| `gpu_rental` (Ornn index, daily) | 84% / 79% (6,786 market-hours) | 88% / 87% (26,634) |
| `stock_hit_weekly` (Pyth, regular hours) | 45% / 36% (3,528) | 45% / 33% (20,651) |
| `crypto_above_daily` (Binance noon close; 24/7 underlying) | 8% / 1% (1,242) | 19% / 6% (8,884) |

Caveat: these are midpoint points, sampled about once a minute while a book exists, not quotes; for books wider than
10¢ the point may be the last trade instead of the midpoint (LEARNINGS, not confirmed), so a wide stale book and a
quiet tight book can look alike here.


**overnight_dec2** (UTC 2026-12-02T21:00:00Z → 2026-12-03T14:30:00Z; markets with history / near-money at first counted hour: `gpu_rental` 544/377, `stock_hit_weekly` 359/196, `crypto_above_daily` 308/69)

| ET hour (start) | `gpu_rental`: unchanged close-to-close · no change at all · near-money market-hours | `stock_hit_weekly`: unchanged close-to-close · no change at all · near-money market-hours | `crypto_above_daily`: unchanged close-to-close · no change at all · near-money market-hours |
|---|---|---|---|
| 16:00 | 82% · 77% · 377 | 33% · 28% · 196 | 0% · 0% · 69 |
| 17:00 | 83% · 78% · 377 | 47% · 36% · 196 | 26% · 0% · 69 |
| 18:00 | 78% · 73% · 377 | 40% · 35% · 196 | 1% · 1% · 69 |
| 19:00 | 85% · 80% · 377 | 39% · 32% · 196 | 4% · 1% · 69 |
| 20:00 | 83% · 80% · 377 | 38% · 32% · 196 | 0% · 0% · 69 |
| 21:00 | 90% · 85% · 377 | 45% · 33% · 196 | 0% · 0% · 69 |
| 22:00 | 88% · 82% · 377 | 44% · 39% · 196 | 35% · 1% · 69 |
| 23:00 | 88% · 80% · 377 | 46% · 38% · 196 | 0% · 0% · 69 |
| 00:00 | 83% · 80% · 377 | 46% · 37% · 196 | 0% · 0% · 69 |
| 01:00 | 85% · 79% · 377 | 52% · 39% · 196 | 12% · 0% · 69 |
| 02:00 | 81% · 75% · 377 | 44% · 37% · 196 | 6% · 0% · 69 |
| 03:00 | 83% · 79% · 377 | 51% · 37% · 196 | 20% · 1% · 69 |
| 04:00 | 83% · 76% · 377 | 42% · 31% · 196 | 3% · 0% · 69 |
| 05:00 | 84% · 80% · 377 | 54% · 40% · 196 | 3% · 0% · 69 |
| 06:00 | 83% · 76% · 377 | 49% · 40% · 196 | 9% · 4% · 69 |
| 07:00 | 83% · 77% · 377 | 48% · 40% · 196 | 14% · 0% · 69 |
| 08:00 | 84% · 77% · 377 | 47% · 39% · 196 | 3% · 0% · 69 |
| 09:00 | 89% · 85% · 377 | 46% · 34% · 196 | 12% · 0% · 69 |
| **all hours** | **84% · 79% · 6786** | **45% · 36% · 3528** | **8% · 1% · 1242** |

**weekend_nov27** (UTC 2026-11-27T18:00:00Z → 2026-11-30T14:30:00Z; markets with history / near-money at first counted hour: `stock_hit_weekly` 731/546, `gpu_rental` 544/386, `crypto_above_daily` 396/174)

| ET hour (start) | `stock_hit_weekly`: unchanged close-to-close · no change at all · near-money market-hours | `gpu_rental`: unchanged close-to-close · no change at all · near-money market-hours | `crypto_above_daily`: unchanged close-to-close · no change at all · near-money market-hours |
|---|---|---|---|
| 13:00 | 41% · 30% · 862 | 89% · 89% · 1158 | 8% · 3% · 391 |
| 14:00 | 65% · 51% · 862 | 89% · 88% · 1158 | 21% · 7% · 391 |
| 15:00 | 63% · 52% · 862 | 89% · 87% · 1158 | 19% · 7% · 391 |
| 16:00 | 37% · 31% · 672 | 88% · 87% · 1158 | 18% · 5% · 391 |
| 17:00 | 44% · 31% · 645 | 89% · 88% · 1158 | 16% · 4% · 391 |
| 18:00 | 42% · 28% · 632 | 86% · 85% · 1158 | 13% · 1% · 391 |
| 19:00 | 48% · 33% · 948 | 91% · 89% · 1158 | 21% · 8% · 391 |
| 20:00 | 48% · 34% · 948 | 89% · 88% · 1158 | 23% · 9% · 391 |
| 21:00 | 37% · 28% · 948 | 88% · 87% · 1158 | 21% · 9% · 391 |
| 22:00 | 48% · 33% · 948 | 88% · 87% · 1158 | 34% · 10% · 391 |
| 23:00 | 50% · 34% · 948 | 87% · 86% · 1158 | 32% · 12% · 391 |
| 00:00 | 36% · 31% · 948 | 85% · 84% · 1158 | 17% · 6% · 391 |
| 01:00 | 48% · 34% · 948 | 86% · 85% · 1158 | 31% · 9% · 391 |
| 02:00 | 48% · 35% · 948 | 90% · 89% · 1158 | 20% · 7% · 391 |
| 03:00 | 41% · 32% · 948 | 88% · 87% · 1158 | 7% · 0% · 391 |
| 04:00 | 47% · 34% · 948 | 88% · 87% · 1158 | 21% · 4% · 391 |
| 05:00 | 37% · 26% · 948 | 88% · 87% · 1158 | 15% · 8% · 391 |
| 06:00 | 39% · 31% · 948 | 89% · 87% · 1158 | 16% · 4% · 391 |
| 07:00 | 45% · 29% · 948 | 87% · 86% · 1158 | 20% · 3% · 391 |
| 08:00 | 28% · 22% · 948 | 90% · 89% · 1158 | 8% · 3% · 391 |
| 09:00 | 32% · 21% · 948 | 90% · 90% · 1158 | 13% · 5% · 391 |
| 10:00 | 54% · 31% · 632 | 90% · 88% · 772 | 25% · 9% · 228 |
| 11:00 | 51% · 32% · 632 | 88% · 86% · 772 | 18% · 4% · 228 |
| 12:00 | 58% · 38% · 632 | 92% · 91% · 772 | 10% · 0% · 217 |
| **all hours** | **45% · 33% · 20651** | **88% · 87% · 26634** | **19% · 6% · 8884** |

### D2. Kalshi (hourly candles, yes_bid and yes_ask close)

Series: the two largest series whose markets stay open across a US overnight, `KXNASDAQ100U` (2,800 markets/day) and
`KXINXU` (475/day), plus the largest such commodity series, `KXWTI` (17/day); the next ones by flow, `KXNASDAQ100`
(21/day) and `KXINX` (17/day), have the same underlyings as the first two. Per market-hour: "both unchanged" =
the hour's closing yes_bid and yes_ask both equal the previous hour's (an hour without a candle counts as unchanged);
"candle present" = Kalshi returned a candle for the hour; spread = yes_ask − yes_bid at the hour's close. Near-money =
two-sided quote with spread < 50¢ and midpoint 10-90¢ at the window start. `rth_dec3` (Thu 09:00 → 16:00 ET) is a
session baseline for the same series.


**overnight_dec2** (markets alive through the window / with a quote at its start / near-money: KXNASDAQ100U 2800/2800/2427, KXINXU 420/420/375, KXWTI 30/30/10)

| ET hour (start) | KXNASDAQ100U: both unchanged · candle present · market-hours · median spread | KXINXU: both unchanged · candle present · market-hours · median spread | KXWTI: both unchanged · candle present · market-hours · median spread |
|---|---|---|---|
| 16:00 | – | – | 0% · 100% · 10 · 1¢ |
| 17:00 | 32% · 100% · 2427 · 20¢ | 8% · 100% · 375 · 32¢ | 10% · 100% · 10 · 2¢ |
| 18:00 | 52% · 83% · 2427 · 20¢ | 5% · 100% · 375 · 31¢ | 0% · 100% · 10 · 1¢ |
| 19:00 | 49% · 83% · 2427 · 20¢ | 10% · 97% · 375 · 31¢ | 10% · 100% · 10 · 1¢ |
| 20:00 | 46% · 83% · 2427 · 20¢ | 4% · 100% · 375 · 33¢ | 10% · 100% · 10 · 1¢ |
| 21:00 | 51% · 73% · 2427 · 20¢ | 9% · 96% · 375 · 31¢ | 0% · 100% · 10 · 1¢ |
| 22:00 | 52% · 73% · 2427 · 20¢ | 16% · 95% · 375 · 30¢ | 10% · 100% · 10 · 2¢ |
| 23:00 | 55% · 75% · 2427 · 20¢ | 9% · 97% · 375 · 30¢ | 10% · 100% · 10 · 1¢ |
| 00:00 | 52% · 74% · 2427 · 20¢ | 8% · 97% · 375 · 31¢ | 0% · 100% · 10 · 1¢ |
| 01:00 | 51% · 74% · 2427 · 20¢ | 10% · 96% · 375 · 32¢ | 0% · 100% · 10 · 1¢ |
| 02:00 | 52% · 73% · 2427 · 20¢ | 12% · 96% · 375 · 29¢ | 0% · 100% · 10 · 4¢ |
| 03:00 | 20% · 84% · 2427 · 80¢ | 0% · 100% · 375 · 80¢ | 0% · 100% · 10 · 8¢ |
| 04:00 | 98% · 2% · 2427 · 80¢ | 99% · 1% · 375 · 80¢ | 10% · 90% · 10 · 30¢ |
| 05:00 | 20% · 84% · 2427 · 20¢ | 1% · 100% · 375 · 51¢ | 0% · 100% · 10 · 2¢ |
| 06:00 | 49% · 80% · 2427 · 20¢ | 2% · 100% · 375 · 49¢ | 0% · 100% · 10 · 2¢ |
| 07:00 | 43% · 87% · 2427 · 20¢ | 2% · 100% · 375 · 44¢ | 0% · 100% · 10 · 1¢ |
| 08:00 | 27% · 84% · 2427 · 78¢ | 7% · 100% · 375 · 81¢ | 40% · 100% · 10 · 2¢ |
| **all hours** | **47% · 76% · 38832 · 20¢** | **13% · 92% · 6000 · 34¢** | **6% · 99% · 170 · 2¢** |

**rth_dec3** (markets alive through the window / with a quote at its start / near-money: KXNASDAQ100U 400/400/89, KXINXU 70/70/31, KXWTI 30/30/10)

| ET hour (start) | KXNASDAQ100U: both unchanged · candle present · market-hours · median spread | KXINXU: both unchanged · candle present · market-hours · median spread | KXWTI: both unchanged · candle present · market-hours · median spread |
|---|---|---|---|
| 09:00 | 0% · 100% · 89 · 5¢ | 0% · 100% · 31 · 2¢ | 0% · 100% · 10 · 4¢ |
| 10:00 | 0% · 100% · 89 · 5¢ | 0% · 100% · 31 · 2¢ | 0% · 100% · 10 · 4¢ |
| 11:00 | 20% · 82% · 89 · 3¢ | 6% · 100% · 31 · 2¢ | 0% · 100% · 10 · 4¢ |
| 12:00 | 0% · 100% · 89 · 2¢ | 13% · 100% · 31 · 2¢ | 0% · 100% · 10 · 4¢ |
| 13:00 | 48% · 85% · 89 · 2¢ | 45% · 100% · 31 · 2¢ | 0% · 100% · 10 · 4¢ |
| 14:00 | 34% · 76% · 89 · 2¢ | 39% · 100% · 31 · 2¢ | 0% · 100% · 10 · 1¢ |
| 15:00 | 0% · 100% · 89 · 78¢ | 0% · 100% · 31 · 25¢ | 20% · 100% · 10 · 2¢ |
| **all hours** | **15% · 92% · 623 · 4¢** | **15% · 100% · 217 · 2¢** | **3% · 100% · 70 · 4¢** |

**weekend_nov28** (markets alive through the window / with a quote at its start / near-money: KXNASDAQ100U 2800/2800/1559, KXINXU 560/490/343, KXWTI 60/60/26)

| ET hour (start) | KXNASDAQ100U: both unchanged · candle present · market-hours · median spread | KXINXU: both unchanged · candle present · market-hours · median spread | KXWTI: both unchanged · candle present · market-hours · median spread |
|---|---|---|---|
| 13:00 | 60% · 72% · 3118 · 20¢ | 16% · 95% · 686 · 37¢ | 27% · 92% · 52 · 4¢ |
| 14:00 | 60% · 76% · 3118 · 20¢ | 14% · 97% · 686 · 37¢ | 17% · 96% · 52 · 4¢ |
| 15:00 | 59% · 74% · 3118 · 20¢ | 11% · 97% · 686 · 38¢ | 35% · 98% · 52 · 4¢ |
| 16:00 | 59% · 82% · 3118 · 20¢ | 13% · 95% · 686 · 38¢ | 35% · 83% · 52 · 4¢ |
| 17:00 | 60% · 81% · 3118 · 20¢ | 8% · 97% · 686 · 42¢ | 21% · 92% · 52 · 4¢ |
| 18:00 | 49% · 82% · 3118 · 20¢ | 10% · 97% · 686 · 36¢ | 38% · 100% · 52 · 4¢ |
| 19:00 | 57% · 79% · 3118 · 20¢ | 18% · 95% · 686 · 36¢ | 35% · 79% · 52 · 4¢ |
| 20:00 | 56% · 80% · 3118 · 20¢ | 13% · 95% · 686 · 35¢ | 17% · 92% · 52 · 4¢ |
| 21:00 | 61% · 75% · 4677 · 20¢ | 22% · 89% · 1029 · 37¢ | 22% · 100% · 78 · 4¢ |
| 22:00 | 57% · 75% · 4677 · 20¢ | 19% · 93% · 1029 · 36¢ | 38% · 78% · 78 · 4¢ |
| 23:00 | 59% · 71% · 4677 · 20¢ | 17% · 93% · 1029 · 36¢ | 72% · 44% · 78 · 4¢ |
| 00:00 | 58% · 74% · 4677 · 20¢ | 20% · 90% · 1029 · 36¢ | 45% · 99% · 78 · 4¢ |
| 01:00 | 51% · 76% · 4677 · 20¢ | 18% · 92% · 1029 · 35¢ | 31% · 87% · 78 · 4¢ |
| 02:00 | 54% · 76% · 4677 · 20¢ | 10% · 96% · 1029 · 34¢ | 49% · 76% · 78 · 4¢ |
| 03:00 | 50% · 82% · 4677 · 20¢ | 10% · 94% · 1029 · 38¢ | 4% · 100% · 78 · 4¢ |
| 04:00 | 55% · 76% · 4677 · 20¢ | 17% · 94% · 1029 · 38¢ | 35% · 88% · 78 · 4¢ |
| 05:00 | 49% · 77% · 4677 · 20¢ | 10% · 96% · 1029 · 37¢ | 18% · 91% · 78 · 4¢ |
| 06:00 | 54% · 83% · 4677 · 20¢ | 11% · 97% · 1029 · 38¢ | 33% · 100% · 78 · 4¢ |
| 07:00 | 49% · 76% · 4677 · 20¢ | 13% · 94% · 1029 · 38¢ | 45% · 95% · 78 · 4¢ |
| 08:00 | 42% · 80% · 4677 · 30¢ | 13% · 97% · 1029 · 42¢ | 27% · 91% · 78 · 4¢ |
| 09:00 | 58% · 71% · 3118 · 20¢ | 19% · 94% · 686 · 39¢ | 17% · 100% · 52 · 4¢ |
| 10:00 | 60% · 63% · 3118 · 20¢ | 14% · 96% · 686 · 38¢ | 52% · 85% · 52 · 4¢ |
| 11:00 | 59% · 73% · 3118 · 20¢ | 16% · 94% · 686 · 38¢ | 37% · 90% · 52 · 4¢ |
| 12:00 | 60% · 71% · 3118 · 20¢ | 19% · 92% · 686 · 38¢ | 25% · 98% · 52 · 4¢ |
| **all hours** | **55% · 76% · 93540 · 20¢** | **15% · 94% · 20580 · 37¢** | **33% · 89% · 1560 · 4¢** |

Read-outs (facts, not inferences about profit):
- Kalshi index above/below books do not freeze overnight so much as widen: near-money median spread 20¢ (NDX) and 34¢
  (S&P) overnight against 4¢ and 2¢ in the 12-03 session; both quotes were unchanged in 47% (NDX) and 13% (S&P) of
  overnight near-money market-hours, 55% and 15% over the weekend.
- `KXWTI` (CME WTI trades overnight) kept 1-2¢ spreads overnight and changed quotes in 94% of near-money hours.
- The Thursday 03:00-05:00 ET trading pause shows as 80¢ spreads and 98-99% unchanged at 04:00 ET.

## Could not determine

- **Kalshi via its blocked host:** `api.elections.kalshi.com` → 403 (country block). All Kalshi data here came through
  `external-api.kalshi.com`; whether Kalshi accepts traders from this country is not established.
- **Polymarket executable history:** `/prices-history` is a midpoint; Polymarket has no public bid/ask history. The
  lab's recorder keeps books only for the daily Up or Down family, from 2026-12-01. Taker trade prints (Data API v2
  `/v2/trades`) exist but were not pulled for these families.
- **Polymarket book metrics during US hours** for stock intraday, index intraday, FX daily and Opens Up or Down: at the
  one snapshot (17:41 ET) they were unquoted placeholders. A second snapshot in session would be needed.
- **Weekly listing counts** for families listed before 11-05 (yearly crypto hits and milestones, FX yearly hits,
  10-year Treasury hits, S&P month-end/year-end, gold monthly hit, crude ATH); crypto 5m/15m/4h weekly counts are
  estimates (one day × 7).
- **Final volume** of closed Polymarket markets that lack `volumeNum` (see A1).
- **Kalshi 15-minute series' depth near the money:** one market open at a time; at the snapshot BTC/ETH 15-minute had
  no quote within 10¢ and gold/silver/platinum 15-minute had no open market. Dollar volume (Kalshi gives contracts).
- **Kalshi historical candles before 2025-12-31** and for KXWTI/KXEURUSD's old markets (sampled markets had none).
- **Lighter trading hours** (candles endpoint 403; news says equity perps trade 24/5); Hyperliquid `para:`/`km:`
  Treasury and FX perps' hours (listed only); whether any GPU perp tracks Ornn's OCPI index; Yahoo CME data delay.
- **Chainlink data streams and CF Benchmarks RTI** (settlement sources of the intraday and Kalshi crypto families) need
  keys or are not public APIs; not read.
- Kalshi "single-stock perps" (docs only).
