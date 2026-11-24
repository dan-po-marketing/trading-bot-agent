# Result: screen 2026-11-24 (2), Polymarket sports favourites at a real 90-98¢ ask (family E)

**Verdict: FAIL (dev-dead), on gate 1 (luck).** Scored once (`screen.py sim`), 2026-11-24 13:27 UTC. Phases
logged: `list` 13:14:47, `hist` 13:17:02, `tapes` 13:22:30, `sim` 13:27:50 UTC.
Strategy #28 in `knowledge/strategies.md`.

## Run
- **Protocol:** `PROTOCOL.md`, sha256 8634c56f0aa475560bcae72005a00dc525c8a26166e43fb39edfcde440203d0c, logged
  at the start of every phase (`list`, `hist`, `tapes`, `sim`; `experiments/_screens/cache/.../protocol-hashes.jsonl`
  and `results.json`).
  - Two clarifications were made to the file after it was first written and before the first phase fetched any
    window data: the 0.70 floor on the side's midpoint (so that the tape prefilter is exact) and the VOID rule
    (failed history requests, not empty ones). The logged hash is that of the edited file.
- **Universe:** 16,716 game events listed (S window 11-09..11-22). 6,079 games entered the replay. Skipped:
  2,153 sampled by screen #16, 3,945 outside the window, 86 unresolved, 9 without a moneyline market, 4 of another
  shape.
- **Data:** 7,957 midpoint histories (0 failed) and 3,459 taker tapes (all complete, 0 errors), about 5 minutes each.
- **Not VOID:** no tape missing, no history failed.

## Result (`results.json`)
| | Positions | Won | Mean entry | Net a dollar | t (date / game) |
|---|---|---|---|---|---|
| Primary | 400 | 95.4% | 93.9¢ | **+1.34%** | **0.94 / 1.21** |
| Stress (+1¢, fee 0.05) | 400 | | | +0.32% | 0.22 (date) |
| At the bare midpoint, no fee (information) | 400 | | 91.5¢ | +4.58% | 3.16 (date) |

- **Bank** ($10 a position, $1,000): +$53.64 over 14 days, **+11.5% a month**; +6.1% without the best date (11-12,
  +$25.23). Peak open money $481; the bank never bound.
- **Gate:** 1 (t ≥ 2.26) **failed**; 2 (stress > 0), 3 (beats cash) and 4 (money) held.
- **Power fell short of the plan:** 400 positions, against the 700-1,400 estimated before data. At about 1.1-1.4%
  standard error, the screen could see only an edge of about +2.5-3% a dollar.

## Cuts (none is a basis for a new rule: about 25 cuts were reported)
- **Halves:** first +2.7% (t 2.26, n 210), second −0.1% (n 190).
- **Leagues:** men's college basketball +3.2% (t 2.27, n 97), women's +1.2% (n 59), ATP +3.5% (n 19), Dota 2
  −13.1% (n 16), all others pooled +0.5% (n 130).
- **Bands:** 90-93¢ +2.6% (n 139), 93-96¢ +0.1% (n 134), 96-98¢ +1.2% (n 127).
- **Hours before the start:** 2-8 h +0.6%, 8-20 h +3.0%, 20-26 h −0.9%.
- **Shape:** two-outcome +1.6% (n 263), soccer three-way +0.7% (n 137).

## What it says
- **Against #16:** with the start time from `gameStartTime`, pre-game decisions only and no final-volume filter,
  favourites at 90-98¢ won *more* often than their midpoint (95.4% against 91.5¢), not less. #16's sports result
  (−8.5% a dollar at midpoints) most likely came from its look-ahead volume filter and from history points that were
  not real prices.
- **The real ask takes most of it:** entries averaged 2.4¢ above the side's midpoint. Part of that gap is the method
  (a size-weighted taker price from up to an hour before), so the primary cost leans conservative. The screen cannot
  tell how much.
- **With #21 (Kalshi, +0.27% a dollar, t 0.21),** two venues now show heavy sports favourites near break-even or
  slightly positive at real asks, and neither reaches the bar.

## Known limit found after the verdict (`diag_window.py`, no outcome involved)
The 3,945 games "outside the window" all started 0-7 days before 11-09. For table tennis, tennis and darts, gamma's
event `endDate` can lie up to a week after the start, so listing by end date picked them up. The same quirk means
games of those sports that started late in the window, but whose `endDate` falls after 11-23, were not listed. That
thins those sports in the second week; it does not depend on outcomes.
