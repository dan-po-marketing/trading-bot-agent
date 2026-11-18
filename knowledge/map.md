# Research map: where money might be, and how likely

The director keeps this file current. Every change to a probability gets one dated line in the log at the bottom, with the evidence that moved it.

**P** is the director's probability that a clean forward test in this family finds a strategy that passes the lab bar (`lab/CHARTER.md`, "Pass") within about 6 weeks. It is a judgment, not a measurement. Its job is to make the choice of the next experiment explicit and comparable.

**Weeks** is the time to a first verdict. **Tokens** is the expected share of the weekly limit while it runs. Its values are:
- **0:** compute-only.
- **low:** under 2%.
- **mid:** 2-8%.
- **high:** over 8%.

**Rank** = P ÷ weeks. Tokens lower the rank only when the lab's 7-day spend is above 35% of the weekly limit, because forward slot-time, not tokens, is the scarce resource (charter, "Budget"). The rules for choosing the next experiment are in `lab/director.md`.

## Families

| Family | What it bets on | Evidence so far | P | Weeks | Tokens | Status |
|---|---|---|---|---|---|---|
| A. Price patterns on liquid crypto | Momentum, reversal, trend, ensembles | 5 clean tests, all below costs (strategies 3-7) | 1% | 1 | 0 | exhausted |
| B. Exchange-event trades | Listings, delistings | Underpowered or flipped (8-9) | 2% | 8+ | 0 | parked |
| C. LLM judgment late in a market's life | Claude reads news better than the price | Market better (11-13) | 2% | 3 | mid | exhausted |
| D. LLM judgment early in a market's life | TimeSeek: LLMs beat prices early, lose near the close | Untested | 7% | 4-6 | mid | candidate |
| E. Mechanical prediction-market biases | Favourite/longshot, "nothing happens", YES premium | Check A soft no (14), but its volume filter looked ahead against favourites. Kalshi, 300k+ contracts: 95¢ wins ~98%. End-game supply ~70 eligible Polymarket markets a day | 6% | 4 | 0 | E2 built, registers ≥ 11-20 |
| F. Locked arbitrage inside one venue | Mispriced baskets and ladders | Check B: none capturable so far (15). The lab's 2-10 h ticks cannot match Check B's 10-minute scan | 2% | 1 | 0 | open; wait for Check B (~11-25) |
| G. Cross-venue prediction markets | Polymarket vs Kalshi gaps on one event | Untested. Kalshi is US-only, so a pass may not be deployable for Daniel. Since 2026-03-30 both venues charge takers about rate × p(1 − p), so a locked pair at mid prices must clear about 3¢ of fees | 2% | 2 | low | candidate |
| H. Crypto carry (funding premium) | Leveraged longs pay shorts; collect it delta-neutral | E1's 75-day replay: funding $9.86 against fees $43.93, −3.25%. OKX top-30 funding averaged 0-15% APR in Oct-Nov 2026; the bar needs about 90% APR on notional | 3% | 3 | 0 | E1 |
| I. Cross-exchange funding spreads | The same coin pays different funding on OKX, Gate, Hyperliquid | Dev checks 2026-11-18 (`E2-endgame-favourites/dev/`), below | 1% | 3 | 0 | parked |
| J. Volatility risk premium | Implied volatility above realized; sell delta-hedged crypto options | Untested; tail risk | 5% | 4 | 0 | candidate |
| K. Liquidity provision and rewards | Polymarket maker rewards and spread | Untested; paper fills are hard to simulate honestly | 4% | 4 | 0 | candidate |
| L. Following skilled wallets | Polymarket wallets with persistent profit; follow their new positions after a delay | Untested. From GitHub runners, Polymarket `data-api` and `lb-api` answer 410 and Goldsky's public subgraphs 429 (2026-11-18) | 5% | 3 | 0 | blocked: no wallet data |
| M. LLM reading of company news | Headline or filing tone predicts the next day's stock move | Untested forward; literature effect decayed | 3% | 4 | mid | candidate |
| N. Equity calendar and structural anomalies | Turn of month, overnight drift, index rebalancing | Known, small, mostly arbitraged | 2% | 8+ | 0 | parked |

