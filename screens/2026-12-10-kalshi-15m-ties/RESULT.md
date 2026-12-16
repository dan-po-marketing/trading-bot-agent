# Result: screen S = 47, Kalshi's 15-minute "at least" windows after two ties (2026-12-16)

**Verdict (`VERDICT.json`, 2026-12-16 01:24:56 UTC): VOID: units 16 < 30.** No pass gate was judged. The other void
conditions did not hold: 0 of 228 listing slices failed, 0 of 72 candle requests failed. Frozen 2026-12-16 01:23:29 UTC
(S = 47, bar t 2.7749), no `--fix`; each `runs` line ran once, in order. Before the freeze the only change to `screen.py`
since the 12-10 draft was the removal of six dead lines in `build_windows` (an unused loop and variables; no rule,
number or output changed).

**Class: `no_answer`** (the role's rules, first that fits: VOID). Strategy row #64, untested (void).

## What the rule saw (all numbers from `results.json` and `work/list_summary.json`)

- 60,875 settled windows of the 19 series closing 2026-10-11..12-09 (5 dropped for another strike type).
- **The premise failed: the references did not stand still.** 709 windows followed one tie and 19 followed two
  (rule 2): Brent 4, AUD/USD 4, 2-year yield 6, GBP/USD 2, EUR/USD 1, USD/CAD 1, 5-year yield 1. WTI and natural gas,
  the series listed through CME's daily break, had 0. Of all windows with a settlement value, 1.17% tied
  (`tie_rate_all_windows`); of the 19 qualifying windows, 2 tied (`tie_rate` 10.5%).
- 27 signals, 8 missed; 19 positions on 16 dates (`offered_share` 1.0: every qualifying window was offered at 2-98¢).
  They won 63.16% at a 57.47¢ mean fill: +4.05¢ a contract after costs (t 0.36 by position), t 0.39 by date,
  **+7.79% a month on the $100 bank (+$7.79 a month)**; stress +5.88% (+$5.88 a month); without the best date or series
  −3.46% a month. Before costs +$29.50; the half quote took $7.90 and fees $6.22. The mirror NO lost $43.75.
- In CME's energy closure (information): 4 positions, 1 tied, +$12.66.
- One previous tie instead of two (information): 702 positions on 58 dates, −$599.99, t −2.38 by date; of those in
  CME's closure, 65 positions, 7.69% tied, −$48.78.
- Trade tape: 16 of 19 fills (84.2%) had at least 20 taker YES contracts at or under the fill price within 60 s.

## What it means for the map
- The screen gives no answer on profit (16 dates). The mechanism's own number answers the premise: Pyth's feeds kept
  moving while CME was shut, so the fallback clause almost never fixed the outcome. The windows quoted near 50¢ were
  coin flips, not ties.
- Revive only if Kalshi lists 15-minute windows on a reference that really stops publishing (two ties in a row on 30 or
  more dates no screen has read).
