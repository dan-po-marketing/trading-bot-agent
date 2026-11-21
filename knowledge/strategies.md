# Every strategy tried (Aug 2026 onward)

One row per strategy. Details and numbers are in `LEARNINGS.md` (item number in the first column). The lab's own experiments get a row here when the observer closes them.

**Verdicts:**
- **dead:** the test was clean and the answer was no.
- **soft no:** the answer was no, but the method leaned against the idea.
- **untested:** never reached a clean test.
- **open:** still running.
- **dev-dead:** failed the director's development screen on point-in-time history (charter, "Funnel"), so it never got a forward slot.

| # | Strategy | Family | Venue | How it was tested | Result | Verdict | Revive only if |
|---|---|---|---|---|---|---|---|
| 1 | LLM picks a discretionary daily portfolio (GPT-5.6 Pro vs Sol max) | LLM judgment, assets | Binance spot | Live paper, 5 paired days | Exposure, not skill, drove returns; transport failures killed it | untested | A stable model transport and a beta-adjusted benchmark |
| 2 | 20 hand-picked 10x crypto bets | discretionary leverage | Binance perps | Live paper, Oct 13 | 5 of 20 won, −$398 | dead | Never at 10x on alts: stops sit inside daily noise |
| 3 | 120 rule variants with Bayesian promotion (autopilot) | price patterns | Binance perps | Live paper, 1 week, 72 bets | +$115, noise; 7 bugs found | dead | No |
| 4 | Walk-forward learning across strategies, 49 coins, 4h | price patterns | Binance perps | 3-year walk-forward, 10 shifted rounds | −33% with learning, −50% without | dead | No |
| 5 | Weekly top-20 leaders/laggards and 3 other pre-declared ideas | price patterns | Binance perps | Backtest, 28 months, protocol 10-20 | Best +2.6% (t 0.67), 0 of 4 passed | dead | No |
| 6 | 684 price-based configurations (trend252 best) | price patterns | Binance perps | Backtest with placebo-calibrated luck bar 2.49 | Best t 2.44, 0 passed | dead | No |
| 7 | Equal-weight ensemble of all 684 | price patterns | Binance perps | Backtest, 28 months | −0.8% at taker costs | dead | Only with maker execution, and even then +1.8% |
| 8 | Short new perps after listing | exchange events | Binance perps | 408 announcements since 2023 | +1.6% to +3.2% per event, t ≤ 1.33 | untested (power) | About 1,000 events, roughly 7 years |
| 9 | Short delisted coins for 7 days | exchange events | Binance perps | Dev 48 events, hold-out 15 | +11% on dev, −8.3% on hold-out | dead | No: the pattern flipped in 2026 |
| 10 | Black-Scholes on Deribit DVOL vs BTC/ETH "above $K" ladders | model vs prediction market | Polymarket + Deribit | Retro, 179 days, 214 bets | ROI −1.9%, market's Brier beat the model's | dead | No |
| 11 | Blind LLM forecaster (haiku, then Opus) | LLM judgment, events | Polymarket | 15 forecasts, none resolved | No verdict; forecasts leaked market odds | untested | Odds domains blocked and an Opus budget |
| 12 | v1 E1: evidence vs price on near-dated events | LLM judgment, events | Polymarket | Live paper, 18 blind forecasts, 7 events | Brier 0.2325 vs market 0.2290 | dead (late life) | Early in a market's life (TimeSeek) |
| 13 | v1 E2: fixed consensus formula on macro releases | consensus vs price | Polymarket | Live paper, 29 forecasts, 10 releases | Brier 0.1715 vs market 0.1456 | dead | No |
| 14 | Buy the favourite (60-95¢) 1-7 days before the end | prediction-market bias | Polymarket | 3 years of history, dev + one-look hold-out, 15 cells | −2.9% per dollar in politics; NO in every category | soft no | Only with volume measured before entry and fresh data |
| 15 | Locked arbitrage: NO baskets and date ladders | arbitrage | Polymarket | Live 10-minute scan with book depth, 7 days | 0 capturable in the first day | open (ends ~11-25) | — |
| 16 | E2's rule: buy the favourite at 90-98¢ (ask) in the last 48 h, hold to resolution | prediction-market bias | Polymarket | Dev screen 2026-11-19 (`screens/2026-11-19-endgame-history/`): 1-minute midpoints of markets ending 10-16..11-15, a random quarter of events, buy at midpoint + 1¢ plus fees | 4,418 bets in 2,161 clusters; favourites won 89.3% at a 93.1% midpoint: −5.4% a dollar (t −10.0). Sports −8.5% (t −10.7), other kinds −1.3% (t −1.95), every band and volume bucket negative | dev-dead | Only with a replay that sees spreads (E2's ≤ 3¢ filter could not be replayed), on fresh events |
| 17 | Sell the BTC 1-day at-the-money straddle at 08:30 UTC, hedge hourly with the perpetual | volatility premium | Deribit | Dev screen 2026-11-19 (`screens/2026-11-19-vrp-probe/`): 364 days of trade IVs, delivery prices and hourly closes | 1-day IV 37.6% against 41.0% realized; −0.27% of notional a day (t −8.4, daily Sharpe −0.44), all 13 months negative, about −0.03% a day even before fees and hedging costs | dev-dead | Only if 1-day implied volatility moves clearly above realized. Longer tenors are a different test, with few independent units |
| 18 | Daily-temperature buckets: buy the side where a calibrated ECMWF forecast beats the price by ≥ 8¢ a share, at D − 1 12:00 UTC, hold to resolution | weather vs public forecast (O) | Polymarket | Dev screen 2026-11-21 (`screens/2026-11-21-weather-forecast/`): 2,115 city-days in 48 cities (10-06..11-19), point-in-time ECMWF IFS by lead day, per-city bias and spread from earlier closed days, midpoint + 2¢ (the live median half-spread) plus fees | 4,229 positions in 1,935 events: −15.9% a dollar (t −6.3); a random placebo lost only −10.5%. The market's prices scored far better than the model on the winning bucket (log score −1.24 vs −1.75, t −27.5). Every cut negative | dev-dead | Only with a forecast sharper than the market's: the exact 00 UTC run scored the same as the screen's (error sd 1.57 vs 1.58 °C) |
| 19 | NO on daily-temperature buckets priced 3-15¢ at D − 1 12:00 UTC, at most 3 an event | prediction-market bias (E) | Polymarket | Dev screen 2026-11-21, same data (`longshot.py`); written after #18's printout, disclosed in the README | 3,610 positions in 1,994 events: NO won 93.2% at a 92.4% midpoint, −1.33% a dollar after costs (t −3.1); +0.87% at the bare midpoint (t 1.97). Midpoints calibrated within about 1¢ in every band | dev-dead | Only as a maker, which paper fills cannot simulate honestly |

## Process designs tried

| Design | What worked | What failed |
|---|---|---|
| Heavy harness before a hypothesis (Trader v2) | — | The transport ate the project |
| Hourly autopilot with self-promotion of rules | ntfy phone reports | Silent bugs, learning stuck, noise taken for signal |
| Cached backtests with pre-registration, placebo and a one-look hold-out (rounds 1-3, Check A) | Fast honest answers at zero tokens | Look-ahead in a sample filter went unnoticed until after the verdict |
| v1 operator + observer in GitHub Actions (Opus max, own wake times) | Falsifiers fired on time; budget stayed under 5% a week; edge-stops and cluster caps limited losses | One paradigm (LLM reading public evidence) for the whole run; feedback took weeks per idea |
