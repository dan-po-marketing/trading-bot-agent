# Result: screen S = 46, Kalshi's 15-minute coin race against a five-coin model (2026-12-09)

**Verdict (`VERDICT.json`, 2026-12-09 10:39:23 UTC): FAIL: luck t -2.97 < 2.77; stress stress_pct_month -1032.78 <= 0;
money pct_month -754.99 < 20; one_bet pct_month_without_best -824.35 < 10.** Failed gates: luck, stress, money,
one_bet. Not void (units 57; 0 failed listing slices; 0 of 493 candle requests failed; 0 decision minutes without the
perps). Frozen 10:34:36 UTC (S = 46, bar t 2.7672), no `--fix`; each `runs` line ran once, in order.

**Class: `costs`** (the role's rules, first that fits: not void; luck failed but stress failed too; luck did not pass;
the positions made +$896.40 before costs, at the fill minute's midpoint with no fee, and −$1,413.87 after the primary
costs). Strategy row #63, dev-dead.

## What the rule did (all numbers from `results.json`)

- 5,392 events closing 2026-10-12..12-07 (16 listed events dropped without a yes or no result; no ties), 26,960
  decision minutes, all with the five perps and a covariance.
- 4,774 signals, 2,223 missed (the quote a minute later was gone or more than 1¢ worse): 2,551 positions (1,161 YES,
  1,390 NO) on 57 dates.
- They won 33.63% at a 35.14¢ mean fill, where the model said 49.58%: −2.77¢ a contract after costs (t −3.32 by
  position), −$1,413.87 in 57 days, **−754.99% a month on the $100 bank (−$754.99 a month)**; stress (fill 1¢ worse)
  −1,032.78% (−$1,032.78 a month). Per date: mean −$24.80, sd $63.15, t −2.97.
- Without the best date (2026-11-22, +$129.88): −824.35% a month (−$824.35 a month). The best coin (BTC) lost
  $128.47; without it −686.39% a month.

## Where the money went

- Before costs (each position at the side's midpoint standing at the fill minute, no fee): +$896.40 (t 1.92 by date).
- The half quote took $1,623.40 and fees $647.67.
- At the first decision minute, the five yes asks summed to a mean $1.21 (+20.55¢ over $1); the five midpoints to
  $1.00 (−0.29¢): about 21¢ of half quotes over five coins, about 4¢ a coin, before a fee of about 1.15-1.75¢ a
  contract at 20-50¢. The positions paid $1,623.40 of half quote on 2,551 positions of 20 contracts, at least 3.2¢ a
  contract.

## The mechanism's own numbers

- **No variance neglect.** At the first decision minute, by coin (5,185-5,378 market-minutes each): midpoint against
  share won (model in brackets): HYPE 30.83¢ against 31.48% (32.76%), XRP 19.67¢ against 19.51% (19.66%), BTC 18.17¢
  against 18.68% (17.85%), SOL 17.84¢ against 17.54% (16.63%), ETH 14.20¢ against 13.89% (14.05%). The market priced the
  most volatile coin (HYPE) at about 31¢ and BTC above ETH, as the results did; on HYPE, BTC and SOL the model was
  further from the result than the midpoint.
- **The market forecast better than the model:** Brier of the model minus the midpoint's +0.0010 over all coins and
  decision minutes with a two-sided quote (t 3.88 by date).
- **A lag, as in #58:** the side's midpoint moved +1.43¢ toward the position in the 3 minutes after the fill minute
  (t 3.88). The race's midpoints follow the perps a little late; its asks do not leave a taker that much.

## Slices (information, after costs)

- By coin: HYPE −$305.79 (1,023 positions), XRP −$316.36 (517), SOL −$362.85 (422), ETH −$300.40 (274), BTC −$128.47
  (315). By side: NO −$884.07 (1,390), YES −$529.80 (1,161).
- By decision minute (1-5 after the start): −$289.86, −$113.42, −$176.81, −$302.77, −$531.01.
- By month: October −$418.96 (833), November −$974.64 (1,449), December 1-7 −$20.27 (269).
- By edge at the decision: 5-8¢ −$1,080.57 (1,875), 8-15¢ −$269.74 (635), 15¢ or more −$63.56 (41).
- Trade tape (300 fills sampled): 15.7% had ≥ 20 same-side taker contracts at or under the fill price within 60 s,
  36% had any (median 0).

## Reading

Kalshi's coin race is priced by someone who knows the five coins' joint law: the first-minute midpoints match the share
won by coin within 0.65¢, closer than this screen's model on three coins of five. The only gap left is a small lag of the midpoint behind
the perps (+1.43¢ in 3 minutes), the same shape as #58 on the hourly ladders, and a taker a minute behind pays more
than 3¢ of half quote plus the fee to reach it. Variance neglect is not there to sell.

Ops (`lab/state/screens.jsonl`): `klines` 28.1 s, `list` 14.4 s, `candles` 123.3 s (493 requests at 4 a second),
`sim` 106.1 s (26,960 Monte Carlo decisions of 4,000 draws in pure Python, numpy absent, and 300 trade-tape reads).
