# Screen 40 (2026-12-07): price flows around funding settlements on liquid Binance perps: result

**`VERDICT.json`: FAIL: luck t −2.04 < 2.72; stress stress_pct_month −30.24 ≤ 0; money pct_month −2.92 < 20; one_bet pct_month_without_best −3.40 < 10.** The extra gate `settlement` passed (gap_vs_midinterval +0.001612). Not void: 741 units. It is strategy #57 in `knowledge/strategies.md`, class `costs`: the book was above zero before costs (+0.0512% a position) and below zero after the primary costs.

## What ran
- Probes before the freeze: `probe_coverage.py` (listings, which files exist, and counts of funding rows with |rate| ≥ 0.10% over all 936 USDT symbols; no price, volume or outcome read) and `probe_selftest.py` (21 checks of the rule's functions on made-up bars, all ok).
- Frozen at 2026-12-07 16:38:04 UTC (commit `1c44c7d84738`, PROTOCOL.md `7041ddfe06e7`, S = 40, bar t 2.7162, written 2.72).
- Runs, each once, in order, no `--fix`: `universe` (1,750 universe symbol-months, the top 50 by the previous month's quote volume), `events` (246,524 settlements in the universe, 7,476 events with |rate| ≥ 0.10% on 4,969 settlement times and 743 dates), `klines` (every needed 1-minute file present, 0 missing), `trades` (7,403 filled, 73 thin), `sim`. Verdict at 16:53:56 UTC.

## The numbers (`results.json`)
- **The book** (at most 5 a settlement time, the largest |rate| first): 7,253 positions on 741 dates, 207.3 a month, mean notional $977.81 (the cap was a median $14,122, so size was rarely the limit).
  - Unlevered after costs: −0.0726% a position (sd 3.32%, t −2.04 by date); before costs +0.0512%; at stress −0.737%.
  - The unlevered mean is below zero, so the money metrics are at leverage 1 (rule 12): −2.92% a month on the $1,000 bank (−$29.18 a month), stress −30.24% (−$302.39 a month), without the best date or symbol −3.40%.
  - Fees $1,418.33 at leverage 1; funding $0 (no hold crossed a settlement). Median crossing cost in entry minutes (taker-buy VWAP − taker-sell VWAP) 0.025% of price.
- **The placebo** (rule 16, 3,956 pairs with intervals of 4 or 8 hours): the half hour after the settlement −0.042% a position, the same trade at mid-interval −0.203%. Gap +0.16 points (t 2.77 by date): the paying side does better just after a settlement than half an interval later.
- **Who pays** (the mechanism's number): the drift into the settlement, sign(rate) × the move over the last 30 minutes, was −0.013% (t −0.31, 7,476 events). The pressure the claim needs is not visible in the price on average.
- **Information exits** (book, after costs): 5 minutes −0.092% (t −6.15), 15 minutes −0.116% (t −4.39), 30 minutes (the rule) −0.073%, 60 minutes +0.064% (t 1.17; intervals of 2 hours or more, 4,067 positions). So the later exit did better, but an hour's exit was not the rule, and it held for longer intervals only.

## Diagnosis (lead directive 7's addendum)
Where the money was lost, in counts (book, leverage 1, primary costs):
- **26 squeezes made the whole loss.** 26 positions (0.36%) met a move of 19% or more against them within the half hour (the 5× liquidation level): −22.77% each unlevered, −$1,183.93. The other 7,227 positions made +0.009% each after costs (t 0.27), +$162.95 in 35 months, +0.138% before costs. Fees were $1,418.33.
- **By rate:** 0.10-0.20% −0.136% a position (3,924, t −3.98, −$1,041.16); 0.20-0.50% −0.140% (2,303, t −2.13, −$638.57); 0.50% or more +0.321% (1,026, t 2.01, +$658.76; +0.478% before costs).
- **By side:** shorts (negative funding: shorts paid) 6,670 positions −0.078% (t −2.11, −$1,016.33); longs 583 −0.016% (−$4.65).
- **By interval:** 1 hour −0.119% (3,180, −$750.31); 4 hours −0.029% (3,507, −$172.61); 8 hours −0.061% (530, −$66.05); 2 hours −0.445% (36).
- **By year:** 2024 −0.118% (380), 2025 −0.144% (2,737, t −3.19, −$779.73), 2026 to November −0.021% (4,136, t −0.39; +0.132% before costs).
- Worst date 2026-09-20 (−$131.60), best date 2026-06-10 (+$130.21), best symbol POWERUSDT (+$168.99).

**Could another mechanism remove the loss?** Not one the lab may test now.
- A stop would cut the 26 squeezes, but what remains made +0.009% a position after costs (t 0.27): nothing to keep.
- The one positive slice, rates of 0.50% or more (+0.32% a position, t 2.01), is a higher threshold on the same variable. Directive 7's addendum forbids that as a refinement ("moving a number until the result turns positive"). It is also post-hoc and too rare for a stage: about 29 positions a month, and at the book's sd of 3.32% a stage would need about ((2.72 + 0.84) × 3.32 ÷ 0.32)² ≈ 1,360 positions, about 46 months.
- No refinement round is proposed.

## What it says
- Around Binance's funding settlements, the paying side's price does return a little in the half hour after the settlement compared with mid-interval (+0.16 points, t 2.77), about a taker's round trip. No push into the settlement is visible on average.
- A taker one minute after the settlement keeps nothing after 0.10% of fees and the crossing, and the side that pays a large negative rate is the side that gets squeezed.
