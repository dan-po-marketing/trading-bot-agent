# E6: Polymarket's daily stock "Up or Down" markets against the around-the-clock perps, forward at the recorded ask (family Q)

Written 2026-12-04 by the director, at the request of lead directive 3 (`reports/lead-20261204-3.md`, item 2), before
registration and before any forward data. **No book of the order-book record was opened to build it.** Its tests are
synthetic (`selftest.py`) or start at the moment they run, so they read no recorded book. It registers in the
director's run on or after 2026-12-05 15:00 UTC, a day after E5, because the charter allows one registration a day.

**Where the rule comes from.** Rule A of the wide measurement (`screens/2026-12-03-stock-binaries-wide/PROTOCOL.md`)
is used unchanged; it was frozen on 2026-12-03 at about 23:50 UTC, before any book was read. Its numbers are copied
into `params.json`, and its functions into `exp.py`. There is **one addition**, which the charter requires: a cap on
each target day's total stake, which is the bank (rule 11).

**Why this is not a repeat of a dead strategy.** Strategy 41 (screen 25) is dev-dead on its luck gate alone, and the
charter gives a dev-dead idea no slot. This experiment trades a different rule, built on information the screen could
not have:
- **Fills.** It fills at the recorded ask of a snapshot 5-15 minutes after the decision, and only if the stake is still
  there. #41 used the latest taker price of the previous hour instead.
- **Timing and stakes.** It decides every 30 minutes instead of 5 times a night. Each stake is sized by the dollars the
  book showed within 1¢ of its best ask, instead of a fixed $25.
- **Universe.** It adds SPX, NDX and RUT through the SPY, QQQ and IWM perps.

None of this could be replayed: the order-book record starts on 2026-12-01. Lead directive 1 (12-02) already planned
a slot for this rule after a GO. Lead directive 3 moved it ahead of the measurements so that its stage can end by the
deadline. The two measurements stay frozen and report on their dates. A NO-GO does not stop E6, and a GO changes
nothing in it.

## Hypothesis
- **The market.** Polymarket's daily "<Name> (<TICKER>) Up or Down on <date>" markets resolve on the official close
  against the previous close. They trade while the exchange is shut. A Binance perpetual on the same instrument, or on
  the ETF that tracks the same index, trades around the clock and shows the overnight move first.
