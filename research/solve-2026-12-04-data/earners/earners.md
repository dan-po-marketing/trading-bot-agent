# Small steady earners on Polymarket: a map of behaviour (measurements, 2026-12-04)

All figures are measurements from Polymarket's public Data API v2 and Gamma, taken 2026-12-03 22:30 to 2026-12-04 UTC. Every return and every capital figure is an **estimate** (rules below). Wallets appear only as the first 6 hex characters of their public address. Nothing here is a recommendation.

**Checked by the lead on 2026-12-04** (`check.py` beside this file; made by a subagent, so the report alone was not proof):
- **Sections 2 and 4 recompute exactly** from `out/results_partial.json`: 754 wallets in the band, 294 selected, 132 held up, every cell of the cluster table.
- **The stored profits equal the cached curves** for all 294 selected wallets.
- **Three held-up wallets' profit curves, fetched again from the live API at about 02:57 UTC,** matched the cached values at the three boundaries to the cent.
- **Two medians in the summary were corrected** to the recomputed values: $1,200 at work and $1,070 a month (the draft said $1,206 and $1,083).
- **Added by the lead:** by luck alone about 94 of the 754 band wallets would clear +5% a month in both halves (39.0% selected × 31.8% above the bar in H2); 132 did. The excess, 38 wallets, is 5% of the band.

## Summary (all numbers are estimates; details and caveats below)

- **Persistence is weak but real.** 294 wallets cleared the H1 bar (>= +5%/month on an estimated $100-$20k at work, >= 40 fills). In H2 their median was **+0.7%/month** (quartiles -64% / +56%), **45%** stayed at or above +5%/month and **45%** lost money. The same capital band without the return filter: median **-14.9%**, 32% at or above +5%, 58% negative; all >= 40-fill wallets: median -64%, 26% and 67%. Wallets in the same band that were *not* selected: 23% at or above +5% in H2 (z of about 6 for 45% vs 23%; wallets treated as independent).
- **The typical selected wallet earned about nothing in H2:** median **$6 a month** (quartiles about -$420 / +$890). The H1 median was +82%/month, so most of the H1 edge was luck or did not last.
- **What held up (132 wallets, median $1,200 at work, median +70%/month, median $1,070/month; quartiles $359 / $3,384):** resting orders as a maker (47 of 132; 58% of selected makers held up, against 43% of unselected makers in the same band), buying >= 90c favourites and holding to resolution (11; 46% held up vs 9% unselected), weather (14; 54% vs 37%) and politics (12; 50% vs 30%). Sports takers were the most numerous selected group (93); 33% of them held up (17% of unselected sports wallets). Crypto price markets held up least often: 25% (14%).
- **Selection improved the odds in every cluster** (selected beat unselected in the same cluster in all 7 clusters with more than 10 wallets on each side), but no cluster held up above 58%.
- **Biggest blind spot:** 578 of the 2,600 wallets whose activity was fetched (22%, median 32,000 fills in 120 days) were too active for the 15-page cap and are not in the return-based tables. In dollar terms they persist *more* than the rest (H2 profit > 0 for 69% of those with H1 profit > 0, against 53% for all eligible wallets).

## Windows

- Last 120 days = 2026-08-05 00:00 to 2026-12-03 00:00 UTC. First half (H1) 08-05..10-04, second half (H2) 10-04..12-03, 60 days each (1.97 months).

