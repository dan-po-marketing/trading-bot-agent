# Screen 42 (2026-12-08): Binance stock perps against their own stock during US hours

S = 42, screen bar t ≥ 2.74 (√(2 ln 42) = 2.734, rounded up). Kind (b) of lead directive 6 (`reports/lead-20261207.md`, item 3b: "the link between a liquid market and an illiquid one ... a signal read on a liquid market, a bet on a slow market that has not moved"). Here the liquid market is the US exchange, read through Binance's premium index, and the slow one is the perp. Family Q (stale prices against a liquid reference), third sub-family, added 12-08: the perp against its own stock while the exchange is open. Q is the top-ranked open family (map: P 4%, weeks 4). The last two screens were #57 (Z) and #58 (Q, Kalshi ladders), so this is not a third screen in a row from one sub-family. One idea, one rule; any variant is a new screen.

Runs, in order: `screen.py premium`, `screen.py klines`, `screen.py trades`, `screen.py sim`.

## Mechanism
- **Claim.** Binance lists perpetuals on about 180 US stocks and ETFs (the TradFi perps, 11-22 snapshot). During US regular hours their index is the stock's price on the exchange, and the stock market is where the price is found. The perp's order book is quoted by a few market makers and hit by retail takers, so it can lag a fast move of the stock or be pushed off it by a burst of one-sided orders. When the perp's executable price stands well away from its stock for two minutes in a row, the rule takes the perp's cheap side and exits when the gap returns to its usual level, or after 30 minutes.
- **Who pays.** The takers who push the perp away from its stock: they buy above (or sell below) the price at which the same exposure trades on the exchange. Why it lasts: retail order flow on the perp arrives in bursts, and a market maker who hedges on the exchange must carry stock-borrow and margin costs and a hedge that is only open 6.5 hours a day.
- **Threshold, from the mechanism alone (set before any count or price was read).** θ = 0.30% (`theta`). A round trip costs 0.10% in fees (0.05% a side) plus the half spread on two legs, about 0.15-0.20% in all. The gap must be about twice that for half of it to pay.
- **Not yet tested.** No row in `knowledge/strategies.md` trades a perp against its own stock while the exchange is open. #35 faded weekend moves of these perps (exchange shut). #37 traded two perp venues against each other at weekends. #41-43 used the perps as the signal for Polymarket binaries outside exchange hours. #58 used crypto perps as the signal for Kalshi ladders.
- **The number that shows whether they pay.** Two numbers:
  - how often the gap exists: the share of decision minutes where the premium stands beyond ±0.30% at two consecutive closes (`beyond_two_share_pct`);
  - whether the perp then moves to the stock: `closure_pct`, the gate of rule 17.
