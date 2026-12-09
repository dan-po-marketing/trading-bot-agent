# Screen 45 (2026-12-09): the 1¢ tick floor on Kalshi's hourly crypto ladders: result

**`VERDICT.json`: FAIL: luck t 1.03 < 2.76; money pct_month 9.78 < 20; one_bet pct_month_without_best 4.33 < 10.**
- The `stress` gate passed: `stress_pct_month` +0.68 > 0.
- Not void: 53 units (UTC dates with a position). No listing slice failed (0 of 420), no candle request failed (0 of 2,735), and no perp minute of any decision window was absent (`perp_absent_share` 0.0).
- It is strategy #62 in `knowledge/strategies.md`, class `no_answer`. Of the class rules, the first that fits is: FAIL with luck failed and stress passed. For information, the rule was above zero both before costs (+$404.10) and after primary costs (+$53.98), so `costs` would not fit either.
- **Kind:** other (lead directive 6, item 4). It tests a floor built into the venue's price grid against a liquid reference; it is neither a lag nor the closed kind.
- **Family:** E (mechanical prediction-market biases), new sub-family: Kalshi's crypto ladders at the tick floor. It was E's revive test: a bias larger than the recorded spread plus the fee.

## What ran
- **Probes before the freeze** (no price, quote, trade or outcome read):
  - `probe_ticks.py` (7.9 s): the historical cutoff (2026-10-09), and for two sample windows of each series the tick size, price-level structure (`linear_cent` on all seven), strike types, strikes per event and their spacing, and window minutes;
  - `probe_selftest.py`: 33 checks of the rules' functions on made-up numbers, all ok.
- **Frozen** at 2026-12-09 01:43:39 UTC (commit `ae2949767b59`, PROTOCOL.md `8fe7ffa35ab5`, S = 45, bar t 2.7592, written 2.76).
- **Runs**, each once, in order, no `--fix`. Verdict at 02:15:38 UTC.
  - `klines` (58.7 s): 9 archive files for each of the 7 perps, 89,280 minutes each, none absent and none without a trade.
  - `list` (479.7 s): 420 series-day slices, 0 failed. 9,436 hourly events (1,348 a series), 1,736,576 strikes. Rule 1 dropped 421 events whose window was longer than 120 minutes (the daily and weekly events).
  - `candles` (688.0 s): 2,735 requests of 1-minute bid/ask candles, 0 failed, for 196,923 strikes read by rule 2. All 9,436 events had a reference price.
  - `sim` (152.3 s): 264,208 decision minutes, all with a perp price and σ, and a trade-tape read for all 554 positions (0 failed).
