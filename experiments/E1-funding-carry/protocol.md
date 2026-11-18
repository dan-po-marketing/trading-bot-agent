# E1: funding carry on OKX (family H)

Written 2026-11-18, before any data of this experiment was looked at. Every number is in `params.json`, and the coin list is in `universe.json`; both are frozen with this file.

## Hypothesis
Leveraged crypto longs pay perpetual-swap funding to shorts most of the time. A book that is long spot and short the same coin's perpetual has almost no price exposure, so it collects that funding.

**Who pays and why they keep paying:** traders who want leveraged long exposure and pay for it instead of borrowing.

**The selection bet:** coins whose funding was high over the last 72 hours keep paying more than the average coin over the next days, enough to cover the cost of switching.

## Data
OKX public REST API, keyless, reachable from GitHub's US runners (probe 2026-11-18).
- **Funding:** `/api/v5/public/funding-rate-history`, settled events (`realizedRate`). Each event is known at its `fundingTime`.
- **Prices:** `/api/v5/market/history-candles`, `bar=1Dutc`, confirmed candles only (`confirm=1`). They are known after the day closes.
- **Universe:** the 25 coins in `universe.json`, frozen. This is today's most traded set, so the development replay has survivorship and attention bias, direction unknown. The forward stage has none: the list is fixed before its first day.

## Rules
- **Decision time:** every UTC midnight D, from the first midnight after registration.
- **Score:** a coin's score at D is the sum of its settled funding rates with fundingTime in [D − 72 h, D). It needs spot and swap candles for D and a swap candle for D − 1, otherwise it is not tradable at D.
- **Target set:**
  - Keep a held coin while its rank is within the top `keep_rank` (10) and its score is above 0.
  - Fill the free places up to `k` (5), from the highest score down, with coins scoring at least `min_score` (0.03% over 72 h).
  - Places with no qualifying coin stay in cash, which earns 0.
- **Trades:** exits and entries happen at D's daily open on both legs.
  - Each new pair gets notional N = equity ÷ (k × 1.5): 1 × N in spot and 0.5 × N of margin for the short.
  - Pairs are never resized while held.
- **Holding:**
  - Price P&L = q × Δspot − q × Δswap, from the reference price to the day's close.
  - Funding = the sum of settled rates in (D, D + 1 day] × q × the swap close.
  - Positive rates pay the short.
- **Liquidation:** if the swap's daily high reaches entry × (1 + 45%), the pair is closed at that high, with a 1% penalty on its notional. The book may re-enter the coin on a later day.
- **Bank:** $1,000. Equity is marked at each day's close.
- **Development replay:** the same rules over the 75 days before the forward start. It is stored in `state/dev.json` and never counts toward the bar.
  - **Disclosure:** while the code was being tested before registration, the replay ran over 2026-09-01 to 11-14 with these exact parameters. The carry book made −3.3% (funding $9.86, fees $43.93), and the control made −0.3%. One liquidation-pricing bug was fixed to match these rules: the spot leg had been closed at the day's close instead of its high. No parameter changed after the replay.

## Costs
OKX regular-tier taker fees: 0.10% on spot, 0.05% on the perpetual, per side.

Slippage per leg and side: 0.05% at the primary level, 0.15% at the stress level. Both are charged on every entry and exit.

## Control
The **all-coins book:** the same accounting, holding every tradable universe coin delta-neutral from the first forward day, with no selection and no switching.

The selection must beat it. The t-statistic is computed on the daily return differences, carry minus control.

## Bar
Over the 21-day forward stage, every condition must hold:
1. **Money:** net return ≥ +3.5% at primary costs, which is +5% per month pro-rated.
2. **Not luck:** t of daily (carry − control) returns ≥ max(2.0, √(2 ln N)), with N as the charter defines it.
3. **Not one coin:** net without the best coin's contribution ≥ +1.75%, which is +2.5% per month.
4. **Exposure:** the book is delta-neutral by construction, and its price P&L is reported separately (`price_pnl_usd`).

**"Real, too small":** net > 0 at stress costs and t of daily carry returns against zero ≥ 2.0, with condition 1 failing.

## Falsifier
From forward day 7: net return below 0 **and** funding collected below fees paid. That means the carry does not even pay for its own trading.

## Power
- Units are trading days (21).
- **Sizes:** a +5%-a-month book earns about 0.16% a day. Basis noise on 5 delta-neutral pairs is about 0.2-0.4% a day.
- **t at the bar:** at 0.16% a day, 21 days give t ≈ 0.16 ÷ (0.3 ÷ √21) ≈ 2.4, so the stage can detect the money bar.
- **What it cannot detect:** an edge of 0.03% a day over the control. That shows as "real, too small" at best.

## Stop
- The forward stage ends after 21 forward days, with checkpoints on days 7 and 14.
- The observer judges at the checkpoints and at the end. A pass starts a 21-day confirming stage with the same files.
