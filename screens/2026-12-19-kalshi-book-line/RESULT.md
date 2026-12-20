# Screen 48 result: Kalshi game markets against DraftKings' closing line

**Verdict (`VERDICT.json`, 2026-12-20 00:50:08 UTC): VOID: units 4 < 30.** No pass gate was judged. S = 48, bar t ≥ 2.79
(2.7825). Class for `knowledge/plain.json`: `no_answer` (a void).

Frozen 2026-12-19 18:48:11 UTC (`screen freeze: 2026-12-19-kalshi-book-line 0acda54ab281`), no `--fix`. Runs: `list` 1,
`espn` 7 (each stops itself after 17 minutes and resumes), `candles` 3, `sim` 1 (2026-12-20 00:49:59 UTC). The last
two `espn` runs and the last `candles` run were made by the director on 12-20.

## What the data held
- 2,663 two-market events in the three series closed 11-03..12-18; 2,625 matched to ESPN (33 no match, 5 not completed).
- The match check: 0 of 2,625 games had ESPN's winner disagree with Kalshi's result. ESPN summaries failed 0, candles
  failed 0.
- 1,997 games had a DraftKings closing line (621 had none, 7 had no wall clock); all 1,997 had a Kalshi quote at T.
- The line check: 0 of 1,953 games had the line more than 20¢ from Kalshi's home midpoint at T.

## The signal was almost never there
- **`signal_share` 0.003:** 6 of 1,997 games offered a team ≥ 3¢ after the fee below the closing line. 2 had no size
  on the tape (`no_size`), so 4 positions, all men's college basketball longshots at 13-17¢, all via YES.
- Positions: 1 won of 4. P&L +$7.28 (stress +$6.44; at the midpoint before fees +$8.60); by the formula +3.21% a month
  on $150 ($4.82 a month), stress +2.84%, t 0.51 (clustered by date; 0.37 unclustered), −4.02% a month without the
  best game. These numbers are on 4 units and mean nothing; the screen is void.
- **`brier_book_minus_kalshi` +0.00027 (t 1.03) on 1,953 games:** DraftKings' closing line (Brier 0.18136) forecast no
  better than Kalshi's pre-game midpoint (0.18109). This is the mechanism's own "who pays" number, and it says nobody
  pays: Kalshi's pre-game prices already sit on the bookmakers' line.
- Information only: the same rule with the **opening** line (an earlier, staler line) took 332 positions at −1.79¢ a
  contract after the fee. The placebo (the other team in the 4 games) lost $9.86.

## What it means
- On this window, Kalshi's pre-game game prices did not stray from the sportsbook's closing line by enough to trade:
  0.3% of games, against the 5-15% the power section hoped for.
- A screen that needs 30 units at that rate needs about 10,000 games with a line, about 7.5 months of these three
  leagues. And over all 1,953 scored games, Kalshi's midpoint was not the worse forecaster.
- **Revive only if** a later window shows strays of ≥ 3¢ after the fee in ≥ 2% of games with a line (here 0.3%), or
  the line forecasting better than Kalshi's midpoint (here +0.00027 Brier, t 1.03, the wrong way).
