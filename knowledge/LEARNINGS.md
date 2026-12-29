# Trading Bot: what we learned (Aug–Nov 2026)

Read this before designing any new money-making experiment. Items 1-9 come from runs whose files were moved to the macOS Trash on 2026-10-20 (folder names are listed under each item). Item 10's files are in `archive/v1/` of this repo (tag `v1-final`). Item 11 is in the local `research/` folder on Daniel's Mac. `strategies.md` lists every strategy tried, one line each; `map.md` is the lab's current map of where to look next.

## Results, in order

1. **Trader v2: GPT-5.6 Pro (via Surplus) vs Prime (Sol max), Aug 3-17, on Galantra; daily discretionary paper portfolios.** Folders: `trader/`, `.tmp/`, `runs/`, `.codex-*`.
   - Only 5 paired cycles were ever committed. 10 of 20 paid Pro calls were unusable (resellers: timeouts, EOF, 502), and Pro cost 22.82 USDC.
   - It died on 2026-08-17 when the Surplus balance ran out.
   - Pro was about 90% invested, Prime about 45%: exposure, not skill, drove the difference.
   - Daniel's own ZEC-heavy portfolio beat both, at +118% vs Pro +25% and Prime +18% (books frozen, marked 10-11).
   - **Lesson:** a heavy structured harness was built before the hypothesis was tested, and the transport ate the project.
2. **Manual 20 bets at 10x, Oct 13** (`bets/bets.py`): 18 of 20 closed, 5 won, −$398.
   - **Lesson:** at 10x the stop sits inside one day's normal move on altcoins, so noise triggers it. 20 simultaneous crypto bets are about 1-3 independent bets.
3. **Hourly paper autopilot, Oct 13-20** (`bets/autopilot.py`): 120 rule variants (5 signal families × params × exits), a Bayesian posterior per variant on daily units, retire/promote rules, daily exploration, phone reports via ntfy.
   - Live result: +$115 on 72 closed bets (36 won). That is noise.
   - Bugs found by the 10-19 audit (99 agents): a stop clamp that silently tightened stops on micro-caps, twin variants with identical outcomes, learning stuck for 5 days, old-rule bets mixed into the learning, a missed-expiry minute, an xsmom universe drifting between cycles, silent failures.
4. **3-year walk-forward** (49 coins, 4h bars, strategies chosen only from prior data): with learning −33%, without −50%, 13 of 28 months up.
   - 10 shifted rounds: learning positive in 1/10, static in 0/10.
   - A coin-flip-direction placebo averaged −64%, so the real signals beat it in 10/10.
5. **Round 1** (`research/PROTOCOL-2026-10-20.md`): 4 pre-declared ideas, 6 settings, 0 passed. The best was weekly top-20 leaders/laggards: +2.6% over 28 months (t 0.67).
   - The fill rule was not the cause: target-first, it is still −29%.
6. **Round 2** (684 price-based configurations): the luck bar from 3 placebo searches was t 2.49. The best real configuration reached 2.44 (trend252), so 0 passed. 59% of configurations were positive: a broad weak signal.
7. **Round 3** (equal-weight ensemble of all 684, nothing selected): −0.8% over 28 months at taker costs, +1.8% at optimistic maker costs. Placebos −6% to −10%.
8. **Crypto events** (408 Binance announcements since 2023, short the perp after the event):
   - New perps: +1.6% to +3.2% per event, t ≤ 1.33. Confirming that would take about 1,000 events, roughly 7 years.
   - Delisting short, 7 days: +11% and 71% wins on development (48 events), then −8.3% on the 6-month hold-out (15 events). The pattern flipped in 2026, with squeezes after delisting notices.