- **After the verdict**, in `screens/2026-12-09-notes-screen45-diag/` (through the frozen `screen.py`'s own functions; outputs in its `work/`):
  - `explore_diag.py`: the midpoint at each fill minute, and the perp's move after each decision;
  - `explore_dates.py`: positions and the floor share by date.

## The numbers (`results.json`)
- **The floor.** In 262,230 decision minutes the YES side of some read strike was near-certain (z ≥ 4), and in 262,684 the NO side was.
  - A near-certain side was offered at 95-99¢ in 3,125 (YES) and 2,763 (NO) of them: `floor_share` 1.19% and 1.05%.
  - Offers under 95¢ on a near-certain side came in 3 and 4 minutes.
  - By date (`explore_dates.py`), YES and NO together: 2,701 of 506,960 near-certain side-minutes (0.53%) through 12-05, then 15.93% on 12-06 and 19.58% on 12-07.
- **The rule.** 981 signals (544 YES, 437 NO). 427 were missed: the offer was gone or outside 95-99¢ a minute later.
  - That left 554 positions on 53 dates (309 YES, 245 NO), 225 of them on 12-06 and 12-07. Mean fill 98.86¢; 503 positions filled at 99¢.
  - 551 won and 3 flipped (0.54%). The break-even flip rate at their fills averaged 1.03%, and the normal law at their z averaged 0.0013%.
- **Money.** +$53.98 after costs (+0.49¢ a contract; t 1.58 by position, 1.03 by date): +9.78% a month on the $280 bank (+$27.38 a month).
  - Per date: mean $1.02, sd $7.20.
  - Stress (+0.5¢): +$3.78, +0.68% a month (+$1.92 a month).
  - Without the best date (12-07, +$22.89): +5.63%. Without the best series (KXBNBD, +$30.06): +4.33%.
- **Before costs** (the fill minute's midpoint, no fee; `explore_diag.py`). All 554 fills had a two-sided quote.
  - +$404.10, +3.65¢ a contract.
  - The mean midpoint was 95.81¢ against a mean fill of 98.86¢: the half quote took −$338.10 (3.05¢ a contract) and fees −$12.02 (0.11¢).
  - $404.10 − $338.10 − $12.02 = $53.98.
- **Trade tape:** 18.6% of the 554 fills had at least 20 same-side taker contracts at or under the fill price within 60 s of the fill minute; 33.0% had any; the median was 0.

## Diagnosis (lead directive 7)
Where the money was lost (primary costs; total +$53.98):
- **Three flips took $58.71; the other 551 positions made $112.69.** All three were YES positions, with z of 4.04-4.31 and 24-29 minutes left:
  - KXBTCD on 11-05 (above $78,399.99, filled at 96¢);
  - KXBTCD on 11-27 (above $59,999.99, 98¢);
  - KXXRPD on 11-27 (above $0.9399, 99¢), in the same hour as the KXBTCD flip.
- **They were real moves, not the gap between the perp and the index.** In all three the perp itself had crossed the strike by the close; in none was it still on the position's side.
  - Over the 554 positions, the perp moved 4σ or more toward a loss in 0.90% (5 positions), 3σ or more in 1.26%, and 6σ or more in 0.18%.
  - The normal law puts 0.003% beyond 4σ: σ = max(60-minute, 1-day) did not tame the tails.
- **Two dates decide the t.**
  - 11-05: 26 positions, 1 flip, −$14.76. 11-27: 5 positions, 2 flips, −$38.91.
  - The 51 other dates were all positive, from +$0.18 to +$22.89.
- **Too few offers before 12-06.** 329 positions on 51 dates (6.5 a date) made +$12.73, against the $1.84 a day that +20% needs.
  - 12-06 and 12-07 brought 102 and 123 positions (+$41.25), mostly in KXSOLD, KXHYPED and KXBNBD (outputs of `explore_dates.py`).
- **Slices read after the data, not rules:**
  - NO: 245 positions, 0 flips, +$48.62; YES: 309, 3 flips, +$5.36.
  - z ≥ 6: 42 positions, 0 flips, +$8.50; z 4-6: 512, 3 flips, +$45.48.
  - 3-19 minutes left: 113, 0 flips, +$23.53; 20-30 minutes left: 441, 3 flips, +$30.45.
  - October: 173 positions, +$38.47; November: 134, −$30.64 (all 3 flips); December 1-7: 247, +$46.15.
- **Could a different mechanism remove the loss?** No: the 1-5¢ bids at the floor are paid for exactly these 4σ jumps. The jumps came 0.90% of the time against the normal law's 0.003%. So a taker keeps the floor's cent only across many positions, and before 12-06 the floor offered too rarely for that.

**Refinement round (directive 7): none proposed.**
- The slices that held no flip (z ≥ 6, or 3-19 minutes left) were read after the data and hold 42 and 113 positions.
- The question the screen leaves open is whether the offers of 12-06..07 persist. Only dates no screen has read can answer it.

## What it says
- At Kalshi's 1¢ floor the near-certain side won 551 of 554 times. After the flips and the fee it kept +0.49¢ a contract (+$27.38 a month on $280), but the result is within luck (t 1.03 on 53 dates), and three jumps decide its sign.
- Through 12-05 the near-certain side of these ladders was offered at 95-99¢ in about 1 minute of 200 (0.53%). On 12-06 and 12-07 it was offered in about 1 of 5-6 (16-20%).
- The sub-family is parked (`no_answer`), and E stays closed. Revive only on at least 30 dates with a position that no screen has read (from 2026-12-08), and only if the floor's offers stay about as frequent as on 12-06..07.
- Nothing is registered: the screen failed.