- Profit = change in `economic_pnl` of `GET /v2/user-pnl?interval=max&fidelity=1d` between the daily points at the half's ends (Polymarket's all-in number: realized + marked open positions, net of fees, plus rebates, rewards and yield).
- Capital at work (estimate) = mean over the half's 60 days of each day's peak cost basis of open positions, rebuilt from `GET /v2/activity` and Gamma resolution times (section 7).
- Monthly return (estimate) = (half's profit / 1.97) / capital at work in that half.

## 1. Sample

| Source | Rows | Wallets |
|---|---:|---:|
| leaderboard day-PNL (first 20 pages) | 20,000 | 20,000 |
| leaderboard day-VOLUME (first 20 pages) | 20,000 | 20,000 |
| leaderboard week-PNL (first 20 pages) | 20,000 | 20,000 |
| leaderboard week-VOLUME (first 20 pages) | 20,000 | 20,000 |
| leaderboard month-PNL (first 20 pages) | 20,000 | 20,000 |
| leaderboard month-VOLUME (first 20 pages) | 20,000 | 20,000 |
| leaderboard all-PNL (first 20 pages) | 20,000 | 20,000 |
| leaderboard all-VOLUME (first 20 pages) | 20,000 | 20,000 |
| **leaderboard union** | | **80,399** |
| leaderboard random subsample used (seed 20261204) | | 6,000 |
| market tapes: 300 markets of 235,591 eligible | 192,010 fills | 16,040 |
| ... of which seen as taker | | 12,659 |
| ... of which seen as maker | | 6,308 |
| tape wallets used (random subsample, seed 20261205, when over 10,000) | | 10,000 |
| overlap: tape wallets used x board subsample | | 390 |
| **wallets whose profit curve was fetched** | | **15,610** |

Funnel (each line a subset of the one above):

- profit curves fetched (GET /v2/user-pnl): 15,610
- curve returned (no error, non-empty): 15,610
- >= 60 days of history (first point on or before 2026-10-04): 11,548
- >= 40 fills in H1 (user-pnl trade_count difference) = eligible: 7,267
- activity fetched for a random sample of the eligible (seed 20261206; time budget): 2,600
- activity not cut by the 15-page cap before the window start (drops high-frequency wallets): 2,022
- no null profit point at the half boundaries: 2,022
- profit series is this wallet's own (trade count within 10% of its fills): 2,022
- H1 capital at work >= $1, so a return exists = baseline (all): 1,894
- H1 capital $100-$20,000 = baseline (capital band): 754
- H1 return >= +5%/month = selected: 294
- H2 return >= +5%/month = held up: 132

## 2. Persistence test

Selection on H1 only: monthly return >= +5%, >= 40 trades (fills) in H1, capital at work (mean daily peak, section 7) $100-$20,000. Then the same wallets in H2. H2 return uses H2 capital, or H1 capital when the wallet had under $10 at work in H2 (it stopped or nearly stopped).

| Group | Wallets | H1 median | H2 p25 | H2 median | H2 p75 | H2 share >= +5%/mo | H2 share < 0 | median H1 capital | median H2 $/month |
|---|---:|---:|---:|---:|---:|---:|---:|---:|---:|
| **Selected** (H1 >= +5%/mo, >= 40 trades, $100-$20k) | 294 | +81.6% | -64.4% | +0.7% | +56.0% | 45% | 45% | $578 | $6.11 |
| Baseline: >= 40 H1 trades and $100-$20k capital | 754 | -8.3% | -138.3% | -14.9% | +15.4% | 32% | 58% | $518 | -$71 |
| Baseline: all wallets with >= 40 H1 trades | 1,894 | -66.9% | -454.7% | -64.3% | +7.5% | 26% | 67% | $57 | -$38 |

Robustness of the same H2 numbers (a wallet found by both sources counts in both source rows):

| Group | Variant | n | H2 median | share >= +5% | share < 0 |
|---|---|---:|---:|---:|---:|
| selected | return on the half's single PEAK capital at work | 276 | +2.2% | 44% | 47% |
| selected | return on time-weighted AVERAGE capital at work | 273 | +3.3% | 48% | 47% |
| selected | only wallets with >= 1 H2 trade | 276 | +3.0% | 47% | 47% |
| selected | wallets from the tape source | 164 | +2.3% | 48% | 49% |
| selected | wallets from the board source | 140 | +0.7% | 43% | 40% |
| baseline_cap | return on the half's single PEAK capital at work | 708 | -10.2% | 29% | 61% |
| baseline_cap | return on time-weighted AVERAGE capital at work | 716 | -22.3% | 34% | 60% |
| baseline_cap | only wallets with >= 1 H2 trade | 708 | -20.4% | 33% | 61% |
| baseline_cap | wallets from the tape source | 447 | -36.4% | 30% | 64% |
| baseline_cap | wallets from the board source | 338 | -0.5% | 35% | 51% |
| baseline_all | return on the half's single PEAK capital at work | 1,824 | -25.3% | 23% | 69% |
| baseline_all | return on time-weighted AVERAGE capital at work | 1,452 | -52.8% | 31% | 64% |
| baseline_all | only wallets with >= 1 H2 trade | 1,827 | -74.3% | 27% | 68% |
| baseline_all | wallets from the tape source | 1,440 | -115.2% | 24% | 72% |
| baseline_all | wallets from the board source | 508 | -3.8% | 33% | 53% |

## 3. What the 132 wallets that held up do (H2 return >= +5%/month)

Medians across wallets, measured on all their fills in the 120 days. Maker share = 1 - (taker-tape dollars / all fill dollars), from `GET /v2/trades?user=&taker_only=true` against `GET /v2/activity` fills. Holding time = first buy to full exit or market resolution. Win share and top-5% share use positions closed in H2 (our rebuild). Top-5% share = P&L of the best 5% of positions / net position P&L; above 100% means the other 95% lost money in sum. Hours: the 3 busiest UTC hours of the pooled per-wallet hour profiles. Clusters as in section 4. The last three rows are for contrast.

| Group | Wallets | maker share | main categories (share of $ volume) | median buy price | buy $ at >= 90c | median hold (h) | fills/day | median fill $ | win share of H2 positions | top-5% share | busiest UTC hours |
|---|---:|---:|---|---:|---:|---:|---:|---:|---:|---:|---|
| held up: maker | 47 | 80% | sports 63%, politics 19% | 0.55 | 15% | 10.0 | 20.4 | $15 | 67% | 96% | 17,19,20 |
| held up: favourites | 11 | 24% | sports 53%, crypto 24% | 0.99 | 96% | 2.0 | 15.2 | $21 | 97% | 104% | 01,02,13 |
| held up: crypto | 6 | 14% | crypto 95%, weather 4% | 0.50 | 14% | 0.1 | 48.4 | $22 | 54% | 484% | 13,14,17 |
| held up: weather | 14 | 40% | weather 98%, politics 1% | 0.64 | 13% | 22.5 | 24.2 | $7.27 | 52% | 141% | 00,06,14 |
| held up: sports | 31 | 30% | sports 94%, politics 2% | 0.50 | 8% | 3.1 | 21.4 | $20 | 55% | 175% | 16,17,20 |
| held up: politics | 12 | 22% | politics 85%, finance 7% | 0.63 | 39% | 356.3 | 11.2 | $15 | 67% | 69% | 21,22,23 |
| held up: longshots | 1 | 21% | culture 93%, politics 7% | 0.03 | 2% | 214.6 | 3.2 | $0.40 | - | - | 02,14,19 |
| held up: in-and-out | 3 | 32% | culture 34%, sports 29% | 0.33 | 5% | 3.7 | 16.4 | $9.08 | 53% | 67% | 17,18,19 |
| held up: mixed | 7 | 28% | finance 35%, politics 18% | 0.65 | 44% | 16.4 | 5.0 | $28 | 93% | 63% | 14,15,17 |
| **all held up** | 132 | 47% | sports 51%, politics 16% | 0.55 | 16% | 9.6 | 18.2 | $17 | 64% | 126% | 14,17,19 |
| selected but faded (H2 < +5%) | 162 | 27% | sports 51%, crypto 18% | 0.53 | 4% | 4.2 | 13.5 | $18 | 50% | 123% | 14,15,19 |
| same capital band, not selected | 460 | 19% | sports 50%, crypto 20% | 0.51 | 7% | 3.4 | 18.3 | $15 | 52% | 170% | 15,16,17 |

## 4. Clusters

Rules fixed before the held-up wallets were inspected, applied in this order (first match wins):

- **maker**: Rests orders: >= 60% of its dollar volume filled as maker
- **favourites**: Buys at >= 90c and holds: >= 60% of buy dollars at >= 0.90 and sells < 25% of buy dollars
- **crypto**: Crypto price markets: >= 50% of dollar volume in crypto-tagged markets (up/down, ladders, targets)
- **weather**: Weather markets: >= 50% of dollar volume
- **sports**: Sports bettor: >= 50% of dollar volume in sports markets
- **politics**: Politics/geopolitics: >= 50% of dollar volume
- **longshots**: Long shots: >= 40% of buy dollars under 10c
- **in-and-out**: Trades in and out: sells >= 60% of what it buys
- **mixed**: None of the above

| Cluster | Held-up wallets | median capital (H2, est.) | median H2 return/mo | median H2 $/mo | selected wallets in cluster | share of them that held up | same-band wallets NOT selected | their share >= +5%/mo in H2 |
|---|---:|---:|---:|---:|---:|---:|---:|---:|
| maker | 47 | $1,009 | +55.6% | $702 | 81 | 58% | 108 | 43% |
| favourites | 11 | $842 | +50.3% | $415 | 24 | 46% | 47 | 9% |
| crypto | 6 | $258 | +351.0% | $1,486 | 24 | 25% | 51 | 14% |
| weather | 14 | $542 | +52.5% | $327 | 26 | 54% | 19 | 37% |
| sports | 31 | $1,840 | +175.5% | $2,001 | 93 | 33% | 187 | 17% |
| politics | 12 | $11,046 | +24.1% | $3,308 | 24 | 50% | 27 | 30% |
| longshots | 1 | $265 | +80.5% | $213 | 1 | 100% | 1 | 0% |
| in-and-out | 3 | $3,080 | +111.6% | $2,314 | 7 | 43% | 6 | 33% |
| mixed | 7 | $1,660 | +42.1% | $1,737 | 14 | 50% | 14 | 14% |

## 5. Capital-free cross-check on all 7,267 eligible wallets

Dollar profit only (no capital estimate needed), every wallet with >= 60 days of history and >= 40 H1 fills:

- H1 profit > 0: 37% of wallets. Of those, H2 profit > 0: 53%; of the H1 losers, H2 > 0: 24%.
- Spearman rank correlation of H1 and H2 dollar profit: 0.36 (scale drives much of this: big wallets win or lose big in both halves).
- Top decile by H1 dollars: median H1 $12,467, median H2 $3,341, H2 > 0 for 65%.
- Median wallet: H1 -$51, H2 -$70.

## 6. Sanity checks

**(a) One market recomputed from raw fills.** Wallet 01019e, market `f1-mexican-grand-prix-driver-podium-verstappen-2026-11-01` (payout [1.0, 0.0]), 22 fills from `GET /v2/trades?user=&condition=&taker_only=false`.

- Profit from raw fills and the resolution (sum of sells - buys + shares x payout, fees not included): $219
- Same market in our activity rebuild: $203
- API, `GET /v2/positions?user=&condition=&status=CLOSED|OPEN`, sum of `total_pnl`: $203 (entry fees reported separately: $3.08)
  - CLOSED Yes: realized $167, unrealized $0.00, total $167, cost $0.00
  - CLOSED No: realized $35, unrealized $0.00, total $35, cost $3.08

The $16 gap between raw fills and the API is the taker fee: `/v2/activity` books each taker BUY at its cash cost including the fee (e.g. 499 shares at 0.2902 = $144.81 on the tape, $149.95 in activity), and our rebuild and the API both use that cash. Raw fills minus those fee amounts equal the API to the cent.

**(a') All 294 selected wallets:** H2 profit from user-pnl vs the sum of our rebuilt per-market P&L for markets closed inside H2: same sign for 86%, median gap 12%, within 25% for 61%. Summed over the 132 held-up wallets: $981,556 (API) vs $936,914 (rebuild). The rest is rebates/rewards, marks on positions still open and markets that closed outside H2.

**(b) Survivorship.** 18 of 294 selected wallets (6%) have no trade at all in H2. They stay in the persistence numbers (their H2 profit is whatever their leftover positions did, over their H1 capital).

**(c) One operator behind several held-up wallets?** Rule: hour-of-day trade profiles with cosine >= 0.9 AND >= 25% of one wallet's H2 fills within 5 minutes of the other's fill in the same market. 1 pair met it, forming 1 group covering 2 of 132 held-up wallets.

- 351f51 & 9d8e0e: hour cosine 0.959, near-simultaneous shares 77% / 57%, 82 shared markets

**(d) Capital estimate against Polymarket's own end-of-day snapshot** (`GET /v2/positions/snapshot?user=&date=2026-11-15`, remaining cost basis of positions not yet settled at the 2026-11-16 00:00 UTC cut, entry fees included) vs our rebuilt capital at the same instant:

| Wallet | snapshot unsettled cost basis | our estimate | ratio | snapshot settled-but-unredeemed cost |
|---|---:|---:|---:|---:|
| f95b71 | $0.00 | $0.00 | - | $0.00 |
| 059cf3 | $0.00 | $0.00 | - | $1,415 |
| b22ae2 | $1,449 | $1,438 | 0.99 | $7,892 |
| 2d6e71 | $341 | $340 | 1.00 | $15 |
| 6ab434 | $0.00 | $0.00 | - | $4,454 |
| 58194e | $5.70 | $5.70 | 1.00 | $0.00 |
| 3636c4 | $508 | $508 | 1.00 | $4,202 |
| bb78a6 | $0.00 | $0.00 | - | $0.00 |

**(c, looser look) A lookalike family the rule misses.** Five held-up wallets (071641, 4e402b, 742fb8, c19bfa,
fa2b7f; a sixth, f91515, is in the band but has a different hour profile) share one template: sports, median buy price
0.98-0.99, median fill about $110, holding about 3 hours, hour-profile cosine 0.81-0.93 with each other. They share
12-20% of their markets but almost never trade the same market within an hour of each other (0-14% of fills), so the
5-minute rule above does not flag them. This looks like one operator or one shared bot splitting markets across
wallets; the data cannot say which. If they are one operator, the "favourites"/"maker" held-up counts are inflated by
up to 4 wallets.

## 7. How capital at work was estimated (and why not otherwise)

**What the API gives.** `GET /v2/user-pnl` gives a daily cumulative profit series per wallet (`economic_pnl`,
`realized_pnl`, `unrealized_pnl`, fees, rebates, `trade_count`, `volume_usdc`) and fields `deposits`, `withdrawals`,
`cashflow_net`. Those cash-flow fields were null for 7,074 of the 7,267 eligible wallets (non-null for 193), so account
equity (deposits - withdrawals + profit) could not be used. `GET /v2/value` gives only today's marked holdings.
`GET /v2/positions/snapshot` gives exact holdings at any past day end, but allows one new walk per client every 30
seconds (documented), so it was used only to check the estimate on 8 wallets (section 6d), not to build it.

**Rule used (estimate).** From each wallet's `GET /v2/activity` rows (TRADE, SPLIT, MERGE, REDEEM) from 2026-07-06
(30 days before the window) to 2026-12-03, the open cost basis is tracked per market at average cost: buys and splits
add cash, sells and merges remove cost pro rata, a redeem or the market's Gamma `closedTime` ends it (a resolved
position is no longer at risk even if not redeemed). Capital at work for a half = the mean over its 60 days of each
day's peak open cost basis (a day with nothing open counts 0). Alternatives reported in section 2: the time-weighted
average (it collapses toward 0 for wallets that hold 5- and 15-minute crypto markets: one such wallet held 74 markets
for a median of 5 minutes each) and the half's single peak.

**Checks.** At 8 midnight cuts the rebuilt figure matched Polymarket's own snapshot within 1% wherever it was non-zero
(differences are entry fees, which the snapshot includes). One market's P&L matched the API to the cent; across 294
wallets the rebuilt per-market P&L had the same sign as user-pnl's H2 profit for 86%.

## 8. Weaknesses

What the capital estimate can get wrong:
- **Idle cash is invisible.** The denominator is money in open positions, not the account. A wallet that keeps $5,000
  but never has more than $500 in positions shows a 10x higher return than its account earned. Returns here are
  therefore upper bounds on what an account of that wallet's size earned.
- **Daily peak is a choice.** It credits a wallet that recycles $200 through twenty 5-minute markets a day with $200 of
  capital, which is the money it needs, but a wallet that trades on 10 of 60 days gets a sixth of its working size.
  Medians move a lot between definitions (section 2, robustness table), the ranking of groups does not.
- **Positions opened before 2026-07-06 are missing** unless they were touched again. Sells, merges and redeems with no
  bought shares behind them were counted as "orphan" dollars: median 0% of a selected wallet's exits, above 10% for 5%
  of selected wallets. Long-dated holdings opened earlier and untouched are not seen at all, so long-horizon holders'
  capital is understated and their returns overstated.
- **Resolution time = Gamma `closedTime`.** It can lag the real end of risk by minutes to days (UMA liveness,
  disputes), which overstates capital for slowly resolved markets. 1.2% of the 917,365 markets touched were not
  returned by Gamma; positions there stay at work until redeemed or the window ends.
- **Splits are booked 50/50 across the two outcomes**; neg-risk CONVERSION rows are ignored.
- **Profit includes marks.** `economic_pnl` values open positions at the market mark at each half's end; a wallet
  holding a large open position can look good or bad on the mark alone.
- **user-pnl can describe a whole account** when the wallet is an account's active wallet. No sampled wallet showed a
  trade count more than 10% above its own fills, so none was dropped for this, but the check is indirect.

What the sample misses:
- **High-frequency wallets.** 578 of the 2,600 fetched (22%) had more than 15,000 activity rows from 2026-07-06 and were
  dropped from every return-based table. They are the most active market makers and bots, and in dollar terms they
  persisted more than the rest (69% vs 53%, section 5 and summary).
- **Random subsamples at every stage, for the 4 req/s budget:** 6,000 of 80,399 leaderboard wallets, 10,000 of 16,040
  tape wallets, 2,600 of 7,267 eligible wallets. The sampled shares are unbiased for the sampled pool, but cell sizes
  are small (e.g. 11 held-up "favourites" wallets, 6 crypto).
- **Leaderboards were read to 20 pages (20,000 rows) per board,** not to their end; they continue past that depth.
  Only the `overall` category was read; per-category boards were not.
- **The tape source weights wallets by how often they trade small markets.** Of the 300 random markets, 183 were
  sports, 74 crypto, 24 weather, 14 politics; 68 were crypto up/down series. Active bots in up/down markets dominate the
  tape wallets, which is why 59% of the tape wallets used had >= 60 days of history and >= 40 H1 fills (against 28%
of the leaderboard subsample).
- **Wallets that only started after 2026-10-04 or traded fewer than 40 times in H1** are outside the test by design;
  nothing here says how newer or occasional wallets do.
- **One 120-day window.** Both halves sit in the same season (US sports seasons, the US midterm run-up); a cluster that
  held up here may not in another period.
- **Multiple wallets per operator** inflate counts (section 6c); with 132 held-up wallets, one family of 5 changes a
  cluster's count noticeably.

## 9. Request patterns used

All keyless GETs, at most 4 requests a second per host (no two processes hit the same host at once, apart from a
handful of single curl latency probes while the first sample run stalled),
tenacity retries (3 attempts, 2-30 s exponential) plus up to 3 longer pauses on 429/5xx/network errors, kept-alive
connections (new TCP connects to Polymarket stalled 10-20 s on the evening of 2026-12-03), every response cached in
`cache.sqlite` (some reduced to the fields used; the reducer's name is part of the cache key). Permanent (4xx)
errors: 0. Transient retries were not counted.

| Purpose | Request |
|---|---|
| Leaderboards | `GET data-api /v2/leaderboard?time_period={day,week,month,all}&sort_by={PNL,VOLUME}&limit=1000`, then `cursor=<pagination.next_cursor>` (20 pages each) |
| Market population | `GET gamma /markets/keyset?closed=true&end_date_min=<day>&end_date_max=<day+1>&volume_num_min=1000&volume_num_max=100000&limit=100&include_tag=true`, `after_cursor=<next_cursor>`; 81 daily slices 2026-09-20..12-10, kept if `closedTime` in [2026-10-04, 2026-12-03) (3,058 pages, 298,979 rows, 235,591 markets) |
| Market tapes | `GET data-api /v2/trades?condition=<cid>&taker_only=false&limit=1000` (all fills) and `...&taker_only=true` (taker rows; a fill is the taker's when transaction hash, wallet, token and side match), cursor to the end |
| Profit curve | `GET data-api /v2/user-pnl?user=<w>&interval=max&fidelity=1d` |
| Fills, splits, merges, redeems | `GET data-api /v2/activity?user=<w>&type=TRADE,SPLIT,MERGE,REDEEM,CONVERSION&start=1783296000&end=1796255999&limit=1000`, cursor, at most 15 pages |
| Market facts | `GET gamma /markets?condition_ids=<id>&...(100 ids)&closed=true&limit=100&include_tag=true`, then `closed=false` for ids not found |
| Maker vs taker | `GET data-api /v2/trades?user=<w>&taker_only=true&start=1785888000&end=1796255999&limit=1000`, cursor |
| Check (a) | `GET data-api /v2/trades?user=<w>&condition=<cid>&taker_only=false`; `GET data-api /v2/positions?user=<w>&condition=<cid>&status=CLOSED` and `status=OPEN` |
| Check (d) | `GET data-api /v2/positions/snapshot?user=<w>&date=2026-11-15&limit=1000` (one new walk per 30 s) |

## 10. Deviations from the brief

- **Capital at work** is the mean daily peak of open cost basis, not a time-weighted average (that one is reported as
  a variant); reason in section 7. Equity from deposits/withdrawals was impossible (null for 97% of wallets).
- **Sampling for time:** leaderboards capped at 20 pages per board and `overall` category only; 6,000 random
  leaderboard wallets, 10,000 random tape wallets, 2,600 random eligible wallets got activity. Without these caps the
  run needed about 110,000 activity pages (7-8 hours at 4 req/s).
- **The 15-page activity cap** removes the 22% most active wallets from the return tables (reported separately in
  dollars).
- **"Closed in the last 60 days"** = Gamma `closedTime` in [2026-10-04, 2026-12-03); found through `endDate` slices
  2026-09-20..12-10, so a market that closed early but has an `endDate` after 2026-12-10 is missed.
- **"Trades"** = fills as counted by user-pnl `trade_count` (it equals the number of TRADE rows in `/v2/activity` and
  of rows in `/v2/trades?user=&taker_only=false`, checked on 5 wallets), not orders.
- **Selection band** uses H1 capital; the H2 return uses H2 capital, or H1 capital when H2 capital was under $10.
- **Extra baseline:** besides "all >= 40-trade wallets" (asked), the same capital band and the band minus the
  selected are reported, since the return filter's effect is only visible against wallets of the same size.

## 11. What could not be done or verified

- Account-level capital (cash + positions) for almost all wallets: the API's deposit/withdrawal fields are null.
- Whether the 578 high-frequency wallets' returns persist (only their dollar profit was measured).
- Whether lookalike wallets are one operator: on-chain funding links were not traced, by design (no linking).
- Fees inside activity cash were verified on one market only; the API's `entry_fees_usdc` ($3.08) did not equal the
  fee implied by activity cash ($16.21) on that market, and why is unknown.
- Statistical tests treat wallets as independent; operator families and shared markets make them less so.
- The snapshot check covers 8 wallets at one midnight; for 4 of them nothing was open, so it says nothing there.

## Files

Beside this file:
- **The scripts as run:** `pmc.py` (cached fetcher), `s1_sample.py`, `s2_pnl.py`, `s3_activity.py`, `slim_gamma.py`,
  `capital.py` (capital and per-market P&L rebuild), `clusters.py` (rules), `s4_counts.py`, `s4b_dollars.py`,
  `s5_analyze.py`, `s6_checks.py`, `s6b_profit_check.py`, `s7_report.py`, and the lead's `check.py`.
- **The small outputs, in `out/`:** `results_partial.json` (one record per wallet of the capital band, keyed by 6 hex
  characters; enough to recompute sections 2 to 4), `cluster_assign.json`, `checks.json`, `sample_counts.json`,
  `dollar_persistence.json`, `profit_check.json`, `markets.json` (the 300 sampled markets).

Not kept: the response cache (1.2 GB) and the raw downloads (profit curves, tapes, leaderboards, Gamma rows, the wallet
lists with full addresses). They sat in the session's temporary folder. A rerun fetches them again, which takes a few
hours at 4 requests a second, and it reproduces the samples only if the leaderboards and tapes return the same rows.
