# Screen 44 (2026-12-08): leveraged-ETF perps against their underlying's perp while the US exchange is shut: result

**`VERDICT.json`: VOID: units 17 < 30.** No pass gate is listed as failed, because a void screen is not judged on its gates.

- **Strategy #61** in `knowledge/strategies.md`, class `no_answer` (the first class rule: VOID → `no_answer`).
- **The gate metrics** read in `VERDICT.json`. None of them is a verdict.
  - t 1.62 (bar 2.76).
  - stress_pct_month −0.48.
  - pct_month +0.82.
  - pct_month_without_best +0.32.
  - closure_pct +0.59.
- **Kind (b)** of lead directive 6: a liquid 24/7 market (the underlying's perp) against a slow one (the leveraged ETF's perp).
- **Family Q**, fourth sub-family: a leveraged-ETF perp against L times its underlying's perp at night.

## What ran
- **Probes before the freeze.** No price, volume, trade or funding rate was read.
  - `probe_coverage.py`: the S3 listing of monthly 1-minute klines and funding files for the 11 symbols. A file existed for every listed month.
  - `probe_selftest.py`: 39 checks of the rules' functions on made-up numbers, all ok.
- **Frozen** at 2026-12-08 16:39:09 UTC (commit `5d33bdfef8bc`, PROTOCOL.md `eff72c595b3e`, S = 44, bar t 2.7511, written 2.76).
- **Runs**, each once, in order, with no `--fix`. Verdict at 16:39:33 UTC.
  - `klines`: 82 files (41 symbol-months of 1-minute bars and funding), none missing.
  - `sim`.

## The numbers (`results.json`)
- **Nights.** The period held 98 nights (07-13..11-27; 4.64 months), but the pairs joined late:
  - TQQQ and SQQQ from 07-13;
  - TZA from 07-30;
  - TSLL and NVDL from 09-16;
  - MSTU from 10-26.
  - That makes 409 pair-nights and 670,654 decision minutes. Both perps had a bar in every one of them, because Binance writes a bar every minute, traded or not.
- **Signals.** 6,935 decision minutes (1.03%) had the stray beyond θ at two closes:
  - TQQQ 14, SQQQ 980, TZA 2,978, TSLL 837, NVDL 1,487, MSTU 639;
  - 2,562 of them on the selling side.
- **Signal outcomes:**
  - 3,851 came while the pair already held a position, and 3 found the 3 slots full;
  - 3,081 reached the size check. Of these, 3,032 were too thin: the leveraged perp's or the hedge's taker flow allowed under $100. 11 had no taker on their side in the entry minute, and 38 filled.
- **Book.** 38 positions on 17 nights (2.24 a night).
  - Size: mean notional $565.07, with a mean hedge of $1,331.87.
  - Results: 29 won after costs; 0 liquidations; levered (10×), because the mean was above zero.
  - Per position: +0.167% after costs (t 1.62 by night), +0.584% before costs (open to open), stress −0.173%.
  - Money: +$45.72 in 4.64 months, +0.82% a month on $1,200 (+$9.86 a month). Stress −0.48% (−$5.76 a month).
  - Without the best night (11-20, +$28.03) or the best pair (NVDL, +$25.28): +0.32% a month.
- **Mechanism.** The strays did close while held: closure +0.59% a position, on a decision stray of about 1–1.5 θ.
  - The leveraged perp's own price made 126% of the closure; the underlying's perp moved slightly against it.
  - The leveraged leg alone, unhedged: +0.461% a position (t 0.72).

## Diagnosis (lead directive 7): where the money went, in counts
- **Thin, not wrong.** 3,032 of the 3,081 signals that reached the size check could not take $100, at 10% of the side's mean taker flow over the last 5 minutes. The leveraged perps traded in only part of their minutes (all hours, day and night):
  - TZA in 89,835 of its 198,170 minutes with a bar (45%);
  - TSLL in 71,442 of 128,995 (55%);
  - NVDL in 77,198 of 129,000 (60%);
  - against 99% or more for QQQ, NVDA, TSLA and MSTR.
- **Before costs the rule was right.**
  - 36 of 38 positions won before costs, and 35 at the fills.
  - In dollars at the positions' size: +$137.78 before costs, +$130.82 at the fills (−$6.96 of crossing), −$72.26 in fees and −$12.83 in funding, for +$45.72 net.
  - Fees took 0.340% a position, against the 0.542% the fills made.
- **Where it lost:**
  - The 5 positions that waited for the open lost (−0.368% each, 0 won). The 33 closure exits made +0.249% (29 won).
  - The 6 positions on weeknights lost (−0.319%, 0 won). The 32 on 13 weekend or holiday nights made +0.259% (29 won).
  - The worst position was an MSTU sale on the night of 11-13: −$17.87, of which −$11.60 was funding at MSTU's −2.39% over the hold.
- **By month (after costs):** July +$7.75 (6 positions), August +$2.47 (1), September −$3.94 (4), October +$10.37 (8), November +$29.07 (19, all six pairs live).
- **By size:** 15 positions at the full $1,000 made +0.210% (+$31.56); 15 at $100–249 made +0.075% (+$2.54).

**Refinement round (directive 7): none proposed.**
- The money gate needs $240 a month. The book made $9.86, so it would need about 24 times the dollars.
- At the measured 8.2 positions a month and $565 a position, that is about +5.2% a position after costs, against +0.167% measured.
- The binding limit is the night flow on the leveraged perps. Rule changes cannot raise it: a lower minimum only adds positions smaller than $100.

## What it says
- At night, Binance's leveraged-ETF perps do stray from L times their underlying's perp, and the strays close. Before costs, 36 of 38 positions won.
- But the strays come from small takers on thin books. Too little flow trades against them to hold $100 most of the time.
- On 17 nights the rule made +0.17% a position after costs (t 1.62): too few nights for an answer, and about 1/24 of the dollars the +20% bar needs.
- The sub-family is parked (`no_answer`), and Q stays open with E6. Nothing is registered: the screen was void.
