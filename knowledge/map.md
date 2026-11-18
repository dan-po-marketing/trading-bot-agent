# Research map: where money might be, and how likely

The director keeps this file current. Every change to a probability gets one dated line in the log at the bottom, with the evidence that moved it.

**P** is the director's probability that a clean forward test in this family finds a strategy that passes the lab bar (`lab/CHARTER.md`, "Pass") within about 6 weeks. It is a judgment, not a measurement. Its job is to make the choice of the next experiment explicit and comparable.

**Weeks** is the time to a first verdict. **Tokens** is the expected share of the weekly limit while it runs. Its values are:
- **0:** compute-only.
- **low:** under 2%.
- **mid:** 2-8%.
- **high:** over 8%.

**Rank** = P ÷ weeks, adjusted for tokens. The rules for choosing the next experiment are in `lab/director.md`.

## Families

| Family | What it bets on | Evidence so far | P | Weeks | Tokens | Status |
|---|---|---|---|---|---|---|
| A. Price patterns on liquid crypto | Momentum, reversal, trend, ensembles | 5 clean tests, all below costs (strategies 3-7) | 1% | 1 | 0 | exhausted |
| B. Exchange-event trades | Listings, delistings | Underpowered or flipped (8-9) | 2% | 8+ | 0 | parked |
| C. LLM judgment late in a market's life | Claude reads news better than the price | Market better (11-13) | 2% | 3 | mid | exhausted |
| D. LLM judgment early in a market's life | TimeSeek: LLMs beat prices early, lose near the close | Untested | 7% | 4-6 | mid | candidate |
| E. Mechanical prediction-market biases | Favourite/longshot, "nothing happens", YES premium | Check A soft no (14) | 5% | 2-3 | 0 | candidate |
| F. Locked arbitrage inside one venue | Mispriced baskets and ladders | Check B: none capturable so far (15) | 2% | 1 | 0 | open |
| G. Cross-venue prediction markets | Polymarket vs Kalshi gaps on one event | Untested; Kalshi is US-only, so a pass may not be deployable for Daniel | 3% | 2 | low | candidate |
| H. Crypto carry (funding premium) | Leveraged longs pay shorts; collect it delta-neutral | Untested; positive on average in the literature, but rates and levels vary | 10% | 3 | 0 | E1 |
| I. Cross-exchange funding spreads | The same coin pays different funding on OKX, Gate, Hyperliquid | Untested | 6% | 3 | 0 | candidate |
| J. Volatility risk premium | Implied volatility above realized; sell delta-hedged crypto options | Untested; tail risk | 5% | 4 | 0 | candidate |
| K. Liquidity provision and rewards | Polymarket maker rewards and spread | Untested; paper fills are hard to simulate honestly | 4% | 4 | 0 | candidate |
| L. Following skilled wallets | Polymarket wallets with persistent profit; follow their new positions after a delay | Untested; Polymarket `data-api` is blocked from GitHub runners | 5% | 3 | 0 | candidate |
| M. LLM reading of company news | Headline or filing tone predicts the next day's stock move | Untested forward; literature effect decayed | 3% | 4 | mid | candidate |
| N. Equity calendar and structural anomalies | Turn of month, overnight drift, index rebalancing | Known, small, mostly arbitraged | 2% | 8+ | 0 | parked |

## Log
- 2026-11-18: map created from strategies 1-15. H chosen for E1: the highest P among compute-only families, a first verdict within 3 weeks, and a family the lab has never tested. Of the families above, D is the only one that tests Claude's own judgment where the literature says it can win.
