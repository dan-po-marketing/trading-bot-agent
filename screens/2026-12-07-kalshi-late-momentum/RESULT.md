# Screen 36 result: late-game momentum on Kalshi

**VERDICT.json: FAIL: luck t −2.53 < 2.68; stress −71.85% a month ≤ 0; money −54.01% a month < 20; one_bet −61.52% < 10.**
- Not void: 1,413 units against a void line of 100.
- S = 36, bar 2.6771. Frozen 2026-12-07 01:27:16 UTC (commit `4d2ac0d`, PROTOCOL.md `bde6e627f9f7`). `screen.py sim` ran once at 01:27:18 with exit 0. Verdict at 01:27:22. No `--fix`.
- Strategy #52, family W (in-game under-reaction late). Class `no_signal`: below zero before costs too (−0.93¢ a contract at the decision minute's midpoint, t −0.78), so the costs class does not apply.

## The rule (PROTOCOL.md, rules 1-13)
- **When:** in the final period or overtime, on decision minutes from 2 minutes after ESPN's first final-period stamp, while ESPN's state a minute earlier shows time left on the clock.
- **Signal:** a team's Kalshi midpoint rose at least 10¢ in 3 minutes. Both quotes are at most 3¢ wide, and the ask is 10-90¢.
- **Trade:**
  - buy 50 contracts of that team at the next minute's ask (10-90¢), plus Kalshi's taker fee rounded up to the cent;
  - one position a game;
  - $2,000 bank in forty $50 slots;
  - held to settlement.

## Numbers (results.json)
| What | Value |
|---|---|
| Games with a final-period play | 3,201 of 3,208 (7 without ESPN stamps) |
| Decision minutes / signal minutes | 147,917 / 12,105 (12,341 minutes skipped: the game was not in progress) |
| First signals examined / filled / no fill | 1,449 / 1,413 / 36 (33 asks outside 10-90¢ at the fill, 3 without a quote); the cap never bound (at most 17 open) |
| Positions (units) | 1,413 on 61 dates, 23.55 a day; 0 unresolved |
| Won / mean fill | 50.96% / 52.62¢: −1.66¢ a contract before the fee |
| Fee | 1.39¢ a contract on average |
| Net | −$2,129.49 over 60 days, −5.58% a dollar; **−$1,080.27 a month, −54.01% a month on $2,000**; t −2.53 (by date −2.58) |
| Net a contract | −$2,129.49 ÷ 1,413 games ÷ 50 contracts = −3.01¢ |
| Stress (fills 1¢ dearer) | −$2,832.66, −7.29% a dollar, **−71.85% a month** |
| Without the best unit | best date 2026-11-14 (+$295.97) removed: **−61.52% a month** (best game +$43.10; every ISO week lost) |

**Information (not gates), in cents a contract:**
- **Before costs, at the decision minute's midpoint, no fee:** −0.93¢ (t −0.78).
- **At the fill minute's midpoint, no fee:** −0.88¢ (t −0.74). The ask sat on average 0.75¢ above that midpoint: −0.878¢ − (−3.014¢ net + 1.386¢ fee).
- **The falling team, bought at its own ask at the same minute:** −1.11¢ (t −0.93).
- **The midpoint after the fill:** +0.28¢ over 3 minutes (t 1.09), +0.93¢ over 10 minutes (t 1.99). So selling at the bid then, with both fees, lost 3.85¢ (t −14.64) and 2.82¢ (t −5.99).

**By league:**

| League | Positions | A dollar | t | Decision midpoint, no fee |
|---|---|---|---|---|
| NFL | 57 | +9.1% | 0.89 | +7.75¢ |
| NBA | 206 | −2.7% | −0.49 | +0.91¢ |
| College football | 279 | −4.3% | −0.82 | −0.79¢ |
| NHL | 212 | −6.5% | −1.18 | −0.71¢ |
| Men's college basketball | 659 | −8.0% | −2.48 | −2.39¢ |

**By the size of the rise:**

| Rise | Positions | A dollar | t | Decision midpoint, no fee |
|---|---|---|---|---|
| 10-15¢ | 898 | −4.4% | −1.49 | −0.19¢ |
| 15-20¢ | 301 | −11.0% | −2.39 | −4.20¢ |
| ≥ 20¢ | 214 | −2.7% | −0.58 | +0.57¢ |

**By fill price:**

| Fill | Positions | Won | Mean fill | A dollar | t |
|---|---|---|---|---|---|
| 10-29¢ | 297 | 19.87% | 21.66¢ | −13.0% | −1.28 |
| 30-49¢ | 369 | 38.75% | 39.52¢ | −5.6% | −0.90 |
| 50-69¢ | 316 | 57.28% | 58.89¢ | −5.4% | −1.19 |
| 70-90¢ | 431 | 78.19% | 80.57¢ | −4.2% | −1.76 |

**By clock left at the decision, and by half of the window:**

| Slice | Positions | A dollar | t | Decision midpoint, no fee |
|---|---|---|---|---|
| Over 5:00 left | 1,325 | −5.9% | −2.63 | −1.17¢ |
| 5:00 or less | 88 | +0.9% | 0.09 | +2.63¢ |
| Before 11-05 | 382 | −10.1% | −2.40 | −3.52¢ |
| From 11-05 | 1,031 | −4.0% | −1.54 | +0.03¢ |

## What it says
- **No late under-reaction on Kalshi in 2026.** After a rise of 10¢ or more in 3 minutes in the final period, the team that rose won about what the midpoint said: −0.93¢ a contract (t −0.78). ALT measured under-reaction late in games on Betfair in 2006-2014; Kalshi's books in October-December 2026 do not show it.
- **Neither side was cheap.** The falling team, bought at its own ask, lost too (−1.11¢). So the price after the rise was about right, and each side paid the half-quote and the fee.
- **The drift after the fill is small.** The midpoint moved +0.93¢ in 10 minutes (t 1.99), less than half of what a taker pays to enter, and a sale at the bid then lost 2.82¢ a contract.
- **With screen 33 (#49), both halves of ALT are answered on Kalshi.** Early falls were about 2¢ too deep at the midpoint, about what a taker pays to cross. Late rises were not too short at all. Kalshi's in-game prices leave a minute-behind taker nothing in either half of the game.
- **The slices are post-hoc, not evidence.** The NFL (+7.75¢ at the midpoint, 57 games) and the last 5:00 (+2.63¢, 88 games) are small and were read after the verdict; neither reaches t 1 after costs.