- **The evidence.** Screen 25 (#41) found that the quotes lag the perp: the model beat the midpoint's Brier at 15,989
  decision times (t 3.54 by date), and its taker rule made +25.2% a dollar on 186 positions (stress +21.8%).
- **Who pays:** makers whose overnight quotes stay anchored to the last close while the perp moves. They sell the side
  the move favours too cheaply, and they keep quoting because each market lives one day and is listed again the next.
- **The number that shows whether they still pay:** fills a trading day and the days with a fill (`fills_per_day`,
  `days_with_fill`). A fill needs a stake that is 8¢ under the model at one snapshot and still there 5-15 minutes
  later. If the makers now follow the perp, fills fall toward zero, and the falsifier fires (Falsifier).
- **Against:**
  - #41's taker rule lost −5.7% a dollar from September to November (50 positions), while the midpoint lag held.
  - Two maker variants (#42, #43) lost the gap to adverse selection.

## Data
All are keyless and public; the decision uses only what was recorded or published before it.
- **Books:** `lab/books.py`, set `pm-updown` (charter, hard rule 2: the order-book recorder).
  - One snapshot per 5-minute slot, with the best 5 levels of the Up token's book as `[price, size in shares]`.
  - A snapshot's `ts` is when the recorder received it, and the snapshot is used only at or after `ts`.
  - Down's book mirrors Up's: Down asks = 1 − Up bids, with the same sizes.
  - A missing slot is never filled from another.
- **Markets:** `books.markets("pm-updown")`: `ticker`, `end_ts` (the close) and `condition_id`. A market's target day D
  is the Eastern date of its `end_ts`.
- **Reference price at time s (M_s):** the close of the latest Binance 1-minute bar of the ticker's reference that ended
  at or before s, if it ended at most 10 minutes before s.
  - The references are Binance USDⓈ-M perpetuals (`params.json` → `reference`).
  - Their archive is keyless and reachable from the runners: `data.binance.vision/data/futures/um/daily/klines/<SYMBOL>/1m/`.
  - The value is known at s, because the bar closed before s.
  - M at each trading day's official close is stored in `state/closes.json` for σ (rule 2).
- **Calendar:** NYSE trading days, holidays and early closes (`params.json`). C, the previous close, is 16:00 ET on
  the last trading day before D, or 13:00 ET on 2026-12-24. ET = UTC − 5 until 2027-03-14.
- **Ex-dividend days of the proxy ETFs:** SPY 2026-12-18, QQQ 2026-12-21 and IWM 2026-12-15 (`params.json`).
- **Results:** CLOB `GET https://clob.polymarket.com/markets/<condition_id>`, from 10 minutes after the market's end.
  The token flagged `winner` pays $1 a share. A closed market with neither flag, both prices at 0.50 and orders no
  longer accepted pays $0.50 a share. Each position stores the bought token's id (the record's `up_token` or
  `down_token`) and is matched to the CLOB's token by that id, else by the outcome name ("Up" or "Down"). On
  2026-12-04, before registration, three open markets (AAPL, MSFT and AMZN for 2026-12-07) were checked for shape
  only. They have tokens named "Up" and "Down", each with a `winner` field, and ids equal to the record's. No result,
  price or book was read (`screens/2026-12-04-notes-q-forward-build/probe_tokens.py`).
- **Decisions are computed in arrears, point in time.** Binance publishes each UTC day's archive the next day. So a
  target day is computed once the record and the archive cover it, usually a day later. Each decision at t still uses
  only the first snapshot at or after t, perp bars that closed before that snapshot, and closes before C. Each fill
  uses a later snapshot. Every decision time is after registration.

## Rules
Rules 1-10 are rule A of the wide measurement, unchanged.
1. **Universe: 20 tickers**, each with its reference in `params.json`:
   - the 17 with a same-instrument perp: AAPL, AMZN, COIN, EWY, GOOGL, HOOD, META, MSFT, MU, NFLX, NVDA, PLTR, QQQ,
     RKLB, SPY, TSLA and TTWO;
   - SPX (SPYUSDT), NDX (QQQUSDT) and RUT (IWMUSDT).

   A ticker counts on the target days its market is listed in the record.
2. **σ:** the sample standard deviation of the reference's log returns between consecutive trading-day closes (M at
   each official close), over the 20 returns ending at C. A return needs both closes, and at least 15 returns are
   needed, or the market is skipped that day.
3. **Proxy ex-dividend days:** SPX, NDX and RUT are skipped on their ETF's ex-dividend target day.
4. **Decision times:** t = C + 1 hour, then every 30 minutes while t ≤ 09:25 ET on D, plus 09:25 ET on D.
5. **Decision snapshot:** the first snapshot with t ≤ ts ≤ min(t + 10 minutes, 09:30 ET on D − 1 second). With none,
   that decision time is skipped.
6. **Model, at s = the decision snapshot's ts:**
   - r = ln(M_s ÷ M_C); h = hours from C to s; T = hours from C to 09:30 ET on D;
   - f = 0.75 + 0.25 × (1 − h ÷ T);
   - P_up = Φ(r ÷ (σ√f)), and P_down = 1 − P_up.

   A market without M_s or M_C is skipped at that time.
7. **Stake and ask of a side.** Take the side's levels in the decision snapshot, cheapest first: Up's asks for Up, and
   1 − Up's bids for Down, with the same sizes.
   - The stake is the dollars offered at prices at most 1¢ above the side's best ask, capped at $100.
   - If that is under $5, the side cannot be bought at that time.
   - The decision ask is the average price of buying the stake by walking the levels.
8. **Signal:** a side's edge e = P_side − decision ask ≥ 8¢ (float tolerance 10⁻⁹).
   - If both sides qualify, take the larger edge.
   - Only markets without a position on D are evaluated: at most one position per market.
9. **Fill.** The fill snapshot is the first with ts_d + 5 min ≤ ts ≤ ts_d + 15 min.
   - Buy the same stake of the signalled side by walking that snapshot's levels. It fills if the average price is at
     most the decision ask + 1¢.
   - All or nothing. There is no fill when there is no such snapshot, the market is absent from it, the 5 levels hold
     less than the stake, or the price is above the decision ask + 1¢. The market may signal again later.
