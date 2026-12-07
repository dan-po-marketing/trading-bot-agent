# Screen 36 (2026-12-07): late-game momentum on Kalshi

S = 36, screen bar t ≥ 2.68 (√(2 ln 36) = 2.677, rounded up). New family W, in-game under-reaction late (map, added 12-07). Kalshi is a charter venue since 11-30. One idea, one rule; any variant is a new screen in a new folder. Numbers: `params.json`. Gates: `gates.json`. Run: `screen.py sim` (the only line in `runs`).

## Mechanism
- **Claim.** In the final period of a US game (and overtime), when one team's Kalshi price rises sharply within minutes, the rise falls short: that team wins more often than the ask a buyer pays one minute later, by more than Kalshi's taker fee.
- **Why it could exist.** Augenblick, Lazarus & Thaler (QJE 2024, "Overinference from Weak Signals and Underinference from Strong Signals"; arXiv 2109.09871, section 4.2): on Betfair 2006-2014, prices over-reacted to weak signals early in games and under-reacted to strong signals late; in basketball from about the end of the 3rd quarter. A late scoring run or lead change is a strong signal of the final result; bettors who still expect a comeback keep backing the team that fell, and holders of the team that rose sell into the run, so the price stops short of the new chance.
- **Not yet tested.** Strategy #49 (screen 33) tested the early half of this paper (fading falls before the final period, family U). Strategy #48 (screen 32) bought the team ahead at 95-98.5¢ in the last 5 minutes, a price level held for cash, not a move (family T). No strategy row buys a late rise.
- **Who pays.** In-game takers who back the team that just fell late in the game, holders of the risen team who take profit into the run, and the makers who quote along with their flow.
- **The number that shows whether they pay.** The risen team's win rate minus its fill price, in cents a contract, at the ask after the fee (the gates); at the decision minute's midpoint with no fee (the "before costs" line); and the midpoint's continuation over the 3 and 10 minutes after the fill (information).
- **Against.** Kalshi's game books are quoted by professional market makers, and a taker pays about 2.2¢ a contract at mid prices (half a 1-2¢ quote plus a fee of about 1.5¢). Screen 33's slices (read after its verdict, information) showed the early over-reaction shrinking toward the final period: the fallen team made +3.30¢ a contract at the midpoint 60 or more minutes before the final period and +0.12¢ in the last 30 minutes before it. Screen 32 found leaders at 95-98.5¢ in the last 5 minutes priced about fairly (−0.63¢ at the ask, +0.10% a dollar at the midpoint), which a strong late under-reaction would have made cheap. Prior about 1% that this screen passes.

## Data
- **Source: screen 32's downloads, read unchanged** from `screens/2026-12-05-kalshi-late-leader/work/` (the same set screen 33 read):
  - `games.json.gz`: 3,208 settled Kalshi games (series KXNBAGAME, KXNHLGAME, KXNFLGAME, KXNCAAFGAME, KXNCAAMBGAME; markets closing 2026-10-06..12-04), each matched to one ESPN game, with both markets' tickers, close times, settlement times and results.
  - `candles/part-*.json.gz`: Kalshi 1-minute candles of each market's yes bid and yes ask closes, from the scheduled start + 30 minutes to the close + 2 minutes (at most 8 hours).
  - `espn/part-*.json.gz`: ESPN plays from the last play before the final period on, each as [wall-clock stamp, running maximum of the stamps, period number, clock text, home score, away score]. This screen reads the stamps, periods and clock texts; it never reads a score.
- **Pinned.** The 200 files are pinned by one sha256 of the set in `params.json` `inputs_sha256` (computed as in `probe_coverage.py`; the same value screen 33 pinned). `screen.py` exits 2 on any other set.
- **What earlier rules read in these files (disclosure).**
  - Screen 32's rule read the leader's ask at each minute of the final period or overtime with 0:01-5:00 on the clock and filled at 95-98.5¢. Its timing check read the old leader's quotes around final-period lead changes and printed only reaction delays; its tape read trades around its own fills.
  - Screen 33 read only minutes ending at least 2 minutes before the final period.
  - This screen reads the whole final period and overtime and fills only at 10-90¢, so none of its positions can be one of screen 32's (95-98.5¢). No earlier number measured price rises in the final period or their outcomes. Before this freeze nobody opened the final-period quotes for this rule; the probes read timestamps, periods and clock texts only.
