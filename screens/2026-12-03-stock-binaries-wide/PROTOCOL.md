# Measurement (2026-12-03): family Q, wider: every referenced market, a 30-minute grid, stakes sized by the book

Director, at the request of lead directive 2 (`reports/lead-20261204.md`, "Next" item 2). Written on 2026-12-03 at
about 23:50 UTC, **before any book of the order-book record was read**: no snapshot, price or size from
`lab/bookdata/` was opened before the freeze. Two files were read there, neither a book:
- the market list `lab/bookdata/pm-updown/markets.json`, for tickers and end times only, to name the universe the
  directive asks for;
- the recorder's `lab/bookdata/status.json`, which gave 24-hour slot coverage of 0.958.

Kind: `measurement` (`gates.json`). It tests no profit and reads no outcome. It counts the fills the forward rule below
would get at the recorded books, and compares the stakes they take with what a 180-day stage needs. It does not count
in S.

**A separate shot from the first measurement.** `screens/2026-12-02-stock-binaries-book/` (17 tickers, 5 decision
times a night, $25 stakes) stays frozen and untouched, and keeps its own verdict. This one widens three things the
directive names:
- the universe: every market in the record whose underlying has a keyless reference that trades around the clock;
- the decision grid: every 30 minutes;
- the stake: the dollars the book offers near its best ask.

Model, threshold, fill rule and stress are the first measurement's.

## Mechanism
- Polymarket's daily "<Name> (<TICKER>) Up or Down on <date>" markets resolve on the official close against the
  previous close. They trade while the exchange is shut. A Binance perpetual on the same instrument, or on the ETF
  that tracks the same index, trades around the clock and shows the overnight move first. Screen 25 found that the
  quotes lag the perp: the model beat the midpoint's Brier at 15,989 decision times, t 3.54 by date.
- **Who pays:** makers whose overnight quotes stay anchored to the last close while the perp moves. They sell the side
  the move favours too cheaply.
- **The number that shows whether they still pay:** fills a trading day and the dollars they take. A fill is a
  decision time where the side the perp favours can be bought at a walked ask at least 8¢ under the model, and still
  bought at the next snapshot. If the makers now follow the perp, fills fall toward zero, and the power ratio below
  falls with them.
- **Why wider:** the first measurement can only see 5 decision times a night at a fixed $25. If edges appear and fade
  within the hour, or the book holds more than $25 near its best ask, the first count understates what a stage could
  hold. This shot measures that.

## Data
- **Books:** `lab/books.py`, set `pm-updown`.
  - One snapshot per 5-minute slot, holding the best 5 levels of the Up token's book as `[price, size in shares]`,
    best first.
  - A snapshot's `ts` is when the recorder received it, and it is used only at or after `ts`.
  - Down's book mirrors Up's: Down asks = 1 − Up bids, with the same sizes.
  - A missing slot is never filled from another.
- **Markets:** `books.markets("pm-updown")`, with `ticker` from the title and `end_ts` = the close. A market's target
  day D is the Eastern date of its `end_ts`.
- **Reference price at time s (M_s):** the close of the latest Binance 1-minute bar of the ticker's reference that ended
  at or before s, if it ended at most 10 minutes before s; otherwise none.
  - The references are Binance USDⓈ-M perpetuals, named in `params.json` → `reference`.
  - Their archives are at `data.binance.vision/data/futures/um/daily/klines/<SYMBOL>/1m/`, keyless.
  - The value is known at s, because the bar closed before s.
- **Calendar:** NYSE trading days, with holidays and early closes in `params.json`.
  - C, the previous close, is the official close of the last trading day before D: 16:00 ET, or 13:00 ET on
    2026-11-27 and 2026-12-24.
  - ET = UTC − 5 from 2026-11-01 06:00 UTC to 2027-03-14 07:00 UTC.
- **Ex-dividend days of the proxy ETFs:** SPY 2026-12-18, QQQ 2026-12-21 and IWM 2026-12-15, from the dividendvision.com
  calendars read on 2026-12-03 (`params.json` → `proxy_ex_dividend_days`).
- **Nothing else.** No outcome, no resolved price and no trade of these markets is read. `last`, the last trade price,
  is not used.

