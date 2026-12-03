# Screen 30 result: partly published outcomes, Kalshi's weekly TSA series (family R)

**Verdict (`VERDICT.json`, the primary record): FAIL: luck t 0.28 < 2.61; stress stress_pct_month -1.31 <= 0;
money pct_month 0.47 < 5; one_bet pct_month_without_best 0.12 < 2.50.** Class (`lab/director.md`, first line that
fits): `no_signal` (not VOID; the stress gate failed, so not line 2; the luck gate failed, so not line 3; the result
after primary costs is above zero, so not line 4).

- Frozen 2026-12-03 14:47:44 UTC (commit `c1b5344`, "screen freeze: 2026-12-03-tsa-weekly c3321d76529b"), S = 30,
  bar t 2.6081 (gate 2.61). Verdict 15:00:40 UTC.
- Runs after the freeze: `screen.py data` (exit 3: one 2022 week's candles failed), then one `--fix` (15:00:28,
  `fixes/20261203-150028-screen.py.diff`: the market ticker is now percent-encoded in the candle URL, because some 2022
  tickers hold spaces; no rule or number changed), then, as `runs` lists them, `screen.py data` (exit 0, 211 of 211
  weeks) and `screen.py sim` (exit 0, wrote `results.json`).
- After the verdict, a second `--fix` (15:01:32) added `explore.py`, an exploration script; it changed no frozen file.

## The numbers (`results.json`)
| Metric | Value |
|---|---|
| units (weeks with a fill) | 199 of 211 included weeks (69 holiday weeks excluded, rule 2) |
| t (weekly P&L, primary costs) | 0.28 |
| pct_month (on the $200 bank, 64.6 months) | +0.47% (+$61.00 in all) |
| stress_pct_month (fills 2¢ worse) | −1.31% (−$169.33) |
| pct_month_without_best (best week 2026-02-09, +$45.95) | +0.12% |
| positions / wins | 448 / 137 (30.6%) at a mean fill of 29.0¢ |
| the rule's mean probability for the side it bought | 56.6% |
| staked / net a dollar | $3,364 / +1.8% |
| weekly P&L mean / sd (primary) | +$0.31 / $15.30 |

**Information only (no gate):**
- **Who pays, measured:** a signal (the rule beat a standing ask by ≥ 8¢ after the fee) at 5.2% of 9,504
  market-decisions. The standing quote was a median 1.0 hour old (14.6% older than 24 hours), so Kalshi's TSA quotes
  did move with the hours.
- **The model against the standing midpoint:** Brier of the rule minus Brier of the midpoint +0.026 a decision, t 2.59
  by week over 209 weeks: the midpoint was the better forecast.
- **The same rule at 16:00 ET:** 454 positions, t −0.62, −1.06% a month.
- **By decision day:** Monday (k 0) +$57.00 on 125; Tuesday (k 1) +$166.37 on 200; Wednesday −$116.22 on 81;
  Thursday −$47.45 on 33; Friday +$1.30 on 9. **By year:** 2021 +$81.49 (18), 2022 +$25.49 (33), 2023 −$109.55 (56),
  2024 +$61.33 (112), 2025 +$59.23 (112), 2026 −$56.99 (117). **By side:** YES +$99.02 (211), NO −$38.02 (237).
  **By fill price:** under 20¢ −$224.33 on 230 positions; 20¢ and over +$285.33 on 218.
- **Forward power:** weekly Sharpe at stress −0.06, so no stage length could confirm it; a 180-day stage would hold
  about 18 such weeks.

## Exploration after the verdict (`explore.py`, `explore.json`)
- **The rule's own error** (log of actual ÷ predicted weekly average, 159-211 included weeks): sd 3.2% with no day of
  the week published (k 0), 3.7%, 3.3% and 3.0% for k 1-3, and 2.0% on Friday (k 4); mean −0.2% to −1.1% (it
  over-predicted).
- **Calibration** at every 12:00 ET decision with a two-sided quote (3,081): within the rule's own probability bands the
  outcome frequency was close to the rule's probability above 50% (for example 0.967 against 0.958 in the top band)
  and the midpoint sat below it, but the midpoint had the lower Brier at every k (Friday: rule 0.096, midpoint 0.065).
  So the market sorted the outcomes better than the published part did, and where the two disagreed by 8¢ or more,
  the market's price was about right (fills won 30.6% at 29.0¢).

## What it means
- **No lag to buy.** Kalshi's weekly TSA quotes already carry the published days and more: they move within hours and
  forecast the week better than a rule built from the published days and last year's same days. The rule's bets made
  +1.8% a dollar at the top of the book, which is noise (t 0.28), and lost at 2¢ worse.
- **For family R:** the lead's candidate is answered on its flagship series (281 settled weeks). The other weekly series
  with 40+ settled weeks have no keyless history for their source (RCP answers 403; AAA shows only today; MTA's
  series ended in 2025-08) or settle on chart rankings.
- **Revive only if** a published-part rule's Brier beats Kalshi's standing midpoint on some weekly series (here the
  midpoint was better, t 2.59), or a series' quotes stand still for a day or more after its publications (here a median
  of one hour).

## Files
- `PROTOCOL.md`, `gates.json`, `params.json`, `screen.py`, `probe.py`, `probe2.py`, `explore.py` (frozen); `.frozen/`,
  `fixes/` (harness).
- `results.json`, `VERDICT.json`, `positions.json.gz` (448 positions), `explore.json`, this file.
- `work/`: the KXTSAW listing (`markets.json.gz`), TSA's daily numbers 2019-01-01..2026-12-02 (`tsa.json.gz`), hourly
  candles of 2,376 markets in 211 weeks (`candles/`), and the probes' outputs.
