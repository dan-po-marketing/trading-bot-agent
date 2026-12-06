# Screen 33 (2026-12-06): fade early-game swings on Kalshi

S = 33, screen bar t ≥ 2.65 (√(2 ln 33) = 2.644, rounded up). New family U, in-game over-reaction (map, added 12-06). Kalshi is a charter venue since 11-30. One idea, one rule; any variant is a new screen in a new folder. Numbers: `params.json`. Gates: `gates.json`. Run: `screen.py sim` (the only line in `runs`).

## Mechanism
- **Claim.** Before the final period of a US game, when one team's Kalshi price falls sharply within minutes, the fall overshoots: that team wins more often than the ask a buyer pays one minute later, by more than Kalshi's taker fee.
- **Why it could exist.** Augenblick, Lazarus & Thaler (QJE 2024, "Overinference from Weak Signals and Underinference from Strong Signals"; arXiv 2109.09871, section 4.2): on Betfair 2006-2014 (about 260,000 events, first trade a minute, games cut into 24 windows), prices moved more than the uncertainty they resolved. The excess was 0.0018 a window in basketball (48,430 events; "a 3-point move up and then back down"), 0.0009-0.0026 in the other sports. Basketball prices over-reacted early and under-reacted from about the end of the 3rd quarter. An early run is a weak signal of the final result; bettors who read it as decisive sell the trailing team too cheaply.
- **Who pays.** In-game takers who over-infer from early scoring, and the makers who quote along with their flow.
- **Against.** The evidence is a decade old and on another venue. Its average size (a 3¢ move up and back a window) is about a Kalshi taker's cost at mid prices: a fee of about 1.75¢ a contract at 50¢ plus half the quoted width. Large swings are mostly scores, and the same paper finds under-reaction to strong signals. Kalshi's game books are quoted by professional market makers. The lab's lesson from strategies 19, 21, 29, 41 and 44: midpoints are about fair, and a taker pays the cross. Prior about 1%.
- **The number this screen measures.** The fallen team's win rate minus its fill price, in cents a contract, at the ask after the fee (the gates), and at the fill minute's midpoint with no fee (information).

## Data
- **Source: screen 32's downloads, read unchanged** from `screens/2026-12-05-kalshi-late-leader/work/`:
  - `games.json.gz`: 3,208 settled Kalshi games (series KXNBAGAME, KXNHLGAME, KXNFLGAME, KXNCAAFGAME, KXNCAAMBGAME; markets closing 2026-10-06..12-04), each matched to one ESPN game, with both markets' tickers, close times, settlement times and results.
  - `candles/part-*.json.gz`: Kalshi 1-minute candles of each market's yes bid and yes ask closes, from the scheduled start + 30 minutes to the close + 2 minutes (at most 8 hours).
  - `espn/part-*.json.gz`: ESPN plays from the last play before the final period on, each with its wall-clock stamp and period number.
