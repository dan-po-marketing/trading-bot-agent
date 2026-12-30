# Research map: where money might be, and how likely

The director keeps this file current. Every change to a probability gets one dated line in the log at the bottom, with the evidence that moved it.

**P** (redefined 2026-12-03, when stages became 21-180 days) is the director's probability that the best test the lab can start in this family now, or within about a month, ends in a first-stage pass (`lab/CHARTER.md`, "Pass"). The test is a screen or measurement where one is needed, then a forward stage as long as its power arithmetic sets. A closed family has no such test until its revive condition holds, so its P is only the chance that the condition comes true soon and a test then passes; it sits below the open families' P. It is a judgment, not a measurement. Its job is to make the choice of the next experiment explicit and comparable.

**Weeks** (redefined 2026-12-03) is the time from now to that test's first-stage verdict: a pending measurement or screen, plus the forward stage its power arithmetic needs (3 to 26 weeks; 26 where the units fill the longest stage the charter allows). A closed family shows "—": no test can start until its revive condition holds. **Tokens** is the expected share of the weekly limit while it runs. Its values are:
- **0:** compute-only.
- **low:** under 2%.
- **mid:** 2-8%.
- **high:** over 8%.

**Rank** = P ÷ weeks, over the families with a weeks number. A closed family joins the ranking only when its revive condition holds; the log says when. Tokens do not change the rank (no spend ceiling since 2026-12-01), because forward slot-time, not tokens, is the scarce resource (charter, "Budget"). The rules for choosing the next experiment are in `lab/director.md`.

