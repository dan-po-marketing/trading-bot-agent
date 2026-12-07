# Screen 41: do Kalshi's hourly price ladders lag the Binance perp by more than a minute? Result

**`VERDICT.json`: FAIL: luck t −1.65 < 2.73; stress stress_pct_month −593.41 ≤ 0; money pct_month −310.17 < 20;
one_bet pct_month_without_best −416.05 < 10.** The extra gate `lag` passed (lag_move_c +1.81). Not void: 60 units,
0 failed listing slices, 0 failed candle requests, 0 absent perp minutes.

- **Record:** strategy #58 in `knowledge/strategies.md`, family Q, a second sub-family (Kalshi's intraday price
  ladders).
- **Class `costs`** (the director's rule 4): above zero before costs and at or below zero after the primary costs.
  - Before costs, the same positions at the fill minute's midpoint with no fee (as in #47 and #48): +2.10¢ a contract,
    t 3.08 by date (`work/diag.json`).
  - After the primary costs: −1.12¢ a contract.
  - Rules 2 and 3 do not apply: the stress gate failed and the luck gate failed.
- **Kind (b)** of lead directive 6, item 3: a liquid 24/7 market (the perp) read against a slower one (the ladder).
- **Timeline (UTC):**
  - frozen 22:36:56 (commit `1063dad`);
  - one `--fix` at 22:49:45, before any candle was read. The crypto series' 5 p.m. ET events open 25 hours ahead
    (daily) and 7 days ahead (Friday's weekly). A single ticker's window from the open then exceeded Kalshi's 10,000
    ticker-minutes a request, so long windows are now split in time;
  - verdict 23:14:14;
  - an exploration-only fix at 23:16:41 (`explore_diag.py`, information; no frozen file changed).

## What ran
- **klines:** 10 perps × 8 archive files, 87,840 minutes each, 0 absent. Minutes with no trade: CLUSDT 58, XAGUSDT 64.
- **list:** 600 series-day slices.
  - 12,555 events: 1,404-1,405 per crypto series, KXGOLDH 901, KXSILVERH 901, KXWTIH 924.
  - 1,924,223 strikes; none dropped.
- **Open windows** (list phase):
  - hourly crypto events: 60 minutes;
  - commodity events: 120 minutes (119 of them 60 minutes: KXGOLDH 50, KXSILVERH 50, KXWTIH 19);
  - the crypto 5 p.m. ET events: 25 hours (daily) or 7 days (weekly).
- **candles:** 217,305 strikes read by rule 2 (about 17 an event) in 4,076 batch requests, 0 failed. Two runs: the
  first stopped at its 17-minute deadline with 7 requests left.
- **sim:**
  - rule: 408,074 decision minutes, 9,713 signals, 4,239 missed, 5,474 positions on 60 dates;
  - placebo: 17,824 signals, 7,098 missed, 10,726 positions;
  - tape: 1,500 positions read, 0 failed.

## Results (`results.json`; the cost split from `work/diag.json`)

| Measure | Value |
|---|---|
| Positions | 5,474 on 60 dates (about 91 a day), 25 contracts each. They won 35.40% at a 35.16¢ mean fill; the model gave the side 50.43% on average |
| After the primary costs | −1.12¢ a contract (t −1.65 by date), −$1,528.57: −310.17% a month on the $250 bank (−$775.43 a month) |
| Stress (+1¢ a contract) | −593.41% a month (−$1,483.52 a month), t −3.15 |
| Without the best | best date 2026-11-25 (+$333.56): −377.86% a month; best series KXETHD (+$521.80): −416.05% |
| Before costs (the fill minute's midpoint, no fee) | +2.10¢ a contract (t 3.08 by date), +$2,864.75 on the 5,465 positions with a two-sided quote at the fill |
| At the ask paid, no fee | +0.25¢ a contract (t 0.36), +$337.25 |
| What crossing cost | the half quote 1.85¢ a contract (−$2,531.50; the quote at the fill was a mean 3.71¢ wide) and the fee 1.36¢ (−$1,865.82) |
| At the decision minute's midpoint, no fee | −2.41¢ a contract (t −3.37). Fills came a mean 4.47¢ cheaper than the decision price |
| Lag (gate `lag`) | the midpoint moved +1.81¢ toward the position in the 5 minutes after the fill (t 7.84, 5,334 positions) |
| Fill rate | 56.4% of signals filled (5,474 of 9,713); 4,239 found a quote more than 1¢ worse one minute later |
| Placebo (the perp's move set to zero) | 10,726 positions: −0.27¢ a contract before costs, −3.71¢ after (t −6.02 by date), −2,017.74% a month |
| Trade tape (information) | 31.7% of 1,500 sampled positions had at least 25 contracts of same-side taker buys at or under the fill price within 60 s of the fill minute; the median was 0 |

## Diagnosis (directive 7's addendum)
- **Where the money was lost** (5,474 positions, primary costs):
  - **The split.** The positions made +$2,864.75 at the fill minute's midpoint. Crossing half the quote cost
    $2,531.50 and fees $1,865.82, which left −$1,528.57. The 9 positions with no two-sided quote at the fill stay out
    of the first two amounts.
  - **By the fill against the decision price** (after costs):

    | Fill | Positions | ¢ a contract | Dollars |
    |---|---|---|---|
    | 3¢ or more cheaper (the quote moved away from the model within the minute) | 2,772 | −1.20 | −$834.22 |
    | 1-2¢ cheaper | 979 | −4.29 (t −3.54) | −$1,049.30 |
    | Same price | 1,241 | +0.35 | +$107.00 |
    | 1¢ dearer | 482 | +2.06 | +$247.95 |

    Separately, 4,239 signals were missed: the quote moved more than 1¢ toward the model within the minute.
  - **By minutes before the close:**
    - 10-19: 1,449 positions, −$1,039.76, −2.87¢ after costs and +0.34¢ before;
    - 40-49: 1,245 positions, +$378.03, +1.22¢ after costs (t 0.74 by date) and +4.37¢ before.
  - **By series, after costs:**
    - gains: KXETHD +$521.80 (781 positions), KXBTCD +$135.64 (777), KXWTIH +$76.34 (595), KXXRPD +$69.18 (226);
    - losses: KXGOLDH −$590.12 (668), KXHYPED −$478.83 (591), KXSOLD −$419.93 (726), KXBNBD −$417.20 (422),
      KXDOGED −$304.32 (108), KXSILVERH −$121.13 (580).
  - **Before costs by kind:** commodities +2.19¢ a contract, crypto +2.05¢.
  - **By month:**
    - October: 2,295 positions, −$1,189.28;
    - November: 2,641, +$87.12;
    - December 1-6: 538, −$426.41.
  - **The model's sizes were wrong, its direction was not.** It gave the side 50.43% on average. The side won 35.40%,
    about the 35.16¢ paid. Its edges of 20¢ or more (153 positions) won 20.9% against a model 59.8% (−$307.21).
- **Could another mechanism remove the loss?** Not one the lab may test now. The loss is the price of crossing. The
  midpoints lag the perp by about 2¢ for a few minutes, but a taker pays about 3.2¢ a contract to cross (half of a 3.7¢
  quote plus a 1.4¢ fee). Only a resting order inside the quote would keep the lag, and since 12-01 the charter counts no
  resting fills. At this lag, a taker on 1¢ quotes would keep about 0.2¢ a contract before stress. **No refinement round
  is proposed.**

## What it says
- **Kalshi's crypto and metal ladders do lag the Binance perp, at the midpoint.**
  - After the fill, the midpoint moved +1.81¢ toward the position within 5 minutes (t 7.84).
  - The same positions made +2.10¢ a contract at the fill minute's midpoint (t 3.08 by date).
  - The placebo, with the perp's move set to zero, made −0.27¢ there.
- **The asks do not lag by enough to buy.**
  - 43.6% of signals found the quote moved more than 1¢ within the minute.
  - The filled ones came 4.47¢ cheaper than the decision price on average, so a taker a minute behind gets the cases
    where the ladder disagreed with the perp.
  - At the ask they made +0.25¢ a contract before the fee.
- **Family Q** keeps its P (4%) and its live experiment E6. Its bet is Polymarket's stock binaries while the exchange
  is shut. This second sub-family, minute-scale lags on Kalshi's intraday ladders, is closed (`costs`).
- **Revive only if** a taker a minute behind the perp gains more than the half quote and the fee on Kalshi's price
  ladders, on dates no screen has read (from 2026-12-07). Here: +2.10¢ at the fill minute's midpoint against about 3.2¢.
