# Screen 2026-11-27: fading weekend moves of Binance stock perpetuals (family N)

Written by the director on 2026-11-27 from about 01:00 to 01:40 UTC, before any price of the window below was read.
The probe (`probe.py`, run before this file) read file availability, column layouts and the mechanics of one weekend
(2026-10-24/25: when the index price changes, trade counts by hour, funding settlement times). It computed no return
of any rule and printed no funding rate. Research read before writing: Binance's TradFi perpetual rules as reported in
Binance Square and the press (sources in the director's report of this run) and Binance Research's "Beyond the closing
bell" (single-event gap-capture ratios: 97% after the 2026-09-16 FOMC, 140% overshoot after the 2026-09-17 SEC news).

This is a development screen (charter, "Funnel"). It never counts toward any bar. It is screen S = 19, so it passes
only at t ≥ max(2, √(2 ln 19)) = 2.43.

The director role cannot run `git commit`. Every phase of `screen.py` first appends this file's sha256 and the time to
`protocol-hashes.jsonl` in this folder, which the workflow commits with the folder, so any later edit would show.

## Why this screen: a mechanism not yet in `knowledge/strategies.md`
- **Family N** ("equity calendar and structural anomalies"), never tested by the lab. Every row of
  `strategies.md` is about crypto prices, crypto funding, prediction markets, news reading or wallets; none is about
  stock perpetuals while the stock market is closed.
- **Not an excluded design.** The exclusion (map header) covers single-feature taker rules on liquid crypto
  perpetuals and Polymarket midpoints. These are perpetuals on US stocks, and the mechanism is the weekly closure of
  the underlying market, not a price pattern of crypto coins.
- **Venue:** Binance (USDⓈ-M TradFi perpetuals), open to Daniel.

## What the probe and research established (mechanics, not results)
- Binance lists 209 "EQUITY" TradFi perpetuals plus 4 pre-IPO ones (snapshot of 2026-11-22,
  `screens/2026-11-22-news-shorts/notes/binance_equity_perps_20261122.json`), first TSLA on 2026-01-28, 98 by the end
  of June, 213 by 11-22.
- They trade 24/7. Funding settles every 8 h (00, 08, 16 UTC), weekends included; interest part 0%, cap ±2% (Binance
  Square). With a 0% interest part, Binance's formula F = P + clamp(0 − P, ±0.05%) is 0 whenever the average premium
  index P is within ±0.05%.
- The index is not frozen on weekends: on 2026-10-24/25 the 1-minute index of NVDA and TSLA changed every minute,
  so Binance derives it from its own book while the stock is shut (Binance's notes speak of order-book inputs and
  smoothing during closures). Weekday nights are not closures: an overnight venue (Blue Ocean) feeds the index from
  Sunday 20:00 ET to Friday 20:00 ET (Binance's 2026-10-21 notice).
- So the only time no market trades these stocks is **Friday 20:00 ET to Sunday 20:00 ET**. CME equity futures reopen
  Sunday 18:00 ET (22:00 UTC in summer time, 23:00 UTC in winter time) and give market-wide, not single-stock,
  information. Perp trading on the probe's weekend fell to about 1,200-3,000 trades an hour, against 10,000-200,000
  on Monday.
- Archives on `data.binance.vision` (reachable from runners): monthly and daily 1h klines with quote volume, monthly
  funding (published through 2026-10), daily premium-index klines; daily files appear about a day later.

## Hypothesis
While the stock market is shut, a stock perpetual's price is set only by Binance traders, and market makers cannot
hedge in the stock. A name's weekend move relative to the other names is then partly temporary pressure from
leveraged weekend traders. When the stock trades again, the price returns toward what the stock market sets, so the
relative weekend move partly reverses by Monday's open.
- **Who pays:** weekend traders who push a thin book (momentum buyers, stop-outs and liquidations); the fader is the
  liquidity they use.
- **Why they keep paying:** the perpetual is the only place to trade these names on weekends, and the flow is
  leveraged retail.
- **What could kill it:** weekend moves carry news (then they persist, and the book earns nothing but pays costs);
  thin books make the last trades unrepresentative (handled by using hourly VWAPs, below); costs.

## Universe (fixed now, before data)
**136 US-listed single stocks and ADRs** from the 11-22 snapshot, written in `universe.json` by `screen.py` from the
list below (symbols are `<TICKER>USDT`):

TSLA INTC AMZN PLTR META NVDA GOOGL AAPL TSM MU SNDK MSFT AVGO BABA AMD QCOM USAR LITE ORCL DIS UBER CSCO HD MRVL CRWV
WMT JPM V BRKB FLNC RKLB NBIS WDC ARM BE COHR LLY NVO NOK ASTS DELL IBM NOW CRM ONDS BX HPE AMAT CRWD CRDO AAOI AXTI
NFLX COST HIMS EBAY ZM DKNG RIVN GME ADBE GLW ASML LRCX KLAC ALAB SMCI CIEN SONY CAT TXN FLEX TER TTWO GEV VRT SNOW APP
SOFI PANW PENG PYPL GS KO RDDT NET VST SHOP MRNA TEM MRK IONQ PDD DDOG TEAM MDB ZS GTLB GPRO PATH AMC ANET APLD OKLO
TWST CVNA RUM XOM CRML ACN MP UNH NKE VKTX MCD AKAM SNPS RDW CEG BAC IBKR MDT EQT STM ABBV SMR OXY AMGN PFE MELI NU
FRHC CCJ ETN JNJ NIO

**Excluded, by kind (decided from names alone):**
- **ETFs and ETNs, any leverage:** EWY EWJ QQQ SPY SOXL EWT IWM URNM XLE EWZ UVXY KORU TQQQ SQQQ KSTR XBI MUU SOXS
  TZA TMF TBT BITO SMH GDX NVDL TSLL BWET MSTU EIDO EWZS SOXX IGV ARTY IBIT AMDL SNXX. Their weekend moves are
  market, sector, rate or volatility bets, and inverse ones move against the rest.
- **Crypto-linked companies, trusts and preferreds:** HOOD MSTR CRCL COIN IREN BMNR STRC BNC FWDI MARA HUT DJT ZCSH.
  Bitcoin, ether and other coins trade all weekend and inform these names' Monday open, so their weekend moves carry
  news by construction.
- **Pre-IPO and other non-stock contracts:** OPENAI MOONSHOT OURA SPCX SPCXUSD1 (type PREMARKET or not a listed stock).
- **Listed outside US hours:** SKHY.
- **Not identifiable as a US-listed single stock by the director:** PAYP DRAM CBRS QNTX BBX STXX MVLL BSP BOT WEN INTW
  SHAZ LYTE SKUU SKDD RAM CYPH AGPU SECZ USDEX PREDICT ANT.
- **Survivorship:** perpetuals delisted before 11-22 are missing from the snapshot. Few, if any, are expected.

## Data (keyless GET from `data.binance.vision`, reachable from a US runner)
- **Klines:** `futures/um/monthly/klines/<SYM>/1h/<SYM>-1h-<YYYY-MM>.zip` for 2026-04..2026-10 and
  `futures/um/daily/klines/<SYM>/1h/<SYM>-1h-<YYYY-MM-DD>.zip` for 2026-11-01..2026-11-24. Fields used: open time,
  close, volume (base) and quote volume of each hour. An hour's **VWAP** = quote volume ÷ volume (the close when the
  volume is 0).
- **Funding:** `futures/um/monthly/fundingRate/<SYM>/<SYM>-fundingRate-<YYYY-MM>.zip` (settled rates through 10-31).
  November settlements are not yet archived. For them the rate is estimated from the daily 1h premium-index klines
  (`futures/um/daily/premiumIndexKlines/<SYM>/1h/...`) of the 8 hours before the settlement: P = the time-weighted
  mean of the 8 hourly closes (weights 1..8, later hours heavier, as Binance weights its samples), then
  F = P + clamp(−P, −0.05%, +0.05%), capped at ±2%. A missing settlement counts as 0 and is counted.
- Every value used for a decision has an open time before the decision. Prices of the execution and exit hours are
  used only as fill prices.
- **Storage:** extracted hourly series, compressed, under `work/` in this folder.

## Calendar
- **US trading days:** weekdays except the NYSE holidays 2026-05-25, 06-19, 07-03, 09-07 and 11-26.
- **Eastern time:** UTC−4 until 2026-11-01 06:00 UTC, UTC−5 after (the 2026 change of clocks).
- **A weekend w** is defined by its Sunday D. Its **last session** is the last US trading day before D and its **next
  session** the first US trading day after D. Long weekends (a Friday or Monday holiday) are one unit.
- **Times for weekend w:**
  - **reference hour:** the hour from 19:00 to 20:00 ET on the last session's day (the last hour any market trades
    the stock);
  - **signal hour:** Sunday D 19:00-20:00 UTC, before CME futures reopen;
  - **execution hour:** Sunday D 20:00-21:00 UTC;
  - **exit hour:** 10:00-11:00 ET on the next session's day, half an hour after the regular open.
