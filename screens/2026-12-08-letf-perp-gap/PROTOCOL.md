# Screen 44 (2026-12-08): leveraged-ETF perps against their underlying's perp while the US exchange is shut

S = 44, screen bar t ≥ 2.76 (√(2 ln 44) = 2.751, rounded up).

**Which applies:** a mechanism not yet in `knowledge/strategies.md`. No row trades a leveraged ETF, or a pair of perps tied by a fixed multiple. The nearest rows:
- #35 faded weekend moves of single stock perps;
- #37 traded one perp on two venues;
- #59 traded a stock perp against its own stock in US hours.

No revive condition is used.

**Kind:** (b) of lead directive 6 (`reports/lead-20261207.md`, item 3b), "the link between a liquid market and an illiquid one". The signal is read on a liquid 24/7 market (the perp on QQQ, IWM, TSLA, NVDA or MSTR). The bet is on a slow market that has not moved (the thin perp on the leveraged ETF), with the hedge on the liquid one.

**Family:** Q (stale prices against a liquid reference), fourth sub-family: a leveraged-ETF perp against L times its underlying's perp at night. The last two strategy rows are #59 (Q) and #60 (R), so this is not a third Q screen in a row. One idea, one rule; any variant is a new screen.

Runs, in order: `screen.py klines`, `screen.py sim`.

