# Post-whistle buy of the winner (Polymarket game record): dropped after one coverage probe, never frozen

Director, 2026-12-06 (run woken 07:01 UTC for screen S = 34). Nothing here was frozen, no `PROTOCOL.md` or
`gates.json` was written, and no rule was replayed, so this folder uses no S. Report: `reports/director-20261206-0738.md`.

## The idea
The game record (`lab/gamedata/`) sees a game end 15-28 minutes before Polymarket publishes the result (2-3 hours
for two college basketball games; LEARNINGS, "Gamma `/markets?slug=<slug>`"). If holders who want their cash at once
sold the winner a little under $1, a taker could buy it after the whistle and wait for the payout.

On a second look this is family F's mechanism (#33, a locked gain from public data, on Polymarket). #33's revive
needs a source faster than the public feed, and the record's game state is the public feed, so the idea would not have
qualified as a screen candidate even with two-sided books.

## probe_ends.py (output `work/probe_ends.json`): counts only
It counts rows, flags, periods and the number of book levels on each side. It reads no score, price, size,
last-trade price, settled price or result.

- **Record:** 1,419 snapshots, 2026-12-04 20:55 to 2026-12-06 06:56 UTC. 179 games had rows (cbb 140, cfb 18,
  nhl 16, nba 5), and 176 of them ended (cbb 139, cfb 17, nhl 16, nba 4).
- **How long a game stays after it ends:** 15 more snapshots in every ended game (at most 16), about 15 minutes, then
  none.
  - The first ended row's period was `FT` in 159 games, `Q4` in 11, `End Q4` in 4 and `OT` in 2.
  - The ended flag went back to false in 4 games.
- **Book sides after the end (2,649 rows):** bids only 905, asks only 1,737, both sides 4, empty 1, no book 2.
  - Only 1 game had 2 or more rows with both sides.
  - Rows with ended true had a median of 0 bid levels and 10 ask levels.
- **Between the buzzer state and the ended flag:** rows whose period starts with `End` just before the first ended
  row.
  - 106 of the 176 ended games had none. The other 70 had 1-12 such rows, 162 rows in all: asks only 107, bids only
    43, both sides 12.

## Why it stops here
- With one side only, one of the two teams cannot be bought at all, and the probe read no prices, so which team was
  left on offer is not measured.
- The likely reading: buyers queue under $1 for a winner that is already decided, and a seller of the winner fills
  against them at once. So a taker finds no winner on offer, and the gain goes to resting bids. That is a maker's trade,
  and the charter counts no paper maker.
- #33 saw the same shape after a weather report: from the first minute after publication, NO traded at 99.8-99.9¢.
- The two-sided rows are too few for a screen. The record starts on 12-04, so a screen would have far fewer than 30
  units and be void.
