# Screen 2026-11-27: Kalshi's price as a signal for Polymarket's heavy sports favourites (family G, one leg)

Written by the director on 2026-11-27 between about 10:20 and 10:45 UTC, before any price from the window below was
downloaded. Three probes ran first (`probe.py`, `probe2.py`, `probe3.py`). They read field names, league coverage,
live order books and team names only. No historical price was compared with any outcome, and no settled market's
price or result was printed.

This is a development screen (charter, "Funnel"). It never counts toward any bar. It is screen S = 22, so it passes
only at t ≥ max(2, √(2 ln 22)) = 2.49.

The director role cannot run `git commit`. Every phase of `screen.py` therefore first appends this file's sha256 and
the time to `protocol-hashes.jsonl` in this folder, which the workflow commits, so any later edit would show.

## Why this screen
- **A mechanism not yet in `knowledge/strategies.md`:** cross-venue information. The lab has never used one venue's
  price as a signal for trading on another. Family G ("cross-venue prediction markets") has never been tested.
- **Rank:** G is the top of the map (2% ÷ 2 weeks = 1.0). Earlier runs did not screen it, for two reasons:
  - its locked pair needs a Kalshi account, which Daniel cannot open;
  - a one-legged trade looked underpowered on a rough count (report `director-20261126-0505.md`).
  This screen tests the one-legged design: Polymarket is the venue, and Kalshi's public prices are only a signal. The
  power question is answered with real counts below, under "Power", and registration needs it to hold.
- **Five rules:**
  - **Venue:** Polymarket.
  - **Family limit:** no live experiment in G.
  - **Pivot rule:** not triggered.
  - **Not a repeat:** a new mechanism.
  - **Data:** Kalshi's and Polymarket's public routes answer keyless from a US runner (probes 11-21, 11-22 and today).
  - **Not an excluded design:** the exclusion covers single-feature taker rules on Polymarket midpoints. This rule
    uses another venue's executable price as its signal. Its fills are resting-order fills, each evidenced by a real
    trade.

## Hypothesis
Kalshi and Polymarket price the same US games.
- **Kalshi's books are tighter.** The probe saw live heavy-favourite spreads of about 3¢ on Kalshi's college
  basketball, against a median of 8¢ on Polymarket's (54 books; only 11% at 1¢).
- **Who pays:** Polymarket sellers who sell a heavy favourite below the price Kalshi's buyers are paying at the same
  time. They are impatient or uninformed.
- **Why the gap can persist:** the two venues serve different people. Kalshi is open only to US residents, and
  Polymarket blocks the US. So little capital can hold both legs of an arbitrage.
- **The trade:** when Polymarket's midpoint for a heavy favourite sits at least 2¢ below Kalshi's bid, rest a bid on
  Polymarket 1¢ below Kalshi's bid, and hold to the result.
- **It also keeps the favourite premium.** #29 and #32 found heavy favourites about 2-3¢ cheap at Polymarket's midpoint.
- **What could kill it:**
  - adverse selection, as in #20, #26 and #32: a resting bid fills when someone sells, and selling comes with bad
    news;
  - a stale Kalshi quote;
  - wide Polymarket books, whose midpoint is not a price anyone can trade at.

