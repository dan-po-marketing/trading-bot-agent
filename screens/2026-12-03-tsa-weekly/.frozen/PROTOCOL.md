# Screen 30: partly published outcomes, Kalshi's weekly TSA series (family R)

S = 30, so the luck gate is t ≥ √(2 ln 30) = 2.608, written 2.61 (`gates.json`). Written 2026-12-03 before any price,
trade, candle value, TSA number or market result of the window was read. The coverage probes (`probe.py`,
`probe2.py`) read listing fields, rules text, candle and trade counts, field formats, today's book sizes (no price),
tsa.gov's page text and Wayback Machine listing times. One disclosure: the first run of `probe.py` (14:32 UTC) printed a
text snippet of tsa.gov that ran into the table and showed the numbers of 2026-12-01 and 2026-12-02. They belong to the
week ending 2026-12-06, which is open, unsettled and outside this screen's window; the probe now masks every digit,
and its rerun overwrote the stored output.

## Mechanism
- **The market.** Kalshi's series KXTSAW lists one event a week: "Will more than X people be screened by the TSA on
  average this week?", one market per threshold X (21 thresholds a week in 2025-2026, 15 in 2024, about 6 in 2023;
  in 2021-2022 one market, "more than last week's average"). A market opens Monday 10:00 ET, closes Sunday 23:59 ET,
  and resolves on the average of TSA's seven daily checkpoint numbers for Monday to Sunday, as published on
  tsa.gov/travel/passenger-volumes.
- **The published part.** tsa.gov says: "Passenger travel numbers are updated Monday through Friday by 9 a.m. Travel
  numbers during holiday weeks though may be slightly delayed." So Monday's number is public on Tuesday morning,
  Tuesday's on Wednesday, Wednesday's on Thursday and Thursday's on Friday; the weekend's numbers come the next
  Monday. By Friday noon four of the seven days are public. The other three are well predicted by the same weekdays a
  year earlier (364 days, the same weekday) scaled by this week's year-over-year ratio. No fitted model and no
  judgment: the published days, the year-ago days and the spread of this rule's own past errors.
- **Who pays.** Makers whose resting quotes do not move after a publication, and takers who trade without the
  published days. The probe's sample saw 8 to 103 hourly candles (hours in which a quote changed) in a 158-hour week,
  so quotes stand still for long stretches; whether they stand still *wrongly* is the question.
- **The number that would show they stopped:** `signal_rate`, the share of market-decisions at which the published-part
  probability beats a standing ask by at least 8¢ after the fee, with the age of the standing quote. Both are in
  `results.json`. A rate near zero means the quotes follow the publications.