- **Coverage** (`probe_coverage.py`; `work/coverage.json`): 3,095 games have a late window (NBA 388, NHL 420, NFL 116, college football 751, men's college basketball 1,420; 105 have none, 7 lack wall clocks); 147,917 decision minutes, 47,490 of them with 5:00 or less on the clock; median late window 30-57 minutes by league; about 2 candles a minute across a game's two markets.
- **Self-test before the freeze** (`probe_selftest.py`, synthetic games only): rules 2-5 and 9 checked on hand-made quotes and plays; it printed "all ok".

## Rules
1. **Games.** Every game with ESPN plays that carry wall-clock stamps and at least one play in the final period (`final_period`: NBA, NFL and college football 4, NHL 3, men's college basketball 2). B is the earliest wall-clock stamp among the final-period plays.
2. **Quotes.** A market's quote at time T is the last candle ending at or before T, if that candle ended after T − 600 s (`quote_max_age_s`). Its bid and ask are the candle's yes bid and yes ask closes. A price is valid when it lies strictly between 0 and 1.
3. **Decision minutes.** Every whole minute t from B + 120 s (`start_lag_s`, rounded up to the minute) while some market of the game closes after t + 60 s. A minute is a decision minute only if the game state at t − 60 s (`state_lag_s`) is in progress: the latest play whose running-maximum stamp is at or before t − 60 s is in the final period or overtime (period from `final_period` to `max_period`) with more than 0 seconds on its clock (the NHL's clock counts up: seconds left = `period_len_s` or `ot_len_s` minus the clock). Minutes after the game's last play or between regulation and overtime are therefore skipped. A market whose close is at or before t + 60 s is not considered at t.
4. **Signal.** At decision minute t, for each of the game's two markets, all of these hold:
   - the quotes at t and at t − 180 s (`look_back_s`) are valid, both bid and ask;
   - each of the two quotes is at most 3¢ wide (`spread_max`);
   - the midpoint at t is at least 10¢ (`move_min`) above the midpoint at t − 180 s;
   - the ask at t is 10-90¢ (`ask_min`, `ask_max`).
5. **Fill.** At f = t + 60 s (`fill_delay_s`), buy 50 contracts (`contracts`) of that market's yes (the team that rose) at the ask of the quote at f, if it is valid and 10-90¢. Otherwise there is no fill, and a later signal of the same game may fill.
6. **One position a game.** The game's first filled signal counts. Minutes are taken in time order across all games (ties by event ticker, then market ticker).
7. **Bank.**
   - $2,000 (`bank_usd`) in 40 slots of $50 (`slot_usd`), as in screen 33. A signal is skipped ("cap") while 40 positions are open. The largest number open at once is reported.
   - A position is open from its decision minute to its market's settlement time, or the close + 3,600 s (`settle_fallback_s`) if none is recorded.
   - Size: 50 contracts at 10-90¢ is at most $45 plus the fee. Screen 32's tape check found takers buying a median 3,660 contracts at or under its fill price within a minute of its late-game fills, so 50 contracts sits well inside what late-game Kalshi books absorbed.
8. **Held to settlement.**
   - Pays $1 a contract on "yes" and $0 on "no", or the recorded settlement value if it is another value in 0-1.
   - A position with neither is "unresolved": counted, and left out of P&L.
9. **P&L.** P&L of a position = 50 × (payout − q) − fee(q), where q is the fill ask.
10. **Units.** The unit is the game; units = positions with a payout.
11. **Month.** The window is 60 days (`window_days`) = 1.971 months of 30.4375 days (`month_days`).
12. **Monthly figures.** pct_month = total P&L ÷ $2,000 ÷ 1.971 × 100; usd_month = total P&L ÷ 1.971; stress_pct_month the same at stress costs.
13. **pct_month_without_best.** pct_month after removing the largest of these, if positive: the best game's P&L, the best US Eastern date's sum, the best ISO week's sum.

## Costs
- **Primary.**
  - Fill at the recorded ask of the minute after the decision (charter: decide on one snapshot, fill on the next).
  - Plus Kalshi's taker fee per order: ceil(0.07 × 50 × q × (1 − q)) to the cent, which is $0.88 (1.76¢ a contract) at 50¢.
- **Stress** (`stress_add`): every fill 1¢ dearer, with the fee at that price.
- No maker fills, no rebates, no exit before settlement.

## Control
- **Cash.** t is the mean of the per-game P&L over its standard error. One position a game makes games independent units: their results are separate games.
- **Information only, not gates:**
  - the same positions at the decision minute's midpoint with no fee (the "before costs" line, as screen 35's lesson asks), and at the fill minute's midpoint with no fee;
  - the mirror: the team that fell, bought at its own ask at f, in the same games and minutes;
  - the midpoint's move over the 3 and 10 minutes after f (`info_after_s`), and a sale at the bid then with both fees;
  - t clustered by US Eastern date;
  - P&L by league, size of the rise, fill price, clock left at the decision (over 5:00 or 5:00 or less, `clock_split_s`), and half of the window (before or after 11-05).

## Bar
- `gates.json`. VOID if units < 100.
- Otherwise PASS only if all hold:
  - luck: t ≥ 2.68;
  - stress: stress_pct_month > 0;
  - money: pct_month ≥ 20;
  - one_bet: pct_month_without_best ≥ 10.
- Else FAIL. `VERDICT.json` is the record. A pass on under 50 units would register nothing until repeated on unused data (charter).

## Power
- **Units.** Expected about 1,200-1,900: games of the 3,095 with a late window in which a filled signal occurs (screen 33's early windows gave 1,781 of 3,200; late prices move more per minute, but a 10-90¢ ask keeps only games still in doubt).
- **Luck threshold.**
  - One result held to settlement at a 10-90¢ fill has an sd of about 0.45 a contract.
  - At 1,500 units the standard error of the mean is about 1.16¢ a contract, so luck needs about +3.1¢ a contract after costs.
  - Costs are about 1.5¢ of fee plus about 0.7¢ of half the quoted width.
  - So the team that rose must win about 5.3¢ more than the fill minute's midpoint.
- **Power.** About 50% at a 5.3¢ shortfall of the rise, about 80% at 6.3¢, and about 2% at 3¢.
- **Money at the luck threshold.**
  - 3.1¢ × 50 contracts = $1.55 a game, × about 25 games a day × 30.4 days ≈ $1,180 a month, +59% a month on $2,000.
  - The money bar alone needs about +1¢ a contract after costs: $400 a month ÷ (50 contracts × 25 games × 30.4 days).
  - The stress cost (1¢ × 50 = $0.50 a game) leaves it positive at the luck threshold.
  - Luck is the binding gate.
- **If it passes.** A forward stage can run in arrears without a recorder: after each tick, the rule reads Kalshi's 1-minute candles of games settled since the last tick and ESPN's play-by-play, both keyless from runners. It would register under the charter's deadline-stage rule only if its power arithmetic allows; that is decided after the verdict, not here.
