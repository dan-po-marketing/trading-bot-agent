# Screen 52 (2026-12-21): the NO of the afternoon favourite in Kalshi's daily high-temperature markets — RESULT

## Verdict (`VERDICT.json`, the primary record)
**FAIL: luck t -2.22 < 2.82; stress stress_pct_month -25.12 <= 0; money pct_month -17.82 < 20; one_bet pct_month_without_best -20.30 < 10**

- No void condition held: units 334 (void line 30), candle_fail_share 0.0, unresolved_share 0.0.
- **Class: `no_signal`** (director.md, first line that fits).
  - Line 1 does not fit: the screen is not VOID.
  - Lines 2 and 3 do not fit: the luck gate failed, and so did the stress gate.
  - Line 4 does not fit: at the fill minute's midpoint with no fee the positions made −0.456¢ a contract (t −0.40), so the result was not above zero before costs.
  - Line 5 applies.
- Strategy row #73, dev-dead.

## Run
- Frozen 2026-12-21 02:23 UTC (commit subject `screen freeze: 2026-12-21-kalshi-temp-noon a3c2e92e936f`), no `--fix`.
- `list` once (02:23 UTC). `candles` eight times: six in the run that froze the screen (02:24-04:06 UTC), which stopped before the download was complete and left no report, then two in this run (08:58-09:29 UTC, the last printing "complete"). `sim` once (09:30 UTC). Verdict 09:30:05 UTC.

## Numbers (`results.json`)
- **Events.** 4,562 regular events of the 20 series, measured dates 2025-01-01..2026-04-29. Candles for 4,562 of 4,562, all with rows, 0 failed.
- **Signals.**
  - 3,049 favourites were bid outside 70-96¢ at 14:00 local;
  - 676 had a quote not two-sided or wider than 5¢;
  - 90 moved against the position by more than 1¢ at the fill minute;
  - 39 had a NO ask outside 4-30¢ at the fill;
  - 708 filled. None was skipped at the 20-slot cap.
- **Result.**
  - **Win rate.** The NO won 11.582% of positions at a mean fill of 13.367¢: −1.785¢ a contract at the ask before the fee. The fee averaged 0.776¢ a contract.
  - **Totals.** −$906.56, −18.1% a dollar. −17.82% a month on $320 (−$57.01 a month) over the frozen 15.90-month window, t −2.22 by date. Stress −25.12% (−$1,278.37).
  - **Other t's.** By position −2.23; clustered by date −2.20.
  - **Without the best unit.** The best unit removed was +$126.49 (the best of: one position, the best date 2026-02-24, the best series `KXHIGHTLV`), leaving −20.30% a month.
  - **Stakes.** Largest $15.74; mean $7.07. About 1.46 positions a day.
- **The mechanism's own number: no overconfidence.** Over 837 events whose favourite at 14:00 local was bid 70-96¢ with a quote at most 5¢ wide, the favourite's win rate minus its decision midpoint was **+1.472¢ (t 1.28 by date)**. The claim needed about −2¢ or lower. The favourite won slightly more often than its price said, not less.
  - By decision midpoint: 70-75¢ won 65.0% at a mean 72.8¢ (100 events); 75-80¢ 78.8% at 77.5¢ (85); 80-85¢ 76.9% at 82.3¢ (121); 85-90¢ 91.5% at 87.5¢ (129); 90-95¢ 94.9% at 92.8¢ (214); 95-100¢ 98.9% at 96.2¢ (188).
- **The other side.** The favourite's YES at its ask at the fill minute, on the same events, made −1.502¢ a contract after the fee (t −1.31).
- **By NO-ask band (information only).** 4-10¢: 341 positions, −$712.57, −58.8% a dollar (t −4.58), the NO won 2.9% at 6.7¢. 10-20¢: 216, −$96.49 (t −0.37). 20-30¢: 151, −$97.50 (t −0.36).
- **By year.** 2025: 342 positions, −$569.95, −25.7% a dollar (t −2.19), −1.12¢ at the midpoint. 2026: 366 positions, −$336.61, −12.1% a dollar (t −1.08), +0.16¢ at the midpoint.
- **By series.** The seven older series carried most of it: LAX −$338.83 (137 positions, t −3.04), MIA −$244.88, NY −$212.63; DEN +$112.85 (t 0.85). The 13 "KXHIGHT" series (from 2026-01..02) held 135 positions.

## What it says
- **At 14:00 local Kalshi's favoured temperature bracket was not overconfident in 2025-2026.** Le's (2026) slope of 0.87 at 6-12 hours before resolution, fitted on trade prices, would have made the favourite's NO about 3¢ cheap at the midpoint. At recorded quotes the favourite won 1.5¢ more often than its midpoint, and the NO lost before costs too.
- **The cheapest NOs were the worst.** At a 4-10¢ ask the NO won 2.9%: favourites bid 90-96¢ were, if anything, cheap.
- **What the taker pays.** About 1.33¢ of half quote (−1.785¢ at the ask against −0.456¢ at the midpoint) and 0.78¢ of fee a contract.
- With #50 (no undecided favourites at 21:00) and #70 (decided favourites never lost), this closes the late-day overconfidence family on Kalshi's quotes at every hour the lab could test.

## Revive only if
On at least 800 favourite events at an hour the market has not decided, on measured dates no screen has read, Kalshi's 70-96¢ favourites win at least 3¢ less often than their midpoint (half quote plus fee). Here they won 1.47¢ more often (t 1.28).
