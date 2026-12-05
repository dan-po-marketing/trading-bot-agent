# Notes: weekly map review, 2026-12-05

The director's reads for the third weekly map review (report `reports/director-20261205-1557.md`). No rule was
replayed. The probe printed no score, winner, odds or price.

## probe_espn.py (work/espn.json): can a public source give the game clock of past games?
Why: family T (late-game leader) had no history screen, because no history held the score and clock beside a quote.
Kalshi keeps 1-minute bid/ask candles and a trade tape for settled game markets (`knowledge/LEARNINGS.md`, Ops). A
source of play times would let a screen know, at each minute, which games were in their last five minutes and who led.

One past date per league; for the first two finished games, the play list's fields.

| League | Date | Scoreboard events | Plays (2 games) | With wall clock | Last period: plays, median gap, max gap |
|---|---|---|---|---|---|
| NBA | 2026-11-20 | 9 | 468, 495 | all | Q4: 120 and 128 plays, 4 s and 3 s, 198 s and 199 s |
| Men's college basketball | 2026-11-20 | 6 (featured only) | 451, 433 | all | H2: 234 and 208 plays, 4 s and 5 s, 232 s and 198 s |
| NHL | 2026-11-20 | 0 | — | — | not checked further |
| NFL | 2026-11-16 | 1 | 184 (from drives) | all | Q4: 50 plays, 45 s, 175 s |
| College football | 2026-11-15 | 1 (featured only) | 173 (from drives) | all | Q4: 61 plays, 41 s, 272 s |

- Every play carries `wallclock`, `period`, `clock` and `homeScore`/`awayScore`. Football keeps its plays under
  `drives.previous[].plays`.
- The last clock values ran down to `0:00`.
- The default scoreboard lists only featured college games; a full slate needs a `groups` filter.

**For the map:** an in-game rule can be replayed on Kalshi at the recorded ask, with the state at a minute taken from
the plays stamped before it. That is the route for a T screen.