10. **Position:** the stake at the fill price, with shares = stake ÷ price, held to the result.
    - The taker fee is shares × 0.05 × price × (1 − price).
    - All of D's positions are open together from their fills to D's close, and never overlap another target day's.
11. **The day cap (the bank), the one addition to rule A.**
    - D's filled stakes may total at most **$500** (`day_cap_usd`).
    - A signal whose stake would take the total over $500 is skipped and recorded as `cap`. The market may signal
      again at a later decision time.
12. **Forward only.** Only decision times after registration count. The stage's target days are the trading days
    that have a decision time after registration and a close at or before the stage's end.
13. **When a target day is computed.**
    - The record must reach D's last decision time + 10 + 15 minutes + 1 hour.
    - Binance's archive must hold every UTC day the decisions and σ need. A day file still missing 3 days after its
      date counts as missing bars (rule 6 skips those decisions). A younger missing file makes the day wait.
    - Days are computed in order, and a computed day is never computed again.
14. **Results:** each position's market is read from the CLOB from 10 minutes after its end, at most 200 a tick,
    until it has resolved. If a position's token can't be found by id or by name, it stays unresolved and is never
    scored as lost, so it shows in `open_positions`.
15. **Accounting.**
    - A resolved position's P&L is shares × payout − stake − fee.
    - An unresolved position counts at its cost: P&L = −fee.
    - The bank is **$500**, the cap of rule 11 on the capital at work at one moment: one target day's positions are
      at risk from their fills to D's close, and two days' never overlap. Polymarket pays after the close, which is
      settlement, not risk.
16. **The stage** runs `forward_days` from registration, set so that it ends on 2027-01-03.
    - That is **29 days if registered on 2026-12-05** (the registering run sets 28 if it registers on 12-06, and so
      on).
    - Registered on 12-05 it holds **18 target days**, 2026-12-07..12-31; 12-25 and 2027-01-01 are holidays.
    - A confirming stage repeats these rules over its own window, from `confirm_start` in `lab/registry.json`.

## Costs
- **Primary:** the walked ask at the fill snapshot (rule 9), plus the taker fee 0.05 × p × (1 − p) a share. Makers'
  rebates are not counted. The spread is paid in full: every buy takes the ask.
- **Stress:** every fill 1¢ worse, with the fee at that price (`stress_add`).
- **Funding:** none (paper cash). **Model calls:** none.

## Control
**Cash, at 0,** as in screen 25. Beating 0 after the ask and the fee means beating the market's own price, which has
zero expected profit if it is fair.
- **The unit is a target day.** Positions inside one day share the overnight move (screen 25 measured ρ 0.042 between
  two of them), so they are not independent.
- **The test statistic** is the t of the daily P&L in dollars over target days with at least one position, all of
  them resolved: mean ÷ (sd ÷ √n).
- **Reported for information, not part of the bar:**
  - `brier_vs_mid`: per position, (P_side − y)² − (decision midpoint of the side − y)², with its t;
  - P&L by side and by ticker cluster;
  - fills a day, signals, why signals did not fill, and the share of decision times with a snapshot.

## Bar
**The luck bar** uses N = the number of experiments ever registered: 5 with this one (E1, E3, E4, E5, E6), so
max(2.0, √(2 ln 5)) = 2.0. It stays 2.0 up to N = 7.

Over the stage (29 days if registered on 12-05), at primary costs, all four must hold:
1. **Money:** net on the $500 bank ≥ +20% a month pro-rated, **+19.3% = $96.67** over 29 days (`money_bar_usd`).
   `metrics` reports `net_usd` and `usd_month` beside `net_pct`, and the largest stake and day stake the quotes
   absorbed.
2. **Not luck:** t (Control) ≥ max(2.0, √(2 ln N)).
3. **Not one bet:** net without the single best target day ≥ +10% a month pro-rated, **$48.33**. Net without the
   single best ticker cluster must clear the same line, with SPX and SPY as one cluster and NDX and QQQ as another.
   `net_wo_best_pct` is the smaller of the two.
4. **Not just exposure:** each position is a one-day binary bet on Up or Down, chosen by the model. It holds no asset
   between days, and P&L is reported by side.

**"Real, too small":** t ≥ 2.0 and net > 0 at stress costs, with condition 1 failing.

