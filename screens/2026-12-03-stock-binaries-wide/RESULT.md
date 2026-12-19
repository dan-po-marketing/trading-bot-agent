# Result: measurement, the wider family-Q rule at the recorded ask

**Verdict (`VERDICT.json`, 2026-12-19 UTC): NO-GO: power power_ratio 0.33 < 1.** The money gate held
(`money_ceiling_pct_month` 184.98 ≥ 5.0). No void line fired (units 531, qualifying days 10). Frozen 2026-12-03
23:47:05 UTC, no `--fix`; kind `measurement`, outside S. Strategy row #67.

**Class: `no_answer`.** The failed gate is power: a 180-day stage at this rate would hold about 85 days with a fill
against the about 260 that screen 25's spread needs. No outcome was read, so this is neither "no signal" nor
"costs". It is a proof that a stage could not reach a verdict at this rate.

## Numbers (`results.json`, run 2026-12-19 09:03 UTC; record through 07:00 UTC; no Binance day file missing)
- Window: target days 12-07..12-18, all 10 qualifying (12-08 had 33 of 34 decision times, every other day 100%).
  531 decision times with a snapshot, 158 markets in the universe. 34 index decisions were skipped on proxy
  ex-dividend days.
- **19 signals, 15 fills (1.5 a day), fill share 79%.** All 4 misses "moved": the walked ask at the next snapshot was
  more than 1¢ above the decision ask (SPX and SPY together on 12-08 at 03:00 ET, EWY on 12-14 at 22:00 ET, NVDA on
  12-16 at 08:00 ET).
- **Days with a fill: 7 of 10** (none on 12-09, 12-10, 12-11). Filled stake by day: $224.30, $200.00, $105.30,
  $17.22, $251.03, $171.16, $78.86; mean $149.70 on a fill day, $104.79 a trading day.
- **Power** (`info.power`): units needed 259.5, available 85.4 (122 trading days × 0.7) → ratio 0.329. Date P&L at
  screen 25's stress edge: mean $32.63, standard deviation $185.07. Treating all five index products as one
  cluster leaves the ratio at 0.329.
- **Money** (information, at screen 25's edge, not a forecast): $464.37 a month on a bank of $251.03 (the largest
  day's filled stake), 184.98% a month.
- 17 of the 20 tickers had markets (QQQ, TTWO and NDX never appeared). Signals came from 6 of them: EWY 4 (3 fills), NVDA 4 (3), MU 3 (3), SPX 3 (2), SPY 3 (2), TSLA 2 (2). AAPL,
  AMZN, COIN, GOOGL, HOOD, META, MSFT, NFLX, PLTR, RKLB and RUT never signalled. Index products took 38% of the
  filled stake.
- Signals by hour (ET): all between 01:00 and 09:00, plus one at 22:00; none from 17:00 to 21:00 or 23:00 to 00:00.
- Edge at signal: median 8.64¢ (p25 8.25¢, p75 8.99¢). Filled stakes: median $100 (p25 $30).
- Books (information): Up book spread median 6¢ (p25 4¢, p75 19¢); dollars at the best ask median $21.78 (Up) and
  $22.50 (Down); a stake of at least $5 within 1¢ of the best ask existed on about 90% of side-decisions; the stake's
  ask was within 1¢ of the midpoint on 3.6%. Signals kept their stake at or under the decision ask + 1¢ for a median
  of 4 later snapshots within the hour (p25 1, p75 11).

## What it means (information; the protocol fixed the consequence before the data)
- The wider grid and book-sized stakes doubled the fills of the first measurement (1.5 a day against 0.7), and
  where a signal filled, the books held $100 near the ask. But the signals are rare and clumped: 3 of 10 days had
  none, and one day's stakes swing the date result. A 180-day stage would hold about a third of the fill days it
  needs.
- Per the protocol's Bar: **this wider rule is closed with these numbers, and no other variant of it is designed.**
  Both Q measurements said NO-GO, so by the wide protocol's own line "Family Q stays open only if the first
  measurement says GO", the overnight stock-binary branch of Q has no further shot. Lead directive 2 (item 4)
  released `pm-stock-hit` only on a GO, so it stays held.
- E6 (live) runs this rule forward with a $500 day cap. Its protocol says a GO or NO-GO changes nothing in it. Its
  result is the observer's to judge.