- **Pinned.** The 200 files are pinned by one sha256 of the set (each file's path and sha256, computed as in `probe_coverage.py`), in `params.json` `inputs_sha256`. `screen.py` exits 2 on any other set.
- **Disclosure: the same games as screen 32, different minutes.** Screen 32's rule read quotes only in the final period's last 5 minutes. Its timing check read quotes from up to 12 minutes before a final-period lead change, and its tape read trades only around its fills. None of its numbers measured price moves before the final period. This screen reads only minutes ending at least 2 minutes before the final period's first play. Before this freeze nobody opened those quotes; the probe read timestamps only.
- **Coverage** (`probe_coverage.py`: timestamps, periods and identifiers only; `work/coverage.json`):
  - 3,200 games have an early window. 7 college basketball games lack ESPN wall-clock stamps, and 1 has no window.
  - 229,236 decision minutes in all.
  - Median window: NBA 84 minutes, NHL 88, NFL 108, college football 120, men's college basketball 32.
  - About 2 candles a minute across a game's two markets.

## Rules
1. **Games.** Every game with ESPN plays that carry wall-clock stamps and at least one play in the final period (`final_period`: NBA, NFL and college football 4, NHL 3, men's college basketball 2). B is the earliest wall-clock stamp among the final-period plays: the final period has begun by then, so every minute before it is known at the time to lie before the final period.
2. **Quotes.** A market's quote at time T is the last candle ending at or before T, if that candle ended after T − 600 s (`quote_max_age_s`). Its bid and ask are the candle's yes bid and yes ask closes. A price is valid when it lies strictly between 0 and 1.
3. **Decision minutes.** Every whole minute t from A + 180 s to B − 120 s (`final_margin_s`). A is the candle window's start: the scheduled start + 1,800 s, no earlier than the close + 120 s − 8 h, floored to the minute. Only while the market's close is after t + 60 s.
4. **Signal.** At minute t, for each of the game's two markets, all of these hold:
   - the quotes at t and at t − 180 s (`look_back_s`) are valid, both bid and ask;
   - each of the two quotes is at most 3¢ wide (`spread_max`);
   - the midpoint at t is at least 10¢ (`move_min`) below the midpoint at t − 180 s;
   - the ask at t is 10-90¢ (`ask_min`, `ask_max`).
5. **Fill.** At f = t + 60 s (`fill_delay_s`), buy 50 contracts (`contracts`) of that market's yes (the team that fell) at the ask of the quote at f, if it is valid and 10-90¢. Otherwise there is no fill, and a later signal of the same game may fill.
6. **One position a game.** The game's first filled signal counts. Minutes are taken in time order across all games (ties by event ticker, then market ticker).
7. **Bank.**
   - $2,000 (`bank_usd`) in 40 slots of $50 (`slot_usd`). A signal is skipped ("cap") while 40 positions are open.
   - A position is open from its decision minute to its market's settlement time, or the close + 3,600 s (`settle_fallback_s`) if none is recorded.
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
  - the same positions at the fill minute's midpoint with no fee: the overshoot before costs;
  - the mirror: the team that rose, bought at its own ask at f, in the same games and minutes;
  - the midpoint's move over the 10 minutes after f, and a sale at the bid 10 minutes after f (both fees);
  - t clustered by US Eastern date;
  - P&L by league, size of the fall, fill price, minutes before the final period, and half of the window (before or after 11-05).

## Bar
- `gates.json`. VOID if units < 100.
- Otherwise PASS only if all hold:
  - luck: t ≥ 2.65;
  - stress: stress_pct_month > 0;
  - money: pct_month ≥ 20;
  - one_bet: pct_month_without_best ≥ 10.
- Else FAIL. `VERDICT.json` is the record. A pass on under 50 units would register nothing until repeated on unused data (charter).

## Power
- **Units.** Expected about 1,500-2,500: games of the 3,200 with a window in which a filled signal occurs, less the cap.
- **Luck threshold.**
  - One result held to settlement at a 10-90¢ fill has an sd of about 0.45 a contract.
  - At 2,000 units the standard error of the mean is about 1.0¢ a contract, so luck needs about +2.65¢ a contract after costs.
  - Costs are about 1.7¢ of fee plus about 0.5-1¢ of half the quoted width.
  - So the fallen team must win about 5¢ more than the fill minute's midpoint: about half of a 10¢ fall must come back by the result.
- **Power.** About 50% at a 5¢ overshoot, about 80% at 6¢, and under 5% at 3¢. Three cents is ALT's average excess, if all of it were overshoot.
- **Money at the luck threshold.**
  - 2.65¢ × 50 contracts = $1.33 a game, × about 1,000 games a month ≈ $1,340 a month, +67% a month on $2,000.
  - The stress cost (1¢ × 50 = $0.50 a game) leaves it positive.
  - Luck is the binding gate.
- **If it passes.** A forward stage would need live minute quotes of Kalshi games and live ESPN states, which the lab does not record yet. That design is the lead's decision; nothing is built here.
