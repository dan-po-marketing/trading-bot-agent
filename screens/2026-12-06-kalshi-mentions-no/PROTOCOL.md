# Screen 35 (2026-12-06): NO on mid-priced words in Kalshi's Mentions markets, in the first hours after listing

S = 35, screen bar t ≥ max(2, √(2 ln 35)) = 2.666, written 2.67. Every number below is in `params.json` or stated here.

## Mechanism
- **The markets.** Kalshi's "Mentions" category: will a named speaker say a given word during one event (a speech, interview, TV show, press briefing or earnings call). One event lists about 15 words (probe: median 15, p90 21); each word is one binary market. Markets open days before the event (probe: median 69 hours from a market's open to its event's end) and the "yes" words close early when said (every market in the probe has `can_close_early`).
- **Who pays.** Recreational buyers of YES: a word heard in the news feels likely to be said. Published counts, read 2026-12-06 (secondary reports; the Wall Street Journal original was not read):
  - the WSJ's analysis of more than 35,000 completed Kalshi mention markets: words priced at 50% were said about 40% of the time; a YES buyer at the first price seen lost about 11% of the money bet;
  - Action Network on Trump-word markets: 50¢ words were said 47% of the time, and every price range between 10 and 80 cents paid out less than its price;
  - Legal Sports Report: the YES premium shrank by about a quarter as the markets grew; prices of 90¢ or more and 10¢ or less were calibrated; mention volume fell by nearly 90% from February's peak; Trump mention markets have been paused since 2026-11-13.
- **The rule.** Buy NO (pay the NO ask, 1 − YES bid) on a word whose YES bid is 20-80¢ with a spread of 4¢ or less, at the first such hour 1-6 hours after the market opens, and hold to settlement.
- **The number that shows the payers stopped.** The YES midpoint at the decision minus the share of those words that were said (`who_pays.yes_mid_minus_yes_win_cents` in `results.json`). The WSJ's count implies about 10¢ at 50¢; at about 3¢ or less, the premium no longer pays the half-spread plus the fee, and the payers have stopped.
- **Why this is new.** `knowledge/strategies.md` has never tested Mentions markets: #44 (family E) bought NO on long shots (YES 2-15¢) across all Kalshi categories and found midpoints calibrated there, which matches LSR's calibrated extremes; it did not test mid-priced words, where the published premium sits. Family E closed with "revive only with a bias at the midpoint larger than the recorded spread plus fee": the published 10¢ at 50¢ is larger than a 2¢ half-spread plus Kalshi's 1.8¢ fee at 50¢, so the condition holds on published evidence, and this screen tests it. The 12-01 review's idea 1 (word base rates from transcripts, with an LLM) is a different rule and stays untested.
- **The clock.** A word's event time is not a field (the `expected_expiration_time` is a placeholder about two weeks out: probe median 331 hours after the event's end). The rule needs no event time: it decides at fixed hours after the listing, which is known when the market opens, and rule 7 handles markets that close within the fill hour.
- **Excluded.** Series whose title names Trump (paused since 2026-11-13) or a sport (sports mention markets shelved since 2026-08-14): neither can supply a forward test.
- **Sub-family.** Kalshi plus the YES premium in speech-mention markets. The last two screens were #49 (U, Kalshi in-game lag) and #50 (V, Kalshi weather long shots): different mechanisms.

