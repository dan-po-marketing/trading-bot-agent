# Screen 38 (2026-12-07): forced selling on liquid crypto perps

S = 38, screen bar t ≥ 2.70 (√(2 ln 38) = 2.697, rounded up). Lead directive 8 (`reports/lead-20261207-3.md`; Daniel: «Да, запускай проверку»), kind (a) of directive 6: liquid perps with stated leverage. New family X, forced selling (map, added 12-07). One idea, one rule; any variant is a new screen in a new folder. Numbers: `params.json`. Gates: `gates.json`. Runs: `screen.py universe`, `klines`, `signals`, `sim`, in that order.

## Mechanism
- **Claim.** When a liquid perp falls fast and its open interest falls with it, part of the fall is forced closing of leveraged longs (liquidations and margin calls). Those sellers take any price, so the fall overshoots, and part of it comes back once the forced flow ends. A buyer who enters 10 minutes after the wave is visible in public data and holds 4 hours earns more than taker costs and funding.
- **Who pays.** The liquidated or margin-called long: the exchange's liquidation engine and the margin-called trader sell at market regardless of price. Why it lasts: leverage is always there, and so is the forced flow when price moves fast.
- **Not yet tested.** Family A (#3-7) tested price-only rules on 4-hour to weekly bars; no rule was conditioned on open interest or on forced flow. The map's 11-22 exclusion of single-feature taker rules on liquid perps does not cover this rule: it has two features (a fast fall and a fall in open interest), and Daniel approved the check on 12-07 (directive 8).
- **The number that shows whether they pay.** The unlevered net return per position of the rule (gate `luck`), and its excess over the same entries after falls of the same size without the fall in open interest (gate `forced`). If the second is not above zero, the gain is plain reversal (family A, dead), not forced flow.
- **Against.** Fast firms buy the first seconds and minutes of a cascade; the rule enters 10 minutes after the 5-minute open-interest stamp, so it gets only what is left. Some cascades start a collapse that does not come back (the period holds FTX's week in November 2022 and the record cascade of 2025-10-10), and with leverage one of those costs many good trades. Prior about 4% that this screen passes.

## Data
- **Source:** `data.binance.vision` (Binance's public archive; reachable from runners, LEARNINGS "Ops"), read through its S3 bucket host `s3-ap-northeast-1.amazonaws.com/data.binance.vision` (AWS publishes at least 5,500 GET requests a second per prefix; the screen uses at most 40), with `data.binance.vision` as the fallback:
  - `futures/um/monthly/klines/<S>/1mo/` for the universe ranking (quote volume of the previous calendar month);
  - `futures/um/monthly/klines/<S>/1m/`: 1-minute bars with open, high, low, close, volume, quote volume, taker-buy volume and taker-buy quote volume;
  - `futures/um/daily/metrics/<S>/`: open interest every 5 minutes (`sum_open_interest`, in coins, so a price move does not change it);
  - `futures/um/monthly/fundingRate/<S>/`: settled funding rates and times.
- **No liquidation archive.** The probe (`probe_coverage.py`, listings and column names only) found no `liquidationSnapshot` type in the USDⓈ-M daily or monthly archives. Exchanges publish liquidations only in part (Binance's public stream sends at most one liquidation a symbol a second), and OKX's public route keeps only recent ones. So forced closing is read from open interest alone: a fall in open interest during a fast fall means positions were closed, and the rule cannot tell a liquidation from a voluntary close.
- **Coverage (probe):** open interest from 2020-09-01 (BTC) and 2021-12-01 (ETH, SOL, DOGE, XRP) to 2026-12-06; 1-minute bars and funding to 2026-11; delisted symbols stay in the archive (FTT's metrics 2022-04-15..2024-07-15, LUNA's 2021-12-01..). 935 USDT-margined symbols have monthly bars.
- **Period:** decision times T from 2022-11-01 00:00 to 2025-10-31 19:50 UTC (1,095 days, 35.98 months), so every 4-hour hold ends by 2025-11-01 00:00. It holds FTX's collapse (2022-11-06..11-14), the SVB weekend (2023-03), 2024-08-05 and 2025-10-10. **2025-11-01..2026-11-30 is held out:** no script reads a bar, an open interest or a funding rate after 2025-11-01 00:00, so a repeat of this frozen rule on those 13 months is possible (charter, "Small samples"; directive 7's addendum).
- **Point in time.** The universe uses the previous month's volume; σ uses the 30 days before the decision's UTC day; the open interest stamped T is assumed known by T + 5 minutes (Binance's 5-minute open-interest history publishes each stamp at its time; 5 minutes is the margin); the price at T is the close of the minute ending at T. Nothing at or after T + 5 minutes enters a decision.

## Rules
1. **Universe.** At each quarter start in `quarter_starts` (2022-11-01, then every 3 months to 2025-08-01), rank every USDT-margined perpetual in the monthly archive (symbols ending in `USDT`, without `_`, not in `exclude_symbols`: stablecoins, indexes, gold and silver) by the quote volume of its `1mo` bar of the previous calendar month. The 15 largest (`universe_size`) form the universe until the next quarter start. A symbol whose bars stop mid-quarter simply has no more decisions.
2. **Prices.** P(x) is the close of the 1-minute bar that opens at x − 1 minute (the last trade price at x). A missing bar makes P(x) missing.
3. **σ.** For each symbol and UTC day d, σ = the sample standard deviation of the hourly log returns ln(P(h) ÷ P(h − 60 min)) over every whole hour h in [d − 30 days, d) (`sigma_days`), if at least 600 (`sigma_min_hours`) are present; else there are no decisions that day.
4. **Fall.** At every decision time T on the 5-minute grid (`grid_min`), the fall condition holds when r = ln(P(T) ÷ P(T − 60 min)) ≤ −4σ (`fall_sigmas`, `window_min`).
5. **Signal (one a fall episode).** For each symbol, scanning T in time order, a signal fires at T when the fall condition holds, the symbol's previous signal (any arm) has exited before T + 10 minutes, and the fall condition failed at some grid time after that previous signal. So a continuous fall gives one signal, at its first grid time.
6. **Arms.** The signal is a **cascade** when open interest fell at least 2% (`oi_fall`) over the same window: OI(T) ≤ 0.98 × OI(T − 60 min), with OI(x) the `sum_open_interest` whose stamp (`create_time`), rounded to the minute, is x. Otherwise it is a **reversal** signal (the control). A signal with either stamp missing is **unclassified**: counted, in neither arm.
7. **Entry.** Decision at T + 5 min (`oi_known_after_min`); the order arrives 5 minutes later (`order_delay_min`): entry in the 1-minute bar opening at E = T + 10 min, at that bar's taker-buy VWAP (taker-buy quote volume ÷ taker-buy volume): the average price that buyers paying the ask paid in that minute. No fill if the bar is missing or has no taker buys ("no bar"), or if the stake's notional of $5,000 (`notional_usd`) is more than 10% (`max_share_of_minute`) of that bar's taker-buy quote volume ("thin").
8. **Stop.** Stop level = entry × exp(−4σ) (`stop_sigmas`): a second fall of the trigger's size. From the bar opening at E + 1 min, the first bar whose low ≤ the stop level exits the position, at min(stop level, that bar's open, that bar's taker-sell VWAP).
9. **Horizon exit.** Otherwise the position exits in the bar opening at E + 240 min (`hold_min`), at its taker-sell VWAP ((quote volume − taker-buy quote volume) ÷ (volume − taker-buy volume); the bar's low if it has no taker sells). If that bar is missing, the first bar within the next 60 minutes (`exit_search_min`); if none, the position is "unresolved": counted, left out of every P&L.
10. **Unlevered net return of a position** = exit ÷ entry − 1 − 0.05% × (1 + exit ÷ entry) (`fee_side` on both legs) − the sum of the funding rates settled after E and at or before the exit time (a long pays a positive rate).
11. **The book (the traded rule).** Cascade-arm positions in order of entry time (ties: the larger open-interest fall first). One slot (`slots`): a position is taken only when the book has no open position at its entry time. Bank $1,000 (`bank_usd`) = the margin of the one position; leverage 5 (`leverage`), isolated margin, notional $5,000.
12. **Liquidation.** Liquidation level = entry × (1 − 1 ÷ 5) ÷ (1 − 1%) (`maint_margin`), 19.2% under the entry. If any bar from E + 1 min through the exit bar has a low at or under it, the position is liquidated: P&L −$1,000 (the margin). The stop sits 4σ under the entry, so only a fall of about 19% within one minute, or σ above 4.8%, can liquidate.
13. **P&L of a book position.** At leverage 5: 5 × $1,000 × the unlevered net return, or −$1,000 if liquidated. **Unlevered first** (directive 8): if the book's mean unlevered net return per position at primary costs is at or below zero, every money metric (`pct_month`, `stress_pct_month`, `pct_month_without_best`, `usd_month`) is computed at leverage 1 (P&L = $1,000 × the unlevered net return, no liquidation), and leverage is not reported.
14. **Units.** The UTC date of the entry; units = dates with at least one resolved book position.
15. **Month.** 1,095 days ÷ 30.4375 = 35.98 months. pct_month = the book's total P&L ÷ $1,000 ÷ 35.98 × 100; usd_month = total ÷ 35.98.
16. **pct_month_without_best.** The lower of: pct_month without the best UTC date's book P&L, and without the best symbol's book P&L (each removed only if positive).
17. **gap_vs_reversal.** The mean unlevered net return (primary) of all resolved cascade-arm positions minus that of all resolved reversal-arm positions, each arm uncapped (every signal of the arm that filled, slot or not).

## Costs
- **Primary.** Taker fills at the minute's taker-side VWAP (rule 7, 9; stops rule 8), plus the 0.05% taker fee on each leg (Binance USDⓈ-M, regular tier), plus funding as settled (rule 10). The VWAP is what takers on that side actually paid in that minute, so it carries the spread they crossed; the stake is at most a tenth of the taker-buy volume of the entry minute.
- **Stress.** The same positions (the same stop and exit minutes), with the entry at the entry bar's high and every exit at the exit bar's low: the worst trade price of each minute. Fees and funding as primary. Liquidation at stress uses the stress entry.
- **Measured spread (information).** In entry minutes, the median of (taker-buy VWAP − taker-sell VWAP) ÷ the bar's close: what crossing cost in those minutes.

## Control
- **Cash** for the luck gate: t = the mean unlevered net return of the book's positions over its standard error clustered by UTC entry date (`lab/common.py` `clustered_t`). One market-wide cascade is one unit.
- **Plain reversal** for the `forced` gate (directive 8): the same entries after falls of the same size without the 2% fall in open interest (rule 6). Its Welch t against the cascade arm is reported.
- **Exposure (information):** the mean return from the open of the bar at T + 10 min to the open of the bar at T + 250 min (no costs) over every grid time T of the same symbols and quarters that has a σ: what holding the same coins long for 4 hours earns at random times.
- **Diagnosis (directive 7's addendum, information):** the book and both arms by symbol, by year (Nov-Oct), by UTC hour block, by fall size (4-5σ, 5-6σ, 6-8σ, ≥ 8σ), by open-interest fall (2-4%, 4-8%, ≥ 8%), by exit type (stop, horizon, liquidation), by breadth (universe symbols in the fall condition at the same T: 1, 2-4, ≥ 5); fees, funding and slippage in dollars; the result before costs (entry bar's open to the exit bar's open, or the stop level, no fee or funding); the 10 worst and 10 best positions; events a month; capacity (the median of 10% of the entry minute's taker-buy quote volume).

## Bar
- `gates.json`. VOID if units < 30.
- Otherwise PASS only if all hold:
  - luck: t ≥ 2.70 (unlevered);
  - stress: stress_pct_month > 0;
  - money: pct_month ≥ 20 (at leverage 5 only when the unlevered mean is above zero, rule 13);
  - one_bet: pct_month_without_best ≥ 10;
  - forced: gap_vs_reversal > 0.
- Else FAIL. `VERDICT.json` is the record. A pass on under 50 units would register nothing until repeated on the held-out 13 months (charter, "Small samples").

## Power
- **Units expected.** About 100-250 dates. Each of 15 symbols has about 10-20 falls of 4σ in an hour a year (crypto's hourly returns have fat tails: a Student-t with 3 degrees of freedom puts about 0.3% of hours beyond 4σ), about half with a 2% fall in open interest, and market-wide waves share a date.
- **Luck threshold.** A 4-hour return after a cascade has an sd of about 3-4% with the stop. At 170 dates the standard error is about 0.27%, so t ≥ 2.70 needs about +0.72% a position after costs; costs are about 0.10% of fees plus the VWAP spread.
- **Money at the luck threshold.** About 5.6 book positions a month × 0.72% × leverage 5 ≈ +20% a month on the $1,000 bank ($200). So leverage 5 makes money and luck bind at about the same edge; at leverage 3 money would bind first. The 4σ stop keeps the liquidation level (19.2% under the entry) about 4-5 stops away.
- **Power.** About 50% if the true edge is +0.72% a position after costs, about 80% at +0.95%, and near the 4% prior otherwise.
- **If it passes.** A forward stage could read the same public archives in arrears (OKX's or Binance's 1-minute bars and 5-minute open interest), and the held-out 13 months give a repeat first. Registration is decided after the verdict, not here.
