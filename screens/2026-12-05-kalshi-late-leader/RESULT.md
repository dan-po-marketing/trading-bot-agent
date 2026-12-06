# Screen 32 result: FAIL (dev-dead)

**Verdict** (`VERDICT.json`, 2026-12-06 00:40:59 UTC): **FAIL: luck t -1.66 < 2.64; stress stress_pct_month -78.73
<= 0; money pct_month -39.06 < 20; one_bet pct_month_without_best -45.56 < 10.** Failed gates: luck, stress, money,
one_bet. Not void: 837 units (≥ 100), mismatch_share 0.0016 (≤ 0.03), align_bad 0, espn_failed_share 0.0,
candles_failed_share 0.0.

- **Class:** `costs`, by the director's rule 4, taken mechanically: the result is above zero before costs (the same
  positions at the fill minute's midpoint with no fee, which the protocol's Control names "the gain before costs":
  +$82.53, +0.10% a dollar, t 0.13) and below zero after the primary costs (−$769.92). The gain before costs cannot be
  told from zero, so in plain words the late leaders won about what their price said.
- **Frozen** 2026-12-05 17:57:10 UTC (`screen freeze: 2026-12-05-kalshi-late-leader ade685bbe036`), before any price,
  quote, score or result was read. S = 32, bar t 2.6328 (gate 2.64). One `--fix` (commit ddc3490, 18:11 UTC: markets
  that closed before their game recorded with no quotes instead of as failed downloads). Runs: `list` 1, `espn` 8
  (four in the 17:31 UTC director run, four in the 23:29 UTC run), `candles` 2, `sim` 1 (00:37 UTC).

## Data
- 3,359 Kalshi games of five series closing 10-06..12-04; 3,208 matched to ESPN (146 no name match, 5 not completed).
- 3,201 with wall-clocked plays (7 without); every ESPN summary and every candle set downloaded (0 failed).
- **Checks:** ESPN's final leader differed from Kalshi's winner in 5 of 3,175 games (0.16%). Over 345 lead changes in
  a final period, the old leader's midpoint fell to 50¢ or below a median 34 s after ESPN's wall clock (quartiles
  6-70 s), so the 120 s lag kept the state behind what the market knew.

## Numbers (from `results.json`)
- **Funnel:** 42,582 eligible game-minutes; 3,921 signal minutes in 1,163 games; 837 filled, 153 above the 98.5¢ limit
  a minute later, 167 with no quote at the fill minute, 6 closed. The bank never ran out of slots.
- **Primary:** 837 positions on 59 dates (13.95 fills a day over 60 days). The leaders won 94.86% at a 95.49¢ mean fill:
  **−0.63¢** (the protocol's "who pays" number). 43 lost (5.14%) against a break-even rate of 4.04% (q\*).
  −$769.92, **−0.96% a dollar**; t −1.24, binomial z −1.66, so t = −1.66; by date −1.21. **−39.06% a month on the
  $1,000 bank, −$390.57 a month** over 1.97 months.
- **Stress** (fills 1¢ worse): −$1,552.05, −1.92% a dollar, **−78.73% a month**.
- **Without the best:** −45.56% a month (best date 2026-11-07 +$128.11; best week 2026-W49 +$72.51; best game +$54.27).
- **Capacity** (Kalshi's tape, information): YES takers bought a median 3,660 contracts at or under the fill price
  within a minute of the fill; 779 of 837 positions (93%) had at least the 100 contracts taken.

## Information only (not gates; splits are exploratory)
- **By league** (a dollar): NBA +3.2% (129 games, 1 lost), NFL +0.4% (32, 1 lost), men's college basketball −0.1%
  (389, 16 lost), college football −4.2% (188, 16 lost), NHL −4.1% (99, 9 lost). One league of five positive at about
  z 1.8 is about what chance gives across five splits.
- **By fill price:** 95¢ −0.2% (124), 96¢ +0.4% (148), 97¢ −2.2% (184), 98¢ −1.9% (217); 164 fills rounded below 95¢
  (88 of them at 93-94¢), where the ask fell between the signal and the fill.
- **By time left:** 0-60 s −1.4% (101), 61-180 s −1.4% (285), 181-300 s −0.6% (451). Overtime +0.2% (24).
- **By half of the window:** before 11-05 −2.3% (219), after −0.5% (618).

## What it means
On Kalshi, a buyer two minutes behind the score who took the late leader at 95-98.5¢ paid about a fair price: the
leaders won 0.6¢ less than the ask, and the half-spread plus the fee (about 1¢ a contract) made it a loss. The market
reacted to lead changes about half a minute after ESPN stamped them, so the gain the wallets showed (lead directive 5)
belongs, if anywhere, to traders acting within seconds. E7 tests the same rule on Polymarket's recorded books a
minute behind; this result lowers its chance but does not decide it (another venue, a fresher state, other traders).