- **Window:** every weekend whose Sunday D is from 2026-04-19 to 2026-11-22 and that has a book (rule 5). The first
  weekend counted is the first with a book; from then on a weekend without a book counts as 0 P&L.

## Rule
1. **Eligible names at weekend w:** in the universe; listed (snapshot `onboard` date) at least 28 days before the
   last session's day; at least 15 daily returns for σ (rule 3); the reference, signal, execution and exit hours all
   present in the klines; and quote volume from the start of the reference hour to the end of the signal hour of at
   least **$1,000,000**.
2. **Weekend move:** m = ln(signal-hour VWAP ÷ reference-hour VWAP).
3. **Scale:** σ = the standard deviation of the name's daily log returns over the last 20 US trading days before the
   last session's day, each from the close of the hour ending 20:00 UTC on one trading day to the next.
4. **Score:** z = (m − the median m of all eligible names) ÷ σ.
5. **Book:** when at least 20 names are eligible, k = max(4, ⌊n ÷ 5⌋). Sell the k names with the highest z, buy the
   k with the lowest. Fewer than 20 eligible names: no book that weekend.
6. **Size:** bank $1,000, gross G = 3: each name gets $1,500 ÷ k, longs and shorts alike (dollar-neutral). The bank
   does not compound; each weekend starts at $1,000.