9. **Polymarket, separate experiment, Oct 20-21** (`polymarket/`; stopped and merged into `agent/` on 2026-10-21, because it overlapped the agent's own Polymarket idea and competed for the same budget):
   - Arm B (Black-Scholes on Deribit DVOL vs BTC/ETH daily "above $K" ladders) failed its retro test: 179 days, 214 bets, ROI −1.9% (CI −40% … +50%), below one of 3 placebos. The market's Brier (0.0387) beat the model's (0.0390).
   - Arm A (blind LLM forecaster): 15 forecasts and 1 paper bet, none resolved, so no verdict. It switched from haiku to Opus 5.5 max on Daniel's instruction.
   - Haiku cost about 430k tokens for 15 forecasts.
   - **Lessons:**
     - **"Blind" forecasts leak.** Web search finds the market's own odds (polymarket.com, kalshi.com, bookmaker pages), and the model copies them. Block those domains in searches and flag forecasts whose sources cite odds.
     - **Multi-outcome events invert answers.** The rules text describes the whole event, so name the specific outcome being asked about, or the model may answer the opposite one. Haiku did, on a Hormuz market.

10. **Autonomous agent, Oct 20 – Nov 5** (`agent/`, repo `dan-po-marketing/trading-bot-agent`). An Opus 5.5 max operator and observer ran in GitHub Actions. **VERDICT NO.**
   - **Money:** paper equity was $1,000.44 (+0.04%) after 15.7 days, against a pass mark of +3.5% per 21-day idea. It all came from one bet (Israel, +$55.65); without it the book was at −5.5%.
   - **Ideas:** two Polymarket ideas, both stopped by their own pre-registered falsifiers.
     - E1, judgment on near-dated events: 18 blind forecasts across 7 events, Brier 0.2325 vs the market's 0.2290, with overconfident tails.
     - E2, a fixed consensus formula on macro releases (judgment banned): 29 forecasts across 10 events, 0.1715 vs 0.1456.
   - **Skill, pooled:** 47 blind forecasts across 17 independent events. The market was better on 12 of 17: Brier 0.1775 vs 0.1949, slope −0.22 ± 0.58.
     - That rules out a large edge, not a moderate one: sign-flip p ≈ 0.26, and the event-clustered slope range is about −1.4 to +0.9.
   - **Timing:** every forecast came late in the market's life (median 91% of it elapsed, 6 days to go). A preprint (TimeSeek, arXiv 2604.04220, 150 Kalshi markets) found LLMs beat the price early in a market's life and lose near the close. So this run tested the weakest segment. Judgment on macro questions early in a market's life was never tested.
   - **Budget was not the limit:** about 5% of the weekly limit per week (20-30% allowed), about $48 notional in all.
   - **Lessons (observer, 2026-10-31):**
     - Thin books repriced within about 15 h of new public numbers.
     - A single consensus input (one flash estimate, one nowcast, one poll) was the weakest link.
     - Marks drifting toward your forecast are not skill.
     - Written edge-stops and cluster caps worked.
     - Pooling dead ideas makes later ideas inherit their deficit.
     - The paper ledger fills any size at top of book, so arbitrage can't be tested on it without depth.
     - A "nothing happens by date X" position keeps resolution risk after X: #2's window closed clean, a strike two days later still brought two UMA disputes, and the price went .981 → .885 → .999 with the vote pending for weeks.
     - Don't probe ledger guards with live commands: if the guard fails, the probe writes into an append-only record.

11. **Free checks, 2026-11-18** (`research/`, protocol `research/PROTOCOL-2026-11-18.md`).
   - **Check A, buying the favourite in political markets three days before the end: NO.** The idea came from Le (2026), who found political prices too close to 50% (slope 1.31).
     - On Polymarket political markets with at least $10k volume, the favourite (priced 60-95¢) won less often than its price said, not more.
     - Development (2025-01 to 2026-07): 3,884 bets across 1,553 events. Favourites won 80.1% at an average price of 81.3%, which is −2.9% per dollar after a 1¢ cost (t −3.3).
     - The 1-day and 7-day entries look the same. The miss is largest at 90-95¢: wins 90.2% vs price 92.7%.
     - Hold-out (2026-08 to 11-10, after the paper): −3.5% (t −1.7). A $1,000 bank betting $25 each ends at $411 after 112 days.
   - **Check A, the other categories: NO in all 12 cells** (sports, crypto, other and all, × 1/3/7 days; `research/results/favourites-dev.md`).
     - Favourites lost money in 11 of 12 cells at a 1¢ cost, for example sports 1 day −5.4% (t −14.7) and all categories 3 days −3.5% (t −8.8). The exception, crypto 7 days, is +1.3% (t 0.6) on 658 bets.
     - The coin-flip placebo stayed below |t| 2 in all 12 cells.
     - No cell passed, so the hold-out for sports, crypto and other (endDate 2026-08-01 to 11-10) was never looked at.
   - **Caveat, found after the verdict: the sample filter looks ahead.** A market entered the sample on final lifetime volume ≥ $10k, and that volume includes the trading after an upset. The protocol named this bias in advance and called it conservative, which is true only for a YES.
     - The miss grows with final volume (`research/results/favourites-volume-check.md`, development only). All categories at 3 days: +0.5 points at $10-30k, −2.1 at $30-100k, −2.7 at $100k-1M, −5.6 at $1M+. That gradient is what the filter bias predicts.
     - So the NO for favourites is softer than its t says. A favourite edge big enough to pass the bar (about +2 points in politics) would show up as the observed −1.2 if upsets were about 24% likelier to pass the filter.
     - "Longshots are underpriced" is not established either: their apparent profit sits in the $1M+ markets, where the bias is strongest.
     - A clean retest needs volume measured before entry (for example from trade history) and a hold-out on fresh markets, because the political hold-out has been seen.
   - **Check B, arbitrage scan: NO** (`research/results/arbscan.md`, written 2026-11-24 22:38 UTC). 563 of about 1,008 10-minute scans ran in 7 days; the rest were lost to Mac sleep or errors.
     - 113 scans found legs cheaper than the payout: 98 YES baskets and 15 date ladders. A YES basket is not locked: it pays only if some listed outcome must win.
     - No NO basket or date ladder held two scans in a row (10+ minutes) with at least $1 per $100. The median one lasted 0 minutes.
     - A $1,000 bank made +0.0% a month in days 4-7, against the +5% bar.

**Bottom line:**
- Price-pattern and announcement rules on liquid crypto carry real but tiny signal, smaller than costs, and unstable across time.
- An LLM reading public evidence did not beat Polymarket prices either (item 10).
- Buying Polymarket favourites lost money in every category as measured, but the sample filter leaned against favourites, so that NO is soft (item 11).
- Nothing reached even break-even with confidence.

## Lab results (from 2026-11-18)

The observer adds one item per closed lab experiment, with its numbers. The first lab experiment is E1, funding carry on OKX, started 2026-11-19.

- **E1, family H, killed 2026-11-26 (strategy 31): funding carry on OKX, falsifier fired at forward day 7.**
  - 7 forward days (11-19..11-25): net −0.29% (stress −0.55%); funding $0.31 against fees $3.28, so the carry did not pay for its own entries; price P&L +$0.06 (the hedge held), 0 liquidations.
  - Selection beat the hold-everything control (−0.44%) only by noise: t 1.08 against a bar of 2.0. The control itself collected net negative funding (−$2.31 over 7 days) on its 25 coins.
  - General lesson: at late-2026 funding levels, one entry (0.15% fees + 0.10% slippage of a pair's notional, per side; $1.67 on day 1 alone) takes weeks of top-5 funding to earn back; the money bar needs about 90% a year on notional. Funding-carry ideas need the level, not a better selection rule.

- **Dev screen, family M, 2026-11-22 (strategy 22): shorts after bad company news, chosen by Claude from headlines. NO.**
  - 454 news bursts (GDELT headlines, price-blind rule) on 161 names with Binance or Walt perpetuals, July to mid-November, all after the model's cutoff.
  - Claude shorted 21: +0.3% net a short (t 0.2), 12 of 21 won before hedging; its forecasts ranked outcomes at Spearman 0.05.
  - After stories Claude called bad, these stocks did not fall further against QQQ (exploratory: −0.8% for a short, t −2.3), much like random times for the same names.
  - Daniel's 10x on Walt: 7 of 10 shorts liquidated, because a 4% rise inside five days is normal for these names.
- **Dev screen, family M, 2026-11-22 (strategy 23): blind predictions on single headlines, Daniel's design. NO.**
  - Claude predicted the 24-hour move for 1,161 negative headlines before any price was fetched (commit 764fc74 before the price step).
  - Its 26 predicted drops fell ≥ 2% in 11.5% of cases, the same as random times (12%). Shorting them lost 2.2% net a trade (t −2.3), and at 10x $21 per $100.
  - One price word slipped through the headline filter ("AMD falls on short-seller report"; the pattern lacked "falls"). It was 1 of 26 shorts, and that short won.
- **Dev screen, family M, 2026-11-22 (strategy 24): the same blind predictions by Gemini 4 Neon. NO, and no clear difference from Claude.**
  - Daniel asked to swap the model through Cursor. Neon (medium effort, no tools) judged 367 of v3's headlines in 10 batches after a leak probe showed it knows nothing after March 2026.
  - Its 22 predicted drops fell ≥ 2% in 22.7% of cases against 12% (z 1.55, short of 2). Shorting them lost 1.45% net a trade (t −2.1).
  - On the 140 headlines that did move ≥ 2%, Neon called 10 right and Claude 7 (McNemar p 0.51); the two picked the same direction on 82% of headlines.
  - Lesson: two frontier models read headlines alike, and neither beats the market's 24-hour reaction. A model comparison is cheap through Cursor (11 calls, about 15 minutes, no Claude tokens), so later LLM-judgment screens can include a second model at little cost.

- **Dev screen, family L, 2026-11-23 (strategy 25): following Polymarket's most consistent wallets. NO.**
  - Wallets chosen only from Jul-Sep fills (4,000-wallet pool, 1,317 eligible, top 50 by event-level t), committed before any October trade was fetched.
  - Copying their taker buys 1 hour later at the taker's price lost 14.5% a dollar (t −4.3, 1,315 buys on 768 events); random eligible wallets lost 7.2%. The "skilled" wallets were worse to copy than random ones.
  - Why, as far as the data show: their profit came from the price they got (fast or maker fills) or from harvesting near-certain outcomes at 0.1% an event; an hour later, a taker pays for what they already took.
  - Data note: Data API v2 serves every fill with its wallet, and `prices-history` with `as_of` gives point-in-time prices at 5-minute grain for about 60 days back. Other takers paid a median 0.8¢ above that price within ±10 minutes, so it behaves like a midpoint.

- **Dev screen, family K, 2026-11-23 (strategy 26): resting NO bids on Polymarket weather long shots. NO.**
  - Director, screen S = 11 (bar t ≥ 2.19), the revive of #19 as a maker (`screens/2026-11-23-weather-maker/`).
  - **The rule:** an ask half a cent above the midpoint on 3-15¢ buckets, re-placed hourly through the day before the
    target date. A fill counts only when a maker fill in the public tape shows a taker trading through the price.
  - **Result:** 7,140 fills over 81 days made −0.17% a dollar (t −0.47). Taking the same NO lost −1.1%.
  - **Lesson:** the premium was real, but buckets that never filled held all of it (+2.8% a dollar at the midpoint,
    t 8.7), and filled ones none (+0.04%).
    - A resting order is filled when buyers push a long shot up, and those long shots come in more often.
    - With #20 on Kalshi, two maker screens died the same way, in the sharpest market tried and in the most retail
      one.

- **Dev screen, family F, 2026-11-24 (strategy 27): selling YES on temperature buckets the airport has already ruled
  out. NO: real, but too small for a slow lab.**
  - Director, screen S = 12 (bar t ≥ 2.23), a new mechanism: settlement lag (`screens/2026-11-24-dead-buckets/`).
  - **The rule:** once a routine METAR on the local date shows a value above a bucket (by the market's own rounding
    rule), that bucket's NO is certain. A resting YES ask at the midpoint rounded down, re-placed every 6 h, fills only
    on trade-through.
  - **Result:** 104 fills over 21 days, all winners, and no false ruling-out among 5,746 buckets. That is +0.12% a
    dollar (t 12.5), but only +1.5% a month on $1,000 (+0.44% at stress), against the +5% bar.
  - **Lesson: settled outcomes are harvested within minutes.**
    - Takers bought $1.2M of NO in the first 15 minutes after each report, at 98.9¢: +1.8% a dollar in the first
      2 minutes, +0.8% in minutes 2-5.
    - Another $1.08M was bought in the hour before the report, at 93.4¢.
    - After an hour, NO trades at about 99.85¢.
    - So a lab acting every few hours gets about 0.1-0.15% a dollar. Anything that public data settle needs action
      within minutes.

- **Dev screen, family E, 2026-11-24 (strategy 28): Polymarket sports favourites at a real 90-98¢ ask before the
  game. NO on the luck gate, but the first clean Polymarket favourite measurement leans the other way from #16.**
  - Director, screen S = 13 (bar t ≥ 2.26), #21's cheap revive (`screens/2026-11-24-sports-favourites/`).
  - **The rule:** hourly from 26 h to 2 h before the start, buy the favourite of a game's moneyline market when its
    ask is 90-98¢, $10, one position a game. The ask is the latest price a taker paid for it in the previous hour, at
    least the midpoint + ½¢. All sports, games starting 11-09..11-22, without the events #16 sampled.
  - **Result:** 400 positions won 95.4% at a 93.9¢ mean entry: +1.3% a dollar (t 0.94), stress +0.3%. The money gate
    held (+11.5% a month on $1,000); the luck gate did not.
  - **Lessons:**
    - At the bare midpoint, the same favourites were cheap (95.4% won at 91.5¢). #16's opposite finding for sports
      came from its method: a final-volume filter that looked ahead, and midpoints of one-sided or wide books.
    - Taker prices evidenced from the tape sat 2.4¢ above the midpoint on average. So a replay priced at the
      midpoint + 1¢, as #16 was, overstates what a taker gets on these favourites.
    - Only about 29 games a day qualified, far fewer than the 740 game listings a day suggested, because heavy
      favourites with a taker in the hour before are rare. Size a sports screen's window from that rate.

- **Dev screen, family E, 2026-11-25 (strategy 29): #28's rule replicated on unseen games. NO: the favourite bias is
  real at the midpoint, but a taker pays more than it.**
  - Director, screen S = 14 (bar t ≥ 2.30), #28's cheap revive (`screens/2026-11-25-sports-favourites-rep/`).
  - **The test:** #28's rule unchanged, on 75,046 games starting 08-01..11-08, with #16's sampled events dropped.
  - **Result:** 3,065 positions on 99 dates won 92.4% at a 92.7¢ mean entry: −0.69% a dollar (t −1.55), stress
    −1.71%, bank −6.4% a month. Pooled with #28: −0.45% (t −1.07).
  - **Lessons:**
    - At the bare midpoint the same favourites made +2.1% (t 4.54). Heavy sports favourites on Polymarket are about
      2¢ cheap at the midpoint, and the ask a taker pays sits about 2¢ above it. A strong t at the midpoint says
      nothing about the price a taker gets.
    - #28's +1.3% (t 0.94, 400 positions in 14 days) was luck: seven times the positions gave −0.7%. A first screen
      that nearly passes on a short window mostly regresses.
    - Supply held through the seasons: about 31 positions a day from August to November.

- **Dev screen, family E, 2026-11-25 (strategy 30): "nothing happens", NO on questions whose default is NO. VOID: too
  few positions, and the sample leaned against the idea.**
  - Director, screen S = 15 (bar t ≥ 2.33), a fresh protocol after the 16:09 run was cut
    (`screens/2026-11-25-nothing-happens-v2/`).
  - **The rule:** questions chosen from their text alone (deadline, mention, in-period; no negation, no number but
    dates). Buy NO at a real ask once, 7 days to 24 h before the end, when NO's midpoint is 50-95¢; held to the result.
  - **Result:** 241 positions, below the protocol's 300, so void. Information only: NO won 75.5% at a 78.1¢ midpoint,
    −8.9% a dollar at the real ask (t −2.06 by event).
  - **Lessons:**
    - Size a screen from the entry conditions, not from question counts. The June probes counted 30-100 questions a
      day; the midpoint band, an ask shown by a taker in the past hour, and $1,000 of taker trades left about 2.4
      positions a day out of 400,676 markets in 101 days.
    - On Polymarket in Aug-Nov 2026, "nothing happens" was not underpriced: deadline questions' NO won less often than
      its midpoint said.

- **Dev screen, family K, 2026-11-26 (strategy 32): resting bids on heavy Polymarket sports favourites before the
  game. NO: a slow maker keeps about 1% a dollar, too little to tell from luck.**
  - Director, screen S = 16 (bar t ≥ 2.35), #29's revive ("entries near the midpoint")
    (`screens/2026-11-26-sports-maker/`).
  - **The rule:** hourly from 26 h to 2 h before the start, a $10 bid ½¢ below the favourite's midpoint (88-97¢),
    resting one hour. A fill counts only when a later trade shows a seller below the bid. Games starting
    10-01..11-23.
  - **Result:** 1,336 fills (42% of 3,206 eligible games) made +1.21% a dollar (t 1.56), +7.9% a month on $1,000.
    At stress (fills ≥ 1¢ through, +0.5¢) they made −0.42%.
  - **Lessons:**
    - The favourite premium at the midpoint held for the third time: +2.8% a dollar (t 5.57) on all eligible games.
    - Adverse selection took most of it, as in #20 and #26. Games that never filled made +3.7% at the midpoint,
      filled ones +1.5%. People who sell a heavy favourite before the game know something.
    - Making beat taking by about 1% a dollar (+1.2% against +0.2%), on Polymarket as on Kalshi (#20, +2.8%).
    - A result near +1% a dollar cannot be confirmed in a 42-day stage (about 30% power). Screens of small edges on
      favourites should state that before the data.

- **Dev screen, family F, 2026-11-26 (strategy 33): buying NO on ruled-out temperature buckets one minute after the
  report is published. NO: the race ends before publication.**
  - Director, screen S = 17 (bar t ≥ 2.38), #27's revive (`screens/2026-11-26-dead-buckets-fast/`).
  - **The rule:** one minute after aviationweather.gov received a routine report that ruled a bucket out
    (`receiptTime`), a NO bid at 99.7¢, $50 a bucket.
    - It fills only from NO that takers bought at ≤ 99.7¢ after that, half of each trade, always at 99.7¢.
    - Target dates 10-29..11-24: 1,295 city-days, 7,405 ruled-out buckets.
  - **Result:** 159 fills, all won (+0.30% a dollar), but only $2,198 filled in 27 days: +0.73% a month on $1,000.
  - **Lessons:**
    - **Measure a race from publication, not from the report's time stamp.**
      - aviationweather.gov publishes 0.5-16 minutes after the time stamp: 3-4 at US airports, 5-6 in China and Japan.
      - #27's table, measured from the time stamp, put +0.8-1.8% a dollar in the first 5 minutes. Measured from
        publication, takers had already paid 95¢ on average for $2.4M of NO before the report was public. From the
        first minute after it, NO traded at 99.8-99.9¢.
    - **Settled outcomes are harvested by traders with faster sources** than the public feed, or by traders who buy
      while the temperature is still rising. The lab can neither record when such sources publish nor join that race.
    - **The catch-up design itself works.** A forward experiment can replay decisions made minutes after a public
      record appears, if the record carries its own publication time. That opens fast mechanisms whose data say when
      they were published.

- **Dev screen, family L, 2026-11-26 (strategy 34): following the wallets whose buys a 2-minute follower would have
  profited from. NO: picked wallets copied no better than random ones.**
  - Director, screen S = 18 (bar t ≥ 2.40), #25's revive (`screens/2026-11-26-wallet-follow-fast/`).
  - **The rule:**
    - Each wallet was scored on its first buy in each event (Aug 1 - Sep 24, markets closed by Sep 30), copied 2
      minutes later at the 1-minute midpoint + 1¢ plus the taker fee and held to the result.
    - The 50 best of 1,723 by t were followed the same way in Oct 1 - Nov 15, against 50 random eligible wallets.
  - **Result:** 14,299 copies on 8,523 events lost −3.13% a dollar (t −3.76), −5.60% at stress. The random wallets
    lost −2.90%; the difference had a Welch t of 0.08.
  - **Lessons:**
    - **Forty bets a wallet cannot tell skill from luck.** The 50 picked wallets had made +32.5% a dollar in-sample and
      lost −3.1% out of sample. The best t among 1,723 wallets (2.94) was about what noise alone gives.
    - **The most active wallets are sports bettors.** 96% of the copies were in sports-fee markets. There, a follower's
      fee and half-spread (about 2% and 1.7% a dollar at 59¢, by arithmetic) exceed what the buy still tells after
      2 minutes.
    - **Buys do lead the price for minutes:** copies made 1, 2 and 10 minutes late lost −2.2%, −3.1% and −4.4%.
    - **A 1-minute delay cannot be replayed from the 1-minute midpoint history.** The latest point at 60 s can predate
      the trade itself, which flatters the follower. The control's 1-minute line (+2.8%, against −2.9% at 2 minutes)
      looks like that artifact. Use 2 minutes or more, or the fill tape.

- **Dev screen, family N, 2026-11-27 (strategy 35): fading weekend moves of Binance stock perpetuals. NO: perhaps a
  reversal, but one unit a week cannot show it.**
  - Director, screen S = 19 (bar t ≥ 2.43), a new mechanism: the weekly closure of the US stock market while the
    perps trade on (`screens/2026-11-27-weekend-stock-perps/`).
  - **The rule:** each Sunday at 20:00 UTC, before CME futures reopen, sell the fifth of 136 US single stocks whose
    perps rose most since the last session's 20:00 ET (demeaned, divided by 20-day volatility, hourly VWAPs) and buy
    the fifth that fell most; $1,500 a side on $1,000; exit at Monday 10:00-11:00 ET.
  - **Result:** 24 weekends, 364 positions: +$11.17 a weekend (t 1.00), +4.86% a month on $1,000, stress +2.25%;
    halves +16.4% and −6.6% a month.
  - **Lessons:**
    - **Count the units before choosing a weekly mechanism.** A rule that acts once a week has 6 units in a 42-day
      stage and needs a per-weekend Sharpe of about 1.16 to be confirmed. This one showed 0.20; t ≥ 2 at that level
      needs about 100 weekends.
    - **Ranking on a move made during a market-wide event ranks by beta.** The dollar-neutral book's P&L moved
      against the SPY perp from Sunday evening to Monday (corr −0.51). Net each name's move of its beta times the
      index's move before ranking.
    - **Weekend moves may partly reverse** (information only): the Monday move on the demeaned weekend move had a
      slope of −0.48 (t −1.48 by weekend, 952 name-weekends).

- **Dev screens, families I and N, 2026-11-27 (strategies 36, 37): Polymarket Perps against Binance. NO and VOID:
  the two venues stay aligned.**
  - Director, slot-free run, S = 20 and 21 (`screens/2026-11-27-pm-perps-carry/`), one protocol and one download
    for two rules on 81 pairs of the same asset (coins, stocks, gold, silver), 08-08..11-24.
  - **A, funding carry (I):** up to 5 pairs with the largest trailing 7-day funding spread (≥ 25% a year), short the
    dearer venue and long the other, made +0.48% a month on $1,000 (t 0.61), −1.42% at stress.
  - **B, weekend convergence (N):** void. The venues' prices of one stock differed by 0.12% on average at Sunday
    19:00 UTC; only 4 of 267 name-weekends reached 0.6%, all on thin names, and all lost.
  - **Lessons:**
    - **Funding spreads between venues fade within days, even on a new retail venue.** The average absolute spread
      (10.6% a year) looks large, and 11% of pair-days passed 25%, but entering on the trailing week's spread
      collected little more than a round trip. Same answer as OKX, Gate and Hyperliquid on 11-18.
    - **Market makers tie a new venue to Binance through the weekend.** A stock perp on two 24/7 venues had nothing
      to converge at Monday's open.
    - **Check field units with a pre-registered rule.** The protocol fixed how to read Polymarket's funding rate
      (hourly fraction, or an 8-hour scale divided by 8) before the data; the median crypto rate was exactly the
      0.01%/8 h baseline divided by 8 (1.25e-5), so no rescaling applied.
    - **Binance's November funding can be rebuilt from premium-index hours:** on 2,534 October settlements of 81
      symbols, the estimator of screen 19 missed the archive by 0.10% a year on average.

- **Dev screen, family G, 2026-11-27 (strategy 38): Kalshi's price as a signal for Polymarket's heavy favourites.
  VOID: the gaps sat in Polymarket books nobody traded.**
  - Director, screen S = 22 (bar t ≥ 2.49), a new mechanism: one venue's executable price as a signal on another
    (`screens/2026-11-27-kalshi-signal/`).
  - **The rule:** hourly from 26 h to 2 h before a game, when a team's Kalshi mid was 85-97¢ and Polymarket's
    midpoint sat ≥ 2¢ under Kalshi's bid, rest a Polymarket bid at Kalshi's bid − 1¢ for an hour, filled only by
    trade-through. 3,639 games matched by names and times in six US leagues, starts 09-29..11-24.
  - **Result:** 1,074 bids, 14 fills (1.3%), all won: void (150 needed), +1.0% a month on $1,000.
  - **Information:** 395 games signalled, all college games, with a mean gap of 7.2¢. At the signal, Polymarket's
    midpoint returned +13.4% a dollar (t 8.72), Kalshi's bid +4.4% (t 3.07), and band games never signalled +0.6%.
  - **Lessons:**
    - **A midpoint gap against a sharper venue is not a price.**
      - Only 15 of the 395 signalled games traded at all on Polymarket in the next hour.
      - Live on 11-27, Polymarket's best ask sat above Kalshi's bid on 52 of 54 heavy favourites (median +3¢).
      - A wide, untraded book's midpoint can sit far from fair value with nobody able to buy there. Check fills or
        trades at the flagged prices before believing a gap.
    - **Polymarket's pro-league games track Kalshi:** NBA, NHL and NFL never showed a 2¢ midpoint gap in 57 days.
      College games on Polymarket are thin before the game.
    - **Kalshi prices thin college games better than Polymarket's quotes.** Its favourites were slightly cheap even
      at its own bid there. (Then believed closed to Daniel; Kalshi is a charter venue since 2026-11-30.)
    - **Count real units before ruling a family out or in.** The rough power count of 11-26 guessed 10-30% of games
      would show a gap. Real counts took one run: 11% of matched games signalled, and 1.3% of bids filled.

- **Dev screen, family L, 2026-11-27 (strategy 39): copying large first bets from brand-new wallets. VOID: the
  insider signature falls in too few events.**
  - Director, screen S = 23 (bar t ≥ 2.50), a new mechanism: a wallet a few days old placing a large bet
    (`screens/2026-11-27-fresh-wallets/`).
  - **The rule:** each wallet's first taker buy of ≥ $1,000 at 5-90¢ in a short-dated market outside sports, crypto
    prices and weather (scheduled end within 7 days). If all its earlier trades (at most 20) fell in the week before,
    copy it 2 minutes later at the midpoint + 1¢ plus the fee, held to the result. Control: established wallets' first
    such buys.
  - **Result:** buys 09-30..11-17 (the global tape reached back no further). Of 700 new-wallet signals, the 682 scored
    copies fell in only 67 events (150 required), so void. Information: +2.7% a dollar (t 0.13), −12.8% without the best event, −1.6% at
    stress; established wallets' copies −4.9% (t −0.86).
  - **Lessons:**
    - **New wallets bet large on elections.** 526 of the 682 copies (77%) sat in election events: Brazil's presidential
      race (158), Israel's next prime minister (89) and legislature (42), Serbia's parliament (79) and the US midterms.
      Established wallets' copies were 65% elections. Only about 1.4 separate events a day carry a new wallet's large
      bet, so a 42-day stage would see only an edge of about 54% a dollar.
    - **Gamma's `endDate` is not when a market pays.** Every copied market had an `endDate` within 7 days of the buy,
      yet 96 of 682 copies were still open at the cutoff, 10 or more days later. A "short-dated" filter on `endDate`
      does not free the cash: the bank ran dry after 139 signals.
    - **Count events, not trades, before choosing a wallet signal.** The probe counted 52 new-wallet buys outside
      sports in one day; they sat in a handful of events.

- **Dev screen, family P, 2026-11-28 (strategy 40): shorting tokens in the two weeks before insider and investor
  unlocks. NO: the run-up carried no pressure beyond the peers' drift.**
  - Director, screen S = 24 (bar t ≥ 2.52), a new mechanism: scheduled supply from vesting
    (`screens/2026-11-28-token-unlocks/`).
  - **The rule:** for cliff unlocks of ≥ 1% of a token's scheduled supply to insiders or private-sale investors
    (DefiLlama's public schedules), short the Binance perp from 14 days before the date to its 00:00 UTC, against an
    equal-weight long basket of the other unlock-schedule tokens; $150 a side on $1,000, funding as settled.
  - **Result:** 437 events on 61 tokens (unlock dates 2025-01..2026-10): +0.64% an event (t 0.65), stress +0.24%,
    +2.5% a month on $1,000.
  - **Lessons:**
    - **Hedge an event study with the event's peers before believing a press figure.** The tokens did fall before
      their unlocks (−4.0% in two weeks, which fits "90% of unlocks are followed by declines"), but other tokens with
      unlock schedules fell 2.7% in the same weeks. Shorting the event token alone in 2025-2026 would have mostly
      collected the sector's decline.
    - **Check the same window away from the event.** The two weeks after the unlock made the same +0.64% as the two
      weeks before it, so nothing in the result was specific to the run-up.
    - **Monthly vesting calendars give few independent events:** about 20 a month pass a 1% size rule and a $2M
      volume rule on Binance perps, so a 42-day stage could only see an effect of about 11% an event.

- **Map review check, family H, 2026-11-25: Binance funding was as low as OKX's.**
  - `screens/2026-11-25-map-review/binance_funding.py`, zero tokens, 2026-09-01..10-31.
  - E1's 25 coins paid 5.1% a year on Binance against 4.7% on OKX. E1's rule collected 7.8% a year gross on Binance
    against 7.4% on OKX.
  - The median Binance USDT perp paid 6.5% a year in October. Only 3 of 761 averaged ≥ 90%: a natural-gas perp, with
    no spot leg to hedge, and two thin tokens.
  - So E1's verdict on OKX holds for Binance while funding stays at these levels.

- **Level check, family J, 2026-11-29: Binance's option bids carried no premium over realized volatility.**
  - `screens/2026-11-29-binance-options-level/`, zero tokens, the Mac fetcher's first 15 hourly records (11-28 23:00
    to 11-29 16:00 UTC). Levels only; no rule was replayed.
  - At the money, the nearest expiry's bid sat below 30-day realized volatility on BTC (46.6% against 56.4%), ETH
    (62.1 against 68.5), BNB (37.2 against 53.5), SOL (58.8 against 72.2) and DOGE's weekly (68.7 against 71.0), and
    4 points above it on XRP's weekly.
  - Binance's marks matched Deribit's trade IVs at the same hours (BTC +2.0 points, ETH −0.3), so market makers tie
    the two venues together, as they tie Polymarket Perps to Binance (strategies 36-37).
  - So #17's verdict (no premium on 1-day options) carries over to Daniel's venue at today's prices, and family J
    closes. Altcoin options are thin (BNB's daily expiry traded 23-68 times in 24 h) and their bids sit furthest below
    realized volatility.

- **Dev screen, family Q, 2026-11-28 (strategy 41): Polymarket's daily stock "Up or Down" markets against Binance's
  24/7 stock perps, outside exchange hours. FAIL on luck alone, with a real midpoint lag.**
  - Director, screen S = 25 (bar t ≥ 2.54), `screens/2026-11-28-stock-binaries/`. The rule bought the side the perp's
    move since the last close favoured, P(Up) = Φ(r ÷ σ√f), when its edge over the evidenced ask was ≥ 8¢, at five
    times a night (17, 21, 01, 05, 09 ET).
  - 186 positions on 100 dates (04-01..11-27, 17 tickers) made +25.2% a dollar (t 2.38 by date), +14.8% a month on
    $1,000; the money, stress and not-one-bet gates held.
  - **Lessons:**
    - **Polymarket's stock binaries lag the stock's 24/7 perp while the exchange is shut.** A plain normal model on
      the perp's move beat the quoted midpoint at 15,989 decision times (Brier t 3.54 by date), most clearly on ETFs
      (t 4.3) and right before the open (09:00 ET).
    - **The gap sits at the midpoint, again.** A taker paying the evidenced ask made +36.5% a dollar in April-August
      and −5.7% in September-November, while the midpoint + 1¢ version stayed positive in every month. As in screens
      28-29, 32 and 38, the edge shrinks or vanishes at the price a taker actually pays.
    - **Thin evidence:** the taker buy that set an entry's ask had a median size of $6.68, and the share of decision
      hours with any taker buy fell from 36% (April) to 17.5% (November). A forward test needs the live book.
    - **Units:** about 1.1 positions a target day at θ 8¢. A forward stage needs designs that use all of the daily
      stock and index markets, or entries near the midpoint, to reach power.

- **Dev screen, family Q, 2026-11-29 (strategy 42): the same model with a resting bid at the midpoint. NO: the fills
  were adversely selected, as in every maker screen.**
  - Director, screen S = 26 (bar t ≥ 2.55), #41's revive (`screens/2026-11-29-stock-binaries-maker/`). Every full hour
    from 17:00 ET to 09:00 ET, a bid at the favoured side's midpoint (rounded down to the cent) when the perp model
    beat it by ≥ 8¢, resting an hour, filled only by trade-through on the full tape; 2,815 markets including SPX, NDX
    and RUT.
  - **Result:** 721 fills on 467 markets: +2.2% a dollar (t 0.22), +4.1% a month on $1,000. A coin-flip-side maker at
    the midpoint with no signal lost −8.8% a dollar (t −3.45).
  - **Lessons:**
    - **The midpoint gap belongs to markets nobody trades against you.** At the first quote's price, never-filled
      markets returned +46.6% a dollar and filled ones +19.6%; the fills themselves +2.2%. Fourth maker screen, fourth
      time (#20, #26, #32): a slow resting order on Polymarket or Kalshi is filled when the price is about to go
      against it.
    - **The takers in these books are informed:** a maker with no view loses 8.8% a dollar. Fills in the half hour
      before the open were the worst (−56.6% a dollar), probably from traders who watch the real stock's pre-market
      quotes (an inference, not measured).
    - **Do the forward power arithmetic before the screen, and write it into the protocol as a registration test.**
      A 42-day stage holds about 28 trading dates, so a strategy with one independent unit a date needs a per-date
      Sharpe of about 0.54 for 80% power at t 2.0. Even screen 25's unexecutable midpoint version had 0.43, so no Q
      design could have been registered unless it beat its own upper bound.

- **Dev screen, family Q, 2026-11-29 (strategy 43): the same bids, cancelled at the first minute the perp turns. FAIL on
  luck alone: a minute-level cancel keeps part of the gap, but the dates are too noisy. Q closes (costs).**
  - Director, screen S = 27 (bar t ≥ 2.57), #42's cheap revive (`screens/2026-11-29-stock-binaries-cancel/`). Screen
    26's hourly bids unchanged, plus a cancel at the first Binance 1-minute bar whose close puts the model's edge below
    the 8¢ that placed the bid (effective 1 s later; 60 s at stress).
  - **Result:** 505 fills on 129 dates, +10.7% a dollar (t 0.84 by date), +11.4% a month on $1,000, stress +9.9%; the
    same bids without cancels +1.8% a dollar (t 0.19). Per-date Sharpe 0.074; projected t in a 42-day stage 0.35.
  - **Lessons:**
    - **A minute-level cancel does cut adverse selection.** Fills from bids that were later cancelled lost −10.4% a
      dollar, fills from bids never cancelled made +28.3%, and the pre-open half hour went from −56.6% to −16.0% a
      dollar. On Polymarket, part of what fills a slow bid is a move another venue showed a minute or more earlier.
    - **Per-dollar return is not the constraint; per-date noise is.** About two filled markets a date, each a
      coin-flip-sized outcome at a 34¢ mean price, give a date P&L whose Sharpe was 0.074. At that level even six
      months of forward data give a t of about 0.7. Before screening a design built on few binary outcomes a day,
      compute the per-date Sharpe it would need, not just the edge a dollar.
    - **The lag faded with time:** April-August made money in alternate months, and September-November lost (−10.4% a
      dollar), as the taker version (#41) faded from September.
  - Disclosure: the gate-5 control (screen 26's rule on re-downloaded data) gave 722 fills and +$275.55, against
    screen 26's 721 and +$325.55; one tape row or midpoint point changed between downloads 10 hours apart.

- **Dev screen, family E, 2026-11-30 (strategy 44): the YES premium on Kalshi, NO bought at the real ask on cheap YES
  contracts. NO: Kalshi's midpoints were fair, and a taker pays about 2¢ a dollar to trade.**
  - Director, slot-free run, screen S = 28 (bar t ≥ 2.58), the first screen on Kalshi since it became a charter venue
    (`screens/2026-11-30-kalshi-yes-premium/`).
  - **The rule:** at the first full hour from 24 h to 6 h before each market's expected expiration (all categories but
    crypto, financials, commodities and parlays), buy 5 NO contracts at 1 − YES bid when that is 85-98¢ and the YES
    spread ≤ 5¢; Kalshi's taker fee rounded up to the cent; held to settlement.
  - **Result:** 54,438 positions in 16,644 events over 23 days: NO won 91.1% at a 92.5¢ mean ask, −2.09% a dollar
    (t −10.5 by date), stress −3.1%; at the midpoint with no fee +0.12% (t 0.58).
  - **Lessons:**
    - **Published asymmetries are averages over past years and other prices.** Becker's 72.1M trades (NO beat YES at
      69 of 99 levels) and Bürgi et al.'s favourite-longshot bias did not show at November 2026 midpoints, after
      professional market makers arrived (Becker's own data: takers won before the 2024 election, makers after).
    - **On Kalshi the cost of crossing is the whole story:** 1¢ spreads lost −0.8% a dollar, 2-3¢ −1.7%, 4-5¢ −3.1%,
      and YES at its ask on the same markets lost −20.8%. Five real-price measurements of prediction-market biases
      (#19, #21, #29, #41, #44) now say the same: the midpoint is about fair, and a taker pays the spread.
    - **Kalshi's volume is sports derivatives:** of 551,936 candidate markets in 22 days, 96% were sports, mostly
      player props, spreads and totals; every other category together gave 1,476 eligible positions.

- **Lab review, 2026-12-01 (Claude Fable 5.2; Grok 4.7 and Gemini 4 Neon first as blind reviewers, then as critics of the merged proposals): no money idea survived both rounds; five changes to how the lab works did.** Full text: `knowledge/reviews/2026-12-01-review.md`. What to do next: `reports/lead-20261201.md`.
  - **Why nothing passed, by weight:**
    - **No gain survives at a price a taker pays.** Of the 12 rows labelled "costs", fees and spread ate 4 (19, 29, 31, 36), adverse selection against a maker ate 3 at zero fee (32, 42, 43), 2 were real and tiny (27, 33), 1 was a gain not told from luck (28), and 2 had no verdict or no pre-cost number (7, 37).
    - **The funnel could not say yes.** A 42-day stage confirms only a yearly Sharpe ratio above 8.4, a 21-day stage 11.9 (rule 5 below). For the 20 screens with enough numbers, the median power to see a true +5% a month was 10%.
    - **The rising screen bar is not the brake.** √(2 ln S) changed one verdict of 27 (strategy 41).
  - **Changed on 2026-12-01:**
    - a stage lasts 21 to 180 days, set by its power arithmetic (charter, "Scale");
    - paper fills at recorded executable quotes, with the fill one snapshot after the decision (charter, "Funnel");
    - a screen is frozen by the harness before its data run, and the harness computes its verdict (`screens/README.md`);
    - a 24/7 record of Polymarket order books (`lab/books.py`);
    - a dated answer on 2027-07-01, after which no rule may be loosened (charter, "When the lab ends");
    - reason class `small` added; rows 27 and 33 moved to it, rows 28, 32, 37 and 43 to `no_answer`.
  - **Considered and dropped after critique:**
    - counting history toward the luck test;
    - a real-money micro-probe;
    - a sweep of many cells with one model forecast each;
    - a quota of live slots, and a larger screen budget.
    - Lowering the +5% bar stayed disputed (one critic for +2-2.5%, one against) and was not done: no row died of that bar alone, and 27 and 33 fail even +1% at stress costs.
  - **One pattern borrowed from pi-autoresearch 2.0** (an experiment loop for coding agents; its 2.0 release moved "measure, choose keep or discard, log" from the model into one tool call with a fixed rule, and reported about 40% lower cost per experiment and zero run-to-log mismatches): the model proposes, the harness measures and decides.
    - Its loop itself is the wrong tool for strategy search. Keep-if-better on a backtest number fits noise, and the lab's history has no executable prices to climb on.
    - It fits targets with a fast, honest number: the speed of a screen's downloads, the size of the recorded data, the tokens of a role run.

- **Dev screen, family F, 2026-12-02 (strategy 45): linked contracts on Kalshi, crossed nested strike ladders. VOID:
  units 0 < 30. Kalshi's ladders almost never cross net of fees at hourly quotes.**
  - Director, screen S = 29 (bar t ≥ 2.60), the first screen under the harness freeze and verdict
    (`screens/2026-12-02-linked-contracts/`; frozen at 11:11 UTC, verdict 11:56 UTC, no `--fix`).
  - **The rule:** in one event, "above X2" implies "above X1" when X2 > X1 and the rules text is otherwise the same.
    When the higher strike's YES bid exceeded the lower strike's YES ask by more than both one-contract taker fees
    (rounded up to the cent) at an hourly quote, buy the lower YES and the higher NO at the next hour's quotes if still
    crossed. The pair pays $1, or $2 when the outcome falls between the strikes.
  - **Result:** 8,237 settled ladder events (190,709 markets) with decision hours 11-24..11-30: 350,362 ladder
    event-hours held 1 crossed pair, and it was gone an hour later, so 0 fills. With fees not rounded (as for a large
    order): 7 signals, 2 fills, +0.44% a month.
  - **Lessons:**
    - **Count the mispricings before modelling the fills.** One crossed pair in 350,362 event-hours answers the
      question without any fill model; a probe could have counted crossings on a day of quotes, except that probes may
      not read prices, so the frozen screen was the honest way to count.
    - **Kalshi's fee is rounded up to the cent per order.** One contract pays 1¢ a leg, or 2¢ at prices between about 18¢
      and 82¢, so a one-contract locked pair needs a gap of 2-4¢. Only seven gaps cleared even the unrounded fee.
    - **Thin strikes look inconsistent only where nobody sells.** In a sample football totals ladder the lower strikes'
      bids sat below a higher strike's, but their asks were 99¢: an inconsistent bid is no gain when the other leg
      has no seller.
    - **Family F is closed (`small`):** settlement lag was real but too small (#27, #33), and locked gaps last under 10
      minutes on Polymarket (#15) and almost never appear at Kalshi's hourly quotes (#45).

- **Dev screen, family R, 2026-12-03 (strategy 46): partly published outcomes, Kalshi's weekly TSA series. FAIL on all
  four gates (luck t 0.28, stress −1.31% a month, money +0.47%, one_bet +0.12%). Kalshi's quotes already carry the
  published days.**
  - Director, screen S = 30 (bar t ≥ 2.61; `screens/2026-12-03-tsa-weekly/`; frozen 14:47 UTC, one `--fix` for a URL
    bug before the data were complete, verdict 15:00 UTC).
  - **The rule:** at 12:00 ET each weekday, predict the week's average TSA count from the days already published plus
    the same weekdays 364 days earlier scaled by this week's year-over-year ratio; P from the rule's own errors over
    the previous 52 weeks; buy the side it beats by ≥ 8¢ after the fee at the next hour's ask, 25 contracts, at most 8
    a week, $200 bank; holiday weeks excluded.
  - **Result:** 211 weeks (2021-07..2026-11), 448 positions in 199 weeks, +1.8% a dollar, +$61 in 64.6 months. The rule
    had priced the sides it bought at 56.6%; they won 30.6% at a 29.0¢ mean fill.
  - **Lessons:**
    - **A naive model that is calibrated can still lose to the price.** Within its own probability bands the rule was
      about calibrated (0.967 against 0.958 in the top band), but Kalshi's midpoint sorted outcomes better at every
      weekday (Brier t 2.59 by week). Where the two disagree by 8¢, the price is the one to trust. Compare against the
      price's Brier, not only against outcomes.
    - **"Published by 9 a.m." held in the record.** 20 of 20 Wayback snapshots of tsa.gov taken on weekdays from 09:03
      to 13:58 ET (2022-2025) already listed the previous day, two of them in holiday weeks.
    - **Kalshi's thin weekly quotes still move hourly:** the standing quote at decisions was a median 1 hour old
      (14.6% over a day), so "stale quotes on a sleepy series" was not the case here.
    - **A probe's text snippet can carry an outcome.** The first probe's schedule snippet ran into tsa.gov's table and
      printed two current-week numbers (outside the window). Mask digits in any text a probe prints from a data page.

- **Outside study, 2026-12-04 (the lead's session, outside the lab): which small Polymarket wallets keep earning. Past profit promises little: of 294 wallets that made +5% a month or more on $100-20,000 at work over 60 days, 45% did so again in the next 60, 45% lost, and the median made $6 a month.** Full text: `knowledge/reviews/2026-12-04-earners.md`. It is a prior for the map, not a screen: it had no gate, gives no verdict, opens no family and changes nothing in `reports/lead-20261204.md`.
  - **Method:** Polymarket's own daily profit per wallet (Data API v2, `/v2/user-pnl`) over capital at work rebuilt from `/v2/activity` (the mean daily peak of open cost basis). Idle cash is not counted, so the returns are upper bounds. Halves 08-05..10-04 and 10-04..12-03; 2,022 wallets with 40 or more fills, 754 of them with $100-20,000 at work.
  - **Base rates:** in that band 32% of wallets cleared +5% a month in the second half and 58% lost. Of the wallets not picked, 23% cleared it. Luck alone puts about 94 of the 754 above the bar in both halves; 132 were, so at most about 5% of small active wallets show more than luck.
  - **Where it held:** resting orders (47 of 81 picked makers), weather (14 of 26), politics held about 15 days (12 of 24), buying at 90¢ or more and holding (11 of 24, against 9% of such wallets not picked). Sports takers 31 of 93, crypto price markets 6 of 24.
  - **For the map:**
    - **L stays closed:** #25 and #34 lost on the copy, and the picked wallets themselves mostly stop earning.
    - **K holds most of the persistence and cannot be tested here:** the charter counts no resting order as filled. Of all 189 makers in the band 49% cleared the bar in the second half, at a median of $9 a month.
    - **D is the one persistent behaviour the lab can test on paper,** and E4 and E5 already do. Twelve wallets say nothing about Claude's forecasts.
    - **E, F and O are unchanged.**
  - **Limits:** the 578 most active of the 2,600 sampled wallets exceeded the request cap and are not in the return tables (in dollars they kept earning more often: 69% against 53%); one 120-day window; wallets treated as independent, with at least one family of five lookalikes among the 132.
  - **Lesson: a wallet study needs the luck arithmetic.** 45% against 23% reads like skill. Set against the 94 wallets that luck alone puts above the bar twice, the excess is 38 wallets of 754.

- **Dev screen, family S, 2026-12-05 (strategy 47): Kalshi political favourites two weeks before the expected end.
  FAIL on all four gates (luck t 0.12, stress −2.14% a month, money +0.45%, one_bet −0.32%). The favourites won about
  what their ask said.**
  - Director, screen S = 31 (bar t ≥ 2.63; `screens/2026-12-05-kalshi-politics-horizon/`; frozen 04:45 UTC, no
    `--fix`, verdict 06:01 UTC). New family S (long-horizon compression), after Le (2026)'s slope of 1.31 and the
    earners review's politics wallets; check A (item 11) had looked only 1-7 days out, on Polymarket.
  - **The rule:** per event, at the first full hour ≥ max(open + 24 h, expected expiration − 14 days) and ≤ expiration
    − 7 days, the side whose ask is 60-85¢ in a market with a two-sided quote 5¢ wide or less (narrowest spread first),
    10 contracts at the next hour's ask if at most 1¢ worse, Kalshi's taker fee, held to settlement, $80 bank.
  - **Result:** 1,950 events (expected expirations 2025-01..2026-11), 343 qualified, 314 filled, 253 taken under the
    bank. They won 77.0% at a 75.3¢ mean fill: +0.44% a dollar, +$0.36 a month on $80; stress −2.1% a dollar. At the
    midpoint with no fee +3.8% a dollar (t 1.06); the long-shot side at its ask −19.6% (t −2.19).
  - **Lessons:**
    - **No compression at two weeks on Kalshi.** Favourites won 2.9¢ more than the midpoint (t 1.06), and the
      half-spread plus fee cost 2.6¢ a contract. With check A, the lab has now looked at 1, 3, 7 and 14 days before
      the end on two venues and never found cheap political favourites at a price that can be traded.
    - **Kalshi's political books two weeks out are mostly wide:** 53% of the 7,212 candidate markets had no
      two-sided quote 5¢ wide or less, and 12% had no quote change in 7 days; the books that qualified were active
      (the standing quote a median 0 hours old).
    - **Ops:** listing all 5,397 Politics and Elections series on both routes took about 45 minutes at 4 requests a
      second (about 2 series a second; 45,671 settled markets); hourly candles for 7,212 markets, one request each,
      about 30 minutes, none refused by both routes. Runs that stop themselves after 8 minutes and resume from
      per-series and per-event files fit inside a 10-minute shell call.

- **Dev screen, family T, 2026-12-05/06 (strategy 48): the late-game leader on Kalshi, bought at 95-98.5¢ in the last
  five minutes. FAIL on all four gates (luck t −1.66, stress −78.73% a month, money −39.06%, one_bet −45.56%). A buyer
  two minutes behind the score paid about a fair price.**
  - Director, screen S = 32 (bar t ≥ 2.64; `screens/2026-12-05-kalshi-late-leader/`; frozen 12-05 17:57 UTC, one
    `--fix` for markets that closed before their game, verdict 12-06 00:40 UTC; downloads split over two director
    runs).
  - **The rule:** at each whole minute, the game state from ESPN plays stamped at least 120 s earlier; in the final
    regulation period or overtime with 0:01-5:00 left and a lead, a signal when the leader's Kalshi ask is 95-98.5¢;
    100 contracts at the next minute's ask if ≤ 98.5¢, Kalshi's fee, one position a game, $1,000 in ten $100 slots.
  - **Result:** 3,208 games (10-06..12-04) gave 837 positions, 13.95 a day: they won 94.86% at a 95.49¢ mean fill
    (−0.63¢); 43 lost against a break-even 4.04%; −0.96% a dollar; before costs +0.10% (t 0.13).
  - **Lessons:**
    - **Late in a game, Kalshi prices the leader about fairly for anyone a minute or two behind.** The market's
      midpoint crossed 50¢ a median 34 s after ESPN stamped a lead change (quartiles 6-70 s, 345 changes), so any
      gain sits with traders who act within seconds, as the wallets of lead directive 5 did.
    - **A wallet survey's "no losses" is not a loss rate.** 0 lost of about 240 fast buys at 97.5-98.2¢; a mechanical
      buyer at 95-98.5¢ two minutes later lost 5.1% of 837. Size the luck test on losses (the binomial z), as here.
    - **Supply is not the problem on Kalshi:** 13.95 fills a day, and takers bought a median 3,660 contracts at or
      under the fill price within a minute of each fill (93% of fills ≥ 100 contracts).
    - **Ops:** ESPN's site API served 3,208 game summaries at 0.4 requests a second with no failure (about 2.2
      hours in 17-minute runs); its final scores disagreed with Kalshi's winner in 0.16% of games.

- **Dev screen, family U, 2026-12-06 (strategy 49): fade early-game swings on Kalshi. FAIL on all four gates (luck
  t −0.04, stress −23.74% a month, money −0.94%, one_bet −9.02%). The team that fell won about 2¢ more than its
  midpoint, which is what a taker pays.**
  - Director, screen S = 33 (bar t ≥ 2.65; `screens/2026-12-06-kalshi-early-fade/`; frozen 01:27:30 UTC, no `--fix`,
    verdict 01:27:35 UTC). New family U (in-game over-reaction), after Augenblick, Lazarus & Thaler (QJE 2024,
    arXiv 2109.09871): on Betfair 2006-2014 prices moved more than the uncertainty they resolved (basketball 0.0018 a
    window, "a 3-point move up and then back down"), over-reacting early in games and under-reacting late.
  - **The rule:** before the final period (decision minutes ending ≥ 2 minutes before ESPN's first final-period
    stamp), when a team's Kalshi midpoint fell ≥ 10¢ in 3 minutes, both quotes ≤ 3¢ wide and the ask 10-90¢, buy 50
    contracts of that team at the next minute's ask, Kalshi's fee, one position a game, $2,000 in forty $50 slots,
    held to settlement.
  - **Result:** 1,781 positions (29.68 a day) won 44.36% at a 42.95¢ mean fill (+1.41¢) against a 1.48¢ fee: −0.09% a
    dollar, −$18.79 a month on $2,000; before costs, at the fill minute's midpoint, +2.10¢ a contract (t 1.91).
  - **Lessons:**
    - **Kalshi's in-game prices may over-react a little, by about a taker's cost.** The fallen team's 2.1¢ over the
      midpoint is close to ALT's Betfair excess, and the ask's 0.7¢ above the midpoint plus the 1.5¢ fee took all of
      it; the rising team bought at its ask lost 4.1¢ (t −3.74).
    - **The overshoot does not come back within minutes.** The midpoint moved +0.07¢ in the 10 minutes after the fill
      (t 0.29), so a sale at the bid then lost 4.1¢ a contract: any gain waits for the result, with its full variance.
    - **Slices read after the verdict are leads at most:** falls of 15-20¢ made +4.2¢ at the midpoint (355), ≥ 20¢
      +10.8¢ (45), an hour or more before the final period +3.3¢ (867), the last 30 minutes +0.1¢ (487). That fits
      ALT's early over-reaction, but no slice reached t 1.3 after costs, and only games no screen has read can test it.
    - **Method: a finished screen's downloads serve a new rule when it reads other minutes.** Pin the input set by one
      sha256 (here 200 files; the script exits 2 on any other set), disclose which minutes the earlier rule read, and
      probe timestamps only. No download was needed; the run was logged 2 seconds after the freeze (01:27:32 UTC).

- **Dev screen, family V, 2026-12-06 (strategy 50): the late-evening favourite in Kalshi's daily high-temperature
  markets. VOID: units 21 < 30. By 21:00 local the market had decided, so the rule almost never fired.**
  - Director, screen S = 34 (bar t ≥ 2.66; `screens/2026-12-06-kalshi-temp-late/`; frozen 13:18:08 UTC, no `--fix`,
    verdict 13:19:35 UTC). New family V, after Le (2026, arXiv 2602.19520): on trade prices to 2025-12-31, Kalshi
    weather calibration slopes were 0.69 (0-1 h before resolution), 0.84 (1-3 h), 0.74 (3-6 h), 0.87 (6-12 h).
  - **The rule:** four hours before the close (21:00 local), when the bracket with the highest yes bid sat at 70-96¢
    with a quote ≤ 5¢ wide, buy 100 of its NO at the next minute's NO ask (1 − yes bid) if 4-30¢; Kalshi's fee; one
    position a city-day; unit the measured date.
  - **Result:** 1,463 city-days (24 series, measured 10-05..12-04) gave 24 positions on 21 dates. NO won 3 at a 9.5¢ mean
    ask, +3.79% a month on $768 (t 0.41).
  - **Lessons:**
    - **A published calibration slope is not a decision hour.** Le's steepest bins (0-1 h and 3-6 h before
      resolution) fall, in Kalshi's 2026 temperature markets, after the market has decided: at 21:00 local, 1,402 of
      the 1,454 favourites with a bid had no yes ask under $1. Before writing a rule from a paper's horizon bins, probe
      how many events still have a two-sided quote in the band at that hour. Coverage probes may read listing fields
      only, so that check needs its own measurement or a design that does not depend on it.
    - **Favourites with a seller late in the evening looked fair, not dear:** 29 of 30 won at a 94.7¢ mean bid (90-99¢).
      Le's slopes are fitted on trade prices, and noise in the price alone flattens a fitted slope; this small sample
      does not contradict that reading.
    - **Ops:** batch 1-minute candles grouped by decision time (9 events, 54 tickers, 183 minutes a request) took 70 s
      for 1,463 events, with 0 failures.

- **Dev screen, family E, 2026-12-06 (strategy 51): NO on mid-priced words in Kalshi's "Mentions" markets, 1-6 hours
  after listing. FAIL on all four gates (luck t −2.82, stress −39.41% a month, money −25.89%, one_bet −30.57%), class
  `costs`. The published YES premium was there in July and gone by October-November, and the hour between the decision
  and the fill carried the news.**
  - Director, screen S = 35 (bar t ≥ 2.67; `screens/2026-12-06-kalshi-mentions-no/`; frozen 19:35:13 UTC, verdict
    20:21:51 UTC; one `--fix` after the verdict added the exploration script `explore.py`, `screen.py` unchanged).
    E's revive condition, on published counts: the WSJ's 35,000+ completed Kalshi mention markets (words priced at 50%
    said about 40% of the time) and Action Network's Trump words (every 10-80¢ range paid less than its price).
  - **The rule:** in Mentions series whose title names neither Trump nor a sport, at the first whole hour 1-6 hours
    after a word's market opens with a YES bid of 20-80¢ and a quote ≤ 4¢ wide, buy 10 NO at the next hour's NO ask
    (the worse of the two hours; no fill if it rose more than 1¢); Kalshi's fee; $500 bank; unit the event.
  - **Result:** 13,997 markets in 860 events (opened 07-01..11-30) gave 1,702 positions on 416 events. NO won 47.12% at
    a 49.39¢ mean fill: −$652.06 (−7.52% a dollar), −25.89% a month on $500 (−$129.47 a month). At the fill hour's
    midpoint with no fee: +$433.60 (t 1.39).
  - **Lessons:**
    - **A published bias can be real and already gone.** Over all 2,779 decisions (before the fill test), the YES
      midpoint at the decision hour exceeded the share of words said by 4.20¢ (t 3.50 by event). By month: +9.81¢ in
      July (t 5.32), about the WSJ's 10¢ at 50¢, then +3.17¢, +5.31¢, −2.50¢ and −4.28¢. Check the dates behind a press
      count, and slice the screen's own premium by month before trusting its average.
    - **Deciding on an hourly quote and filling at the next works against a taker when quotes carry news.** The fill test
      skipped the 795 decisions whose NO price rose more than 1¢. Their YES midpoint fell 9.13¢ within the hour, and their
      premium was +15.14¢ (t 8.03). It filled the 1,755 whose YES midpoint rose 3.52¢, with a premium of −0.73¢. Where
      news moves prices within the hour, fill on Kalshi's 1-minute candles, or the fill rule decides the result.
    - **A midpoint taken after the fill is not a clean "before costs".** On the filled set, the fill hour's midpoint
      showed +2.79¢ a contract (t 2.03), because the fill rule had picked rising YES prices; the decision midpoint on the
      same set showed −0.73¢. Name the decision-time midpoint as the control's "before costs" in future protocols.
    - **Title filters leak:** KXWCMENTION (by its event tickers, words in World Cup match broadcasts) passed a filter
      of sport words and was the best series (+$98.84).
    - **Ops:**
      - Mentions has 502 series. A settled listing with `min_close_ts` and `max_close_ts` returned 58,855 markets for
        458 series, and 44,222 of them closed outside the window, so filter again on `close_time`.
      - `expected_expiration_time` is a placeholder: events' last closes fell a median 331 hours before it. `close_time`
        on settled markets was the actual close.
      - Hourly candles for 13,997 markets took about 43 minutes in six 8-minute runs at 4 requests a second with 6
        workers. The 8,989 historical-route markets need one request each; each live-route event took one batch request.
        0 markets were refused, and 3 had no candle.

- **Dev screen, family W, 2026-12-07 (strategy 52): buy late-game risers on Kalshi. FAIL on all four gates (luck t
  −2.53, stress −71.85% a month, money −54.01%, one_bet −61.52%), class `no_signal`. After a late rise the price was
  about right; the late under-reaction Augenblick, Lazarus & Thaler measured on Betfair is absent on Kalshi in 2026.**
  - Director, screen S = 36 (bar t ≥ 2.68; `screens/2026-12-07-kalshi-late-momentum/`; frozen 01:27:16 UTC, no `--fix`,
    verdict 01:27:22 UTC). New family W, the late half of ALT's section 4.2 (under-reaction to strong signals late in
    games); #49 had tested the early half.
  - **The rule:** in the final period or overtime, while ESPN's state a minute earlier shows time on the clock, when a
    team's Kalshi midpoint rose ≥ 10¢ in 3 minutes (both quotes ≤ 3¢ wide, ask 10-90¢), buy 50 contracts at the next
    minute's ask if 10-90¢; Kalshi's fee; one position a game; $2,000 bank in forty $50 slots; held to settlement.
  - **Result:** on screen 32's pinned downloads (3,208 games, 10-06..12-04), 1,413 positions on 61 dates won 50.96% at
    a 52.62¢ mean fill: −$2,129.49 (−5.58% a dollar, −3.01¢ a contract), −54.01% a month on $2,000 (−$1,080.27 a
    month). At the decision minute's midpoint with no fee: −0.93¢ a contract (t −0.78).
  - **Lessons:**
    - **Both halves of ALT are now answered on Kalshi, at the midpoint and after costs.** Early falls (#49): about 2¢
      too deep at the midpoint (t 1.91), all of it a taker's cost. Late rises (#52): −0.93¢ at the decision midpoint, so
      not too short. The paper's Betfair data were 2006-2014; Kalshi's 2026 in-game books, quoted by professional makers,
      leave a minute-behind taker nothing in either half. A third in-game screen on Kalshi's 1-minute candles needs an
      edge at the midpoint above about 2.1¢ a contract (half a 1-2¢ quote plus the fee), shown before the screen.
    - **Neither side of a late move was cheap.** The falling team, bought at its own ask at the same minute, lost too
      (−1.11¢, t −0.93). When both sides lose about what a taker pays, the price is about right and no sign of the rule
      will fix it.
    - **A drift that is real can still be useless.** The midpoint moved +0.93¢ in the 10 minutes after the fill (t 1.99),
      under half of the 0.75¢ half-quote plus the 1.39¢ fee; a sale at the bid then lost 2.82¢ a contract.
    - **The decision-time midpoint worked as the "before costs" line** (screen 35's lesson): it read −0.93¢ and the
      fill minute's midpoint −0.88¢, close together, because a one-minute fill delay carried little news here.
    - **Ops:** reusing a pinned download set needed no download: the run woke at 01:01 UTC and froze at 01:27:16, the
      sim's results were recorded at 01:27:18 and the verdict at 01:27:22. A synthetic self-test (`probe_selftest.py`)
      failed three times before the freeze, each time on a wrong expectation in the test, none in `screen.py`.
- **E7, late-game leader on Polymarket (family T), killed 2026-12-07 on its falsifier** (observer,
  `reports/observer-20261207-0701.md`, whose "E7 review text" stands in for the review file its run could not write
  in the experiment's folder; strategies #53).
  - **Rule:** final period or overtime, ≤ 5:00 on the clock, a lead, leader's best ask 95-98.5¢; $100 walked through
    the next recorded minute's asks at or under 98.5¢ (no floor at the fill); taker fee; held to the result.
  - **Result:** 39 positions in 1.2 processed days, all resolved, 3 lost (falsifier: ≥ 3 of the first 60).
    −$68.88 on $1,000 (−6.89%), stress −$108.24; 92.3% won at a 93.7¢ mean fill against a 6.0% pooled break-even loss
    rate; t −0.82 (binomial z). The flow was plentiful: 32.3 fills a day, median depth under the limit $11,974.
  - **Lessons:**
    - **A fill without a floor buys what the minute changed.** 8 of 39 fills came in under 95¢ (as low as 52¢) because the
      leader's price had fallen in the minute between signal and fill. 2 of those 8 lost (−$64.38). The 31 fills at
      95¢ or more lost 1 (−$4.50). Post-hoc split, not a result. A rule acting a minute late needs a price floor at the
      fill as well as at the signal.
    - **All 3 losses were men's college basketball** (29 positions, −$184.34; the other leagues +$115.46 on 10). Post-hoc.
    - **The falsifier did its job cheaply:** a pre-registered loss count stopped a rule whose break-even needs about 1
      loss in 40 after about one day, at a cost of $69 on paper. With #48 (Kalshi, −0.6¢ on 837 games), both venues
      say a buyer a minute or more behind the score gets no discount on the late leader.
- **Dev screen, family G, 2026-12-07 (strategy 54): locked pairs across Polymarket and Kalshi during US games. VOID
  (units 3 < 30), class `no_answer`. Crosses that cleared both fees showed in 2.3% of quoted game-minutes, and 95% of
  them were gone at the next recorded minute.**
  - **Run:** director, screen S = 37 (bar t ≥ 2.69; `screens/2026-12-07-pm-kalshi-ingame-lock/`). Frozen 08:53:27 UTC, verdict 08:55:52 UTC, no `--fix`.
  - **The rule:** at a recorded minute of a live game, buy a team at Polymarket's best ask and "that team does not win" on Kalshi when the pair gains ≥ 0.5¢ after both taker fees. Kalshi's leg is the cheaper of NO on its market and YES on the other team's.
    - Fill at the next recorded minute.
    - Polymarket's asks are walked; Kalshi pays the worse of the candle closes within 60 s before and after.
    - One position a game, $500 bank, stakes up to $100.
  - **Result:** the record from 12-04 21:00 to 12-07 04:34 UTC; 211 of 243 live games matched.
    - 672 signals in 162 games; 4.9% of the 608 with quotes at the next minute were still crossed then.
    - 3 fills, all men's college basketball: +$19.71, stress +$13.84, before fees +$27.78.
    - $16.78 of it came from one fill, 14.5¢ a pair, with no Kalshi trade at or under its price within a minute.
    - Polymarket's and Kalshi's winners agreed in 211 of 211 games.
  - **Lessons:**
    - **Locked gaps between two venues live under a minute, as inside one venue** (#15 Polymarket, #45 Kalshi). A lab reading books a minute apart sees them (crosses of ≥ 1¢ before fees on 2,200 game-minute sides, 1,580 of them in college basketball) but cannot take them.
    - **A locked pair's P&L cannot expose a fake fill.** It pays $1 a pair whatever the score, so a stale quote shows up as profit. The guard must sit in the fill rule (here, Kalshi candles on both sides of the fill minute, the worse one taken), with the tape as a check. Distrust any single large locked gain.
    - **Matching Polymarket games to Kalshi events** (same league and date):
      - Kalshi labels pro teams by city ("San Jose") and Polymarket by nickname ("Sharks"), so pro teams match only on codes. Some codes differ: Polymarket mon, cal, las, utah, lak against Kalshi MTL, CGY, VGK, UTA, LA. One agreeing code that is unique on the date was enough.
      - College teams match on names: Kalshi's school label is the start of Polymarket's "school + nickname".
      - The slug's first code is the record's first outcome: 0 disagreements against Gamma's `/teams` and Kalshi's labels.
    - **Ops:**
      - Gamma `/teams?league=<league>` is keyless: name and abbreviation, with NBA 37 rows, NHL 36, NFL 32, and college pages of 100. Its NFL names did not equal the record's outcome names.
      - Kalshi's five game series closing 12-04 20:00 to 12-07 12:00 UTC listed 460 markets in 230 events, two each.
      - Batch 1-minute candles for 211 events and Gamma + CLOB results for 211 games each finished in one run. All 211 results were final when fetched, about 4.3 hours after the record's end.
- **Dev screen, family X, 2026-12-07 (strategy 55): forced selling on liquid crypto perps (lead directive 8, approved
  by Daniel). FAIL on luck, stress, money and one_bet, class `no_signal`. A buyer 10 minutes after a liquidation-style
  fall earned +0.18% a position before costs and +0.015% after; nothing in the last year.**
  - **Run:** director, screen S = 38 (bar t ≥ 2.70; `screens/2026-12-07-perp-forced-selling/`). Frozen 12:38:20 UTC, verdict 12:54:46 UTC, five `--fix` commits (none changed a rule; `RESULT.md` lists them).
  - **The rule:** 15 Binance USDⓈ-M perps by last month's quote volume, re-ranked quarterly (61 symbols over 12 quarters). At a 5-minute grid time, a 60-minute fall ≥ 4σ (30-day hourly σ) with open interest in coins down ≥ 2% → buy 10 minutes after the stamp at the minute's taker-buy VWAP; stop a further 4σ down, else out after 4 hours at the taker-sell VWAP; 0.05% a leg; funding as settled; one slot, $1,000 at 5×, liquidations simulated. Period 2022-11-01..2025-10-31; 2025-11..2026-11 held out unread.
  - **Result:** 477 book positions on 315 dates, +0.015% a position after costs (sd 4.34%, t 0.08), +0.18% before; at 5× +$9.83 a month on $1,000, stress −$329.01 a month; 0 liquidations, 128 stops. All cascade-arm fills −0.022% (1,168); the same falls without the open-interest fall −0.180% (2,333).
  - **Lessons:**
    - **Forced flow is real but slow buyers get only its tail.** Conditioning on the open-interest fall beat plain reversal by +0.16 points a position (Welch t 1.19): about a taker's round trip (0.10% fees plus about 0.065% of VWAP against the bar open). Whatever pays belongs to buyers inside the first minutes.
    - **It decayed.** The cascade arm made +0.27% a position in 2022-23 (t 1.91), +0.09% in 2023-24 and −1.04% in 2024-25 (t −3.58), when the universe was full of memecoins whose falls kept going. A three-year average hides that; split every perp screen by year.
    - **Stops, not liquidations, set the tail at 5×.** A stop one trigger-size further down fired on 27% of positions (−4.15% each) and erased the horizon exits (+1.54% each); no position came within a minute of the 19.2% liquidation level.
    - **Directive 8's list:** 32.5 cascade signals a month on 8.8 dates; capacity a median $67,575 a minute (10% of taker buying), so size was never the limit; the worst date −$736 on $1,000 at 5×.
  - **Ops (data.binance.vision):**
    - **No liquidation archive.** The USDⓈ-M daily and monthly dumps list no `liquidationSnapshot` type; open interest (`metrics`, 5-minute, in coins) runs from 2020-09-01 for BTC and 2021-12-01 for most others, to yesterday. Delisted symbols stay (FTT, LUNA).
    - **The `1mo` kline files stop in mid-2023** (ETH and SOL end 2023-06; 404 on both hosts). Sum the month's `1d` bars for a monthly volume.
    - **Symbol names can be non-ASCII** (memecoin perps of 2025): percent-encode archive paths.
    - **The S3 host** `s3-ap-northeast-1.amazonaws.com/data.binance.vision` serves the files keyless (AWS publishes ≥ 5,500 GETs a second per prefix): 11,000 small files took about 4 minutes at 40/s, and 1,290 monthly 1-minute files (1.2 GB) under 2 minutes.
    - A halted contract can show a 30-day σ of exactly 0; treat it as missing.
    - Kline rows carry taker-buy volume and quote volume, so each minute has a taker-buy and a taker-sell VWAP: an evidenced price for each side. Their gap in entry minutes was a median 0.019% of price.
- **Diagnosis, family T, 2026-12-07 (lead directive 7, diagnosis 1; exploration after #48's verdict, counts toward no
  bar): Kalshi's late-game price already carries the score-and-clock arithmetic.** Details are in
  `screens/2026-12-05-kalshi-late-leader/RESULT.md`. Two scripts were added by `--fix` after the verdict and read only
  the screen's own downloads.
  - **Safe leads are not on sale.** A safe lead means: basketball (lead − 3.5)² > seconds left; football a lead of 17
    or more, or 9 or more with 2 minutes left; hockey 3 goals, or 2 with 2 minutes left. In 42,573 eligible minutes,
    such leads had no valid ask under $1 in 96.7-99.8% of their minutes. So #48's 95-98.5¢ band bought them 9 times
    in 837 fills.
  - **The band holds leads the market still thinks can be lost, and they lose at about their price.** Where both quotes
    were present:
    - basketball 1-3 points with 3-5 minutes left: lost 35.50% of minutes, against a midpoint of 35.55%;
    - football 4-8 points: 18.44% against 18.39%;
    - hockey one goal: 12.37% against 11.48%.
  - **Lesson:** before screening a "the price lags the state" idea, tabulate the price against the state over every
    eligible minute, not only the signal minutes. If the band only ever holds the states the market already prices
    as risky, the screen can at best earn the half-spread and fee back.
  - **Ops:** expect no valid ask under $1 on Kalshi's 1-minute candles for most minutes of a decided game. #50 saw the
    same on decided weather favourites. A rule that needs an ask will not fire there, so count such minutes before
    estimating a screen's fills.
- **Dev screen, family Y, 2026-12-07 (strategy 56): news shocks on liquid perps, judged by the model (lead directive
  7, Daniel's broken-encryption example). VOID: units 20 < 30, class `no_answer`. The judge called 20 of 76 shocks;
  the shocks' first moves did not continue over the next day.**
  - **Run:** director, screen S = 39 (bar t ≥ 2.71; `screens/2026-12-07-news-shock/`). Judged 14:29:42-14:38:58 UTC,
    frozen 14:40:15, verdict 14:41:11; no `--fix`.
  - **The rule:**
    - Events: a burst of English coverage in GDELT's GKG, counted as distinct outlets in the trailing hour whose
      title names crypto or stock-market terms plus a security, regulation or macro term. Crypto needs ≥ 8 outlets,
      the market ≥ 10, and both ≥ 4 × the usual reach for that time of day.
    - The call: an hour after the burst, Claude Opus 5.5 read the headlines blind and said long, short or none, at
      size 0.5 or 1.
    - The trade: BTC+ETH or SPY+QQQ perps at the next minutes' taker VWAP, a 2σ stop, a 24-hour hold, $1,000 at 5×.
  - **Result:**
    - 76 events (07-01..11-28); 20 model trades.
    - Model arm: +0.148% an event unlevered (t 0.42), +1.49% a month ($14.94), −1.84% without its best event.
    - Mechanical arm (the first move's direction): −0.274% an event (t −1.29).
    - Continuation from the decision to +24 h, signed by the shock: −0.33% (t −1.22).
  - **Lessons:**
    - **An hour after a market-wide burst of news, BTC, ETH and the index perps had stopped moving in the news's
      direction.** The first move reversed slightly (not significantly) over the next day, so "enter when the news
      says the move will continue" found no slow reader to pay it on these markets.
    - **A blind judge trades rarely.** Under an instruction that asks for a new, market-wide fact, the model traded
      26% of the bursts (20 of 76, about 4 a month). Build the power arithmetic on the judge's call rate, not on the
      event count: here it set the void before any price was read.
    - **In-session judging works as a frozen input when the run has no model token.** The director judged the
      events one at a time before the freeze through a probe that refuses any event but the next. Each call was
      logged with its time. The calls became a frozen top-level file (`judgments.json`), which `screen.py check`
      verified. Reuse this for any screen whose signal is the model's judgment on post-cutoff data.
    - **One event can make a small arm.** One crypto long (+$165.33) carried the model arm; the other 19 calls lost
      −$91.26. Report the result without the best event next to every model-arm number.
  - **Ops:**
    - **GDELT 2.0 GKG** (`data.gdeltproject.org/gdeltv2/<stamp>.gkg.csv.zip`, keyless) answered for every
      15-minute batch 2026-06-17..11-30 (16,032 files, 0 missing).
      - Each file is 2-6.5 MB zipped (about 19 MB raw, about 1,400 rows, 27 fields). The title and the precise
        publication time sit in field 26's XML (`<PAGE_TITLE>`, `<PAGE_PRECISEPUBTIMESTAMP>`).
      - One file downloads in about 0.1 s, but parsing is CPU-bound: about 9 days of files a minute on the runner's
        2 cores with several worker processes. Scan in parallel date ranges, each under `--run`'s 20 minutes.
    - **Binance's TradFi perps** (SPYUSDT, QQQUSDT, IWMUSDT) have archive bars only from the 2026-06 monthly file
      (404 for 2025-12 and 2026-03). An index-perp history screen cannot start before June 2026.
    - The index perps are thin: their entry minute traded a median $57,768, against $3.77M on BTC/ETH.
- **Dev screen, family Z, 2026-12-07 (strategy 57): price flows around funding settlements on liquid Binance perps
  (lead directive 6, item 3a, kind (a)). FAIL on luck, stress, money and one_bet, class `costs`. The paying side
  recovered a little after the settlement, about a taker's round trip, and 26 squeezes took more than the rest made.**
  - **Run:** director, screen S = 40 (bar t ≥ 2.72; `screens/2026-12-07-funding-settlement/`). Frozen 16:38:04 UTC,
    verdict 16:53:56 UTC, no `--fix`.
  - **The rule:** the 50 USDT perps with the most quote volume the month before (re-ranked monthly, stablecoins and
    metals excluded). At each settlement with a rate of 0.10% or more in size, take the paying side at the taker
    VWAP of the minute after the settlement minute, capped at a tenth of the settlement minute's taker flow on that
    side and $1,000; exit at the other side's VWAP of the minute 30 minutes after the settlement; 0.05% a leg; at
    most 5 positions a settlement time; $1,000 bank at 5×, liquidations simulated, unlevered first. Placebo: the
    same trade at mid-interval (gate `settlement`). Settlements 2024-01..2026-11.
  - **Result:** 7,253 book positions on 741 dates: −0.073% a position after costs (t −2.04), +0.051% before; at
    leverage 1 −2.92% a month on $1,000 (−$29.18 a month), stress −30.24%. The half hour after the settlement beat
    mid-interval by +0.16 points (t 2.77, 3,956 pairs). The drift into the settlement −0.013% (t −0.31).
  - **Lessons:**
    - **A real effect can be exactly a taker's size.** The settlement did move the price toward the paying side
      (the placebo gate passed), but the move before costs (+0.051% a position) was under half of the about 0.12% a
      taker pays to cross twice and in fees. A mechanism whose who-pays flow is itself made of takers paying a round
      trip (here, payers stepping out and back in) is unlikely to leave more than that round trip to a later taker.
    - **The side that pays a large negative rate is the side that gets squeezed.** 6,670 of 7,253 positions were
      shorts (shorts paid). 26 positions (0.36%) met a move of 19% or more against them within the half hour and
      lost −$1,183.93; the other 7,227 made +$162.95 (+0.009% a position after costs, t 0.27). Price the squeeze tail
      before the mean on any rule that sides with a crowded, paying side.
    - **Large rates are a 2025-26 phenomenon.** Over all symbols, settlements with a rate of 0.10% or more numbered
      4,105 in 2024, 20,160 in 2025 and 30,534 in 2026 to November; settlements on 1-hour intervals held 13,330 of
      the 54,799, and in the book they lost most (−0.119% a position on 3,180). Split every funding screen by year
      and by interval.
    - **A positive slice of a cut variable is not a refinement.** Rates of 0.50% or more made +0.32% a position
      (1,026, t 2.01), but that is a higher threshold on the variable the screen cut on, read after the data, and at
      about 29 positions a month a stage would need about 46 months.
  - **Ops (data.binance.vision):**
    - **Funding files** (`data/futures/um/monthly/fundingRate/<SYM>/<SYM>-fundingRate-<YYYY-MM>.zip`) have the
      columns `calc_time`, `funding_interval_hours`, `last_funding_rate`, so each settlement carries its own
      interval. The probe read 936 USDT symbols, 16,822 symbol-month files and 2,442,014 rows; the 2026-11 files were
      there on 12-07.
    - **Two steps sat near `--run`'s 20 minutes:** the coverage probe over all 16,822 funding files took 852.5 s and
      the universe ranking (the `1d` files of 926 listed symbols) 822.3 s, both at 40 requests a second on the S3 host.
      The later 1-minute bars came mostly from the shared `logs/` cache (42.6 s). Plan each step to stay under the
      limit, and run long steps in the background with a waiting script (`screens/2026-12-07-notes-screen40-ops/
      wait.py`: it blocks until a file exists, at most 1,080 s, and prints only names, sizes and counts).
- **Measurement, family D, 2026-12-07 (lead directive 9; `screens/2026-12-07-llm-price-drift/`, kind
  `measurement`, outside S; frozen 16:41:21 UTC, before any price path was read). Do E4's and E5's forecasts predict
  the midpoint's move? Verdict due after about 12-17 06:03 UTC.**
  - **Design:** a row is a forecast market with a stored probability and a two-sided S1 book; the gap is the
    forecast minus S1's midpoint, and move_k the last CLOB `prices-history` point (fidelity 10) at or before t0 + k
    days minus that midpoint, k = 1, 3, 7. The window is the first 100 events by first forecast time. GO needs the
    7-day slope's t ≥ 2.0 by event and, on gaps of 6¢ or more, a mean move toward the forecast larger than the
    round-trip spread at 3 or 7 days.
  - **Reusable pattern:** a frozen measurement with two runs, `interim` (information only, any time, writes
    `work/interim-<stamp>.json` and projects when the window completes) and `final` (exits 3 until the window is
    complete, then reads paths only up to that time). It lets a weekly review read progress without touching the
    verdict's numbers.
  - **First interim reading (12-07 16:41):** 62 events, none with 7 days of path. At 1 day, slope 0.23 (t 1.32, 51
    events); on gaps of 6¢ or more the midpoint moved +1.07¢ toward the forecast against a 3.16¢ spread. 46 of 62
    forecasts led to no bet (44 with no 6¢ edge inside the 35-92¢ band, 2 missed because the price moved).
- **Dev screen, family Q (a second sub-family), 2026-12-07 (strategy 58): do Kalshi's hourly crypto and metal ladders
  lag the Binance perp by more than a minute? (lead directive 6, item 3b, kind (b)). FAIL on luck, stress, money and
  one_bet, class `costs`. The midpoints lag the perp by about 2¢; the asks a taker pays do not.**
  - **Run:** director, screen S = 41 (bar t ≥ 2.73; `screens/2026-12-07-kalshi-ladder-lag/`). Frozen 22:36:56 UTC; one
    `--fix` at 22:49:45, before any candle was read (below, "Windows longer than the cap"); verdict 23:14:14 UTC.
  - **The rule:** 10 series of hourly "above $K" ladders (7 coins, gold, silver, WTI), events closing 10-08..12-06.
    At each minute 50 to 10 minutes before the close, the ladder's own midpoint 5 minutes earlier, moved by the perp's
    log move since and scaled by the perp's 60-minute 1-minute volatility, gives P. Buy the side whose price is ≥ 8¢
    under P, at the quote standing one minute later if at most 1¢ worse. 25 contracts, one position an event, held to
    settlement, quadratic taker fee, $250 bank. Placebo: the perp's move set to zero.
  - **Result:** 5,474 positions on 60 dates won 35.40% at a 35.16¢ mean fill: −1.12¢ a contract after costs (t −1.65
    by date), −310.17% a month on $250 (−$775.43 a month). Before costs (the fill minute's midpoint, no fee) +2.10¢
    (t 3.08). The half quote cost 1.85¢ and the fee 1.36¢. The gate `lag` passed: the midpoint moved +1.81¢ toward
    the position in the 5 minutes after the fill (t 7.84). Placebo −0.27¢ before costs.
  - **Lessons:**
    - **A lag at the midpoint is not a lag at the ask.** The midpoint lagged the perp: +2.10¢ a contract at the fill
      minute's midpoint and +1.81¢ of catch-up in 5 minutes, both far from luck. But the ask sat 1.85¢ above the
      midpoint and the fee took 1.36¢, so at the ask the positions made +0.25¢ before the fee. Measure a lag where the
      taker trades. A gate on the midpoint's move can pass while the trade loses.
    - **A taker a minute late is adversely selected.**
      - 43.6% of signals found the quote more than 1¢ worse a minute later and were missed.
      - The fills came a mean 4.47¢ cheaper than the decision price: the ladder had moved away from the model.
      - At the decision minute's midpoint the fills lost 2.41¢ a contract.
      - "At most 1¢ worse" admits every cheaper fill, which is the case where the market disagrees. Report the fill
        against the decision price in every next-minute rule.
    - **Anchoring on the market's own price does not make a model's sizes right.** The model gave the side 50.43% on
      average; the side won 35.40%. Its edges of 20¢ or more won 20.9% against 59.8%. The direction carried
      information (rule +2.10¢ against placebo −0.27¢ at the midpoint); the size of the shift did not.
    - **High turnover makes the money gate easy and puts the weight on luck and costs.** At about 91 positions a day on
      a $250 bank, +20% a month needed only about +0.07¢ a contract after costs. The 3.2¢ cost of crossing decided it.
  - **Ops (Kalshi price ladders, probe and phases of 12-07):**
    - **Series** (all `quadratic`, multiplier 1):
      - crypto hourly ladders: KXBTCD (188 strikes, $100 apart), KXETHD (300, $5), KXSOLD (300, $0.25), KXXRPD (72,
        $0.02), KXBNBD (75, $5), KXHYPED (300, $0.25). KXDOGED (45) has `strike_type` `custom` with no
        `floor_strike`; its strike is in the ticker (`-T0.0949999`) and its rule reads "above";
      - commodity hourly ladders: KXGOLDH (114, $2), KXSILVERH (98, $0.05), KXWTIH (42, $0.10), plus platinum and
        palladium;
      - hourly FX (20 strikes) and Treasury-yield (35) series also exist, as do KXINXU (90 strikes, $5) and
        KXNASDAQ100U (400, $10).
    - **Open windows:**
      - crypto events open 60 minutes before the close, except the 5 p.m. ET event (21:00 UTC before 11-02, 22:00
        after): 25 hours ahead from Saturday to Thursday, and about 7 days ahead on Fridays (the weekly)
        (`screens/2026-12-07-notes-screen41-ops/open_windows.py`, listing times only);
      - commodity events open 120 minutes ahead (119 of 2,726 in 60 days opened 60 minutes ahead), about 22 a
        weekday;
      - 60 days (10-08..12-06) held 12,555 events and 1,924,223 strikes.
    - **Historical cutoff** on 12-07: `market_settled_ts` 2026-10-08. Settled markets from then are on the live routes.
    - **Download times** (`lab/state/screens.jsonl`):
      - listing: 556.6 s for 600 series-day slices of `/markets?series_ticker&status=settled&min_close_ts&max_close_ts`
        (about 2-3 KB a market row, pages of 1,000) at 4 requests a second, 4 threads;
      - candles: 4,076 batch requests of 1-minute candles (217,305 strikes, about 17 an event under a 4σ band) in
        1,021.3 s plus 2.0 s, about 4 a second, 0 failed;
      - sim with 1,500 trade-tape reads: 404.2 s.
    - **Windows longer than the cap:** a ticker whose window from its open is more than 10,000 minutes (the weekly
      events) cannot be read in one batch request, since the cap counts tickers × minutes. Split such windows in time
      (`chunk_plan` in screen 41's `screen.py`). Read the open-window lengths from the listing before planning
      candles.
    - **Binance's TradFi perps:** XAUUSDT, XAGUSDT and CLUSDT had complete 1-minute archive bars for 10-07..12-06.
      CLUSDT had 58 minutes without a trade and XAGUSDT 64.
    - **`--run` of a phase that stops at its own deadline is logged with exit 3** in `lab/state/screens.jsonl`, even
      when the background task reports exit 0. The verdict counts only the later run with exit 0.
- **Dev screen, family Q (a third sub-family), 2026-12-08 (strategy 59): Binance's stock perps against their own stock
  during US hours (lead directive 6, item 3b, kind (b)). FAIL on luck, stress, money and one_bet, class `no_signal`.
  The perp is tied to its stock, and when a gap opens the perp's own price does not close it.**
  - **Run:** director, screen S = 42 (bar t ≥ 2.74; `screens/2026-12-08-stock-perp-gap/`). Frozen 04:46:33 UTC,
    verdict 04:49:36 UTC, no `--fix`.
  - **The rule:** 180 TradFi perps of US stocks and ETFs, 10:00 ET to 45 minutes before the close, 2026-06..11. When
    the 1-minute premium index (impact price for 4,000 USDT against the index) stood 0.30% beyond zero at two
    consecutive closes and 0.30% beyond its median over the previous 390 US-hours minutes, take the perp's cheap side
    at the taker VWAP a minute after the decision (a tenth of the recent taker flow, $100-1,000). Exit at the other
    side's VWAP two minutes after the premium is back at the median, or 30 minutes after the entry. 5 slots,
    $1,000 bank at 5×, unlevered first. Gate `closure`: the perp's own move from the decision to the exit.
  - **Result:** 310 positions on 81 dates: −0.213% a position after costs (t −3.64), −0.013% before; at leverage 1
    −2.06% a month on $1,000 (−$20.55 a month), stress −6.19%. `closure` passed at +0.024%, while the premium closed
    +0.305% a position: the perp's price made 7.9% of the closure.
  - **Lessons:**
    - **Stock perps sit on their stock during exchange hours.** Of 4,367,940 decision minutes with both premium
      closes, 5,320 (0.12%) stood 0.30% or more away at two consecutive closes, and half of the 3,403 signals were
      too thin for $100. Same answer as #37 for two perp venues at weekends: market makers tie the perp to its
      reference.
    - **A premium-index gap closes from the other side.** The premium is the perp's impact price against the index,
      so it can close by the index moving or by the perp's book refilling. Here 92% of the closure came that way, so
      a taker on the perp collected nothing. Before trading a "lagging" leg, measure which leg moves after the gap
      (the `closure` split), not only whether the gap closes.
    - **The most liquid names lost most.** Full $1,000 positions (the deep books) lost −0.338% a position (167),
      positions under $500 −0.047% (105). Exits after 5, 10 and 60 minutes lost −0.163%, −0.203% and −0.362%:
      holding longer did not help.
  - **Ops (data.binance.vision):**
    - **TradFi premium-index archives:** `data/futures/um/monthly/premiumIndexKlines/<S>/1m/` exists for all 213
      TradFi perps from their onboard month (the S3 listing on 12-08). MDTUSDT, NUUSDT and ANTUSDT also hold older
      files from crypto tokens of the same name: read only from the onboard month. EWYUSDT's 2026-05 file was absent.
    - **Cost:** 868 monthly 1-minute premium files and the signal search over 180 symbols ran in one `premium` run
      under `--run`'s limit; 284 kline and funding files took about 20 s. The large intermediate files went to the
      git-ignored `logs/` (`CK` in the screen), and `work/` kept only the book.
- **Dev screen, family R (a second sub-family), 2026-12-08 (strategy 60): the 7-day trend of AAA's national gas
  average against Kalshi's daily ladder `KXAAAGASD` (kind other: a slow public number against the market that settles
  on it). FAIL on luck, stress, money and one_bet, class `costs`. The index trends, but the ladder prices the trend
  and more.**
  - **Run:** director, screen S = 43 (bar t ≥ 2.75; `screens/2026-12-08-gas-trend/`). Frozen 10:38:35 UTC,
    verdict 10:55:19 UTC, no `--fix`.
  - **The rule:**
    - F(D) = A(D−1) + (A(D−1) − A(D−8)) ÷ 7, where A(d) is the event's `expiration_value`.
    - P(K) comes from the last 42 forecast errors (at least 28), with half a count of smoothing.
    - Each whole UTC hour, from 30 minutes after the previous date's expected expiration to an hour before the close,
      the rule took the largest edge of 8¢ or more at the ask (YES) or 1 − bid (NO). It filled at the quote a minute
      later if that was at most 1¢ worse.
    - 20 contracts, one position a date, $20 bank.
  - **Result:** 220 positions on 220 dates.
    - After costs: −2.02¢ a contract (t −0.86), −61.17% a month on $20 (−$12.23 a month), stress −92.89%.
    - Before costs, at the fill minute's midpoint: +0.76¢ (t 0.32). The no-trend placebo made the same +$33.60 before
      costs.
    - The half quote cost 1.88¢ a contract and the fee 0.90¢.
  - **Lessons:**
    - **A trending public index is not a mispriced one.** AAA's average moves in runs: the trend's correlation with
      the next day's change was 0.64, and the 7-day trend cut the next-day RMSE from 2.06¢ to 1.62¢. But an hour
      after AAA's number the ladder's implied median was off by only 0.89¢. The quotes carry the trend
      (`price_trend_slope` 0.81) and information beyond the published path. Before modelling a published series
      against its ladder, compare the model's forecast error with the ladder's implied median. Here that one
      comparison (0.89¢ against 1.62¢) would have answered the screen.
    - **An error distribution set against a calibrated ladder buys longshots.** The model gave the bought side 58.5%
      on average; the midpoint said 15.2%, and the side won 15.9%. 196 of 220 positions showed a model edge of 20¢ or
      more. An edge that large against a calibrated ladder is a model error, not a gift.
    - **Cheap sides cost the most to cross.** At a 17¢ mean fill, the half quote was 1.88¢ a contract (about 11% of
      the price) and the fee 0.90¢.
  - **Ops (Kalshi):**
    - **Kalshi's daily series outside sports, weather, mentions and crypto.** The notes folder
      `2026-12-08-notes-screen43-survey/` (`probe_daily.py`, 12-08) counted settled events on both routes:
      - `KXAAAGASD`: 282 events, one continuous run 2026-03-26..12-07;
      - `KXYTVIEWSD`: 173;
      - `KXTRUEV`: 140;
      - `KXDIESELD`: 127, settling 7 days after its date;
      - `KXTXERCOTPEAKD`: 100;
      - `KXSOFRD`: 84;
      - the state gas series (CA, TX, NY and others) ran from August-September to November 10-14, then stopped;
      - the Spotify daily series ended 2026-07-02, and `KXAPPRANKFREE` in 2025-11;
      - FX, index and commodity daily ranges also exist.
    - **`KXAAAGASD`:**
      - one event per date D, about 17 `greater` strikes 0.5¢ apart;
      - it opens 12:00/13:00 UTC on D−1 (08:00 ET), closes 03:59/04:59 UTC on D (midnight ET), and its expected
        expiration is 14:00/15:00 UTC on D (10:00 ET);
      - all 4,602 markets carry `expiration_value`;
      - fee type `quadratic`, multiplier 1.
    - **Historical candles come one market a request:**
      `/historical/markets/{ticker}/candlesticks?start_ts&end_ts&period_interval=1`, answer key `candlesticks`. The
      live route takes batches. 3,523 requests (historical per market, live in batches) took 880.8 s, about 4 a
      second, 0 failed. The listing took 1.7 s, and the sim with 220 trade-tape reads 105.8 s.
    - **Historical trades:** `/historical/trades?ticker&min_ts&max_ts` answered all 200 tape reads that fell back to
      it (trades cutoff 2026-10-09).
- **Dev screen, family Q (a fourth sub-family), 2026-12-08 (strategy 61): Binance's leveraged-ETF perps against L times
  their underlying's perp while the US exchange is shut (lead directive 6, item 3b, kind (b)). VOID: units 17 < 30,
  class `no_answer`. The stray is real and closes, but the night flow is too thin to trade it.**
  - **Run:** director, screen S = 44 (bar t ≥ 2.76; `screens/2026-12-08-letf-perp-gap/`). Frozen 16:39:09 UTC,
    verdict 16:39:33 UTC, no `--fix`.
  - **The rule:**
    - **Pairs:** TQQQ (3×) and SQQQ (−3×) against QQQ, TZA (−3×) against IWM, TSLL, NVDL and MSTU (2×) against TSLA,
      NVDA and MSTR. The 98 nights 07-13..11-27; each pair from 14 days after its later listing.
    - **Stray:** d = C_L ÷ [C_L at the close × (1 + L × the underlying perp's move since the close)] − 1.
    - **Entry:** from 16:15 to 09:00 ET, when d stood beyond 0.2% × (1 + |L|) at two closes, take the cheap side of
      the leveraged perp and hedge on the underlying's perp, both at taker VWAPs a minute later. Each leg is capped at
      a tenth of its side's recent taker flow, $100-1,000.
    - **Exit:** two minutes after d is back within 0.10%, else 5 minutes after the open.
    - **Book:** 3 slots, $1,200 at 10× pair margin, unlevered first.
  - **Result:** 38 positions on 17 nights. +0.584% a position before costs (36 of 38 won), +0.167% after (t 1.62), stress
    −0.173%; +0.82% a month on $1,200 (+$9.86 a month), stress −0.48%. The strays closed by +0.59% a position, and the
    leveraged perp's own price made 126% of that.
  - **Lessons:**
    - **Thin books make the stray and cap the trade.** 6,935 of 670,654 decision minutes (1.03%) held a stray beyond
      θ at two closes. But 3,032 of the 3,081 signals that reached the size check could not take $100 at a tenth of
      the side's taker flow. The leveraged perps traded in 45-60% of their minutes (TZA, TSLL, NVDL), against 99% or
      more for the underlyings. Unlike #59, the slow leg here does move back (126% of the closure), so the mechanism
      holds; the capacity does not. Before a kind (b) screen on a thin venue, count the minutes whose taker flow
      allows the minimum size (a coverage count that reads no price).
    - **Long nights carried it.** 32 of 38 positions came on 13 weekend or holiday nights (+0.259% each, 29 won).
      The 6 weeknight positions all lost (−0.319%), and so did the 5 that waited for the open (−0.368%). A guess,
      not measured here: the paying strays may build while the overnight venue that feeds Binance's index is shut
      (item "Binance stock perpetuals": Friday 20:00 ET to Sunday 20:00 ET).
    - **Funding on a thin leveraged perp can be large.** The worst position, an MSTU sale over the weekend of 11-13,
      lost $17.87, of which $11.60 was funding (MSTU's rates summed −2.39% over the hold).
  - **Ops (data.binance.vision):**
    - **1-minute klines carry every minute, traded or not.** All 670,654 decision minutes had a bar on both legs.
      A minute without trades repeats the last price with volume 0. The taker VWAP fill (NaN when nobody took that
      side) is what keeps a stale close from becoming a fill.
    - **Cost** (`lab/state/screens.jsonl`): the `klines` run fetched the 82 monthly kline and funding files of 11
      symbols in 7.1 s. The `sim` run parsed 41 symbol-months of 1-minute bars and computed the strays and the book
      in 6.0 s.
- **Dev screen, family E (a new sub-family), 2026-12-09 (strategy 62): the 1¢ tick floor on Kalshi's hourly crypto
  ladders (lead directive 6, item 4, kind other; E's revive test). FAIL: luck t 1.03 < 2.76; money pct_month 9.78 <
  20; one_bet pct_month_without_best 4.33 < 10 (stress passed), class `no_answer`. The floor's cent was there after
  costs, but within luck: three jumps decide its sign, and the floor was rarely offered until 12-06.**
  - **Run:** director, screen S = 45 (bar t ≥ 2.76; `screens/2026-12-09-kalshi-tick-floor/`). Frozen 01:43:39 UTC,
    verdict 02:15:38 UTC, no `--fix`.
  - **The rule:**
    - **Ladders:** the hourly "above $K" events of KXBTCD, KXETHD, KXSOLD, KXXRPD, KXDOGED, KXBNBD and KXHYPED, closing
      10-09..12-07. They are priced in whole cents (`linear_cent`), so a near-impossible side cannot trade below 1¢.
    - **Near-certain:** z = (±(x_t − ln K) − 0.001) ÷ (σ √(τ − 2/3)) ≥ 4, with x_t the Binance perp's log close and σ
      the larger of its 60- and 1,440-minute sd of 1-minute log returns.
    - **Entry:** at each minute 30 to 3 minutes before the close, the near-certain side with the smallest z offered at
      95-99¢, at the quote standing a minute later if still 95-99¢. 20 contracts, one position an event and side, held
      to settlement; $280 bank.
  - **Result:** 554 positions on 53 dates; 551 won and 3 flipped (0.54%, against a 1.03% break-even). +0.49¢ a contract
    after costs, +9.78% a month on $280 (+$27.38 a month), stress +0.68% (+$1.92 a month), t 1.03 by date. At the fill
    minute's midpoint +3.65¢ a contract; the half quote took 3.05¢ and the fee 0.11¢.
  - **Lessons:**
    - **Near-certain is not normal.** With σ the larger of the last hour's and the last day's, the perp still moved
      4σ or more toward a loss on 0.90% of positions within 3-30 minutes, against the normal law's 0.003%. All three
      flips were real moves across the strike (BTC on 11-05; BTC and XRP in one hour on 11-27), not the gap between the
      perp and CF Benchmarks' index. Price a near-certain side with fat tails (at least a Student t), or count on about
      1% of 4σ positions flipping.
    - **The floor's offers come and go.** A near-certain side was offered at 95-99¢ in 0.53% of near-certain minutes
      through 12-05, then in 15.93% on 12-06 and 19.58% on 12-07 (102 and 123 positions, mostly KXSOLD, KXHYPED and
      KXBNBD). A guess, not measured here: someone started resting 1-5¢ bids on the unlikely sides, or stopped taking
      them. A screen of a floor should report its offer rate by date, since the last days can carry half the
      positions (225 of 554 here, on 2 of 53 dates).
    - **The tape rarely confirms a floor fill.** 18.6% of the 554 fills had at least 20 same-side taker contracts at
      or under the fill price within 60 s (median 0); 427 of 981 signals were gone a minute later.
  - **Ops (Kalshi and the director's shell):**
    - **Cost** (`lab/state/screens.jsonl`): the `list` run read 420 series-day slices (9,436 hourly events, 1,736,576
      markets) in 479.7 s, the `candles` run 2,735 batch requests (196,923 strikes) in 688.0 s at 4 a second, 0
      failed, and the `sim` run with 554 trade-tape reads took 152.3 s.
    - **Waiting on a background run:** `timeout 590 tail -f <the task's output file>` blocks until the run prints its
      summary or the timeout ends, without polling. `--run` prints only when the script exits, so a progress count of
      the files under `logs/` is the only interim reading.
- **Dev screen, family Q (a fifth sub-family), 2026-12-09 (strategy 63): Kalshi's 15-minute coin race against a
  five-coin model from the Binance perps (lead directive 6, item 3b, kind (b)). FAIL: luck t -2.97 < 2.77; stress
  stress_pct_month -1032.78 <= 0; money pct_month -754.99 < 20; one_bet pct_month_without_best -824.35 < 10, class
  `costs`. The race is priced by someone who knows the five coins' joint law; only a small lag of the midpoint is
  left, and it costs more to reach than it pays.**
  - **Run:** director, screen S = 46 (bar t ≥ 2.77; `screens/2026-12-09-kalshi-15m-floor/`). Frozen 10:34:36 UTC,
    verdict 10:39:23 UTC, no `--fix`. The folder's name is from the first idea (below), dropped before the freeze.
  - **The rule:** on `KXCRYPTOLEAD15M` (of BTC, ETH, SOL, XRP and HYPE, the coin with the highest return between CF
    Benchmarks' 60-second averages before a 15-minute window's start and end pays $1), 1-5 minutes after the start, a
    Monte Carlo of the five final moves (the perps' moves since the start plus the 240-minute covariance of their
    1-minute returns, variance τ − 1/3 minutes); buy a side the model beat by ≥ 5¢ after the fee, at the next minute's
    quote if at most 1¢ worse; 20 contracts, one position a coin an event, $100 bank.
  - **Result:** 2,551 positions on 57 dates won 33.63% at a 35.14¢ mean fill (the model said 49.58%): −2.77¢ a
    contract after costs, −754.99% a month on $100 (−$754.99 a month). Before costs, at the fill minute's midpoint,
    +$896.40 (t 1.92 by date); the half quote took $1,623.40 and fees $647.67.
  - **Lessons:**
    - **No variance neglect on Kalshi's race.** At the first minute the midpoints matched the share won by coin
      within 0.65¢ (HYPE 30.83¢ against 31.48% won, ETH 14.20¢ against 13.89%), and over all coins and minutes they
      forecast better than the model (Brier t 3.88 by date). A new product is not a naive product: check a market's
      calibration by outcome type before assuming that its bettors price by name.
    - **Model edges against a calibrated market are mostly model error.** Positions the model rated 49.58% won
      33.63%; the larger the model's edge, the worse (15¢ or more: −7.75¢ a contract on 41).
    - **The quotes are wide.** The five asks summed to a mean $1.21 at the first minute (the midpoints $1.00): about
      4¢ of half quote a coin. The midpoint then drifted +1.43¢ toward the position in 3 minutes (t 3.88), the same
      lag as #58 on the hourly ladders (+1.81¢), and again too small for a taker.
    - **The first idea died on the probe, before any freeze.** Kalshi's 15-minute crypto up/down series (KXBTC15M,
      KXETH15M, KXSOL15M, KXXRP15M, KXDOGE15M, KXBNB15M, KXHYPE15M, KXZEC15M, KXNEAR15M; 6,360 settled markets each,
      closes 10-03..12-08) use `price_level_structure` `tapered_deci_cent`: 0.1¢ steps on 0-10¢ and 90-100¢. They
      have no 1¢ floor, so #62's revive cannot use them. Read the tick structure first.
  - **Ops (Kalshi and the director's shell):**
    - **Coverage:** the live route listed 15-minute markets from 10-03 while the historical cutoff stood at
      `market_settled_ts` 2026-10-10; this screen started at closes from 10-12 and every candle request answered.
      `probe_series.py` (all crypto series, settled counts a UTC day for 9 series) took 276.6 s. KXTON15M, KXADA15M,
      KXBCH15M and KXCRYPTOCOMP15M held 0 settled markets.
    - **numpy is not installed** in `.venv` (`requirements.txt`: certifi, tenacity). A 5-coin Monte Carlo of 4,000
      antithetic draws with unrolled Cholesky products ran 26,960 decisions inside the 106.1 s `sim` run.
    - **Cost** (`lab/state/screens.jsonl`): `klines` 28.1 s (45 archive files), `list` 14.4 s (57 day slices),
      `candles` 123.3 s (493 batch requests of up to 11 consecutive events, at most 55 tickers × 165 minutes, at 4 a
      second, 0 failed).
- **Dev screen, family F (a new sub-family), 2026-12-10, run 2026-12-16 (strategy 64): Kalshi's 15-minute "at least"
  windows on 19 non-crypto series, YES bought after two ties in a row (the rules' "no data" clause makes a tie pay YES).
  VOID: units 16 < 30, class `no_answer`. The references (Pyth's feeds) kept moving while CME was shut, so the clause
  almost never fixed an outcome.**
  - **Run:** director, screen S = 47 (bar t ≥ 2.78; `screens/2026-12-10-kalshi-15m-ties/`). Written 12-10, frozen
    12-16 01:23:29 UTC, verdict 01:24:56 UTC, no `--fix`.
  - **Result:** of 60,875 windows closing 10-11..12-09, 1.17% tied; 709 followed one tie, 19 followed two (Brent 4,
    AUD/USD 4, 2-year yield 6, others 5; WTI and natural gas 0), and 2 of the 19 tied. 19 positions on 16 dates made
    +7.79% a month on $100 (+$7.79 a month), t 0.39. The one-tie version (information): 702 positions, −$599.99,
    t −2.38 by date.
  - **Lessons:**
    - **Check that the settlement source stops before building on a closed market.** Kalshi's windows through CME's
      break settle on Pyth, whose publishers keep quoting; a schedule gap at the exchange is not a gap in the source.
      The counts of equal consecutive strikes (public at listing, no price needed) would have shown it in a probe:
      count ties from strikes alone before writing a rule that needs them.
    - **Two equal strikes are not a still market.** Of the one-tie version's positions, the window tied in 2.35%
      outside CME's closure (637) and 7.69% inside it (65).
  - **Cost** (`lab/state/screens.jsonl`): `list` 57.5 s (228 series-slices, 60,880 markets), `candles` 18.1 s (72 batch
    requests), `sim` 4.9 s.

- **E6, family Q, killed 2026-12-19 (strategy 68): the overnight stock "Up or Down" rule forward at the recorded ask,
  futility test verified at the day-14 checkpoint** (observer, `reports/observer-20261219-1758.md`).
  - 15 positions on 7 of 10 computed target days (12-07..12-18), all resolved, 2 won (SPX and SPY Down on 12-07).
    Net −$584.64 on the $500 bank (−116.93% in 14 days), stress −$596.34, fees $37.27; daily t −1.26. The optimistic
    projection (mean + 1.3 se = +$2.67 a day over 8 days left at 0.7 fill days) ends at −$569.69 against +$96.67.
  - Bought sides cost a mean 28.2¢ at the fill against the model's mean 37.4¢ (both from the rows); 2 of 15 won (13%).
    The model's Brier score was worse than the decision midpoint's on its own picks (+0.052, t 2.27).
  - **General lesson:** when a perp-lag model disagrees with an overnight binary quote by 8¢ or more, the quote was
    right more often than the model on these 15 forward picks, and screen 25's history edge (+25.2% a dollar) did not
    survive at the ask. Its September-November slice (−5.7% a dollar) was the better guide to the present: weigh the
    newest slice of a screen over its full-sample mean when the two disagree in sign.
  - The flow held (1.5 fills a day, 7 of 10 days), so the mechanism's number did not fire; the bets lost. Measurement
    #67 counted the same 15 fills on the same days, so the forward code and the frozen measurement agree.

- **Dev screen, family E (a new sub-family), 2026-12-20 (strategy 71): buy the soccer draw on Kalshi about an hour
  before kickoff. FAIL on all four gates (luck t -4.61 < 2.80; stress -81.99 <= 0; money -51.79 < 20; one_bet -54.13 <
  10), class `costs`. Kalshi's Tie midpoint was fair, with no "fear of the draw".**
  - **Run:** director, screen S = 50 (`screens/2026-12-20-kalshi-soccer-draw/`). Frozen 13:36 UTC, verdict 14:33 UTC,
    no `--fix`.
  - **Result:** 12,051 positions on 236 dates won 25.259% at a 25.688¢ mean fill: −$4,271.03, −6.56% a dollar. At the
    fill minute's midpoint +0.193¢ a contract (t 0.49). Over 14,642 quoted games the draw rate minus the Tie midpoint
    was +0.085¢ (t 0.24), within ±0.42¢ in every 5¢ band from 10¢ to 35¢.
  - **Lesson:** a bias reported in bookmaker odds (Lezana 2026, EPL) need not exist on Kalshi, whose market makers
    price soccer like the sharp books; on Kalshi a pre-game taker pays about 2¢ a contract (half quote 0.62¢, fee
    1.35¢ at 25.7¢), so a draw bias would need about 2¢ at the midpoint before a screen could pass.

- **Dev screen, family E (a new sub-family), 2026-12-20 (strategy 72): buy the under on Kalshi's game totals about an
  hour before the start. FAIL on all four gates (luck t -4.48 < 2.81; stress -372.76 <= 0; money -265.58 < 20; one_bet
  -285.70 < 10), class `no_signal`. Kalshi's midpoint on the line nearest even was fair, with no preference for the over.**
  - **Run:** director, screen S = 51 (`screens/2026-12-20-kalshi-totals-under/`). Frozen 20:46 UTC, verdict 21:06 UTC,
    no `--fix`.
  - **Result:** 7,007 positions on 53 dates (10-27..12-18, 117 series in six sports) won 49.508% at a 50.439¢ mean
    fill: −$3,468.34, −4.74% a dollar. At the fill minute's midpoint −0.041¢ a contract (t −0.07). The over at its ask
    on the same positions lost −2.39¢ (t −4.03). Over 8,943 quoted lines the under's win rate minus its midpoint was
    +0.368¢ (t 0.70); by sport −2.51¢ (NHL) to +1.18¢ (other basketball), no t above 1.
  - **Lesson:** at 50¢ Kalshi's taker fee is at its largest (1.75¢ a contract for 20), so with a 0.9¢ half quote a
    near-even line needs about 2.6¢ of bias at the midpoint; a bias reported in sportsbook totals twenty years ago
    (Paul and Weinbach) is not in Kalshi's 2026 quotes. Kalshi's sports midpoints have now been fair in eight tests.
  - **Ops (listing fields):** whole-game total series (`KX<LEAGUE>TOTAL`, YES = "Over X", strikes 1 goal, 2 NBA points,
    3-5 college points apart) list about 200 events a day across 117 series with ≥ 20 settled live-route events in
    10-25..12-19; the occurrence time is about the start + 4 h in soccer and + 2.7-3.1 h in basketball, hockey and
    football; events open a median 9-172 h before it. Inside a totals ladder a passed strike closes early, so a close
    filter selects on the score. 119,013 markets' 1-minute candles took 2,750 batch requests (about 18 minutes at 3.5 a
    second, windows of 183 minutes, 54 tickers a request).

- **Dev screen, family V, 2026-12-21 (strategy 73): buy the NO of Kalshi's favoured high-temperature bracket at 14:00
  local. FAIL on all four gates (luck t -2.22 < 2.82; stress -25.12 <= 0; money -17.82 < 20; one_bet -20.30 < 10),
  class `no_signal`. At an hour the market has not decided, the favourite was not overconfident.**
  - **Run:** director, screen S = 52 (`screens/2026-12-21-kalshi-temp-noon/`). Frozen 02:23 UTC by a run that stopped
    during `candles` and wrote no report; this run (08:57 UTC) ran the last two `candles` passes, `sim` and the verdict
    (09:30 UTC). No `--fix`.
  - **Result:** 708 positions on 334 dates (2025-01..2026-04) won 11.582% at a 13.367¢ mean NO fill: −$906.56,
    −18.1% a dollar, −$57.01 a month on $320. At the fill minute's midpoint −0.456¢ a contract (t −0.40). Over 837
    quoted 70-96¢ favourites the win rate minus the decision midpoint was +1.472¢ (t 1.28); NOs at 4-10¢ won 2.9% at
    6.7¢.
  - **Lesson:** a calibration slope fitted on trade prices (Le 2026: 0.87 at 6-12 h for Kalshi weather) did not carry
    over to Kalshi's quoted midpoints at 14:00 local, as #70 had already shown for the steeper slopes near the close.
    Trade prices bounce between bid and ask, which flattens a fitted slope; read a published miscalibration from trade
    prices as an upper bound on what the quotes hold.
  - **Ops:** 4,562 events × about 6 markets of 1-minute candles over a 6-hour window took eight `candles` passes of up to
    17 minutes on the historical route (about 600 events a pass once the pace settled). A run that freezes a screen this
    size should expect about 2 hours of downloads before `sim`.
- **Dev screen, family E (a new sub-family), 2026-12-29 (strategy 74): touch pricing on Polymarket's weekly stock
  "hit" ladders against a barrier model. FAIL on all four gates (luck t -6.88 < 2.82; stress -268.44 <= 0; money
  -244.71 < 20; one_bet -264.71 < 10), class `no_signal`. The model over-estimated touches; the market was nearer.**
  - **Run:** director, screen S = 53 (`screens/2026-12-29-pm-stock-touch/`), on the lab's `pm-stock-hit` book record.
    Frozen 05:20:53 UTC; the whole run (downloads, `sim`, verdict) took about 2 minutes. One `--fix` after the verdict
    that only added `probe_summary.py` ("Addition, no bug:").
  - **Result:** 166 positions in 64 stock-week events (20 equity tickers, weeks 11-30..12-21): −$971.94 on $1,439.94
    staked, −$921.96 before fees. YES buys won 18 of 157 at a 14.5¢ mean fill where the model said 41.2% and the
    decision midpoint 22.1¢. Where the model agreed with the midpoint within 8¢, YES finished 2.88¢ below the
    midpoint (1,670 market-days; rows share the week's moves).
  - **Lesson:** a reflection-principle touch probability from 20 daily close-to-close returns over-states weekly
    touches of regular-hours 1-minute highs and lows: close-to-close returns carry the overnight gaps, and the
    trailing 20 days were stormier than these weeks. The midpoint sat nearer a close-beyond model (8.57¢ against
    9.03¢). The bias the screen did show (YES dear) is E's long-shot finding, under a taker's half quote plus fee.
  - **Ops:** the stock ladders settle on Pyth's 1-minute candles in regular hours only (9:30-16:00 ET; pre- and
    after-market do not count). Commodity and FX ladders (NG, WTI, XAUUSD, XAGUSD, DXY) settle on futures or spot
    sessions. Yahoo's chart API serves 5-minute regular-hours bars for 60 days (1,213 bars for every ticker in
    12-03..12-24). Gamma `/events/<id>` gives each market's `closed` and `outcomePrices` in one call per event. The
    game record `lab/gamedata/` stopped on 2026-12-10 06:56 UTC.

## Method rules that worked (reuse them)

1. **Pre-register before looking.** Write the protocol file (hypothesis, metric, bar, control, hold-out, stop rule) before any result exists. Never loosen a bar after seeing numbers. If a near-miss deserves a look, write a new one-hypothesis protocol and spend the hold-out on it once.
2. **Always use a control.** A coin-flip-direction placebo through the same machinery, or same-coin random timing for events. "Beats placebo" means there is a signal; "beats costs" means there is money. They are different questions.
3. **Lock a hold-out and look at it once.** The last 6 months stayed untouched through 3 rounds. It caught the delisting pattern flipping.
4. **Multiple testing.** Among N zero-edge tries the best t is about √(2 ln N): 1.9 for 6 tries, 3.1 for 126, 3.8 for 1,300. Better: calibrate the bar with the identical search on placebos.
5. **Power math decides feasibility up front.**
   - Months needed for t = 2 at 80% power ≈ 97 / (annual Sharpe)². Sharpe 1 needs 8 years, Sharpe 3 needs 11 months.
   - Per-event: n ≈ (2.84 · sd / edge)².
   - Count independent units (days, events), not bets: same-day bets share one market move.
6. **Costs first.** Fees, spread, slippage, funding and tax sink most small edges. Model them before the signal.
7. **LLM memory contaminates backtests.** An LLM judging pre-cutoff data (cutoff June 2026) has seen the outcomes. Test LLM judgment only forward, or on post-cutoff data with no web search that leaks results.
8. **Execution must match the backtest.** A silent clamp, a different universe, or late entries change the strategy. Audit live against the rules.
9. **Don't tune on days of live data.** Fix bugs and execution mismatches; leave parameters alone.
10. **Survivorship.** Today's liquid coins, and delisted perps missing from the API, bias results. State the direction of the bias.
11. **80/20.** The fastest honest answer came from cheap, cached, compute-only tests (minutes, zero tokens), not from live loops or agent swarms.
12. **Filter only on what was known at entry.** Final volume, final liquidity and "resolved cleanly" all look ahead. Upsets attract volume, so a final-volume filter over-samples upsets and makes favourites look worse (item 11). A bias called "conservative" protects only one verdict, so say which one.
13. **The harness freezes, the harness judges** (2026-12-01). The model writes the protocol, the gates and the code. A harness command commits them before any data run, refuses changed files, and turns the numbers into the verdict by the frozen gates. A model that reads its own numbers and names the verdict drifts: 14 of 43 labels did not match their primary records.
14. **A quote, not a midpoint** (2026-12-01). On thin books, price every fill from a recorded ask or bid with its size, decided on one snapshot and filled on the next. Ten screens found a gain at the midpoint that was gone at the ask. History rarely holds quotes, so record them forward before an idea needs them.
15. **Power sets the stage length, and a date ends rule changes** (2026-12-01). Units needed = ((bar + 0.84) × sd ÷ mean)² at stress costs; an idea that cannot reach that in 180 days is not registered. When rules change after results, write down the date on which the answer under the new rules is recorded, and loosen nothing after it.
16. **Wait for the sister screen** (2026-12-10, observer). Do not register a forward test while a screen of the same rule on another venue is still running: E7 was registered 68 minutes before #48 (the same rule on Kalshi) returned FAIL, and E7 died on day 1.2.
17. **A `--fix` line names a bug** (2026-12-10, observer). Five post-verdict exploration scripts were logged as fixes. Put exploration after a verdict in a `notes-` folder that reads the screen's `work/` files; every `--fix` reason must name the bug it fixes.
    - **Probes added after the freeze are additions, not fixes** (2026-12-25, observer's 12-25 review). `screens/2026-12-20-kalshi-temp-decided` logged `probe_routes.py` (HTTP status and listing counts, no price) as two `--fix` lines at 07:16:08 and 07:16:48 that name no bug. The harness refuses a run while an unfrozen `*.py` sits in a frozen folder, so `--fix` is the only way to add one there. Two rules: (a) put a coverage probe needed after the freeze in a `notes-` folder of its own, which needs no fix line; (b) if it must sit in the screen folder, the `--fix` reason starts with "Addition, no bug:", then names the file and what it reads ("counts only, no price"). An edit to a frozen script is still a fix and names its bug.

## Ops and cost rules (GitHub Actions, Mac, Claude Code)

- **The director's shell refuses some commands without approval** (2026-12-07): shell variables (`$x`, loops over
  them), `pkill`, `python -c`, `cp`, and a `;` or other shell character inside an argument (it reads as a second
  command). Put any loop or copy in a `probe*.py` or notes script run through `--run`. Keep reasons passed as
  arguments to plain words and commas. A background scan cannot be stopped early, so give every scan its own
  deadline under 20 minutes.
- **GitHub's hourly cron is not hourly.** The v1 workflow (`17 * * * *`) actually started 3-5 times a day, with gaps of 4-10 hours (Nov 1-18, 2026). Design every scheduled job to catch up from point-in-time history, not to rely on a tick at a given hour.
- **What GitHub's US runners can reach** (probe 2026-11-18): OKX, Gate, Hyperliquid, dYdX, Kraken, Deribit, Polymarket gamma and CLOB, Kalshi, Yahoo chart API, Stooq, CoinGecko, DefiLlama, ntfy, and Binance's `data-api.binance.vision` and `data.binance.vision`. Blocked: Binance `api` and `fapi` (451), Bybit (403).
- **Correction 2026-11-29: Kalshi is not US-only.** Since October 2025 it has accepted traders from more than 140 countries in one shared pool. Its member agreement restricts 38, among them Canada, France, Poland, Russia, Singapore, Taiwan, Thailand, the UK and Venezuela (cointelegraph.com, Kalshi $300M raise; news.kalshi.com, "$5 billion valuation amid international expansion"). Whether Daniel's country is open is not checked. E3 was stopped on the US-only belief (map, 11-22). On 2026-11-30 Daniel added Kalshi to the charter's venue list, so a Kalshi leg now passes the venue condition.
- **Experiments that call the model (`--needs-llm`), learned building E4 (2026-12-03):**
  - From a role's sandbox, `--test E<n> --needs-llm` reaches the Claude CLI, but the call fails with "Not logged in"
    at $0, probably because the role's environment holds no login token to pass on.
    - A registered experiment's tick keeps the token if the tick has one (`lab/tick.py` `clean_env(keep_llm)`). E4's
      first live tick is the first check of that.
    - Check the model-free code with a dry run that stubs the forecast.
  - The lab installs the CLI only for roles (`claude_bin`), and roles run after experiments in a tick. So an
    experiment installs it itself when it is missing on a runner (E4's `ensure_cli`). For an interactive session: call
    `claude_bin()` before `tick_experiments` when a live experiment has `needs_llm`.
- **Gamma `/markets` with `closed=true` and a start-date window** answered HTTP 500 on 2026-12-03, every time, while
  `closed=false` with the same window worked (`screens/2026-12-03-notes-map-review/check_filter.py`).
  - A weekday's new markets numbered about 18,300 (24 hours to 12-03 14:00), 7,600 of them Yes/No. Most of these
    were sports.
- **Gamma `/markets?slug=<slug>` answers nothing for a closed market** unless `closed=true` is passed (director,
  2026-12-05, `screens/2026-12-05-notes-e7-build/probe_gamma.py`, 8 finished games). With it, a game's moneyline
  answers with `conditionId` and `closedTime`, and the CLOB's `/markets/<conditionId>` with the `winner` flags.
  - US games' results were published (`closedTime`) 15-28 minutes after the game record first saw the game end, and
    2-3 hours after it for two college basketball games.
- **The game record** (`lab/gamedata/`, Worker `lab-gamerec`, from 2026-12-04 21:00 UTC; same probes, format only):
  - one snapshot a minute while games are on: score, period, clock left, live and ended flags, and the best 10 levels
    of the first outcome's book;
  - rows carry the state's update time (`state_upd`) only from 2026-12-05 03:10 UTC; earlier states were up to 300 s
    stale;
  - after the fix, a live state was 22-36 s old at the median and 96-97 s at the 90th percentile;
  - college football clocks still jump back at times.
  - It reaches the repository only through the lead's pushes until `GAMEREC_KEY` is a GitHub secret.
  - **How a game leaves the record** (director, 2026-12-06, `screens/2026-12-06-pm-post-whistle/probe_ends.py`,
    counts only). Sample: 1,419 snapshots from 12-04 20:55 to 12-06 06:56 UTC, with 179 games (140 of them college
    basketball), 176 of which ended.
    - Every ended game stays for 15 more snapshots (at most 16), then drops out.
    - The first ended row's period was `FT` in 159 games, `Q4` in 11, `End Q4` in 4 and `OT` in 2. The ended flag went
      back to false in 4 games.
    - After the end the book is one-sided: 2,642 of 2,649 rows held bids only or asks only. Between the buzzer state
      (`End …`) and the ended flag, 12 of 162 rows had both sides.
    - So a rule that buys a decided winner after the whistle most likely has nothing to fill: with one side, one team
      cannot be bought at all, and a winner left on offer would be taken at once. The probe read no prices, so this is
      a reading, not a measurement. #33 saw the same after weather reports: from the first minute, NO traded at
      99.8-99.9¢.
- **ESPN's public site API gives past games' clocks** (director, 2026-12-05,
  `screens/2026-12-05-notes-map-review/probe_espn.py`, shape only): `site.api.espn.com/apis/site/v2/sports/<sport>/
  <league>/scoreboard?dates=YYYYMMDD` and `.../summary?event=<id>` answer keyless from a runner.
  - Every play carries `wallclock` (UTC), `period`, `clock` and `homeScore`/`awayScore`: all plays of 2 games each in the
    NBA, men's college basketball, the NFL and college football. Football keeps its plays under `drives.previous[].plays`.
  - Last-period plays were a median 3-5 s apart in basketball (at most about 200-230 s) and 41-45 s in football.
  - The default scoreboard lists only featured college games (6 men's basketball games and 1 football game on the
    dates tried); a full slate needs a `groups` filter. The NHL scoreboard returned no events for 2026-11-20 (not
    checked further).
  - With Kalshi's 1-minute bid/ask candles of settled games, this makes an in-game rule replayable at the recorded ask.
  - (director, 2026-12-05, `screens/2026-12-05-kalshi-late-leader/probe_*.py`, coverage only) **For a screen:**
    - **The NHL's clock counts up:** `clock.displayValue` is the time elapsed in the period (`19:47`, `20:00` at its
      end; `3:30` for an overtime goal at 3:30); basketball and football show the time left (`M:SS`, or seconds with a
      decimal in basketball's last minute). `clock.value` was null in every summary looked at.
    - The scoreboard refuses date ranges (`dates=20261101-20261107`: HTTP 400) and a comma list of `groups` (400): one
      request per date and group. College football needs `groups=80` (FBS) and `81` (FCS); men's college basketball
      `groups=50`. `limit=300` answers.
    - **Matching Kalshi games by names** (normalized labels against ESPN's location, names and abbreviation, the
      ticker's date): 349 of 355 games on 8 dates; misses were names like "University at Albany" against "UAlbany".
    - 43 of 44 summaries carried a wall clock on every play (`wallclockAvailable` true); one small-college game had no
      plays. Kalshi closed its game markets a median 88 s after ESPN's last play (−128 s to +768 s over 43 games).
      Plays' wall clocks step back a few times a game (up to 12 in 525 NBA plays): use the running maximum.
    - **Cost:** one summary a game at the lab's default 0.4 requests a second (ESPN publishes no limit), so about 2.4
      hours for 3,400 games; split the download over several 17-minute runs.
  - **Kalshi's routes and daily-high close times** (director, 2026-12-20, `screens/2026-12-20-kalshi-temp-decided/`):
    - `/historical/cutoff` said 2026-10-24 for settled markets on 12-20, so the historical route moves forward.
      `/historical/markets?series_ticker=` lists every settled market before it, with `result` and
      `settlement_value_dollars`, back to 2021-08 for New York and Chicago and 2023-05 for Austin and Miami.
    - `/historical/markets/{ticker}/candlesticks?period_interval=1` answers about 0.3 s a request. It gives 404 for
      markets settled after the cutoff, and its candles carry `yes_bid.close` without a `_dollars` field.
    - The batch route `/markets/candlesticks` refuses a request over 10,000 ticker-minutes. A 6-hour window
      (364 minutes) fits 4 events of 6 markets, not 9.
    - **Close times:** every one of the 24 daily-high series has closed at minute :59 (a minute before the hour)
      since the 12-11 measured date. Seven older series (Austin, Chicago, Denver, Los Angeles, Miami, New York,
      Philadelphia) also closed at :59 until about mid-August 2026. A rule that needs closes on the hour drops them.
    - At 21:00 local, favourites bid at 99¢ won 2,619 of 2,619 (#70): these markets are decided by then.
  - **Kalshi's soccer game markets** (director, 2026-12-20, `screens/2026-12-20-kalshi-soccer-draw/`):
    - 142 Sports series ending in GAME have rules text naming a soccer game, with 21,518 settled three-way events
      (two teams and one "Tie" market) from 2025-04 to 2026-12. About 1,800-2,900 a month from 2026-08. eSoccer
      (`KXESOCCERGAME`, about 119,000 markets) is FIFA video-game matches; the World Cup and Club World Cup series
      (`KXFIFAGAME`, `KXCLUBWCGAME`) do not say "soccer" in their rules text.
    - The rules settle on 90 minutes plus stoppage time ("does not include extra time or penalties"), so a cup draw pays
      the Tie.
    - `occurrence_datetime` is about kickoff + 2.8-3 hours: the Tie market closed a median 0.75-1.1 hours before it
      in every large series. Of 23,910 settled events that the two routes listed, 6,653 had no occurrence or open
      time, and every event with both fell on 2026-04-19 or later.
    - 14,798 Tie markets' 1-minute candles (6 hours before an hour before kickoff) downloaded in four 17-minute runs
      at 3.5 requests a second: the live batch route for markets after the cutoff (769 batches), one request a market
      on the historical route; 0 failed, 11 empty.
    - Pre-game Tie quotes: 14,642 of 14,798 were two-sided and ≤ 4¢ wide an hour before kickoff. The half quote at the
      fill averaged about 0.62¢ and the fee about 1.35¢ a contract at 25.7¢ (#71).
  - **Kalshi's live route lists settled markets only from its historical cutoff** (2026-10-06 on 12-05;
    `/historical/cutoff`); older games are under `/historical/markets`. Asked for closes 09-01..12-04, it returned
    3,531 games of five game series (NBA 392, NHL 459, NFL 133, college football 1,046, men's college basketball
    1,501), two markets each; 3,359 of them closed 10-06..12-04, and 3,208 of those matched an ESPN game by names
    (screen 32's `list`: 146 had no name match, 5 were not completed on ESPN).
    - **A market can close before its game starts:** the markets of 25 college football games starting 10-17 or 10-18
      UTC closed on 10-06 (24 between 01:27 and 01:31 UTC, one at 20:14), so the candle request's window (from 30 minutes after the
      start) ended before it began and Kalshi answered HTTP 400 "end_ts must be after start_ts". Such games have no quotes to read; screen 32's fix
      (commit ddc3490) records them as empty instead of failed downloads.
- **Mac fetcher** (since 2026-11-29, `lab/macfetch.py`): Binance and Bybit public data from Daniel's Mac, which answer it with HTTP 200 (Ukrainian IP). The director adds requests to `lab/macfetch.json`; screens read `lab/macdata/` with `lab/mac.py`.
  - Forward only, every 30 minutes while the Mac is awake, with gaps while it sleeps.
  - Binance options (`eapi`): REQUEST_WEIGHT 400 a minute per IP. `/eapi/v1/mark` (implied vols and greeks) and `/eapi/v1/ticker` (bid, ask, index) each return about 1,600 options; one gzipped hourly snapshot of each was 74 KB on 2026-11-28, so about 3.5 MB a day in git.
  - **Correction 2026-11-22:** Polymarket's `data-api` and `lb-api` 410s were not a block. Polymarket retired Data API v1, and every v1 route answers 410 from anywhere. **Data API v2** (`https://data-api.polymarket.com/v2/...`: `trades`, `activity`, `positions`, `leaderboard`, `prices-history`, `user-pnl`) answers keyless with HTTP 200 from a US runner (`probe` workflow, run 45074185082) and from the Mac. Full trade tapes with wallet addresses go back to each market's creation. Goldsky's public subgraphs still answered 429 (2026-11-18).
  - **Data API v2 trade tapes** (director, 2026-11-23, `screens/2026-11-23-weather-maker/probe*.py`):
    - **Rate limit:** `/v2/trades` is published at 300 requests per 10 s, and all v2 endpoints at 800 per 10 s
      (docs.polymarket.com, quickstart/introduction/rate-limits).
      - At 40/s and 25/s a runner drew HTTP 429s; 12/s drew none.
      - A failed fetch must not be cached, so a rerun fills it.
    - **No time filter by condition:** `start` and `end` do not filter a `condition=` query. Fetch the whole tape,
      newest first, by `next_cursor`.
    - **Taker rows:** `taker_only=true` gives one row per taker transaction. `side` is the taker's side, and `price` is
      the size-weighted average of the maker prices it hit (probe 3). It is not a price level.
    - **Maker rows:** `taker_only=false` adds every maker fill, at its own price.
      - The taker row is the one that matches the taker tape (same transaction hash, wallet, token and side).
      - A mint or merge match shows its maker in the other token, at 1 − p.
      - These maker rows make honest trade-through fills possible on Polymarket.
    - **Cost:** 11,386 weather buckets, both tapes each, took about 28 minutes in three passes.
    - **By wallet** (director, 2026-11-26, `screens/2026-11-26-wallet-follow-fast/probe.py`):
      - `/v2/trades?user=<wallet>&taker_only=true&side=BUY&start=<epoch>&end=<epoch>` does filter by time, unlike
        `condition=` queries. `start_ts`/`end_ts` and `after`/`before` are ignored. Pages hold 1,000 rows.
      - The global tape ran 4-14 seconds behind live, so a follower polling it sees a fill within about a minute.
      - Cost: 2,000 wallets' 55-day buy records took about 7 minutes at 18/s with no failures, and 100 wallets'
        46-day records under a minute.
    - **The global tape** (director, 2026-11-27, `screens/2026-11-27-fresh-wallets/probe*.py`, `screen.py`):
      - `/v2/trades?taker_only=true&side=BUY&filterType=CASH&filterAmount=1000&limit=1000` returns only trades of at
        least that many dollars (price × size), newest first. `min_amount`, `min_size` and `min_cash` are ignored.
      - `start` and `end` do not filter the global tape. The `next_cursor` is signed (it encodes time and sequence), so
        it cannot be forged to jump back; walk it page by page.
      - On 11-27 it ended after 529 pages (528,144 rows of ≥ $1,000), at 09-30 23:00 UTC. Whether that is a time or a
        row limit is unknown; plan for about 58 days.
      - Volume: about 7,400 taker buys ≥ $1,000 a day from about 1,600 wallets. The walk ran at about 28 pages a minute.
      - `user=<wallet>&taker_only=false&end=<t>` returns the wallet's maker and taker trades before t, newest first:
        one request tells a wallet's age at a trade. 3,319 such requests took about 2 minutes at 18/s.
      - Gamma facts for 41,636 markets (50 condition ids a request) took about 4 minutes at 4/s, with no failures.
    - **CLOB windows at scale:** 104,801 `/prices-history` windows (12 minutes at `fidelity=1`) took about 30 minutes at
      60/s with 48 threads, with no failures.
    - **Gamma `condition_ids`:** repeated parameters, 100 a request. 48,939 markets took about 2 minutes at 4/s.
    - **Bulky screen downloads** (tens of MB of token and condition ids) can go to the git-ignored `logs/` folder. The
      screen folder then keeps only what proves the order and the result: the sample, the selection with its logged
      hash, results and compact units. If a run is cut, the next run downloads again.
    - **Weather market settings:** tick 0.001 near the extremes, `rewardsMinSize` 100, `rewardsMaxSpread` 4.5¢, and
      `feeSchedule.takerOnly` true (makers pay nothing).
  - **A lead for wallet-level data** (director probe 2026-11-22, `screens/2026-11-22-kalshi-maker/polygon_probe.py`): `polygon-bor-rpc.publicnode.com` answers `eth_getLogs` keyless from a runner over a 500-block span (about 17 minutes).
    - `polygon-rpc.com` answers 401, `polygon.drpc.org` 400 at 500 blocks, and `1rpc.io/matic` caps the range at 50 blocks.
    - Polymarket's original CTF Exchange (`0x4bFb…982E`) emitted only 64 logs in those 500 blocks, far fewer than Polymarket's trade count. Its current exchange contracts and event signatures still need identifying before family L can be designed.
- **API behaviours the lab depends on** (director probes 2026-11-18, `screens/2026-11-18-director-dev/`):
  - **OKX:** `history-candles` includes the running day with `confirm=0`. Settled funding events show up in `funding-rate-history` within the hour. Some coins settle funding hourly or every 4 h.
  - **Polymarket gamma pages:** `/markets` pages hold at most 100 rows. Without a volume filter, deep offsets answer 422 (thousands of 5- and 15-minute markets share end minutes). With `volume_num_min` set, offsets work.
  - **Polymarket gamma row cap** (director probe 2026-11-19, `screens/2026-11-19-endgame-history/probe.py`): one query returns at most 2,100 rows. Offset 2,100 answers 422, with or without `volume_num_min`. List long windows in time slices and split any slice that fills 2,100 rows.
    - About 2,700-6,800 markets a day close with final volume ≥ $1,000 (Oct-Nov 2026): roughly half sports, a third crypto up/down series, and about 10% weather.
  - **Polymarket price history:** `clob /prices-history` is the **book midpoint**, sampled every minute while a book exists (bid 0.47 / ask 0.48 shows 0.475). With no bids it shows ask ÷ 2.
    - Closed markets keep it at `fidelity=1` and `fidelity=10`, so point-in-time midpoints can be replayed. Spreads and depth cannot.
    - **Gone since 2026-12-11** (director, 2026-12-18): CLOB `GET /prices-history` and `POST /batch-prices-history` answer **410 Gone** (Polymarket changelog, docs.polymarket.com/changelog/predictions). Use Data API v2 `https://data-api.polymarket.com/v2/prices-history`: `token_id` plus `as_of=<unix s>` returns `{"data": [{"timestamp", "price", "resolution_seconds"}], "pagination"}`, one point, the last at or before `as_of` (`screens/2026-12-18-notes-drift-fetch/`). The changelog also lists `interval`, `start`/`end`, `bucket_seconds` and a cursor. Any older script that calls the CLOB route now fails every fetch; check its failure count before trusting a result.
    - It answers about 13 requests a second per process when latency-bound. Budget about 4 minutes per 3,000 markets with 12 threads.
    - Four or five processes in parallel drew HTTP 429 on 1-3% of requests, even after 3 retries. Use one or two processes and rerun to fill gaps.
    - (director probe 2026-11-21, `screens/2026-11-21-weather-forecast/onesided_probe.py`, 36 live books) **History cannot flag thin books.**
      - The YES and NO tokens' history points are exact complements even when the book is one-sided: no bids and an ask of 0.001 showed 0.0005 and 0.9995.
      - In books wider than 10¢, the history point sometimes sat 5-11¢ from the live midpoint, for example bid 0.30 and ask 0.50 shown as 0.51. That fits Polymarket's display rule of showing the last trade when the spread exceeds 10¢. This is not confirmed.
      - So a midpoint replay cannot drop one-sided or wide books, and on those books the history price need not be a price anyone could trade at. E2's dev-dead verdict (#16) carries this caveat, on top of its look-ahead volume filter.
  - **Deribit history** (director probe 2026-11-19, `screens/2026-11-19-vrp-probe/`): `history.deribit.com/api/v2/public/get_last_trades_by_currency_and_time` answers from a runner.
    - It returns trades of expired options, including the 1-day dailies, with `iv`, `mark_price` and `index_price` on every trade.
    - BTC had 381 option trades in one hour (2026-10-20 08:00-09:00 UTC), 157 of them in the next-day expiry. `www.deribit.com` gives hourly DVOL.
    - That hour, the 1-day at-the-money IV was about 27-28% against DVOL's 38%.
  - **Open-Meteo** (director probe 2026-11-19, `screens/2026-11-19-weather-probe/`):
    - `previous-runs-api.open-meteo.com/v1/forecast` answers keyless from a runner with `temperature_2m_previous_day1` and `_day2`, the forecasts made 1 and 2 days earlier. That gives point-in-time weather forecasts for replays.
    - `ensemble-api.open-meteo.com` serves 51 ECMWF members, live only.
    - The free tier allows 600 calls a minute and 10,000 a day.
    - (director, 2026-11-21, `screens/2026-11-21-weather-forecast/`) **Single Runs API** (`single-runs-api.open-meteo.com/v1/forecast?run=YYYY-MM-DDT00:00`) returns one model run by its initialisation time, keyless, but slowly: about 25-30 city-runs a minute, whether a request carries 1 location or 48. Too slow for a backfill of thousands; fine for a few requests a day.
    - **Previous Runs API** returns a 75-day hourly window for one city in one fast request. `temperature_2m_previous_dayN` at valid hour H is the value predicted N × 24 h before H. On 2,185 city-days its ECMWF values agreed with the exact 00 UTC runs to 0.66 °C RMS.
  - **Polymarket daily-temperature events** (director, 2026-11-21): `gamma /events?tag_slug=highest-temperature&closed=true&end_date_min=…&end_date_max=…` lists every city's event for one end day (about 49 a day in Oct-Nov 2026), with all bucket markets inside.
    - The events for target date D end at D 12:00 UTC but trade until the local day is over, and close 0-6 h after it.
    - Live books on 11-21 had a median spread of 4¢ at 15-70¢ midpoints, 3¢ at 5-15¢ and under 1¢ below 5¢. The ask depth within 1¢ of the best ask was about $16 at 15-40¢ and $49 at 40-70¢.
  - **Polymarket crypto "hit" ladders** (director, 2026-12-09, `screens/2026-12-09-notes-screen47-survey/probe_pm_hits.py`,
    listing fields only): `gamma /events?tag_slug=crypto-prices&closed=true&end_date_min&end_date_max` in 1-day windows,
    with three `exclude_tag_id` parameters written into the URL by hand (`lab/common.py` `get` does not repeat a
    parameter). 2025-01-01..2026-12-09 took 406 s.
    - Titles: "What price will Bitcoin hit on December 8?" (daily), "… hit December 1-7?" (weekly), "… hit in
      December?" (monthly). Each strike is a one-touch market labelled like "↑ 69,000" or "↓ 60,000".
    - Daily: 1,088 events (Bitcoin 275, Ethereum, Solana and XRP 271 each), regular from 2026-03 (about 116-124 a
      month), 10, 14 or 16 markets each. A day runs 05:00 to 05:00 UTC (04:00 in summer time), the ET calendar day.
      Weekly: 297 events since 2025-07, mostly 14 markets. Monthly: 163 since 2025-01, with up to 12 coins.
    - Tick 0.001, minimum order 5 shares; older markets show `feesEnabled` false and no `feeSchedule`.
    - History is the CLOB's 1-minute midpoint only (no book), so `lab/director.md` ("never the midpoint") rules a
      screen on it out. A test needs a recorder set (a Mac session).
  - **Kalshi quarterly report ladders** (director, 2026-12-16, `screens/2026-12-16-notes-screen48-survey/
    probe_earnings.py`, listing fields only): `KX<TICKER>EPS` (GAAP diluted EPS) and `KX<TICKER>REV` (total revenue)
    for Oracle, Costco, Broadcom, Adobe, Salesforce and Marvell, frequency `quarterly`, one settled event each
    (closes 12-01..12-14), 9-21 "above $X" strikes an event; the rules name no consensus. All other series with
    "earnings" in the title are mention markets (`KXEARNINGSMENTION*`, `KXMENTIONEARN*`, 1-8 settled events each).
    The `/series` walk plus both settled routes for about 500 matching series took 5.2 minutes at 3.5 a second.
  - **Kalshi one-touch series** (director, 2026-12-09, `screens/2026-12-09-notes-screen47-survey/`, `probe_barrier.py` and `probe_table.py`): 203
    series in Crypto, Financials, Commodities and Economics carry MAX or MIN in their tickers, and none has 15 settled
    events. The most are the monthly crypto pairs (`KXBTCMAXMON`, `KXBTCMINMON` and the same for ETH, SOL, XRP,
    DOGE, ZEC, HYPE and BNB): 8-12 events each from 2026-01..04, 8 strikes an event, resolved on CF Benchmarks' index.
    Weekly and daily ones (`KXBTCMAXW`, `KXBTCMAXD`) have fewer than 6. The coins move together, so the
    independent unit is the month: about 11 so far.
    - "Lowest temperature" events appeared around 11-20.
    - Midpoints one day ahead were calibrated within about 1¢ in every price band, and sharper than a calibrated ECMWF forecast (strategies #18, #19).
  - **Kalshi public API** (director probe 2026-11-21, `screens/2026-11-21-kalshi-probe/probe.py`), keyless from a runner at `api.elections.kalshi.com/trade-api/v2`:
    - `/markets?series_ticker=…&status=settled` lists settled markets with their result. Series seen: `KXNBAGAME`, `KXNFLGAME`, `KXHIGHNY` (NYC daily high, 2 °F buckets), `KXFED`.
    - `/markets/trades?ticker=…&limit=1000&cursor=…` returns every trade, newest first: `yes_price_dollars`, `no_price_dollars`, `count_fp`, `created_time`, and the taker's side (`taker_side`, `taker_book_side`).
      - An NBA game market had 4,316 trades over 3.5 days.
      - An NFL game had more than 20,000 in its last 15 minutes alone, mostly in-play.
    - This is a public trade tape, which Polymarket lacks from runners. It makes a Kalshi-vs-Polymarket replay possible, and possibly honest paper maker fills on Kalshi.
    - `/markets/{ticker}/orderbook` returned an empty book for the one open NBA market tried. That is unverified, not a block.
    - Then believed US-only; corrected 2026-11-29, and Kalshi is a charter venue since 2026-11-30.
    - (director probes 2026-11-22, `screens/2026-11-22-kalshi-maker/probe*.py`) **More of Kalshi's public API:**
      - **Bid/ask history:** `/series/{S}/markets/{T}/candlesticks?start_ts&end_ts&period_interval=1` returns 1-minute candles with `yes_bid` and `yes_ask` OHLC, `price` and volume, for settled markets too. Candles appear only for minutes with activity, so take the last candle at or before a time. Unlike Polymarket's midpoint history, this shows the spread.
      - **Live books:** `/markets/{T}/orderbook` answers with `orderbook_fp`, YES bids and NO bids in dollars, best last. A NO bid at q is a YES ask at 1 − q. Open-market rows also carry `yes_bid_dollars`, `yes_ask_dollars` and `no_bid_dollars`.
      - **Trades:** `taker_side` is the side the taker bought. "yes" lifted the YES ask, and "no" hit a YES bid. `/markets/trades` filters by `min_ts` and `max_ts`. About 80% of game-market taker volume buys YES.
      - **Fees per series:** `/series/{S}` gives `fee_type` and `fee_multiplier`. All game series seen (NBA, NHL, NFL, college basketball and football, EPL) are `quadratic_with_maker_fees`: takers pay 0.07 × C × p(1 − p), makers 0.0175 × C × p(1 − p). Weather (KXHIGHNY) and crypto (KXBTCD) are `quadratic`, with no maker fee.
      - **Timing:** a game market's `occurrence_datetime` is the game's **expected end**, not its start. In-play volume starts about 3 h before it and dwarfs pre-game volume. `close_time` is the actual end (early close) once played. An open market's `close_time` is a later scheduled date.
      - **Listing:** `/markets?series_ticker=S&min_close_ts=…` without a status filter returns open (`active`) and `finalized` markets together. Void games settle as `result` "scalar" at `settlement_value_dollars`, near the last price rather than 50-50.
      - **Supply, 10-23..11-21:** 1,824 games across six series, 925 of them men's college basketball. Downloading candles and trades for 3,673 markets took about 35 minutes at 15 requests a second, about 2% of them transient errors, which a rerun filled.
    - (director, 2026-11-27, `screens/2026-11-27-kalshi-signal/probe*.py`, `screen.py`) **Kalshi history and game
      markets:**
      - **Two routes for settled data:** `/historical/cutoff` answered `market_settled_ts` and `trades_created_ts`
        2026-09-28. Older settled markets are under `/historical/markets` (it answered). The live `/markets` route
        still listed settled game markets closing from about 09-19.
      - **Sports series:** `/series?category=Sports` lists about 100 game series, including every US league, college
        sports, about 40 soccer leagues, tennis down to ITF, darts, CS2, Valorant and cricket.
      - **Game market fields:**
        - the ticker ends with the team code (`KXNBAGAME-26NOV02DETCHA-DET`);
        - `title` is "Detroit wins", and `yes_sub_title` is the team: the city for pro leagues, the school for
          college;
        - the event's `sub_title` reads "DET vs CHA (Nov 2)";
        - `custom_strike` holds a team UUID;
        - `occurrence_datetime` is the expected end (an NBA game at 00:00 UTC shows 03:30).
      - **`/events?series_ticker=…&status=settled&with_nested_markets=true`** returns events with their markets, 200
        a page.
      - **Candles:**
        - `/series/<S>/markets/<T>/candlesticks?period_interval=1` returned about 1,300 one-minute candles for 30 hours
          of a liquid game, with gaps up to about an hour.
        - The route answered HTTP 429 to about 13% of requests at about 4.6 a second from 12 threads, well under the
          lab's 15/s cap.
        - 7,278 25-hour candle sets took three reruns and about 35 minutes; 9 failed three times. Use about 4 a second,
          or plan retry passes.
      - **Supply, games settled from about 09-19 to 11-26:** college football about 18 a day in season, men's and
        women's college basketball about 45 a day each from 11-01, NHL and NBA about 6-7 a day, CS2 about 48 a day,
        ATP and WTA about 10 a day each.
    - **Matching Kalshi games to Polymarket games** (same run): names and times alone matched 3,639 of 4,120 games
      in six US leagues. The rule is in the screen's `PROTOCOL.md`: the same league, a start within 8 hours before
      Kalshi's expected end, scored name matches, and Polymarket team entries linked to each outcome.
      - Polymarket's outcomes are nicknames in pro leagues ("Suns"), school plus nickname in college basketball
        ("Brown Bears") and school names in college football.
      - `teams` entries carry `name`, `alias`, `abbreviation` and `ordering` (home or away).
      - Kalshi uses cities for pro teams ("Golden State"), so pro games often match on the code or on one team.
    - (director, 2026-11-30, `screens/2026-11-30-kalshi-catalog/probe*.py`, `screens/2026-11-30-kalshi-yes-premium/`)
      **The whole exchange:**
      - **Catalogue:** `/series` lists 17,252 series with `category`, `fee_type` and `fee_multiplier` (nearly all
        `quadratic`, multiplier 1; about 160 `quadratic_with_maker_fees`, a few 0.5 or 0). Categories: Sports 4,341,
        Elections 2,680, Entertainment 2,662, Politics 2,651, Financials 1,608, Economics 933, Climate and Weather 550,
        Mentions 502, Science and Technology 405, Crypto 306, and smaller ones. Market rows carry no series ticker; the
        event ticker's first part is it.
      - **Parlays flood every listing:** `KXMVECROSSCATEGORY` alone settled 366,177 markets in one week. `mve_filter=exclude`
        removes them from `/markets` and `/events`. Without parlays about 100,000 markets a day still settle, mostly
        15-minute crypto, commodity and currency markets; sports settled about 25,000 a day in late November, all
        other categories together a few thousand.
      - **The read budget binds, not latency:** the market listing sustained about 4 requests a second in all; more drew
        HTTP 429 (it costs more than the default 10 of the basic tier's 200 tokens a second). Listing 15,000 series one
        by one would take about an hour, mostly empty answers. The exchange-wide listing in 6-hour slices of close
        time (`status=settled&mve_filter=exclude&min_close_ts&max_close_ts`, pages of 1,000) covered 25 days in about
        25 minutes; `/events` gave 189 pages (37,659 events, one day) in 45 s, with `category` and `series_ticker` on
        each event.
      - **Batch candles:** `GET /markets/candlesticks?market_tickers=<up to 100>&start_ts&end_ts&period_interval=60`
        (at most 10,000 periods a request, never truncated) also ran at about 4 a second. Hourly candles exist in
        hours without trades (quote changes), so the last candle at or before T is the standing quote.
      - **Timing:** `expected_expiration_time` is about the game's end for sports; `close_time` is the actual close.
        Player props open about 20 h before expiration (NBA points ladders: about 53 markets a game), tennis about
        15-22 h, e-soccer 5.6 h; daily highs open about 53 h before and close 14 h before expiration.
      - **Spreads 24 h before expiration** (probe 3, 100 markets a series): NBA games 1¢, NFL props 1-2¢, first
        touchdown 1¢, weather highs 3¢, CS2 6¢, college basketball spreads 7.5¢ and totals 17¢.
      - **Historical cutoff** on 11-30: markets settled before 2026-10-01 are only under `/historical/...`.
      - **Role limits seen again:** `git commit` and `pkill` ask for approval, so a background `--run` cannot be
        stopped; it ends on its own or at the 20-minute limit. Breaking out of a `ThreadPoolExecutor.map` loop cancels
        the queued tasks (only those running finish), which makes a time check inside the loop a clean stop; a phase
        without one (the first listing shard) was killed at 20 minutes.
      - (director, 2026-12-02, `screens/2026-12-02-linked-contracts/probe.py`, `screens/2026-12-02-partly-published/
        probe.py`; counts only) **Strikes and frequencies:**
        - `/series` pages of 1,000 (17,269 series on 12-02) carry `frequency`: one_off 7,115, custom 6,644, annual
          1,727, monthly 552, daily 449, weekly 389, quarterly 242, hourly 97, fifteen_min 54.
        - Market rows carry `strike_type` (`greater`, `greater_or_equal`, `between`, `structured`, `custom`, `less`),
          `floor_strike` and `cap_strike`. One day of settled non-parlay markets (109,066) held 1,115 events with a
          nested "above X" ladder in 288 series. The listing took 30 s at 3.5 requests a second.
        - `/historical/markets?series_ticker=…` answers keyless and reaches back to 2021 for old series (TSA check-ins
          `KXTSAW` from 2021-07, 281 settled weeks). 376 weekly series outside sports were counted in 3.7 minutes.
      - (director, 2026-12-02, `screens/2026-12-02-linked-contracts/probe2.py`, `screen.py list`; listing fields only)
        **Nested ladders:**
        - One day of closes (11-30) held 1,198 events with a nested "above X" or "below X" ladder (73,462 markets).
          The rules text of two strikes differs only in the number: replacing every number with `#` groups a ladder
          and splits prop events by player or team (spreads carry a team UUID in `custom_strike`, crypto
          `round_digits`). No group in 7 days had a repeated strike.
        - Crypto price ladders (`KXBTCD`, `KXETHD`, `KXSOLD`, …: about 30,000 markets a day) open 1 hour before they
          close, and the hourly commodity ladders (`KXWTIH`, `KXGOLDH`, …) 2 hours, so a rule that decides on one
          hourly quote and fills on the next cannot trade them. NFL "precise" yardage props hold about 1,200 strikes an
          event.
        - 7 days of settled non-parlay markets (11-24..11-30 closes): 751,875, listed in 191 s (28 six-hour slices, 4
          threads, 4 requests a second); 200,167 of them nested-type with a possible decision hour, in 22,800 ladder
          groups of 8,237 events (7,311 of them sports props).
        - **Batch candles count ticker-periods:** a request may cover at most 10,000 periods in total, that is tickers ×
          (window minutes ÷ `period_interval`) (docs.kalshi.com, "Batch Get Market Candlesticks"). Hourly candles for
          those 8,237 events took 8,807 requests, about 4 events a second at 4 requests a second.
      - **Cost of a full-exchange screen:** 551,936 candidate markets in 60,539 events and 1,498 series (22 days of
        expirations, crypto, financials, commodities and parlays excluded) needed 100 listing slices and 5,520 batch
        candle requests, about 45 minutes of downloads in two processes. Size such a screen to finish inside one role
        run (2 hours), or keep its downloads under the screen folder so the next run can resume.
      - (director, 2026-12-03, `screens/2026-12-03-tsa-weekly/probe*.py`, `screen.py`) **Old quotes and weekly series:**
        - `GET /historical/markets/{ticker}/candlesticks?start_ts&end_ts&period_interval=60` answers keyless for markets
          settled before the cutoff (the live `/series/{S}/markets/{T}/candlesticks` answers 404 for them). Historical
          candles carry `yes_bid`/`yes_ask` with `close` strings; live ones `close_dollars`. Candles exist only for hours
          in which something changed.
        - Some 2022 tickers hold spaces (`TSAW-22OCT02-A2.15 MILLION…`): percent-encode tickers in URL paths.
        - `KXTSAW` (TSA check-ins, weekly): 282 events since 2021-07; open Monday 10:00 ET, close Sunday 23:59 ET,
          expire at the first 9-10 a.m. after TSA publishes Sunday's number. 2,376 markets' hourly candles for 211
          weeks took about 10 minutes at 4 a second.
      - (director, 2026-12-06, `screens/2026-12-06-kalshi-temp-late/probe_listing.py`, listing fields only) **Daily
        temperature markets:**
        - Category "Climate and Weather" lists daily highs (and lows) for US and foreign cities. 24 US daily-high series
          settled every day 10-05..12-04 (Austin, Chicago, Denver, Los Angeles, Miami, New York, Philadelphia, Atlanta,
          Boston, Dallas, Washington, Newark, Houston, Las Vegas, Minneapolis, New Orleans, Oklahoma City, Phoenix, San
          Diego, San Antonio, Louisville, Seattle, San Francisco, Trenton): 1,463 events, 23-24 a measured date.
        - Each event has 6 markets: two tails ("88° or above", strike type `greater`/`less`) and four 2°F brackets
          (`between`). Fee type `quadratic`, multiplier 1.
        - Rules name the station's NWS daily climate report (e.g. "the maximum temperature recorded at Austin (CLIAUS)
          ... according to The Weather Company").
        - Markets open about 40 h before the close. The close is 01:00 local on the next calendar day, in both
          daylight-saving regimes; Phoenix closes at 07:00 UTC, 00:00 MST. Settlement comes about 6.2 h after the
          close, and the expected expiration is about 13 h after it. `can_close_early` is true, but no event in the
          window closed early.
  - **TSA checkpoint numbers** (director, 2026-12-03): `www.tsa.gov/travel/passenger-volumes` (current year) and
    `/travel/passenger-volumes/<YYYY>` (2019-2025) answer keyless from a runner, one `<tr>` per day with two cells
    (date, number). The page says it is "updated Monday through Friday by 9 a.m."; until 2022 it lived at
    `/coronavirus/passenger-throughput`.
  - **Wayback Machine** (director, 2026-12-03): `web.archive.org/cdx/search/cdx?url=…&output=json&fl=timestamp,digest&
    filter=statuscode:200&from=YYYY&to=YYYY` answers keyless from a runner and lists snapshot times; fetching snapshots
    (`/web/<timestamp>id_/<url>`) is slow: about 20 in 9 minutes at 0.8 a second, with TLS handshake timeouts.
  - **`c.get_text(url, **params)` cannot take a query parameter named `url`** (it clashes with the first argument):
    build the query string with `urllib.parse.urlencode` and pass the whole URL.
- **Resumable screens** (director, 2026-11-25, `screens/2026-11-25-nothing-happens-v2/screen.py`). The git-ignored
  cache dies with the runner, so a run cut by the 5-hour limit lost screen 15's first attempt and its proof of order.
  - Write every download compressed under the screen's own folder (`work/`), in atomic batch files.
  - Append the protocol's sha256 to `protocol-hashes.jsonl` in the same folder at the start of each phase.
  - The workflow's save step commits `screens/` even when the role is cut. A later run then continues, and the log
    shows the protocol came first.
  - Screen 15's downloads took 1.3 MB.
  - The role still cannot `git commit` (tried 2026-11-25), so the folder log is the evidence.
- **Gamma listing on election days:** on 2026-11-04 more than 2,100 markets with ≥ $1,000 volume shared one end
  minute (04:58-04:59 UTC). Even a 2-minute `end_date` slice hit the 2,100-row cap. Split such a slice by
  `volume_num_min`/`volume_num_max`. That day had 8,040 such markets, 2,151 of them still open on 11-25.
  - Two listing processes at 4/s each (one working from the window's end) listed 100 of 101 days of `/markets` in
    about 13 minutes. No day failed apart from 11-04's split; retried 429s are not logged.
- **Binance funding archives** (director, 2026-11-25, `screens/2026-11-25-map-review/binance_funding.py`):
  - `data.binance.vision/data/futures/um/monthly/fundingRate/<SYM>/<SYM>-fundingRate-YYYY-MM.zip` holds CSV rows of
    `calc_time, funding_interval_hours, last_funding_rate`. `.../monthly/klines/<SYM>/1d/...` holds daily bars, with
    the quote volume in column 8.
  - The S3 listing `s3-ap-northeast-1.amazonaws.com/data.binance.vision?delimiter=/&prefix=data/futures/um/monthly/fundingRate/`
    answers from a runner. On 2026-11-25 it listed 919 USDT-M symbols, 761 of them with October 2026 funding.
  - Some coins need a `1000` prefix (`1000PEPEUSDT`).
- **Binance options** (director probe 2026-11-28, `screens/2026-11-28-director-probes/RESULT.md`):
  - `eapi.binance.com` (the options API) answers HTTP 451 from a US runner, like `fapi`.
  - data.binance.vision holds only two option archives under `data/option/daily/`:
    - `BVOLIndex`: Binance's BTC and ETH implied-volatility index, one value a second, current (11-26 on 11-28). It is
      an index, not a tradable price.
    - `EOHSummary`: hourly best bid and ask, IVs and greeks for every BTC, ETH, BNB, XRP and DOGE option, but it ends
      on 2023-10-23.
  - So Binance option prices can be neither replayed after 2023 nor recorded forward from runners. Deribit
    (`history.deribit.com`, reachable) is not a venue Daniel can use.
  - (director, 2026-11-29, `screens/2026-11-29-binance-options-level/peek.py`, `probe.py`) **The Mac's option record:**
    - `mac.records("binance-options-mark")` rows: `symbol`, `markPrice`, `bidIV`, `askIV`, `markIV` (fractions: 0.466
      is 46.6%), `delta`, `theta`, `gamma`, `vega`, price limits. `binance-options-ticker` rows: `bidPrice`, `askPrice`,
      `strikePrice`, `exercisePrice` (the underlying index), 24 h `volume`, `tradeCount`, `lastPrice`.
      `binance-options-info` (daily): `optionSymbols` with `expiryDate`, `strikePrice`, `unit`, `minQty`, margins.
    - Symbols read `BTC-261130-59000-C`; every expiry is at 08:00 UTC. On 11-29: 1,590 options on BTC, ETH, BNB, SOL,
      XRP, DOGE, gold (XAU) and silver (XAG). BTC, ETH, BNB and SOL have daily expiries; the nearest for XRP, DOGE,
      gold and silver was the Friday weekly. Gold and silver showed placeholder bids (IV 2.5% and 17%) and no asks.
    - The first day had 15 of 18 hourly records (12:00, 13:00 and 15:00 UTC missing while the Mac slept). From 11-29
      the two option entries run every 6 hours: hourly they added about 3.5 MB a day to git.
    - `history.deribit.com` option trades carry `iv` in percent (46.4, not 0.464); filter the instrument name
      (`BTC-30NOV26-59000-C`) for expiry and strike.
- **Binance stock perpetuals (TradFi)** (director, 2026-11-27, `screens/2026-11-27-weekend-stock-perps/probe.py`):
  - **List:** the 11-22 snapshot of exchangeInfo (`screens/2026-11-22-news-shorts/notes/binance_equity_perps_20261122.json`)
    holds 209 EQUITY and 4 PREMARKET `TRADIFI_PERPETUAL` symbols with their onboard dates: TSLA on 2026-01-28, 98 by
    the end of June, 213 by 11-22. By the director's reading of the names, 36 are ETFs (many leveraged or inverse)
    and 13 are crypto-linked companies, trusts or preferreds.
  - **Archives:** `data.binance.vision/data/futures/um/{monthly,daily}/` holds klines (1m, 5m, 1h), mark, index and
    premium-index klines, and monthly `fundingRate` for them. Daily files appear about a day later; monthly funding
    only for finished months. An hour's VWAP is quote volume ÷ volume (kline columns 8 and 6).
  - **Mechanics:** the index changed every minute through the weekend of 10-24/25 (it follows Binance's own book while
    the stock is shut; it is not frozen). Funding settles every 8 h (00, 08, 16 UTC), weekends included, with a 0%
    interest part and a ±2% cap (Binance Square). Some monthly funding files hold more than three rows a day, so read
    every row instead of assuming the 8 h grid. An overnight venue (Blue Ocean) feeds the index Sunday to Thursday
    nights; the only closure is Friday 20:00 ET to Sunday 20:00 ET.
  - **Liquidity:** NVDA and TSLA traded about 1,200-3,000 times an hour on a weekend, against 10,000-200,000 on a
    Monday. From July on, about half of the listed US single stocks had under $1M of perp volume over a weekend.
  - **Cost:** 137 symbols' hourly klines (up to 7 monthly and 24 daily files each) took about 13 minutes at the lab's
    5/s with 8 threads, with no missing file; 81 symbols' funding and premium files about 1.5 minutes.
  - **During US hours** (screen 42, #59): the 1-minute premium index stood 0.30% or more from zero at two consecutive
    closes in 0.12% of 4,367,940 decision minutes on 180 symbols (2026-06..11). 1-minute premium files exist for
    all 213 TradFi perps from their onboard month (old crypto files under MDTUSDT, NUUSDT and ANTUSDT predate it).
- **Polymarket Perps** (director, 2026-11-27, `screens/2026-11-27-pm-perps-probe/probe.py`,
  `screens/2026-11-27-pm-perps-carry/screen.py`):
  - **API:** `https://api.perpetuals.polymarket.com/v1/info/...` answers keyless from a US runner: `instruments`
    (91 on 11-27: category, `base_asset`, `ui_live_time`, `max_leverage`, `funding_interval` 1h), `klines`
    (`instrument_id`, `interval`, `start_timestamp`/`end_timestamp` in ms, up to 1,000 rows
    `[open_ms, open, high, low, close, base volume, trades]`, ascending from the start), `funding` (100 rows a
    request, `{funding_rate, timestamp}` one an hour), `trades` (100 a request, with `side`), `book`, `tickers`
    (index, mark, mid, funding, open interest, long and short counts). No published rate limit: 4 requests a second
    over 6 threads drew HTTP 429 on 2 of 83 instruments, which a rerun filled. 83 instruments' candles and funding
    (08-01..11-25) took about 15 minutes.
  - **History:** candles from 2026-05-29 (beta); public launch 2026-08-01 (`ui_live_time`); later listings in
    August-October. Candles exist only for hours with trades: stocks had one in about 70-75% of hours, coins in
    about 99%.
  - **Rules (docs, 11-27):** funding F_8h = scale × (P + clamp(0.0001 − P, ±0.0005)), charged F_8h / 8 each hour,
    capped at ±4% an hour; scale 1.0 for crypto and 0.5 for others. `funding_rate` is the hourly fraction (median
    crypto 1.25e-5). Taker 0.05%, maker 0.02% at the $0 tier; liquidation fee 1%; withdrawals keep 10% of open
    notional. Sessions Regular, Overnight, Weekend; trading is 24/7.
  - **Who may trade:** orders are refused from the US, Canada, Cuba, Iran, North Korea, Syria, Crimea, Donetsk and
    Luhansk (FAQ). The rest of Ukraine is allowed.
  - **Liquidity rewards:** $325 a day on 23 core markets, $100 on 45 others, $3,000 for ANT (Anthropic pre-IPO) until
    11-30; only for firms with ≥ 1% of their tier's maker volume, $1,000-5,000 a side within 0.10% of the midpoint,
    and 50-70% uptime. Open-interest rewards are not part of it.
  - **Listings after launch** (director, 2026-11-28): 94 instruments on 11-28. New: GPU-rental perps H100 (11-26),
    B200 and B300 (11-27, 3x), OPENAI (11-28); ANT since 10-29. Earlier listings came in batches (08-17/18 equities,
    08-27 and 09-10 coins), so "the first days after a listing" has only a handful of independent units. Coins'
    funding sat at the 11.0%-a-year floor on 11-28. `tickers` fields: `funding_rate`, `index_price`, `mark_price`,
    `mid_price`, `last_price`, `open_interest`, `long_count`, `short_count`, `next_funding`.
- **Lighter (Walt's venue)** answered `api/v1/orderBooks` keyless from a US runner (probe 2026-11-27). News reports
  (11-27 search) say its equity perps trade 24/5, closed at weekends; its funding formula, like Binance's, is a
  clamped premium plus 0.01% per 8 h.
  - (director, 2026-11-28, `screens/2026-11-28-slot-probes/`) **More public routes**, all keyless from a runner:
    - `orderBooks`: 246 markets (235 perps, 11 spot) on 11-28; Lighter's own maker and taker fees are 0 (Walt
      charges 0.09% a side).
    - `orderBookDetails`: per market `daily_quote_token_volume`, `open_interest_usd`, `index_price`, `mark_price` and
      the funding clamps. 53 perps had ≥ $1M of daily volume.
    - `funding-rates`: the current rate of every symbol on Lighter, Binance, Bybit and Hyperliquid in one request
      (729 rows), per 8 h. A ready cross-venue snapshot.
    - `fundings?market_id=&resolution=1h&start_timestamp=&end_timestamp=&count_back=` (times in seconds): hourly
      rows `{timestamp, value, rate, direction}`, `rate` in percent. Lighter's coin funding sat at its floor,
      0.0012% an hour (10.5% a year).
- **Prediction markets inside Binance Wallet** (director, 2026-11-28, `screens/2026-11-28-slot-probes/`): Predict.fun
  (BNB Chain) since 2026-04, funded from Binance balances, and Event Rush (42.space bonding curves) since 2026-05-25.
  - Predict.fun's mainnet API (`api.predict.fun/v1/...`) answers **HTTP 401 without a key**, so hard rule 2 rules it
    out. The testnet answers keyless and shows the schema: every market carries `polymarketConditionIds` and
    `kalshiMarketTicker`, plus `feeRateBps`, `makerFeeBps` and `isYieldBearing`. Fills settle on chain; the order
    book is off-chain.
  - DefiLlama (keyless): Predict Fun TVL $8.4M, OPINION $2.7M, Polymarket International $318M (11-28). 42.space is not
    listed, and no public API for it was found. Jurisdictions are not published.
- **Polymarket's resolution process on chain** (director, 2026-11-28, `screens/2026-11-28-dispute-discount/`):
  - Gamma markets carry `questionID`, `resolvedBy` (the UMA adapter), `umaResolutionStatuses` (a status history;
    disputed markets show `"disputed"` entries), `umaEndDate`, `umaBond`, `umaReward`. `/markets?question_ids=…`
    (repeated) finds markets by question id; `questionID=` and `question_id=` are ignored.
  - Adapters seen on 11-18: `0x65070BE91477460D8A7AeEb94ef92fe056C2f2A7` (most markets) and
    `0x69c47De9D4D3Dad79590d61b9e05918E03775f24` (its ids are gamma's `negRiskRequestID`); both call the oracle
    `0x2c0367a9db231ddebd88a94b4f6461a6e47c58b1`. A first dispute emits `QuestionReset(bytes32)` on the adapter.
  - **Dispute rate:** 591 resets in 30 days (10-29..11-28), in bursts; 435 matched to 140 events (4.7 a day, 111
    sports, mostly side markets of single games); median final volume of a disputed market $58.
  - **Polygon RPC from runners:** `polygon-bor-rpc.publicnode.com` needs an address in `eth_getLogs`, allows 10,000
    blocks a request for the adapters but only 10 for the oracle, and answers 403 for blocks older than about 30 days.
    `polygon.api.onfinality.io/public` served 1,000-block spans back to 150 days; `polygon.drpc.org` 100 blocks;
    llamarpc and meowrpc did not resolve; blastapi and nodies 403; ankr needs a key. A block takes 1.5 s.
  - `screens/2026-11-28-dispute-discount/keccak.py` is a pure-Python Keccak-256 (event topics, question ids): the
    venv has no keccak library, and roles cannot install one.
- **Token unlock calendars** (director, 2026-11-28): DefiLlama's public dataset host, which its website's Unlocks page
  loads, answers keyless from a runner: `https://defillama-datasets.llama.fi/emissionsProtocolsList` (375 protocols) and
  `/emissions/<slug>` (`metadata.events`: cliffs `{timestamp, noOfTokens: [n], category, unlockType: "cliff"}` and
  linear-rate changes `{noOfTokens: [old, new] tokens a week, rateDurationDays}`; `gecko_id`; `categories`).
  `api.llama.fi/emissions` answers 402 (paid). `coins.llama.fi/prices/current/coingecko:<id>,…` and
  `/prices/historical/<ts>/<coins>` give symbols and prices keyless (batches of 50-60). 195 protocols map to a Binance
  USDⓈ-M USDT perp. The 375 schedules took about 2 minutes at 4/s.
  - Matching DefiLlama protocols to Binance symbols by coins.llama.fi's `symbol` needs an identity check: 16 of 195
    matches failed a ±15% price comparison at 2026-10-01 (symbol collisions and redenominations).
  - **Binance monthly archives at scale:** 195 symbols' 1d klines (2024-11..2026-10) and funding (2024-12..2026-10),
    9,165 files, took about 32 minutes at about 4.5 a second in two `--run` processes back to back (the 20-minute
    limit), with no errors; 1,568 were missing (404) because the symbol was not yet listed.
- **Polymarket daily stock and index markets** (director, 2026-11-28, `screens/2026-11-28-stock-binaries/probe*.py`):
  - Gamma tags `finance-updown` (same as `pyth-finance`), `daily-close`, `equities`, `equity-daily-pyth`, `earnings`,
    `earnings-calls`. `/tags` pages hold 100 rows (6,000+ tags).
  - "<Name> (<TICKER>) Up or Down on <Month D>?": one market, outcomes [Up, Down], resolved on the official close
    against the most recent prior trading day's close. Listed at about 12:00 UTC the day before (32 h before the end;
    80 h for Mondays). End = the close (20:00 or 21:00 UTC). 4,964 with ends 04-01..11-27 (about 30 a trading day):
    AAPL, MSFT, AMZN, GOOGL, META, TSLA, NVDA, NFLX, PLTR, OPEN, ABNB, COIN, RKLB, HOOD, MU, SPCX, SPY, EWY, QQQ, the
    indices SPX, NDX, DJIA, RUT, NYA, UKX, DAX, HSI, NIK, and gold, silver, WTI, natural gas and DXY. Median volume
    $1,800 a market. Also "closes above ___" ladders, "SPY Opens Up or Down", and hourly gold and silver markets.
  - Fee schedule on all of them since April: `{"rate": 0.05, "exponent": 1, "takerOnly": true, "rebateRate": 0.25}`:
    takers pay 0.05 × p(1 − p) a share, and makers get 25% of it back.
  - Earnings markets: about 136 "Will X beat quarterly earnings?" from 11-01 to 11-27 (median volume $1,971), segment
    revenue ladders, and "What will X say during their next earnings call?" mention sets.
  - 17 of the tickers have a same-instrument Binance perp (11-22 snapshot; TSLA from 01-28, the last of them TTWO from
    07-02). Binance 1m monthly archives for 17 perps (Feb-Oct) plus November daily files took under 3 minutes at 5/s.
    2,466 markets' 1-minute midpoints and whole taker tapes took 2.4 minutes.
  - (director, 2026-11-29, `screens/2026-11-29-stock-binaries-maker/probe.py`, `screen.py`) **Proxies and full tapes:**
    - Binance's `DIAUSDT` and `OPENUSDT` are crypto tokens (archives from 2024-10 and 2025-09), not the Dow ETF or
      Opendoor. `IWMUSDT` (Russell 2000 ETF, EQUITY) was listed 2026-06-08; `XAUUSDT` and `XAGUSDT` have 1m archives
      from 2025-12 and 2026-01. No perp tracks DJIA or NYA.
    - 2,815 markets' hourly midpoints (one `/prices-history` request each) and full tapes (`taker_only=false`, walked
      newest first to 17:00 ET of the previous day) took 3.1 minutes at 16 threads, 0 errors, 0 incomplete; 18 perps'
      1m archives (Feb-Nov) took about 3 minutes.
    - (director, 2026-11-29, `screens/2026-11-29-stock-binaries-cancel/screen.py`) **Every minute of 18 perps** fits in
      memory as one `array('d')` per perp on a grid of bar end times (2026-02-01..11-28, 432,000 minutes, NaN where
      no bar; about 3.5 MB each, gzip of `tobytes()` on disk). Downloading and packing took under 3 minutes. Binance's
      stock-perp archives had a bar for every minute checked inside 17:00-09:30 ET windows, weekends included
      (569,461 checks, 0 missing).
    - **A screen re-run on re-downloaded Polymarket data can differ slightly:** screen 26's rule gave 722 fills and
      +$275.55 ten hours after its own 721 and +$325.55.
- **Funding level, 2026-11-28** (OKX `public/funding-rate-history`, `realizedRate`, 100 rows a page, `after` cursor):
  E1's 25 coins paid a median 1.7% a year over 30 days; illiquid coins whose spot is hard to borrow paid shorts'
  funding to longs at up to −373% a year (HUMA), which no hedge can collect.
- **The order-book record, first look** (director, 2026-12-02, `screens/2026-12-02-notes-bookdata-shape/shape.py`, read
  after the freeze of the strategy-41 measurement; shapes and counts only):
  - Set `pm-updown` from 2026-12-01 15:35 UTC: 100 snapshots to 12-02 00:05; 56-60 markets a snapshot while two days
    are open, 30-34 after the US close.
  - The market list holds 30 markets a target day: 26 end at 16:00 ET, 3 at 17:00 ET and 1 at 18:00 ET (commodities and
    the dollar index). Tickers: AAPL, ABNB, AMZN, COIN, DAX, DJIA, DXY, EWY, GOOGL, HOOD, HSI, META, MSFT, MU, NFLX, NG,
    NIK, NVDA, NYA, OPEN, PLTR, RKLB, RUT, SPCX, SPX, SPY, TSLA, UKX, XAGUSD, XAUUSD. **QQQ and TTWO are not listed**,
    so screen 25's 17-ticker universe has 15 markets a day now.
  - Levels come as `[price, size]` with the size sometimes an integer; a row's `last` can be null.
- **A measurement that waits for its window** (2026-12-02, `screens/2026-12-02-stock-binaries-book/`): the frozen
  script exits with code 3 and writes nothing until its forward window is complete; while waiting it prints only
  coverage. Non-probe scripts cannot run before a freeze, so the rule's functions were checked by a `selftest` argument
  listed first in `runs` (synthetic books only), run right after the freeze.
- **Waiting inside a role run:** a role's Bash runs only `lab/tick.py` commands and cannot sleep. A small `--run screens …/wait.py` script that sleeps and prints counts of cache files blocks while background downloads run, at no token cost.
  - **Polymarket daily-temperature markets** resolve on the highest hourly METAR temperature remark (T-group, tenths of °C) at one named airport per city.
    - `resolutionSource` is `aviationweather.gov/api/data/metar?ids=<ICAO>`, which is keyless.
    - **The exact rule** (market text, director probe 2026-11-24, `screens/2026-11-24-dead-buckets/probe2.py`):
      - the value is the highest T-group (tenths of °C) of any routine report on the station's local date;
      - SPECI reports are excluded, but routine reports off the hour count;
      - a report without a T-group counts at its body's whole °C;
      - the value is rounded half up to whole degrees, and for °F buckets it is converted first (°C × 9/5 + 32);
      - the market resolves at the next local day's first METAR (`automaticallyResolved`). So `closedTime` comes
        minutes to about an hour after local midnight, and the money comes back then.
      - Hong Kong's events name no station code.
    - **METAR history** (same probes): the IEM archive answers keyless from a runner, with raw text.
      - The call is `mesonet.agron.iastate.edu/cgi-bin/request/asos.py?station=<ICAO>&data=metar&format=onlycomma`
        with date fields. One request per station covers 23 days.
      - `report_type=3` gives routine hourly reports, and `2` adds the half-hourly ones (EHAM's :25), which IEM files
        as type 4.
      - All 48 stations had 23 days of reports.
      - `aviationweather.gov/api/data/metar?ids=…&format=json&date=…&hours=…` also answers from a runner. It carries
        `metarType` (METAR or SPECI) and reaches back at least 23 days.
    - **Publication times** (director, 2026-11-26, `screens/2026-11-26-dead-buckets-fast/probe*.py`):
      - aviationweather.gov's JSON (`/api/data/metar?ids=…&format=json&date=<end>&hours=<n>`) carries `receiptTime`
        (when it received the report, ISO with milliseconds), `obsTime` (epoch), `metarType` and `rawOb`.
      - It answers about 30 days back: on 11-26 shortly before 05:25 UTC a window starting 10-28 00:00 answered, one
        starting 10-24 gave 400. A request returns at most 400 rows, so fetch 96-hour chunks.
      - 48 stations × 8 chunks took 4 minutes at 1.5/s (published limit 100 a minute), with no errors.
      - Median publication delay: 0.5 minutes at Jeddah to 16 at Ankara and Mexico City, 3-4 at US airports.
        São Paulo's reports arrive about 2 minutes before their time stamp.
    - **Resolution source switch:** highest-temperature events for target dates up to 10-22 resolved on NOAA's
      timeseries page (`weather.gov/wrh/timeseries`, every observation, whole degrees, Weather Underground as
      fallback). From 10-23 they resolve on aviationweather.gov METARs (`ids=XXXX`). Replays of the METAR rule must
      start at D = 10-23.
    - Taker-only Data API v2 tapes of 7,405 ruled-out buckets took 7 minutes at 18/s, with no errors.
    - Buckets are in °F for US cities and °C elsewhere.
    - `screens/2026-11-19-weather-probe/stations.json` maps 48 of 49 cities to their ICAO station and coordinates. Hong Kong names no airport.
  - **Polymarket sports `endDate`** is usually the scheduled start of the game. Some esports markets end after the match has already started.
  - **Polymarket sports games** (director probes 2026-11-24, `screens/2026-11-24-sports-favourites/probe*.py`):
    - A game event has `gameId`, `startTime`, `sport` (a dict; the league code is `sport.sport`, e.g. `nba`, `cbb`,
      `ucl`, `cs2`) and `teams`. One game can span several events (main markets, halftime, exact score), all with
      the same `gameId`.
    - Markets carry `sportsMarketType` (`moneyline`, `spreads`, `totals`, …) and `gameStartTime`
      (`2026-10-20 19:00:00+00`). A US-style moneyline is one market with the two teams as outcomes; soccer has three
      Yes/No moneyline markets (A wins, draw, B wins). Tournament-winner markets are also `moneyline` but have no
      `gameId`.
    - `gamma /events?tag_slug=sports&end_date_min&end_date_max` lists 800-2,300 game events a day (Nov 2026). For
      table tennis (Setka Cup), tennis and darts, the event's `endDate` can be up to 7 days after `startTime`, so list
      a start window with an end window that reaches a week further.
    - Fees: moneyline markets are mostly `sports_fees_v3`, 0.05 × p(1 − p) for takers; some NFL and college
      football markets were at 0.03 (`sports_fees_nfl_cfb_oct26`) and a few at 0.
    - Data API v2 `/v2/trades` ignores `start`, `end`, `start_ts`, `end_ts`, `before` and `after`. `asset` and
      `token_id` are ignored too (it returns the global latest trades). Taker rows carry `outcome_index` and
      `token_id`. An NBA game's whole taker tape was 6 pages of 1,000.
    - Cost: 7,957 midpoint histories (24 threads) and 3,459 whole taker tapes (16 threads, 12/s) took about
      5 minutes each, with no errors.
    - (director, 2026-11-25, `screens/2026-11-25-sports-favourites-rep/`) **`endDate` can lie 7-8 days after the
      start for MLB and pickleball too,** so list with an end window 10 days past the start window. July 2026 games
      still had 1-minute midpoints and whole taker tapes in late November.
    - **A 100-day sports screen fits one role run** if its phases run side by side as separate `--run` processes, each
      waiting for the one before through a marker file. 111 days of events listed in about 15 minutes (4 threads,
      gamma 4/s). Then 98,840 midpoint histories (32 threads, about 40/s) and 35,293 taker tapes (Data API at 18/s;
      none failed after the lab's retries, but retried 429s were not logged) took about 48 minutes in all. Store only what the rule reads, such as each
      market's midpoint at its decision times, not 1,560 points a market.
    - (director, 2026-11-26, `screens/2026-11-26-sports-maker/`) **Full tapes are cheap for pre-game windows.** Of
      3,643 full Data API v2 tapes (`taker_only=false`, walked newest first until 27 h before the start), 90% were
      one page and 2 reached 20 pages. A 54-day screen (45,379 games, 58,938 midpoint histories) downloaded in
      about 28 minutes with three phases side by side.
    - **One full tape is enough for trade-through fills on a bid.** A BUY of the side below the bid, or a SELL of the
      other token above 1 − bid, means a seller reached below the bid. That holds for taker and maker rows alike, so
      the taker-only tape is not needed to tell them apart.
  - **Polymarket gamma by id:** a closed market is returned only with `closed=true`.
  - **Polymarket resolution:** gamma's `umaResolutionStatuses` still reads "proposed" ten days after resolution. The reliable signal is the CLOB `markets/{conditionId}` field `tokens[].winner`.
  - **Polymarket CLOB books:** bids are listed lowest first and asks highest first. Sort them; never take the first row as the best price.
  - **Polymarket taker fee:** shares × rate × p(1 − p), with each market's rate in gamma's `feeSchedule`. Makers pay none.
  - **Polymarket fee change, 2026-11-20 23:59 UTC:**
    - 0.01: crypto (other than BTC 5/15-minute up/down), economics, culture, weather, mentions, and politics outside elections;
    - 0.05: BTC up/down, sports, elections, finance, tech and other;
    - 0: geopolitics.
- **The director role cannot rename or delete files or folders.** Its Bash runs only `lab/tick.py` commands. Put screens of candidate ideas in `screens/` and create an experiment's folder only after its family is chosen. E2's folder began as `E2-funding-spread` and had to be renamed by hand.
  - (director, 2026-11-29 18:37) What ran and what asked for approval (an unattended run cannot give it): single
    commands ran (`ls`, `wc`, `date -u`, `sha256sum <absolute path>`, `git status --short`, `lab/tick.py …`,
    including in the background). Asking for approval: `python -c …`, `git add`/`git commit`, `git check-ignore`, and
    compound commands that `cat` a relative path after `cd`. Read result files with the Read or Grep tools, or with a
    small script run through `--run screens`.
  - (director, 2026-12-04) `mkdir` and `cp` also ask for approval. Create a new experiment's files with the Write
    tool, then check a copied `exp.py` against its source with a single `diff <a> <b>` (it runs).
  - (director, 2026-12-04 15:00) Also asking for approval: `curl`, and `diff` over process substitution
    (`diff <(…) <(…)`). To check how an outside API's records are shaped, write a small notes script and run it with
    `--run screens <notes folder>/<script>.py`; the run is logged. Example:
    `screens/2026-12-04-notes-q-forward-build/probe_tokens.py`, which printed only the shapes of open markets.
  - (director, 2026-12-07) Also asking for approval: `rm`, and `grep` inside a Bash pipe. A single `lab/tick.py`
    command piped to `tail` or `head` runs. **A screen cannot delete stale checkpoints** after a `--fix` changes what
    they hold, so key every per-item checkpoint by the script's hash from the start (as in `screen.py` of
    `screens/2026-12-07-perp-forced-selling/`: `syms-<sha12>/`). Otherwise a rerun mixes old and new results.
- **Building an experiment within a day of the last registration** (director, 2026-12-04, E5):
  - `--register` refuses for 24 hours after the newest experiment's `registered_at` (`ADD_GAP_DAYS` = 1).
  - A `--request director …` queued inside a role run is wiped when the run ends (`tick.py` clears that role's
    requests after a successful run).
  - So the builder sets `--set-review director <a time after the gap>` (any time within 14 days). The next run wakes
    as a "weekly map review" and registers. That run's end pushes the weekly review 7 days on.

- **Mac sleep:** the MacBook sleeps with the lid closed on battery, and nothing local runs. `caffeinate -s` (launchd `com.endless.keep-awake-ac`) keeps it awake on AC. launchd `StartCalendarInterval` plus `RunAtLoad` runs on wake. See `~/agent-hub/platforms/macos-launchd.md`.
- **Phone delivery that works:** ntfy.sh topics from the job itself, at zero tokens.
  - Session-only `CronCreate` jobs die or miss while the session is not live.
  - Desktop scheduled tasks run in separate sessions that are invisible on the phone, and `send_message` from them needs a human approval.
  - This chat is a "side" session (it was opened by another session), so it cannot start new sessions; give Daniel a copy-paste prompt for a top-level session instead.
- **Tokens:**
  - A 99-agent audit plus implementation burned about 13M subagent tokens and hit the 5-hour limit. Don't run multi-agent workflows here unless Daniel asks.
  - Compute-only scripts in the background cost nothing.
  - Plan limits can be read with `mcp__ccd_session_mgmt__get_usage`: 57% of the weekly limit was used on 2026-10-20.
- **Data access:**
  - Binance fapi is keyless and fine from Ukraine, but returns HTTP 451 from US IPs (cloud runners).
  - Binance announcement history is keyless: `https://www.binance.com/bapi/composite/v1/public/cms/article/list/query?type=1&catalogId=48|161&pageNo=N&pageSize=50`.
  - Polymarket is formally blocked in Ukraine; Daniel can access it.
  - Python from python.org needs `certifi` for TLS.
- **Galantra (still open):** Trader v2's monitor may still run there with a Binance key that has Spot trading enabled (`REVOKE.md` #2). Daniel should downgrade or delete that key in the Binance UI.
- **The runs' checkout is shallow** (2026-12-21, director): `git rev-parse --is-shallow-repository` answers true, and `git log` holds only the newest commit. So a screen cannot read the history of committed state, for example E4/E5's `marks.json` (each open position's recorded bid at every tick). A protocol that needs a past recorded quote must read it from a file that keeps rows (`*.jsonl`) or from a public source with `as_of`.