## Falsifier
`metrics` sets `falsified` if either holds:
- **The makers stopped paying (the mechanism's number):** after 10 target days have been computed
  (`falsifier_flow_days`), fewer than 3 of them had a fill (`falsifier_flow_min_fill_days`).
- **The bets lose:** at least 8 target days with a position have resolved (`falsifier_money_min_days`), and the t of
  the daily P&L is ≤ −2.0 (`falsifier_money_t`).

## Early stop
`step` records both tests once per checkpoint, in `state/checkpoints.jsonl`:
- **When:** at the first tick at or after stage day 7, 14, 21 and 28 (`checkpoint_days`).
- **On what:** the book as it stands, at primary costs.
- **Minimum:** at least 5 resolved target days with a position (`min_days_for_flags`).

**Early pass (`early_pass`):** at a checkpoint with e days elapsed, all of these hold:
- net on the bank ≥ +20% × e ÷ 30;
- net without the best day, and without the best cluster, ≥ +10% × e ÷ 30;
- t ≥ max(2.0, √(2 ln N)) + 1.0, which is 3.0 while N ≤ 7.

**Futility (`futile`):**
- The optimistic day is m + 1.3 × se (`futility_se_mult`), where m is the mean daily P&L over the units and se its
  standard error.
- The projected end net is (realized P&L + optimistic day × target days left × share of computed days with a fill) ÷
  $500.
- The flag is raised if that projection is below the money bar, +19.3% ($96.67) for a 29-day stage.

## Power
This is a deadline stage (charter, "Scale", Length, added 2026-12-04). It is registered by 2026-12-13 and ends by
2027-01-03. **Its power is unknown until the two measurements report** (about 12-17 and 12-18): they count the fills
and stakes the recorded books allow, and nothing else measures them. The charter allows registration on these terms
when the protocol says why the chance is unknown. What can be said now:
- **Units:** target days with a position, at most **18**.
- **Inputs, from screen 25's 186 positions at stress costs** (`params.json` → `power_reference`):
  - mean μ = +$0.218 a dollar;
  - sd = $1.328 a dollar, so a Sharpe of 0.164 per position;
  - ρ = 0.042 between two positions on one date.
- **The per-date Sharpe with n equal fills a day** is 0.164 × √(n ÷ (1 + (n − 1)ρ)).

  If the edge is screen 25's, the chance to reach t ≥ 2.0 on 18 dates is Φ(Sharpe × √18 − 2.0):

  | Fills a day | Per-date Sharpe | Chance |
  |---|---|---|
  | 1 | 0.16 | about 10% |
  | 3 | 0.27 | about 20% |
  | 5 | 0.34 | about 29% |
  | 10 | 0.44 | about 45% |
  | 20 (every market) | 0.55 | about 63% |
- **Units needed** = ((2.0 + 0.84) × sd ÷ mean)² by date: about 300 dates at one fill a day, 70 at five and 41 at
  ten. A stage of 18 dates cannot reach the Length rule's 80%, whatever the flow. The deadline-stage rule allows
  this, and the number is stated here.
- **The money bar is not the binding condition.** At screen 25's edge (+25.2% a dollar at primary costs), $96.67 over
  18 target days needs about **$21 a day staked**.
- **Against the edge itself:** the taker rule lost −5.7% a dollar in September-November. If that slice is the present,
  the stage will show a loss.
- **Bank: $500**, chosen before any book was read.
  - It is the cap of rule 11: five full $100 stakes on one day.
  - The measurement would have set it at its largest filled day, rounded up to the next $100. That number is not
    known yet, and the rule cannot wait for it.
  - $500 binds only on days with more than $500 of signals. A larger bank would make the money condition stricter,
    and a smaller one would skip more signals.

## Stop
- The stage ends `forward_days` after registration, on 2027-01-03, with checkpoints on days 7, 14, 21 and 28.
- The observer judges at the flags and at the end, against the Bar. The lab's deadline answer on 2027-01-04 reads
  E6's `metrics`.
  - Its last target day is 12-31, and its archive is published on 2027-01-01, so every day should be computed by the
    end.
  - If one still waits, `metrics` shows it (`target_days` − `target_days_processed`), and the result is final when it
    is computed.
- A pass starts a confirming stage of the same length with the same files.
- Otherwise the experiment closes.