7. **Fills:** enter at the execution-hour VWAP, exit at the exit-hour VWAP (a TWAP order over each hour).
8. **Funding:** every settlement after the execution hour starts and before the exit hour ends. A long pays
   rate × its notional at entry, a short receives it (negative rates the other way).
9. **Position P&L:** notional × [side × (exit ÷ entry − 1) − 2 × cost − side × Σ funding], side +1 long, −1 short.
   A name whose exit ÷ entry is below 0.55 or above 1.8 is dropped and listed as a likely split or corporate action.

## Costs
- **Primary:** taker fee 0.05% a side (Binance's standard USDⓈ-M rate; Binance says TradFi perps follow it) plus
  0.05% slippage a side: 0.10% a side, 0.20% a round trip per dollar.
- **Stress:** 0.05% fee plus 0.15% slippage a side: 0.40% a round trip per dollar.
- **Funding:** as recorded (rule 8), in both.

## Control (pre-registered)
**Cash (0%).** The book is dollar-neutral, so the charter's "holding the same exposure" is no exposure.
**Information only:** a placebo of 200 random books per weekend (the same k long and k short drawn at random from the
eligible names, seed 20261127), and the book's beta to the SPYUSDT perpetual's return from the execution hour to the
exit hour.

## Statistics
- **Unit:** one weekend's bank P&L. The t is mean ÷ (sd ÷ √n) over the window's weekends (zeros included).
- **Reported:** weekends, names a weekend, positions; net per gross dollar; weekend bank P&L mean, sd, t; monthly
  return on $1,000 = mean weekend P&L × (365.25 ÷ 12 ÷ 7) ÷ 1,000; the same without the best weekend and without the
  best name (largest summed P&L); stress; per-weekend Sharpe (mean ÷ sd); the long and short legs apart; both halves
  of the window; funding's share.
- **Information only:** the pooled slope of each eligible name's exit-vs-execution log move on its demeaned weekend
  move, t clustered by weekend; the placebo; the SPYUSDT beta; the same book without vol-scaling (z = demeaned m).

## Gate (decided now)
**PASS-SCREEN** when all four hold:
1. **luck:** net per gross dollar above 0, and the t of weekend bank P&L at primary costs ≥ 2.43;
2. **stress:** mean weekend bank P&L at stress costs above 0;
3. **money:** monthly return at primary costs ≥ +5% on $1,000; ≥ +2.5% without the best weekend; ≥ +2.5% without
   the best name;
4. **not exposure:** the book is dollar-neutral, so gate 1 against cash is this gate.

**FAIL** otherwise: a "dev-dead" row in `knowledge/strategies.md`, a reason in `knowledge/plain.json`, and N's P
revised in the map.

**VOID** (no verdict) when fewer than 20 weekends have a book, or when more than 10% of name-weekends that pass the
listing and universe tests lack one of the four hours.

## Power (before data)
- **Units:** weekends. About 120-140 names are listed long enough by October and about 20 by May, so the window holds
  about 25 weekends with a book (from late May or June).
- **What the screen can see:** t ≥ 2.43 on 25 weekends needs a per-weekend Sharpe of about 0.49 in the sample.
- **What the money needs:** +5% a month is $11.5 a weekend on $1,000, or 0.38% net per gross dollar at G = 3; with
  0.20% of round-trip costs, a gross reversal of about 0.58% per dollar a weekend.
- **Forward (the registration condition, not a screen gate):** a 42-day stage holds 6 weekends. 80% power for
  t ≥ 2.0 (the luck bar at N = 3) needs a true per-weekend Sharpe of about (2.0 + 0.84) ÷ √6 = 1.16, more with the
  small-sample t. So even a PASS-SCREEN supports registration only if the screen's per-weekend Sharpe is at least
  1.16 (its t then about 5.8 on 25 weekends). A pass below that is recorded as "passes on history, but no 42-day stage
  could confirm it".

## Known limits, stated before the result
- **Prices are hourly VWAPs** of trades, not quotes. The reference, signal and execution hours are separate, so the
  last trades before the decision are not reused as fills (no bid-ask bounce between signal and entry).
- **Slippage** is a flat 0.05% (stress 0.15%) a side. Weekend books in small names may be wider; the $1M filter
  keeps the thinnest out.
- **Funding in November** is estimated from hourly premium-index closes, not the 5-second samples.
- **Dividends:** perps do not pay them; ex-dates on Mondays add noise to both legs.
- **One look:** the window is all the history there is. A pass would still need the forward stage.

## After a PASS
Registration needs the charter's three conditions: venue (Binance), stress net positive (gate 2), and power (the
Sharpe line above). The forward experiment would run this exact rule each weekend from the same archives, catching
up each Sunday's decision from the daily files published the next day.

## Files
- `probe.py`: availability and mechanics only.
- `screen.py`: phases `list`, `klines`, `funding`, `sim`.
- `universe.json`, `work/`: the universe and compressed hourly series.
- `protocol-hashes.jsonl`: this file's sha256 at the start of every phase.
- `results.json`, `RESULT.md`: the result.
