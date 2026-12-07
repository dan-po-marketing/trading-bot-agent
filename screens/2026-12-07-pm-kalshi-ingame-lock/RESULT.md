# Screen 37 (2026-12-07): locked pairs across Polymarket and Kalshi during US games: result

**`VERDICT.json`: VOID: units 3 < 30.** No gate was judged. It is strategy #54 in `knowledge/strategies.md`, class `no_answer`.

## What ran
- Frozen at 2026-12-07 08:53:27 UTC (commit `ce9458fc432e`, PROTOCOL.md `dded8b265cbf`, S = 37, bar t 2.6873, written 2.69). Verdict at 08:55:52 UTC.
- **Before the freeze** only probes ran, and they read no price, size, trade or result:
  - `probe_match.py`: Kalshi listing fields, plus the record's ids, slugs, outcome names and live/ended flags;
  - `probe_order.py`: rule 2's matching on that listing, and a side check against Kalshi's labels and Polymarket's public team table, with 0 disagreements;
  - `probe_selftest.py`: made-up numbers only.
- **After the freeze**, each command ran once, with no `--fix`:
  - `screen.py list`: 460 Kalshi markets; 2,238 record snapshots, sha256 `671092c6…`; 211 of 243 live games matched.
  - `screen.py candles`: 211 events complete, 0 failures.
  - `screen.py results`: 211 Polymarket results, 0 unresolved.
  - `screen.py sim`, then `--screen-verdict`.

## Why it is void
Crosses that cleared both fees were common at a recorded minute, but almost none were still there at the next minute.
- **Signals.** 28,912 game-minutes had quotes on both venues (289 more lacked a Kalshi quote), and they gave 672 signals in 162 of the 211 games: 2.3% of the minutes.
- **Survival.** Of the 608 signals with quotes on both venues at the next snapshot, 4.9% were still crossed then (`still_crossed_at_next_minute_share` 0.049).
- **Signal statuses:**

  | Status | Signals |
  |---|---|
  | gone at the fill | 571 |
  | game already held a position | 49 |
  | no Kalshi quote on both sides of the fill minute | 41 |
  | no Polymarket book at the fill | 8 |
  | filled | 3 |

- **The void line.** 3 games filled, against a void line of 30.

## The numbers (`results.json`; not a verdict)
- **The 3 positions**, all men's college basketball, all on the US Eastern date 12-05:

  | Game | Polymarket ask | Kalshi leg | Pairs | Cost | Locked gain | Kalshi tape within 60 s at or better |
  |---|---|---|---|---|---|---|
  | 7217920 | 39¢ | NO at 56¢ | 102 | $99.87 | +$2.13 (2.1¢ a pair) | 2,494 contracts |
  | 7217861 | 56¢ | NO at 40¢ | 74 | $73.20 | +$0.80 (1.1¢ a pair) | 2,277 contracts |
  | 7217871 | 22¢ | YES on the other team at 61¢ | 116 | $99.22 | +$16.78 (14.5¢ a pair) | 0 contracts |

  - The third was a 17¢ gap before fees, and no Kalshi trade at or under its price came within a minute, so it is doubtful.
- **Totals.**
  - Net +$19.71, before fees +$27.78, stress +$13.84.
  - By the protocol's formula over 2.23 days: +53.74% a month on $500 (+$268.71 a month), and 0.0 without the best date (all three on 12-05).
  - t 1.28.
- **Settlement.** The venues' winners agreed in 211 of 211 matched games (`winner_mismatch_share` 0).
- **Crosses of ≥ 1¢ before fees** (game-minute sides, information): men's college basketball 1,580, college football 234, NBA 189, NHL 113, NFL 84.
- **Signals by league:** men's college basketball 495, college football 78, NBA 44, NHL 34, NFL 21.

## What it says
- **The gap exists, but not for a minute.** In-game, Polymarket and Kalshi disagree by more than both taker fees in about 2.3% of game-minutes, mostly in college basketball, and 95% of those crosses are gone by the next recorded minute.
  - This matches F's two locked-gap screens (#15 inside Polymarket, #45 inside Kalshi): locked gaps do not outlive the lab's sampling interval.
  - G's 11-27 snapshot, no cross on 54 heavy favourites, was a still picture of the same thing.
- **Who would pay** is the lagging venue's resting quote, and someone faster than a minute already takes it. A lab that reads books a minute apart cannot be that taker.
- **The matching is sound.** Both venues named the same winner in every one of the 211 games, so the pair carried no settlement risk in this sample.
- **At this rate a repeat is slow.** 3 fills in 2.23 days is about 1.3 a day, so 30 games would need about 22 days of new record. Without the doubtful game the other two locked +$2.93.

## Capacity
- Kalshi's depth is not recorded. Two of the three fills had at least their N contracts traded on Kalshi at or better than the fill price within 60 s; the third had none.
- Polymarket's side was walked through the recorded asks with their sizes.
