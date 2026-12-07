# Screen 40 (2026-12-07): price flows around funding settlements on liquid Binance perps

S = 40, screen bar t ≥ 2.72 (√(2 ln 40) = 2.716, rounded up). Kind (a) of lead directive 6 (`reports/lead-20261207.md`, item 3a: "funding-settlement-time flows"): liquid perps with stated leverage. Directive 8 ordered directive 6's other candidates after screens 38 and 39, which have their verdicts. New family Z, funding-settlement flows (map, added 12-07). One idea, one rule; any variant is a new screen in a new folder. Numbers: `params.json`. Gates: `gates.json`. Runs: `screen.py universe`, `events`, `klines`, `trades`, `sim`, in that order.

## Mechanism
- **Claim.** On Binance's USDⓈ-M perps, funding changes hands only between the positions open at the settlement instant (every 8, 4 or 1 hours, by symbol). When the settled rate is large, the paying side has a reason to step out just before the settlement and back in just after, and collectors on the receiving side step in just before and out just after. Both round trips push the price against the paying side into the settlement and back toward it after. A taker who joins the paying side one minute after the settlement (once the rate is published and the settlement minute has closed) and holds about half an hour earns part of that return, more than costs.
- **Who pays.** The payers who exit and re-enter around the settlement to skip one payment, and the collectors who unwind right after it. Both pay the spread and price impact on two legs, and the rule takes the other side of the re-entries. Why it lasts: funding is charged only to positions open at the instant, so the incentive returns at every settlement with a large rate.
- **Threshold, from the mechanism alone (set before any count or price was read).** At |rate| ≥ 0.10% a settlement (`funding_threshold`), a taker's round trip (2 × 0.05% fee) costs no more than the payment it avoids, so stepping out pays for a taker. Below it, only makers gain from stepping out.
- **Not yet tested.** No row in `knowledge/strategies.md` uses settlement timing. Families H (#31) and I (#36) collected funding as carry; none traded the price around the settlement. The rule has two features (the rate and the settlement time), so it is not a single-feature rule of the map's 11-22 exclusion; directive 6 names it.
- **The number that shows whether they pay.** The pre-settlement drift: over every event, sign(rate) × ln(P(T) ÷ P(T − 30 min)). If payers and collectors push the price into the settlement, it is below zero. It is reported with its t by date (`pre_drift_mean_pct`, `pre_drift_t`); a forward stage would watch it. The gate `settlement` (rule 16) asks that the trade after the settlement beat the same trade at mid-interval.
- **Against.** Everyone knows the settlement instant in advance, so fast traders can take the rebound in its first seconds; the rule waits a full minute. A large rate also marks a crowded side after a run, so the paying side's later drift may be momentum or reversal unrelated to the settlement; the mid-interval placebo controls for that. Large rates sit on volatile coins, where half an hour's noise is large against the effect. Prior about 2% that this screen passes.

## Data
- **Source:** `data.binance.vision` (Binance's public archive; reachable from runners, LEARNINGS "Ops"), read through its S3 host `s3-ap-northeast-1.amazonaws.com/data.binance.vision` (AWS publishes at least 5,500 GET requests a second per prefix; the screen uses at most 40), with `data.binance.vision` as the fallback:
  - `futures/um/monthly/klines/<S>/1d/`: daily bars, for the universe (quote volume, column 8);
  - `futures/um/monthly/fundingRate/<S>/`: every settled funding: `calc_time`, `funding_interval_hours`, `last_funding_rate`;
  - `futures/um/monthly/klines/<S>/1m/`: 1-minute bars with open, high, low, close, volume, quote volume, taker-buy volume and taker-buy quote volume.
- **Coverage (`probe_coverage.py`, listings and counts only):** see "Power" for the counts.
- **Period:** settlements T from 2024-01-01 00:00 to 2026-11-30 23:00 UTC (1,065 days, 34.99 months). No hold-out: a pass on at least 50 units may register; a pass on fewer registers nothing until the frozen rule passes again on months it has not read (charter, "Small samples").
- **Point in time.** The universe of month M uses the previous calendar month's volume. Binance publishes the settled rate at the settlement (and shows the predicted rate before it), so the rate at T is known at T. The decision at T + 1 min reads only the settlement minute's bar (closed at T + 1 min), and the fill is in the next minute. The placebo reads the same rate, known since T, at a later time.

## Rules
1. **Universe.** For each month M from 2024-01 to 2026-11, rank every USDT-margined perpetual in the monthly archive (symbols ending in `USDT`, without `_`, not in `exclude_symbols`: stablecoins, indexes, gold and silver) by the summed quote volume of its `1d` bars in the previous calendar month. The 50 largest (`universe_size`) form M's universe.
2. **Settlements.** Every row of a universe symbol's `fundingRate` file whose `calc_time`, rounded to the minute, is a time T in month M and in the period: the settlement (T, interval h, rate f).
3. **Events.** An event is a settlement with |f| ≥ 0.10% (`funding_threshold`). The paying side d is long (+1) when f > 0 (longs pay shorts) and short (−1) when f < 0.
4. **Decision and size.** The decision is at T + 1 min, on the bar opening at T (the settlement minute). Cap = 10% (`max_share_of_minute`) of that bar's taker quote volume on side d (taker-buy quote volume for a long; quote volume − taker-buy quote volume for a short). Notional = min($1,000 (`notional_max_usd`), cap). No position if the bar is missing ("no_bar") or the notional is under $200 (`min_notional_usd`, "thin").
5. **Entry.** In the bar opening at T + 1 min (`entry_offset_min`), at the VWAP of its takers on side d: taker-buy quote volume ÷ taker-buy volume for a long; (quote volume − taker-buy quote volume) ÷ (volume − taker-buy volume) for a short. No position if the bar is missing or has no takers on side d ("no_bar").
6. **Exit.** In the bar opening at T + 30 min (`exit_offset_min`), at the VWAP of its takers on the other side (sellers for a long, buyers for a short); if that side has no takers, the bar's low (long) or high (short). If the bar is missing, the first bar within the next 10 minutes (`exit_search_min`); if none, the position is "unresolved": counted, left out of every P&L. So every position ends by T + 41 min, before the next settlement of any interval.
7. **Liquidation.** Leverage 5 (`leverage`), isolated margin (margin = notional ÷ 5), maintenance margin 1% (`maint_margin`): the liquidation level is entry × (1 − 1/5) ÷ (1 − 1%) for a long and entry × (1 + 1/5) ÷ (1 + 1%) for a short. If any bar after the entry bar, through the exit bar, reaches it (its low for a long, its high for a short), the position is liquidated: P&L = −margin.
8. **Funding during the hold.** The sum of the rates the symbol settled after the entry bar's open and at or before the exit bar's open; a long pays it, a short receives it. By rule 6 it is zero unless a settlement falls inside the hold.
9. **Unlevered net return.** Long: x ÷ e − 1 − 0.05% × (1 + x ÷ e) − funding. Short: 1 − x ÷ e − 0.05% × (1 + x ÷ e) + funding (e the entry, x the exit; `fee_side` on both legs).
10. **The book (the traded rule).** At each settlement time T, among the events with a resolved position (rules 4-6), the 5 (`slots`) with the largest |f| (ties by symbol name). Every position ends before the next settlement time (rule 6), so all 5 slots are free at every T. Bank $1,000 (`bank_usd`) = 5 slots × $200 margin.
11. **P&L of a book position** at leverage 5: notional × the unlevered net return, or −margin if liquidated.
12. **Unlevered first** (directive 6, item 3a): if the book's mean unlevered net return per position at primary costs is at or below zero, every money metric (`pct_month`, `stress_pct_month`, `pct_month_without_best`, `usd_month`) is computed at leverage 1: P&L = margin × the unlevered net return, with no liquidation.
13. **Units.** The UTC date of T; units = dates with at least one book position.
14. **Month.** 1,065 days ÷ 30.4375 = 34.99 months. pct_month = the book's total P&L ÷ $1,000 ÷ 34.99 × 100; usd_month = total ÷ 34.99.
15. **pct_month_without_best.** The lower of: pct_month without the best UTC date's book P&L, and without the best symbol's book P&L (each removed only if positive).
16. **gap_vs_midinterval (the placebo).** For every event with a resolved position (all of them, not only the book's) whose interval h is at least 4 hours (`placebo_min_interval_h`), the same rule is run at T' = T + h ÷ 2: decision on the bar opening at T', the cap from it, entry at T' + 1 min, exit at T' + 30 min, the same side d. gap_vs_midinterval = the mean, over the pairs where both filled, of (the settlement trade's unlevered net return − the placebo's). Its t clustered by date is reported (`gap_t`). With h ≥ 4 hours the placebo's hold ends at least 1.3 hours before the next settlement.

## Costs
- **Primary.** Taker fills at the minute's taker-side VWAP (rules 5, 6): what takers on that side actually paid in that minute, so it carries the spread they crossed. The stake is at most a tenth of the taker volume on its side in the decision minute. Plus the 0.05% taker fee on each leg (Binance USDⓈ-M regular tier) and funding as settled (rule 8).
- **Stress.** The same positions and minutes, with the entry at the entry bar's worst trade price (its high for a long, its low for a short) and the exit at the exit bar's worst (its low for a long, its high for a short): screen 38's stress. Fees and funding as primary. Liquidation at stress uses the stress entry.
- **Measured spread (information).** In the book's entry minutes, the median of (taker-buy VWAP − taker-sell VWAP) ÷ the bar's close.

## Control
- **Cash** for the luck gate: t = the mean unlevered net return of the book's positions (primary costs) over its standard error clustered by UTC date (`lab/common.py` `clustered_t`). Positions on one date are one unit.
- **The mid-interval placebo** for the `settlement` gate (rule 16): the same coins, sides and rates, half an interval away from any settlement. If it earns as much, the gain is the drift of crowded coins, not the settlement's flows.
- **Who pays (information):** the pre-settlement drift (Mechanism).
- **Diagnosis (directive 7's addendum, information):** the book and all filled events by year, by interval (1, 4, 8 hours), by |rate| (0.10-0.20%, 0.20-0.50%, ≥ 0.50%), by side, by symbol, by UTC hour, and liquidated or not; fees and funding in dollars; the result before costs (exit bar's open ÷ entry bar's open, signed, no fee); exits at T + 5, 15 and 60 minutes (60 only for intervals of at least 2 hours); all filled events, uncapped by slots; the 10 worst and 10 best positions; events and book positions a month; capacity (the median of the book's caps).

## Bar
- `gates.json`. VOID if units < 30.
- Otherwise PASS only if all hold:
  - luck: t ≥ 2.72 (unlevered);
  - stress: stress_pct_month > 0;
  - money: pct_month ≥ 20 (at leverage 5 only when the unlevered mean is above zero, rule 12);
  - one_bet: pct_month_without_best ≥ 10;
  - settlement: gap_vs_midinterval > 0.
- Else FAIL. `VERDICT.json` is the record.

## Power
- **Coverage and events (`probe_coverage.py`, counts only; it read no price, volume or outcome).** The archive lists 936 USDT-margined symbols with funding files and 1,094 with monthly bars; the 2026-11 files of 1-minute bars, daily bars and funding exist. Over all 936 symbols (not only the universe), 16,822 funding files hold 54,799 settlements in the period with |rate| ≥ 0.10%: 4,105 in 2024, 20,160 in 2025 and 30,534 in 2026 to November. They fall on 12,105 settlement times and 1,057 of the 1,065 dates. By interval: 4 hours 32,741, 1 hour 13,330, 8 hours 8,420, 2 hours 308.
- **Units expected.** The top-50 universe holds a share of those events that the probe did not count, because ranking reads volumes, which only the frozen script does. At 10-30% that is about 5,000-16,000 events. The book takes at most 5 a settlement time, so about 3,000-8,000 book positions on about 600-1,000 dates.
- **Luck threshold.** A half-hour return of a coin with a large rate has an sd of about 1.5-2.5% (an assumption, reported after the run). With about 5,000 positions on 800 dates and some correlation within a date, the standard error is about 0.03-0.05%. So t ≥ 2.72 needs about +0.09% to +0.14% a position after costs. Costs are 0.10% of fees plus the VWAP spread.
- **Money at the luck threshold.** About 150 book positions a month × $1,000 notional (where the cap allows) × 0.12% ≈ $180 a month, about +18% on the $1,000 bank. So money and luck bind at about the same edge: +0.12-0.14% a position after costs, about +0.25% before costs.
- **Units a stage would need** = ((2.72 + 0.84) × sd ÷ mean)²: at sd 2% and +0.13%, about 3,000 positions, about 20 weeks at 150 a month. This is computed again from the screen's own numbers after the verdict.
- **Power.** About 50% if the true edge is +0.13% a position after costs, higher above it, and near the 2% prior otherwise.
- **If it passes.** A forward stage could replay Binance's daily archives a day late (point-in-time catch-up; the files appear about a day after each date). Registration is decided after the verdict, not here.
