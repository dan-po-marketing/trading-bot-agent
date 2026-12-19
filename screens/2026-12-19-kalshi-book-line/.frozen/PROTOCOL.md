# Screen 48: Kalshi game markets against the sportsbook's closing line (family G, new sub-family)

Frozen before any price, quote, trade, line value, score or result of these games was read. The probes read
coverage only. `probe_odds.py` read the key paths and provider names of ESPN's odds objects. `probe_cover.py` read
three things: Kalshi's settled-market counts per series; for 40 games a date on two dates, how many ESPN summaries
carry DraftKings' open and close moneylines; and the format class of the odds strings, which the probe turned into
"-999"-style masks, never digits. It also read the gap between ESPN's scheduled start and the first wall-clocked
play. Neither probe printed a number from an odds field, a price, a score or a winner. Numbers: `params.json`.
Unit: a game (one position at most). S = 48, luck bar t ≥ 2.79.

## Mechanism
- **The idea.** Just before tip-off, a Kalshi game market that offers a team at least 3¢ (after Kalshi's fee) below
  the sportsbook's no-vig closing probability for that team underprices it. Buying it at Kalshi's ask then wins more
  than it costs.
- **Who pays.** Kalshi takers and quoters in less-watched games, whose pre-game price strays from the line that
  bookmakers set. A bookmaker's line is set by risk managers who limit or copy winning bettors. Kalshi's pre-game
  books in college games are thinner and are moved by fans of one team. They keep paying because each game is a new
  market, and a fan's taker order costs the fan nothing to place.
- **The numbers that show they stopped:**
  - `signal_share`: the share of games with a line and quotes in which a team was offered ≥ 3¢ after the fee below the
    line;
  - `brier_book_minus_kalshi`: the closing line's Brier score minus the Kalshi midpoint's, over all such games with a
    yes/no result. A value of 0 or more means the line forecast no better than Kalshi.
- **What is new.** No row of `knowledge/strategies.md` uses a sportsbook line. G's screens compared two prediction
  markets: #38 set a Polymarket bid by Kalshi's bid, and Kalshi was the better forecaster but Polymarket's books did
  not fill; #54 tested locked crosses during games. #21 bought Kalshi sports favourites at a real ask with no outside
  reference (+0.27% a dollar). Here the trade is one Kalshi taker leg, where asks can be filled, and the reference is
  the sportsbook. The "closed kind" of 12-07 (a taker a minute or more behind events, gap under 3¢) does not apply.
  The decision is before the game, and the gap must be ≥ 3¢ after the fee.
- **Sub-family rule.** The last two rows are #67 (measurement, Q) and #68 (E6, Q). This is G, a different family.

## Data
All keyless and public, from a GitHub runner.
- **Kalshi** (`api.elections.kalshi.com/trade-api/v2`; basic tier 20 reads a second published, used at 4 a second,
  above which its listing and candle routes drew HTTP 429, LEARNINGS 2026-11-30):
  - `/markets?series_ticker=S&status=settled&min_close_ts&max_close_ts` for the three series in `params.json`:
    ticker, event, team label (`yes_sub_title`), close time, settlement time, `result`, `settlement_value_dollars`.
    The window's closes (11-03..12-18) are all after the historical cutoff (probe, 12-19: 4,056 men's college
    basketball, 614 NBA and 656 NHL markets).
  - `/markets/candlesticks?market_tickers=A,B&start_ts&end_ts&period_interval=1`: 1-minute candles of both teams'
    markets for the 12 hours up to the tip. A candle exists for a minute in which the quote or a trade changed. Its
    `yes_bid` and `yes_ask` closes are the best bid and ask at the minute's end (`end_period_ts`). Candles carry no
    sizes.
  - `/markets/trades?ticker&min_ts&max_ts`: the trade tape, read only for the size evidence of rule 10. It uses only
    trades before the fill time.
  - Fees: the three series are `quadratic_with_maker_fees` with multiplier 1 (read 12-05 for screen 32): a taker pays
    ceil(0.07 × C × q × (1 − q) × 100) ÷ 100 dollars an order.
- **ESPN's public site API** (`site.api.espn.com/apis/site/v2/sports/<path>/scoreboard?dates=YYYYMMDD[&groups=g]` and
  `/summary?event=<id>`; no published rate limit, so the lab's default of 0.4 requests a second):
  - each game's teams, home and away, and scheduled start;
  - every play's wall clock (UTC);
  - the final winner, read only for the match check;
  - `pickcenter`: the DraftKings entry's `moneyline.home.close.odds` and `moneyline.away.close.odds`, American odds
    strings such as "-150" or "+130" ("OFF" when there was no line), and the same under `open`.
  - Coverage (probe, 40 games a date on 11-15 and 12-06): DraftKings open and close on 32 and 33 of 40 men's college
    basketball games, and on every NBA (9, 7) and NHL (5, 6) game. Every summary carried wall clocks. The first play
    came a median of 154-159 s after the scheduled start in college basketball, and about 510-655 s in the NBA and
    NHL.