## Log
- 2026-11-18: map created from strategies 1-15. H chosen for E1: the highest P among compute-only families, a first verdict within 3 weeks, and a family the lab has never tested. Of the families above, D is the only one that tests Claude's own judgment where the literature says it can win.
- 2026-11-18 (director): **H 10% → 3%.**
  - E1's development replay (09-01..11-14): funding $9.86 against fees $43.93, net −3.25%. The all-coins book collected about 1.5-3% APR, depending on the 75-day window.
  - Per-coin OKX funding on the 30 most liquid shared coins averaged 0-15% APR from 10-02 to 11-17 (`E2-endgame-favourites/dev/feasibility.py`). A vendor report puts the venue-average at about 2.8% APR in Jun-Jul 2026.
  - At 1.5 capital per notional, +5% a month needs about 90% APR on notional before fees, so H passes only if funding regimes turn sharply within weeks.
- 2026-11-18 (director): **I 6% → 1%, parked.**
  - Top-30 coins on OKX, Gate and Hyperliquid, 47 days: Hyperliquid paid +2.3% APR more than OKX on average, with a mean absolute gap of about 6% APR. A top-5 pair book netted −2.3% a month. Even perfect next-day foresight grossed only about 1.5% a month on notional, before costs.
  - 57 coins, 30 days (`feasibility_wide.py`): gaps ≥ 0.3%/day occurred 0.5 coin-days a day and halved the next day. The best threshold book made +1.2% a month (t 1.42), all from one coin (INIT); without it, −0.1%.
  - Basis risk and liquidations, ignored there, would only lower these.
- 2026-11-18 (director): **E 5% → 6%, weeks 2-3 → 4.**
  - New research: Kalshi's 300k+ contracts show expensive contracts winning slightly more than priced, with 95¢ at about 98% (Bürgi, Deng & Whelan, CEPR/VoxEU).
  - Polymarket publishes each market's taker fee (`feeSchedule`). Under the 2026-11-20 schedule it is at most about 0.25% a dollar at 95¢.
  - Supply measured with E2's code: 109 markets in the end-game band, 72 bought at the first tick.
  - Weeks is 4 because E2's power calculation needs a 28-day stage.
- 2026-11-18 (director): **G 3% → 2%.** Polymarket's taker fees (since 2026-03-30; sports and elections 0.05 × p(1 − p)) plus Kalshi's (0.07 × p(1 − p)) mean a locked cross-venue pair at mid prices must clear about 3¢ before any profit, roughly double the threshold when Polymarket had no fees. A pass may still not be deployable for Daniel (Kalshi is US-only).
- 2026-11-18 (director): **L stays 5% but is blocked.** No keyless source of wallet-level trades answered from a GitHub runner (`E2-endgame-favourites/dev/wallet_data_probe.py`).
- 2026-11-18 (director), ranking for E2:
  - F 2.0 fails the units check: Check B found nothing capturable at 10-minute scans, and the lab sees 3-5 snapshots a day. L 1.67 fails the data rule.
  - E was ranked at the map's 2-3 weeks (6% ÷ 2.5 = 2.4), clear of G (1.5) and D (1.4), and chosen.
  - After E2's design, E's weeks are 4 (rank 1.5): a near-tie with D (1.4) and J (1.25), both untested. Their power arithmetic for a ≤ 42-day stage, for whoever re-ranks:
    - J needs a daily Sharpe ≥ 0.31 (annualized about 6), which delta-hedged short-vol books do not show.
    - D needs about 100+ independent blind forecasts to see a 5%/$ edge (per-position sd about 0.2). At its "mid" token level (2-8% of the week, about $9-36) the lab affords about 3-10 Opus forecasts a week, so about 20-60 in 6 weeks.