- **New to `knowledge/strategies.md`:** no row tested an outcome that is partly published (#27 and #33 bought outcomes
  that public data had already settled; #44 is the YES premium on Kalshi, #45 linked contracts). This is the lead
  directive's first candidate for family R (2026-12-01): "the published part against the price", on a series with at
  least 40 independent weeks (281 settled).

## Data
- **Kalshi public API** (keyless from a runner): the series' settled markets from `/historical/markets?series_ticker=
  KXTSAW` (settled before Kalshi's cutoff) and `/markets?series_ticker=KXTSAW&status=settled` (after it), with
  ticker, event, `floor_strike`, rules text, open and close times and `result`.
- **Hourly quotes:** `/historical/markets/{ticker}/candlesticks` (or `/series/KXTSAW/markets/{ticker}/candlesticks`
  for markets after the cutoff) with `period_interval=60`, from the market's open to Friday 18:00 ET of its week.
  A candle exists for an hour in which the quote or a trade changed; its `yes_bid` and `yes_ask` closes are the best
  bid and ask at the hour's end. The standing quote at time T is the last candle ending at or before T. Candle values
  are known at their end time, so every quote used is known at decision time.
- **TSA daily numbers:** tsa.gov's yearly tables (`/travel/passenger-volumes/2019` … `/2025`) and the current table
  (2026). Each row is a date and that day's checkpoint count.
- **Point in time.** Day D's number is used at a decision time T only if T is at least 3 hours after 09:00 ET of the
  first weekday after D (rule 3), per tsa.gov's stated schedule. The probe checked the schedule against Wayback
  Machine snapshots of the page (`work/probe.json`, `publication_sample`; dates only): all 20 weekday snapshots it
  reached, taken from 09:03 to 13:58 ET in 2022-2025, already listed the previous day (Sunday on Mondays), two of them
  in holiday weeks (2023-02-20, 2024-12-26); none was behind the schedule. Weeks with a weekday federal holiday, when
  tsa.gov warns of delays, are excluded anyway (rule 2). The yearly tables hold the numbers as they stand today; if TSA revised a day after its
  first publication, the screen uses the revised value (not checked; TSA notes no revisions).

## Rules
1. **Universe.** Every KXTSAW event whose week ends (the Sunday named "week ending …" in the rules text; else the
   close time's ET date) from 2021-07-18 to 2026-11-29, whose every market has the result "yes" or "no". The week is
   Monday d1 to Sunday d7. A market's threshold X is its `floor_strike`, or else the number after "above" in its rules
   text (times a million when followed by "million"). A market pays $1 a YES contract if the week's average is above X,
   and $1 a NO contract otherwise (the market's `result`).
2. **Excluded weeks.** A week is excluded if a US federal holiday (observed date, `params.json` `holidays`, including
   the 2025-01-09 day of mourning and the 2025-12-24 and 2025-12-26 closures) falls on Monday to Friday of the week, or
   of its comparison week (the week 364 days earlier). Excluded weeks are not traded and are not used to estimate
   errors.
3. **Decision times.** 12:00 ET on Monday (k = 0), Tuesday (k = 1), Wednesday (k = 2), Thursday (k = 3) and Friday
   (k = 4) of each included week, where k is the number of the week's days already published (d1..dk). A Monday
   decision (k = 0) is made only if the previous week is not excluded (its Friday-Sunday numbers come out that
   Monday).
4. **Prediction.** The week's average is predicted as
   (Σ published days + g × Σ year-ago values of the unpublished days) ÷ 7,
   where a day's year-ago value is the number 364 days earlier, and g is the ratio of the published days' sum to their
   year-ago sum; for k = 0, g is the same ratio over the previous week's seven days.
5. **Error spread.** For a decision with k published days in week w: the log errors ln(actual ÷ predicted) of the 52
   most recent weeks before w (any week with TSA numbers, back to 2020, not only weeks with a Kalshi event) that are
   not excluded (rule 2) and, for k = 0, whose previous week is not excluded, each predicted by rule 4 with the same k.
   Those weeks' numbers were all public before the decision (the last of them by Monday 09:00 ET of week w). With fewer
   than 26 such weeks there is no decision.
6. **Probability.** P(average > X) = (c + 1) ÷ (n + 2), where n is the number of past errors and c the number of them
   that, added to this week's log prediction, put the average above X.
7. **Quotes.** The standing quote at a decision time T: the last hourly candle ending at or before T. Its YES ask a and
   YES bid b count only when strictly between 0 and 1. YES is bought at a; NO is bought at 1 − b. A market is
   considered at T only if it opened at or before T and closes more than one hour after T, and has no position yet.
8. **Signal.** With the fee per contract f(q) = fee(q) ÷ 25 (rule 9): YES edge = P − a − f(a), NO edge =
   (1 − P) − (1 − b) − f(1 − b). The side with the larger edge signals if its edge is at least θ = 0.08 and its ask is
   from 0.05 to 0.95.
9. **Fill.** Signals at one decision time are taken in order of edge, largest first. Each is filled at the standing
   quote one hour later (T + 1 h): at that side's ask q′ if it is valid and at most the decision ask + 0.01; otherwise
   there is no fill, and the market may signal again at a later decision time. A fill buys 25 contracts at q′ and pays
   Kalshi's taker fee for one order, 0.07 × 25 × q′ × (1 − q′) rounded up to the cent (series KXTSAW: `quadratic`,
   multiplier 1, `taker_fee_rate`).
10. **Positions.** At most one position a market and 8 a week (in fill order); held to settlement. The week's P&L is
    the sum of its positions' payouts minus their costs and fees.
11. **Bank.** $200: the most the rule can hold at once (8 positions × 25 contracts × under $1, all settled on the
    Monday after the week, before the next week's first fill).
12. **Information only (no gate, no change to rules 1-11):** the same rules deciding at 16:00 ET (fills at 17:00 ET);
    the model's Brier score minus the standing midpoint's at every decision with a two-sided quote (mean by week, t by
    week); the signal rate and the standing quote's age; P&L by year, by decision weekday, by side and by fill price.

## Costs
- **Primary:** the standing ask one hour after the decision (best price, top of book) plus Kalshi's taker fee, rounded
  up to the cent per order. Kalshi charges nothing else (no funding; settlement is free).
- **Stress:** every fill 2¢ worse (q′ + 0.02, at most 0.99), with the fee recomputed at that price. The hourly candles
  carry no size. Today's book (probe, week ending 2026-12-06) held 2-238 contracts at the best level of the strikes
  near the money, typically about 20, so 25 contracts may take part of a second level; 2¢ covers one level.

## Control
Cash. The luck gate's t is the t-statistic of the weekly P&L against zero over the units. A replay of a rule on
quotes that can be traded needs no placebo to beat; the information in rule 12 says whether the model beat the
standing midpoint.

## Bar
- **Unit:** a week with at least one fill. VOID if units < 30.
- **luck:** t ≥ 2.61 (weekly P&L at primary costs, over the units).
- **stress:** stress_pct_month > 0.
- **money:** pct_month ≥ 5.0, where pct_month = total primary P&L ÷ $200 ÷ months × 100, and months = the calendar
  span from Monday 2021-07-12 to Sunday 2026-11-29 (1,967 days) ÷ 30.4375. Excluded and idle weeks count as months.
- **one_bet:** pct_month_without_best ≥ 2.5, the same without the single best week (a week is one outcome, so it is
  the event cluster).
- **Real, too small:** t ≥ 2.61 with pct_month below 5.0.

## Power
- **Units expected:** about 280 weeks, of which roughly 70 are excluded by rule 2 (about 13 a year), so about 210
  included weeks; the share with a fill is unknown before the data. If half of them fill, about 105 units.
- **One unit's result:** a 25-contract position at 30-70¢ has a payout sd of about $11-12; with one to three
  correlated positions a week, a unit's sd is about $15-25 (an estimate; the screen reports the measured one).
- **The money bar's effect:** +5% a month on $200 is $10 a month, $2.30 a calendar week, about $4.5 a unit if half the
  weeks fill. At a unit sd of about $20 that is a unit Sharpe of about 0.22, so 105 units give an expected t of about
  2.3 against the gate's 2.61: about 40% power at exactly the bar's effect, and over 95% at twice it. A screen this
  size can see an effect at the bar; a smaller one would be "real, too small" at best.
- **Forward stage (registration condition 3, written before the data):** a 180-day stage holds about 26 weeks, of
  which about 20 are included and, at the screen's fill share, fewer have a fill. Units needed at the experiment's
  luck bar 2.0 are ((2.0 + 0.84) × sd ÷ mean)² with the screen's weekly mean and sd at stress costs
  (`forward_power.weeks_needed_at_bar_2` against `forward_power.stage_180d_units`). That holds only at a weekly Sharpe
  of about 0.8 or more. So a pass registers nothing unless the screen's own numbers show that; otherwise a pass is
  recorded for the map (family R's P) and the next design would need more independent weeks a stage, such as more
  partly published series.