- **Point in time.**
  - **Tip W0:** the earliest wall clock among the game's first 10 wall-clocked plays (`tip_plays`).
  - **Decision T:** W0 − 180 s (`decide_before_tip_s`), rounded down to a whole minute. Kalshi's quotes at T are the
    last candles ending at or before T. The fill uses the quote at F = T + 60 s, still before the tip.
  - **The closing line is taken at the tip,** so it can hold up to about 3-4 minutes of line moves after T. That is a
    small look-ahead that favours the rule; it is stated here, not removed. The `open` line, set earlier, is reported
    as information.
  - **Timing look-ahead.** A live trader does not know W0 in advance. The rule stands for "decide when the teams take
    the floor"; no price or line after T is used.
  - If ESPN had stored a live line as "close", the line would sit far from Kalshi's pre-game midpoint. That case is
    the void condition `line_far_share`.
  - Results are read only to score positions already fixed.

## Rules
1. **Universe.** Every settled market in the three series of `params.json` with a close time in
   [2026-11-03 00:00, 2026-12-19 00:00) UTC. An event (a game) is kept when it has exactly two markets.
2. **Matching to ESPN.** This is screen 32's rule 2, unchanged. For each kept event, ESPN's scoreboard of its league
   is read for the date in its event ticker, with men's college basketball's `groups` 50.
   - Names are normalized: lower case; `&` → `and`; dots, apostrophes, brackets and dashes → spaces; `st` and `saint`
     → `state`.
   - A Kalshi team label scores against an ESPN team:
     - 1.0 if equal to its location, display name, short name, nickname, abbreviation or location + nickname;
     - 0.95 if the ticker's team code equals the ESPN abbreviation;
     - 0.9 if one is a prefix of the other;
     - else the best `difflib` ratio.
   - A game's score is the lower of its two teams' scores, in the better orientation. The best-scoring ESPN game is
     the match if its score is ≥ 0.8 and beats the next game's by ≥ 0.1.
   - An ESPN game claimed by two events matches neither. It must be flagged completed.
   - Each Kalshi market is tied to ESPN's home or away team.
3. **Line.** From the summary's `pickcenter`, the entry whose provider name is "DraftKings": the home and away close
   odds strings.
   - American odds o convert to an implied probability: −o → o ÷ (o + 100); +o → 100 ÷ (o + 100); "EVEN" → 0.5.
   - The no-vig probabilities are p_home = i_home ÷ (i_home + i_away) and p_away = 1 − p_home.
   - A game with no DraftKings entry, or either string missing or not a number, has no line (`no_line`).
   - The same is computed from the `open` strings, for information only.
4. **Tip and times.** W0, T and F as in Data. A game with no wall-clocked play is excluded (`no_wallclock`). A
   summary that fails to download after retries counts as `espn_failed`.
5. **Quote at time t** for a market: its last candle ending at or before t and after t − 43,200 s
   (`quote_max_age_s`). A side's price is valid if 0 < price < 1.
6. **Price to back a team X at t** (Y is the other team's market):
   - via YES of X: the YES ask of X;
   - via NO of Y: 1 − the YES bid of Y.
   - The route is the cheaper valid one; on a tie, YES of X. With neither valid, X cannot be backed at t.
7. **Edge at T** for team X with back price a: e = p_X − a − fee(a) ÷ C, where C = 20 contracts (`contracts`) and
   fee(a) = ceil(0.07 × 1 × C × a × (1 − a) × 100) ÷ 100.
8. **Signal.** A team X with a in [0.10, 0.90] and e ≥ 0.03 (`edge_min`). If both teams qualify, take the larger e;
   on a tie, the home team.
9. **Fill at F = T + 60 s.** Only if both markets' close times are after F. The price q is that of the same route as
   at T, read at F; it must be valid and ≤ a + 0.01 (`limit_add`: a limit order at a + 1¢ takes the best price
   however low). Otherwise there is no position (`no_quote_at_fill`, `moved`, `closed`).
10. **Size.** The contracts that takers bought on the same route at a price ≤ q in [F − 600 s, F] are the evidence:
    - for YES of X, trades on X with `taker_side` "yes" and a YES price ≤ q;
    - for NO of Y, trades on Y with `taker_side` "no" and a NO price ≤ q.
    - The position is min(20, evidence) contracts, rounded down to whole contracts. Below 1 there is no position
      (`no_size`).
11. **Bank: $150** (`bank_usd`).
    - A position's cost is contracts × q + fee. It is open from F to its settlement time (`settlement_ts` of its
      market; else close + 3,600 s).
    - A fill is taken only if the costs open at F plus its own cost are ≤ $150; else `cap`.
    - Games are taken in order of F.
