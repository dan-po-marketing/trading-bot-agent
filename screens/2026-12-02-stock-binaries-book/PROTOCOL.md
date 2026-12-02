# Measurement (2026-12-02): strategy 41 at the recorded ask

Director, at the request of the lead directive (`reports/lead-20261201.md`, "Next" item 1). Written on 2026-12-02 at
about 00:40 UTC, **before any file under `lab/bookdata/` was opened**: no snapshot, price, size, market list or coverage
figure of the order-book record was read before the freeze. Kind: `measurement` (`gates.json`). It tests no profit:
it counts how many times a day the forward rule below would get a real fill, and compares that with the number a
180-day stage needs. It does not count in S.

**Revive of strategy 41 on new information.** Screen 25 (`screens/2026-11-28-stock-binaries/`, strategies #41)
priced entries from the last taker buy and made +21.8% a dollar at stress costs (t 2.38 by date, bar 2.54). Whether a
stage of up to 180 days could confirm it depends on two numbers nobody had: how many signals a day exist at the real
ask, and how much size sits there. Since 2026-12-01 the lab records the real books of these markets every 5 minutes
(`lab/books.py`, set `pm-updown`). That record is the new information. The maker variants (strategies 42, 43) stay
closed.

## Mechanism
- Polymarket's daily "<Name> (<TICKER>) Up or Down on <date>" markets resolve on the official close against the
  previous close and trade while the exchange is shut. Binance's stock perpetuals trade around the clock and show the
  overnight move first. Screen 25 found that the quotes lag the perp (the model beat the midpoint's Brier at 15,989
  decision times, t 3.54 by date).
- **Who pays:** makers and holders whose quotes stay anchored to the last close while the perp moves; they sell the
  side the move favours too cheaply.
- **The number that shows whether they still pay:** signals per trading day, the decision times at which the side the
  perp favours can be bought for $25 at a walked ask at least 8¢ under the model. If the makers now follow the perp,
  this count falls toward zero. This measurement records that count and the fills that follow.

## Data
- **Books:** `lab/books.py`, set `pm-updown`: one snapshot per 5-minute slot, the best 5 levels of the Up token's book
  as `[price, size in shares]`, best first. A snapshot's `ts` is when the recorder received it; it is used only at or
  after `ts`. Down's book is the mirror of Up's: Down asks = 1 − Up bids, with the same sizes (`cloud/bookrec/README.md`:
  359 of 360 pairs identical). A missing slot is never filled from another.
- **Markets:** `books.markets("pm-updown")` (`ticker` from the title, `end_ts` = the close). A market's target day D is
  the Eastern date of its `end_ts`.
- **Perp price at time s (M_s):** the close of the latest Binance 1-minute bar (USDⓈ-M `<TICKER>USDT`, daily archives
  at `data.binance.vision/data/futures/um/daily/klines/`) that ended at or before s, if it ended at most 10 minutes
  before s; else none. Known at s: the bar closed before s.
- **Calendar:** NYSE trading days; holidays in `params.json` (2026-11-26, 2026-12-25, 2027-01-01, 2027-01-18, …).
  C, the previous close, is the official close of the last trading day before D: 16:00 ET, or 13:00 ET on the early
  closes 2026-11-27 and 2026-12-24 (a calendar fact; screen 25's window had no early close as a C). ET = UTC − 5 from
  2026-11-01 06:00 UTC to 2027-03-14 07:00 UTC.
- **Nothing else.** No outcome, no resolved price and no trade of these markets is read; `last` (the last trade
  price) is not used.

## Rules
### A. The forward rule (complete, as the experiment would run it)
Screen 25's universe, model, σ, θ and stake, unchanged (its `PROTOCOL.md`: Universe, rules 1, 3, 5 and 6); its rule 4
(the evidenced ask) is replaced by recorded books.
1. **Universe:** markets whose ticker is one of AAPL, AMZN, COIN, EWY, GOOGL, HOOD, META, MSFT, MU, NFLX, NVDA, PLTR,
   QQQ, RKLB, SPY, TSLA, TTWO (each has a same-instrument Binance perpetual).
2. **σ (screen 25 rule 1):** the sample standard deviation of the perp's log returns between consecutive trading-day
   closes (M at each day's official close) over the 20 returns ending at C; a return needs both closes; at least 15
   returns, else the market is skipped.
3. **Decision times (screen 25 rule 2):** 17:00, 21:00, 01:00, 05:00 and 09:00 ET, from C + 1 h through 09:00 ET on D
   (five a weeknight, fifteen before a Monday).
4. **Decision snapshot:** the first snapshot with t ≤ ts ≤ t + 10 minutes. With none, that decision time is skipped.
5. **Model (screen 25 rule 3), at s = the decision snapshot's ts:** r = ln(M_s ÷ M_C); h = hours from C to s;
   T = hours from C to 09:30 ET on D; f = 0.75 + 0.25 × (1 − h ÷ T); P_up = Φ(r ÷ (σ√f)); P_down = 1 − P_up. A market
   without M_s or M_C is skipped at that time.
6. **Ask of a side:** the average price of buying $25 of that side by walking the snapshot's levels for that side
   (Up: Up's asks; Down: 1 − Up's bids, same sizes), cheapest first. If the 5 levels hold less than $25, that side
   cannot be bought there.
7. **Signal:** a side's edge e = P_side − ask ≥ 8¢ (compared with a tolerance of 10⁻⁹ for float noise). If both
   sides qualify, the larger edge. Only markets without a position are evaluated (one position per market, screen 25
   rule 5).
8. **Fill:** at the fill snapshot, the first snapshot with ts_d + 5 min ≤ ts ≤ ts_d + 15 min (ts_d = the decision
   snapshot's ts), buy $25 of the signalled side by walking that snapshot's levels, if the average price is at most
   the decision ask + 1¢. Otherwise (no such snapshot, the market absent from it, less than $25 on the levels, or a
   price above the decision ask + 1¢) there is no fill and no position at that decision time; the market may signal
   again at a later decision time.
9. **Position (screen 25 rules 5, 6):** $25 at the fill price, shares = 25 ÷ price, the taker fee
   shares × 0.05 × price × (1 − price), held to the result ($1 a share if the side wins); $1,000 bank, each stake back
   at D's close.

### B. The measurement
1. **Window:** target days D from 2026-12-03 (the first D whose decision times all fall after the freeze), in order.
   A day is judged once the record reaches its last decision time + 10 + 15 minutes + 1 hour. It **qualifies** when at
   least 90% of its decision times have a decision snapshot. The window is the first 10 qualifying days. If 30 trading
   days are judged with fewer than 10 qualifying, the measurement stops there (void).
2. **Count**, over the qualifying days, by rule A applied to the recorded books: `units` (decision times with a
   decision snapshot), `signals` (rule A7, at every decision time of a market without a position), `fills` (rule A8).
   `fills_per_day` = fills ÷ qualifying days. No outcome, resolved price or profit is read or computed.
3. **Waiting:** `measure.py` exits with code 3 and writes nothing until the window is complete and Binance's archive
   holds every day the rule needs (a day file still missing 3 days after its date counts as missing bars). While it
   waits it prints only the judged days' coverage.
4. **Information only, no gate (none of it may change rule A):** the spread of the Up book (Down's is the same) at
   each market decision; the dollars at each side's best ask; the share of market decisions where $25 can be bought
   on each side; how many consecutive later snapshots (within 1 hour) keep a signal's $25 price at or under its
   decision ask + 1¢; why signals did not fill; and these counts by decision hour and by ticker.
5. `measure.py selftest` checks the rule's functions on synthetic books (no market data) before the measurement.

## Costs
For the experiment (none is computed here): primary, the walked ask of rule A8 plus the taker fee
0.05 × p × (1 − p) a share (makers' 25% rebate not counted); stress, every fill 1¢ worse (and the fee at that price),
as in screen 25.

## Control
For the experiment: cash (its P&L against zero), as in screen 25, plus the model's Brier against the book's midpoint as
information. For this measurement there is no control: it counts capacity, and its gate comes from the power
arithmetic below, fixed before any book was read.

## Bar
- **GO** if `fills_per_day` ≥ **2.80** (`gates.json`, gate `capacity`). NO-GO otherwise.
- **VOID** if `units` < 30 or `qualifying_days` < 10.
- After GO: build the experiment in that run with rule A copied unchanged, a Power section per the charter's Length
  rule and weekly checkpoints; the measurement's days never count toward the bar. After NO-GO: strategy 41's branch
  is closed with the measured numbers, and no other variant of it is designed.

## Power
Arithmetic: `screens/2026-12-02-notes-stock-binaries-power/power.py` (`power.json`). It read only screen 25's stored
units (186 positions on 100 dates) and results, no price and no book.
- One position at stress costs ($25 stake): mean μ = $5.449, standard deviation s = $33.21 (s ÷ μ = 6.09).
- Correlation of two positions inside one date: −0.008 (one-way ANOVA) and +0.042 (pairwise, 135 pairs); both are
  within noise of zero, and the larger, ρ = 0.042, is used so that the choice can only raise the gate.
- Luck bar of the experiment: max(2.0, √(2 ln 3)) = 2.0 (N = 3 with it). Units needed = ((2.0 + 0.84) × sd ÷ mean)² of
  one date's P&L; with independent positions that is (2.84 × 6.09)² = 300 positions.
- A 180-day stage from 2026-12-18 holds **122** NYSE trading days.
- **Model A** (exactly k fills on every date): units needed = 300 × (1 + (k − 1)ρ) ÷ k ≤ 122 at k ≥ **2.62**.
- **Model B** (Poisson(k) fills a date; t over dates with a position, as screen 25 computed it): units available
  122 × (1 − e^−k); the date P&L's variance s²E[N] + ρs²E[N(N − 1)] + μ²var(N) given N ≥ 1; needed ≤ available at
  k ≥ **2.80**.
- **Gate: fills per trading day ≥ 2.80**, the larger of the two, rounded up. Screen 25 had about 1.1 positions a target
  day at the evidenced ask; its midpoint + 1¢ version had about 5.
- The measurement itself: 10 qualifying days hold about 70 decision times (5 a weeknight, 15 before a Monday), above
  the void floor of 30.
