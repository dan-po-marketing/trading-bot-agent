# Screen 53 result: touch pricing on Polymarket's weekly stock "hit" ladders

**Verdict (`VERDICT.json`): FAIL: luck t -6.88 < 2.82; stress stress_pct_month -268.44 <= 0; money pct_month -244.71 < 20; one_bet pct_month_without_best -264.71 < 10.** Class `no_signal` (line 5: below zero before fees too, −$921.96).

Frozen 2026-12-29 05:20:53 UTC (commit ca7bef58a338) before any price, size or outcome was read. One `--fix` after the verdict (05:23:41 UTC) only added `probe_summary.py`, an exploration script; it changed no frozen file and did not reopen the verdict.

## Numbers (`results.json`)
- 78 events (20 equity tickers × weeks of 11-30, 12-07, 12-14, 12-21); none failed the range check; 47,156 decision market-snapshots; 238 signals, 166 fills, 72 gone at fill; 0 unresolved.
- **64 units (stock-week events)**, mean P&L −$15.19 an event, t −6.88 (clustered by week −4.74).
- Net −$971.94 on $1,439.94 staked (−67.5% a dollar), −244.71% a month on the $600 bank (−$1,468.27 a month), over 20.12 days; stress −$1,066.18; before fees −$921.96. The most open at once was $417.90.
- By week: −$270.14, −$304.90, −$106.52, −$290.39. By side: YES −$976.45 (157 positions), NO +$4.50 (9). By direction: ↑ −$611.41, ↓ −$360.53.
- `probe_summary.py`: the YES buys won 18 of 157 (11.5%) at a mean fill of 14.5¢ a share; the model gave them 41.2% on average and their decision midpoint was 22.1¢ (position-weighted). The 9 NO buys won 7 at 66.5¢.

## The mechanism's number
- `gap_share_8c` 0.2574: the touch model sat ≥ 8¢ from the midpoint at a quarter of decision snapshots.
- On the bought side, outcome minus decision midpoint −9.26¢ (t −3.65 by event): the model's side did worse than the midpoint said.
- The midpoint was nearer the close model than the touch model (mean absolute distance 8.57¢ against 9.03¢), but the touch model was the one that failed: over-estimated touches lost.
- **Information after the verdict (not a rule, not screenable on these weeks):** first decision row per market and ET date, outcome minus midpoint: −2.88¢ where the model was within 8¢ (1,670 rows), −7.19¢ where it was ≥ 8¢ above (771), −23.04¢ where it was ≥ 8¢ below (195). Rows within a week share the market's moves, so these t values (−5.8, −5.7, −12.7 by row) overstate. YES on these ladders sat above its outcome rate in these four weeks: touches were rarer than both the model and the midpoint said.

## What it means
A barrier model fed with the last 20 daily returns over-estimated weekly touches badly; the market priced them lower and was still too high. No sign that buyers read a touch like a close. The YES premium at the midpoint (about 3¢ where the model agreed with the market) is E's long-shot mechanism, and it would have to beat the half quote plus fee on weeks no screen has read.
