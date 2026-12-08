# Screen 43 (2026-12-08): the trend of AAA's national gas average against Kalshi's daily ladder: result

**`VERDICT.json`: FAIL: luck t −0.86 < 2.75; stress stress_pct_month −92.89 ≤ 0; money pct_month −61.17 < 20; one_bet pct_month_without_best −74.21 < 10.**
- Not void: 220 units (dates with a position). No listing route failed, no candle request failed, and A(D) was present for all 257 listed dates.
- It is strategy #60 in `knowledge/strategies.md`, class `costs`:
  - luck and stress both failed, so it is not class `no_answer`;
  - luck failed, so it is not class `small`;
  - before costs the rule made +$33.60 (+0.76¢ a contract at the fill minute's midpoint, no fee; t 0.32 by date), and after primary costs −$88.83, so it is class `costs`.
  - The before-costs number comes from `screens/2026-12-08-notes-screen43-survey/explore_gas_diag.py`. It ran after the verdict through the frozen `screen.py`'s own functions, as #58's diagnosis did.
- Kind: other, neither (a) nor (b) of lead directive 6. It sets a slow public number against the market that settles on it, and it is not the closed kind. Family R, second sub-family (Kalshi + the trend of a published daily index).

## What ran
- **Probes before the freeze** (no price, quote, trade, result or settlement value read):
  - `probe_coverage.py`: the historical cutoff, the event runs by route, the presence of `expiration_value`, and one candle count a route;
  - `probe_selftest.py`: 48 checks of the rules' functions on made-up numbers, all ok;
  - in the notes folder `2026-12-08-notes-screen43-survey/`: `probe_daily.py` (the catalogue of Kalshi's daily series) and `probe_gas_rules.py` (rules text, strikes and times of the gas series).
- **Frozen** at 2026-12-08 10:38:35 UTC (commit `d322ab94ff1d`, PROTOCOL.md `1e0dfc80fae1`, S = 43, bar t 2.7427, written 2.75).
- **Runs**, each once, in order, no `--fix`. Verdict at 10:55:19 UTC.
  - `list`: 4,602 markets of 282 events (1,194 on the live route, 3,408 on the historical one), 0 failed routes. Fee type `quadratic`, multiplier 1.
  - `candles`: 3,523 requests of 1-minute bid/ask candles for the 257 events in the period, 0 left.
  - `sim`.

## The numbers (`results.json`)
- **Dates.** 257 events dated 2026-03-26..12-07, all with A(D). 8 were skipped for want of 8 trend dates and 28 for want of 28 errors, leaving 221 eligible dates (7.26 months).
- **The rule.** 233 signals, 13 missed (the quote moved more than 1¢ within the minute). That left 220 positions on 220 dates.
  - They won 35 (15.9%) at a mean fill of 17.03¢: −2.02¢ a contract after costs.
  - −$88.83 in 7.26 months: −61.17% a month on the $20 bank (−$12.23 a month). Per date: mean −$0.40, sd $7.00, t −0.86.
  - Stress (+1¢): −92.89% a month (−$18.58 a month). Without the best date (+$18.93): −74.21%.
  - Fills came 0.19¢ cheaper than the decision price on average.
- **Placebo** (the trend set to zero): 221 positions, 33 won, −$83.18, −57.28% a month (t −0.82). It lost about what the rule lost.
- **The mechanism's numbers (information):**
  - `trend_corr` 0.64 (221 dates). AAA's average does move in runs: the 7-day trend forecasts the next day's change.
  - `price_trend_slope` 0.81 (217 dates). At the first decision hour, the ladder's implied move follows the trend: the strike where the YES midpoint crosses 50¢, minus the last value. Its mean was −0.27¢ against the trend's −0.25¢.
  - Brier score at the 216 positions with a two-sided quote: the model scored 0.228 worse than the ladder's midpoint (t −9.38).
  - Trade tape (220 fills): 5% had at least 20 same-side taker contracts at or under the fill price within 60 s after the fill minute, and the median was 0. For most fills the tape cannot confirm 20 contracts at the quoted price.

## Diagnosis (lead directive 7)
Where the money went (rule, primary costs, total −$88.83; `explore_gas_diag.py`, output in the notes folder's `work/gas_diag.json`):
- **The ladder was right and the model was not.**
  - The model gave the bought side 58.5% on average. The side's midpoint at the fill said 15.2%, and the side won 15.9%.
  - Where the model was surest (≥ 75%, 56 positions, mean 83.6%), the side won 14.3% at a 22.9¢ mean fill: −$107.50.
  - 196 of 220 positions had a model edge of 20¢ or more (−$116.80). The distribution of 42 past errors sat far from the ladder's, and the ladder was the calibrated one.
- **The trend added nothing before costs.** At the fill minute's midpoint the rule made +$33.60 (+0.76¢ a contract, t 0.32), and +$29.30 at the decision minute's midpoint. The no-trend placebo made the same +$33.60.
- **Costs made the loss:** the half quote −$82.80 (1.88¢ a contract; 1.92¢ at the 216 two-sided fills) and fees −$39.63 (0.90¢). +$33.60 − $82.80 − $39.63 = −$88.83.
- **Forecast accuracy** for the next day's value (221 dates; the ladder on 217), as root-mean-square error (RMSE):
  - the last published value: 2.06¢;
  - the 7-day trend: 1.62¢;
  - the ladder's implied median an hour after AAA's number: 0.89¢.
  - The ladder knows more than AAA's published path.
- **By month** (after costs): June had 30 positions, none won, −$88.83 (−$66.70 before costs). November made +$60.97 (11 of 30 won). The other seven months together came to $0.00.
- **By side:** NO 123 positions, +$43.71 (+$116.50 before costs); YES 97, −$132.54 (−$82.90 before). The placebo's NO side also made +$19.26. That is a slice read after the data, not a rule.
- **By hour:** 173 of the 220 positions came at 15:00 UTC, the first decision hour, and lost $162.27.

**Refinement round (directive 7): none proposed.** A taker needs a forecast that beats the ladder's 0.89¢ by enough to pay about 2.8¢ a contract of half quote and fee. AAA's own path gives 1.62¢. Information that might do better, such as station prices during the day or wholesale gasoline futures, would be a new source and a new screen, not a refinement of this rule.

## What it says
- AAA's national average does trend: the 7-day trend cuts the next-day error from 2.06¢ to 1.62¢ RMSE. But Kalshi's daily gas ladder already prices that and more. An hour after AAA's number, its implied median is off by 0.89¢, and its midpoints were calibrated at our positions (15.2% priced, 15.9% won).
- A taker working from the published path alone pays 2.8¢ a contract of half quote and fee. In return it gets a before-costs gain of +0.76¢ (t 0.32), which the no-trend placebo matched.
- R's second sub-family is closed (`costs`), and R stays closed. Nothing is registered: the screen failed.