## Data
- **Source.** Kalshi's public API, no key: `https://api.elections.kalshi.com/trade-api/v2`, at `rate_per_s` = 4 requests a second (Kalshi publishes 20 for the basic tier; its listing and candle routes returned HTTP 429 above about 4, LEARNINGS 2026-11-30).
- **Series.** `work/series.json.gz`, written by `probe_listing.py` on 2026-12-06 (every series: ticker, category, title, frequency, fee type, fee multiplier) and pinned by its sha256 in `params.json` (`series_file_sha256`); both commands stop with exit 2 if the file differs.
- **Markets.** For each kept series, its settled markets on both routes, `/historical/markets?series_ticker=S` and `/markets?series_ticker=S&status=settled`, with `min_close_ts` and `max_close_ts` set to the close window; fields kept: ticker, event, type, open time, close time, result, settlement value, settlement time, status and route. A market on both routes is kept once (the historical copy first). Cached per series in `work/mk/`.
- **Quotes.** Hourly candles (`period_interval` = 60) for every kept market, from one hour before its event's first open to the latest first decision hour (rule 2) of the event's markets plus 6 hours. Live-route markets: one batch request per event (`/markets/candlesticks?market_tickers=...`); a market the batch does not return, or a refused batch (HTTP 400 or 404), falls back to the per-market routes. Historical-route markets: `/historical/markets/{ticker}/candlesticks`, then the live per-market route `/series/{S}/markets/{ticker}/candlesticks`. A market refused by every route is listed as missing. Cached per event in `work/cd/`.
- **What a candle gives.** The YES bid and YES ask at the end of its hour (each side's `close`, in dollars). Hours without a change carry no candle, so the standing quote at a time is the last candle ending at or before it (rule 4).
- **Window.** Markets that opened in [`open_from`, `open_to`) = [2026-07-01, 2026-12-01) UTC and closed in [`close_from`, `close_to`) = [2026-07-01, 2026-12-06) UTC.
- **Coverage (probe, listing fields only).** Closes 2026-08-16..12-06: 502 Mentions series; 12,627 markets in 674 events, all binary, fee multiplier 1; 573 events (9,251 markets) after removing Trump series (no sports-titled series had markets in that window). Events by month of end: 83 (Aug 16-31), 157, 183, 136, 14 (Dec 1-5). By title group: earnings 133, politicians 273, other 154, press 11, Fed 2. Hours from a market's open to its event's end: p10 6.1, p25 18.9, p50 69.1, p75 330.5; 9.9% of markets' events ended within 6 hours of the open.
- **Runs.** `screen.py data` lists, then fetches, and stops itself after about 8 minutes with exit 3 until every event has its file; rerun it until exit 0. `screen.py sim` reads only the cache and writes `results.json` and `positions.json.gz`.

## Rules
1. **Universe.** Series: category `Mentions` in the pinned series file, whose title (lower case) contains none of `exclude_title_words`. Markets: settled, binary, on either route, open time in [`open_from`, `open_to`), close time in [`close_from`, `close_to`).
2. **Decision hours.** For each market, H1 is the first whole UTC hour at or after its open time + `first_decision_after_open_s` (3,600 s); H_k = H1 + (k − 1) hours for k = 1..`decision_hours` (6).
3. **Quotes.** The candles of Data, as [hour end, YES bid, YES ask] in dollars.
4. **Standing quote at time t.** The last candle whose hour ends at or before t; none if there is no such candle.
5. **A qualifying quote.** Two-sided (0 < YES bid < YES ask < 1), YES ask − YES bid ≤ `max_spread` (0.04), and `yes_bid_band` 0.20 ≤ YES bid ≤ 0.80.
6. **Decision.** Scan k = 1..6 in order. If H_k is at or after the market's close time, stop with no position (the market is closed then, which is known at H_k). The first H_k whose standing quote qualifies is the decision hour H, and the decision price is a = 1 − YES bid at H (the NO ask). No qualifying hour: no position.
7. **Fill, at F = H + `fill_delay_s` (3,600 s).**
   - If the market's close time is at or before F (it closed within the fill hour): if its result is "yes", the position counts as filled at a (it loses its whole cost); otherwise there is no position. Losses are kept and wins dropped, so this can only hurt the rule.
   - Otherwise the standing quote at F must be two-sided, with af = 1 − YES bid at F. If af > a + `fill_tolerance` (0.01) there is no position; else the fill price is q = max(a, af), the worse of the two.
8. **Size and cost.** `contracts` = 10 NO contracts at q; cost = 10 × q + the fee at q (Costs).
9. **Bank.** `bank_usd` = $500 caps the summed cost of open positions. Positions are taken in order of F, then ticker; one that would lift the open cost above $500 is skipped. A position is open from F to its market's settlement time (its close time if none).
10. **Payout.** A NO contract pays $1 if the result is "no" and $0 if "yes"; otherwise 1 − the settlement value, when one in [0, 1] is given; otherwise the position is refunded (P&L 0). P&L = 10 × payout − cost.
11. **Unit and statistics.** The unit is the event: the sum of its positions' P&L. `t` = the smallest of: the t-statistic of event sums; the same clustered by series (`c.clustered_t`); the t-statistic of ISO-week sums (the week of the event's first F). `pct_month` = total P&L ÷ $500 ÷ months × 100, with months = (`months_to` − `months_from`) ÷ `month_days` = (2026-12-01 07:00 − 2026-07-01 00:00 UTC) ÷ 30.4375 days = 5.036 (from the first possible open to the last possible fill). `usd_month` = total ÷ months. `stress_pct_month`: the same at stress costs. `pct_month_without_best`: the lowest `pct_month` after removing the best event, the best series, or the best week. `missing_share` = markets refused by every route ÷ markets in the universe.
12. **Information only, no gate.** The P&L at the NO midpoint without fee; a mirror placebo (YES at its ask at F, on normally filled positions); the YES midpoint at H minus the share said; splits by fill status, title group, NO fill price band, spread, decision hour, month, and route; the peak cost at work; positions skipped by the bank; forward power (rule Power).