## Rules
### A. The forward rule (complete, as an experiment would run it)
1. **Universe: 20 tickers**, each with its reference in `params.json`:
   - The 17 with a same-instrument perp, the first measurement's universe: AAPL, AMZN, COIN, EWY, GOOGL, HOOD, META,
     MSFT, MU, NFLX, NVDA, PLTR, QQQ, RKLB, SPY, TSLA, TTWO.
   - Three indices, each priced by the perp of the ETF that tracks it, as in screens 26 and 27: **SPX** (SPYUSDT),
     **NDX** (QQQUSDT) and **RUT** (IWMUSDT; Binance listed it 2026-06-08, so the σ window is covered).
   - At the freeze the market list held 30 markets per target day. 17 of the 20 tickers were among them; QQQ, TTWO and
     NDX were not. Any of the 20 that appear later is measured.
   - **Not included, and why.** The directive adds indices, ETFs and commodities with a nameable reference and a
     readable archive:
     - **DJIA, NYA:** no perp on the same index or on an ETF that tracks it. Binance's DIAUSDT is a crypto token, not
       the Dow ETF.
     - **DAX, UKX, NIK, HSI:** no keyless around-the-clock reference with an archive could be named. Their sessions are
       also not the NYSE's, while C, T and the grid below are NYSE times.
     - **XAUUSD, XAGUSD, NG, DXY:** these underlyings trade about 23 hours a day, so there is no overnight closure.
       Rule A5's split of the variance between closed hours and the session (f), and its 09:30 ET open, mean nothing
       for them. Screen 25's edge, which the power arithmetic uses, was measured only on stock markets while the
       exchange was shut. Pricing these would need a different model, so it would be a different shot from this one,
       which keeps the first measurement's model. DXY also has no archived perp.
     - **OPEN, ABNB, SPCX:** single stocks, not an index, ETF or commodity, so outside what the directive adds. Also,
       Binance's OPENUSDT is a crypto token, ABNB has no perp, and screens 26 and 35 classed SPCXUSDT as pre-IPO.