12. **Payout** per contract:
    - YES of X: $1 if X's `result` is "yes", 0 if "no";
    - NO of Y: $1 if Y's `result` is "no", 0 if "yes";
    - otherwise the YES settlement value (a void game), or 1 minus it for NO.
13. **Match check** (`mismatch_share`): among matched games with a yes/no result and an ESPN winner, the share whose
    ESPN winner's market did not settle "yes".
14. **Line check** (`line_far_share`): among games with a line and valid YES bid and ask on the home market at T, the
    share with |p_home − that market's midpoint| > 0.20 (`line_far`).
15. **Results** (`sim`): the metrics below over the positions, at primary and stress costs.

## Costs
- **Primary:** the price q at F (top of book), plus Kalshi's taker fee per order (rule 7, at the position's
  contracts). No other fee. Settlement is free, and interest on balances is not counted.
- **Stress:** every fill 1¢ worse (q + 0.01, `stress_add`), with the fee recomputed at that price. This also stands
  for walking past the top level, since candles carry no sizes. The positions themselves are those of the primary
  run.

## Control
Cash: the luck gate's t is against zero. Beating 0 after the ask and the fee means beating the market's own price.
Information only, not gates:
- the same positions valued at the midpoint of the route's market at F, with no fee: the gain before costs;
- the opposite team in the same games at its back price at F: the placebo;
- the signal recomputed with the `open` line;
- the Brier scores of the line and of Kalshi's midpoint on all games;
- P&L by league, by edge band and by route;
- the size evidence.

## Bar
- **Unit:** a game with a position. **VOID** if any of these holds:
  - units < 30;
  - `mismatch_share` > 0.03 (rule 13);
  - `line_far_share` > 0.05 (rule 14);
  - `espn_failed_share` > 0.05 or `candles_failed_share` > 0.05 (downloads that failed after retries, over matched
    games).
- **luck:** t ≥ 2.79, the t of the per-game P&L in dollars at primary costs against zero, with standard errors
  clustered by US Eastern date of T (`c.clustered_t`).
- **stress:** stress_pct_month > 0.
- **money:** pct_month ≥ 20.0. This is the total primary P&L ÷ $150 ÷ months × 100, with months = 46 days
  (`window_days`, the close window) ÷ 30.4375. Idle time counts.
- **one_bet:** pct_month_without_best ≥ 10.0: the lowest pct_month after removing the best game, the best US Eastern
  date (its total) or the best ISO week (its total).
- **Real, too small:** luck passes, money fails, and P&L is above zero.
- `results.json` also reports:
  - `usd_month`, `bank_usd` and every count of rules 1-14;
  - the win rate, the mean fill, the win rate minus the mean fill in cents, and the per-game t without clustering;
  - `signal_share`, `brier_book`, `brier_kalshi`, `brier_book_minus_kalshi` and its t (clustered by date);
  - the splits named under Control, and the largest position's contracts.

## Power
- **Supply.** The probes found 2,028 men's college basketball, 307 NBA and 328 NHL games in the window, about 2,660
  in all. About 80% of college games and all NBA and NHL games carry a DraftKings line, so expect about 2,200 games
  with a line and quotes.
- **Signal share.** It is unknown before the data. At 5-15%, after `moved`, `no_size` and `cap`, expect about 80-300
  units. Below 30 the screen is void, which itself says the strays are rare.
- **One unit.** 20 contracts at about 50¢ ($10) pay about +$10 or −$10, so the sd is about $10 (0.48 a contract). A
  true edge of d a contract after costs gives t ≈ d ÷ 0.48 × √n.
  - For an 80% chance at t ≥ 2.79 the screen needs d ≈ 3.63 × 0.48 ÷ √n: about 17¢ at n = 100, 12¢ at 200 and 10¢ at
    300.
  - So it answers firmly only for large strays. #38's Polymarket strays against Kalshi made +13.4% a dollar, about 7¢
    a contract at the midpoint. At that size the screen would show t ≈ 2-2.5 at 200-300 units and would fail the luck
    gate. That gap is a known limit of history, not a reason to lower the bar.
- **Money.** At d = 10¢, 250 units of 20 contracts make about $500 in 1.51 months on $150, about +220% a month. The
  money gate binds only if the units are very few.
- **Forward, if it passes.** Units needed = ((bar + 0.84) × sd ÷ mean)², with the screen's own mean and sd at stress
  costs and its units a day, within 180 days. A Kalshi experiment would read the same candles, lines and tapes in
  arrears. A pass on fewer than 50 units registers nothing (charter, "Small samples").