## Costs
- **Primary.** The NO ask (1 − YES bid), filled at the worse of the decision hour and the fill hour (rule 7), plus Kalshi's taker fee per order: ceil(`taker_fee_rate` 0.07 × m × 10 × q × (1 − q) × 100) ÷ 100 dollars, where m is the series' fee multiplier (1 for every market in the probe; 0 or missing means no fee). At q = 0.50 that is $0.18 for 10 contracts, 1.8¢ a contract.
- **Stress.** The fill price + `stress_add` 2¢ (capped at `stress_cap` 0.99), with the fee recomputed at that price.
- No maker fills, no rebates. Capacity is not measured: hourly candles carry no sizes, and every position is 10 contracts (about $5).

## Control
- Cash: `t` tests the mean event P&L against zero.
- Information only (rule 12): the midpoint P&L without fee separates a premium from the cost of crossing; the mirror placebo (YES at its own ask on the same positions) should lose about the premium plus costs if the effect is real.

## Bar
- `gates.json`: luck `t` ≥ 2.67; stress `stress_pct_month` > 0; money `pct_month` ≥ 20.0 (+20% a month on the $500 bank, about $504 over the 5.036 months); one_bet `pct_month_without_best` ≥ 10.0 (removing the best event, series or week).
- Void: fewer than 100 events with a position (`units` < 100), or more than 5% of the universe's markets refused by every route (`missing_share` > 0.05).
- The verdict follows `VERDICT.json`; this file makes no other claim.

## Power
- **Supply.** The probe saw 573 non-Trump events closing 2026-08-16..12-06; at its August rate (83 events in 16 days) the window's first 46 days add about 240, less those with Trump or sports titles or opened before 07-01, so about 750-800 events before rules 5-7. If 25-50% of them get a position, the screen holds about 190-400 units, above the void line of 100.
- **Spread of one unit.** About 3 positions an event of about $5.2 each; one position's P&L has an sd of about $5 near 50¢, so an event's sd is about $10 if its words correlate at about 0.2.
- **What passes.** At 375 units, t ≥ 2.67 needs a mean of about 2.67 × 10 ÷ √375 ≈ $1.38 an event, about +9% a dollar staked; the money gate needs $504 on about $5,800 staked, about +8.6% a dollar. At 190 units: about +12.5% and +17% a dollar. The published premium (about 10¢ at 50¢, less a quarter for its shrinkage, less a 1-2¢ half-spread and the 1.8¢ fee) gives about +8-13% a dollar, so the screen passes only if the premium is near its published size.
- **Forward.** `results.json` reports the units a forward test needs at its stress mean and sd for t = 2.0 + 0.84 and 2.67 + 0.84 (`power_z` = 0.84); at about 2.5 events a day a 180-day stage holds about 450.
- **Estimates before the run:** P(screen passes) about 8-10%; P(a forward test passes, given a pass) about 30-40%.