2. **σ (screen 25 rule 1):** the sample standard deviation of the reference's log returns between consecutive
   trading-day closes (M at each day's official close), over the 20 returns ending at C. A return needs both closes.
   At least 15 returns are needed, or the market is skipped.
3. **Proxy ex-dividend days:** an index priced by an ETF's perp (SPX, NDX, RUT) is skipped on its ETF's ex-dividend
   target day. The ETF opens lower by the dividend and the index does not.
4. **Decision times:**
   - t = C + 1 hour, then every 30 minutes while t ≤ 09:25 ET on D, plus 09:25 ET on D.
   - That is 34 times on a weeknight and 130 before a Monday (184 before Monday 2026-12-28, after the 12-24 early
     close).
5. **Decision snapshot:** the first snapshot with t ≤ ts ≤ min(t + 10 minutes, 09:30 ET on D − 1 second). With none,
   that decision time is skipped.
6. **Model (screen 25 rule 3), at s = the decision snapshot's ts:**
   - r = ln(M_s ÷ M_C); h = hours from C to s; T = hours from C to 09:30 ET on D.
   - f = 0.75 + 0.25 × (1 − h ÷ T).
   - P_up = Φ(r ÷ (σ√f)); P_down = 1 − P_up.
   - A market without M_s or M_C is skipped at that time.
7. **Stake and ask of a side** (the directive's stake):
   - Take the side's levels in the decision snapshot, cheapest first. For Up, these are Up's asks; for Down, 1 − Up's
     bids, with the same sizes.
   - The **stake** is the dollars offered at prices at most 1¢ above the side's best ask, capped at **$100**.
   - If that is under **$5**, the side cannot be bought at that time.
   - The **decision ask** is the average price of buying the stake by walking the levels.
8. **Signal:** a side's edge e = P_side − decision ask ≥ **8¢**, compared with a tolerance of 10⁻⁹ for float noise.
   - If both sides qualify, take the larger edge.
   - Only markets without a position on D are evaluated: at most one position per market.
9. **Fill:**
   - The fill snapshot is the first snapshot with ts_d + 5 min ≤ ts ≤ ts_d + 15 min, where ts_d is the decision
     snapshot's ts.
   - Buy the **same stake** of the signalled side by walking that snapshot's levels. It fills if the average price is
     at most the decision ask + **1¢**.
   - All or nothing. There is no fill, and no position at that time, in four cases: no such snapshot, the market absent
     from it, the 5 levels holding less than the stake, or a price above the decision ask + 1¢. The market may signal
     again at a later decision time.
   - A fill for the 09:25 ET decision time can land after the 09:30 open. It counts, because its price is a quote that
     could be traded then. The directive's grid implies this.
10. **Position:** the stake at the fill price, with shares = stake ÷ price, held to the result ($1 a share if the side
    wins). The taker fee is shares × 0.05 × price × (1 − price). All of D's positions are open together from their
    fills to D's close and never overlap another target day's.

### B. The measurement
1. **Window:**
   - Target days D from 2026-12-05, in order. The first is Monday 2026-12-07, and its first decision time is Friday
     2026-12-04 22:00 UTC, after this freeze.
   - A day is judged once the record reaches its last decision time + 10 + 15 minutes + 1 hour.
   - A day **qualifies** when at least 90% of its decision times have a decision snapshot.
   - The window is the first 10 qualifying days. If 30 trading days are judged with fewer than 10 qualifying, the
     measurement stops there (void).
2. **Counts, by rule A applied to the recorded books over the qualifying days:**
   - `units`: decision times with a decision snapshot;
   - `signals`: rule A8;
   - `fills`: rule A9, with their stakes;
   - `fills_per_day`.
3. **Arithmetic, with no outcome read:** `power_ratio` (Power) and `money_ceiling_pct_month`, `bank_usd` and
   `usd_month` (Bar). Both use screen 25's per-dollar figures at stress costs, applied to the stakes this measurement
   fills.
4. **Waiting:** `measure.py` exits with code 3 and writes nothing until both conditions hold:
   - the window is complete;
   - Binance's archive holds every day the rule needs. A day file still missing 3 days after its date counts as
     missing bars.

   While it waits it prints only the judged days' coverage.
5. **Information only, no gate.** None of it may change rule A:
   - the Up book's spread at each market decision;
   - the dollars at each side's best ask;
   - the stakes offered, and the share of side-decisions where a stake of at least $5 exists;
   - the share of side-decisions where the stake's ask is within 1¢ of the midpoint;
   - how many later snapshots, within 1 hour, keep a signal's stake at or under its decision ask + 1¢;
   - the edge at signal, and why signals did not fill;
   - fills by decision hour and by ticker;
   - the index products' share of the filled stake;
   - the power ratio if all five index products (SPX, SPY, NDX, QQQ, RUT) were one cluster.
6. `measure.py selftest` checks the rule's functions and the arithmetic on synthetic data (no market data) before the
   measurement runs.

## Costs
For the experiment (nothing is computed here), as in screen 25 and the first measurement:
- **Primary:** the walked ask of rule A9, plus the taker fee 0.05 × p × (1 − p) a share. Makers' 25% rebate is not
  counted.
- **Stress:** every fill 1¢ worse, with the fee at that price.

The power and money arithmetic uses screen 25's figures at stress costs.

## Control
- **For the experiment:** cash (its P&L against zero), as in screen 25, plus the model's Brier against the book's
  midpoint as information.
- **For this measurement:** no control. It counts capacity, and its gates come from the arithmetic below, fixed before
  any book was read.

## Bar
- **GO** if both hold:
  - `power_ratio` ≥ **1.0** (gate `power`);
  - `money_ceiling_pct_month` ≥ **5.0** (gate `money`).

  **NO-GO** otherwise. **VOID** if `units` < 30 or `qualifying_days` < 10.
- **Bank:** the cap on capital at work at one moment (charter, Pass condition 1, as amended 2026-12-04).
  - Here, `bank_usd` is the largest total stake filled on one target day in the window. One day's positions are all
    open together, and two days' never are.
  - `usd_month` = $0.21794 a dollar (screen 25's mean at stress) × the average stake filled per qualifying day
    × 122 ÷ 6 trading days a month.
  - `money_ceiling_pct_month` = 100 × `usd_month` ÷ `bank_usd`, with the dollars written beside it.
  - This is a ceiling at screen 25's edge, not a forecast. The money test that counts is the experiment's own.
- **After GO:**
  - The next director run builds the experiment with rule A unchanged.
  - Its protocol sets the bank at `bank_usd` rounded up to the next $100. Its Power section repeats this arithmetic on
    the measured stakes, and it has weekly checkpoints.
  - The measurement's days never count toward the bar.
  - If both measurements say GO, the lab still runs one Q experiment: the director picks one and writes why.
- **After NO-GO:** this wider rule is closed with the measured numbers, and no other variant of it is designed. Family
  Q stays open only if the first measurement says GO.

## Power
The arithmetic is the first measurement's (`screens/2026-12-02-notes-stock-binaries-power/power.json`, from screen 25's
186 positions at stress costs), per dollar staked, with the numbers in `params.json` → `power`:
- **Inputs:** mean μ = $0.21794 a dollar; standard deviation sd = $1.32831 a dollar; correlation of two positions
  inside one date ρ = 0.04172.
- **Luck bar:** 2.0, since √(2 ln N) < 2 while N ≤ 7. Power z = 0.84.
- **Stage:** a 180-day stage from 2026-12-22 holds **122** NYSE trading days.
- **Per qualifying day d:** W_d = the total stake filled; C_d = the sum over clusters of the cluster's stake squared.
  - A cluster is one ticker, or an index with the ETF whose perp prices it: SPX with SPY, NDX with QQQ. Those are
    counted as fully correlated.
  - Different indices and stocks pair at ρ, as SPY and QQQ did in the first measurement.
- **Over the days with a fill:**
  - date mean m = μ E[W];
  - date variance V = sd² (E[C] + ρ (E[W²] − E[C])) + μ² var(W).
- **Units needed** = ((2.0 + 0.84) √V ÷ m)². **Units available** = 122 × the share of qualifying days with a fill.
  **`power_ratio`** = available ÷ needed.
- **Consistency check.** With equal $25 stakes and one position per ticker, this is exactly the first measurement's
  Model B (`power.py`, `needed_b`). There, Poisson fills at 2.80 a day give a ratio of about 1.0, which was its gate.
  - The ratio does not depend on the size of the stakes, only on how unequal they are and how fills spread across days.
  - The bank enters only the money gate.
  - `measure.py selftest` checks the reduction, the scale invariance and the cluster effect.
- **Size of the measurement:** 10 qualifying days hold at least 340 decision times, far above the void floor of 30.
