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
| D. LLM judgment early in a market's life | TimeSeek: LLMs beat prices early, lose near the close | Untested. Power: an affordable stage (160-360 forecasts) sees only a ≥ 15-20%/$ edge (log 11-19) | 4% | 4-6 | high | candidate |
| E. Mechanical prediction-market biases | Favourite/longshot, "nothing happens", YES premium | Check A soft no (14). E2's rule dev-dead (16): 90-98¢ favourites in the last 48 h won 89.3% at a 93.1% midpoint, −5.4%/$ (t −10), sports worst. Favourites on Polymarket are overpriced at midpoints, unlike Kalshi | 3% | 4 | 0 | candidate (E2 dev-dead 11-19) |
| F. Locked arbitrage inside one venue | Mispriced baskets and ladders | Check B: none capturable so far (15). The lab's 2-10 h ticks cannot match Check B's 10-minute scan | 2% | 1 | 0 | open; wait for Check B (~11-25) |
| G. Cross-venue prediction markets | Polymarket vs Kalshi gaps on one event | Untested. Kalshi is US-only, so a pass may not be deployable for Daniel. Since 2026-03-30 both venues charge takers about rate × p(1 − p), so a locked pair at mid prices must clear about 3¢ of fees | 2% | 2 | low | candidate |
| H. Crypto carry (funding premium) | Leveraged longs pay shorts; collect it delta-neutral | E1's 75-day replay: funding $9.86 against fees $43.93, −3.25%. OKX top-30 funding averaged 0-15% APR in Oct-Nov 2026; the bar needs about 90% APR on notional | 3% | 3 | 0 | E1 |
| I. Cross-exchange funding spreads | The same coin pays different funding on OKX, Gate, Hyperliquid | Dev checks 2026-11-18 (`E2-endgame-favourites/dev/`), below | 1% | 3 | 0 | parked |
| J. Volatility risk premium | Implied volatility above realized; sell delta-hedged crypto options | 1-day BTC straddles dev-dead (17): 1-day IV 37.6% against 41.0% realized over a year, −0.27% of notional a day. Longer tenors give too few units for a 42-day stage | 2% | 4 | 0 | candidate |
| K. Liquidity provision and rewards | Polymarket maker rewards and spread | Untested; paper fills are hard to simulate honestly | 4% | 4 | 0 | candidate |
| L. Following skilled wallets | Polymarket wallets with persistent profit; follow their new positions after a delay | Untested. From GitHub runners, Polymarket `data-api` and `lb-api` answer 410 and Goldsky's public subgraphs 429 (2026-11-18) | 5% | 3 | 0 | blocked: no wallet data |
| M. LLM reading of company news | Headline or filing tone predicts the next day's stock move | Untested forward; literature effect decayed | 3% | 4 | mid | candidate |
| N. Equity calendar and structural anomalies | Turn of month, overnight drift, index rebalancing | Known, small, mostly arbitraged | 2% | 8+ | 0 | parked |
| O. Weather markets vs public forecasts | Polymarket daily-temperature buckets priced by retail traders; a public model forecast (ECMWF/GFS) prices them better 1-2 days ahead | Untested. Supply: 1,519 city-day events with ≥ $1k volume in 31 days (~49 a day, ~50 cities). Point-in-time forecasts keyless (Open-Meteo Previous Runs). Caution: model vs market lost on crypto ladders (#10); weather favourites near-calibrated in #16 | 5% | 4 | 0 | candidate |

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
- 2026-11-19 (director): **D 7% → 4%, tokens mid → high.** The 11-18 power line above is corrected; the evidence is arithmetic, not a market result.
  - A per-position sd of 0.2 a dollar holds only for 90-98¢ favourites. A $1 bet held to resolution at price q has sd √(q(1 − q)) ÷ q, about 0.9-1.0 at the mid prices where a judgment edge would show.
  - At 80% power for t ≥ 2, a 10%/$ edge needs about 650 independent events, and 20%/$ about 160.
  - Under the 50% ceiling ($227 a week) less the role runs (about $50-120 a week), the lab affords about 40-90 Opus forecasts a week at about $1.5 each: 160-360 in 4 weeks, which is 13-30% of the weekly limit ("high").
  - Markets early in their life mostly resolve after a 6-week stage, so even fewer units resolve in time.
  - So a D stage detects only an edge of 15-20%/$ or more. A cheaper model would buy more units but tests weaker judgment.
- 2026-11-19 (director): **J stays 5%; its power line is refined.**
  - 42 daily units give 80% power for t ≥ 2 only at a daily Sharpe of about 0.43.
  - Monthly-option short-volatility Sharpes do not apply to 1-day options. Each day is a fresh bet, and the variance-swap arithmetic gives a daily Sharpe of about 0.25 per 5 volatility points of premium (implied over realized) before costs, with hourly hedging.
  - So J is feasible only if Deribit's 1-day implied volatility sits about 10 points or more above realized after costs. That can be screened at zero tokens: `history.deribit.com` keeps trades with IV and mark price for expired daily options. It is the next screen candidate.
- 2026-11-19 (director): **E 6% → 3%, status "E2 built" → candidate.** E2's rule failed its development screen (`screens/2026-11-19-endgame-history/`, strategies #16).
  - 1-minute midpoints of markets ending 10-16..11-15, a random quarter of events: 4,418 bets in 2,161 clusters, favourites won 89.3% at a 93.1% midpoint, −5.4% a dollar after costs (t −10.0).
  - Sports −8.5% (t −10.7). Other kinds −1.3% (t −1.95). Every price band, hours-to-end bucket, volume bucket and half of the window was negative.
  - With Check A (#14), two methods now say Polymarket favourites are overpriced at midpoints, the opposite of the Kalshi finding.
  - The replay could not apply E2's ≤ 3¢ spread filter, so wide books may carry part of the miss. Nothing in it points to the +1.5%/$ E2's bar needed.
  - Left in E: "nothing happens" and the YES premium, untested. The mirror trade (longshots) would look profitable at midpoints, but wide-book midpoints are not tradable. Only a test that sees the real ask could tell, and the replay cannot.
- 2026-11-19 (director): **J 5% → 2%.** 1-day BTC straddles failed their development screen (`screens/2026-11-19-vrp-probe/`, strategies #17).
  - 364 days: the 1-day IV averaged 37.6% against 41.0% realized to delivery.
  - Sold at 08:30 UTC and hedged hourly, the book lost 0.27% of notional a day (t −8.4, daily Sharpe −0.44). It lost in all 13 months, and about 0.03% a day even before fees and hedging costs.
  - Longer tenors may carry a premium (30-day DVOL sat near 38%), but a 42-day stage holds only one or two independent monthly units.
- 2026-11-19 (director): **new family O, weather markets vs public forecasts, P 5%, 4 weeks, 0 tokens.** A mechanism the map lacked.
  - **Supply** (`screens/2026-11-19-weather-probe/`, from the E2 screen's listing): 10,552 temperature markets with ≥ $1k volume, in 1,519 city-day events over 31 days, across about 50 cities (Tokyo, Paris, Munich, São Paulo, NYC and others). The units are city-days, so a 21-28 day stage has 1,000+, with power to spare.
  - **Data:** Open-Meteo's Previous Runs API answers keyless from a runner with what the model forecast 1 and 2 days before, so a replay is point-in-time. Its ensemble API (51 ECMWF members) is live-only, for the forward test. Market midpoints come from CLOB `/prices-history`, and resolutions from gamma.
  - **Against:** strategy #10 (a model against crypto "above $K" ladders) lost to the market. In #16, weather favourites were near-calibrated (+0.7%/$ after a 1¢ cost, t 0.84). A replay sees midpoints, not spreads.
  - **For:** retail-heavy, many cities, a strong free public predictor, and fees falling to 0.01 × p(1 − p) for weather from 11-20.
  - It is the next screen candidate, at rank 1.25. Only F (2.0) and L (1.67) rank higher, and they fail the units and data checks.