**Excluded designs** (2026-11-22, Daniel's approval of an outside review, relayed by his Orchestrator session): no more single-feature taker rules on liquid crypto perpetuals or on Polymarket midpoints. Strategies 3-7, 14, 16 and 18-19 already cover them, and taker costs erased every edge they found.

**Closed kind** (2026-12-07, lead directive 6, item 1): no more screens of a taker a minute or more behind events on Polymarket or Kalshi sports, weather, mentions or politics whose edge is a price gap under 3¢, and no variants of one (other leagues, minutes or thresholds). Nine results since 12-04 gave the same answer (a fair price, a 1-2¢ gap against a 1-3¢ cost, or a gap that lived under a minute): #47 (S), #48 (T), #49 (U), #50 (V), #51 (E), #52 (W), #53 (E7, T), #54 (G), and the after-the-whistle probe (`screens/2026-12-06-pm-post-whistle/`, dropped before a freeze). A variant may come only out of a diagnosis (directive 7's addendum: one refinement round, on data the diagnosis did not read, counted in S).

## Families

| Family | What it bets on | Evidence so far | P | Weeks | Tokens | Status |
|---|---|---|---|---|---|---|
| A. Price patterns on liquid crypto | Momentum, reversal, trend, ensembles | 5 clean tests, all below costs (strategies 3-7) | 0.1% | — | 0 | exhausted: single-feature taker rules are excluded (11-22), and #7's only revive needs maker fills, which the charter no longer counts (12-01) |
| B. Exchange-event trades | Listings, delistings | Underpowered or flipped (8-9) | 0.1% | — | 0 | parked (proof): #8 needs about 1,000 events, and a 180-day stage holds about 70 |
| C. LLM judgment late in a market's life | Claude reads news better than the price | Market better (11-13). TimeSeek's own table (read 12-03, arXiv 2604.04220): Claude Opus 4.5 with web search scored a Brier skill of −0.83 against Kalshi prices the day before the close and −0.17 at 75% of the life | 0.2% | — | mid | exhausted: what is left of the idea is D's early decisions |
| D. LLM judgment early in a market's life | TimeSeek: LLMs beat prices early, lose near the close | Untested. TimeSeek's table (read 12-03): Claude Opus 4.5 with web search had a Brier skill of +0.167 against Kalshi prices at 1% of a market's life and +0.059 at 25%, on 150 markets, with no execution costs modelled. Power under 42-day stages and the spend ceiling (logs 11-19, 11-25): no forward design. Under 180-day stages and no ceiling (survey 12-03, `screens/2026-12-03-notes-map-review/`): about 28 new Polymarket question events a weekday hold a Yes/No market with a 14-150-day life and a book 6¢ wide or less (weekends a tenth of that), one bet's result has an sd of about 0.61 a dollar at 35-92¢, and with holds of about 45 days the bar's effect is about +10% a dollar at stress costs, so about 300 resolved bets are needed; a stage forecasting about 8-12 events a day holds about 350-650 if 30-50% of forecasts bet (E4's protocol, Power). New books are thin: median spread 12¢ over all new question markets. At the +20% bar (12-04): E5 needs about +21% a dollar over its 30-day stage on about 72 resolved bets; the chance to reach t ≥ 2 at exactly that effect is about 50-75% (sd 0.61-0.84; E5's protocol, Power). E4's first 17 forecasts bought 8 (47%) and its next 15 bought 3. E5's first 18 bought 2 (11%) by 12-05 16:00 UTC, against the about 31% that its plan's 3.7 bets a day need at its cap of 12 forecasts a day; at the pooled 26% (13 of 50) it holds about 60 resolved bets, so the bar needs about +27% a dollar. No bet has resolved. **Directive 9's measurement** (lead, 12-07; frozen 12-07 16:41 UTC before any price path was read; `screens/2026-12-07-llm-price-drift/`, kind `measurement`, outside S; E4 and E5 unchanged): do their forecasts predict the midpoint's move? GO if, over the first 100 forecast events (by first forecast time, complete about 12-17 06:03 UTC), the slope of the 7-day move on the forecast's gap from the midpoint has t ≥ 2.0 by event, and on gaps of 6¢ or more the mean move toward the forecast at 3 or 7 days exceeds the round-trip spread. First interim reading (12-07 16:41, information only): 62 events, none with 7 days of path yet. At 1 day (51 events) the slope was 0.23 (t 1.32); on gaps of 6¢ or more (26 events) the midpoint moved +1.07¢ toward the forecast against a 3.16¢ spread. At 3 days (17 events) the slope was 0.07 (t 0.33). 46 of the 62 forecasts led to no bet: 44 had no edge of 6¢ inside the 35-92¢ band, 2 missed because the price had moved. **Weekly review 12-13:** E5 has 10 bets ($50.28 staked) in 8 days, about 1.2 a day against the plan's 3.7, so its 30-day stage stakes about $175 and the +20% bar ($80) needs about +45% a dollar; its first 18 resolved forecast events scored a Brier 0.016 worse than the midpoint (t 0.69). E4: 39 bets, 1 resolved. **Weekly review 12-20:** directive 9's measurement was NO-GO (#65: slope t 1.88 at 7 days; at 3 days the midpoint moved about a third of the way toward the forecast, t 2.31). E5 at day 15 of 30: +$8.60 (+2.15% on $400, stress +$6.97), 19 bets, 5 resolved, t 0.05; on 61 resolved forecast events its Brier was 0.0065 worse than the midpoint (t 0.46). Its $70.25 open at a 55.6¢ mean fill pays about +$56 if every one wins, so the $80 bar needs nearly every open and new bet to win. E4 at day 16: −1.03%, 58 bets, 4 resolved. **Weekly review 12-27:** E5 at day 22 of 30: +$16.27 (+4.07% on $400, stress +$14.21), 23 bets, 17 resolved, t 0.83, Brier 0.0117 worse than the midpoint on 102 events (t 0.95); its 6 open $5 bets pay about +$27 if all win, so about $43 against the $80 bar, and new bets must end by about 12-31 (3-day end buffer). E4 at day 23: +0.39%, 65 bets, 6 resolved, t 0.73 | 0.2% | 23 | high | live, two tests. E4 registered 12-03 14:19 (`experiments/E4-llm-early/`, 180-day stage, Claude Opus 5.5 with web search, $5 a bet, frozen +5% bar: a result under +20% a month is "real, too small"; +20% would need about +40% a dollar). E5, its short-hold twin (`experiments/E5-llm-short/`: E4's code and rule for questions ending 1-13 days after the tick, $400 bank), registered 12-04 14:51 with a 30-day deadline stage to 2027-01-03 and the +20% bar ($80). Weeks 2 (12-20): E5's verdict (2027-01-03). Weeks 23 (12-27): E5 can reach its $80 bar only if every open bet wins and about four new ones bought near 35¢ all win by 01-03, so the test that can still pass is E4 (verdict 2027-06-01) |
| E. Mechanical prediction-market biases | Favourite/longshot, "nothing happens", YES premium | Check A soft no (14). E2's rule dev-dead (16): 90-98¢ favourites in the last 48 h won 89.3% at a 93.1% midpoint, −5.4%/$ (t −10), sports worst. Weather long shots (19): overpriced by about 1¢ at midpoints, less than the 2¢ a taker pays, −1.3%/$; repeated over 81 days as screen 26's control, −1.1%/$ (t −4.4). Kalshi sports favourites at a real 90-98¢ ask (21): break-even, +0.27%/$ (t 0.21). Polymarket sports favourites at a real 90-98¢ ask before the game (28): +1.3%/$ (t 0.94) on 400 games in 14 days, underpowered; +4.6%/$ at the bare midpoint (t 3.16), so #16's sports loss was probably an artifact of its method. Its replication (29) on 3,065 games over 100 days: −0.69%/$ (t −1.55), +2.1% at the bare midpoint (t 4.5). Heavy favourites are about 2¢ cheap at the midpoint, and a taker pays about 2¢ above it; screen 32 saw the same on 3,206 games (10-01..11-23): +2.8%/$ at the midpoint (t 5.57), +0.2% for a taker. "Nothing happens" (30): void, 241 positions against 300 needed; information only, −8.9%/$ (t −2.06 by event), NO about 3¢ overpriced at the midpoint, and only about 2.4 qualifying positions a day. The YES premium on Kalshi (44), the first screen there since Kalshi became a charter venue: NO at the real ask on 54,438 cheap-YES markets (85-98¢, 16,644 events, 23 days, all categories but crypto, financials, commodities and parlays) −2.1%/$ (t −10.5); at the midpoint +0.1% (t 0.6), so no premium before costs either. Mid-priced words in Kalshi's "Mentions" markets (51, 12-06, E's revive test on the WSJ's and Action Network's published counts): NO bought 1-6 hours after listing at the next hour's ask, 1,702 positions on 416 events (07-01..11-30), −7.52%/$ (t −2.82), −25.89% a month on $500; at the fill hour's midpoint +$433.60 (t 1.39). Information after the verdict: over all 2,779 decisions the YES midpoint exceeded the share of words said by 4.20¢ (t 3.50), +9.81¢ in July (t 5.32) and −2.50¢ and −4.28¢ in October and November; the one-hour fill test skipped the decisions whose NO price rose (premium +15.14¢) and kept those whose YES rose (−0.73¢). **The tick floor on Kalshi's hourly crypto ladders (62, 12-09, screen 45, E's revive test):** the near-certain side of a strike that the Binance perp put 4σ or more from losing, bought at 95-99¢ in the last 30 minutes (60 days, 10-09..12-07): FAIL (luck t 1.03 < 2.76; money 9.78 < 20; one_bet 4.33 < 10; stress +0.68 passed), class `no_answer`. 554 positions on 53 dates won 551: +0.49¢ a contract after costs, +9.78% a month on $280 (+$27.38 a month); at the fill minute's midpoint +3.65¢ (the half quote took 3.05¢). Three one-hour jumps (BTC on 11-05, BTC and XRP in one hour on 11-27) took $58.71; the perp moved 4σ or more toward a loss on 0.90% of positions, against the normal law's 0.003%. Near-certain sides were offered at 95-99¢ in 0.53% of near-certain minutes through 12-05, and in 16-20% on 12-06..07. **Draw aversion in Kalshi soccer (#71, 12-20, screen 50, a new sub-family):** the Tie bought at the next minute's ask (15-45¢, quote ≤ 4¢ wide) about an hour before kickoff in 142 soccer series: FAIL on all four gates (luck t -4.61 < 2.80; stress -81.99 <= 0; money -51.79 < 20; one_bet -54.13 < 10), class `costs`. 12,051 positions on 236 dates (2026-04-19..12-19) won 25.259% at a 25.688¢ mean fill: −6.56% a dollar, −51.79% a month on $400 (−$207.17 a month); +0.193¢ a contract at the fill minute's midpoint (t 0.49); over 14,642 quoted games the draw rate beat the Tie midpoint by only +0.085¢ (t 0.24). **The preference for the over in Kalshi game totals (#72, 12-20, screen 51, a new sub-family):** the NO of the "Over X" line nearest 50¢ bought at the next minute's NO ask about an hour before the start in 117 whole-game total series (basketball, hockey, football, soccer): FAIL on all four gates (luck t -4.48 < 2.81; stress -372.76 <= 0; money -265.58 < 20; one_bet -285.70 < 10), class `no_signal`. 7,007 positions on 53 dates (10-27..12-18) won 49.508% at a 50.439¢ mean fill: −4.74% a dollar, −265.58% a month on $750 (−$1,991.84 a month); −0.041¢ a contract at the fill minute's midpoint (t −0.07); the over at its ask on the same positions −2.39¢ (t −4.03); over 8,943 quoted lines the under beat its midpoint by only +0.368¢ (t 0.70). **Touch pricing on Polymarket's weekly stock "hit" ladders (#74, 12-29, screen 53, a new sub-family, on the lab's `pm-stock-hit` record):** a driftless barrier model from the last 20 daily returns against the recorded ask, the side it beat by ≥ 8¢ after the fee bought at the market's next recorded book, 10:00-15:30 ET, weeks 11-30..12-21: FAIL on all four gates (luck t -6.88 < 2.82; stress -268.44 <= 0; money -244.71 < 20; one_bet -264.71 < 10), class `no_signal`. 166 positions in 64 stock-week events: −$971.94 (−67.5% a dollar), −244.71% a month on $600 (−$1,468.27 a month); YES buys won 18 of 157 at a 14.5¢ mean fill where the model said 41.2%. Touches were rarer than the model and the midpoint said; where the model agreed within 8¢, YES finished 2.88¢ below its midpoint (1,670 market-days, rows not independent) | 0.2% | — | 0 | closed (costs), 12-03, and again 12-06 (#51, class `costs`): the one bias the lab measured is real at the midpoint (heavy sports favourites about 2¢ cheap, #28, #29, #32; weather long shots about 1¢ dear, #19, #26), and a taker pays about 2¢ to cross (#29, #44); Kalshi's midpoints were calibrated (#44); "nothing happens" was too rare and leaned against the idea (#30). Revive only with a bias at the midpoint larger than the recorded spread plus fee. #51 found one in Kalshi's mention markets in July 2026, and it was gone by October-November: that line revives only on events after 12-06, with fills within a minute and a premium of about 6¢ or more at the decision midpoint. The tick-floor sub-family (#62) is parked (`no_answer`), 12-09: it beat the half quote and the fee (+0.49¢ a contract) but within luck, on 6.5 positions a date until 12-06; revive only on ≥ 30 dates with a position from 12-08, if the floor's offers stay about as frequent as on 12-06..07. The draw-aversion sub-family (#71) closed (`costs`), 12-20: Kalshi's soccer Tie midpoint was fair; revive only with the draw ≥ 3¢ above the Tie midpoint on ≥ 3,000 unread games in a league group fixed before the data. The over-preference sub-family (#72) closed (`no_signal`), 12-20: Kalshi's totals midpoint on the line nearest even was fair in every sport; revive only with the under ≥ 3¢ above its midpoint on ≥ 3,000 unread games in a sport group fixed before the data. The touch-pricing sub-family (#74) closed (`no_signal`), 12-29: revive only with a frozen NO rule on weeks from 12-28, with YES ≥ 3¢ above its outcome rate at the midpoint on ≥ 30 stock-week events in ≥ 3 weeks |
| F. Locked arbitrage inside one venue | Mispriced baskets and ladders; outcomes already settled by public data | Check B: NO (15; in 7 days no NO basket or date ladder held 10+ minutes). Settlement lag dev-dead twice. #27: a maker quoting every 6 h on temperature buckets the airport had ruled out made +1.5% a month on $1,000. #33: a bot buying one minute after the public feed published each report made +0.73% a month (all fills won). Takers paid 95¢ on average before publication, and NO traded at 99.8-99.9¢ from the first minute after it. A dispute discount (buy the likely winner after a resolution is disputed; probes 11-28, no screen): 4.7 disputed events a day, mostly side markets of single games with a median lifetime volume of $58, so a stage could see only about 8.5% a dollar. Linked contracts on Kalshi (45, the 12-01 review's last F candidate): void; over 350,362 ladder event-hours (8,237 events, 11-24..11-30) one nested pair was crossed net of one-contract taker fees at an hourly close, and it was gone an hour later (0 fills); with fees not rounded, 7 signals and 2 fills (+0.44% a month); 85% of valid quotes were 2¢ wide or wider. **Screen 47 (#64), void** (verdict 12-16 01:24 UTC, class `no_answer`; `screens/2026-12-10-kalshi-15m-ties/`): Kalshi's 15-minute "at least" windows on 19 non-crypto series settle a window with no new data on the last value, so a tie pays YES; YES bought after two ties in a row. The references did not stand still: of 60,875 windows (10-11..12-09) 1.17% tied, 19 followed two ties (none on WTI or natural gas, listed through CME's daily break), and 2 of those 19 tied. 19 positions on 16 dates (void line 30) made +7.79% a month on $100 (+$7.79 a month), t 0.39 | 0.1% | — | 0 | closed (small): settlement lag is real but too small for the lab (#27 +1.50%, #33 +0.73% a month); locked gaps between linked contracts lasted under 10 minutes on Polymarket (#15) and almost never appeared at Kalshi's hourly quotes (#45). Revive only with a process that acts within seconds of a mispricing, which the lab cannot run |
| G. Cross-venue prediction markets | Gaps between two venues on one event: Polymarket vs Kalshi, or vs Binance Wallet's prediction markets | New route (11-28, `screens/2026-11-28-slot-probes/`): Binance Wallet has offered prediction markets since 2026-04 through Predict.fun (BNB Chain), whose markets carry Polymarket's condition ids, and since 05-25 Event Rush (42.space bonding curves). That is a pair of venues open to Daniel, but Predict.fun's API answers 401 without a key (hard rule 2), its order book is off-chain, and its TVL is $8.4M against Polymarket's $318M; 42.space shows no public API or volume. The locked pair needs a Kalshi account (US only). The one leg Daniel could trade, a Polymarket bid set by Kalshi's bid, is void (38): over 3,639 games in six US leagues (09-29..11-24), 395 college games had Polymarket's midpoint ≥ 2¢ under Kalshi's bid, and there it returned +13.4% a dollar (t 8.72; games never flagged +0.6%), but a bid 1¢ under Kalshi's bid filled in 1.3% of hours (14 positions), and only 15 of the 395 games traded at all in the next hour. Live on 11-27, Polymarket's best ask sat above Kalshi's bid on 52 of 54 heavy favourites (median +3¢), never 1¢ below. Pro leagues never flagged. **Screen 37 (#54), void** (verdict 12-07 08:55 UTC, class `no_answer`; `screens/2026-12-07-pm-kalshi-ingame-lock/`): the locked pair itself during games, the lab's Polymarket game record (12-04 21:00 to 12-07 04:34 UTC) against Kalshi's 1-minute candles. 211 games were matched, with 28,912 quoted game-minutes. 672 crosses cleared both fees by ≥ 0.5¢ a pair in 162 games (2.3% of the minutes; men's college basketball 495). Only 4.9% were still crossed at the next minute. 3 games filled against a void line of 30: +$19.71 on $500, $16.78 of it from one fill with no Kalshi trade at or under its price within a minute. The venues named the same winner in 211 of 211 games. **Screen 48 (#69), void** (verdict 12-20 00:50 UTC, class `no_answer`; `screens/2026-12-19-kalshi-book-line/`): Kalshi game markets against DraftKings' closing line 3 minutes before tip-off. Only 6 of 1,997 games offered a team ≥ 3¢ after the fee below the line (4 positions against a void line of 30), and the line forecast no better than Kalshi's pre-game midpoint (Brier +0.00027, t 1.03) | 0.1% | — | 0 | closed (costs): before the game the gap lives in wide Polymarket books nobody trades (#38). During games it clears both fees in 2.3% of minutes and is gone within a minute 95% of the time (#54), like F's locked gaps (#15, #45). Kalshi is a charter venue since 11-30, so the pair is not blocked by venue. Revive only with a process that acts within seconds of a cross, which the lab cannot run, or if crosses after both fees last to the next recorded minute in ≥ 30 games of record no screen has read: here 3 of 211 in 2.2 days, about 22 days of record at that rate. The Binance Wallet pair is blocked (data): Predict.fun's prices need an API key |
| H. Crypto carry (funding premium) | Leveraged longs pay shorts; collect it delta-neutral | E1 killed 2026-11-26 by its falsifier at forward day 7 (strategy 31): funding $0.31 against fees $3.28, net −0.29% (stress −0.55%); the hold-everything control −0.44%, t 1.08 against it. Its 75-day replay: −3.8%, funding $9.14 against fees $47.25. Binance paid what OKX paid on E1's 25 coins (5.1% vs 4.7% a year, Sep-Oct 2026; E1's rule 7.8% vs 7.4% gross); of 761 Binance perps, 3 averaged ≥ 90% a year in October, none both hedgeable and liquid. On 11-28 E1's 25 coins paid a median 1.7% a year over 30 days on OKX, none ≥ 50% (`screens/2026-11-28-slot-probes/`). The bar needs about 90% APR on notional | 0.2% | — | 0 | closed (costs): E1 dead, and its verdict holds for Binance at current funding. Revive only when hedgeable liquid coins pay near 90% a year for weeks (a median 1.7% a year on 11-28) |
| I. Cross-exchange funding spreads | The same asset pays different funding on two venues; collect the difference with no market exposure | Dev checks 2026-11-18 on OKX, Gate, Hyperliquid (`screens/2026-11-18-director-dev/`): mean absolute gap about 6% a year, a top-5 pair book −2.3% a month. Screen 36 on Daniel's venues, Polymarket Perps against Binance (81 pairs, 109 days): the trailing 7-day spread averaged 10.6% a year in absolute value and reached 25% on 11% of pair-days, but a book of the 5 largest made +0.48% a month (t 0.61), stress −1.4%: spreads fade within days. Walt's venue, Lighter, against Binance (snapshot 11-28): on 47 perps with ≥ $1M daily volume the gap's median was 3.5% a year (90th percentile 20%), 3 at ≥ 30%; Lighter's coin funding sits at its floor (10.5% a year) | 0.1% | — | 0 | closed (costs): spreads fade within days on four venues, and a snapshot of Walt's venue shows the same small gaps. Revive only if spreads between venues hold for weeks at ≥ 30% a year |
| J. Volatility risk premium | Implied volatility above realized; sell delta-hedged crypto options | 1-day BTC straddles dev-dead (17): 1-day IV 37.6% against 41.0% realized over a year, −0.27% of notional a day. Longer tenors give too few units for a 42-day stage. Of Daniel's venues only Binance lists options (BTC, ETH, BNB, SOL, XRP, DOGE, gold, silver); runners cannot see them (archive ends 2023-10-23, API 451), and the Mac fetcher records them from 11-28 23:00. Level check 11-29 (`screens/2026-11-29-binance-options-level/`, 15 hourly records): the at-the-money bid sat below 30-day realized volatility on BTC (46.6% vs 56.4%), ETH (62.1 vs 68.5), BNB (37.2 vs 53.5), SOL (58.8 vs 72.2) and DOGE's weekly (68.7 vs 71.0), and 4 points above it on XRP's weekly; Binance's marks matched Deribit's trades (BTC +2.0 points, ETH −0.3); gold and silver had no real bids. Binance also lists a UVXY perp (from 2026-06-11, the 11-22 snapshot): a short there collects the VIX futures' roll without options, but one position held is one unit a day, and a stage of at most 180 days (about 124 US trading days) confirms only a daily Sharpe of at least 2.84 ÷ √124 ≈ 0.26, about 4 a year (log 12-10) | 0.1% | — | 0 | closed (no signal): a seller on Binance gets no premium at today's prices, as on Deribit over a year (#17), and a 42-day stage of daily units needs about 9 points after costs. Revive only if Binance's 1-day bids sit ≥ 9 points above realized for weeks; the Mac record (every 6 h) shows it |
| K. Liquidity provision and rewards | Maker spread and rewards on prediction markets | Three maker screens dev-dead, all from adverse selection. Kalshi sports favourite side (20): −3.2%/$ (t −1.64). Polymarket weather long shots (26): 7,140 trade-through fills, −0.17%/$ (t −0.47), while buckets that never filled carried the whole long-shot premium (+2.8%/$ at the midpoint). Polymarket heavy sports favourites before the game (32): 1,336 fills, +1.21%/$ (t 1.56), stress −0.42%; a taker on the same games +0.2%; games that never filled +3.7%/$ at the midpoint, filled ones +1.5%. Polymarket paper fills are now honest (Data API v2 maker rows); its liquidity rewards are paid on quotes sampled every minute, which a lab ticking every 2-10 h cannot simulate | 0.1% | — | 0 | closed (costs), 12-03: adverse selection took the premium in every maker screen (#20, #26, #32, and Q's #42-43); a slow maker keeps about 1% a dollar at most. Since 12-01 the charter counts no resting order assumed filled and prices every paper fill at a quote that could be traded, so no K design can be registered. Revive only if both change: a charter rule for maker fills and minute-level quoting |
| L. Following skilled wallets | Polymarket wallets with persistent profit; follow their new positions after a delay | Two screens dev-dead. L1 (25): copying the 50 most consistent Jul-Sep wallets 1 h later at the taker's price lost −14.5% a dollar (t −4.3), worse than 50 random wallets (−7.2%); their edge sits in the price they get. L2 (34): the 50 wallets whose buys a 2-minute follower would have profited from in Aug-Sep (+32.5% a dollar in-sample) lost −3.1% a dollar copied in Oct-Nov (t −3.76, 14,299 copies), the same as random wallets (−2.9%). Later copies paid more (1 minute −2.2%, 10 minutes −4.4%): buys lead the price for minutes, by less than a follower's costs. Data API v2 serves wallet trades keyless from US runners, 4-14 s behind live. L3 (39), the insider signature (a wallet under a week old betting ≥ $1,000 in a short-dated market outside sports): void, 682 copies in only 67 events in 48 days, 77% of them on elections; +2.7% a dollar (t 0.13), −12.8% without the best event; established wallets −4.9% | 0.1% | — | 0 | parked: two screens dev-dead (25, 34) and one void (39); picked wallets copied no better than random ones, and fresh wallets' large bets fall in too few events for a stage |
| M. LLM reading of company news | Headline or filing tone predicts the next days' stock move | News screens dev-dead (22, 23). Blind predictions (23): Claude's 26 predicted drops fell ≥ 2% as often as random times (11.5% vs 12%), shorts −2.2%. Bursts (22): 454 headline stories on 161 names with Binance or Walt perpetuals; Claude's 21 shorts +0.3% net (t 0.2), forecast vs realized Spearman 0.05; shorting every story Claude called bad lost −0.8% (exploratory). Filings route: Walt names carry no bad items (log 11-22) | 0.2% | — | mid | exhausted for headlines on perp-listed names. The end test's Models condition is not met here (12-03, observer): 22-24 bet on 21-26 headlines each, with no power for the bar's effect; a test with power needs thousands of forecasts, which only a replay that can call a model could reach |
| N. Equity calendar and structural anomalies | Turn of month, overnight drift, index rebalancing; weekend closures (Binance stock perps trade 24/7 while US stocks are shut) | Weekend fade dev-dead (35): 24 weekends of 136 US stock perps, +4.86% a month on $1,000 but t 1.00 (bar 2.43), halves +16.4% and −6.6% a month; slope of the Monday move on the weekend move −0.48 (t −1.48); ranking on weekend moves carried a beta bet (corr −0.51 with the SPY perp). At a per-weekend Sharpe of 0.20, t ≥ 2 needs about 100 weekends, and a 42-day stage holds 6. Weekend convergence across venues (37): void, because Polymarket Perps and Binance priced the same stock within 0.12% on average at Sunday 19:00 UTC (267 name-weekends); only 4 gaps reached 0.6%, all on thin names, and all 4 lost. Turn of month and overnight drift: known, small, mostly arbitraged | 0.1% | — | 0 | closed (costs), 12-04, by arithmetic (lead directive 2): the ceiling is under +5% a month. The weekend fade made +4.86% a month on $1,000 at about 3× ($1,500 a side; #35, t 1.00), and the published overnight drift of stock indices, a few hundredths of a percent a night, is under #35's 0.2% round trip. The lead cancelled the overnight stock-perp screen. Revive only with a measured calendar edge above +5% a month after #35's costs |
| O. Weather markets vs public forecasts | Polymarket daily-temperature buckets priced by retail traders; a public model forecast (ECMWF/GFS) prices them better 1-2 days ahead | Dev-dead (18): over 2,115 city-days the market's prices scored far better than a calibrated ECMWF forecast (log score −1.24 vs −1.75, t −27.5); the rule lost −15.9%/$. Midpoints calibrated within about 1¢ in every band (19) | 0.1% | — | 0 | parked (no signal) |
| P. Token unlocks (scheduled supply) | Insiders and private-sale investors receive vested tokens on contractual dates and sell or hedge before; short the token against its peers before the date | Dev-dead (40): 437 insider and private-sale cliffs of ≥ 1% of scheduled supply on 61 Binance-perp tokens (unlock dates 2025-01..2026-10). A 14-day short against an equal-weight basket of the other unlock-schedule tokens made +0.64% an event (t 0.65), +2.5% a month on $1,000. The tokens fell 4.0% in the run-up, but their peers fell 2.7% in the same weeks, and the two weeks after the unlock made the same +0.64%. About 20 events a month pass the rules, 27 in a 42-day stage | 0.1% | — | 0 | closed (no signal): no run-up pressure beyond the peers' drift, and a stage could see only about 11% an event |
| Q. Stale stock binaries outside exchange hours | Polymarket's daily "Up or Down" markets on stocks and ETFs (resolved on the close against the previous close, listed about 32 h ahead) trade while the exchange is shut; 24/7 stock perps show the overnight move first, and the quotes lag it | Screen 25 (41), dev-dead on the luck gate alone: buying the side a Binance perp's move since the close favoured, when its probability beat the evidenced ask by ≥ 8¢, made +25.2% a dollar on 186 positions (t 2.38 by date, bar 2.54), stress +21.8%, +14.8% a month on $1,000. The model beat the midpoint at 15,989 decision times (Brier t 3.54 by date; ETFs t 4.3), and in every month. Exploratory: the taker rule made +36.5% a dollar in April-August and −5.7% in September-November, while a fill at the midpoint + 1¢ stayed positive every month; the median taker buy that set an ask was $6.68; about 1.1 positions a day. Screen 26 (42), the revive, dev-dead: an hourly bid at the favoured side's midpoint (17:00-09:00 ET), filled by trade-through, on 2,815 markets (adding SPX, NDX and RUT through the SPY, QQQ and IWM perps): 721 fills on 467 markets, +2.2% a dollar (t 0.22), +4.1% a month; at the first quote's price, markets never filled +46.6% a dollar, filled ones +19.6%; a coin-flip-side maker lost −8.8% (t −3.45), so the takers in these books are informed. A 42-day stage holds about 28 dates and needs a per-date Sharpe of about 0.54; the unexecutable midpoint version showed 0.43. Screen 27 (43), the last revive, dev-dead on luck alone: the same bids, cancelled at the first minute the perp model's edge fell below 8¢, made +10.7% a dollar (t 0.84 by date), +11.4% a month on $1,000, against +1.8% without cancels; per-date Sharpe 0.074 (projected t 0.35 in a 42-day stage); September-November −10.4% a dollar. **Screen 41 (#58), a second sub-family, dev-dead on luck, stress, money and one_bet** (verdict 12-07 23:14 UTC, class `costs`; `screens/2026-12-07-kalshi-ladder-lag/`, kind (b)): Kalshi's hourly crypto and metal ladders (10 series, 12,555 events closing 10-08..12-06) against the Binance perps; the side that the perp's move since the ladder's own midpoint 5 minutes earlier favoured by ≥ 8¢, at the next minute's quote: 5,474 positions won 35.40% at 35.16¢, −1.12¢ a contract after costs, −310.17% a month on $250 (−$775.43 a month). Before costs, at the fill minute's midpoint, +2.10¢ (t 3.08 by date); the half quote (1.85¢ of a 3.71¢ quote) and the fee (1.36¢) took more. The midpoint moved +1.81¢ toward the position in the next 5 minutes (t 7.84): the ladders' midpoints lag the perp, their asks do not. **Screen 42 (#59), a third sub-family, dev-dead on luck, stress, money and one_bet** (verdict 12-08 04:49 UTC, class `no_signal`; `screens/2026-12-08-stock-perp-gap/`, kind (b)): Binance's TradFi perps against their own stock during US hours (180 symbols, 2026-06..11). The perp's cheap side was bought when the 1-minute premium index stood 0.30% beyond zero at two closes and beyond its trailing median, at the taker VWAP a minute later. Only 0.12% of decision minutes held such a gap. 310 positions on 81 dates made −0.213% a position after costs (t −3.64) and −0.013% before: −2.06% a month on $1,000 (−$20.55 a month). The premium closed +0.305% a position, but the perp's own price moved only +0.024% of it; the gap was closed from the stock's side or by the book refilling. **Screen 44 (#61), a fourth sub-family, VOID: units 17 < 30** (verdict 12-08 16:39 UTC, class `no_answer`; `screens/2026-12-08-letf-perp-gap/`, kind (b)): six Binance leveraged-ETF perps (TQQQ, SQQQ, TZA, TSLL, NVDL, MSTU) against L times their underlying's perp while the US exchange is shut, 98 nights 07-13..11-27. A stray beyond 0.2% × (1 + abs(L)) at two closes held in 1.03% of decision minutes; 3,032 of the 3,081 sized signals were too thin for $100. 38 positions on 17 nights made +0.584% a position before costs (36 of 38 won) and +0.167% after (t 1.62 by night): +0.82% a month on $1,200 (+$9.86 a month), stress −0.48%. The strays did close (+0.59% a position, the leveraged perp's own price most of it): the gap is real, the night flow is too small. **Screen 46 (#63), a fifth sub-family, dev-dead on luck, stress, money and one_bet** (verdict 12-09 10:39 UTC, class `costs`; `screens/2026-12-09-kalshi-15m-floor/`, kind (b)): Kalshi's 15-minute coin race (`KXCRYPTOLEAD15M`: of BTC, ETH, SOL, XRP and HYPE, the coin with the highest 15-minute return pays $1; 5,392 events closing 10-12..12-07) against a five-coin model from the Binance perps (moves since the start plus the 240-minute covariance), buying a side the model beat by ≥ 5¢ after the fee at the next minute's quote: 2,551 positions on 57 dates won 33.63% at a 35.14¢ mean fill (the model said 49.58%), −2.77¢ a contract after costs, −754.99% a month on $100 (−$754.99 a month), t −2.97. Before costs, at the fill minute's midpoint, +$896.40 (t 1.92 by date); the half quote took $1,623.40 and fees $647.67. No variance neglect: at the first minute the midpoints matched the share won by coin within 0.65¢ (HYPE 30.83¢ against 31.48% won, BTC 18.17¢ against 18.68%) and forecast better than the model (Brier t 3.88 by date). The midpoint moved +1.43¢ toward the position in the 3 minutes after the fill (t 3.88): the same small lag as #58, behind asks that sum to about $1.21. **Weekly review 12-13:** E6 is +$62.17 (+12.43% on $500) after 5 of its 18 target days, with fills on 2 of them (5 positions; +$87.45 S&P 500, −$25.27 NVDA), t 0.13; at 40% of days with a fill the stage holds about 7 dated units, and #41's per-date Sharpe (t 2.38 on 100 dates, about 0.24) gives an expected t of about 0.6 on 7 | 0.2% | — | 0 | **closed (no signal), 12-19** (log 12-19 18:10): E6 (#68) was killed on verified futility at day 14. It lost −$584.64 on its $500 bank (−116.93%), and 2 of its 15 positions won (t −1.26). On the model's own picks the decision midpoint forecast better than the model (Brier +0.052, t 2.27). Both book measurements were NO-GO on flow (#66, #67). The other four sub-families are closed or parked (#58, #59, #61, #63). Revive only with a new mechanism: on recorded quotes, the overnight perp model no longer beats the quotes, so no variant of #41 is designed. #61's own revive (30 new nights with 24 times the flow) stays separate. Before E6: **live: E6 registered 12-05 15:59 UTC** (lead directive 3, item 2; p 0.04): the wide measurement's forward rule unchanged, reading the recorded books from its registration on, a stage to 2027-01-03 at the +20% bar, power unknown until the measurements report (allowed for a deadline stage). `experiments/E6-pm-updown-forward/` (bank $500 = the cap on a target day's stakes; 18 target days, 12-07..12-31; t by date; no recorded book was opened to build or register it); the measurements stay frozen and a NO-GO does not stop it. The recorder held 93.75% of the 24 hours to 12-05 15:57 UTC. Weeks 23 → 4 (12-04): its verdict comes about 2027-01-03. **Second, wider measurement** (lead directive 2; frozen 12-03 about 23:50 UTC, before any book was read; `screens/2026-12-03-stock-binaries-wide/`): 20 tickers (the 17 plus SPX, NDX and RUT through the SPY, QQQ and IWM perps), a decision every 30 minutes from C + 1 h to 09:25 ET, a stake of the dollars within 1¢ of the best ask ($5-100); GO if the stage's power ratio (the first measurement's arithmetic on the filled stakes) is ≥ 1 and the money ceiling at screen 25's edge is ≥ +5% a month on the bank (the largest day's filled stake), over the first 10 qualifying days from D 12-07 (about 12-18). P 4% (12-04): two shots make a GO about 35-40%, then a pass about 10%. **First measurement** (12-02, lead directive): #41's taker rule at the recorded ask (`screens/2026-12-02-stock-binaries-book/`, frozen before any book was read). GO if it fills ≥ 2.80 times a trading day over the first 10 trading days from D 12-03 with ≥ 90% of decision times recorded (window ends about 12-16); GO builds the experiment with the rule unchanged, NO-GO closes #41's branch (costs). The maker variants (#42, #43) stay closed. P 3% (12-03): GO about 30%, then a pass about 10%, because the taker version lost from September (−5.7% a dollar on 50 positions) while the midpoint lag held. Weeks: 2 to the verdict, then about 21 to fill a stage of 300 positions at 2.8 a trading day |
| R. Published numbers against Kalshi's quotes | Kalshi series that settle on a number published on a schedule. (1) Weekly series whose outcome is a sum or level over the week, part of which public data have already published (lead directive 12-01): the price against the published part, with no model. (2, 12-08) Daily ladders on a published index: the index's own trend against the ladder | Archive (probe 12-02, counts only): of 376 weekly series outside sports, 40 hold ≥ 40 settled weeks, among them TSA check-ins (`KXTSAW`, 281 weeks since 2021-07), the RCP approval rating (266; RealClearPolling answers 403), the AAA gas price (147; AAA shows only today's average), NYC subway riders (47, ended 2025-08) and Trump's Truth Social posts (42). Screen 30 (46), dev-dead on all four gates: on `KXTSAW` (211 included weeks, 2021-07..2026-11), a rule built from the days tsa.gov had published (by 9 a.m. the next weekday, checked on 20 Wayback snapshots) plus the same weekdays a year earlier bought the side it beat by ≥ 8¢ at the next hour's ask: 448 positions in 199 weeks won 30.6% at 29.0¢, +1.8% a dollar (t 0.28), +0.47% a month on $200, stress −1.31%. Kalshi's standing midpoint forecast the week better than the rule (Brier +0.026 for the rule, t 2.59 by week; Friday 0.096 vs 0.065), and its quotes were a median 1 hour old. Screen 43 (#60, 12-08), dev-dead on all four gates, class `costs`: on `KXAAAGASD` (Kalshi's daily ladder on AAA's national gas average, 221 eligible dates 2026-05-01..12-07), the last published value plus the 7-day mean daily change, with the last 42 forecast errors as its distribution, bought the side it beat by ≥ 8¢ at the next minute's quote: 220 positions won 15.9% at a 17.03¢ mean fill, −2.02¢ a contract after costs, −61.17% a month on $20 (−$12.23 a month); +0.76¢ before costs (t 0.32), the same total as the no-trend placebo. The index trends (`trend_corr` 0.64), but the ladder prices the trend (`price_trend_slope` 0.81) and more: its implied median an hour after AAA's number was off by 0.89¢ RMSE, the trend forecast by 1.62¢ | 0.1% | — | 0 | closed (no signal), 12-03: Kalshi's TSA quotes already carry the published days and more. 12-08: the daily gas ladder also prices the index's trend and more (#60, `costs`), so the second sub-family closed in its run. The other long series lack a keyless history of their source or settle on chart rankings. Revive only if a published-part rule beats Kalshi's standing midpoint on some weekly series, a forecast of a daily index beats the ladder's own implied median by more than the half quote and the fee (#60: about 2.8¢ a contract), or a series' quotes stand still for a day or more after its publications |
| S. Long-horizon compression | Political questions weeks from their end priced too close to 50¢ (Le 2026: calibration slope 1.31): the favourite is cheap because long-shot buyers pay for a change in the news and few sellers tie up money for weeks | Check A (14) found Polymarket political favourites dear 1-7 days before the end (won 80.1% at 81.3%). Screen 31 (47), dev-dead on all four gates: on Kalshi's Politics and Elections series (5,397 series, 1,950 events with expected expirations 2025-01..2026-11), the side at 60-85¢ two weeks before the expected end, filled at the next hour's ask: 253 positions won 77.0% at a 75.3¢ mean fill (+1.6¢), +0.44% a dollar (t 0.12), +0.45% a month on $80 (+$0.36 a month), stress −2.14%; at the midpoint with no fee +3.8% a dollar (t 1.06); the long-shot side at its ask −19.6% (t −2.19). 53% of candidate markets had no two-sided quote 5¢ wide or less | 0.1% | — | 0 | closed (no signal), 12-05: two weeks out on Kalshi the favourites won about what the ask said, and the 2.6¢ a contract of half-spread and fee took the rest. Revive only if political favourites a month or more before the end win ≥ 5¢ above their midpoint on ≥ 300 events on some venue (here 2.9¢ at two weeks, t 1.06) |
| T. Late-game leader (added 12-05) | In the last five minutes of a US game the team ahead is sold at 95-98.5¢, a little under its chance to win: holders sell a near-certain claim early to free cash before the result is published, and late backers of the trailing side pay | **Two lab tests, both below zero.** **E7 (#53), forward on Polymarket, killed 12-07 07:03 UTC on its falsifier** (≥ 3 of the first 60 positions lost; `experiments/E7-late-game-leader/`, registered 12-05 23:32:37 UTC with p 0.05; the observer's review is in `reports/observer-20261207-0701.md`, because its run could not write the experiment's review file). Lead directive 5's rule as written: at a snapshot in the last 5:00 of regulation or OT, with the game state ≤ 120 s old and the leader's best ask at 95-98.5¢, a $100 order walked through the next recorded minute's asks at or under 98.5¢; taker fee; $1,000 bank; held to the result. In 1.2 processed days 39 positions (32.3 fills a day; 26 more signals were skipped for want of free cash) won 36 at a 93.7¢ mean fill, against a pooled break-even loss rate of 6.0%. All 3 losses were men's college basketball (29 positions, −$184.34; the other leagues +$115.46 on 10). Net −$68.88 (−6.89% on $1,000), stress −$108.24, t −0.82 (binomial z; bar 2.0), −$158.79 without the best game; fees $10.37, so below zero before fees too. A median $11,974 of asks sat under the limit at a fill, so the sellers' flow was there. **Screen 32 (#48), dev-dead on Kalshi** (verdict 12-06 00:40 UTC, class `costs`; `screens/2026-12-05-kalshi-late-leader/`): the same rule on 3,208 settled Kalshi games (10-06..12-04) at the next minute's ask, ESPN's state lagged 120 s: 837 positions (13.95 a day) won 94.86% at a 95.49¢ mean fill (−0.63¢), 43 lost against a break-even 4.04%, −0.96% a dollar, −39.06% a month on $1,000; before costs +0.10% a dollar (t 0.13); NBA +3.2% on 129 (1 lost), the other leagues ≤ +0.4%; Kalshi's market reacted to lead changes a median 34 s after ESPN's stamp. **Post-hoc, for any revive (observer, 12-07):** E7's rule 8 had no floor at the fill, so a minute's move against the leader came in: its 8 fills under 95¢ (as low as 52¢) made −$64.38 and lost 2, and its 31 fills at 95¢ or more lost 1 and made −$4.50. #48 had no floor at the fill either (164 fills under 95¢), and its fills at 95¢ or more were not cheap: by fill price −0.2% a dollar at 95¢ (124 fills), +0.4% at 96¢ (148), −2.2% at 97¢ (184) and −1.9% at 98¢ (217). So a revive needs a floor at the fill as well as at the signal, but the floor alone would have made neither test positive. **Before the tests:** the lead's survey of persistent taker wallets (lead directive 5, their own fills, no rule replayed): in the second half of 120 days they bought the leader 0-2 minutes before Gamma's finish time on 137 games at 97.5¢ (none lost, +2.54% a dollar, t 4.5) and 2-5 minutes before on 104 games at 98.2¢ (none lost, +1.78%, t 3.7); NBA was most of it. Against: 0 lost of about 240 allows a true loss rate of about 1.2%, break-even is 2.38% at 97.5¢, some buys may have come after the whistle, and the wallets act within seconds. Before #48 no strategy row looked at the live game: #16 bought 90-98¢ favourites in a market's last 48 h at the midpoint + 1¢ with a look-ahead volume filter, #21, #28 and #29 before the game. The game record (`lab/gamedata/`, from 12-04 21:00 UTC: score, period, clock and the best 10 levels a minute) makes an executable test possible; no history holds Polymarket's in-game books. **A history replay at recorded quotes is possible on Kalshi** (12-05 review, `screens/2026-12-05-notes-map-review/probe_espn.py`, shape only): ESPN's public site API stamps every play with its wall-clock time, period, clock and score for the NBA, college basketball, the NFL and college football (2 games a league, all plays stamped; last-period plays a median 3-5 s apart in basketball, 41-45 s in football; NHL returned no games for its date, not checked further), and Kalshi keeps 1-minute bid/ask candles and the trade tape of settled game markets. **Diagnosis** (lead directive 7, 12-07; exploration after #48's verdict, in its `RESULT.md`): Kalshi's price already carries the score-and-clock arithmetic. In the 42,573 eligible minutes, a lead safe by that arithmetic had no valid ask under $1 in 96.7-99.8% of its minutes and was in the 95-98.5¢ band in 0.0-1.3%, so #48 bought it 9 times in 837 fills. Unsafe leads sat in the band 13-17% of the time. Where both quotes were present they lost about what the midpoint said (basketball 1-3 points with 3-5 minutes left: 35.50% of minutes against 35.55%; football 4-8 points: 18.44% against 18.39%). By sport, the fills lost 17 of 518 in basketball (+$363.82), 17 of 220 in football and 9 of 99 in hockey | 0.1% | — | 0 | closed (no signal), 12-07 (log 12-07 07:20): on both venues a buyer a minute or more behind the score paid about a fair price for the late leader (#48 on Kalshi, E7 on Polymarket), while the sellers' flow was plentiful. The wallets' gain belongs, if anywhere, to traders acting within seconds; the lab sees books a minute apart and cannot test that honestly. Revive only if late leaders bought a minute or more behind the score, with a floor at the fill as well as at the signal, win ≥ 1.5¢ a contract above the fill price after the fee on ≥ 500 games no test has read, on some venue (#48: −0.63¢ on 837 games; E7: 3 lost of 39 against a 6.0% break-even) |
| U. In-game over-reaction (added 12-06) | Early in a US game, a sharp fall in one team's price overshoots, because in-game bettors over-infer from early scoring. Augenblick, Lazarus & Thaler (QJE 2024, arXiv 2109.09871, section 4.2): Betfair prices 2006-2014 moved more than the uncertainty they resolved (basketball 0.0018 a window, "a 3-point move up and then back down"), over-reacting early in games and under-reacting late | **Screen 33 (#49), dev-dead on all four gates** (verdict 12-06 01:27 UTC, class `costs`; `screens/2026-12-06-kalshi-early-fade/`). On screen 32's 3,208 Kalshi games (10-06..12-04), minutes before the final period, it bought a team whose midpoint fell ≥ 10¢ in 3 minutes at the next minute's ask. 1,781 positions (29.68 a day) won 44.36% at 42.95¢ (+1.41¢) against a 1.48¢ fee: −0.09% a dollar, −0.94% a month on $2,000 (−$18.79 a month), t −0.04. At the midpoint +2.10¢ a contract (t 1.91); the rising team at its ask −4.10¢ (t −3.74); the midpoint moved +0.07¢ in the next 10 minutes. Post-hoc: falls ≥ 15¢ (400 positions) and minutes an hour or more before the final period (867) looked stronger at the midpoint (+4.2-10.8¢, +3.3¢), with no slice at t ≥ 1.3 after costs | 0.2% | — | 0 | closed (costs), 12-06: the over-reaction ALT measured may exist on Kalshi at about 2¢ a contract, which is what a taker pays to cross and in fee. Revive only if early falls win ≥ 3¢ a contract above the ask after the fee on ≥ 1,500 games no screen has read |
| V. Late-day overconfidence in weather markets (added 12-06) | Near the end of the measured day, Kalshi's daily high-temperature markets price the favoured bracket too high. Le (2026, arXiv 2602.19520), on trade prices to 2025-12-31, fitted Kalshi weather calibration slopes of 0.69 at 0-1 h before resolution, 0.84 at 1-3 h, 0.74 at 3-6 h and 0.87 at 6-12 h; sports, crypto and finance sat near 1. Kalshi settles on the station's daily climate report, whose maximum can exceed every hourly reading; Polymarket settles on the hourly reports | **Screen 34 (#50), void** (verdict 12-06 13:19 UTC, class `no_answer`; `screens/2026-12-06-kalshi-temp-late/`). 24 US series, 1,463 city-days measured 10-05..12-04. At 21:00 local it bought the favourite's NO at the next minute's ask when the favourite's yes bid was 70-96¢. Only 24 positions on 21 dates filled (void line 30): 1,402 of the 1,454 favourites with a bid had no yes ask under $1, so the market had decided. The 24 made +3.79% a month on $768 (t 0.41 by date). Favourites with a seller at 90-99¢ won 29 of 30 at a 94.7¢ mean bid. **Screen 49 (#70), dev-dead on all four gates** (verdict 12-20 08:09 UTC, class `no_signal`; `screens/2026-12-20-kalshi-temp-decided/`): the NO of the decided favourite (bid 90-99¢ at 21:00 local, no condition on its ask) at the next minute's ask, on dates #50 did not read (measured 04-30..10-04 on the historical route, 12-05..12-10 live; events closing at :59 skipped): 2,681 positions on 164 dates at a mean 1.07¢, the NO won once, −199.82% a month on $264 (−$527.52 a month), t −23.56; 1.037¢ a contract below its price before the 0.075¢ fee. Favourites bid 99¢ won 2,619 of 2,619: the climate report's maximum never overturned a decided market. **Screen 52 (#73), dev-dead on all four gates** (verdict 12-21 09:30 UTC, class `no_signal`; `screens/2026-12-21-kalshi-temp-noon/`; #50's revive condition, which held): the favourite's NO at 14:00 local (bid 70-96¢, quote ≤ 5¢ wide) at the next minute's NO ask, 20 series, measured dates 2025-01-01..2026-04-29 (4,562 events): 708 positions on 334 dates won 11.582% at a 13.367¢ mean fill, −18.1% a dollar, −17.82% a month on $320 (−$57.01 a month), t −2.22; −0.456¢ a contract at the fill minute's midpoint (t −0.40). Over 837 quoted favourites the win rate minus the decision midpoint was +1.472¢ (t 1.28): the favourite was, if anything, cheap | 0.1% | — | 0 | **closed (no signal), 12-21**: at 14:00 local the favourite was not overconfident at Kalshi's quotes (#73), at 21:00 the market had decided (#50) and decided favourites never lost (#70). Le's slopes, fitted on trade prices, did not show in the quotes at any hour the lab tested. Revive only if Kalshi's 70-96¢ temperature favourites at an undecided hour win ≥ 3¢ less often than their midpoint on ≥ 800 favourite events on dates no screen has read |
| W. In-game under-reaction late (added 12-07) | Late in a US game, a sharp rise in one team's price stops short of the team's new chance, because bettors under-infer from strong late signals. Augenblick, Lazarus & Thaler (QJE 2024, arXiv 2109.09871, section 4.2): Betfair prices under-reacted late in games, in basketball from about the end of the 3rd quarter; U tested the same paper's early over-reaction | **Screen 36 (#52), dev-dead on all four gates** (verdict 12-07 01:27 UTC, class `no_signal`; `screens/2026-12-07-kalshi-late-momentum/`). On screen 32's 3,208 Kalshi games (10-06..12-04), in the final period and overtime, it bought a team whose midpoint rose ≥ 10¢ in 3 minutes at the next minute's ask. 1,413 positions (23.55 a day) won 50.96% at 52.62¢ (−1.66¢) against a 1.39¢ fee: −5.58% a dollar, −54.01% a month on $2,000 (−$1,080.27 a month), t −2.53. Before costs, at the decision minute's midpoint, −0.93¢ a contract (t −0.78); the falling team at its own ask −1.11¢ (t −0.93); the midpoint drifted +0.93¢ in the next 10 minutes (t 1.99). Post-hoc: the NFL (57 games) +7.75¢ and the last 5:00 (88) +2.63¢ at the midpoint, neither at t 1 after costs | 0.1% | — | 0 | closed (no signal), 12-07: after a late rise Kalshi's price was about right, and either side paid the half-quote and the fee. Revive only if late risers win ≥ 3¢ a contract above the ask after the fee on ≥ 1,500 games no screen has read |
| X. Forced selling on liquid crypto perps (added 12-07) | When a liquid perp falls fast and its open interest falls with it, part of the fall is forced closing of leveraged longs, who sell at any price; buy after the wave, sell into the rebound (lead directive 8, approved by Daniel 12-07). Who pays: the liquidated or margin-called long | **Screen 38 (#55), dev-dead on luck, stress, money and one_bet** (verdict 12-07 12:54 UTC, class `no_signal`; `screens/2026-12-07-perp-forced-selling/`). Binance, 15 perps by last month's volume, re-ranked quarterly (61 symbols), 2022-11-01..2025-10-31 (FTX's week and 2025-10-10 inside); a 60-minute fall ≥ 4σ with open interest down ≥ 2%, bought 10 minutes after the 5-minute stamp at the minute's taker-buy VWAP, 4σ stop, 4-hour hold, one slot, $1,000 at 5×. 477 positions on 315 dates: +0.015% a position after costs (t 0.08), +0.18% before; +0.98% a month ($9.83), stress −32.90%; 0 liquidations. The same falls without the open-interest fall −0.18% a position (2,333), the cascade arm −0.02% (1,168): forced flow added +0.16 points (Welch t 1.19), less than a taker's 0.16% round trip. The cascade arm faded: +0.27% (t 1.91), +0.09%, −1.04% (t −3.58) by year. No public liquidation archive (Binance's dumps hold none) | 0.1% | — | 0 | closed (no signal), 12-07: a buyer 10 minutes after a cascade gets a rebound about the size of a taker's costs, and none in the last year. The faster part belongs to buyers within the first minutes, which 5-minute open interest cannot time. Revive only if, on the held-out 2025-11..2026-11 or later data, the same frozen rule earns clearly more than 0.16% a position after costs (one refinement round allowed by directive 7, counted in S) |
| Y. News shocks on liquid perps (added 12-07) | After a large market-wide news shock (security, regulation, macro or geopolitics), the BTC/ETH and index perps keep moving for a day, because a hard-to-price fact is absorbed slowly; Claude reads the headlines blind and picks the side (lead directive 7, Daniel's broken-encryption example). Who pays: the late reactors and the liquidity that sells to an early reader | **Screen 39 (#56), void** (verdict 12-07 14:41 UTC, class `no_answer`; `screens/2026-12-07-news-shock/`). GDELT's English news 2026-06-17..11-28 gave 76 bursts of coverage (39 crypto, 37 market), with decisions 07-01..11-28, after the judge's training data. Claude Opus 5.5 judged each one blind, in order, before any price was read: 20 trades (10 long, 10 short; 18 at half size), 56 none. Model arm: +0.148% an event unlevered after costs (t 0.42); at 5× +1.49% a month on $1,000 ($14.94 a month), −1.84% without its best event (+$165.33, the SEC's proposed crypto rules). The first move's direction on all 76: −0.274% an event (t −1.29), −10.51% a month. The decision-to-+24 h move signed by the shock: −0.33% (t −1.22), so the first moves did not continue. Every event filled within 15 minutes at a tenth of the taker flow (the index perps' entry minute a median $57,768) | 0.2% | — | mid | parked (no answer), 12-07: the judge calls about 4 shocks a month, so 30 units take about 7.5 months of new news, and the mechanism's own number was below zero. Revive only on ≥ 30 model-traded events no screen has read (after 11-28), judged with the same frozen instruction, and only with a design that trades often enough for +20% a month at about +1% an event (about 8 calls a month at full size) |
| Z. Funding-settlement flows (added 12-07) | Around a large funding settlement on a liquid perp, the side that pays steps out before the instant and back in after, and the side that collects does the reverse, so the price returns toward the paying side in the half hour after it. Who pays: the payers who exit and re-enter to skip one payment and the collectors who unwind right after it; both pay the spread on two legs | **Screen 40 (#57), dev-dead on luck, stress, money and one_bet** (verdict 12-07 16:53 UTC, class `costs`; `screens/2026-12-07-funding-settlement/`). Binance, the 50 USDT perps with the most quote volume the month before (1,750 symbol-months), settlements 2024-01..2026-11: at each settlement with a rate of 0.10% or more in size, the paying side at the next minute's taker VWAP, at most a tenth of the settlement minute's taker flow and $1,000, out 30 minutes later; at most 5 a settlement time; $1,000 bank at 5×, unlevered first. 7,253 positions on 741 dates (207 a month): −0.073% a position after costs (t −2.04), +0.051% before; at leverage 1 −2.92% a month on $1,000 (−$29.18 a month), stress −30.24%. The extra gate `settlement` passed: the half hour after the settlement −0.042% a position, the same trade at mid-interval −0.203% (3,956 pairs, gap t 2.77). The drift into the settlement −0.013% (t −0.31), so the push the claim needs was not visible. 26 positions met a move of 19% or more against them within the half hour (−$1,183.93); the other 7,227 made +0.009% after costs (t 0.27). Read after the data: rates of 0.50% or more +0.32% a position (1,026, t 2.01), about 29 a month | 0.1% | — | 0 | closed (costs), 12-07: the paying side recovers a little after a settlement, about a taker's round trip, and a taker a minute later keeps nothing after about 0.12% of fees and crossing a position. Revive only if, on months no screen has read (from 2026-12), with the population and the horizon fixed from the mechanism before the data, the paying side's half hour after a settlement clears a taker's round trip with power for a stage (here +0.051% before costs) |

## Ceilings by arithmetic (2026-12-04)
Lead directive 2, item 1. The ceiling is gain per turn × turns a month × share of the bank at work × leverage − costs,
from the lab's own records. A family whose ceiling is under +5% a month is closed.

The starting point is Grok 4.7's blind table (`knowledge/reviews/2026-12-04-grok47-blind.md`, section 2), checked
against `strategies.md`, the map and the protocols. Three lines are corrected below (D, F, Q); no other line
contradicts the records. The bank is the protocol's cap on capital at work (charter, 2026-12-04), not $1,000.

| Family | Ceiling from the records | Decision |
|---|---|---|
| A | −0.03% a month at taker costs (#7); maker fills do not count | closed (no_signal), unchanged |
| B | +19% to +37% a month only if each listing takes the whole bank (+1.6-3.2% an event, about 12 events a month, #8) | the arithmetic can clear +5%, but no stage can reach t ≥ 2: about 1,000 events are needed and a stage holds about 70. Stays closed on that proof (`no_answer`) |
| C | below 0: Brier skill −0.83 the day before the close | closed (no_signal), unchanged |
| D | **corrected:** E4's protocol expects about 3.3 positions a day held about 45 days, about $740 of its $1,000 at work, so +10% a dollar gives about +5% a month (Grok: +6.7% on a full bank). The twin E5 turns each dollar about every 8 days: +10% a dollar × about 3.7 bets of $5 a day ≈ $55 a month, about +14% a month on its $400 bank | open; the edge itself is untested |
| E | about 0: a 2¢ gap at the midpoint against a 2¢ cross (#29, #32, #44). **12-06, #51:** the YES premium on mid-priced Kalshi mention words was +4.20¢ at the midpoint over July-November (+9.81¢ in July, below zero in October-November); a taker on hourly quotes lost −7.52% a dollar, −25.89% a month on $500 (−$129.47 a month). **12-09, #62:** at the 1¢ tick floor of Kalshi's hourly crypto ladders the near-certain side kept +0.49¢ a contract after costs (551 of 554 won), but the floor offered 6.5 positions a date until 12-06: +9.78% a month on $280 (+$27.38 a month), t 1.03 | closed (costs), 12-06; the tick-floor sub-family parked (`no_answer`), 12-09 |
| F | **corrected:** a legal taker after publication pays 99.8-99.9¢, so 0.1-0.2% a dollar × 30 daily turns = +3-6% a month before stress, about +1.5% at 1 tick of stress. #33's +9% needs a resting fill, which does not count (Grok used 99.9¢ only: +3.0%) | closed (small), unchanged |
| G | about 0 at a price that can be traded | closed (costs), unchanged |
| H | under +0.5% a month gross on notional; about 90% a year is needed | closed (costs), unchanged |
| I | +1.5% a month gross on notional even with perfect foresight | closed (costs), unchanged |
| J | negative at the recorded bids (−0.27% of notional a day, #17) | closed (no_signal), unchanged |
| K | no registrable design under the fill rule | closed (costs), unchanged |
| L | below 0 per copy | closed (no_signal), unchanged |
| M | about 0 on the measured gain | closed (no_signal), unchanged |
| **N** | **+4.86% a month at about 3× for the weekend fade (#35, t 1.00); the overnight drift is negative after #35's 0.2% round trip** | **closed (costs) today: P 0.5% → 0.1%** |
| O | −15.9% a dollar | closed (no_signal), unchanged |
| P | +2.5% a month at the leverage run, about +1.4% unlevered (#40) | closed (no_signal), unchanged |
| Q | **corrected for the bank rule:** the full-sample taker made +25.2% a dollar at stress +21.8% (#41), about 1.1 positions a day at $25. With the bank capped at the capital at work, not $1,000, that is far above +5% (2.8 fills a day × 21 days × $25 × 0.218 ≈ $320 a month). The September-November slice was −5.7% a dollar. **12-18:** the book measurement found 0.7 fills a day at $25 (#66, NO-GO), about $80 a month at screen 25's stress edge (0.7 × 21 days × $25 × 0.218), with too few units for a stage to confirm it. **12-19:** the wide measurement found 1.5 fills a day on 7 of 10 days (#67, NO-GO on power 0.33); at screen 25's stress edge that would be $464 a month on a $251 bank, but a stage would hold about a third of the fill days it needs | closed (`no_signal`), 12-19: E6 (#68) was killed on futility at −116.93% of its $500 bank (−$1,245 a month). The model was worse than the midpoint on its own picks (Brier t 2.27), so the overnight edge behind screen 25's +25.2% was not there at recorded quotes |
| R | +0.47% a month, stress −1.31% (#46); the daily gas ladder (#60, 12-08) −61.17% a month on $20 (−$12.23 a month), stress −92.89% | closed (no_signal), unchanged; #60 closed its second sub-family (`costs`) |

Open families with a weeks number after this: **Q** and **D**.

### At the +20% bar (2026-12-04, lead directive 3)
The charter raised the money bar to +20% a month for everything registered from 12-04 ("Pass", condition 1;
"Funnel", closed by arithmetic). Every family whose ceiling was under +5% above is under +20% too, and stays closed.
The lines that could reach +20%:

| Family | Ceiling at the +20% bar, from the records | Decision |
|---|---|---|
| B | +19% to +37% a month only if each listing takes the whole bank (#8); the lower end is under +20% | closed (`no_answer`, the power proof), unchanged |
| D | **E4** (frozen +5% bar): about +5% a month at +10% a dollar (line above), so +20% would need about +40% a dollar. **E5:** in a steady month about 3.7 bets of $5 a day turn about $555 through its $400 bank, so +20% ($80) needs about +14% a dollar; over its 30-day deadline stage only about $380 is staked (the first days and the 3-day end buffer), so about +21% a dollar. The lab has no record of D's edge yet: TimeSeek's early skill is a Brier score, not dollars | open: the edge is untested; E5 tests it by 2027-01-03 |
| Q | #41's full-sample taker made +25.2% a dollar (stress +21.8%) on markets that settle the same day, so the bank turns daily: 2.8 fills a trading day of $25 at stress make about $320 a month on a bank of one day's stakes (about $70). The September-November slice was −5.7% a dollar, which is below zero at any bank | open: two measurements, and the forward experiment from 12-05 |
| Q, Kalshi's intraday ladders (#58, added 12-07) | Before its screen (its PROTOCOL.md, Power): about 10 fills a day of 25 contracts on a $250 bank (10 series × $25) needed about +0.7¢ a contract after costs. Screen 41 found about 91 positions a day (2,777 a month), so +20% ($50 a month) needed only about +0.07¢ a contract after costs, and the luck gate (a per-date Sharpe of about 0.35) was the binding one. Measured: −1.12¢ a contract after costs (−$775.43 a month), +2.10¢ before the half quote (1.85¢) and the fee (1.36¢) | sub-family closed (`costs`), 12-07; Q stays open with E6 |
| Q, stock perps against their stock in US hours (#59, added 12-08) | Before its screen (its PROTOCOL.md, Power): 10-30 positions a day at $500-1,000 of notional and 5× needed about +0.03-0.19% a position after costs for +20% ($200 a month). Screen 42 found 51.5 positions a month (3.83 a traded date) at a mean notional of $688.57, so +20% needs about +0.56% a position after costs. Measured: −0.213% after costs, −0.013% before (−$20.55 a month at leverage 1) | sub-family closed (`no_signal`), 12-08; Q stays open with E6 |
| Q, leveraged-ETF perps against their underlying's perp at night (#61, added 12-08) | Before its screen (its PROTOCOL.md, Power): one or two positions a night, about 20-40 a month, of up to $1,000 at 10× pair margin on a $1,200 bank, needed about +0.6-1.2% a position after costs for +20% ($240 a month). Screen 44 found 8.2 positions a month (38 on 17 nights in 4.64 months) at a mean notional of $565.07, so +20% needs about +5.2% a position after costs. Measured: +0.167% after costs, +0.584% before (+$9.86 a month, +0.82%), about 1/24 of the bar; the size cap, not the stray, binds | sub-family parked (`no_answer`, void), 12-08; Q stays open with E6 |
| R, the trend of a published daily index (#60, added 12-08) | Before its screen (its PROTOCOL.md, Power): one position a date of 20 contracts on a $20 bank that turns daily, so +20% ($4 a month) needed about +0.7¢ a contract after costs. Screen 43 found 220 positions on 221 eligible dates. Measured: +0.76¢ a contract at the unreachable midpoint (+$33.60 in 7.26 months, t 0.32, the same as the no-trend placebo); a taker paid 1.88¢ of half quote and 0.90¢ of fee: −2.02¢ a contract, −61.17% a month (−$12.23 a month) | sub-family closed (`costs`), 12-08; R stays closed |
| E, Kalshi's crypto ladders at the tick floor (#62, added 12-09) | Before its screen (its PROTOCOL.md, Power): +20% ($56 a month on a $280 bank of 7 series × 2 sides × $20) needed about 12 positions a day at +0.8¢ a contract after costs, of up to about 320 a day; the luck gate, set by the flips in jumps, was the binding one. Screen 45 found 554 positions on 53 dates at +0.49¢ a contract after costs: +9.78% a month (+$27.38). Until 12-06 the floor offered 6.5 positions a date (+$12.73 on 51 dates); on 12-06..07 it offered 112 a date (+$41.25 on 2 dates). At that pace +20% needs about +0.08¢ a contract after costs, and the flips (0.54% here) decide the luck gate | sub-family parked (`no_answer`), 12-09; E stays closed |
| S (added 12-05) | Before its screen: two-week holds turn the bank about 2.2 times a month (30.4 ÷ 13.6 days), so +20% needed about +9-15% a dollar at the ask, which only the upper range of Le's compression could give. Screen 31 (#47) measured +0.44% a dollar at the ask: +0.45% a month on its $80 bank | closed (`no_signal`), 12-05 |
| T (added 12-05) | No lab record of the edge; the wallets' fills (lead directive 5) are the only evidence. A $100 position at 97.5¢ wins +2.44% or loses 100.1%. At a 1% loss rate that is +1.41% a dollar, and each game turns $100 once, held about an hour, so the bank is never the limit: 8 fills a day × 30 × $100 × 1.41% ≈ $340 a month, +34% on the $1,000 bank; 5 fills a day is about the +20% line. At the wallets' 0 losses, +2.44%: 3 fills a day clear +20%. At 1¢ worse fills (stress) and a 1% loss rate it is +0.43% a dollar: about 16 fills a day for +20%. **12-06, the lab's first record:** screen 32 (#48) on Kalshi, two minutes behind the score, −0.96% a dollar at the ask with 13.95 fills a day, −39% a month on $1,000; below zero, so the Kalshi route is closed. **12-07, E7 on Polymarket**, a minute behind: 32.3 fills a day, so the flow this arithmetic needs was there, but 3 of 39 lost against a 6.0% pooled break-even: −$68.88 on $1,000 in 1.2 days (−6.89%), killed on its falsifier. "The bank is never the limit" was wrong at that flow: 26 signals found no free cash, since each position holds its $100 until its result is published (15 minutes to 3 hours after the end in E7's protocol sample) | closed (`no_signal`), 12-07: below zero on both venues |
| U (added 12-06) | Screen 33 (#49): at the unreachable midpoint, +2.10¢ a contract × 50 contracts × 29.68 positions a day ≈ $950 a month, about +47% on its $2,000 bank. A taker keeps nothing: −0.07¢ a contract after the 0.7¢ half-spread and 1.5¢ fee, −$18.79 a month (−0.94%) | closed (`costs`), 12-06 |
| V (added 12-06) | Before its screen: one NO of about $10 a city-day at about 10¢, on about 10 city-days a day, the bank turning daily. At Le's slope of 0.74, about +4¢ a contract after costs: $4 × 10 × 30.4 ≈ $1,200 a month, about +160% on a $768 bank, so the ceiling clears +20% if the edge exists. Screen 34 (#50) found only 24 positions in 61 days (+3.79% a month on $768), because the markets had decided by 21:00 local. **12-21, #73:** at 14:00 local, 708 positions in 15.9 months (1.46 a day) lost −18.1% a dollar at the ask (−$57.01 a month on $320) and −0.456¢ a contract at the midpoint, so the edge the ceiling assumed is not there | parked (`no_answer`), 12-06; closed (`no_signal`), 12-21 |
| W (added 12-07) | Before its screen: about 25 games a day × 50 contracts held to the game's end (at most 17 open at once in the screen), so the bank is never the limit and +20% ($400 a month on $2,000) needed about +1¢ a contract after costs: $400 ÷ (50 × 25 × 30.4); the luck gate needed about +3.1¢. Screen 36 (#52) measured −3.01¢ a contract at the ask and −0.93¢ at the decision minute's midpoint: −54.01% a month on $2,000 | closed (`no_signal`), 12-07 |
| X (added 12-07) | Before its screen: gain a position × positions a month × leverage on a one-slot bank. At the planned 5.6 positions a month and 5×, +20% needed about +0.72% a position after costs, which was also about the luck threshold. Screen 38 (#55) found 13.3 positions a month at +0.015% each after costs (+0.18% before): +0.98% a month on $1,000 ($9.83 a month); to reach +20% at that frequency the edge would need about +0.3% a position after costs, twenty times the one measured | closed (`no_signal`), 12-07 |
| Y (added 12-07) | Before its screen (its PROTOCOL.md, Power): about 7.7 traded events a month × 0.97% × 5 × $500 ≈ $187 a month, about +19% on $1,000, so +20% needed about +1% an event after costs, about the luck threshold too. Screen 39 (#56) found 4.0 model trades a month, 18 of 20 at half size: +0.148% an event (size-weighted), +1.49% a month ($14.94 a month). At that frequency +20% ($200 a month) needs about +2% an event after costs, about thirteen times the one measured | parked (`no_answer`), 12-07 |
| Z (added 12-07) | Before its screen (its PROTOCOL.md, Power): the luck gate needed about +0.09-0.14% a position after costs and the money gate about +0.12-0.14%, on 5,000-16,000 expected events. Screen 40 (#57) found 207 positions a month at a mean notional of $978 and −0.073% a position after costs: −2.92% a month on $1,000 at leverage 1 (−$29.18 a month). At that frequency and 5× (about $978 of notional a position), +20% ($200 a month) needs about +0.10% a position after costs; the book made +0.051% before costs | closed (`costs`), 12-07 |

Open families after this: **D**, **Q** and **T** (12-05); **D** and **Q** from 12-07, when T closed; X opened and closed on 12-07 within one run; Y opened on 12-07 and was parked (void) in the same run; Z opened and closed on 12-07 within one run. Q gained a second sub-family (#58, Kalshi's intraday ladders) on 12-07, closed (`costs`) in the same run; Q stays open with E6. Q gained a third sub-family (#59, Binance stock perps against their own stock in US hours) on 12-08, closed (`no_signal`) in the same run; Q stays open with E6. Q gained a fourth sub-family (#61, Binance leveraged-ETF perps against their underlying's perp at night) on 12-08, parked (`no_answer`, void) in the same run; Q stays open with E6. E gained a sub-family (#62, Kalshi's crypto ladders at the tick floor) on 12-09, parked (`no_answer`) in the same run; E stays closed.

## Log
- 2026-11-18: map created from strategies 1-15. H chosen for E1: the highest P among compute-only families, a first verdict within 3 weeks, and a family the lab has never tested. Of the families above, D is the only one that tests Claude's own judgment where the literature says it can win.
- 2026-11-18 (director): **H 10% → 3%.**
  - E1's development replay (09-01..11-14): funding $9.86 against fees $43.93, net −3.25%. The all-coins book collected about 1.5-3% APR, depending on the 75-day window.
  - Per-coin OKX funding on the 30 most liquid shared coins averaged 0-15% APR from 10-02 to 11-17 (`screens/2026-11-18-director-dev/feasibility.py`). A vendor report puts the venue-average at about 2.8% APR in Jun-Jul 2026.
  - At 1.5 capital per notional, +5% a month needs about 90% APR on notional before fees, so H passes only if funding regimes turn sharply within weeks.
- 2026-11-18 (director): **I 6% → 1%, parked.**
  - Top-30 coins on OKX, Gate and Hyperliquid, 47 days: Hyperliquid paid +2.3% APR more than OKX on average, with a mean absolute gap of about 6% APR. A top-5 pair book netted −2.3% a month. Even perfect next-day foresight grossed only about 1.5% a month on notional, before costs.
  - 57 coins, 30 days (`feasibility_wide.py`): gaps ≥ 0.3%/day occurred 0.5 coin-days a day and halved the next day. The best threshold book made +1.2% a month (t 1.42), all from one coin (INIT); without it, −0.1%.
  - Basis risk and liquidations, ignored there, would only lower these.
- 2026-11-18 (director): **E 5% → 6%, weeks 2-3 → 4.**
  - New research: Kalshi's 300k+ contracts show expensive contracts winning slightly more than priced, with 95¢ at about 98% (Bürgi, Deng & Whelan, CEPR/VoxEU).
  - Polymarket publishes each market's taker fee (`feeSchedule`). Under the 2026-11-20 schedule it is at most about 0.25% a dollar at 95¢.
  - Supply measured with E2's code: 109 markets in the end-game band, 72 bought at the first tick.
  - Weeks is 4 because E2's power calculation needs a 28-day stage.
- 2026-11-18 (director): **G 3% → 2%.** Polymarket's taker fees (since 2026-03-30; sports and elections 0.05 × p(1 − p)) plus Kalshi's (0.07 × p(1 − p)) mean a locked cross-venue pair at mid prices must clear about 3¢ before any profit, roughly double the threshold when Polymarket had no fees. A pass may still not be deployable for Daniel (Kalshi is US-only).
- 2026-11-18 (director): **L stays 5% but is blocked.** No keyless source of wallet-level trades answered from a GitHub runner (`screens/2026-11-18-director-dev/wallet_data_probe.py`).
- 2026-11-18 (director), ranking for E2:
  - F 2.0 fails the units check: Check B found nothing capturable at 10-minute scans, and the lab sees 3-5 snapshots a day. L 1.67 fails the data rule.
  - E was ranked at the map's 2-3 weeks (6% ÷ 2.5 = 2.4), clear of G (1.5) and D (1.4), and chosen.
  - After E2's design, E's weeks are 4 (rank 1.5): a near-tie with D (1.4) and J (1.25), both untested. Their power arithmetic for a ≤ 42-day stage, for whoever re-ranks:
    - J needs a daily Sharpe ≥ 0.31 (annualized about 6), which delta-hedged short-vol books do not show.
    - D needs about 100+ independent blind forecasts to see a 5%/$ edge (per-position sd about 0.2). At its "mid" token level (2-8% of the week, about $9-36) the lab affords about 3-10 Opus forecasts a week, so about 20-60 in 6 weeks.
- 2026-11-19 (director): **D 7% → 4%, tokens mid → high.** The 11-18 power line above is corrected; the evidence is arithmetic, not a market result.
  - A per-position sd of 0.2 a dollar holds only for 90-98¢ favourites. A $1 bet held to resolution at price q has sd √(q(1 − q)) ÷ q, about 0.9-1.0 at the mid prices where a judgment edge would show.
  - At 80% power for t ≥ 2, a 10%/$ edge needs about 650 independent events, and 20%/$ about 160.
  - Under the 50% ceiling ($227 a week) less the role runs (about $50-120 a week), the lab affords about 40-90 Opus forecasts a week at about $1.5 each: 160-360 in 4 weeks, which is 13-30% of the weekly limit ("high").
  - Markets early in their life mostly resolve after a 6-week stage, so even fewer units resolve in time.
  - So a D stage detects only an edge of 15-20%/$ or more. A cheaper model would buy more units but tests weaker judgment.
- 2026-11-19 (director): **J stays 5%; its power line is refined.**
  - 42 daily units give 80% power for t ≥ 2 only at a daily Sharpe of about 0.43.
  - Monthly-option short-volatility Sharpes do not apply to 1-day options. Each day is a fresh bet, and the variance-swap arithmetic gives a daily Sharpe of about 0.25 per 5 volatility points of premium (implied over realized) before costs, with hourly hedging.
  - So J is feasible only if Deribit's 1-day implied volatility sits about 10 points or more above realized after costs. That can be screened at zero tokens: `history.deribit.com` keeps trades with IV and mark price for expired daily options. It is the next screen candidate.
- 2026-11-19 (director): **E 6% → 3%, status "E2 built" → candidate.** E2's rule failed its development screen (`screens/2026-11-19-endgame-history/`, strategies #16).
  - 1-minute midpoints of markets ending 10-16..11-15, a random quarter of events: 4,418 bets in 2,161 clusters, favourites won 89.3% at a 93.1% midpoint, −5.4% a dollar after costs (t −10.0).
  - Sports −8.5% (t −10.7). Other kinds −1.3% (t −1.95). Every price band, hours-to-end bucket, volume bucket and half of the window was negative.
  - With Check A (#14), two methods now say Polymarket favourites are overpriced at midpoints, the opposite of the Kalshi finding.
  - The replay could not apply E2's ≤ 3¢ spread filter, so wide books may carry part of the miss. Nothing in it points to the +1.5%/$ E2's bar needed.
  - Left in E: "nothing happens" and the YES premium, untested. The mirror trade (longshots) would look profitable at midpoints, but wide-book midpoints are not tradable. Only a test that sees the real ask could tell, and the replay cannot.
- 2026-11-19 (director): **J 5% → 2%.** 1-day BTC straddles failed their development screen (`screens/2026-11-19-vrp-probe/`, strategies #17).
  - 364 days: the 1-day IV averaged 37.6% against 41.0% realized to delivery.
  - Sold at 08:30 UTC and hedged hourly, the book lost 0.27% of notional a day (t −8.4, daily Sharpe −0.44). It lost in all 13 months, and about 0.03% a day even before fees and hedging costs.
  - Longer tenors may carry a premium (30-day DVOL sat near 38%), but a 42-day stage holds only one or two independent monthly units.
- 2026-11-19 (director): **new family O, weather markets vs public forecasts, P 5%, 4 weeks, 0 tokens.** A mechanism the map lacked.
  - **Supply** (`screens/2026-11-19-weather-probe/`, from the E2 screen's listing): 10,552 temperature markets with ≥ $1k volume, in 1,519 city-day events over 31 days, across about 50 cities (Tokyo, Paris, Munich, São Paulo, NYC and others). The units are city-days, so a 21-28 day stage has 1,000+, with power to spare.
  - **Data:** Open-Meteo's Previous Runs API answers keyless from a runner with what the model forecast 1 and 2 days before, so a replay is point-in-time. Its ensemble API (51 ECMWF members) is live-only, for the forward test. Market midpoints come from CLOB `/prices-history`, and resolutions from gamma.
  - **Against:** strategy #10 (a model against crypto "above $K" ladders) lost to the market. In #16, weather favourites were near-calibrated (+0.7%/$ after a 1¢ cost, t 0.84). A replay sees midpoints, not spreads.
  - **For:** retail-heavy, many cities, a strong free public predictor, and fees falling to 0.01 × p(1 − p) for weather from 11-20.
  - It is the next screen candidate, at rank 1.25. Only F (2.0) and L (1.67) rank higher, and they fail the units and data checks.
- 2026-11-21 (director): **O 5% → 1%, status candidate → parked.** Its rule failed the development screen (`screens/2026-11-21-weather-forecast/`, strategies #18).
  - 2,115 city-days in 48 cities, decisions at D − 1 12:00 UTC from the point-in-time ECMWF IFS forecast with per-city bias and spread fitted on earlier closed days: 4,229 positions, −15.9% a dollar after a 2¢ half-spread (t −6.3). A random placebo lost less (−10.5%).
  - The market's own prices beat the model on the winning bucket in log score (−1.24 against −1.75 per event, t −27.5) and in Brier (0.638 against 0.786). The model's chosen YES sides averaged a model probability of 28% and won 8.7%.
  - Not a data artifact: the exact D − 1 00 UTC run scored the same as the screen's lead-day construction (error sd 1.57 against 1.58 °C), so freshness was not the problem. The market prices these buckets with information sharper than one public model run.
  - Left untested: same-day decisions using the morning's observations. That is a different mechanism, and bots watch the same public reports, so it stays a low-P idea, not a candidate.
- 2026-11-21 (director): **E 3% → 2%.** NO on weather long shots priced 3-15¢ (strategies #19) lost −1.33% a dollar after costs (t −3.1). At bare midpoints it made +0.87% (t 1.97): long shots are overpriced by about 1¢, but a taker pays about 2¢. That is the third Polymarket bias screen to die (with #14 and #16). The remaining E ideas ("nothing happens", the YES premium) are untested, but the midpoints of the most retail-heavy category were calibrated within about 1¢ in every band.
  - For K, the same numbers say a maker who earned the half-spread instead of paying it might keep the long-shot premium. Paper fills for makers still cannot be simulated honestly, so K is unchanged.
- 2026-11-21 (director): **G and K unchanged; their data improved.** Kalshi's public API answers keyless from a runner with settled markets by series and every trade, with price, size, time and taker side (`screens/2026-11-21-kalshi-probe/`). That makes a Kalshi-vs-Polymarket replay possible (G). It may also make paper maker fills on Kalshi honest, by counting a fill only when a later trade prints through the resting price (K on Kalshi). Both stay at their P until a design is screened. Kalshi's US-only access still limits deployability.
- 2026-11-22 (director): **K 4% → 3%.** The first honest maker replay failed its screen (`screens/2026-11-22-kalshi-maker/`, strategies #20).
  - Kalshi's public API gives 1-minute candles with the best bid and ask, and every trade with the taker's side, so a paper maker fill can be counted only when a later trade prints strictly through the resting price.
  - A bid on the favourite side (60-95¢) of 1,824 sports games before the start filled on 926 games: −3.2% a dollar (t −1.64).
  - The maker did keep about +2.8% a dollar over taking the same side at the decision hour (paired t 31). The loss came from selection: trade-through fills happen when the favourite's price falls.
  - Bürgi, Deng & Whelan found Kalshi makers lose about 10% on average and takers about 32%. Making beats taking, but neither is profitable on average.
  - Left in K: Polymarket liquidity rewards, and quoting both sides. Polymarket paper fills still cannot be simulated honestly.
- 2026-11-22 (director): **E stays 2%; weeks 4 → 3; status → E3.** Kalshi sports favourites at a real 90-98¢ ask, the first hour from 29 h to 5 h before the game's expected end, were break-even on 350 games: +0.27% a dollar after the taker fee (t 0.21), including one void game (strategies #21).
  - This is the first E screen on real asks rather than midpoints. The premium Bürgi et al. report for Kalshi favourites (about +3% at 95¢) does not show in October-November 2026 sports. Neither does the Polymarket overpricing of #14 and #16.
  - It passed the funnel's break-even gate, so it took a slot as E3, a 21-day stage at p 0.03. The stage detects only an edge of about +3% a dollar or more.
- 2026-11-22 (director): **L unchanged (5%, blocked), with a data lead.** A public Polygon node (`polygon-bor-rpc.publicnode.com`) answers `eth_getLogs` keyless from a runner, and Polymarket fills carry the maker and taker wallets as indexed topics (`LEARNINGS.md`, "Ops"). The original exchange contract showed few logs, so the current contracts must be found first. L stays blocked until a probe reads one wallet's fills end to end.
- 2026-11-22 (interactive session, at Daniel's request): **M unchanged (3%); a screen protocol is written and waits for Daniel's go** (`screens/2026-11-22-news-shorts/PROTOCOL.md`). Daniel asked whether shorting stocks after bad news, chosen by Claude, would have paid, and named Walt as the venue.
  - **The venue.** Walt's perpetuals run on Lighter. Lighter's public API lists 210 active perpetuals, about 41 of them US single stocks, all large or heavily traded (NVDA, AAPL, TSLA, MSTR, COIN, PLTR and others). Maximum leverage is 10-20x, with maintenance margin of 6% or 3%. Walt charges 0.09% a side at its base tier.
  - **The supply.** From 07-01 to 11-21 those 41 names filed 219 8-Ks and 62 6-Ks, and none carried an auditor change, a restatement, a debt acceleration or a delisting notice. So the venue can trade only the part of the idea where it is weakest (headline news on the most-watched stocks). The protocol runs two arms: the Walt names (the question as asked, about 40-70 shorts, detects only an edge of about 5% a short) and bad-item 8-Ks across liquid US stocks (whether the reading carries signal at all, not tradable on Walt).
  - **Spread of 5-session returns over SPY**, from filings before the window (01-05..06-15): Walt names sd 10.8% (209 events); broad bad-item 8-Ks sd 27.4% (168 events, fat tails).
  - **Broad supply, 07-01..11-14:** 1,008 original 8-Ks with a bad item or a going-concern doubt. Only 151 are on a ticker listed today at ≥ $1 with ≥ $1M daily trading. Read point-in-time from cover pages, expect about 150-250. That is 20-37 a month, so even the broad arm detects only about 7-9% a short at the raw sd, and no 42-day forward stage can confirm either arm unless the effect is very large.
  - **Blocker:** SEC filing documents answer 403 without a User-Agent carrying a contact email; Daniel chooses the address.
- 2026-11-22 (interactive session, Daniel's go): **M 3% → 1%; status → exhausted for headlines on perp-listed names.** Screen v2 (`screens/2026-11-22-news-shorts/`, strategy 22).
  - **Daniel's changes:** only what Walt, Binance or Polymarket can trade; news (scandals, panned products), not filings. Binance turned out to list 209 stock and ETF perpetuals plus pre-IPO OPENAI, MOONSHOT and OURA, so the universe was 161 names and OpenAI needed no proxy.
  - **The test:** a price-blind GDELT headline-burst rule found 454 stories (07-01..11-14); Claude scored each from its headlines alone on a runner for $10.73; Binance 5-minute candles priced them.
  - **The result:** Claude shorted 21 (+0.3% net, t 0.2) and its forecasts barely ranked outcomes (Spearman 0.05). Stories it called bad (258) were followed by the stock beating QQQ, −0.8% for a short (t −2.3), about the same as random times for these names (placebo −0.65%), so bad headlines on these names carried no drift.
  - **Leverage:** at 10x, 7 of the 10 Walt-name shorts were liquidated (Walt's 6% maintenance gives a +4% stop).
  - **Reusable:** GDELT raw GKG files (headline, outlet, tone, 15-minute time) answer from runners and the Mac without limits; the DOC API answered 429 to 13 of 15 requests. Binance stock perps trade around the clock; `fapi` answers 451 on US runners, `data.binance.vision` answers 200. A no-tool Opus call on 40 headlines costs about $0.024.
- 2026-11-22 (interactive session, Daniel's approval of an outside review, relayed by his Orchestrator session): **E3 stopped; excluded designs recorded.**
  - E3 (Kalshi sports favourites) was killed after one day. Kalshi serves US residents only, and Daniel asked not to test what he cannot buy (Walt, Binance, Polymarket). This is not a verdict on the idea, and N counts E3.
  - No more single-feature taker rules on liquid crypto perpetuals or Polymarket midpoints (see the rule under the header).
  - E2's orphaned folder is gone; its development scripts moved to `screens/2026-11-18-director-dev/`.
- 2026-11-22 (interactive session, Daniel's blind-prediction design): **M stays 1%; strategy 23 dev-dead.**
  - 1,161 negative headlines (major outlets, no price words, 07-01..11-19) on tradable names. Claude predicted each one's 24-h move before any price was fetched (commit 764fc74).
  - It expected a 2% move for only 48. Its 26 predicted drops fell ≥ 2% in 11.5% of cases against 12% at random times, and rose +1.5% on average; its 22 predicted rises fell 2.1% on average. Shorting the drops lost 2.2% net (t −2.3).
  - Two screens, two designs (bursts and single headlines), the same answer: on these large, watched names Claude's reading of headlines does not predict the price.
- 2026-11-22 (interactive session, Daniel's own confirmation in chat): **charter changed; no P changes.**
  - No target count of live experiments (at most 5, zero is fine). Registration needs a venue Daniel can use (Walt, Binance, Polymarket), a replay net positive at stress costs, and power to see the bar within the stage. The chance 1 − Π(1 − p) is for information only.
  - The director looks for a new experiment only when none is live, and at its weekly map review.
  - Keyless data fetched from Daniel's Mac are allowed where US runners are blocked, once the fetcher (`reports/proposal-mac-fetch-20261122.md`) is built.
- 2026-11-22 (interactive session, Orchestrator's relay of Daniel): **L unblocked, P stays 5%.** The 410s that blocked L on 11-18 came from Polymarket retiring Data API v1. Data API v2 answers keyless from a US runner (`probe` workflow) and from the Mac, with full per-market trade tapes and per-wallet activity, so a point-in-time history screen of wallet-following is possible.
- 2026-11-23 (interactive session, Daniel's model-comparison request): **M stays 1%; strategy 24 dev-dead.** Gemini 4 Neon on 367 of v3's headlines: predicted drops hit 22.7% vs 12% (z 1.55), shorts −1.45% (t −2.1); paired with Claude, 10 vs 7 right on the 140 moves (p 0.51). Two models, same answer.
- 2026-11-23 (interactive session): **L 5% → 1%, parked.** Screen L1 (strategy 25): copying the 50 most consistent Jul-Sep wallets 1 h later at the taker's price lost 14.5% a dollar (t −4.3) in Oct-early Nov, worse than random wallets (−7.2%). Their edge sits in the price they get, which a delayed follower cannot share. Revive only with a selection built on what a follower can capture, or minute-level following.
- 2026-11-23 (director, next screen S = 11): **K weeks 4 → 3.** A maker design on markets that resolve within two days
  answers in a standard 21-day stage, as the 11-22 report already estimated for Kalshi games. At 3% ÷ 3 = 1.0, K was the
  best-ranked family that could be screened at zero tokens. F, G, H and D ranked level or higher, but failed for these
  reasons (report `director-20261123-1526.md`):
  - F: locked baskets need simultaneous asks, which history lacks, and Check B is still running;
  - G: the locked pair needs Kalshi;
  - H: E1 is live, and the bar needs about 90% APR;
  - D: LLM judgment cannot be replayed at zero tokens.
- 2026-11-23 (director): **K 3% → 1%, parked.** Screen `2026-11-23-weather-maker` (strategies #26, the revive of #19
  as a maker): dev-dead.
  - **Data:** Polymarket's Data API v2 lists every maker fill at its own price, so trade-through fills are honest there
    now.
  - **Result:** hourly NO bids on 3-15¢ temperature buckets filled 7,140 times over 81 days: −0.17% a dollar (t −0.47),
    stress −0.76%. Taking the same NO lost −1.12%.
  - **Why:** the long-shot premium is real (+1¢ at midpoints), but it sits on buckets that never filled (+2.8% a dollar
    at the first order's midpoint, t 8.7). Filled buckets made +0.04%. Fills came when buyers pushed a long shot up,
    and those came in more often.
  - **The pattern:** the same adverse selection killed #20 on Kalshi. So makers lose their spread to informed or
    lucky buyers in both the sharpest and the most retail market tried.
  - **What is left in K:** Polymarket's liquidity rewards. They are paid on quotes sampled every minute, which a lab
    ticking every 2-10 h can neither simulate on history nor run forward.
- 2026-11-23 (director): **E unchanged (2%).** Screen 26's control repeated #19 over 81 days and 9,818 buckets. NO on
  3-15¢ buckets won 93.2% at a 92.2¢ midpoint (+1¢), and lost −1.1% a dollar after a 2¢ half-spread (t −4.4).
- 2026-11-24 (director, next screen S = 12): **F 2% → 1%, weeks 1 → 3.** Screen `2026-11-24-dead-buckets`
  (strategies #27) tested a new F mechanism, settlement lag. It is dev-dead on the money gate.
  - **Why F:** at 2% ÷ 1 week, F was the best-ranked family. Its basket design cannot be replayed. But an outcome that
    public data have already settled is a single-leg locked gain, and the public fill tape replays that honestly.
  - **The rule:** 1,008 city-days (11-01..11-21) gave 5,746 buckets ruled out by routine METARs, using the market's
    own rounding rule. A resting YES ask, re-placed every 6 h, filled 104 times, and every fill won: +0.12% a dollar
    (t 12.5). That is +1.5% a month on $1,000, and +0.44% at stress.
  - **Where the money is:** takers bought $1.2M of NO within 15 minutes of each report, at 98.9¢. Exploratory: 0-2
    minutes +1.8% a dollar, 2-5 minutes +0.8%, about $600 a day of gains in all. Another $1.08M was bought in the
    hour before the report, at 93.4¢. So processes acting within minutes, some on faster data than the hourly report,
    take the gain.
  - **Weeks 1 → 3:** a forward F test needs the standard 21-day stage.
  - **What is left in F:** Check B's basket and ladder scan, reporting about 11-25. Both F mechanisms need action
    within minutes, which the lab's ticks cannot give.
- 2026-11-24 (director, next screen S = 13): **E 2% → 3%, weeks 3 → 3-6.** Screen `2026-11-24-sports-favourites`
  (strategies #28): #21's cheap revive on Polymarket, which is also #16's revive (real prices, fresh events). It
  failed its luck gate, so it is dev-dead, but its evidence moves E up.
  - **Why E:** G and H ranked higher (1.0) but failed the five rules. G's locked pair needs Kalshi, and a one-legged
    Polymarket version held to resolution needs thousands of coin-flip bets to see a few cents. H on Binance cannot
    run forward from runners (`fapi` 451; funding only in monthly archives). D cannot be screened at zero tokens.
  - **The rule:** buy a game's favourite at a 90-98¢ ask from 26 h to 2 h before the start. The ask is the latest
    price a taker paid in the hour before the decision, at least the midpoint + ½¢. Games of all sports starting
    11-09..11-22, without the events #16 had sampled.
  - **Result:** 400 positions won 95.4% at a 93.9¢ mean entry: +1.3% a dollar (t 0.94 by date, 1.21 by game), stress
    +0.3%. The bank made +11.5% a month on $1,000, so gates 2-4 held; only the luck gate failed. There were 400
    positions instead of the 700-1,400 planned, so the screen could see only about +2.5-3% a dollar.
  - **Why P goes up:** at the bare midpoint the same favourites won 95.4% against 91.5¢ (+4.6% a dollar, t 3.16).
    That is the opposite of #16 (sports −8.5% at midpoints), whose final-volume filter looked ahead and whose
    midpoints could come from one-sided or wide books. With #21 (+0.27% on Kalshi), heavy favourites look fairly priced
    or a little cheap, and the real ask (2.4¢ above the midpoint on average here, partly a conservative method)
    takes most of the gap.
  - **Weeks 3 → 3-6:** at about 29 positions a day, a forward stage needs 42 days to see +2% a dollar.
  - **Next in E:** replicate #28 with the same rule on games no screen has used (10-09..11-08 less #16's quarter).
    The revive is marked cheap.
- 2026-11-25 (director, next screen S = 14): **E 3% → 2%; sports favourites closed for takers.** Screen
  `2026-11-25-sports-favourites-rep` (strategies #29) replicated #28's rule unchanged on unseen games. It is dev-dead
  on all four gates.
  - **Why E:** E (3% ÷ 4.5 weeks) was the best-ranked family that could be screened at zero tokens. G, H and A ranked
    higher (1.0) but failed the five rules (G's pair needs Kalshi, H's Binance data cannot run forward from runners,
    A is excluded), and D's judgment cannot be replayed at zero tokens. #28's revive was marked cheap.
  - **The test:** 75,046 games starting 08-01..11-08, with #16's sampled events dropped; complete midpoints and taker
    tapes. 3,065 positions on 99 dates, twice the planned 1,500.
  - **Result:** favourites won 92.4% at a 92.7¢ mean entry: −0.69% a dollar (t −1.55), stress −1.71%, bank −6.4% a
    month. Pooled with #28: −0.45% (t −1.07). #28's +1.3% was luck.
  - **What is real:** at the bare midpoint (90.7¢) the same favourites made +2.1% (t 4.54). The favourite-longshot bias
    exists on Polymarket sports, at about 2¢, and the ask a taker pays sits about 2¢ above the midpoint. Even a 1¢
    gap would leave only about +0.5% a dollar, too little for a 42-day stage to confirm.
  - **Left in E:** "nothing happens" and the YES premium, both untested, on real asks. **For K:** this premium is what
    a maker buying favourites below the midpoint would keep; on Kalshi (#20) adverse selection took it. K unchanged.
- 2026-11-25 (director, weekly map review, the first since 11-18). The evidence since then is screens #16-29, each
  logged on its day, E1's first forward days, and two checks run today (report `director-20261125-2235.md`).
  - **H 3% → 1%.**
    - E1's first 6 forward days collected funding of $0.19 against fees of $2.95 (net −0.27%).
    - `screens/2026-11-25-map-review/binance_funding.py` (zero tokens, 2026-09-01..10-31): E1's 25 coins paid 5.1% a
      year on Binance and 4.7% on OKX. E1's rule, run on each venue's own funding, collected 7.8% a year gross on
      Binance and 7.4% on OKX.
    - Of 761 Binance USDT perps in October, the median paid 6.5% a year. Three paid ≥ 90%: a natural-gas perp, which
      has no spot leg to hedge, and two thin tokens with no daily turnover in the archive.
    - So E1's verdict transfers to Binance at current funding levels (the observer's question). The bar needs about
      90% a year on notional. Revive H only when the top coins pay near that for weeks.
  - **D 4% → 2%, weeks 4-6 → 6.** The arithmetic, not a market result, answers the observer's request for D's forward
    power plan.
    - The bar's effect is about +5% a dollar: +5% a month on the bank, with money tied up about a month a bet.
    - At a per-dollar sd of about 1 (mid-priced bets held to the result), 80% power for t ≥ 2 needs about 3,200
      resolved independent forecasts. An edge of 10% a dollar needs about 800, and 15% about 360.
    - A ≤ 42-day stage resolves a few hundred to about 1,000 questions opened early enough (an estimate). With web
      research, the lab affords 160-360 Opus forecasts in four weeks (log 11-19). So no forward D design meets the power condition;
      a stage sees only an edge of about 9-16% a dollar or more.
    - A replay on questions opened after the model's cutoff (July-October 2026), with news fed point in time as in
      screens 22-23, could reach 3,200 units at about $0.02-0.06 a forecast without tools (strategy 22: $0.024).
      Screens cannot call a model, though: it needs an LLM-enabled screen workflow, which only an interactive session
      can add.
  - **A: weeks 1 → 3,** because a forward test needs the standard 21-day stage, as for F on 11-24. Its rank falls from
    1.0 to 0.33; A stays excluded.
  - **L:** the evidence cell now shows screen L1 (strategy 25). P is unchanged.
  - **F unchanged (1%):** Check B's report is not in the repository (the scan runs on the Mac, `research/`). F stays
    open until it is.
  - **Unchanged, with no new evidence since their last log line:** B, C, G, I, J, K, M, N, O. G's "venue" class does
    not close it in the end test (`tick.py` closes only on no_signal or costs, or no_answer or no_data with a proof).
  - **No new family.** No research this week showed a mechanism the map lacks.
  - **E 2% → 1%, status candidate → parked.** Screen 15, run in this review from a fresh protocol
    (`screens/2026-11-25-nothing-happens-v2/`, strategies #30), is VOID by its own rule: 241 positions, below the 300
    required, with every midpoint history and tape complete.
    - **Information only:** NO on default-NO questions won 75.5% at a 78.1¢ midpoint and an 81.7¢ entry, −8.9% a dollar
      (t −2.06 by event, −2.38 by day). The 95% interval reaches only about −0.4%. So the sample leaned against the
      "nothing happens" premium.
    - **Supply:** of 400,676 markets, 2,366 passed the text rules and about 2.4 positions a day met the entry rule. A
      42-day stage would hold about 100 and see only an edge of about 15% a dollar.
    - With #14, #16, #19, #21 and #28-29, every Polymarket or Kalshi bias measured at a real ask sat at or below
      break-even. What is left in E is a bias nobody has named yet.
  - **Ranks after the review:** G 1.0 (fails the venue and power rules), C 0.67 (exhausted), J 0.5, then A, D, F, H, I,
    K and L at 0.33, B, M, N and O at 0.25, and E at 0.22.
- 2026-11-26 (director, the observer's request): **H closed, class "costs"; P stays 1%.**
  - **Evidence:** the observer killed E1 on 11-26, when its falsifier fired at forward day 7 (strategy 31). Funding paid
    $0.31 against fees of $3.28, so net was −0.29% (stress −0.55%). Against the hold-everything control (−0.44%), t was
    1.08.
  - **Why P does not move:** the 11-25 cut (3% → 1%) already priced E1's first six days. Day 7 fired the falsifier but
    told nothing new about the funding level. P stays above zero only for a change of funding regime.
  - **Binance:** the 11-25 check (5.1% a year on Binance against 4.7% on OKX for E1's coins) carries the verdict to
    Daniel's venue. So H closes for the end test as "costs".
  - **Revive:** only when hedgeable, liquid coins pay near 90% a year on notional for weeks.
  - **Pivot rule:** not triggered. H has one dead experiment, not two in a row.
- 2026-11-26 (director, slot free, screen S = 16): **K stays 1%; nothing registered.** Screen
  `2026-11-26-sports-maker` (strategies #32) is dev-dead on its luck and stress gates.
  - **Why K:** with H closed, G (1.0), C (0.67) and J (0.5) ranked higher but have no design that passes the five rules
    and the power condition (report `director-20261126-0045.md`). In the 0.33 group, K was the only family with a
    zero-token replay, honest fills and a measured premium to keep. The design is #29's revive ("entries near the
    midpoint").
  - **The rule:** hourly from 26 h to 2 h before a game, a $10 bid ½¢ below a heavy favourite's midpoint (88-97¢),
    filled only by trade-through, on 45,379 games starting 10-01..11-23.
  - **Result:** 1,336 fills (42% of 3,206 eligible games) won 92.5% at 91.4¢: +1.21% a dollar (t 1.56), stress
    −0.42%. The bank made +7.9% a month on $1,000, so only the luck and stress gates failed.
  - **What is real:** the same games at their first eligible midpoint made +2.8% a dollar (t 5.57), the favourite
    premium for the third time. A taker at the midpoint + 2¢ made +0.2%.
  - **Why it fails:** games that never filled made +3.7% at that midpoint, and filled ones +1.5%. A slow maker keeps
    about 1% a dollar over a taker, as in #20 and #26.
  - **Power:** a 42-day stage would have about 30% power at +1.2% a dollar. So even a lucky pass here could not be
    confirmed forward.
  - **What is left in K:** liquidity rewards, and cancelling bids within minutes of bad news. Both need minute-level
    quoting, which the lab cannot run or replay.
  - **E unchanged (1%):** the midpoint premium is real (#28, #29, #32), but neither takers nor slow makers keep it.
- 2026-11-26 (director, next screen S = 17): **F 1% → 0.5%.** Screen `2026-11-26-dead-buckets-fast` (strategies
  #33), the revive of #27, is dev-dead on its money gates.
  - **Why F:** G (1.0), C (0.67) and J (0.5) ranked higher, but none had a design that passes the five rules and the
    power check (report `director-20261126-0505.md`):
    - G one-legged (Kalshi's price only as a signal): 80% power needs an edge of about 10-18% a dollar at mid
      prices, or about 5% on heavy favourites;
    - C is exhausted and cannot be replayed at zero tokens;
    - J has no Binance options data reachable from runners, and needs a daily Sharpe of about 0.44.
    In the 0.33 group, only F and L could be screened; F had the stronger measured mechanism (#27). Its revive ("act
    within minutes of each report") can be replayed honestly: aviationweather.gov records when it published each
    report, and the tape records every fill.
  - **The rule:** one minute after publication, a NO bid at 99.7¢ on each ruled-out bucket, $50 a bucket.
    - It fills only from NO that takers bought at ≤ 99.7¢ after the decision, half of each trade, always at 99.7¢.
    - $1,000 bank; target dates 10-29..11-24; 1,295 city-days and 7,405 ruled-out buckets.
  - **Result:** 159 fills, all won: +0.30% a dollar, but only $2,198 filled in 27 days, so +0.73% a month (stress
    +0.07%, the 6 fresh dates +0.69%).
  - **Why it fails:** the race ends before the report is public. Takers bought $2.4M of NO before publication, at 95¢
    on average. From the first minute after it, NO traded at 99.8-99.9¢, and only about $33k changed hands at ≤ 99.7¢
    in 27 days.
    - #27's delay table measured from the report's time stamp, not from publication. Publication comes 0.5-16 minutes
      later (3-4 at US airports), so the "first 5 minutes" it saw had mostly gone to traders with faster sources.
  - **P 1% → 0.5%:** settlement lag is closed at any speed the lab can record. What is left in F is Check B's basket
    and ladder scan, whose report is still not in the repository. A locked basket needs simultaneous asks, which no
    replay can show.
- 2026-11-26 (director, next screen S = 18): **L 1% → 0.5%.** Screen `2026-11-26-wallet-follow-fast` (strategies
  #34), #25's revive, is dev-dead on all five gates.
  - **Why L:** with F at 0.5% (rank 0.17), the best ranks were G 1.0, C 0.67, J 0.5 and then A, D, H, I, K and L at
    0.33. G, C and J still have no design that passes the five rules and the power check (reports 11-26 00:45 and
    05:05). In the 0.33 group:
    - A is excluded, H is closed, I died on costs, and D needs a model;
    - K's revive (cancel a bid within minutes of bad news) cannot be replayed honestly. A trade-through fill on a bid at
      the best bid means the price fell in that same minute, so a cancel rule at 1-minute grain protects nothing;
    - L's revive could be replayed at zero tokens, so L won. N (0.25) was the next candidate.
  - **The rule:** each wallet was scored on what a follower made buying its first buy in each event 2 minutes later,
    at the 1-minute midpoint + 1¢ and the taker fee, held to the result (Aug 1 - Sep 24, markets closed by Sep 30).
    The 50 best by t, out of 1,723 eligible wallets, were followed the same way in Oct 1 - Nov 15, with 50 random
    eligible wallets as the control. The selection's hash was logged before any test request.
  - **Result:** 14,299 copies on 8,523 events from 39 active wallets lost −3.13% a dollar (t −3.76), −5.60% at stress.
    The control lost −2.90% (Welch t 0.08). In formation the followed wallets had made +32.5% a dollar.
  - **Information:** copies 1, 2 and 10 minutes late lost −2.2%, −3.1% and −4.4%. The buys lead the price for
    minutes, by less than a follower's costs. 96% of the copies were in sports-fee markets; the 517 others made +8.5%
    (t 1.59), a sub-group seen after the data.
  - **P 1% → 0.5%:** two selections, one on own profit (#25) and one on a follower's profit (#34), both copied no
    better than random wallets. What is left in L is speed in seconds, which the 1-minute midpoint history cannot
    replay, or a new way to select wallets.
- 2026-11-27 (director, next screen S = 19): **N 2% → 1%.** Screen `2026-11-27-weekend-stock-perps` (strategies #35)
  tested a mechanism no row had named: the weekly closure of the US stock market, while Binance's stock perps trade
  on. It is dev-dead on its luck and money gates.
  - **Why N:** G (1.0), C (0.67) and J (0.5) still had no design that passes the five rules and the power check
    (reports 11-26). In the 0.33 group, A is excluded, H is closed, I died on costs, D needs a model, and K's revive
    cannot be replayed honestly (report 11-26 15:17). In the 0.25 group, B needs about 1,000 events, M needs a model
    and O is dead. N had never been tested and its data answer from runners, so it won the first tie-break.
  - **Mechanics (probe, no result read):** the stock-perp index keeps moving through the weekend, following Binance's
    own book; funding settles every 8 h, weekends included (interest part 0%, cap ±2%); an overnight venue feeds the
    index on weeknights. So the only closure is Friday 20:00 ET to Sunday 20:00 ET, and CME futures reopen at
    18:00 ET with market-wide news only.
  - **The rule:** each Sunday at 20:00 UTC, among 136 US single stocks (ETFs, crypto-linked names, pre-IPO and
    unidentified tickers excluded before the data), sell the fifth whose perps rose most since the last session's
    20:00 ET (demeaned, divided by 20-day volatility, hourly VWAPs) and buy the fifth that fell most; $1,500 a side on
    $1,000; exit at Monday 10:00-11:00 ET; 0.10% a side, stress 0.20%; funding as settled.
  - **Result:** 24 weekends (06-14..11-22), 364 positions: +$11.17 a weekend (t 1.00), +4.86% a month (+2.90%
    without the best weekend), stress +2.25%. Halves +16.4% and −6.6% a month; the last three weekends lost $229.
  - **Information:** the Monday move fell back by about half of a name's relative weekend move (slope −0.48,
    t −1.48), so a reversal may exist, but the book's P&L also moved against the SPY perp (corr −0.51): ranking on
    weekend moves picks names by beta times the weekend's market move.
  - **Why P falls:** a design with one unit a week cannot reach power. At the observed per-weekend Sharpe of 0.20,
    t ≥ 2 needs about 100 weekends, and a 42-day stage holds 6 (it would need a Sharpe of 1.16). The rest of N
    (turn of month, overnight drift, rebalancing) is known and small, and Binance's stock perps trade the stock on
    weeknights, so there is no other closure to exploit.
  - **Ranks now:** G 1.0, C 0.67, J 0.5; A, D, H, I, K at 0.33; B, M, O at 0.25; E 0.22; F and L 0.17; N 0.13.
- 2026-11-27 (director, slot free; screens S = 20 and 21): **I 1% → 0.5%, closed (costs); N 1% → 0.5%.** Nothing
  registered.
  - **New information: Polymarket runs its own perpetual futures** (`api.perpetuals.polymarket.com`, keyless from a
    runner; public since 2026-08-01). 91 markets: about 45 coins, 35 stocks, gold, silver, oil, indices, pre-IPO
    (Anthropic) and GPU-rental perps. Hourly funding, 24/7 trading, taker 0.05%. It blocks the US, Canada, sanctioned
    countries and occupied Ukrainian regions, not the rest of Ukraine, so Daniel can use it.
  - **Why I:** G (1.0), C (0.67) and J (0.5) still had no design that passes the five rules and the power check. In
    the 0.33 group, A is excluded, H closed, D needs a model and K cannot be replayed. A new retail venue that Daniel
    can use was new information for I, whose only evidence was the 11-18 check on three other venues. N's weekend
    closure got a second, market-neutral test on the same data.
  - **Screen 36 (I), dev-dead:** a daily book of up to 5 pairs with the largest trailing 7-day funding spread
    (≥ 25% a year), short the dearer venue and long the other, made +0.48% a month on $1,000 over 109 days (t 0.61),
    −1.42% at stress. The spreads were there (10.6% a year on average in absolute value; 11% of pair-days ≥ 25%), but
    they faded within days of entry.
  - **Screen 37 (N), void:** only 4 of 16 weekends had a gap of 0.6% between the two venues' prices of one stock.
    The mean gap was 0.12%, below a 0.4% round trip.
  - **For K:** Polymarket Perps pays makers $100-325 a day a market ($3,000 for Anthropic until 11-30), but only to
    firms with ≥ 1% of their tier's maker volume, $1,000-5,000 a side within 0.10%, and 50-70% uptime: the
    minute-level quoting the lab cannot run. K unchanged.
  - **Ranks now:** G 1.0, C 0.67, J 0.5; A, D, H, K at 0.33; B, M, O at 0.25; E 0.22; F, I, L at 0.17; N 0.06.
- 2026-11-27 (director, next screen S = 22): **G 2% → 0.5%, weeks 2 → 6, tokens low → 0, status candidate → closed
  (costs).** Screen `2026-11-27-kalshi-signal` (strategies #38) tested the only G design Daniel could trade: Kalshi's
  public prices as a signal, Polymarket as the venue. It is void, and its information and two exploratory checks show
  why.
  - **Why G:** it was the top of the map and the only never-tested family with zero-token data. Earlier runs had set
    it aside on a rough power count (11-26 05:05); this run replaced that guess with real counts. C, J and the rest
    had no design that passes the five rules (reports 11-26 and 11-27).
  - **The rule:** hourly from 26 h to 2 h before a game, when a team's Kalshi mid was 85-97¢ and Polymarket's midpoint
    sat ≥ 2¢ under Kalshi's bid, rest a Polymarket bid at Kalshi's bid − 1¢ for an hour, filled only by trade-through
    (#32's rule), plus the taker fee. 3,639 games matched by names and times (NBA, NHL, NFL, college football, men's
    and women's college basketball), starts 09-29..11-24.
  - **Result:** 1,074 bids, 14 fills (1.3%), all won: VOID (150 needed), +1.0% a month on $1,000.
  - **Information:**
    - 395 games signalled, all in college sports, with a mean gap of 7.2¢. At their first signal, Polymarket's
      midpoint returned +13.4% a dollar (t 8.72), Kalshi's bid +4.4% (t 3.07), and band games that never signalled
      +0.6% (t 0.42).
    - So Kalshi prices these games far better than Polymarket's quoted midpoint.
  - **Why it is not money (exploratory, after the verdict):**
    - Only 15 of the 395 games traded at all on Polymarket in the hour after the signal.
    - Live at 11:00 UTC, Polymarket's best ask sat above Kalshi's bid on 52 of 54 heavy favourites (median +3¢) and
      never 1¢ below.
    - The cheap midpoints were wide books nobody traded in; a buyer on Polymarket pays more than Kalshi's bid.
  - **Class "costs"** (a signal at the midpoint that the spread erases). The strategy row is `no_answer`, as the
    protocol set for a void screen. The locked pair stays blocked by venue.
  - **Ranks now:** C 0.67, J 0.5; A, D, H, K at 0.33; B, M, O at 0.25; E 0.22; F, I, L at 0.17; G 0.08; N 0.06.
- 2026-11-27 (director, next screen S = 23): **L 0.5% → 0.3%.** Screen `2026-11-27-fresh-wallets` (strategies #39)
  tested a mechanism no row had named, the insider signature: a wallet a few days old placing a large bet. It is void,
  and its information leans nowhere.
  - **Why L:** C (0.67) and J (0.5) still have no design that passes the five rules (reports 11-26 and 11-27). In the
    0.33 group:
    - A is excluded and D needs a model.
    - H's revive needs funding near 90% a year for weeks; the 11-25 check found about 5%, so it cannot hold yet.
    - K's revive (cancel #32's bids when Kalshi's price drops first) can be replayed, but fails the forward power
      check. By estimate (#32's fill rate on the leagues Kalshi lists, fewer after cancels), a 42-day stage holds about
      250-300 fills, which give about 55-65% power even at +4% a dollar (sd about 0.3 a dollar at 92¢), the most the
      midpoint premium (+2.8-3.7%) allows.
    In the 0.25 group B lacks units, M needs a model and O is dead. In E (0.22), what is left is single-feature taker
    rules (excluded) or "nothing happens" (too rare). In the 0.17 group F needs speed and I is closed. L had a new
    mechanism with zero-token data.
  - **Probe:** the Data API v2 global tape filters by size (`filterType=CASH`): about 7,400 taker buys ≥ $1,000 a day.
    In the 24 h to 11-27 19:40, 106 of 1,628 large buyers were new wallets, 52 of them outside sports and up/down.
  - **The rule:** each wallet's first taker buy of ≥ $1,000 at 5-90¢ in a market outside sports, crypto prices and
    weather, with a scheduled end within 7 days. If the wallet's earlier trades (at most 20) all fell in the week
    before, copy it 2 minutes later at the midpoint + 1¢ plus the fee, held to the result. Control: established
    wallets' first such buys.
  - **Result:** the global tape reached back only to 09-30, so buys 09-30..11-17 (48 days). Of 700 new-wallet signals,
    the 682 scored copies fell in 67 events (150 required): VOID. Copies made +2.7% a dollar (t 0.13), −12.8% without the best event (Serbia's
    parliamentary election), −1.6% at stress. Established wallets' copies made −4.9% (t −0.86).
  - **Why P falls:** fresh wallets bet large mostly on elections, about 1.4 separate events a day. A 42-day stage would
    hold about 60, enough to see only an edge of about 54% a dollar. That leaves L with no route that has the units.
  - **Ranks now:** C 0.67, J 0.5; A, D, H, K at 0.33; B, M, O at 0.25; E 0.22; F, I at 0.17; L 0.10; G 0.08; N 0.06.
- 2026-11-28 (director, next screen S = 24): **J: status candidate → blocked (data); P stays 2%.** No screen ran: no
  candidate passed the five rules and the power check (report `director-20261128-0256.md`).
  - **Probe** (`screens/2026-11-28-director-probes/`, coverage only): of Daniel's venues only Binance lists options.
    From a US runner its options API (`eapi`) answers HTTP 451. data.binance.vision's hourly option summaries (best bid
    and ask, IVs) end on 2023-10-23; only Binance's BTC and ETH volatility index (one value a second) is current. So
    J on Binance can be neither replayed after 2023 nor run forward from runners; it needs the Mac fetcher.
  - **P unchanged:** no new evidence on the premium itself. Power is unchanged too: daily units in a 42-day stage need
    a daily Sharpe of about 0.44, and #17 measured −0.44 on BTC 1-day straddles.
  - **Research for a new family, none found** (sources in the report):
    - Lighter's liquidity pool, which takes the other side of traders on Walt's venue: about 15-47% a year at various
      dates, and 26.5% a year over the last 30 days across Lighter's vaults (Trading Strategy). That is under the
      +5% a month bar, deposits need staked LIT, and nothing shows Walt offers them.
    - Settlement discount (arXiv 2605.31431): near-certain Polymarket contracts trade at about 3-7% a year below
      their payout, too small for the bar.
    - Other 2026 papers: NBA arbitrage measured from order-book snapshots (needs speed, like F) and Bitcoin thresholds
      against option prices (#10's mechanism, dead).
  - **Ranks now:** C 0.67 (exhausted), J 0.5 (blocked, data); A, D, H, K at 0.33; B, M, O at 0.25; E 0.22; F, I at
    0.17; L 0.10; G 0.08; N 0.06. None of these has a design that passes the five rules and the power check today
    (report, section 1).
- 2026-11-28 (director, slot free): **no P changes; no screen; nothing registered.** Checks for new information
  (`screens/2026-11-28-slot-probes/RESULT.md`, coverage and levels only; report `director-20261128-1145.md`):
  - **H:** E1's 25 coins paid a median 1.7% a year over the last 30 days on OKX, none ≥ 50%, below the 11-25 check
    (about 5%). The revive condition (about 90% for weeks) is further away. P stays 1%.
  - **I:** Walt's venue, Lighter, publishes every symbol's current funding on Lighter, Binance, Bybit and
    Hyperliquid. On 47 perps with ≥ $1M daily volume, the gap to Binance had a median of 3.5% a year (90th
    percentile 20%), 3 at ≥ 30%. Lighter's and Polymarket Perps' coin funding sits at their floors (10.5% and 11.0% a
    year). Family I stays closed, now checked on all three of Daniel's perp venues. P stays 0.5%.
  - **G, new route:** Binance Wallet has offered prediction markets since 2026-04 (Predict.fun on BNB Chain, which
    lists Polymarket's condition ids on each market) and Event Rush since 05-25 (42.space bonding curves). So a pair
    of venues open to Daniel exists for the first time. But Predict.fun's API answers 401 without a key (hard rule 2),
    its order book is off-chain, and its TVL is $8.4M against Polymarket's $318M; 42.space has no public API or volume
    found. Status: closed (costs) on Kalshi, blocked (data) on Binance Wallet. P stays 0.5%: a venue that copies
    Polymarket's markets, with market makers who can see both, is unlikely to leave gaps a slow lab can buy.
  - **Polymarket Perps:** GPU-rental perps (H100 from 11-26, B200 and B300 from 11-27) and an OpenAI perp (11-28) are
    new; with one to three days of history, nothing on them can be replayed yet.
  - **No new family.** Event Rush's bonding curves are a venue for a G design (a sharp price elsewhere as the signal),
    not a new mechanism; without data it gets no row.
  - **Ranks unchanged:** C 0.67, J 0.5; A, D, H, K at 0.33; B, M, O at 0.25; E 0.22; F, I at 0.17; L 0.10; G 0.08;
    N 0.06.
- 2026-11-28 (director, next screen S = 24): **new family P (token unlocks), added at 2% and cut to 0.3% by its screen;
  F unchanged (0.5%) after a probe of dispute discounts.** Report `director-20261128-1227.md`.
  - **Why a new family:** C, J, A, D, H and K ranked higher but have no design that passes the five rules (reports
    11-28 02:56 and 11:45). Two mechanisms no row named were probed at zero tokens (coverage only):
    - **Dispute discount (F):** buy the likely winner after someone disputes a Polymarket resolution
      (`screens/2026-11-28-dispute-discount/RESULT.md`). The adapters' reset events gave 591 disputed markets in 30 days
      but only 140 events (4.7 a day, 111 of them sports side markets, median lifetime volume $58), and the runners'
      free Polygon RPC reaches only 30 days back. A stage could see only about 8.5% a dollar, about six times the
      money bar's effect, so it was set aside before a protocol. F's P stays 0.5%.
    - **Token unlocks (new family P, 2% ÷ 6 weeks = 0.33):** research for the mechanism: press coverage of Keyrock's
      study (about 16,000 unlocks, about 90% followed by declines, pressure from about 30 days before); a small
      backtest found a systematic short not robust. DefiLlama's public unlock schedules answer keyless from runners.
      At 0.33 it tied A, D, H and K, which fail the five rules; P was never tested, so it won the tie-break.
  - **Screen 24, dev-dead (strategies #40):** 437 insider and private-sale cliffs of ≥ 1% of scheduled supply on 61
    tokens, shorted 14 days before the date against an equal-weight basket of the other unlock-schedule tokens:
    +0.64% an event (t 0.65), stress +0.24%, +2.5% a month on $1,000. The tokens fell 4.0% in the run-up and their
    peers 2.7%; the two weeks after the unlock made the same +0.64%.
  - **P 2% → 0.3%, status closed (no signal):** the run-up carries no pressure beyond the peers' drift, and about 20
    events a month pass the rules, so a 42-day stage could see only about 11% an event.
  - **Ranks now:** C 0.67, J 0.5; A, D, H, K at 0.33; B, M, O at 0.25; E 0.22; F, I at 0.17; L 0.10; G 0.08;
    N 0.06; P 0.05.
- 2026-11-28 (director, next screen S = 25): **new family Q (stale stock binaries outside exchange hours), added at
  2%; P stays 2% after its screen, dev-dead on the luck gate alone.** Report `director-20261128-2003.md`.
  - **Why a new family:** C (0.67), J (0.5) and A, D, H, K (0.33) still fail the five rules (reports 11-28). A coverage
    probe (`screens/2026-11-28-stock-binaries/probe*.py`, no prices) found Polymarket's daily stock and index "Up or
    Down" markets: 4,964 from 04-01 to 11-27 (about 30 a trading day, median volume $1,800), each resolved on the
    official close against the previous close and listed about 32 h ahead, so they trade while the exchange is shut;
    takers traded before the open in 57 of 80 sampled markets. Binance's stock perps trade around the clock. No row
    named this mechanism. At 2% ÷ 6 weeks Q tied A, D, H and K and was never tested, so it won the tie-break.
  - **Screen 25 (strategies #41):** on 17 tickers with a same-instrument Binance perp, buy the side the perp's move
    since the close favoured (P = Φ(r ÷ σ√f)) at the first of 17, 21, 01, 05 and 09 ET where its edge over the
    evidenced ask was ≥ 8¢. 186 positions on 100 dates: +25.2% a dollar, t 2.38 by date (bar 2.54), stress +21.8%,
    +14.8% a month on $1,000; the money, stress and not-one-bet gates held.
  - **Information:** the model beat Polymarket's midpoint at 15,989 decision times (Brier 0.2270 vs 0.2320, t 3.54 by
    date), most clearly on ETFs (t 4.3) and at 21:00 and 09:00 ET. At the midpoint + 1¢ without trade evidence the rule
    made +32.2% a dollar on 836 positions (t 5.42).
  - **Exploratory, after the verdict:** the taker rule made +36.5% a dollar in April-August (136) and −5.7% in
    September-November (50), while the midpoint version stayed positive in every month. Evidenced asks thinned
    (36% of decision times in April, 17.5% in November) and were small (median $6.68).
  - **Why P stays 2%:** the lag is measured and persistent at the midpoint, which no other open family can show; the
    taker version faded, and at about 1.1 positions a day a stage could not confirm it. What could pass is entries near
    the midpoint with more units: a maker bid at the midpoint filled by trade-through (#32's fill rule, which Data API v2
    makes honest) over all daily stock and index markets. That is the next screen.
  - **Ranks now:** C 0.67, J 0.5; A, D, H, K, Q at 0.33; B, M, O at 0.25; E 0.22; F, I at 0.17; L 0.10; G 0.08;
    N 0.06; P 0.05. Q is the only one of these with a design that passes the five rules.
- 2026-11-29 (director, next screen S = 26): **Q 2% → 0.3%, status candidate → parked.** Screen
  `2026-11-29-stock-binaries-maker` (strategies #42), #41's cheap revive, is dev-dead on its luck, money and
  not-one-bet gates. Report `director-20261129-0850.md`.
  - **Why Q:** C (0.67), J (0.5) and A, D, H, K (0.33) still fail the five rules (reports 11-28); Q tied at 0.33 and
    was the only family with a design and a cheap revive.
  - **Power before data:** screen 25's unexecutable midpoint + 1¢ version had a per-date Sharpe of 0.43 (t 5.42 over
    157 dates). A 42-day stage holds about 28 trading dates, so 80% power at t 2.0 needs about 0.54. The protocol
    made that a mechanical registration test.
  - **The rule:** every full hour from 17:00 ET on the previous trading day to 09:00 ET on the target day, a bid at
    the favoured side's midpoint (rounded down to the cent) when the screen-25 perp model beat it by ≥ 8¢, resting an
    hour, filled only by trade-through on the full tape; up to $50 a market. Universe: the 17 own-perp tickers plus
    SPX, NDX and RUT (SPY, QQQ, IWM perps); 2,815 markets, target days 04-01..11-27.
  - **Result:** 721 fills on 467 markets (32% of 1,461 quoted), 147 dates: +2.2% a dollar (t 0.22), +4.1% a month on
    $1,000, −4.7% without the best date; stress +1.2% a dollar. A coin-flip-side maker with no signal lost −8.8% a
    dollar (t −3.45).
  - **Adverse selection again (#20, #26, #32):** at the first quote's price, markets never filled returned +46.6% a
    dollar (t 10.0) and filled ones +19.6%; the fills, at their own prices, +2.2%. Fills in the half hour before the
    open lost −56.6% a dollar (61). Months alternated: Aug +42%, Sep −36%, Oct −31%, Nov −12%.
  - **The lag holds on unseen instruments,** weakly: on SPX, NDX and RUT the model's Brier beat the midpoint at 6,904
    hourly decisions, t 1.43 by date.
  - **Why P falls to 0.3%:** both executions the lab can replay lose the midpoint gap, and a forward stage needs a
    per-date Sharpe above what even the unexecutable version showed. One cheap revive is recorded (cancel within the
    minute the perp turns; the perp's 1-minute bars and the tape's seconds make it replayable), but adverse selection
    in the half hour before the open (probably from traders who watch the real stock) would survive it.
  - **Ranks now:** C 0.67, J 0.5; A, D, H, K at 0.33; B, M, O at 0.25; E 0.22; F, I at 0.17; L 0.10; G 0.08;
    N 0.06; Q, P 0.05.
- 2026-11-29 (director, slot free): **J 2% → 0.5%, status blocked (data) → closed (no signal); nothing registered.**
  Report `director-20261129-1751.md`.
  - **New information:** the Mac fetcher has recorded Binance's option marks and quotes since 11-28 23:00, which lifts
    J's data block for a forward record (there is still no history after 2023-10).
  - **Level check** (`screens/2026-11-29-binance-options-level/`, 15 hourly records, levels only, no rule replayed):
    at the money, the nearest expiry's bid sat below 30-day realized volatility on BTC (−9.8 points), ETH (−6.5), BNB
    (−16.3), SOL (−13.4) and DOGE's weekly (−2.4); XRP's weekly +4.0. Binance's marks matched Deribit's trade IVs at
    the same hours (BTC +2.0 points, ETH −0.3). Gold and silver options showed no real bids.
  - **Why J closes:** a seller hits the bid, and on every coin with daily options the bid carried no premium over
    realized volatility, as #17 found on Deribit over a year. A 42-day stage of daily units needs about 9 points after
    costs (log 11-19). Seventeen hours of weekend quotes are a level comparison, like H's on 11-25, not a test; the
    revive condition (1-day bids ≥ 9 points above realized for weeks) is now visible in the Mac record.
  - **Mac record:** option marks and quotes every 6 hours instead of hourly (hourly added about 3.5 MB a day to git),
    enough to watch the revive condition.
  - **Ranks now:** C 0.67; A, D, H, K at 0.33; B, M, O at 0.25; E 0.22; F, I at 0.17; J 0.13; L 0.10; G 0.08; N 0.06;
    Q, P 0.05. None has a design that passes the five rules and the three registration conditions (report, section 1).
- 2026-11-29 (director, next screen S = 27): **Q 0.3% → 0.1%, status parked → closed (costs).** Screen
  `2026-11-29-stock-binaries-cancel` (strategies #43), #42's cheap revive, is dev-dead on its luck gate alone. Report
  `director-20261129-1837.md`.
  - **Why Q:** no family ranked above it had a new mechanism or a revive condition that holds (report 11-29 17:51,
    section 1). Q's revive was the only one marked cheap, and the end test counts an untried cheap revive. The protocol
    said before the data that even a pass would most likely fail the registration test (a stage needs a per-date Sharpe
    of about 0.54; the unexecutable midpoint version had 0.43).
  - **The rule:** screen 26's hourly bids unchanged, plus a cancel at the first Binance 1-minute bar whose close puts
    the model's edge below the 8¢ that placed the bid, effective 1 s later (60 s at stress).
  - **Result:** 505 fills on 129 dates, +10.7% a dollar (t 0.84 by date; bar 2.57), +11.4% a month on $1,000, stress
    +9.9%; the same bids without cancels +1.8% a dollar. Per-date Sharpe 0.074, projected t in a 42-day stage 0.35.
  - **What the cancel did:** fills from bids that were later cancelled lost −10.4% a dollar, fills from bids never
    cancelled made +28.3%; the pre-open half hour fell from −56.6% to −16.0% a dollar. So a minute-level maker keeps
    part of the gap, but with about two filled markets a date at a 34¢ mean price the date P&L is mostly noise, and
    September-November lost (−10.4% a dollar), as the taker version faded from September.
  - **Why Q closes:** a taker, a resting bid and a bid cancelled within the minute all fail. At this per-date Sharpe even
    six months of forward data would give a t of about 0.7, so no length the charter allows could confirm it. The protocol
    set "closed (costs)" for a fail before the data.
  - **Ranks now:** C 0.67; A, D, H, K at 0.33; B, M, O at 0.25; E 0.22; F, I at 0.17; J 0.13; L 0.10; G 0.08; N 0.06;
    P 0.05; Q 0.02. No family has a cheap revive or a design that passes the five rules (report, section 1).
- 2026-11-30 (interactive session, Daniel's word): **Kalshi is a charter venue.** Daniel added it to registration
  condition 1 ("Walt, Binance, Polymarket or Kalshi"). No P changes here; the director re-judges at its 12-02 map
  review the rows that were blocked only by "Kalshi is not open to Daniel":
  - **Strategy 21 / E3** (Kalshi sports favourites, 90-98¢): stopped after one day on the venue belief, with no verdict
    on the idea. Its dev screen was +0.27% a dollar (t 0.21) and −0.8% at stress, so the venue was never its only
    obstacle; `plain.json` still files it under "venue".
  - **G, the locked Polymarket-Kalshi pair:** its note says "needs a Kalshi account (US only)". The fee hurdle (about
    3¢, 11-18 log) and screen 38's evidence that the gap lives in books nobody trades still stand.
- 2026-11-30/12-01 (director, slot free, screen S = 28): **E 1% → 0.5%; nothing registered.** Report
  `director-20261201-0010.md`; screen `2026-11-30-kalshi-yes-premium` (strategies #44), dev-dead on all five gates.
  - **Why E:** Kalshi became a charter venue on 11-30, and its public API keeps every market's bid and ask, so a taker
    can be replayed at real prices across the exchange. C, A, D, H and K ranked higher but still fail the five rules
    (reports 11-29). Research named a Kalshi mechanism the map listed as untested in E, the YES premium: Becker's
    72.1M-trade analysis (NO beat YES at 69 of 99 price levels; at 1¢ YES −41%, NO +23%) and Bartlett & O'Hara (traders
    overbet YES in markets that mostly settle NO).
  - **The rule:** at the first full hour from 24 h to 6 h before each market's expected expiration, buy 5 NO
    contracts at 1 − YES bid when it is 85-98¢ and the spread ≤ 5¢, Kalshi's fee rounded up, held to settlement.
    551,936 candidate markets (expirations 11-06..11-27), 54,438 eligible positions.
  - **Result:** NO won 91.1% at a 92.5¢ mean ask: −2.09% a dollar (t −10.5 by date), stress −3.1%. At the midpoint with
    no fee +0.12% (t 0.58): Kalshi priced cheap YES fairly in November 2026, and a taker's half-spread and fee (about
    2.2¢ a dollar) are the loss. YES at its ask on the same markets lost −20.8%. Sports carried 97% of the positions
    (−2.15%); the rest broke even (+0.03%, n 1,476).
  - **Why P falls:** the published Kalshi asymmetry (2021-2025 trades) does not show at today's midpoints, and the
    lab's fifth real-price measurement of a prediction-market bias is the worst. Strategy 21's "venue" block is gone,
    but its screen was break-even (+0.27%, stress −0.8%) and this screen's game-winner series lost −1.24% (n 2,048), so
    it would not pass the registration screen condition; the 12-02 review should reclass it.
  - **Ranks now:** C 0.67; A, D, H, K 0.33; B, M, O 0.25; F, I 0.17; E 0.11 (0.5% ÷ 4.5); J 0.13; L 0.10; G 0.08;
    N 0.06; P 0.05; Q 0.02.
- 2026-12-02 (director, lead directive and slot free): **Q: status closed (costs) → being measured; new family R at
  0.5%; candidates added to F and N; no P changes.** Report `director-20261202-0015.md`.
  - **Q:** the measurement of #41 at the recorded ask was frozen at 00:21 UTC (`screens/2026-12-02-stock-binaries-book/`,
    commit a8532e3), before any file of the order-book record was opened. Gate from screen 25's own units
    (`screens/2026-12-02-notes-stock-binaries-power/`): a 180-day stage (122 trading days) holds the units the Length
    rule needs only at ≥ 2.80 fills a trading day. A first look at the record's shape after the freeze
    (`screens/2026-12-02-notes-bookdata-shape/`, no prices): 15 of the 17 tickers have daily markets now (QQQ and TTWO
    are not listed), so 15 markets a target day. P stays 0.1% until the measurement reports; the window ends about
    12-16.
  - **R, partly published outcomes (new, 0.5%, 26 weeks):** the lead's first candidate. Weekly units make a stage long,
    and outcomes fully settled by public data were taken within minutes (#27, #33), so only a large gap could pass.
  - **F (linked contracts) and N (overnight return of stock perps):** the lead's other two candidates, recorded as each
    family's one remaining screen. Family P values unchanged: neither has new evidence yet.
  - **Coverage probes for the next screens (counts only, no prices):** Kalshi settles about 1,100 events a day with a
    nested "above X" ladder (F), and 40 weekly series outside sports hold ≥ 40 settled weeks (R; TSA check-ins 281).
  - **Ranks now:** C 0.67; A, D, H, K 0.33; B, M, O 0.25; F, I 0.17; J 0.13; E 0.11; L 0.10; G 0.08; N 0.06; P 0.05;
    Q 0.02; R 0.02. Of the candidates with a screen to run, F's linked contracts rank first (0.17), then N's overnight
    perps and R (0.02-0.06).
- 2026-12-02 (director, next screen S = 29): **F 0.5% → 0.2%, status open → closed (small).** Screen
  `2026-12-02-linked-contracts` (strategies #45) is **VOID: units 0 < 30**. Report `director-20261202-1055.md`.
  - **Why F:** the best-ranked family with a design (0.17); C, A, D, H, K, B, M and O have none (reports 11-28..12-02).
    The lead's "linked contracts" was F's last candidate. Mechanism new to the rows: Kalshi's nested strike ladders (#15
    scanned Polymarket's baskets and date ladders).
  - **The rule:** in a Kalshi event whose "above X" (or "below X") markets differ only in the threshold, when the
    higher strike's YES bid exceeded the lower strike's YES ask by more than both one-contract taker fees (rounded up
    to the cent) at an hourly quote, buy the lower YES and the higher NO at the next hour's quotes if still crossed;
    one contract a leg, each market once; decision hours 11-24..11-30.
  - **Result:** 8,237 ladder events (190,709 markets), 350,362 ladder event-hours: 1 signal (0.003 per 1,000), not
    crossed an hour later, so 0 fills. With fees not rounded (a large order): 7 signals, 2 fills, +0.44% a month.
    Decisions every 4 hours: 0 signals. 85% of valid quotes were 2¢ wide or wider.
  - **Why F closes as `small`:** its only real gains were settlement lag (#27, #33: +1.50% and +0.73% a month), and
    locked gaps last under 10 minutes on Polymarket (#15) and almost never appear at Kalshi's hourly quotes (#45). The
    screen row itself is `no_answer` (void), as the director's rules set; the family closes on #27 and #33.
  - **R, coverage (no value read):** tsa.gov's checkpoint table, EIA's weekly gasoline series and New York's MTA
    ridership API answer keyless from a runner; AAA shows only today's average; RealClearPolling answers 403. P
    unchanged.
  - **Ranks now:** C 0.67; A, D, H, K 0.33; B, M, O 0.25; I 0.17; J 0.13; E 0.11; L 0.10; G 0.08; F 0.07; N 0.06;
    P 0.05; Q 0.02; R 0.02. Of the lead's candidates, N's overnight perps (0.06) and R (0.02) remain, one screen each.
- 2026-12-03 (director, weekly map review, the second; the observer's 12-03 requests 1 and 3). Evidence since the 11-25
  review: screens #30-45 and E1's death, each logged on its day; the 12-01 charter changes (stages of 21-180 days,
  executable fills, no spend ceiling); TimeSeek's table, read today; and a survey of new Polymarket questions
  (`screens/2026-12-03-notes-map-review/`, shape only: listing, lives, live spreads; no outcome, no rule replayed).
  Report `director-20261203-1330.md`.
  - **P and Weeks redefined** (observer item 1): P is now the chance that the best test the lab can start within about
    a month passes its first stage; Weeks counts that test's forward stage (3-26 weeks). A closed family shows Weeks
    "—" and joins the ranking only when its revive condition holds, so a closed family no longer outranks an open one.
  - **A 1% → 0.1%:** no test since 11-25; #7's only revive needs maker fills, which the 12-01 fill rule does not count.
  - **B 2% → 0.1%:** the proof holds under 180-day stages: #8 needs about 1,000 events, and a stage holds about 70.
  - **C 2% → 0.2%:** TimeSeek's table: Claude Opus 4.5 with web search lost to Kalshi's price late in a market's life
    (Brier skill −0.83 the day before the close, −0.17 at 75%), as #11-13 found. What is left of C is D.
  - **D stays 2%; weeks 6 → 26; status blocked on power → candidate.** The 12-01 rules lift the
    11-25 block: a 180-day stage and no spend ceiling. Survey: about 28 new question events a weekday hold a Yes/No
    market with a 14-150-day life and a book ≤ 6¢ wide (weekends about a tenth); a bet at 35-92¢ has an sd of about
    0.61 a dollar; with holds of about 45 days the bar's effect is about +10% a dollar at stress costs, so
    ((2.0 + 0.84) × 0.61 ÷ 0.10)² ≈ 300 resolved bets. A stage forecasting 8-12 events a day holds about 350-650 bets
    if 30-50% of forecasts bet; that share is the unmeasured number. TimeSeek's early edge (+0.167 Brier skill at 1% of the life) is before
    costs, and new Polymarket books are thin (median spread 12¢), so P does not rise.
  - **E 0.5% → 0.2%, parked → closed (costs):** #44 (11-30) was the last named bias. The favourite premium is real at
    the midpoint and a taker pays about the same to cross (#28-29, #32, #44); "nothing happens" was rare and leaned
    against (#30).
  - **F 0.2% → 0.1%:** #45 (12-02).
  - **G 0.5% → 0.1%:** Kalshi's charter listing (11-30) lifts the locked pair's venue block, but its fee hurdle (about
    3¢) and the 11-27 live check (Polymarket's ask above Kalshi's bid on 52 of 54 games) stand.
  - **H 1% → 0.2%:** E1 (11-26) and the 11-28 funding check (a median 1.7% a year against about 90% needed).
  - **I 0.5% → 0.1%:** #36 and the 11-28 snapshot of Walt's venue.
  - **J 0.5% → 0.1%:** the 11-29 level check. The Mac record of the revive condition was not read in this review: only
    bids ≥ 9 points above realized for weeks could change a decision.
  - **K 1% → 0.1%, parked → closed (costs):** adverse selection in every maker screen (#20, #26, #32; Q's #42-43), and
    since 12-01 the charter prices paper fills only at quotes that could be traded and counts no resting order
    assumed filled, so no K design can be registered.
  - **L 0.3% → 0.1%:** #39 (11-27).
  - **M 1% → 0.2%:** no M test since 11-23. The observer's item 3: 22-24 bet on 21-26 headlines each with no power for
    the bar's effect, so `knowledge/plain.json` no longer lists their models (nor #12's, for the same reason); the
    end test's Models condition now counts C, D and M as missing.
  - **N unchanged (0.5%), weeks 8+ → 26;** O 1% → 0.1% and P 0.3% → 0.1% (no new evidence; the new definition).
  - **Q 0.1% → 3%, weeks 6 → 23:** the 0.1% of 11-29 priced Q as closed; the frozen measurement (12-02) is a new route
    it did not price. GO about 30% (screen 25 had about 1.1 positions a day at the evidenced ask and 5 at the midpoint
    + 1¢), then a pass about 10%, because the taker version lost from September (−5.7% a dollar on 50 positions) while
    the midpoint lag held. The lead's estimate was 12%.
  - **R unchanged (0.5%, 26 weeks).**
  - **Strategy 21 reclassed `venue` → `no_signal`:** Kalshi is a charter venue; its screen made +0.27% a dollar (t 0.21)
    and −0.8% at stress, and #44 found Kalshi's midpoints calibrated. By the screen class rules (above zero after the
    primary costs) it is not `costs`, as the 12-01 report had suggested.
  - **Ranks now (families with weeks):** Q 0.13, D 0.077, N 0.019, R 0.019. Families closed for the end test (a class
    in `knowledge/plain.json`) are not ranked; N is parked but holds one screen, so it is ranked.
  - **Pivot rule:** not triggered (no family has two dead experiments in a row).
  - **No new family.** The research this week (TimeSeek's table) moved D's evidence, not the list of mechanisms.
  - **D → live: E4 registered at 14:19** (slot free; P 2% unchanged).
    - **Why D won:** it was the best-ranked candidate that meets the three registration conditions today. Q
      outranks it but waits for its measurement (about 12-17); N and R need a screen first.
    - **Why no replay:** a model asked today about past questions knows their outcomes, so D skips the screen and
      relies on its power plan (about 300 resolved bets needed, 350-650 expected).
    - **Tests:** the role's sandbox gives the model call no login, so the three `--test` runs could not reach the
      model. A dry run with a stand-in forecast (`experiments/E4-llm-early/dryrun.py`) checked the choice, fill and
      marking code on live books. The first live tick is the first real model call.
  - **Screen spacing (the observer's item 2), the director's practice from now on:**
    - start a screen only when `screen_next_after` has passed, whatever the wake reason, and at most one screen
      start per 6 hours;
    - until the strategy-41 measurement reports, a `slot free` run does only the screen it can do, not a re-survey.
- 2026-12-03 (director, next screen S = 30): **R 0.5% → 0.1%, status candidate → closed (no signal).** Screen
  `2026-12-03-tsa-weekly` (strategies #46) is dev-dead on all four gates. Report `director-20261203-1427.md`.
  - **Why R:** R and N tied at rank 0.019 (0.5% ÷ 26); R had never been tested, so it won the first tie-break. Q
    (0.13) waits for its measurement and D (0.077) is live as E4. Sub-family rule: the last two rows were #44 (Kalshi
    YES premium) and #45 (Kalshi linked contracts), other mechanisms.
  - **Coverage before the freeze** (`probe.py`, `probe2.py`; listing, rules text, counts, formats, listing times):
    `KXTSAW` has 282 weekly events (one "more than last week" market a week in 2021-2022, 6 strikes in 2023, 15 in
    2024, 21 in 2025-2026), open Monday 10:00 ET to Sunday 23:59 ET; Kalshi's `/historical/markets/{ticker}/
    candlesticks` serves hourly quotes for all of them; tsa.gov keeps daily numbers from 2019 and says it updates
    "Monday through Friday by 9 a.m."; all 20 Wayback snapshots reached (weekdays 09:03-13:58 ET, 2022-2025) were on
    that schedule.
  - **The rule:** at 12:00 ET each weekday, the week's average = published days + the same weekdays 364 days earlier
    × this week's year-over-year ratio; P(average > X) from the rule's own errors over the previous 52 weeks; buy the
    side it beats by ≥ 8¢ after the fee at the next hour's ask; 25 contracts, at most 8 a week, $200 bank; holiday
    weeks excluded (69 of 280).
  - **Result:** 448 positions in 199 weeks, +$61 in 64.6 months: +0.47% a month (t 0.28), stress −1.31%. The rule
    had priced the sides it bought at 56.6% on average; they won 30.6% at a 29.0¢ mean fill, so the market's price was
    about right where the two disagreed.
  - **Why it closes:** the market forecast the week better than the published part did (Brier t 2.59 by week, at
    every weekday), and its quotes moved within the hour. The lead allowed one screen for R; its other long series
    lack a keyless history of their source.
  - **Ranks now (families with weeks):** Q 0.13 (measurement, about 12-17), D 0.077 (live, E4), N 0.019. Of the
    lead's three candidates, N's overnight return of stock perps remains, one screen.
- 2026-12-04 (director, lead directive 2, items 1-3; report `director-20261204-0010.md`):
  - **Item 1, closing by arithmetic: N 0.5% → 0.1%, parked → closed (costs).**
    - The section "Ceilings by arithmetic" above gives each family's ceiling from the lab's records.
    - N's best rule made +4.86% a month at about 3× (#35, t 1.00), and the overnight drift is negative after the
      round trip. The lead cancelled the overnight screen.
    - Grok's table is corrected on three lines (D, F, Q). No other family changes class.
  - **Item 2: Q 3% → 4%.** The second, wider measurement was frozen at about 23:50 UTC on 12-03, before any book of
    the record was read (`screens/2026-12-03-stock-binaries-wide/`, freeze commit fa44dfb; selftest passed).
    - Before the freeze, only the market list (tickers, end times) and the recorder's status file were read.
    - Commodities and the dollar index are left out: they trade about 23 hours a day, so the model's closed-hours
      split does not apply. DJIA, NYA and the foreign indices have no around-the-clock reference with an archive.
      These reasons are in its `PROTOCOL.md`.
    - Two separate shots make a GO about 35-40%.
  - **Item 3: D 2% → 3%, weeks 26 → 17.** Survey `screens/2026-12-03-notes-short-hold-survey/` (counts only).
    - In the 24 hours to 12-03 23:49, 15 new question events had a market ending 1-13 days later after E4's
      exclusions; 6 had a book E4's S1 keeps with a $5 side at 35-92¢.
    - Over 7 days: 103 such events (a lower bound), about 41 forecastable a week.
    - At E4's early buy rate that is about 2.9-4.4 bets a day, about 300 resolved within 90 days. That is one arm,
      not the two that id parity would need.
    - E5 (`experiments/E5-llm-short/`) is built: E4's code unchanged, life 1-13 days, a 120-day stage and a $400
      bank. It passed two `--test` runs and a stand-in dry run that filled 4 paper positions.
    - **Not registered in this run:** `--register` refuses within a day of E4 (12-03 14:19). The next director run
      (review set for 12-04 15:00) registers it.
    - P 3%: two tests of D now, partly correlated. Weeks 17: E5's verdict is the earlier one.
  - **Ranks now (families with weeks):** D 0.18 (3% ÷ 17), Q 0.17 (4% ÷ 23). No family outside these two holds a
    weeks number.
- 2026-12-04 (director, lead directive 3, item 1; report `director-20261204-1437.md`). The charter raised the money
  bar to +20% a month and set the deadline answer on 2027-01-04.
  - **D 3% → 2%, weeks 17 → 4.** E5 was re-cut before registration (+20% and +10% bars, a 30-day deadline stage to
    2027-01-03, Power recomputed; rule, prompt, threshold and exclusions unchanged) and registered at 14:51 UTC.
    - Its bar is $80 on $400, about +21% a dollar on about 72 resolved bets. That is twice the +10% a dollar the
      120-day plan needed.
    - E4 stays under its frozen +5% bar, and +20% would need about +40% a dollar from it.
    - The evidence is arithmetic, not a market result. E4's first 17 forecasts bought 8.
  - **Q weeks 23 → 4, P unchanged (4%).** The lead moved the forward experiment ahead of the measurements; its
    verdict comes about 2027-01-03.
  - **Ceilings at +20%:** a new table under "Ceilings by arithmetic". No family changes class: every closed family
    was already under +5%, and only D and Q can reach +20%.
  - **Ranks now (families with weeks):** Q 1.0 (4% ÷ 4), D 0.5 (2% ÷ 4). Pivot rule: not triggered.
- 2026-12-04 (director, next screen S = 31, bar t ≥ 2.63): **no screen, no P changes, no new family.** No candidate
  qualifies; report `director-20261204-2217.md`. The two open families have no screen to run: Q waits for its two
  frozen measurements, and E6 registers on 12-05; D's edge is LLM judgment, which a screen cannot replay. Every other
  family is closed, and none offers a screen that can run today. H's and I's revive levels were set for the +5% bar.
  J's revive was not re-checked: the Mac's option record starts 11-28, too short to replay. Mechanisms the map lacks, checked
  with web research and not added:
  - **Late-game prices of Kalshi game markets** (Moshrefi, arXiv 2607.14430; 23M Kalshi moneyline trades, NBA, MLB and
    NHL, March-May 2026). Calibration is on the diagonal from 30 to 240 minutes before the close. In the last 10
    minutes it is step-like: in the NHL, contracts under 40¢ almost never won. But the paper measures time to the
    actual end of the game. A trailing team that ties sends the game to overtime, so its trades leave the 10-minute
    bucket. The bucket therefore keeps only games the leader closed out in regulation, and this selection alone makes
    the step. A rule cannot know the end time when it decides. The paper reports trade prices without the side or the
    spread, and has no trading test.
  - **Polymarket's "beat quarterly earnings" markets.** Published studies (Rabetti, Shao and Zhang: 469 contracts,
    09-2025..02-2026; Gómez-Cram et al.) find that the markets expected 81% of the contracts to beat, against a base rate
    of about 70-77% for S&P 500 firms. So YES is not cheap; if anything it is dear. The markets also carried
    company-specific information beyond the base rate. December holds few reports, so a stage could not finish by
    2027-01-03.
  - **Kalshi's parlays** (the same paper: a parlay priced at 30¢ won about 24%). Only the quoter who answers a
    parlay request earns that markup, which is a maker's edge. A taker buying NO trades against the quoter's YES bid,
    not the inflated YES price.
  - Already covered elsewhere: Q's sister markets and other hours of Q's markets wait for a measurement that says GO
    (lead directive 2, item 4). The lead's surveys cover Kalshi series that settle daily on a public number, one event on
    two venues, new listings, and the earners' behaviour (lead directive 4).
- 2026-12-05 (director, next screen S = 31, bar t ≥ 2.63; report `director-20261205-0605.md`): **new family S,
  long-horizon compression, added at P 0.1% after its screen and closed (`no_signal`) the same day.** Evidence for
  adding it: Le (2026), political prices too close to 50% (slope 1.31), and the 12-04 earners review (politics
  wallets holding about 15 days kept their profit more often, 12 of 24); no strategy row had tested a horizon of two
  weeks or Kalshi's political favourites. Screen 31 (#47, `screens/2026-12-05-kalshi-politics-horizon/`), FAIL: luck
  t 0.12 < 2.63; stress −2.14 ≤ 0; money +0.45 < 20; one_bet −0.32 < 10. 253 favourites at 60-85¢ won 77.0% at a
  75.3¢ mean fill; at the midpoint +3.8% a dollar (t 1.06). Before the screen S would have ranked below D and Q (about
  1.5% over 26 weeks) but was the best candidate a screen could run today. No other P changes; open families stay D
  and Q.
- 2026-12-05 (director, lead directive 5, `reports/lead-20261205.md`; report `director-20261205-1257.md`): **new
  family T, late-game leader, P 5%, weeks 4, tokens 0.**
  - **Evidence:** the lead's survey of persistent taker wallets: late-game buys of the leader at 97.5-98.2¢, 0 of 241
    lost in the second half of 120 days. No strategy row looked at the live game.
  - **New data:** the game record (`lab/gamedata/`, from 12-04 21:00 UTC) makes a test at executable prices possible.
  - **Ceiling:** +34% a month at a 1% loss rate and 8 fills a day; the +20% line is at about 5 fills a day.
  - **P 5%:**
    - the stage holds enough fills (8 a day or more) about half the time;
    - a true loss rate at or under 1% for a one-minute mechanical buyer is perhaps 20%, at or under 0.5% perhaps 8%;
    - the pass chances by simulation at those rates are 10-92% (power.py).
  - **E7 is built and tested** (`experiments/E7-late-game-leader/`; selftest and two `--test` runs clean); it is not
    registered.
    - It registers at least 6 h after E6, once E6 has completed a tick without error, by 12-13, with p 0.05.
    - Its luck statistic adds an exact binomial test of the losses to the t: a run of small wins makes the t large
      while the loss rate is still unknown.
  - **The 12-04 rejection of Moshrefi's late-game step does not apply.** That paper measured time to the game's actual
    end; T decides on the clock shown at the decision.
  - **Ranks now (families with weeks):** T 1.25 (5% ÷ 4), Q 1.0, D 0.5. Pivot rule: not triggered.
- 2026-12-05 (director, weekly map review, the third; report `director-20261205-1557.md`). Evidence since the 12-03
  review: E4's and E5's live counts, screen #47 (S, logged 12-05), lead directives 3-5 (Q forward, T), the earners
  review (12-04), and a shape probe of ESPN's play-by-play (`screens/2026-12-05-notes-map-review/`, no score, odds or
  price printed).
  - **D 2% → 1.5%.** E5's first 18 forecasts bought 2 (11%); its plan's 3.7 bets a day need about 31% at its cap of 12
    forecasts a day. E4's first 17 bought 8 and its next 15 bought 3, so the family's rate is 13 of 50 (26%): about 3.1
    bets a day, about 60 resolved bets by 01-03, and the bar's effect rises from about +21% to about +27% a dollar. No
    bet has resolved, so the edge itself is still unmeasured.
  - **Q unchanged (4%), status → live:** E6 registered at 15:59:15 UTC with p 0.04 (`--end` 2027-01-03 17:00 UTC; its
    own stage ends at 15:59 UTC that day). Its selftest and `--test` ran clean first, and no recorded book was opened.
    The two measurements report about 12-16 and 12-18.
  - **T unchanged (5%):** no outcome evidence since its row was added at 12:57 UTC. **New route:** ESPN's public site API
    stamps every play with its wall-clock time, period, clock and score (NBA, college basketball, NFL, college
    football; all plays of 2 games a league), and Kalshi keeps 1-minute bid/ask candles of settled games. So T's
    mechanism can be screened on Kalshi's history at the recorded ask, and a pass could run forward in arrears without
    a recorder. It is the best candidate for the next screen: T ranks first and no strategy row holds the mechanism.
  - **Unchanged, with no new evidence since their last log line:** A, B, C, E, F, G, H, I, J, K, L, M, N, O, P, R and
    S. J's revive needs 1-day bids ≥ 9 points above realized "for weeks", and the Mac's option record (every 6 h from
    11-28) holds one week, so it was not read.
  - **No new family in this run.** T (5%) and S (closed) were added since the last review, so the end test's Search
    condition restarts its count.
  - **Ranks (families with weeks):** T 1.25 (5% ÷ 4), Q 1.0 (4% ÷ 4), D 0.38 (1.5% ÷ 4). Pivot rule: not triggered (no
    family has two dead experiments in a row).
  - **Live:** E4 and E5 (D), E6 (Q). E7 (T) registers in the director's run set for 12-05 22:00 UTC.
- 2026-12-05 (director, next screen S = 32, bar t ≥ 2.64; report `director-20261205-1731.md`): **screen 32 frozen and
  half downloaded, no verdict yet; no P changes.**
  - **Why T:** it ranks first (5% ÷ 4 weeks = 1.25), no strategy row looks at a game while it is played, and the
    15:57 review named this route. Q (1.0) waits for its measurements and D (0.38) cannot be replayed. Sub-family
    rule: the last two rows are #46 (R) and #47 (S).
  - **Probes (coverage only):** asked for closes 09-01..12-04, Kalshi's live route returned 3,531 settled games of
    the five leagues (its historical cutoff is 10-06); ESPN's scoreboards matched 349 of 355 sample games by names; 43
    of 44 summaries carried wall clocks; Kalshi closed a median 88 s after ESPN's last play. The frozen window
    (closes 10-06..12-04) holds 3,359 games, 3,208 matched to ESPN (`list`); the frozen Power section quotes the
    probe's 3,531.
  - **The rule** (`screens/2026-12-05-kalshi-late-leader/PROTOCOL.md`, frozen 17:57 UTC, commit 46a299a): at each
    whole minute, the ESPN state from plays stamped at least 120 s earlier; in the final regulation period or
    overtime with 0:01-5:00 left and a lead, a signal when the leader's Kalshi ask is 95-98.5¢; 100 contracts at the
    next minute's ask if ≤ 98.5¢, Kalshi's fee; one position a game; $1,000 bank in ten $100 slots. Luck = the smaller
    of the t and the binomial z of the losses (E7's statistic), bar 2.64; VOID if ESPN's stamps run ahead of the
    market by more than the lag, or matches look broken.
  - **Fix (commit ddc3490):** the markets of 25 college football games closed on 10-06, before their games of
    10-17/18, so their candle request could not succeed; the fix records them with no quotes instead of as failed
    downloads.
  - **Where it stopped:** ESPN's summaries download at 0.4 a second, about 2.2 hours for 3,208 games. This run
    finished `list` and `candles` and 1,636 of 3,208 summaries, 0 failed (report, "Where it stopped"). The next
    director run continues `espn`, then runs `sim` and the verdict.
- 2026-12-05 (director, weekly map review, the fourth; report `director-20261205-2329.md`). The 15:57 run set this
  review for 22:00 UTC so that E7 could register 6 hours after E6. Evidence since the 15:57 review: E4's, E5's and E6's
  live counts and screen 32's downloads (no result read before the downloads finished).
  - **No P changes from the live counts.** E4: 32 forecasts, 11 bets, 0 resolved (−1.08% at marks). E5: 18 forecasts,
    2 bets, 0 resolved (−$6.52 at marks on $400). E6: no target day yet (the first is 12-07). Marks on open bets are not
    evidence of an edge.
  - **T: status → live.** E7 registered at 23:32:37 UTC with p 0.05, the map's P: E6 had 4 clean ticks and no error,
    6 h had passed since E6, no T experiment was live, `--test E7` ran clean twice and its selftest printed "all ok".
    Its stage runs to 2027-01-03 12:00 UTC (about 28.5 days; money bar $190.13 on the $1,000 bank). Its registration
    did not wait for screen 32: E7's own rule cannot be replayed (no history holds Polymarket's in-game books), so the
    charter's screen condition is skipped for it, and the deadline leaves no day to spare.
  - **Unchanged, with no new evidence since their last log line:** A, B, C, D, E, F, G, H, I, J, K, L, M, N, O, P, Q,
    R and S. No new family in this run.
  - **Ranks (families with weeks):** T 1.25 (5% ÷ 4), Q 1.0 (4% ÷ 4), D 0.38 (1.5% ÷ 4). Pivot rule: not triggered.
  - **Live:** E4 and E5 (D), E6 (Q), E7 (T).
- 2026-12-06 (director, the same run as the line above, report `director-20261205-2329.md`): **screen 32 (#48)
  dev-dead; T 5% → 1.5%.** I continued its frozen downloads in this run (ESPN runs 5-8, 23:31-00:37 UTC; 3,208 of
  3,208, 0 failed), then `sim` and `--screen-verdict`. VERDICT.json: **FAIL: luck t −1.66 < 2.64; stress −78.73% a
  month ≤ 0; money −39.06% a month < 20; one_bet −45.56% < 10**; not void (837 units, 0.16% mismatches, ESPN's stamps
  a median 34 s ahead of the market's reaction on 345 lead changes, 0 failed downloads). Class `costs` by the rule's
  fourth line (before costs +0.10% a dollar, t 0.13; after costs −0.96%).
  - **What it says about T:** on Kalshi, a buyer two minutes behind the score paid about a fair price for the late
    leader: 94.86% won at a 95.49¢ mean fill (−0.63¢), 43 of 837 lost against a break-even 4.04%. The wallets' gain
    (lead directive 5) belongs, if anywhere, to traders acting within seconds. The NBA alone made +3.2% a dollar on 129
    games with 1 loss, but one league of five at about z 1.8 is about what chance gives across five splits.
  - **Why P 1.5%:** E7 is now T's only test. It reads a fresher state (Polymarket's, 30 s old at the median) and fills
    a minute later, on another venue with other traders, so Kalshi does not decide it. But its pass needs a loss rate
    near 1% or under at about 97¢ (power table), and the closest measurement says the late leader is priced about
    fairly; I put E7's chance at 1-2%.
  - **Ranks (families with weeks):** Q 1.0 (4% ÷ 4), D 0.38 (1.5% ÷ 4), T 0.38 (1.5% ÷ 4). Pivot rule: not triggered
    (T has no dead experiment; #48 is a screen).
  - **Next screen:** no open family offers one. D cannot be replayed, Q waits for its measurements (about 12-16 and
    12-18), and T's Kalshi route is dead; a T screen restricted to the NBA would be a split chosen after the data, so
    it needs a new argument, not this one. The next "next screen" run looks for a new mechanism.
- 2026-12-06 01:30 (director, screen S = 33, `screens/2026-12-06-kalshi-early-fade/`): **new family U, in-game
  over-reaction, P 0.2%; closed (costs) by its first screen (#49, dev-dead).**
  - **Why this candidate:** no open family offered a screen (line above), so the run needed a new mechanism. ALT's
    section 4.2 is a published measure of in-game over-reaction at minute resolution, on five sports. Screen 32's
    downloads held every minute before the final period of 3,200 games, unread by any rule, so the screen needed no
    download. It reused them pinned by one sha256 and disclosed the minutes screen 32 had read. The other candidates
    weighed are in `reports/director-20261206-0049.md`.
  - **VERDICT.json: FAIL: luck t −0.04 < 2.65; stress −23.74% a month ≤ 0; money −0.94% a month < 20; one_bet −9.02%
    < 10.** Not void (1,781 units). Class `costs`: before costs +2.10¢ a contract at the midpoint (t 1.91), after
    costs −0.94% a month (−$18.79 a month on $2,000).
  - **What it says about U:** Kalshi's prices may over-react early by about 2¢, close to ALT's Betfair excess. That
    is what the half-spread (0.7¢) and the fee (1.5¢) cost. The gap does not close within 10 minutes (+0.07¢), so
    it cannot be sold before the result.
  - **The slices are too thin for a fresh test before the deadline.** Falls ≥ 15¢ gave 400 positions in 60 days and
    were chosen after the verdict. A frozen test on games closing from 12-05 would gather about 200 by early January,
    under any useful power, before 2027-01-03.
  - **Ranks unchanged:** Q 1.0 (4% ÷ 4), D 0.38 (1.5% ÷ 4), T 0.38 (1.5% ÷ 4). Pivot rule: not triggered (#49 is a
    screen).
- 2026-12-06 07:38 (director, next screen S = 34, bar t ≥ 2.66; report `director-20261206-0738.md`): **no screen,
  no candidate qualifies; S stays at 33.** No P changes, no new family, ranks unchanged, pivot rule not triggered.
  - **Probed and dropped: buying the winner after the final whistle** on Polymarket, using the game record. Probe
    `screens/2026-12-06-pm-post-whistle/probe_ends.py`, counts only, never frozen.
    - Games stay 15 snapshots after their end.
    - After the end, 2,642 of 2,649 rows held one book side only. Between the buzzer and the ended flag, 12 of 162
      rows had both sides.
    - So a taker finds no winner on offer; the queue under $1 is a maker's trade.
    - It is also family F's mechanism (#33), whose revive (a source faster than the public feed) does not hold.
  - **Weighed and not run:**
    - after-hours continuation on Binance's stock perps: the money gate needs about +2% a position;
    - Kalshi's late leader, NBA only: #48's revive does not hold;
    - #49's revive: needs 1,500 new games;
    - Q's mechanism on Kalshi's index books: same as #41-43;
    - Q's sister markets: held by lead directive 2;
    - decided props;
    - Kalshi's lag behind ESPN: 34 s;
    - soccer draws: power;
    - weather highs: #33's lesson;
    - earnings-beat markets;
    - #44's revive.
- 2026-12-06 13:20 (director, next screen S = 34, bar t ≥ 2.66; report `director-20261206-1300.md`): **new family V,
  late-day overconfidence in weather markets, P 0.2%. Its first screen (#50) was void, so it is parked (no answer).**
  - **Why this candidate:**
    - No open family offers a screen (log 12-06 07:38).
    - Le (2026, arXiv 2602.19520), read in this run, reports Kalshi weather prices too extreme close to resolution: slopes 0.69-0.87 in the last 12 hours. That is the largest calibration error the lab has seen published for a charter venue.
    - The markets give 24 city-days a day and Kalshi's 1-minute bid/ask history.
    - No strategy row tested Kalshi's temperature markets or a late favourite in weather.
  - **The probe** (`probe_listing.py`, listing fields only): 24 US daily-high series, 1,463 events of 6 brackets, all closing at 01:00 local (Phoenix 00:00), so the decision hour was known in advance.
  - **VERDICT.json: VOID: units 21 < 30.** At 21:00 local, 1,402 of the 1,454 favourites with a bid had no yes ask under $1, so the market had decided; 24 positions filled on 21 dates.
  - **What it says:**
    - Le's late-hour bins are, in 2026, hours when Kalshi's temperature markets have already decided.
    - Favourites that still had a seller at 90-99¢ won 29 of 30 (mean bid 94.7¢).
    - Earlier in the day, Le's 0.87 implies about +3¢ at the midpoint on a 90¢ favourite, about a taker's cost. So the family is parked at 0.2%, not ranked.
  - **Ranks unchanged:** Q 1.0 (4% ÷ 4), D 0.38 (1.5% ÷ 4), T 0.38 (1.5% ÷ 4). **Pivot rule:** not triggered (#50 is a screen).
- 2026-12-06 20:50 (director, next screen S = 35, bar t ≥ 2.67; report `director-20261206-1900.md`): **E's revive test in
  Kalshi's "Mentions" markets (#51) failed all four gates, class `costs`. E stays closed at P 0.2%; no family added.**
  - **Why this candidate:**
    - No open family offers a screen (log 12-06 07:38).
    - New published counts meet E's revive condition (a bias at the midpoint larger than the spread plus fee) on paper:
      - the WSJ's count of 35,000+ completed Kalshi mention markets: words priced at 50% were said about 40% of the time;
      - Action Network's Trump-word counts: every price range from 10 to 80¢ paid out less than its price.
    - The 13:00 report set Mentions aside for "no published bias" and "no event clock". The counts answer the first; deciding at fixed hours after the listing answers the second.
    - Sub-family: Kalshi plus the YES premium in speech-mention markets. The last two rows were #49 (U) and #50 (V).
  - **The probe** (`probe_listing.py`, listing fields only), closes 08-16..12-06:
    - 502 Mentions series; 674 events and 12,627 markets, all binary, fee multiplier 1;
    - 9.9% of markets' events ended within 6 hours of the open.
  - **VERDICT.json: FAIL: luck t -2.82 < 2.67; stress stress_pct_month -39.41 <= 0; money pct_month -25.89 < 20; one_bet
    pct_month_without_best -30.57 < 10.**
    - 1,702 positions on 416 events: −$652.06 (−7.52% a dollar), −$129.47 a month on $500.
    - At the fill hour's midpoint with no fee: +$433.60 (t 1.39), so the class is `costs`.
  - **What it says** (`work/explore.json`, after the verdict):
    - Over 2,779 decisions, the YES midpoint at the decision hour exceeded the share of words said by 4.20¢ (t 3.50).
    - By month: +9.81¢ in July, then +3.17, +5.31, −2.50 and −4.28¢.
    - The one-hour fill test kept the words whose chances rose (premium −0.73¢) and skipped those whose NO price rose (+15.14¢).
    - The published bias was real in mid-2026 and gone by the autumn.
  - **Ranks unchanged:** Q 1.0 (4% ÷ 4), D 0.38 (1.5% ÷ 4), T 0.38 (1.5% ÷ 4). **Pivot rule:** not triggered (#51 is a screen).
- 2026-12-07 01:30 (director, next screen S = 36, bar t ≥ 2.68; report `director-20261207-0101.md`): **new family W,
  in-game under-reaction late, P 0.1%; closed (no signal) by its first screen (#52, dev-dead).**
  - **Why this candidate:**
    - No open family offers a screen, and no revive condition holds (log 12-06 07:38; the shortlist is in the report).
    - ALT's section 4.2 has two halves. #49 (U) tested only the early over-reaction. The late under-reaction is a separate mechanism with its own sign: buy the riser, not fade it.
    - Screen 32's pinned downloads held the final period and overtime of 3,201 games at 10-90¢, which no rule had read. #48 read only asks of 95-98.5¢, so no position could repeat one of its positions. No download was needed.
    - Sub-family: Kalshi in-game, late under-reaction. The last two rows were #50 (V) and #51 (E).
  - **The probe** (`probe_coverage.py`: stamps, periods and clocks only): 3,095 games with a late window, 147,917 decision minutes.
  - **VERDICT.json: FAIL: luck t −2.53 < 2.68; stress −71.85% a month ≤ 0; money −54.01% a month < 20; one_bet −61.52%
    < 10.** Not void (1,413 units).
    - −$2,129.49 over 60 days (−5.58% a dollar, −3.01¢ a contract), −$1,080.27 a month on $2,000.
    - Before costs, at the decision minute's midpoint: −0.93¢ a contract (t −0.78), so the class is `no_signal`.
  - **What it says about W:**
    - After a late rise of 10¢ or more in 3 minutes, Kalshi's price was about right.
    - The falling team at its own ask also lost (−1.11¢), so neither side was cheap.
    - The midpoint drifted +0.93¢ in the next 10 minutes (t 1.99), under half of a taker's cost.
    - With #49, both halves of ALT are answered on Kalshi in 2026: early falls about 2¢ too deep at the midpoint (under costs), late rises not short at all.
  - **Ranks unchanged:** Q 1.0 (4% ÷ 4), D 0.38 (1.5% ÷ 4), T 0.38 (1.5% ÷ 4). **Pivot rule:** not triggered (#52 is a screen).
- 2026-12-07 07:20 (director, the observer's request after E7's kill; report `director-20261207-0705.md`): **T 1.5% →
  0.1%, status live → closed (no signal), weeks 4 → —.**
  - **Evidence:** E7 (#53) was killed at 07:03 UTC on its falsifier, ≥ 3 of the first 60 positions lost (observer,
    `reports/observer-20261207-0701.md`): 39 positions in 1.2 processed days, 3 lost, −$68.88 on $1,000 (−6.89%), stress
    −$108.24, t −0.82 (binomial z), against a pooled break-even loss rate of 6.0%. With #48 (Kalshi: −0.63¢ a contract
    on 837 games; +0.10% a dollar before costs, t 0.13), both venues say a buyer a minute or more behind the score gets
    no discount on the late leader.
  - **Class `no_signal`,** as the observer gave #53: E7 was below zero before its $10.37 of fees too, and #48's gain
    before costs cannot be told from zero. So this is a clean no for the end test's Coverage condition, not a closure
    for want of power.
  - **Post-hoc note for any revive (the observer's request):** E7's rule 8 had no floor at the fill. Its 8 fills under
    95¢ made −$64.38 and lost 2; its 31 fills at 95¢ or more lost 1 and made −$4.50. #48 had no floor at the fill
    either, and its fills at 95-98¢ were not cheap: −0.2%, +0.4%, −2.2% and −1.9% a dollar at 95, 96, 97 and 98¢
    (`RESULT.md`). A revive needs the floor at the fill too, and the floor alone makes neither test positive.
  - **The flow was there:** 32.3 fills a day, a median $11,974 of asks under the limit at a fill, and 26 signals
    skipped for want of free cash. The +20% table's "the bank is never the limit" (12-05) was wrong at that flow.
  - **The revive's threshold, by arithmetic:** at a 97¢ fill the fee is 0.15¢ a share, so break-even is a loss rate of
    about 2.85%. An edge of 1.5¢ a contract after the fee is a loss rate of about 1.35%: +1.54% a dollar with an sd of
    about 0.119, so ((2.0 + 0.84) × 0.119 ÷ 0.0154)² ≈ 480 games for 80% power at t 2.0. That is about 19 days of E7's
    weekend flow at 95¢ or more (31 of 39 fills, about 25.7 a day), and the binomial guard asks for more. A smaller
    edge could not be confirmed in a stage.
  - **Why 0.1%:** the route left is speed. The wallets acted within seconds, and Kalshi's quotes moved a median 34 s
    after ESPN's stamp; the lab's records are a minute apart.
  - **Unchanged, no outcome evidence since their last log line:** D (E4 34 forecasts, 11 bets, 0 resolved; E5 23
    forecasts, 3 bets, 0 resolved) and Q (E6: no target day processed yet; the two measurements report about 12-16
    and 12-18). Every closed family is unchanged.
  - **Pivot rule:** not triggered. E7 is T's first dead experiment, and #48 was a screen.
  - **Ranks (families with weeks):** Q 1.0 (4% ÷ 4), D 0.38 (1.5% ÷ 4). Open families: D and Q. Live: E4 and E5 (D),
    E6 (Q).
  - **No registration in this run:** a request run is not one of the charter's occasions to add an experiment
    ("Scale"). The next "next screen" run (S = 37, bar t ≥ 2.69) looks for a new mechanism. A pass registered by 12-13
    could still finish a stage by 2027-01-03.
- 2026-12-07 09:00 (director, next screen S = 37, bar t ≥ 2.69; report `director-20261207-0814.md`): **G unchanged (P
  0.1%, closed, costs). Its first test of the locked pair itself, during games (#54), is void.**
  - **Why this candidate:**
    - No open family offers a screen: Q's two measurements are frozen until about 12-16 and 12-18, and D is live in E4 and E5.
    - No revive condition in `plain.json` holds that a screen could test now. The shortlist and the ideas set aside are in the report.
    - No row had bought both legs of a cross-venue pair on executable quotes: #38 placed one pre-game Polymarket bid, and #15 and #45 each stayed inside one venue.
    - The lab's game record (from 12-04 21:00 UTC) is the first in-game Polymarket history with books. Kalshi keeps 1-minute candles of the same games.
    - Sub-family: cross-venue, in-game. The last two rows were #52 (W) and #53 (T).
  - **The probes** (names, codes and flags only):
    - 211 of the 243 live record games matched a Kalshi event: 56 on both team codes, 60 on one, 95 on names.
    - Side check, 0 disagreements: NBA 22 and NHL 42 codes against Polymarket's team table, and 135 college sides against Kalshi's labels.
  - **VERDICT.json: VOID: units 3 < 30.** No gate was judged; class `no_answer`.
    - 672 crosses cleared both fees in 162 of the 211 games, 2.3% of 28,912 quoted game-minutes. 4.9% were still crossed at the next minute.
    - 3 fills: +$19.71 on $500, $16.78 of it from one fill with no Kalshi trade at or under its price within a minute. Stress +$13.84, before fees +$27.78.
    - The venues named the same winner in 211 of 211 games.
  - **What it says about G:**
    - During games the two venues' gaps are real but live under a minute, like F's locked gaps inside one venue (#15, #45). A lab that reads books a minute apart cannot take them.
    - G stays closed (costs) at 0.1%. Its revive now reads: a process that acts within seconds, or crosses that last to the next recorded minute in ≥ 30 games of unread record (about 22 days at this rate).
  - **Ranks unchanged:** Q 1.0 (4% ÷ 4), D 0.38 (1.5% ÷ 4).
  - **Other families:** no other family's evidence was read in this run.
  - **Pivot rule:** not triggered (#54 is a screen).
  - **Registration:** none; the screen is void.
- 2026-12-07 13:00 (director, the lead's request: directives 6, 7 and 8; screen S = 38, bar t ≥ 2.70; report
  `director-20261207-1218.md`): **the fast-taker kind on prediction markets recorded as closed; new family X, forced
  selling on liquid crypto perps, P 0.1%, closed (no signal) by its first screen (#55, dev-dead).**
  - **Directive 6, item 1:** the "Closed kind" paragraph under "Excluded designs" lists the nine results (#47-#54 and
    the after-the-whistle probe). No family's P changes for it: each of those families was already closed.
  - **Why this screen:** directive 8 put it first, with Daniel's «Да, запускай проверку». Kind (a) of directive 6.
    New mechanism: no row conditioned on forced flow; family A's rules (#3-7) read price only. The 11-22 exclusion of
    single-feature taker rules does not cover it: two features (a fast fall and a fall in open interest), and Daniel
    approved the check. Sub-family: Binance perps, forced flow; the last two rows were #53 (T) and #54 (G).
  - **Probes** (listings, column names, statuses): open interest from 2020-09 (BTC) and 2021-12 (others); no
    liquidation archive in the USDⓈ-M dumps; the `1mo` bars stop in mid-2023 (found after the freeze; fixed by
    summing the month's `1d` bars, the same number).
  - **VERDICT.json: FAIL: luck t 0.08 < 2.70; stress −32.90% a month ≤ 0; money +0.98% a month < 20; one_bet
    −4.10% < 10.** The extra gate `forced` passed (+0.0016). Class `no_signal` (the stress gate failed and the result
    after primary costs is above zero, so neither `no_answer` nor `costs`).
    - 477 book positions on 315 dates: +0.015% a position after costs (t 0.08), +0.18% before; at 5× +$9.83 a month
      on $1,000; 0 liquidations.
    - The same falls without the open-interest fall −0.18% a position: forced flow added +0.16 points (Welch t 1.19),
      no more than a taker's round trip.
    - By year the cascade arm went +0.27% (t 1.91), +0.09%, −1.04% (t −3.58): whatever rebound a 10-minute buyer
      got in 2022-23 was gone by 2024-25.
  - **What it says about X:** forced selling does leave a small rebound (it beat plain reversal), but a buyer 10
    minutes late gets about the taker's cost, and none in the last year. The rest belongs to faster buyers. P 0.1%,
    weeks "—". Revive only on the held-out 13 months (2025-11..2026-11) or later, with the frozen rule.
  - **Ranks unchanged:** Q 1.0 (4% ÷ 4), D 0.38 (1.5% ÷ 4). Open families: D and Q. Live: E4 and E5 (D), E6 (Q).
  - **Pivot rule:** not triggered (#55 is a screen). **Registration:** none; the screen failed.
  - **Directive 7's diagnosis 1 (late-game leader, T), done in this run's spare time:** two exploration scripts
    were added to #48's folder by `--fix` after its verdict (no gate, class or number changed; counts toward no
    bar). **Kalshi's price already tells a safe lead from an unsafe one.** Safe leads were not offered under $1, and
    the 95-98.5¢ band held unsafe leads that lost at about the midpoint's rate. T's loss is the taker's cost of
    crossing a fair price. No mechanism the lab can test removes it (a resting bid has no honest fill model; a
    faster state is the closed kind). No refinement round proposed. T's row and #48's `RESULT.md` hold the counts.
  - **Next (directive 8's order):** the news-shock screen of directive 7, at least 4 hours after this screen's run
    (charter, "Funnel"); then directive 7's diagnoses 2 (evening weather, V) and 3 (cross-venue gap, G) when a slot
    is free.
- 2026-12-07 14:45 (director, the lead's request: the news-shock screen of directive 7, with the 4-hour wait lifted
  for this run at Daniel's question; screen S = 39, bar t ≥ 2.71; report `director-20261207-1445.md`): **new family
  Y, news shocks on liquid perps, P 0.2%, parked (no answer) by its first screen (#56, void).**
  - **Why this screen:** directive 7 asked for it, and directive 8 ordered it after #55. Kind (a) of directive 6 with
    a different signal. New mechanism: market-wide shocks read by the model; family M (#22-24) read single-company
    tone. Sub-family: Binance perps on news. The last two rows were #54 (G) and #55 (X, Binance perps on forced flow).
  - **Notes** (`screens/2026-12-07-notes-news-shock-source/`, no price read): GDELT's GKG files answered for every
    15-minute batch 06-17..11-30 (16,032, 0 missing). Binance's archive holds SPYUSDT and QQQUSDT bars from 2026-06
    only, so the clean period (07-01..11-28) is set by the index perps as much as by the judge's training data.
  - **Judging:** the director judged the 76 events blind in this session, one at a time in order of D, 14:29:42 to
    14:38:58 UTC, before the freeze (14:40:15). Known = yes 0.
  - **VERDICT.json: VOID: units 20 < 30.** Class `no_answer`. The void was known before any price was read (the judge
    traded 20 of 76), and the frozen PROTOCOL.md says so; the screen ran in full as directive 7's measurement.
    - Model arm: +0.148% an event unlevered (t 0.42); at 5× +1.49% a month on $1,000 ($14.94 a month); one event
      made +$165.33, and the other 19 lost −$91.26.
    - Mechanical arm (the first move's direction): −0.274% an event (t −1.29), −10.51% a month. Continuation from
      the decision to +24 h, signed by the shock: −0.33% (t −1.22).
  - **What it says about Y:** in five months of liquid-market news, an hour after the burst, the shocks' first moves
    did not keep going, and the judge found few shocks worth a call. P 0.2% (the screen's prior was about 3%), weeks
    "—". The family's ceiling at 4 calls a month needs about +2% an event; it revives only with more model-traded
    events and a design that trades more often (the map's row).
  - **Ranks unchanged:** Q 1.0 (4% ÷ 4), D 0.38 (1.5% ÷ 4). Open families: D and Q. Live: E4 and E5 (D), E6 (Q).
  - **Pivot rule:** not triggered (#56 is a screen). **Registration:** none; the screen is void.
  - **Next:** directive 7's diagnoses 2 (evening weather, V) and 3 (cross-venue gap, G) when a slot is free.
- 2026-12-07 17:00 (director, next screen S = 40, bar t ≥ 2.72; report `director-20261207-1700.md`): **new family Z,
  funding-settlement flows on liquid Binance perps, P 0.1%, closed (costs) by its first screen (#57, dev-dead).**
  - **Why this candidate:**
    - No open family offers a screen: Q's two measurements are frozen until about 12-16 and 12-18, and D is live in
      E4 and E5 (directive 9's measurement now reads them, below).
    - No revive condition in `plain.json` holds that a screen could test now (the report has the shortlist).
    - Kind (a) of directive 6. New mechanism: the payers' and collectors' trades around the settlement instant.
      Families H (#31) and I (#36) collected funding as carry; no row traded the price around a settlement.
    - Sub-family: Binance perps on settlement flows. The last two rows were #55 (Binance perps, forced flow) and
      #56 (Binance perps, news shocks): one venue, three different mechanisms, so the two-in-a-row rule holds.
  - **Probes** (counts only, no price, volume or outcome): 936 USDT symbols with funding files; 54,799 settlements
    with a rate of 0.10% or more in size over all of them (2024 4,105, 2025 20,160, 2026 to November 30,534). A
    self-test of the rule's functions on made-up bars passed its 21 checks.
  - **VERDICT.json: FAIL: luck t −2.04 < 2.72; stress −30.24% a month ≤ 0; money −2.92% a month < 20; one_bet
    −3.40% < 10.** The extra gate `settlement` passed (+0.0016). Class `costs` (+0.051% a position before costs,
    below zero after the primary costs).
    - 7,253 book positions on 741 dates (207 a month): −0.073% a position after costs (t −2.04); at leverage 1
      −$29.18 a month on $1,000.
    - Placebo: the half hour after the settlement beat the same trade at mid-interval by +0.16 points (t 2.77), so
      something does happen at the settlement, about a taker's round trip in size.
    - Who pays: the drift into the settlement was −0.013% (t −0.31); the push the claim needs was not visible.
    - 26 positions met a move of 19% or more against them within the half hour (−$1,183.93); the other 7,227 made
      +0.009% after costs (t 0.27).
  - **What it says about Z:** the settlement leaves a small return toward the paying side, about what a taker pays
    to cross twice. A taker a minute after the instant keeps nothing, and the side paying a large negative rate is
    the side that gets squeezed. P 0.1%, weeks "—". No refinement round: a stop leaves +0.009% a position, and the
    one positive slice (rates of 0.50% or more, +0.32% a position, t 2.01) is a higher threshold on the same
    variable, which directive 7's addendum does not allow; it is also too rare for a stage (about 1,360 positions,
    about 46 months).
  - **D unchanged (1.5%, weeks 4):** directive 9's measurement was frozen at 16:41 UTC (commit `f3d33b1`) before
    any price path was read, and its first interim reading is in D's row. It is no outcome evidence: its verdict
    needs `measure.py final` after about 12-17 06:03 UTC, then `--screen-verdict`.
  - **V and G unchanged:** directive 7's diagnoses 2 and 3 are in the report; neither revive condition holds.
  - **Ranks unchanged:** Q 1.0 (4% ÷ 4), D 0.38 (1.5% ÷ 4). Open families: D and Q. Live: E4 and E5 (D), E6 (Q).
  - **Pivot rule:** not triggered (#57 is a screen). **Registration:** none; the screen failed.
  - **Next:** S = 41 at least 4 hours after this screen's run (charter, "Funnel"), from the candidates the report
    lists.
- 2026-12-07 23:25 (director): **Q unchanged (P 4%, weeks 4); a second sub-family opened and closed in one run.**
  - **Evidence:** screen 41 (#58, kind (b); `screens/2026-12-07-kalshi-ladder-lag/`). A taker a minute behind the
    Binance perp on Kalshi's hourly crypto and metal ladders. FAIL on luck, stress, money and one_bet; the gate `lag`
    passed. Class `costs`: +2.10¢ a contract before costs at the fill minute's midpoint (t 3.08 by date), −1.12¢ after
    the half quote and the fee. That is −310.17% a month on $250 (−$775.43 a month).
  - **Why under Q and not a new family:**
    - lead directive 6 names kind (b) after Q ("the one kind with a raw plus in the record");
    - the mechanism is Q's: a binary's quote lags a 24/7 perp of its underlying;
    - all one-letter family names are used, and the tracker parses one-letter families only.
  - **Why P stays 4%:** Q's P and E6 rest on Polymarket's stock binaries while the exchange is shut, which this screen
    did not read.
  - **Ranks unchanged:** Q 1.0 (4% ÷ 4), D 0.38 (1.5% ÷ 4). Open families: D and Q. Live: E4 and E5 (D), E6 (Q).
  - **Pivot rule:** not triggered (#58 is a screen). **Registration:** none; the screen failed.
  - **Next:** S = 42 at least 4 hours after this screen's run (charter, "Funnel").
- 2026-12-08 04:52 (director, next screen S = 42, bar t ≥ 2.74; report `director-20261208-0452.md`): **Q unchanged
  (P 4%, weeks 4); a third sub-family opened and closed in one run.**
  - **Evidence:** screen 42 (#59, kind (b); `screens/2026-12-08-stock-perp-gap/`). Binance's stock perps against
    their own stock during US hours: a taker a minute behind a 0.30% premium-index gap. FAIL on luck, stress, money
    and one_bet; the gate `closure` passed (+0.024%). Class `no_signal`: −0.013% a position before costs, −0.213%
    after (t −3.64), −2.06% a month on $1,000 (−$20.55 a month). Only 0.12% of decision minutes held a gap, and the
    perp's own price made 7.9% of the closure.
  - **Why under Q and not a new family:** lead directive 6 names kind (b) after Q; the mechanism is Q's (a slow price
    against a liquid reference, here the perp against the exchange); all one-letter family names are used, and the
    tracker parses one-letter families only.
  - **Why P stays 4%:** Q's P and E6 rest on Polymarket's stock binaries while the exchange is shut, which this screen
    did not read.
  - **Ranks unchanged:** Q 1.0 (4% ÷ 4), D 0.38 (1.5% ÷ 4). Open families: D and Q. Live: E4 and E5 (D), E6 (Q).
  - **Pivot rule:** not triggered (#59 is a screen). **Registration:** none; the screen failed.
  - **Next:** S = 43 at least 4 hours after this screen's run (charter, "Funnel"). Kind (b) pairs left untested need
    recorded bid/ask history (Polymarket crypto strikes) or a forward record; kind (a) needs a mechanism with a named
    payer that is not a taker's round trip (#57, #59).
- 2026-12-08 10:03 (director, next screen S = 43, bar t ≥ 2.75; report `director-20261208-1003.md`): **R unchanged
  (P 0.1%, closed); a second sub-family opened and closed in one run.**
  - **Evidence:** screen 43 (#60; kind other, neither (a) nor (b): a slow public number against the market that settles
    on it; `screens/2026-12-08-gas-trend/`). It set the 7-day trend of AAA's national gas average against Kalshi's
    daily ladder `KXAAAGASD` on 221 eligible dates. FAIL on luck, stress, money and one_bet. Class `costs`: +0.76¢ a
    contract before costs (t 0.32, the same total as the no-trend placebo), −2.02¢ after (t −0.86), −61.17% a month
    on $20 (−$12.23 a month). The index trends (`trend_corr` 0.64), but the ladder prices the trend
    (`price_trend_slope` 0.81) and more: its implied median an hour after AAA's number was off by 0.89¢ RMSE, the
    trend forecast by 1.62¢.
  - **Why this candidate:** the best-ranked one naming a mechanism not yet in `strategies.md` (no row had used a
    published index's own momentum against the market that settles on it); no revive condition in `plain.json`
    held. The last two rows (#58, #59) were Q's, in two different sub-families.
  - **Why under R and not a new family:** the mechanism is R's (a published number against Kalshi's quotes); all
    one-letter family names are used, and the tracker parses one-letter families only. R's name and its plain words
    now cover daily series too.
  - **Ranks unchanged:** Q 1.0 (4% ÷ 4), D 0.38 (1.5% ÷ 4). Open families: D and Q. Live: E4 and E5 (D), E6 (Q).
  - **Pivot rule:** not triggered (#60 is a screen). **Registration:** none; the screen failed.
  - **Next:** S = 44 at least 4 hours after this screen's run (charter, "Funnel"). Kalshi's other daily series settle
    on published numbers too (the catalogue in `LEARNINGS.md`, screen 43). This result says the ladder's quotes
    carry more than the published path, so a daily series needs an information source with a keyless history that
    the quotes may lack.
- 2026-12-08 15:59 (director, next screen S = 44, bar t ≥ 2.76; report `director-20261208-1559.md`): **Q unchanged
  (P 4%, weeks 4); a fourth sub-family opened and parked (void) in one run.**
  - **Evidence:** screen 44 (#61, kind (b); `screens/2026-12-08-letf-perp-gap/`). Six Binance leveraged-ETF perps
    against L times their underlying's perp while the US exchange is shut (TQQQ and SQQQ on QQQ, TZA on IWM, TSLL on
    TSLA, NVDL on NVDA, MSTU on MSTR; 98 nights 07-13..11-27). VOID: units 17 < 30. Class `no_answer`. 38 positions
    on 17 nights: +0.584% a position before costs (36 of 38 won), +0.167% after (t 1.62 by night), +0.82% a month on
    $1,200 (+$9.86 a month), stress −0.48%. The strays closed (+0.59% a position), but 3,032 of the 3,081 sized
    signals could not take $100 of the night's taker flow.
  - **Why this candidate:** the best-ranked one naming a mechanism not yet in `strategies.md` (no row had traded a
    leveraged ETF, or two perps tied by a fixed multiple); no revive condition in `plain.json` held. Kind (b), a liquid
    24/7 perp against a thin one, on months of free 1-minute history. The last two rows were #59 (Q) and #60 (R).
  - **Why under Q and not a new family:** the mechanism is Q's (a slow price against a liquid reference, here the
    leveraged perp against L times the underlying's perp); all one-letter family names are used, and the tracker
    parses one-letter families only.
  - **Why P stays 4%:** Q's P and E6 rest on Polymarket's stock binaries while the exchange is shut, which this screen
    did not read.
  - **Ranks unchanged:** Q 1.0 (4% ÷ 4), D 0.38 (1.5% ÷ 4). Open families: D and Q. Live: E4 and E5 (D), E6 (Q).
  - **Pivot rule:** not triggered (#61 is a screen). **Registration:** none; the screen was void.
  - **Next:** S = 45 at least 4 hours after this screen's run (charter, "Funnel"). Night strays between thin and
    liquid perps exist but are capacity-bound; a kind (b) pair needs a slow market with real size behind its quotes.
- 2026-12-09 01:06 (director, next screen S = 45, bar t ≥ 2.76; report `director-20261209-0106.md`): **E unchanged
  (P 0.2%, closed); a new sub-family opened and parked (`no_answer`) in one run.**
  - **Evidence:** screen 45 (#62, kind other; `screens/2026-12-09-kalshi-tick-floor/`). The near-certain side of
    Kalshi's hourly crypto ladders (7 coins; the side the Binance perp put 4σ or more from losing) bought at 95-99¢ in
    the last 30 minutes, 60 days 10-09..12-07. FAIL: luck t 1.03 < 2.76; money pct_month 9.78 < 20; one_bet
    pct_month_without_best 4.33 < 10 (stress +0.68 passed). Class `no_answer`. 554 positions on 53 dates won 551:
    +0.49¢ a contract after costs, +9.78% a month on $280 (+$27.38 a month). Three flips in one-hour jumps took $58.71.
    The floor's offers were rare until 12-06 (0.53% of near-certain minutes), then 16-20% on 12-06..07.
  - **Why this candidate:** the best-ranked one naming a mechanism not yet in `strategies.md` (no row bought the
    near-certain side of a ladder at the tick floor against a reference price); no revive condition in `plain.json`
    held. Free point-in-time data (Kalshi's live route from 10-09, Binance archives) and #58's tested download code.
    The last two rows were #60 (R) and #61 (Q).
  - **Why under E:** the mechanism is E's favourite-longshot bias, made structural by the 1¢ grid, and the screen was
    E's revive test (a bias larger than the spread plus the fee). Here +3.65¢ at the midpoint against 3.05¢ of half
    quote and 0.11¢ of fee: above them, but within luck.
  - **Why P stays 0.2%:** the one positive line needs at least 30 new dates with a position from 12-08, which ends
    after the 2027-01-04 deadline, and two days of frequent offers are no evidence that they last.
  - **Ranks unchanged:** Q 1.0 (4% ÷ 4), D 0.38 (1.5% ÷ 4). Open families: D and Q. Live: E4 and E5 (D), E6 (Q).
  - **Pivot rule:** not triggered (#62 is a screen). **Registration:** none; the screen failed.
  - **Next:** S = 46 at least 4 hours after this screen's run (charter, "Funnel"). Near-certain prices need many
    positions to average out jumps that come far more often than the normal law says (0.90% of positions moved 4σ or
    more toward a loss); a floor that is rarely offered cannot supply them.
- 2026-12-09 10:41 (director, next screen S = 46, bar t ≥ 2.77; report `director-20261209-1041.md`): **Q unchanged
  (P 4%, open); a fifth sub-family opened and closed (`costs`) in one run.**
  - **Evidence:** screen 46 (#63, kind (b); `screens/2026-12-09-kalshi-15m-floor/`). Kalshi's 15-minute coin race
    (`KXCRYPTOLEAD15M`; the coin of BTC, ETH, SOL, XRP and HYPE with the highest return pays $1) against a five-coin
    model from the Binance perps, 5,392 events closing 10-12..12-07. FAIL: luck t -2.97 < 2.77; stress
    stress_pct_month -1032.78 <= 0; money pct_month -754.99 < 20; one_bet pct_month_without_best -824.35 < 10. Class
    `costs`: +$896.40 before costs (t 1.92 by date), −$1,413.87 after ($1,623.40 of half quote, $647.67 of fees),
    −754.99% a month on $100 (−$754.99 a month). The midpoints matched the share won by coin within 0.65¢ at the first
    minute and forecast better than the model (Brier t 3.88); they lagged the perps by +1.43¢ in 3 minutes.
  - **Why this candidate:** the best-ranked family (Q, rank 1.0) and a mechanism not yet in `strategies.md` (no row
    priced a contest between several assets: variance neglect and leader misjudgment); no revive condition in
    `plain.json` held. The last two rows were #61 (Q, leveraged-ETF perps) and #62 (E, tick floor).
  - **Folder name:** the folder was opened for the tick floor (#62) on Kalshi's 15-minute crypto up/down markets; the
    coverage probe found them on a 0.1¢ grid near the extremes (`tapered_deci_cent`), so that idea was dropped before
    any freeze, and the same probe found the race. One idea was frozen there.
  - **Why P stays 4%:** Q's P rests on E6 and the two book measurements (about 12-16..18), which the race does not touch.
    Kalshi's crypto quotes now failed twice against the perps (#58, #63) the same way: a midpoint lag (+1.81¢ there,
    +1.43¢ here) smaller than the half quote and the fee (#58: 3.2¢ a contract; here $1,623.40 and $647.67 against
    +$896.40 before costs). Kalshi crypto against the perps is not a sub-family to reopen.
  - **Ranks unchanged:** Q 1.0 (4% ÷ 4), D 0.38 (1.5% ÷ 4). Open families: D and Q. Live: E4 and E5 (D), E6 (Q).
  - **Pivot rule:** not triggered (#63 is a screen). **Registration:** none; the screen failed.
  - **Next:** S = 47 at least 4 hours after this screen's run (charter, "Funnel"). A kind (b) pair needs a slow market
    whose quotes stay still for minutes after the liquid one moves, not one whose midpoint follows within minutes and
    costs more to cross than the lag.
- 2026-12-09 16:45 (director, next screen S = 47, bar t ≥ 2.78; report `director-20261209-1645.md`): **no screen,
  no candidate qualifies; S stays at 46.** No P changes, no new family, ranks unchanged (Q 1.0, D 0.38), pivot rule
  not triggered.
  - **Surveyed and dropped: touch pricing in crypto "hit" markets**, a mechanism not in `strategies.md` (a strike
    pays if the price touches it at any time before the end; buyers may pay for far touches as lottery tickets, or
    price the touch like a close above the strike). Notes folder `screens/2026-12-09-notes-screen47-survey/`, listing
    fields and settled counts only, no price read:
    - Polymarket's daily ladders ("What price will Bitcoin hit on December 8?"): 1,088 events since 2026-03 for BTC,
      ETH, SOL and XRP, 10-16 strikes each, plus 297 weekly and 163 monthly ladders. Their only history is the
      1-minute midpoint, so `lab/director.md` ("never the midpoint") and the 11-22 exclusion rule a screen out; #10
      adds that the market beat an options model on Polymarket's crypto ladders.
    - Kalshi's touch series keep bid/ask candles, but none of 203 MAX/MIN series has 15 settled events. The monthly
      crypto pairs (`KXBTCMAXMON` and the like, 8 coins) hold 8-12 each since 2026-01..04. The coins move together,
      so the independent unit is the month, about 11 so far: void.
  - **Weighed and not run:** Kalshi FX and commodity binaries against a liquid market (#58's lag again, with no
    diagnosis); Kalshi index ladders in European hours (20-37¢ quotes overnight, 12-04 census); V at an earlier hour
    (a variant of a closed-kind screen, #50); a premium on round-number strikes (E's bias; #44 found Kalshi's
    midpoints fair, and no E revive holds).
  - **What could change this:** a recorder set for Polymarket's daily crypto hit ladders (a Mac session) would allow
    a screen at recorded books after about 30 dates, after the 2027-01-04 deadline. The Q measurements (about
    12-16..18) and directive 9's (about 12-17) may open Q's sister markets or D's next step.
- 2026-12-10 01:04 (director, next screen S = 47, bar t ≥ 2.78; report `director-20261210-0104.md`): **no screen,
  no candidate qualifies; S stays at 46.** No P changes, no new family, ranks unchanged (Q 1.0, D 0.38), pivot rule
  not triggered. J's row gains the UVXY perp as evidence; its P stays 0.1%.
  - **Nothing since 12-09 16:45 opens a candidate:** no new lead directive; no revive condition holds (the soonest,
    #62's 30 dates from 12-08, is complete no earlier than 01-06); the Q and D measurements report about 12-16..18.
  - **New ideas weighed, none run** (no script ran, no price was read). Each fails the power check of
    `lab/director.md` ("Choosing", step 4) before any data are needed; units needed = ((2.0 + 0.84) × sd ÷ mean)².
    - **The VIX futures' roll on Binance's UVXY perp** (J's premium without options): one short held is one unit a
      day, so a 180-day stage confirms only a daily Sharpe of about 0.26 (about 4 a year), whatever the rule that
      times it.
    - **Fading crypto perps after a Korean exchange's listing announcement** (B's listing events, a new payer: buyers
      at the Korean open). At about 6 events a month (an estimate, not counted) a 180-day stage holds about 36; that
      needs a per-event Sharpe of 2.84 ÷ √36 ≈ 0.47. B's power proof (#8) stands.
    - **Leveraged-ETF rebalancing into the US close on Binance's stock perps** (directive 6's intraday momentum, with
      the funds' closing flow as the payer): the edge must clear #35's 0.2% round trip in one half hour a day, and a
      gain of that size against half-hour moves of a percent or so (an estimate) needs thousands of positions; the
      perps' history from 2026-02 holds about 200 trading days.
    - **Kalshi FX ladders against a liquid quote** (directive 6, item 3b): #58 and #63's lesson stands (a midpoint lag
      smaller than the half quote and the fee), and `LEARNINGS.md` (Ops) records no keyless 1-minute FX history to
      read the lag against.
- 2026-12-13 03:10 (director, weekly map review, the fifth; report `director-20261213-0310.md`). Evidence since the
  12-05 23:29 review: screens #48-#63 and E7's kill, each already logged with its P change in the run that produced
  it; since the 12-10 01:04 line, only the live metrics below (no screen, no closure, no lead directive).
  - **D 1.5% → 0.8%** (weeks 4, E5's verdict 2027-01-03). E5 (`lab/status.json`, tick 12-13 02:59): 10 bets in 8 days,
    $50.28 staked, about 1.2 bets a day against its Power section's 3.7; at that pace the stage stakes about $175, so
    +20% ($80) needs about +45% a dollar, more than twice its plan's +21%. Its first 18 resolved forecast events scored
    0.016 worse than the midpoint by Brier (t 0.69); 2 bets resolved (+$1.08 net). E4: 39 bets, 1 resolved, −0.75%;
    its frozen +5% bar can give at most "real, too small" below about +40% a dollar. Directive 9's drift measurement
    (about 12-17) is still the next D evidence.
  - **Q 4% → 3%** (weeks 4, E6's verdict 2027-01-03). E6: +$62.17 (+12.43% on $500) after 5 of 18 target days, fills
    on 2 (5 positions), t 0.13, −5.05% without the S&P 500 cluster. At 40% of target days with a fill the stage holds
    about 7 dated units; at #41's per-date Sharpe (t 2.38 on 100 dates, about 0.24) the expected t on 7 is about 0.6
    against the bar of 2.0. The book and wide measurements (about 12-16 and 12-18) can still open a longer stage after
    the deadline, which is most of what is left of Q's P.
  - **Every other family unchanged.** No revive condition holds: #62's 30 dates from 12-08 complete no earlier than
    01-06; G's 30 lasting crosses need about 22 days of unread game record (about 12-29); T's and U's revives are of the
    closed kind (a taker a minute behind sports with a gap under 3¢).
  - **Research weighed, no family added** (two web searches, abstracts only):
    - Gebele (arXiv 2605.31431, May 2026): collateral locked until settlement puts an annualized "settlement wedge" in
      prediction prices, so long-dated favourites trade below their chance. Ceiling by arithmetic: a 95¢ favourite
      that settles in 90 days returns about 5.3% in 3 months, about +1.7% a month at the whole bank, under +20%; S
      (#47) found the shorter version fair after costs. Not a candidate.
    - Moshrefi (arXiv 2607.14430, July 2026): sports price deviations that depend on time to expiry and product type.
      A sports taker on recorded quotes is the closed kind (map header, 12-07) unless the gap is 3¢ or more; the
      abstract gives no size. Not a candidate without a size.
    - Kalshi's CPI and jobs ladders: a Federal Reserve working paper (2026) finds them calibrated and better than the
      consensus on headline CPI, so R's lesson (Kalshi prices the published part and more) extends there.
  - **Rank:** Q 3% ÷ 4 = 0.75, D 0.8% ÷ 4 = 0.20. **Pivot rule:** no family has two dead experiments in a row (T has
    one). **Registration:** no candidate meets the three conditions (no screen has passed; screen 47 is not yet frozen),
    so nothing is registered, and 12-13 is the last day a stage could finish by the 2027-01-04 deadline.
- 2026-12-16 01:30 (director, `next screen`, S = 47; report `director-20261216-0122.md`). Screen 47
  (`screens/2026-12-10-kalshi-15m-ties/`, F, a new sub-family: Kalshi's 15-minute windows through the contract's
  "no data" fallback clause) frozen 01:23:29 and run: **VOID: units 16 < 30** (class `no_answer`, row #64). The premise
  failed on the mechanism's own number: Pyth's feeds kept moving while CME was shut (1.17% of 60,875 windows tied; 19
  followed two ties, 2 of them tied; none on WTI or natural gas). **F unchanged at 0.1%, closed (small)**; the new
  sub-family revives only on a reference that really stops publishing. No other P changes.
- 2026-12-16 08:50 (director, `next screen`, S = 48, bar t ≥ 2.79; report `director-20261216-0820.md`): **no screen,
  no candidate qualifies; S stays at 47.** No P changes, no new family, ranks unchanged (Q 0.75, D 0.20), pivot rule
  not triggered. No revive condition holds (the soonest: #62's 30 dates from 12-08, about 01-06; G's lasting crosses,
  about 12-29). Weighed (notes `screens/2026-12-16-notes-screen48-survey/`, coverage only):
  - **The earnings "beat" base rate** (companies beat the consensus most quarters): Kalshi's quarterly report ladders
    (`KXORCLEPS`, `KXCOSTREV` and 10 more) hold one settled event each, all from 12-01..12-14, with no consensus in the
    rules; every other "earnings" series is a mention market that #51 read. A lead for after the January-February
    2027 season, if a point-in-time consensus can be found keyless.
  - **The draw bias in three-way soccer markets** (bettors back a team, not the draw): the literature found draws
    paying more than home or away bets at bookmakers but short of the margin; on Kalshi a draw near 27¢ costs about
    2.4¢ (half quote and fee), about 9% a dollar, so the bias would have to be several times the published size.
  - Mention markets after 12-06 (#51's revive), forced selling on the held-out year (#55's revive) and Polymarket's
    weekly stock hit ladders (held by lead directive 2 until a Q measurement says GO) were set aside again.
- 2026-12-16 19:40 (director, `next screen`, S = 48, bar t ≥ 2.79; report `director-20261216-1920.md`): **no screen,
  no candidate qualifies; S stays at 47.** No P changes, no new family, ranks unchanged (Q 0.75, D 0.20), pivot rule
  not triggered. Nothing new since 08:50: no lead directive, no revive date reached, and the book measurement
  (`screens/2026-12-02-stock-binaries-book/`) is still waiting (9 of 10 qualifying days; next day to judge 12-17).
  - **One lead added, with a date** (notes `screens/2026-12-16-notes-screen48b-nearclose/`, coverage only): #62's
    tick floor (E) on Polymarket's daily stock "Up or Down" markets in the last half hour before the 16:00 ET close,
    against the Binance stock perp's move since the previous close. The `pm-updown` record holds about 20 two-sided
    markets a date in the 30-5 minutes before the close, at 4-5 of 6 snapshots, and no rule has read those hours (E6
    and the Q measurements decide at 17:00-09:00 ET). It has 11 complete dates against a void line of 30: due about
    2027-01-13. The number that would show the sellers stopped: the share of near-certain market-snapshots offered
    at 95-99¢.
- 2026-12-18 00:15 (director, `request` from the observer's 12-17 review; report `director-20261218-0000.md`): **D's
  measurement (directive 9) is NO-GO** (`screens/2026-12-07-llm-price-drift/VERDICT.json`: slope slope_t_7d 1.88 < 2;
  `beats_spread` passed, +1.83¢; strategy row #65, class `no_answer`). It first wrote units 0: CLOB `/prices-history`
  answers 410 since 12-11, fixed once with `--fix` to Data API v2 `as_of`. On 100 events the midpoint moved toward
  the forecast by about a third of the gap at 3 days (slope 0.33, t 2.31; +5.56¢ on gaps ≥ 6¢ against a 3.73¢ round
  trip) and less at 7 days. **No P change now:** D's P is weighed at the 12-20 review with E4/E5 and this reading,
  together with the observer's item on E6 for Q. The 3-day drift is a dated lead only on events from 12-10 on.
  The two Q measurements wait: book (10 of 10 qualifying days; Binance's 12-17 day files not yet published), wide
  (next day to judge 12-18).
- **2026-12-18 13:35 (director):** **Q: the book measurement of #41 is NO-GO**
  (`screens/2026-12-02-stock-binaries-book/VERDICT.json`: capacity fills_per_day 0.70 < 2.80; units 70, 10 qualifying
  days; strategy row #66, class `no_answer`). 12 signals and 7 fills on target days 12-03..12-17; all 5 misses moved
  more than 1¢ within 5 minutes; 10 of 17 tickers never signalled. Per its protocol, strategy 41's branch is closed
  and no other variant of it is designed. Q now rests on the wide measurement (9 of 10 qualifying days judged, next
  12-18, due about 12-19) and on E6. **No P change now:** this halves Q's route to a stage, but the wide shot is due
  tomorrow; Q's P is set at the 12-20 review with both verdicts and E6.
- 2026-12-18 22:55 (director, `next screen`, S = 48, bar t ≥ 2.79; report `director-20261218-2251.md`): **no screen,
  no candidate qualifies; S stays at 47.** No P changes, no new family, ranks unchanged (Q 0.75, D 0.20), pivot rule
  not triggered. The wide measurement waits for Binance's 12-18 files (about 12-19). Weighed, nothing run, no price
  read:
  - **`pm-updown` in regular US hours.** No rule has read 09:30-15:30 ET. It is a stale quote behind the perp, the
    mechanism of #58, #59 and #63, and the record holds about 13 trading dates against a void line of 30 (about
    mid-January).
  - **Kalshi combos.** #44 excluded them. They trade by request for quote with no standing book, so no honest paper
    fill exists.
  - **Weekend box office on Kalshi.** This is R's published-part mechanism, which #46 and #60 found already priced.
- **2026-12-19 09:05 (director, `next screen`; report `director-20261219-0709.md`):** **Q: the wide measurement is
  NO-GO** (`screens/2026-12-03-stock-binaries-wide/VERDICT.json`: power power_ratio 0.33 < 1; the money gate held at
  184.98% a month; units 531, 10 of 10 qualifying days; strategy row #67, class `no_answer`). 19 signals, 15 fills
  (1.5 a day) on target days 12-07..12-18, fills on 7 of 10 days, 85.4 fill days available in a 180-day stage
  against 259.5 needed; signals from 6 of 17 listed tickers, all between 01:00 and 09:00 ET but one. Per its
  protocol the wider rule is closed and no other variant is designed; with both measurements NO-GO, Q's overnight
  branch has no further shot, and `pm-stock-hit` stays held (lead directive 2, item 4, released it only on a GO). Q
  now rests on E6 alone (live, −100.47% of its $500 bank on day 13 of 29, `lab/status.json`). **No P change now:**
  Q's P is set at the 12-20 weekly review with both verdicts and E6. No screen 48 this run; S stays at 47.
- 2026-12-19 13:45 (director, `next screen`, S = 48, bar t ≥ 2.79; report `director-20261219-1340.md`): **no screen,
  no candidate qualifies; S stays at 47.** No P change, no new family. No script read a price. Input for the 12-20
  review:
  - **#65's revive (D, the 3-day drift) cannot reach a screen soon.** E4 and E5 made about 90 forecasts from 12-10 to
    12-16, the ones with 3 days of path by now. That is about 60 events, and about 30-35 with gaps of 6¢ or more
    (estimated from forecast timestamps; no price read). From #65's 3-day numbers (+5.56¢ at t 2.67, so about 16¢
    sd an event if about 59 events; +1.83¢ above the spread), the expected net t is about 0.11 × √events (1.83 ÷ 16), about 0.65 on 35 events. A screen
    at t 2.79 with 80% power needs about 1,000 qualifying events. A forward stage at the experiment bar (2.0) needs
    about 600 at the primary cost and about 1,170 if stress adds 0.5¢ a round trip. At about 5 qualifying events a
    day from E4 and E5, that is 120 days or 230 days. From 01-03 only E4 forecasts, so about half the rate.
  - **Kalshi daily S&P 500 and Nasdaq-100 ladders overnight against the Binance SPY and QQQ perps.** Kalshi's books
    are deeper than Polymarket's, which was #41's limit. But the mechanism is #41's (stock binaries priced while the
    exchange is shut), and #41's revive is "do not revive". So it does not qualify as screen 48. A lead decision
    could reopen it.
- **2026-12-19 18:10 (director, the observer's request; report `director-20261219-1803.md`):** **Q 3% → 0.2%,
  weeks 4 → —, status live → closed (`no_signal`).**
  - **Evidence.** The observer killed E6 on verified futility at its day-14 checkpoint
    (`reports/observer-20261219-1758.md`; strategy row #68, class `no_signal`).
    - 15 positions on 7 of 10 computed target days; 2 won.
    - Net −$584.64 on the $500 bank (−116.93%, −$1,245.46 a month); stress −$596.34; t −1.26. It was below zero
      before fees too.
    - On the model's own picks the decision midpoint forecast better than the model (Brier +0.052, t 2.27).
    - Both book measurements were NO-GO (#66, #67).
  - **Pivot rule.** E6 is Q's first dead experiment, so the rule (two dead in a row) is not triggered. No Q candidate
    is left anyway.
  - **Why a clean no and not "no answer".** At recorded quotes the forward test found the quotes better than the
    model, and that is the mechanism's own number. It repeats screen 25's September-November slice (−5.7% a dollar),
    not its full-sample +25.2%.
  - **Revive.** Only with a mechanism other than the perp-led overnight model. #61 (leveraged-ETF perps at night,
    void) keeps its own revive.
  - **Ranks now.** D (0.20) is the only open family with a weeks number, and E4 and E5 are live in it. The request
    leaves the next candidate to the 12-20 weekly review. That review must look for new families, because no open
    family can take a new test.
- **2026-12-20 00:55 (director, `next screen`; report `director-20261220-0019.md`):** **G unchanged (0.1%, closed
  (costs)); one more void in G.** Screen 48 (`screens/2026-12-19-kalshi-book-line/`, strategy row #69, frozen 12-19
  18:48 UTC by an earlier session and finished in this run) bought a Kalshi game team when DraftKings' closing line
  put it ≥ 3¢ above Kalshi's ask after the fee.
  - **Verdict: VOID, units 4 < 30** (class `no_answer`). Of 1,997 men's college basketball, NBA and NHL games with a
    line and a quote (11-03..12-18), 6 qualified (`signal_share` 0.003).
  - **The mechanism's own number says nobody pays:** the closing line forecast no better than Kalshi's pre-game
    midpoint (Brier difference +0.00027, t 1.03, 1,953 games). The opening-line variant (information only) lost
    1.79¢ a contract on 332 positions.
  - **Why P does not move:** G was already closed at 0.1%. This adds a third route that found no tradable gap: a
    Polymarket bid against Kalshi (#38), the locked pair in games (#54), and now Kalshi against the sportsbook
    before games (#69). Revive for #69: strays in ≥ 2% of games on a window no screen has read.
- **2026-12-20 06:10 (director, weekly map review, the sixth; report `director-20261220-0549.md`).** Evidence since
  the 12-13 03:10 review: #64 (F, void), #65 (D, NO-GO), #66 and #67 (Q, NO-GO), #68 (E6 killed, Q closed 12-19),
  #69 (G, void), each already logged in its own run; the live metrics of E4 and E5 (`lab/status.json`, ticks 12-20
  05:43 and 05:49); and research below.
  - **D 0.8% → 0.4%, weeks 4 → 2** (E5's verdict 2027-01-03).
    - **E5** at day 15 of 30: +$8.60 (+2.15% on $400; stress +$6.97), 19 bets, 5 resolved, t 0.05. Its 30-day bar is
      $80. Its $70.25 still open, at a 55.6¢ mean fill, would pay about +$56 if every position won: $8.60 + $56 is
      under $80. So a pass needs nearly every open bet and most new ones to win.
    - **The model is no better than the price so far:** on E5's 61 resolved forecast events the model's Brier is
      0.0065 worse than the midpoint (t 0.46).
    - **#65 NO-GO** (12-18): the 7-day slope missed (t 1.88); the 3-day drift toward the forecast (about a third of
      the gap, t 2.31) is a lead that needs about 600-1,170 events (log 12-19 13:45).
    - **E4** at day 16 of 180: −1.03%, 58 bets, 4 resolved. Under its frozen +5% bar, +20% a month would need about
      +40% a dollar.
    - What is left of D's P is a late E5 run of wins, and a dedicated forecaster after the deadline if the 3-day
      drift holds on new events.
  - **Q stays 0.2%, closed (`no_signal`)**, as set on 12-19 18:10 after E6's kill. **G stays 0.1%** after #69.
    **F stays 0.1%** after #64. No other family moved: no closed experiment, no lead directive and no measurement
    touched them.
  - **Revive conditions: none holds today.** The nearest by date: G's lasting crosses on unread game record (about
    12-29), #61's 30 new nights (about 12-31), #62's 30 dates with a position from 12-08 (no earlier than 01-06),
    the near-close tick floor on `pm-updown` (30 dates about 01-13), `pm-updown` in US hours (mid-January). #51's
    mention-market line (events after 12-06, premium ≥ 6¢ at the midpoint) has about two weeks of events, and its
    premium was below zero in October and November.
  - **Research weighed, no family added** (three web searches and one abstract):
    - Kampakis, Sun and Firoozye (arXiv 2612.15568, submitted 2026-09-07): 491,202 resolved Polymarket markets and
      766 million trades, 2022-2026. Prices forecast well. The favourite-longshot bias shows in markets counted
      equally and disappears weighted by volume. A leakage-safe gradient-boosting model did not beat the price out of
      sample (AUC 0.9554 against 0.9563). Taker strategies lost 14% to 53% after fees and spreads. Maker profits
      collapse above about $15 of capital. This is the lab's own finding (E, K, L, Q) on a far larger sample, and it
      lowers the chance that any mechanical Polymarket rule is left.
    - Bürgi, Deng and Whelan (GWU working paper 2026-001): Kalshi shows a favourite-longshot bias, with cheap
      contracts winning far less often than break-even after fees, and the bias shrinking over time. #44 found NO at
      the real ask on 85-98¢ YES markets at −2.1% a dollar (t −10.5). E stays closed.
    - Weekend perps calling Monday's open (industry reports, Crypto.com May 2026; Blockworks found 50.7% on
      Hyperliquid's stock perps): Q's and N's mechanism, both closed.
  - **Rank:** D 0.4% ÷ 2 = 0.20, the only open family with a weeks number. E4 and E5 already test it, and the cap is 3
    a family, but no D candidate meets the three registration conditions: a new forecaster has no screen and no power
    inside 180 days at the measured effect.
  - **Pivot rule:** not triggered. No family has two dead experiments in a row (Q, T and H have one each; E3 was
    stopped for the venue, not on a result).
  - **Registration:** none. No screen has passed, and no candidate meets the three conditions. Neither the empty
    slots nor the digest's number is a reason to register.
  - **End test, Search:** this review added no family with P ≥ 2%.
- **2026-12-20 08:20 (director, `next screen`, S = 49, bar t ≥ 2.79; report `director-20261220-0627.md`):** **V 0.2% →
  0.1%; status unchanged (parked, `no_answer`); the decided-favourite rule closed (`no_signal`).**
  - **Evidence:** screen 49 (#70; `screens/2026-12-20-kalshi-temp-decided/`). Verdict: FAIL: luck t -23.56 < 2.79;
    stress stress_pct_month -392.08 <= 0; money pct_month -199.82 < 20; one_bet pct_month_without_best -206.38 < 10.
    2,681 decided favourites (bid 90-99¢ at 21:00 local) on 164 dates. Their NO, bought at a mean 1.07¢, won once.
    Favourites bid 99¢ won 2,619 of 2,619.
  - **Why this candidate:** #50's own `RESULT.md` named it as untested, with the settlement detail as its only reason
    (the climate report's maximum against the hourly readings). It was run as the one refinement round from a
    diagnosis allowed by the closed-kind rule, on dates #50 did not read. No other candidate qualified (weekly review
    12-20 06:10). The last two rows were #68 (Q) and #69 (G).
  - **Why P falls:** the settlement-source route inside V is answered with a clean no. What is left of V is a decision
    time earlier in the day, where Le's 0.87 slope implies about a taker's cost. #50's revive still applies.
  - **Ranks unchanged:** D 0.20 is the only open family with a weeks number. **Pivot rule:** not triggered (a screen,
    not an experiment). **Registration:** none; the screen failed.
  - **Data note:** every Kalshi daily-high series has closed at minute :59, a minute before the hour, since the 12-11
    measured date, and 7 older series did so until mid-August. A future protocol on these series must accept closes at :59 (`LEARNINGS.md`).
- **2026-12-20 14:40 (director, `next screen`, S = 50, bar t ≥ 2.80; report `director-20261220-1321.md`):** **E
  unchanged (0.2%, closed (`costs`)); a new E sub-family, draw aversion in Kalshi soccer, opened and closed in this run.**
  - **Evidence:** screen 50 (#71; `screens/2026-12-20-kalshi-soccer-draw/`). Verdict: FAIL: luck t -4.61 < 2.80;
    stress stress_pct_month -81.99 <= 0; money pct_month -51.79 < 20; one_bet pct_month_without_best -54.13 < 10.
    Class `costs`: +0.193¢ a contract at the fill minute's midpoint (t 0.49), −$4,271.03 after costs on 12,051
    positions (−$207.17 a month on $400). The mechanism's number, the draw rate minus the Tie midpoint over 14,642
    quoted games, was +0.085¢ (t 0.24).
  - **Why this candidate:** a mechanism no row had named ("fear of the draw", Lezana 2026, Journal of Sports
    Economics), screenable at recorded Kalshi quotes, with 21,518 settled three-way soccer events in 142 series
    (probes, listing fields only). Not the closed kind: the decision is before kickoff. The last two rows were #69 (G)
    and #70 (V).
  - **Why P does not move:** E was already closed at 0.2% on the same finding: Kalshi's midpoints are fair, and a taker
    pays about 2¢ a contract (here 0.62¢ of half quote and 1.35¢ of fee).
  - **Ranks unchanged:** D 0.20 is the only open family with a weeks number. **Pivot rule:** not triggered.
    **Registration:** none; the screen failed.
  - **Data note:** Kalshi's soccer game markets carry `occurrence_datetime` ≈ kickoff + 2.8-3 hours (the Tie's close
    came a median 0.75-1.1 hours before it), but 6,653 of 23,910 settled events listed by the two routes lacked an
    occurrence or open time, and every regular event fell on 2026-04-19 or later (`LEARNINGS.md`).
- **2026-12-20 21:20 (director, `next screen`, S = 51, bar t ≥ 2.81; report `director-20261220-2022.md`):** **E
  unchanged (0.2%, closed (`costs`)); a new E sub-family, the preference for the over in Kalshi game totals, opened and
  closed in this run.**
  - **Evidence:** screen 51 (#72; `screens/2026-12-20-kalshi-totals-under/`). Verdict: FAIL: luck t -4.48 < 2.81;
    stress stress_pct_month -372.76 <= 0; money pct_month -265.58 < 20; one_bet pct_month_without_best -285.70 < 10.
    Class `no_signal`: −0.041¢ a contract at the fill minute's midpoint (t −0.07), −$3,468.34 after costs on 7,007
    positions (−$1,991.84 a month on $750). The mechanism's number, the under's win rate minus its midpoint over 8,943
    quoted lines, was +0.368¢ (t 0.70); the over at its ask on the same positions lost −2.39¢ (t −4.03).
  - **Why this candidate:** a mechanism no row had named (bettors root for scoring and lift the over; Paul and
    Weinbach 2002/2005 on sportsbook totals), on the line nearest even, which #44's long-shot test never read; Kalshi
    lists about 200 whole-game totals a day (probes, listing fields only). Not the closed kind: the decision is before
    the start. The last two rows were #70 (V) and #71 (E, the draw, another mechanism).
  - **Why P does not move:** E was already closed at 0.2% on the same finding, and this adds one more fair Kalshi
    sports midpoint (#21, #44, #48, #49, #52, #69, #71, now #72).
  - **Ranks unchanged:** D 0.20 is the only open family with a weeks number. **Pivot rule:** not triggered.
    **Registration:** none; the screen failed.
  - **Data note:** in Kalshi's total series the occurrence time is about the start + 4 h in soccer and + 2.7-3.1 h in
    basketball, hockey and football; closes inside a totals ladder depend on the score, so no close may filter events
    (`LEARNINGS.md`).
- **2026-12-21 09:40 (director, `next screen`, S = 53, bar t ≥ 2.82; report `director-20261221-0857.md`):** **V
  0.1% → 0.1%, status parked (`no_answer`) → closed (`no_signal`).**
  - **Evidence:** screen 52 (#73; `screens/2026-12-21-kalshi-temp-noon/`, frozen 12-21 02:23 UTC by a run that stopped
    during the download; finished in this run). Verdict: FAIL: luck t -2.22 < 2.82; stress stress_pct_month -25.12 <=
    0; money pct_month -17.82 < 20; one_bet pct_month_without_best -20.30 < 10. Class `no_signal`: −0.456¢ a contract
    at the fill minute's midpoint (t −0.40), −$906.56 after costs on 708 positions (−$57.01 a month on $320). The
    mechanism's number, the favourite's win rate minus its decision midpoint over 837 quoted 70-96¢ favourites at 14:00
    local, was +1.472¢ (t 1.28), the opposite sign to the claim.
  - **Why the status changes:** V was parked because no tested hour had undecided favourites (#50). #73 found such an
    hour (837 favourites in 70-96¢ on 2025-01..2026-04) and the favourites were not overconfident there. With #70, the
    family's claim failed at every hour the lab could test, so the clean answer is no signal.
  - **Ranks unchanged:** D 0.20 is the only open family with a weeks number. **Pivot rule:** not triggered.
    **Registration:** none; the screen failed.
- **2026-12-21 16:40 (director, `next screen`, S = 53, bar t ≥ 2.82; report `director-20261221-1626.md`):** **no
  screen, no candidate qualifies; S stays at 52.** No P changes, no new family, ranks unchanged (D 0.20 the only open
  family with a weeks number), pivot rule not triggered. No revive condition holds (dates unchanged: G about 12-29,
  #61 about 12-31, #62 no earlier than 01-06, `pm-updown` near the close about 01-13). Weighed:
  - **#65's 3-day drift, exit before resolution (D; #65's revive "on new questions").** E4 and E5 already made the
    forecasts forward, so the screen costs no new tokens. Rule: E4/E5's own bets, entry at the recorded fill ask, exit
    3 days later. Set aside today for three reasons:
    1. **Units:** about 34 unread bets (decided after #65's 100th event, 12-09 09:59 UTC, with 3 days of path by now),
       at about 3.8 bets a day.
    2. **Exit price:** no recorded bid exists 3 days later. The marks' history is in git, but the run's checkout is
       shallow. So the exit must be Data API v2 `as_of` (about a midpoint) less a cost of at least the S1 spread
       (charter, executable prices). On #65's bought rows that is about +6.13¢ − 1.5 × spread − 0.5¢ of fees,
       about zero at the 3.73¢ mean spread.
    3. **Power:** at about +4.8% a dollar a bet (if bought rows' spreads are near 2¢) with an sd of about 18% a
       dollar, t ≈ 0.27 × √n, so the 2.82 bar needs about 110 bets. That is about 2027-01-12 at the pace after
       E5's 01-03 end.
    - Running it now would spend the unread events on a test with about 20% power. **Dated lead:** about 01-12, at
      ≥ 100 unread bets with 3-day paths. Ceiling: about 12 open bets of $5 (a $60 bank) need about +2.1% a dollar a
      bet for +20% a month.
  - **Kalshi player props, the "under" (E).** Set aside. The published evidence is anecdotal (NFL season-long props,
    no study at quoted midpoints). A player who never plays settles at the pre-game fair price, so there is no
    structural edge from players who sit out. Eight Kalshi sports tests found the midpoints fair. That fails the 12-20
    and 12-21 standard: a published size of at least 3¢ at the quoted midpoint.
  - The tick floor (#62's mechanism) on other Kalshi ladders and the YES premium (#44's) on Kalshi's financial and
    crypto ladders were set aside too: each is an earlier row's mechanism, with no revive condition holding.
- **2026-12-21 23:40 (director, `next screen`, S = 53, bar t ≥ 2.82; report `director-20261221-2324.md`):** **no
  screen, no candidate qualifies; S stays at 52.** No P changes, no new family, ranks unchanged (D 0.20 the only open
  family with a weeks number), pivot rule not triggered. No dated revive condition has arrived (G about 12-29, #61
  about 12-31, #62 no earlier than 01-06, the D 3-day drift about 01-12, `pm-updown` near the close about 01-13).
  - **New published evidence read (none supports a screen):** arXiv 2612.15568 (Polymarket, 491,202 resolved
    markets, 766M trades): every candidate taker strategy lost −14% to −53% after fees and spreads, a boosted model
    did not beat raw prices (AUC 0.9554 vs 0.9563), and miscalibration sits in thin contracts (median sports
    favourite volume $37). This agrees with the lab's eight fair Kalshi midpoints and five Polymarket ones. arXiv
    2610.00173 (Kalshi terminal-value gaps) is a protocol with no price estimates yet. arXiv 2607.14430 (Kalshi
    cross-game parlays priced above their legs) describes a margin the parlay buyer pays to the quoting maker; a
    taker cannot collect it, and RFQ quotes are not public, so it cannot be replayed at an executable price.
  - **Weighed and set aside:** #55's held-out months (X needs about twenty times the measured edge); S's revive (a
    month-out favourite turns about once a month, so even +5¢ cannot reach +20% a month); Q on Kalshi's overnight
    index ladders (Q's mechanism, no new idea, as #68's revive requires); a fan-bias rule on Kalshi entertainment
    charts (no published size, so it fails the 3¢-at-the-midpoint standard of 12-20 and 12-21).
- **2026-12-22 04:40 (director, `next screen`, S = 53, bar t ≥ 2.82; report `director-20261222-0425.md`):** **no
  screen, no candidate qualifies; S stays at 52.** No P changes, no new family, ranks unchanged (D 0.20 the only open
  family with a weeks number), pivot rule not triggered. No dated revive condition has arrived (G about 12-29, #61
  about 12-31, #62 no earlier than 01-06, the D 3-day drift about 01-12, `pm-updown` near the close about 01-13).
  - **Research (two web searches) found nothing new:** Bürgi, Deng and Whelan (Kalshi, about 300,000 contracts;
    favourite-longshot bias, −20% a contract on average before fees) is E's mechanism, which #21 and #44 found fair at
    recent midpoints and break-even at the ask. arXiv 2508.03474 ("buy NO" in multi-condition Polymarket markets,
    fees not modelled) and 2608.00666 (the NegRisk adapter makes only some sum-to-one paths executable before
    settlement) are F's locked-basket mechanism (#15, #45). 2612.15568 and 2607.14430 were weighed at 12-21 23:40.
- **2026-12-22 09:05 (director, `next screen`, S = 53, bar t ≥ 2.82; report `director-20261222-0859.md`):** **no
  screen, no candidate qualifies; S stays at 52.** No P changes, no new family, ranks unchanged (D 0.20 the only open
  family with a weeks number), pivot rule not triggered. No dated revive condition has arrived (G about 12-29, #61
  about 12-31, #62 no earlier than 01-06, the D 3-day drift about 01-12, `pm-updown` near the close about 01-13).
  - **Research (three web searches, in areas the last three runs did not search) found nothing to screen:**
    - Polymarket's 15-minute crypto Up/Down markets: a blog study of about 23,900 BTC markets (midpoints, no fills)
      found prices near 56.5¢ resolving Up 57%, a gap under 1¢; Messari puts the profits with 19 fast addresses. This
      is Q's lag (#58, #63) at a size under the closed kind's 3¢.
    - Kalshi's index and macro ladders: Kagan and Baiocchi (about 2.24 million resolved Kalshi markets) and Diercks and
      Katz find them calibrated. Goel reports the macro densities mis-sized, but CPI, payrolls and GDP settle a few
      times a month, and even weekly jobless claims give about 26 events in a 180-day stage. That needs a Sharpe of
      about 0.72 an event at the 2.82 bar ((2.82 + 0.84)² ÷ 26 ≈ 0.52 → √0.52 ≈ 0.72), so registration condition 3
      fails before any screen.
    - The UMA challenge window (2 hours after a proposal): no published discount. #33 found the winner at 99.8-99.9¢
      once the outcome was public, and resets run about 20 a day (11-28 probe), so the flip risk is about the size
      of the discount. Polymarket keeps no historical books, so no fill could be priced honestly. This is F's
      settlement lag, closed (small).
    - arXiv 2610.36639 (Polymarket deadline ladders, timing against occurrence): no price gap and no trading test.
- **2026-12-22 17:10 (director, `next screen`, S = 53, bar t ≥ 2.82; report `director-20261222-1648.md`):** **no
  screen, no candidate qualifies; S stays at 52.** No P changes, no new family, ranks unchanged (D 0.20 the only open
  family with a weeks number), pivot rule not triggered. No dated revive condition has arrived (G about 12-29, #61
  about 12-31, #62 no earlier than 01-06, the D 3-day drift about 01-12, `pm-updown` near the close about 01-13).
  - **Research (two web searches, in areas the earlier runs did not search) found nothing to screen:**
    - **Crypto "above $K" binaries against option-implied odds.** Portnaya (arXiv 2606.19517, June 2026): Polymarket
      YES above the Black-Scholes probability from Binance option mids by +6.3 points (three BTC contracts, 287
      hourly observations, mid-2023) and +11.1 points against Deribit; larger at low probabilities and longer
      horizons (about +0.08 points an hour to expiry); trade and hourly prices, not executable quotes; a hedged
      proxy made 16 trades (net alpha 0.067, t 2.10, p 0.053). This is #10's mechanism (Black-Scholes on Deribit DVOL
      against Polymarket's daily BTC/ETH ladders: 179 days, 214 bets, ROI −1.9%, and the market's Brier 0.0387 beat
      the model's 0.0390; revive "No"). The new paper adds evidence only on monthly contracts. On daily ladders #10
      already found the market at least as calibrated as the model, and #62 found the far side's premium on Kalshi's
      hourly ladders (+3.65¢ at the midpoint) eaten by the half quote (3.05¢). A weekly or monthly Kalshi version
      holds about 26 or 6 independent units in a 180-day stage, so registration condition 3 fails as for the macro
      ladders (12-22 09:05). Not a new argument for the daily horizon; set aside.
    - **Polymarket's Elon Musk post-count brackets.** No published calibration study or price gap, only media
      accounts of intraday swings and thin brackets. That fails the 12-20 and 12-21 standard (a published size of at
      least 3¢ at the quoted midpoint).
- **2026-12-22 22:20 (director, `next screen`, S = 53, bar t ≥ 2.82; report `director-20261222-2206.md`):** **no
  screen, no candidate qualifies; S stays at 52.** No P changes, no new family, ranks unchanged (D 0.20 the only open
  family with a weeks number), pivot rule not triggered. No dated revive condition has arrived (G about 12-29, #61
  about 12-31, #62 no earlier than 01-06, the D 3-day drift about 01-12, `pm-updown` near the close about 01-13).
  - **Polymarket's "beat quarterly earnings" markets, NO side, re-weighed with a power check (closes the lead for the
    January-February 2027 season).** The 12-04 note read Rabetti, Shao and Zhang (469 contracts, 09-2025..02-2026) as
    "YES is not cheap; if anything dear". It did not weigh buying NO. Two web searches today give the sizes from
    summaries only: the markets priced about 81% beats; realized rates were 75.9% (Rabetti et al., per 247wallst) and
    74% (Gómez-Cram et al.); markets called 68% of reports right a week out and 77% the day before. So NO may sit about
    5-7¢ cheap at traded prices before costs.
    - Against that, the census (`knowledge/reviews/2026-12-04-census-price-markets.md`) found a median quote 8¢ wide on
      the quoted near-money earnings books (6 of 18). A taker pays about 4¢ of half quote plus a fee of
      0.01 × p(1 − p), which leaves about 1-3¢ a contract.
    - **The power arithmetic fails registration condition 3 before any screen.** Take a NO at about 20¢ that wins w of
      the time: one bet's result per dollar has an sd of √(w(1 − w)) ÷ 0.20 ≈ 2.1-2.2, and units needed =
      ((2.82 + 0.84) × sd ÷ mean)².
      - At +10% a dollar after costs (about 2¢): about 5,700 bets.
      - At +25% (5¢, more than the published gap leaves after the quote): about 1,000.
      - At +40%: about 420.
    - Polymarket listed about 42 of these markets a week in November (census). A season holds a few hundred, and the
      rest of the year few, so a 180-day stage holds well under 1,000.
    - **No honest history screen either.** Polymarket keeps no historical books. The charter allows a midpoint only
      with a cost at least as large as the measured spread (8¢). A fill at the next taker NO buy would copy the timing
      of the informed large traders whom the CEPR paper (DP22236) credits with these markets' edge.
    - Set aside. Revive only with a published or recorded NO underpricing of ≥ 10¢ a contract at the ask, which brings
      the bets needed to the few hundred a season holds.
- **2026-12-23 06:55 (director, `next screen`, S = 53, bar t ≥ 2.82; report `director-20261223-0639.md`):** **no
  screen, no candidate qualifies; S stays at 52.** No P changes, no new family, ranks unchanged (D 0.20 the only open
  family with a weeks number), pivot rule not triggered. Sub-family rule: the last two dev rows are #72 (E) and #73
  (V), so it ruled nothing out. No dated revive condition has arrived (G about 12-29, #61 about 12-31, #62 no earlier
  than 01-06, the D 3-day drift about 01-12, `pm-updown` near the close about 01-13).
  - **Research (two web searches, in areas the earlier runs did not search) found nothing to screen:**
    - **Kalshi prices in a market's first hours after listing.** No study isolates the opening hours. Bürgi, Deng and
      Whelan (accuracy rises toward the close; favourite-longshot bias) is E's mechanism, which #21 and #44 found fair
      at recent midpoints and break-even at the ask; Bartlett and O'Hara (effective spreads only modestly wider for
      informed flow) is K's maker side. No published size at the quoted midpoint, so it fails the 12-20 and 12-21
      standard (at least 3¢).
    - **Polymarket's short crypto Up/Down markets against their Chainlink resolution.** Since August 2026 they settle on
      60-second Chainlink averages; the reported oracle-manipulation gain (Dai et al.) faded after that change, and the
      calibration studies found (a Princeton thesis on 188,509 markets, blog summaries) put crypto near calibrated.
      What is left is Q's minute lag (#58, #63) at a size under the closed kind's 3¢.
- **2026-12-23 14:45 (director, `next screen`, S = 53, bar t ≥ 2.82; report `director-20261223-1429.md`):** **no
  screen, no candidate qualifies; S stays at 52.** No P changes, no new family, ranks unchanged (D 0.20 the only open
  family with a weeks number), pivot rule not triggered. Sub-family rule: the last two dev rows are still #72 (E) and
  #73 (V). Nothing changed since the 06:55 run: no strategies row, no screen verdict, no revive date (G about 12-29,
  #61 about 12-31, #62 no earlier than 01-06, the D 3-day drift about 01-12, `pm-updown` near the close about 01-13).
  - **Weighed without web searches** (the eight runs before this one searched the published record and found nothing
    with ≥ 3¢ at the quoted midpoint):
    - **#30's mirror, YES on Polymarket "nothing happens" questions, now that geopolitics has no taker fee.** #30's void
      sample put YES about 3¢ cheap at the midpoint (NO −4.6% a dollar at the bare midpoint, t −1.01). That is under
      the 3¢ standard, and with t about 1 it does not clear the noise. Polymarket also keeps no historical books, so
      no fill can be priced honestly, and #30's own revive (about 10 qualifying positions a day; it found 2.4) does not
      hold. Set aside.
    - **#51's mention-market line on events after 12-06.** About 17 days of events (#51's pace: about 47 events) is
      too few for a screen. Its premium was below zero in October and November (−2.50¢ and −4.28¢), against the ≥ 6¢
      its revive needs. Not run.
- **2026-12-25 02:30 (director, observer requests of 12-25; report `director-20261225-0205.md`):** **no P changes, no
  new family, ranks unchanged** (D 0.20 the only open family with a weeks number), pivot rule not triggered.
  - **Citation in the 12-20 06:10 log checked.** arXiv's abstract page for 2612.15568 (read 12-25) shows the same
    title and authors (Kampakis, Sun, Firoozye, "How Efficient Are Prediction Markets? Evidence from 766 Million
    Polymarket Trades") and one version, "v1: 7 Sep 2026". So the log quotes the page correctly. The page's date and
    the ID's month (2612 = December 2026) still disagree, so the date is arXiv's, not checked further. It changes no
    P: the paper was weighed as evidence against a screen, and nothing rested on its date.
  - **End test, Search: P at addition.** For the lead's repair of `end_test()` (it reads current P), the P each recent
    family had when it was added is now `p_added` in `knowledge/plain.json`, from this log: P 2% (11-28), Q 2%
    (11-28; it rose to 4% by 12-07), R 0.5% (12-02), S 0.1% (12-05, about 1.5% before its screen), T 5% (12-05),
    U 0.2%, V 0.2% (12-06), W 0.1%, X 0.1%, Y 0.2%, Z 0.1% (12-07). Y's screen prior was about 3% (12-07 log), and
    it is `p_prior` there. Which P counts is the lead's call. By the P logged at addition, T (12-05) is the newest at
    ≥ 2%. By the prior before the screen, Y (12-07) is.
- **2026-12-27 07:00 (director, weekly map review, the seventh; report `director-20261227-0641.md`).** Evidence since
  the 12-20 06:10 review: screens #70 (V), #71 (E), #72 (E) and #73 (V), each logged in its own run; no experiment
  closed; the live metrics of E4 and E5 (`lab/status.json`, ticks 12-27 06:40 and 06:41); three web searches.
  - **D 0.4% → 0.2%, weeks 2 → 23.**
    - **E5** at day 22 of 30: +$16.27 (+4.07% on $400; stress +$14.21), +$21.54 a month against the $80 bar, 23 bets,
      17 resolved, t 0.83. Its 6 open $5 bets (fills 35-76¢; 57.0 shares) pay about +$27 if every one wins, which
      brings it to about $43. New bets must end by about 12-31 (the 3-day end buffer), so the bar needs about four
      more bets, all bought near 35¢ and all won. In practice E5 cannot pass.
    - **The model is no better than the price:** on E5's 102 resolved forecast events its Brier is 0.0117 worse than
      the midpoint (t 0.95). On its 17 resolved bets it made +16.5% a dollar (t 0.83), which is within luck.
    - **E4** at day 23 of 180: +0.39% (+0.50% a month on $1,000), 65 bets, 6 resolved, t 0.73. +20% a month would need
      about +40% a dollar. It is now the only D test that can still pass, so weeks are its verdict (2027-06-01).
    - **A lesson for any D design after E5's verdict:** E5's money gate was set by a $400 bank sized for its planned
      3.7 bets a day; it bet about 1 a day, and the most open the map's records show is $70.25 (12-20). On a bank of about $75
      its +$16.27 in 22 days would be about +30% a month, so the luck gate, not the money gate, binds. At E5's recorded stress
      mean (+14.4% a dollar, sd about 0.84) a stage needs ((2.0 + 0.84) × 0.84 ÷ 0.144)² ≈ 274 resolved bets, about
      1.6 a day for 170 days, against E5's 0.8 resolved a day. So a twin (bank sized to the capital at work, a second
      frontier model such as Opus 5.6 for the end test's Models condition) fails registration condition 3 unless its
      supply roughly doubles. **Dated lead, 01-04:** with E5's final record, check whether a wider eligible set (books
      up to 8-10¢, ends up to 30 days) gives about 1.6 resolved bets a day at that effect; the 3-day drift lead (about
      01-12) stays as written.
  - **No other family moved.** No experiment closed, no lead directive arrived, and the four screens since 12-20 were
    already priced in their own runs (V closed `no_signal`; E stays closed at 0.2%).
  - **Revive conditions: none holds today.** Dates unchanged: G's lasting crosses about 12-29, #61's 30 new nights about
    12-31, #62 no earlier than 01-06, the D 3-day drift about 01-12, `pm-updown` near the close about 01-13.
  - **Research weighed, no family added** (three web searches, in areas the 12-21..12-23 runs did not search):
    - **Kalshi FOMC markets against fed funds futures.** Kalshi's own notes show futures about 7-20 points hotter on
      hikes (July and September 2026), and a Dune study saw a 20¢ gap close to within 1¢ by decision day; the Fed staff
      paper (FEDS 2026-010) finds Kalshi the better forecaster. The gap is partly contract design (SOFR basis), it
      favours Kalshi's price, and about 8 meetings a year give about 4 units in a 180-day stage, so registration
      condition 3 fails before any screen.
    - **Esports odds.** Published work finds both a favourite-longshot and a reverse bias, varying by title and
      tournament, with no size at a quoted midpoint. It fails the 12-20 standard (at least 3¢ at the quoted midpoint).
    - **New-listing price bias on Polymarket or Kalshi.** No study isolates it; the papers found (Le 2026; Bürgi, Deng
      and Whelan; Moshrefi 2026; Gebele 2026; Bartlett and O'Hara) are E's, F's and K's mechanisms, already closed.
  - **Rank:** D 0.2% ÷ 23 ≈ 0.009, the only open family with a weeks number; no D candidate meets the three registration
    conditions (above). **Pivot rule:** not triggered (no family has two dead experiments in a row).
  - **Registration:** none. **End test, Search:** this review added no family with P ≥ 2%. By the P logged at addition
    (T, 12-05), it is the fourth quiet weekly review in a row (12-05 23:29, 12-13, 12-20, 12-27); by the prior before
    the screen (Y, 12-07), the third. Which counts is still the lead's call (`director-20261225-0205.md`).
- **2026-12-29 05:40 (director, `next screen`, S = 53, bar t ≥ 2.82; report `director-20261229-0511.md`):** **E
  unchanged (0.2%, closed (`costs`)); a new E sub-family, touch pricing on Polymarket's weekly stock "hit" ladders,
  opened and closed in this run.**
  - **Evidence:** screen 53 (#74; `screens/2026-12-29-pm-stock-touch/`). Verdict: FAIL: luck t -6.88 < 2.82; stress
    stress_pct_month -268.44 <= 0; money pct_month -244.71 < 20; one_bet pct_month_without_best -264.71 < 10. Class
    `no_signal` (−$921.96 before fees). 166 positions in 64 stock-week events, −$971.94 on $1,439.94 staked, −$1,468.27
    a month on $600. The mechanism's number: the model's side finished 9.26¢ below its decision midpoint (t −3.65 by
    event); the midpoint sat nearer the close model than the touch model (8.57¢ against 9.03¢), and touches were rarer
    than both.
  - **Why this candidate:** G's dated revive (about 12-29) cannot hold: the game record `lab/gamedata/` stopped on
    2026-12-10 06:56 UTC (`status.json` `last_ts` 1796885768), so it holds about 3 unread days, not the 22 the revive
    needs. Touch pricing was a mechanism with no row (survey 12-09 16:45, dropped then only for want of books). The
    `pm-stock-hit` record had been held since lead directive 2 (12-04, item 4) for Q's stale-quote rule. Both Q
    measurements said NO-GO and Q closed, so that rule will never be measured. I read the hold as covering Q's
    mechanism only, since directive 3 lifted the pause on unrelated screens. Decisions here fell only in regular
    hours, so this is not Q's mechanism. The last two rows were #72 (E, Kalshi totals) and #73 (V).
  - **Why P does not move:** E was already closed at 0.2%, and this adds one more Polymarket book whose midpoint the
    model could not beat. YES sat about 3¢ above its outcome rate where the model agreed (rows not independent), which
    is E's long-shot finding and under a taker's half quote plus fee.
  - **Ranks unchanged:** D 0.2% ÷ 23 ≈ 0.009 is the only open family with a weeks number. **Pivot rule:** not triggered.
    **Registration:** none; the screen failed.
  - **Revive dates now:** #61's 30 new nights (about 12-31); #62's 30 dates with a position from 12-08 (no earlier
    than 01-06); the D 3-day drift (about 01-12); `pm-updown` near the close (about 01-13); #74's NO line on weeks from
    12-28 (≥ 30 events in ≥ 3 weeks: about 01-15). G has no revive date while the game record is stopped; restarting
    it needs a Mac session.
- **2026-12-29 09:50 (director, `next screen`, S = 54, bar t ≥ 2.83; report `director-20261229-0945.md`):** **no
  screen, no candidate qualifies; S stays at 53.** No P changes, no new family, ranks unchanged (D 0.2% ÷ 23 ≈ 0.009,
  the only open family with a weeks number), pivot rule not triggered. Sub-family rule: the last two dev rows are #73
  (V) and #74 (E, Polymarket touch), so it ruled nothing out. No dated revive condition has arrived (#61 about 12-31,
  #62 no earlier than 01-06, the D 3-day drift about 01-12, `pm-updown` near the close about 01-13, #74's NO line about
  01-15; G has no date while the game record is stopped). Weighed, no price read:
  - **The ex-dividend drop in Polymarket's daily "Up or Down" markets** (new; no row). If a market compares raw closes,
    the ex-dividend day starts the stock about one dividend down: P(up) falls by about φ(0) × dividend ÷ daily σ, about
    12¢ for a 0.3% dividend at a 1% σ. Who would pay: Up buyers who ignore the date. Set aside before reading the rules
    text or any price, on power: the `pm-updown` record's 31 tickers (`markets.json`) are mostly zero- or low-dividend
    stocks (a quarterly AAPL or MSFT dividend near 0.1-0.2% at a 1.5-2% σ moves P(up) about 2-5¢, under a taker's half
    quote plus fee), index levels and commodities; the material events are a few ETF dates a year (SPY, EWY), so a
    180-day stage holds far fewer than 30 dated units.
  - **The favourite-longshot bias in tennis match markets** (E's mechanism in a sport no lab row has read). One web
    search: the exchange studies found (an Aalto thesis on 7,555 Betfair men's matches, 2010-2013; an Applied Economics
    Letters test; Forrest and McHale's chapter) report bookmaker bias but cannot reject efficiency on exchanges, with
    no size at a quoted midpoint. That fails the 12-20 standard (≥ 3¢ at the quoted midpoint), as eight fair Kalshi
    sports midpoints predict.
  - **J's revive on the Mac options record** (bids ≥ 9 points above realized for weeks). Not checked: a short 1-day
    straddle is one dated unit a day, and the luck bar needs a daily Sharpe of about (2.83 + 0.84) ÷ √180 ≈ 0.27 (about
    4.4 a year) inside the longest stage, the same arithmetic that set aside the UVXY perp (log 12-10).
- 2026-12-29 14:20 (director, `next screen`, S = 54, bar t ≥ 2.83; report `director-20261229-1408.md`): **no
  screen, no candidate qualifies; S stays at 53.** No P changes, no new family. Ranks unchanged: D 0.2% ÷ 23 ≈ 0.009
  is the only open family with a weeks number. The pivot rule was not triggered. Nothing changed since 09:50: no lead
  directive, no closed experiment, and no dated revive condition has arrived (#61 about 12-31, #62 no earlier than
  01-06, the D 3-day drift about 01-12, `pm-updown` near the close about 01-13, #74's NO line about 01-15; G has no
  date while the game record is stopped). No plain-json revive is marked `cheap`. Weighed, no price read:
  - **Cross-page implications** (the 12-01 review's idea 4: contract A on one page implies B on another, P(A) ≤ P(B),
    and the lagging leg is bought at its ask). No row has tested this exact form, but its mechanism is F's crossed
    linked contracts, which lasted under 10 minutes on Polymarket (#15) and almost never showed at Kalshi's hourly
    quotes (#45). F's revive needs a process acting within seconds. The one mechanical cross-page pair the lab
    records, a weekly "hit" level against a close above the same level, has no close ladder in `pm-stock-hit`
    (`markets.json` holds only HIGH and LOW touch levels).
  - **Post-earnings drift on Binance stock perps.** N's arithmetic closes it. The published large-cap drift, about
    1% over 10 days, × 3 turns a month × 3× leverage is about 9% a month before costs, under the +20% bar.
- 2026-12-29 21:50 (director, `next screen`, S = 54, bar t ≥ 2.83; report `director-20261229-2139.md`): **no
  screen, no candidate qualifies; S stays at 53.** No P changes, no new family, ranks unchanged (D 0.2% ÷ 23 ≈ 0.009,
  the only open family with a weeks number), pivot rule not triggered. Nothing changed since 14:20: no lead directive,
  no closed experiment, no new row.
  - **Date corrected: #61's revive is not due about 12-31.** Its row (`strategies.md` #61) needs ≥ 30 nights *with a
    position* that no screen has read, from 12-01; at November's 6 such nights a month that is about 5 months (about
    2027-05), and it also needs about 24 times the night flow. The "about 12-31" carried in the logs since 12-21
    counted calendar nights. The other dates stand: #62 no earlier than 01-06, the D 3-day drift about 01-12,
    `pm-updown` near the close about 01-13, #74's NO line about 01-15; G has no date while the game record is stopped.
  - **Weighed, no price read: #62's tick floor on Kalshi's daily index ladders (`KXINX`, `KXNASDAQ100`) in the last
    half hour before the 16:00 ET close**, where the cash index has none of the 24-hour one-hour jumps that decided
    #62's luck gate. Set aside: the mechanism is #62's, on the same venue (one sub-family by the role's definition),
    and #62's revive names Kalshi crypto dates from 12-08 only, which are not yet 30. A new venue (the `pm-updown`
    near-close lead, 12-16) is the precedent's limit, not a new series on Kalshi.
- 2026-12-30 02:35 (director, `next screen`, S = 54, bar t ≥ 2.83; report `director-20261230-0226.md`): **no
  screen, no candidate qualifies; S stays at 53.** No P changes, no new family, ranks unchanged (D 0.2% ÷ 23 ≈ 0.009),
  pivot rule not triggered; nothing changed since 21:50. Weighed, no price read: shorting new Binance perps (#8, B:
  power, about 1,000 events needed); longshot strikes on Kalshi's financial ladders against a volatility reference
  (#44 left financials out, but the mechanism is E's YES premium, no E revive holds, Le fitted finance near slope 1,
  one dated unit a day); Kalshi's monthly index touch markets (#74's mechanism on another venue, a handful of
  independent months). Revive dates unchanged (#62 no earlier than 01-06 first).
- 2026-12-30 06:50 (director, `next screen`, S = 54, bar t ≥ 2.83; report `director-20261230-0636.md`): **no
  screen, no candidate qualifies; S stays at 53.** No P changes, no new family, ranks unchanged (D 0.2% ÷ 23 ≈ 0.009),
  pivot rule not triggered. Weighed, no price read:
  - **Cross-game parlay overpricing on Kalshi** (new mechanism; #44 left parlays out). Moshrefi, arXiv 2607.14430:
    parlays sit above the product of their legs' prices. Set aside because no fill can be priced: combos are bespoke
    RFQ markets, the public record holds no RFQ quotes or standing NO ask, and the markup is the maker's margin on
    YES, so a taker's NO pays the same maker.
  - **#51's mention line on events after 12-06.** About 66 events; at #51's sd (about 54% of an event's stake) the bar
    needs about +20% a dollar after costs, about a 13¢ midpoint premium, against +9.81¢ in July and below zero in
    October-November. Not run.
  - **#55 on the held-out year.** X needs about +0.3% a position after costs, twenty times #55's. Not run.
  - Revive dates unchanged: #62 no earlier than 01-06 (22 of 30 dates so far).
- 2026-12-30 15:25 (director, `next screen`, S = 54, bar t ≥ 2.83; report `director-20261230-1513.md`): **no
  screen, no candidate qualifies; S stays at 53.** No P changes, no new family, ranks unchanged (D 0.2% ÷ 23 ≈ 0.009),
  pivot rule not triggered. Two web searches found nothing the map lacks:
  - Portnaya (arXiv 2606.19517, Polymarket BTC thresholds above option-implied odds): #10's mechanism, weighed 11-28,
    12-09 and 12-22.
  - Gebele (arXiv 2605.31431, settlement wedge): 3-7% a year, far under the bar (12-06).
  - Kim and Hansen 2026 (Binance futures quarter-hour boundaries; volume imbalance there leads 4-12 h returns): a
    single-feature taker rule on liquid crypto perps, an excluded design (11-22); the boundary move itself is about a
    tenth of the 5 bp taker fee.
  - Revive dates unchanged: #62 no earlier than 01-06 first.