- **Against.**
  - Volume on these perps is large ($343B in August, per The Block), so professional market makers hedge them on the exchange, as they tied the two perp venues together at weekends (#37).
  - The premium index uses impact prices for 4,000 USDT, so a gap of 0.30% on it is a gap a taker could trade, and arbitrageurs see it too.
  - The index may lag the perp instead (the perp moves first on news). Then the gap closes by the stock moving, the perp does not move, and the trade pays its costs for nothing.
  - **Prior.** About 2% that the screen passes.

## Data
- **Source.** `data.binance.vision` (Binance's public archive; reachable from runners, LEARNINGS "Ops"), read through its S3 host `s3-ap-northeast-1.amazonaws.com/data.binance.vision` (AWS publishes at least 5,500 GET requests a second per prefix; the screen uses at most 40), with `data.binance.vision` as the fallback:
  - `futures/um/monthly/premiumIndexKlines/<S>/1m/`: the 1-minute premium index. Its close is P = [max(0, impact bid − index) − max(0, index − impact ask)] ÷ index, for an impact notional of 200 ÷ the initial margin rate (5% here, so 4,000 USDT).
  - `futures/um/monthly/klines/<S>/1m/`: 1-minute bars with open, high, low, close, volume, quote volume, taker-buy volume and taker-buy quote volume.
  - `futures/um/monthly/fundingRate/<S>/`: every settled funding (`calc_time`, interval, rate).
  - Listing dates: the 11-22 exchangeInfo snapshot in `screens/2026-11-22-news-shorts/notes/binance_equity_perps_20261122.json` (`onboard`).
- **Coverage (`probe_coverage.py`, listings only, no file opened).**
  - The snapshot holds 213 TradFi perps: 209 EQUITY, 4 PREMARKET.
  - All 213 have 1-minute premium files from their onboard month on.
  - Premium symbol-months: May 50, June 98, July 132, August 149, September 178, October 201, November 213.
  - MDTUSDT, NUUSDT and ANTUSDT also have older files from crypto tokens of the same name, so only months from the onboard month on are read (rule 1).
- **Period.** Decisions on the US trading days from 2026-06-01 to 2026-11-30 (127 days; 183 calendar days = 6.02 months at 30.4 days). May 2026 is read only for the trailing level (rule 4). No hold-out: a pass on at least 50 units may register; a pass on fewer registers nothing (charter, "Small samples").
- **Point in time.**
  - The premium bar opening at t closes, and is known, at t + 1 min: the decision time.
  - The trailing level uses only bars before t.
  - The entry is in the bar opening at t + 2 min. The minute between the decision and the entry is skipped, as a latency allowance.
  - The exit trigger reads a premium close known at u + 1 min, and the exit is in the bar opening at u + 2 min.
  - The cap reads the perp bars up to the decision bar.
  - Funding is settled at known times.

## Rules
1. **Universe.** The 180 symbols of `symbols`: the snapshot's EQUITY perps whose underlying is one US-listed stock or ETF trading in US regular hours. Dropped: names whose underlying could not be identified for certain, or that are not a live US listing (PAYP, DRAM, CBRS, SPCX, QNTX, BBX, STXX, MVLL, KSTR, BSP, BOT, WEN, INTW, SNXX, BNC, FWDI, SKHY, SHAZ, LYTE, SKUU, SKDD, RAM, CYPH, AGPU, SECZ, USDEX, ZCSH, ANT, SPCXUSD1), and the 4 PREMARKET perps. A symbol's files are read from the later of its onboard month and May 2026, never before its onboard month. Its decisions start 14 days (`min_days_listed`) after its onboard date.
2. **Calendar.**
   - US trading days are the weekdays not in `nyse_holidays`.
   - The session runs 09:30-16:00 ET, or to 13:00 on `nyse_early_closes` (11-27).
   - ET is UTC−4 from 2026-03-08 to 2026-10-31 and UTC−5 otherwise.
   - The US-hours bars are the 1-minute bars opening from 09:30 to the last minute before the close (390 a full day).
3. **Premium.** P(t) is the close of the premium-index bar opening at t.
4. **Trailing level.** L(t) is the median of P over the 390 US-hours bar slots before t (`trailing_minutes`; across sessions, so a full trading day). It counts only slots that have a bar, and exists only if at least 300 do (`trailing_min_valid`).
5. **Signal.**
   - The decision is at the close of bar t, from 30 minutes after the open to 45 minutes before the close (10:00-15:15 ET on a full day).
   - **Buy the perp (d = +1)** if P(t) ≤ −0.30%, P(t − 1 min) ≤ −0.30% and P(t) − L(t) ≤ −0.30%.
   - **Sell it (d = −1)** if P(t) ≥ +0.30%, P(t − 1 min) ≥ +0.30% and P(t) − L(t) ≥ +0.30%.
   - Both premium bars must exist. The gap is g = P(t) − L(t).
6. **Size.** Cap = 10% (`max_share_of_minute`) of the mean taker quote volume on side d over the perp's 5 bars t − 4 min to t (`cap_lookback_bars`; a missing bar counts as zero). Taker quote volume is the taker-buy quote volume for a buy, and quote volume minus taker-buy quote volume for a sell. Notional = min($1,000, cap). No position ("thin") if under $100.
7. **Entry.** In the perp bar opening at t + 2 min (`fill_delay_bars`), at the VWAP of its takers on side d:
   - taker-buy quote volume ÷ taker-buy volume for a buy;
   - (quote volume − taker-buy quote volume) ÷ (volume − taker-buy volume) for a sell.
   No position ("no_bar") if the bar is missing or has no takers on side d.
8. **Exit.**
   - **Closed.** The first premium bar u from t + 1 to t + 30 min whose close has reached the trailing level, d × (P(u) − L(t)) ≥ 0, with L fixed at the decision. Exit in the perp bar opening at u + 2 min.
   - **Horizon.** Otherwise, exit in the bar opening at t + 32 min, 30 minutes after the entry bar (`exit_horizon_min`).
   - **Price.** The VWAP of that bar's takers on the other side, or the bar's low (buy) or high (sell) if that side has no takers.
   - **Missing bar.** If the bar is missing, take the first bar within the next 5 minutes (`exit_search_min`). If there is none, the position is "unresolved": counted, and left out of every P&L.
9. **Liquidation.** Leverage 5 (`leverage`), isolated margin (margin = notional ÷ 5), maintenance margin 2.5% (`maint_margin`, the snapshot's rate). The liquidation level is entry × (1 − 1/5) ÷ (1 − 2.5%) for a buy, and entry × (1 + 1/5) ÷ (1 + 2.5%) for a sell. If any bar after the entry bar, through the exit bar, reaches it (its low for a buy, its high for a sell), P&L = −margin.
10. **Funding during the hold.** The sum of the rates settled after the entry bar's open and at or before the exit bar's open. A buy pays it; a sell receives it.
11. **Unlevered net return.** With e the entry and x the exit:
    - buy: x ÷ e − 1 − 0.05% × (1 + x ÷ e) − funding;
    - sell: 1 − x ÷ e − 0.05% × (1 + x ÷ e) + funding.
12. **The book (the traded rule).**
    - Signals with a resolved position (rules 6-8) are taken in time order. Within a minute, the largest |g| goes first; ties go by symbol name.
    - A signal is taken only if its symbol has no open position and fewer than 5 positions (`slots`) are open.
    - A position is open from its decision until the close of its exit bar.
    - Bank $1,000 (`bank_usd`) = 5 slots × $200 margin.
13. **P&L of a book position** at leverage 5: notional × the unlevered net return, or −margin if liquidated.
14. **Unlevered first** (directive 6, item 3a). If the book's mean unlevered net return per position at primary costs is at or below zero, every money metric is computed at leverage 1: P&L = margin × the unlevered net return, with no liquidation. The money metrics are `pct_month`, `stress_pct_month`, `pct_month_without_best` and `usd_month`.
15. **Units and month.**
    - The unit is the US trading date (ET) of the decision; units = dates with at least one book position.
    - Months: 183 days ÷ 30.4 = 6.02.
    - pct_month = the book's total P&L ÷ $1,000 ÷ 6.02 × 100; usd_month = total ÷ 6.02.
16. **pct_month_without_best.** The lower of two numbers: pct_month without the best date's book P&L, and pct_month without the best symbol's book P&L. Each is removed only if positive.
17. **closure_pct (the mechanism's gate).** The mean over the book's positions of d × ln(the exit bar's open ÷ the decision bar's close), in percent. This is the perp's own move toward the stock from the decision, before costs and without the latency minute. If the gap closes because the stock moves to the perp, this is zero or below.

## Costs
- **Primary.** Taker fills at the minute's taker-side VWAP (rules 7, 8): what takers on that side actually paid in that minute, so it carries the spread they crossed. The stake is at most a tenth of the recent taker volume on its side. Plus the 0.05% taker fee on each leg (Binance USDⓈ-M regular tier, `fee_side`) and funding as settled (rule 10).
- **Stress.** The same positions and minutes, with the entry at the entry bar's worst trade price (its high for a buy, its low for a sell) and the exit at the exit bar's worst (its low for a buy, its high for a sell). Fees and funding as primary. Liquidation at stress uses the stress entry.
- **Measured spread (information).** In the book's entry minutes, the median of (taker-buy VWAP − taker-sell VWAP) ÷ the bar's close.

## Control
- **Cash** for the luck gate: t = the mean unlevered net return of the book's positions (primary costs) over its standard error clustered by US trading date (`lab/common.py` `clustered_t`). Positions on one date are one unit.
- **Who moved (rule 17, gate `closure`).** The perp's own move from the decision to the exit. Beside it, for information, the premium's move d × (P at the exit bar's open − P(t)) and the stock's implied move (the perp's move minus the premium's), and the perp's share of the closure.
- **Diagnosis (directive 7's addendum, information).**
  - The book and all filled signals, grouped by month, side, |g| (0.30-0.50%, 0.50-1.00%, ≥ 1.00%), exit type (closed or horizon), ET hour of the decision, notional (under $500, $500-999, $1,000), symbol, and liquidated or not.
  - Fees and funding in dollars.
  - The result before costs: the exit bar's open ÷ the entry bar's open, signed, no fee.
  - Exits 5, 10 and 60 minutes after the entry bar (`info_exit_min`), each at that bar's taker VWAP on the other side, without funding.
  - Who pays: the counts of decision minutes, minutes with both premium closes, and minutes beyond ±0.30% at both.

## Bar
- `gates.json`. VOID if units < 30.
- Otherwise PASS only if all hold:
  - luck: t ≥ 2.74 (unlevered);
  - stress: stress_pct_month > 0;
  - money: pct_month ≥ 20 (at leverage 5 only when the unlevered mean is above zero, rule 14);
  - one_bet: pct_month_without_best ≥ 10;
  - closure: closure_pct > 0.

## Power
- **Coverage.** The 180 symbols have 869 symbol-months of premium files to read, May to November (`probe_selftest.py`, from the listing dates; it read no file). Of all 213 snapshot perps, 98 had files in June and 213 in November (probe counts above). So the decision minutes grow from about 100 symbols in June to about 180 in November, about 325 decision minutes a full day each.
- **Self-test.** `probe_selftest.py` checks the calendar, the signal, exit, trade and book rules on made-up numbers (37 checks, all passed before the freeze).
- **Units.** 127 trading days. If gaps of 0.30% occur on most days in some thin names, nearly every date has a book position; at worst, units < 30 makes the screen VOID.
- **Luck threshold.** The probe read no price, so the number of signals is unknown. A 30-minute return on a single stock has an sd of about 0.3-0.6%. With about 10-30 book positions a day on about 120 dates, and some correlation within a date, the standard error of the mean is about 0.01-0.03%. So t ≥ 2.74 needs about +0.03% to +0.08% a position after costs.
- **Money.** +20% is $200 a month, about $9.50 a trading day. At 10-30 positions a day and a mean notional of about $500-1,000 (the cap binds on thin names), that is +0.03% to +0.19% a position after costs, about +0.2-0.4% before costs. Money is likely the binding gate.
- **Units a stage would need** = ((2.74 + 0.84) × sd ÷ mean)². This is computed from the screen's own numbers after the verdict.
- **Power.** About 50% if the true edge is about +0.10% a position after costs, and near the 2% prior otherwise.
- **If it passes.** A forward stage could replay Binance's daily archives a day late (point-in-time catch-up; the daily premium-index and kline files appear about a day after each date). Registration is decided after the verdict, not here.