## Mechanism
**Claim.** A daily-reset leveraged ETF with multiple L (3 for TQQQ; −3 for SQQQ and TZA; 2 for TSLL, NVDL and MSTU) is worth its last close × (1 + L × the underlying's return since that close), until the next close resets it. Binance lists perps on both the leveraged ETFs and their underlyings, and both trade 24 hours a day. While the US exchange is shut, nobody creates or redeems ETF shares. The leveraged perp's book is thin, so its price can stray from L times the move of the much more liquid underlying perp. At the next open, authorized participants and market makers pin the ETF to its value again, and each perp follows its index. When the stray is past a threshold at two closes in a row, the rule:
- takes the cheap side of the leveraged perp;
- hedges it with the opposite exposure on the underlying perp;
- exits when the stray is back within 0.10%, or 5 minutes after the next open.

**Who pays.** Takers on the thin leveraged-ETF perp at night, and market makers whose quotes on it go stale while the underlying perp moves. They buy above, or sell below, the value the underlying's own perp implies.

**Why it can last.** A market maker who arbitrages the two perps at night must carry the pair until the open, through a weekend if need be, on two margin accounts. The leveraged perp's volume is a small share of the underlying perp's.

**Threshold, from the mechanism alone** (set before any count or price was read): θ = 0.2% × (1 + |L|), that is 0.6% at 2× and 0.8% at 3×. A round trip costs 0.10% of the leveraged leg's dollars in fees (0.05% a side), plus 0.10% × |L| on the hedge, which is |L| times as large. θ is twice that, so the stray must be about twice the fees for half of it to pay.

**Sources** on how leveraged ETFs reset and rebalance:
- [Tuzun, FEDS 2013-48](https://www.federalreserve.gov/pubs/feds/2013/201348/201348pap.pdf)
- [Barbon, Beckmeyer, Buraschi & Moerke, SSRN 3925725](https://papers.ssrn.com/abstract=3925725)
- [the Penn State survey](https://pure.psu.edu/en/publications/the-market-impact-of-leveraged-etfs-a-survey-of-the-literature/)

None studies the perps. Prior about 2%.

## Data
- **Bars.** Binance USD-M monthly archives on data.binance.vision, 1-minute klines: open, high, low, close, volume, quote volume, and taker-buy base and quote volume. Read for 11 symbols, July–November 2026, 41 symbol-months. The coverage probe (`work/probe_coverage.json`) lists a file for every listed month.
- **Funding.** The monthly funding-rate files of the same symbol-months.
- **Onboard dates.** The 11-22 exchangeInfo snapshot `screens/2026-11-22-news-shorts/notes/binance_equity_perps_20261122.json`.

**Pairs** (`params.json`):

| Leveraged perp | L | Underlying perp |
|---|---|---|
| TQQQ | 3 | QQQ |
| SQQQ | −3 | QQQ |
| TZA | −3 | IWM |
| TSLL | 2 | TSLA |
| NVDL | 2 | NVDA |
| MSTU | 2 | MSTR |

**Left out, from listing facts alone:**
- KORU: a Korean-market ETF, so the US close is not its reference.
- SOXL and SOXS: SOXX's perp is listed only from 11-18, and SMH tracks another index.
- TMF and UVXY: no perp on the underlying.
- AMDL: its decisions would start 12-04, after the period.

**Before the freeze** only listings and onboard dates were read: no price, volume, trade or funding rate.

## Rules
1. **Universe.** A pair decides from 14 days after the later onboard date of its two perps, and not before the period. That gives TQQQ and SQQQ 07-13, TZA 07-30, TSLL and NVDL 09-16, and MSTU 10-26. Each symbol is read from the month of its first decision day to November.
2. **Calendar.**
   - US trading days are weekdays outside the NYSE holidays 07-03, 09-07 and 11-26.
   - Sessions run 09:30–16:00 ET, except 11-27, which closes at 13:00.
   - ET is UTC−4 through 10-31 and UTC−5 after.
3. **Nights.** A night runs from the close of trading day k to the open of trading day k+1, and is keyed by day k's date. The period holds the 98 nights keyed 07-13 to 11-27, and the last one ends at the 11-30 open. The period runs 07-13 to 11-30: 141 calendar days, 4.64 months of 30.4 days.
4. **Stray.**
   - The reference bar is the last 1-minute bar before the close (opening at close − 1 min) in which both perps have a bar. Search back up to 5 minutes; a night with none is skipped.
   - With cL and cU the reference closes, the stray at bar t is d(t) = C_L(t) / [cL × (1 + L × (C_U(t)/cU − 1))] − 1.
5. **Decisions.**
   - At the close of bar t, for bars whose close falls between 15 minutes after day k's close and 30 minutes before day k+1's open (16:15 to 09:00 ET on a weeknight).
   - Every decision needs d at bar t and at bar t − 1 min.
6. **Signal.** Both strays ≤ −θ: buy the leveraged perp (s = +1). Both ≥ +θ: sell it (s = −1).
7. **Hedge and size.**
   - **Hedge side.** The underlying perp's side is −s if L > 0, and s if L < 0.
   - **Hedge ratio.** λ = |L| × (C_U(t)/cU) × (cL/C_L(t)), the underlying dollars a leveraged dollar moves with.
   - **Notional.** N = the least of three:
     - $1,000;
     - 10% of the mean taker quote volume on the leveraged perp's side s over bars t − 4 min to t;
     - 10% of the mean taker quote volume on the underlying's hedge side over the same bars, ÷ λ.
   - **Hedge.** h = λ × N.
   - **Too thin.** If N < $100, there is no trade ("thin").
8. **Entry.**
   - Both legs fill in the bar opening at t + 2 min, at that minute's taker VWAP on their side (buyers: taker-buy quote ÷ taker-buy base; sellers: the rest of the volume).
   - If either leg has no bar or no taker on its side, there is no trade ("no_bar").
9. **Exit.**
   - **Closure exit.** Find the first bar u from t + 1 min to 3 minutes after the next open with −s × d(u) ≤ 0.10% (the stray back within 0.10% or past zero). Exit in the bar u + 2 min.
   - **Open exit.** Otherwise exit in the bar opening 5 minutes after the next open (09:35 ET).
   - **Missing bar.** If either leg lacks that bar, take the next minute where both have one, up to 5 minutes later; otherwise the position is "unresolved" and is not taken.
   - **Exit prices.** Each leg exits at the taker VWAP on its exit side. If nobody took that side in the minute, it exits at the minute's worst price (the low for a seller, the high for a buyer).
10. **Funding.** Both legs pay or receive every funding rate settled after the entry bar opens and at or before the exit bar opens. A long pays a positive rate.
11. **Money.**
    - pnl = s·N·(x_L/e_L − 1) + σ_u·h·(x_U/e_U − 1) − 0.05% × [N(1 + x_L/e_L) + h(1 + x_U/e_U)] − (s·N·F_L + σ_u·h·F_U).
    - The return is r = pnl / N.
    - **Before costs:** the same legs from the entry bar's open to the exit bar's open, with no fees and no funding.
12. **Leverage.**
    - **Margin.** 10× cross margin on the pair: (N + h) / 10.
    - **Liquidation.** If, in any minute after the entry bar up to the exit bar, the two legs' worst prices that minute (low for a long, high for a short) lose at least the margin minus 2.5% maintenance on N + h, the position is liquidated and loses its margin.
    - **Unlevered first.** If the book's mean r is not above zero, every position is counted unlevered (pnl / 10, no liquidation).
13. **Book.**
    - **Bank and slots.** $1,200 in 3 slots of $400. The largest margin is $400 at 3× ($1,000 + $3,000 at 10×).
    - **Order.** Signals are taken in time order: within a minute, the largest |d| first, then pair name.
    - **One position a pair.** Each pair holds at most one position at a time, and at most 3 positions are open at once.
    - **Slot time.** A position holds its slot from its decision until its exit bar closes. After a closure exit, the pair may enter again on a later signal the same night.
14. **Metrics** (`results.json`):
    - **units:** nights with at least one book position.
    - **t:** the cluster-robust t of the book's r, clustered by night.
    - **pct_month:** the book's dollars ÷ $1,200 ÷ 4.64 months, × 100.
    - **stress_pct_month:** the same at stress costs.
    - **pct_month_without_best:** the lower of the result without the best night and without the best pair (each removed only if positive).
    - **closure_pct:** the book's mean of s × (d at the bar before the exit bar − d at the decision), in percent. Above zero means the strays did close while held.
15. **Information, not gates** (also in `results.json`):
    - the unhedged leveraged leg alone, and the leveraged leg's share of the closure;
    - groups by pair, month, side, |d| / θ band, exit type, weeknight or long night, ET hour, notional band and liquidation;
    - counts of decision minutes, minutes with both strays, and minutes beyond θ twice;
    - signal outcomes (thin, no_bar, unresolved, pair held, slots full);
    - dollars before costs, at the fills, in fees and in funding;
    - the best and worst 10 positions.

## Costs
- **Fees.** 0.05% a side on all four fills (Binance USD-M taker, regular tier).
- **Fills.** Taker VWAPs of the minute, never a mid or a close. The size cap keeps each leg to 10% of the taker flow on its side.
- **Funding.** Actual settled rates on both legs.
- **Stress.** Every one of the four fills is 0.05% worse (buyers pay 0.05% more, sellers get 0.05% less), with the same fees and funding. The gate needs the stress result above zero.

## Control
- **Main control: cash.** The bank earns nothing if it does not trade, so the result itself is the test against zero.
- **Unhedged leg** (rule 15): shows how much of the result is the underlying's own overnight move rather than the stray.
- **closure gate:** the mechanism must show in the data. If the strays do not close while held, a profit would come from somewhere else, and the screen fails.

## Bar
Gates (`gates.json`):
- **luck:** t ≥ 2.76;
- **stress:** stress_pct_month > 0;
- **money:** pct_month ≥ 20, that is $240 a month on $1,200;
- **one_bet:** pct_month_without_best ≥ 10;
- **closure:** closure_pct > 0.

VOID if units < 30. A pass on fewer than 50 nights registers nothing until it passes again on unused data.

## Power
- **Nights.** The period holds 98 nights, but pairs join late: only TQQQ and SQQQ trade before 07-30, and all six only from 10-26. The units can be at most 98 nights with a position.
- **Luck.** At about 80 such nights, t ≥ 2.76 needs a mean per night of at least 2.76 / √80 = 0.31 of its standard deviation.
- **Money.** +20% a month is $240 a month, $1,113 over the period. At one or two positions a night, about 20 to 40 a month, each must clear about $6 to $12 after costs. At N = $1,000 that is 0.6–1.2%, about the whole threshold θ. The money gate needs most strays closed in full on most nights, at full size.
- **Size.** If the leveraged perps' night flow keeps N well under $1,000, money fails even with a real stray.
