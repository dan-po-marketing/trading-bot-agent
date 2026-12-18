# Result: measurement, strategy 41 at the recorded ask (family Q)

**Verdict (`VERDICT.json`, 2026-12-18 13:31:55 UTC): NO-GO: capacity fills_per_day 0.70 < 2.80.** No void line
fired (units 70, qualifying days 10). Frozen 2026-12-02 00:21:32 UTC, no `--fix`; kind `measurement`, outside S.
Strategy row #66.

**Class: `no_answer`.** The measurement's only gate is capacity, which is the power side: at 0.7 fills a day a
180-day stage holds about 85 positions against the 300 that screen 25's spread needs. No profit was read, so
this is neither "no signal" nor "costs". It is a proof that a stage cannot reach a verdict at this rate.

## Numbers (`results.json`, run 2026-12-18 13:29 UTC; record through 13:25 UTC; no Binance day file missing)
- Window: target days 12-03, 12-04, 12-07, 12-09, 12-10, 12-11, 12-14, 12-15, 12-16, 12-17 (12-08 had 4 of 5
  decision times and did not qualify). 70 decision times with a snapshot, 145 markets in the universe.
- **12 signals (1.2 a day), 7 fills (0.7 a day), fill share 58%.** All 5 misses were "moved": the walked ask at the
  next snapshot was more than 1¢ above the decision ask. Four of those five were on 12-04 at 01:00 ET (TSLA, NVDA,
  MU, SPY, all Up), when one perp move repriced every book within 5 minutes.
- Edge at signal: median 9.4¢ (p25 8.8¢, p75 10.2¢). Signals by hour (ET): 01:00 6 (2 fills), 05:00 1 (1), 09:00
  5 (4), 17:00 and 21:00 none.
- Signals came from 6 of 17 tickers (TSLA 3, NVDA 3, SPY 3, MU 2, EWY 1). AAPL, AMZN, COIN, GOOGL, HOOD, META,
  MSFT, NFLX, PLTR and RKLB never signalled in 70 decisions each.
- Books (information): the Up book's spread had a median of 6¢ (p25 4¢, p75 12¢) at every decision hour. The
  median dollars at the best ask were $19 (Up) and $21 (Down). $25 could be bought on 99% of side-decisions.
  Filled signals held their price for a median of 1 later snapshot (p75 6) within the hour.

## What it means (information; the protocol fixed the consequence before the data)
- The quotes no longer lag the perp often enough at an 8¢ edge. Screen 25 found about 1.1 positions a day at the
  evidenced ask in April-November. The real books gave 1.2 signals and 0.7 fills a day, against the 2.80 that a
  180-day stage needs.
- Per the protocol's Bar: **strategy 41's branch is closed with these numbers, and no other variant of it is
  designed.**
- `2026-12-03-stock-binaries-wide` (a 30-minute grid, 20 tickers, stakes sized by the book) is a separate frozen
  shot and keeps its own verdict. Its window waits for target day 12-18 (9 of 10 qualifying days judged), due
  about 12-19. Per its protocol, family Q stays open only if that one says GO.
- E6 (live) runs a related rule and is untouched. Its result is the observer's to judge.
