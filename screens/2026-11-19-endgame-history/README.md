# Screen 2026-11-19: E2's rule replayed on Polymarket history

Director, 2026-11-19, during the run that started at 21:35 UTC. Written before any outcome was replayed. Development only; never counts toward any bar.

## Why
E2 (end-game favourites, family E) was built on 11-18, before the charter's funnel existed. The funnel says an idea that can be replayed honestly on point-in-time history gets a slot only if the replay is at least break-even after primary costs and beats its control. E2's core question can be replayed: Polymarket keeps a 1-minute midpoint history for closed markets (`probe.py`).

## What the probe showed (`probe.py`)
- `clob /prices-history` is the **book midpoint**, sampled every minute while the book exists (bid 0.47 / ask 0.48 shows 0.475). It exists for closed markets at `fidelity=1` and `fidelity=10`.
- gamma lists at most 2,100 rows per query (offset 2,100 answers 422), with or without a volume filter, so the listing splits each day into slices.
- Sports markets end (gamma `endDate`) at the game's start, so E2 buys them only before the game.

## Design (fixed before the replay)
- **Universe:** every closed binary market whose `endDate` falls in [2026-10-16, 2026-11-16), with final lifetime volume ≥ $1,000.
  - That is a superset of every market E2 could have bought, because volume at entry is never above final volume.
  - The extra markets (under $1,000 at entry, over it at the end) were selected by later trading, which over-samples upsets (`LEARNINGS.md`, method rule 12). This bias leans **against** favourites, so it can only make the screen stricter.
- **Ticks:** one simulated lab tick every 5 hours, each with a fixed pseudo-random delay of 0-30 minutes (the lab's ticks come 2-10 hours apart).
- **Rule at each tick T**, as in E2's protocol:
  - the market's end is in (T, T + 48 h];
  - it shows a fresh midpoint at T, at most 12 minutes old (3 minutes for 1-minute data);
  - the favourite's assumed ask, its midpoint + 1¢, is 0.90-0.98;
  - each market is bought once, and each event gets at most $30;
  - candidates are processed in order of end date, then market id. Crypto up/down series are looked at only inside their trading window.
- **Payout:** gamma's final `outcomePrices`, 1/0, or 0.5/0.5 for a 50-50 resolution. Markets without a final price are skipped.
- **Costs:**
  - **Primary:** buy at the midpoint + 1¢. E2's own test run saw a mean spread of 1.4¢, so +1¢ is slightly above the average half-spread plus walk. The taker fee is the higher of the market's own schedule and the rate in force from 2026-11-20 for its type, × p(1 − p).
  - **Stress:** the midpoint + 2¢, and fees at 0.07 × p(1 − p).
- **Control:** cash (0).
- **Statistic:** mean net per dollar over positions, with t clustered by event (crypto by end day), as in E2's protocol.

## Pass rule (fixed before the replay)
E2 takes a slot only if the replay's mean net per dollar over **all** positions at **primary** costs is above 0, which means it beats cash.
- Breakdowns are reported for information: kind, price band, hours to end, final-volume bucket, and halves of the window.
- No parameter of E2 is changed on the basis of this screen.
- If E2 fails, it gets a dev-dead row in `knowledge/strategies.md`, and no variant of it is chosen from this same replay.

## Deviations, logged as they happened
- **Before 22:02 UTC (the tracker's clock): a random quarter of events.**
  - Downloading 1-minute histories for all ~131k listed markets ran at about 13 requests a second, too slow for this run.
  - The replay now keeps the events whose id hashes to 0 mod 4 (`SAMPLE_MOD`), on every day of the window. The choice depends only on the event id, never on prices or outcomes, so it shrinks the sample without biasing it. Whole events are kept, so the $30 event cap still works.
- **What I had seen by then:** one day of the window (end dates 2026-10-16, all events) was replayed to check the pipeline. `debug.py` printed the losing sports positions to rule out a timing bug. They were real pre-game upsets in thin books, and one esports market whose `endDate` fell after the match had started.
- **Later, on the quarter sample:** I ran the replay once on the 10 end days downloaded so far, to plan the rest of the run. It gave 1,371 bets, −4.6% a dollar, t −5.0.
- The pass rule is unchanged.

## Result (`results.json`): fails
- 4,418 bets in 2,161 clusters over 31 end days. Favourites won 89.3% at a 93.1% midpoint.
- Net −5.37% a dollar at primary costs (t −10.0), −6.41% at stress, −4.07% at the bare midpoint.
- Sports −8.52% (t −10.7). Crypto −3.25% (t −1.3). Other kinds −1.33% (t −1.95), of which weather +0.73% (t 0.84).
- Every price band, hours-to-end bucket, final-volume bucket and half of the window was negative.
- **Caveat:** E2's ≤ 3¢ spread filter could not be replayed. If wide books carry the miss, the forward rule would do better than this replay, but nothing here points to the +1.5% a dollar its bar needed.

## Files
- `probe.py`: the endpoint checks.
- `screen.py`: the replay, in phases `list`, `stats`, `hist` and `sim`. Raw downloads go to `experiments/E2-endgame-favourites/cache/` (gitignored).
- `results.json`: the replay's output.
