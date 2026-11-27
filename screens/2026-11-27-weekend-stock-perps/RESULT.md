# Result: screen 2026-11-27, fading weekend moves of Binance stock perpetuals (family N)

**Verdict: FAIL** (dev-dead). Scored once, 2026-11-27 at 01:07:38 UTC (`screen.py sim`). Every phase logged
PROTOCOL.md's sha256 `23063479…b7fadd` in `protocol-hashes.jsonl`, from `list` (00:52:43) to `sim`.
- PROTOCOL.md's header says it was written "from about 01:00 to 01:40 UTC". That is a misestimate: the file was
  finished at 00:50 (file time), before the first phase. It is left unedited so the hash still matches.
- `screen.py` was edited once after the `funding` phase and before `sim`: funding now counts every archived
  settlement inside the holding window, not only the 00/08/16 UTC grid, as rule 8 says ("every settlement after
  the execution hour starts and before the exit hour ends"). Some monthly files hold more than three settlements a
  day. No result had been computed before the edit.

## Data
- 136 US single stocks from the 11-22 snapshot; 137 hourly series (with SPYUSDT for information), no missing file.
- Weekends with Sundays 2026-04-19..11-22. The first with ≥ 20 eligible names was 06-14, so **24 weekends** counted,
  all with a book: 20-66 eligible names a weekend, k = 4-13 a leg, **364 positions**.
- The $1M weekend-volume filter dropped 4-72 names a weekend, about half of the listed ones from July on; no name
  lacked one of the four hours (share 0%), so the screen is not void.
- Funding: 632 settlements from the monthly archive, 160 estimated from premium-index klines (November), 0 missing.
  No position was dropped as a split.

## Primary (0.20% a round trip, G = 3 on $1,000)
| | Value |
|---|---|
| Weekend bank P&L | mean +$11.17, sd $54.96 |
| t (24 weekends, cash control) | **1.00** (bar 2.43) |
| Per-weekend Sharpe | 0.20 |
| Net per gross dollar | +0.37% |
| Monthly on $1,000 | **+4.86%** |
| Without the best weekend (07-26, +$114.73) | +2.90% |
| Without the best name (MRVL, +$63.44) | +3.71% |
| Halves (12 weekends each) | +16.4% and −6.6% a month |
| Price / costs / funding | +$407.42 / −$144.00 / +$4.77 |
| Long leg / short leg | +$207.66 / +$60.53 |

Last three weekends: 11-08 −$94.35, 11-15 −$20.25, 11-22 −$114.32.

## Stress (0.40% a round trip)
Mean +$5.17 a weekend (t 0.46), +2.25% a month; short leg −$11.47.

## Gates
1. **Luck:** failed (t 1.00 < 2.43).
2. **Stress:** held (+$5.17 a weekend).
3. **Money:** failed (+4.86% < +5%; without the best weekend +2.90%, without the best name +3.71%).
4. **Not exposure:** failed with gate 1 (dollar-neutral book against cash).

**Registration power** (not a gate): the per-weekend Sharpe 0.20 is far below the 1.16 a 6-weekend stage needs.

## Information only
- **Reversal slope:** the Monday move (execution to exit) on the demeaned weekend move, pooled over 952 name-weekends:
  −0.48 (t −1.48 clustered by weekend). It points to about half of a relative weekend move reversing by Monday's
  open, but it is not distinguishable from zero on 24 weekends.
- **Placebo** (200 random books a weekend): −$6.54 a weekend (−2.85% a month), about its costs.
- **Market exposure:** the book's weekend P&L moved against SPYUSDT's move from Sunday 20:00 UTC to the exit hour
  (correlation −0.51, beta −3.2 on the bank). Ranking names by their weekend move also ranks them by beta times
  the weekend's market move, so the dollar-neutral book carried a beta bet that the rule did not intend.
- **Without vol-scaling** (z = demeaned move): +5.83% a month, t 1.12.

## What it says
- Weekend moves of stock perpetuals may partly reverse (slope −0.48), and the rule's money came near the bar
  (+4.9% a month), but 24 weekends cannot tell it from luck (t 1.0), and the second half lost.
- **Power is the wall.** At the observed per-weekend Sharpe of 0.20, t ≥ 2 needs about (2 ÷ 0.20)² ≈ 100 weekends,
  and 80% power about 200, i.e. two to four years of weekends. A 42-day stage holds 6, and six more months of
  history would bring the sample to about 50 weekends (expected t about 1.4).
- **A revive would need** a beta-neutral signal (each name's weekend move net of its beta times the index perp's
  weekend move) and a design with many more independent units than one a week. Re-testing a variant on these 24
  weekends would only add a look at the same sample.
