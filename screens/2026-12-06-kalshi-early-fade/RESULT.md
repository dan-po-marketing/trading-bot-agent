# Screen 33 result: fade early-game swings on Kalshi

**VERDICT.json: FAIL: luck t −0.04 < 2.65; stress −23.74% a month ≤ 0; money −0.94% a month < 20; one_bet −9.02% < 10.**
- Not void: 1,781 units against a void line of 100.
- S = 33, bar 2.6444. Frozen 2026-12-06 01:27:30 UTC (commit `e708365`, PROTOCOL.md `7a75d652841f`). `screen.py sim` ran once at 01:27:32 with exit 0. Verdict at 01:27:35. No `--fix`.
- Strategy #49, family U (in-game over-reaction). Class `costs`: above zero before costs (+2.10¢ a contract at the midpoint), at or below zero after (−0.94% a month).

## The rule (PROTOCOL.md, rules 1-13)
- **When:** before the final period, on decision minutes ending at least 2 minutes before ESPN's first final-period stamp.
- **Signal:** a team's Kalshi midpoint fell at least 10¢ in 3 minutes. Both quotes are at most 3¢ wide, and the ask is 10-90¢.
- **Trade:**
  - buy 50 contracts of that team at the next minute's ask (10-90¢), plus Kalshi's taker fee rounded up to the cent;
  - one position a game;
  - $2,000 bank in forty $50 slots;
  - held to settlement.

## Numbers (results.json)
| What | Value |
|---|---|
| Games with an early window | 3,200 of 3,208 (7 without ESPN stamps, 1 without a window) |
| Decision minutes / signal minutes | 229,236 / 10,207 |
| First signals examined / filled / no fill | 1,786 / 1,781 / 5 (ask out of 10-90¢ at the fill); the cap never bound |
| Positions (units) | 1,781 on 60 dates, 29.68 a day; 0 unresolved |
| Won / mean fill | 44.36% / 42.95¢: +1.41¢ a contract before the fee |
| Fee | 1.48¢ a contract on average |
| Net | −$37.04 over 60 days, −0.09% a dollar; **−$18.79 a month, −0.94% a month on $2,000**; t −0.04 (by date −0.04) |
| Stress (fills 1¢ dearer) | −$935.81, −2.31% a dollar, **−23.74% a month** |
| Without the best unit | best date 2026-11-21 (+$318.57) removed: **−9.02% a month** |

**Information (not gates), in cents a contract:**
- **At the fill minute's midpoint, no fee:** +2.10¢ (t 1.91).
- **The rising team, bought at its own ask at the same minute:** −4.10¢ (t −3.74).
- **The midpoint over the 10 minutes after the fill:** +0.07¢ (t 0.29). So selling at the bid then, with both fees, lost −4.09¢ (t −16.68).

**By league:**

| League | Positions | A dollar | t | Midpoint, no fee |
|---|---|---|---|---|
| NHL | 377 | +3.7% | 0.61 | +3.55¢ |
| College football | 407 | +2.8% | 0.58 | +3.62¢ |
| NBA | 326 | +2.1% | 0.37 | +3.00¢ |
| Men's college basketball | 583 | −4.6% | −1.06 | +0.07¢ |
| NFL | 88 | −6.9% | −0.71 | −1.13¢ |

**By the size of the fall:**

| Fall | Positions | A dollar | t | Midpoint, no fee |
|---|---|---|---|---|
| 10-15¢ | 1,381 | −1.8% | −0.68 | +1.28¢ |
| 15-20¢ | 355 | +4.7% | 0.76 | +4.16¢ |
| ≥ 20¢ | 45 | +24.5% | 1.23 | +10.82¢ |

**By minutes before the final period:**

| Minutes | Positions | A dollar | t | Midpoint, no fee |
|---|---|---|---|---|
| 60 or more | 867 | +2.6% | 0.72 | +3.30¢ |
| 30-60 | 427 | −0.5% | −0.10 | +1.90¢ |
| 2-30 | 487 | −4.2% | −0.93 | +0.12¢ |

**By half of the window:**

| Half | Positions | A dollar | t | Midpoint, no fee |
|---|---|---|---|---|
| Before 11-05 | 591 | +3.0% | 0.68 | +3.51¢ |
| From 11-05 | 1,190 | −1.6% | −0.53 | +1.40¢ |

## What it says
- **Kalshi's in-game prices may over-react early, by about what a taker pays.** The team that fell won 2.1¢ more than the fill minute's midpoint (t 1.91, short of any bar). That is close to the about 3-point excess Augenblick, Lazarus & Thaler measured on Betfair.
- **A buyer's costs took all of it.** The ask sat about 0.7¢ above the midpoint and the fee cost 1.5¢. Buying the riser instead lost 4.1¢, the same gap plus costs from the other side.
- **The overshoot did not come back within minutes.** The midpoint moved +0.07¢ in the next 10 minutes, so any gain sits only in the final result, with its full variance. An exit before the result loses.
- **The slices are post-hoc, not evidence.** Larger falls and earlier minutes look stronger, in line with the paper's early over-reaction. But none has t above 1.23 after costs, and they were read after the verdict. Only a frozen rule on games no screen has read could test them.