## Data (keyless GET, reachable from a US runner)
**Kalshi** (`api.elections.kalshi.com/trade-api/v2`, the lab's 15 requests a second):
- **Markets:** `/markets?series_ticker=<S>&status=settled&min_close_ts&max_close_ts` for KXNBAGAME, KXNHLGAME,
  KXNFLGAME, KXNCAAFGAME, KXNCAAMBGAME and KXNCAAWBGAME. A game is an `event_ticker` with exactly two markets, one per
  team.
  - Team code: the market ticker's last part (`…-DET`).
  - Team name: `yes_sub_title`.
  - `occurrence_datetime`: the game's expected end.
  - `open_time`.
- **Quotes:** `/series/<S>/markets/<T>/candlesticks?period_interval=1` from S − 27 h to S − 2 h. These are 1-minute
  candles with the YES bid and ask at each minute's close.
- **Reach:** the historical cutoff for settled markets and trades is 2026-09-28 (`/historical/cutoff`), so the window
  starts after it and every Kalshi request uses the live routes.

**Polymarket** (the calls and code of screen #32):
- **Games:** gamma `/events?tag_slug=sports`, by end date in 6-hour slices. A game is one `gameId` with one
  two-outcome `moneyline` market.
  - Leagues: `sport.sport` ∈ {nba, nhl, nfl, cfb, cbb, cwbb}.
  - Start S: the market's `gameStartTime`.
  - Tick: `orderPriceMinTickSize`.
  - Fee rate: `feeSchedule.rate`.
  - Outcome: the final `outcomePrices` (1, 0, or 0.5 for a void); unresolved markets are dropped and counted.
- **Midpoints:** CLOB `/prices-history?market=<token 0>&fidelity=1` from S − 27 h to S − 1 h. At each decision time
  T, take the last point at or before T, if it is at most 60 minutes old.
- **Trades:** Data API v2 `/v2/trades?condition=<conditionId>&taker_only=false`, the whole tape newest first, until it
  reaches S − 27 h. It holds every fill, taker and maker rows. Rows from S − 26 h to S − 1 h are kept.
- **Cache:** `experiments/_screens/cache/2026-11-27-kalshi-signal/`, which git ignores.

## Universe and matching (names and times only, fixed before any price)
**Window:**
- Polymarket games with S from **2026-09-29 00:00 to 2026-11-25 00:00 UTC** (57 days).
- Kalshi markets that closed from 2026-09-28 to 2026-11-27.
- Halves are split at 2026-10-28.

**Matching:**
- **Name normalization:** lower case; "&" becomes "and"; apostrophes are dropped; "st" or "st." at the end of a word
  becomes "state"; any other non-alphanumeric character becomes a space.
- **Candidates:** for each Kalshi game, the Polymarket games of the same league (KXNBAGAME→nba, KXNHLGAME→nhl,
  KXNFLGAME→nfl, KXNCAAFGAME→cfb, KXNCAAMBGAME→cbb, KXNCAAWBGAME→cwbb) with S from 8 hours before Kalshi's
  `occurrence_datetime` up to it.
- **Names of a Polymarket outcome:** the outcome string. Add the `name`, `alias`, `abbreviation` and "alias name" of
  every team entry linked to it. An entry is linked when the outcome equals one of these strings, or contains both the
  name and the alias.
- **Score of a Kalshi team against an outcome:**
  - 2 if its name or code equals one of the outcome's names;
  - 1 if its name is the first words of the outcome string;
  - else 0.
  - Each team takes its best-scoring outcome. A tie between the two outcomes counts as no match for that team.
- **Valid candidate:** the two teams take different outcomes, or one team takes an outcome and the other matches
  neither ("weak"; the other team takes the other outcome). The candidate's score is the sum of the two scores.
- **The match:** the unique best-scoring valid candidate. A tie drops the Kalshi game as ambiguous. A Polymarket game
  claimed by two Kalshi games is dropped from both.
- **Counts:** each league's numbers of matched, weak, ambiguous and unmatched games are reported.

## Rules
**Decision times:** hourly T on the hour, from S − 26 h to S − 2 h (25 a game), as in #32.

**Kalshi quote at T, for each team X:**
- the last candle ending at or before T with both a YES bid kb and a YES ask ka;
- valid if the candle is at most 120 minutes old, the market opened at or before T, 0 < kb < ka < 1, and
  ka − kb ≤ 0.05;
- Kalshi's mid is km = (kb + ka) / 2.

**Polymarket midpoint at T for X:** pm, from token 0's history (1 − the value for token 1).

**Signal at T:** for the team X with a valid Kalshi quote and km in [0.85, 0.97], all of:
- kb − pm ≥ 0.02 (Polymarket's midpoint at least 2¢ below Kalshi's bid);
- |km − pm| ≤ 0.15 (a guard against a mismatched or dead book).

**Order:**
- a Polymarket bid for X at L = kb − 0.01, rounded down to the market's tick (0.01 when missing);
- $20 of shares (20 / L);
- it rests from T to T + 1 h.

**Fill (honest trade-through, screen #32's rule):**
- In (T, T + 1 h], the full tape must show a buy of X's token at a price below L, or a sale of the other token at a
  price above 1 − L. Either way, someone sold X below our bid.
- **Filled shares:** the sum of those rows' sizes, capped at 20 / L. Partial fills are kept.
- **Price:** L plus Polymarket's taker fee, rate × L × (1 − L) a share. Counting every fill as if we had taken is
  conservative.

**Position:**
- **One a game:** the first decision time whose order fills.
- **Repeats:** an unfilled order is cancelled at T + 1 h. The next hour may place a new one if the signal holds again.
- **Held to the result:** pays 1 a share for a win, 0 for a loss, 0.5 for a void.

**Bank:**
- $1,000. A position uses free cash, as in #32.
- A position is cut to the free cash when cash is short, and skipped when none is free.
- Its money returns at the market's close.

## Costs
- **Primary:** L + the taker fee, as above. The full tape must show a seller strictly below L.
- **Stress:**
  - the tape must show a seller at least 1¢ below L (≤ L − 0.01);
  - the price is L + 0.005 + the taker fee.
- **Maker fees:** Polymarket charges makers nothing. The taker fee is added anyway, as a cost.

## Control
- **The luck gate's control is cash** (t against zero), as in every earlier screen.
- **Mechanism control (gate 5): the same order with no gap condition.**
  - At every decision time where a team's Kalshi mid is in [0.85, 0.97] and the guard holds, rest the same bid
    (L = kb − 0.01).
  - Use the same fill rule, price and one position a game.
  - The signal must beat it.

## Gates (all must hold for PASS-SCREEN)
1. **Luck:** net a dollar at primary costs > 0, with min(t by date, t by game) ≥ **2.49**. Dates are game start dates
   in UTC, and same-date positions are clustered.
2. **Stress:** net a dollar at stress > 0.
3. **Money:** the bank makes at least +5% a month on $1,000, pro-rated over the 57 days.
4. **Not one bet:** still at least +2.5% a month without the best date.
5. **Mechanism:** the signal's net a dollar is above the mechanism control's.

**VOID** if:
- fewer than 150 primary positions; or
- more than 10% of matched games lack a Polymarket history, a Kalshi candle set for either team, or a complete tape.

**Information only** (never a gate):
- At the first signal of each game, returns at Polymarket's midpoint, at Kalshi's mid and at Kalshi's bid.
- The return at Polymarket's midpoint of games with a favourite in band that never signalled.
- A taker at pm + 2¢ plus fee on signalled games.
- Fill rates.
- Cuts by league, gap size (2-3¢, 3-5¢, ≥ 5¢), hours to start, halves, and strong or weak match.

## Power
- **Supply** (probe 2, counts only): the six Kalshi series settled about 4,000 games in the window. Men's and women's
  college basketball (from 11-01) add about 90 a day.
- **Matching** (probe 3, a 4-day sample): NBA 26 of 26, NHL 31 of 31, NFL 12 of 12, college football 100 of 125, men's
  college basketball 170 of 185, women's 169 of 187.
- **Expected positions, an estimate:** about a third of matched games have a heavy favourite. Perhaps 20-40% of those
  signal, and about half of the orders fill. That gives roughly 150-300 positions.
- **What the screen can see:** at a standard deviation of about 0.3 a dollar for 85-97¢ bets, it sees only an edge of
  about 4-6% a dollar (t ≥ 2.49). So it is a test for a large effect, and also a count of how often the venues
  disagree.
- **Registration, beyond the gates:** a 42-day forward stage must have ≥ 80% power at t ≥ 2.0 at the screen's net a
  dollar. The computation uses:
  - positions a day from 11-03 to 11-24, when all six leagues played;
  - the screen's standard deviation;
  - power = Φ(e·√(42·r)/s − 2.0), with e the screen's net a dollar, r positions a day and s the standard deviation.
  - If it fails, the idea is not registered, even after a pass.

## Verdict and what follows
- **`results.json` and `RESULT.md` hold every number.**
  - The verdict becomes a "Dev screen" row in `knowledge/strategies.md` and a reason in `knowledge/plain.json`.
  - G's map row and P are revised.
- **A PASS that also meets the power condition** may be registered as an experiment in this run, under the charter's
  "Scale" rules.
- **A FAIL or VOID closes the one-legged design** for the map. The reason class is set by the result:
  - `no_signal` if signalled games do no better at the midpoint than unsignalled ones;
  - `costs` if they do, but fills and fees erase it;
  - `no_answer` if void.
