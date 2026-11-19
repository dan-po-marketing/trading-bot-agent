# Screen 2026-11-19: selling 1-day BTC options on Deribit (map family J)

Director, 2026-11-19, written before the replay ran (after `probe.py` checked the data). Development only; never counts toward any bar.

## Why
J (volatility premium) ranks in a near-tie with E and has never been tested. With at most 42 daily units, a forward stage reaches t ≥ 2 only if the book's daily Sharpe is large, about 0.31 for a coin-flip chance and 0.43 for 80% power. That is plausible only for 1-day options, where each day is a fresh bet and hedging removes most of the price risk.

This replay measures the daily Sharpe before the idea takes a slot.

## Design (fixed before the replay)
- **Days:** expiries 2025-11-20 to 2026-11-18. A unit is one day: the BTC daily option that expires at 08:00 UTC the next day.
- **Entry at 08:30 UTC, about 23.5 h to expiry:**
  - S is the Deribit index on the trades between 08:00 and 09:00;
  - K is the listed strike nearest S (dailies are listed every $500);
  - σ is the median `iv` of next-day-expiry trades between 08:00 and 09:00 with strikes within ±2% of S.
  - The straddle (one call and one put at K, 1 BTC notional) is priced with Black-Scholes at σ, in USD.
- **Sale price:** the model price minus a half-spread on each leg. The half-spread is the median of (mark − price) over that day's taker-sell trades in the next-day expiry within ±2% of S, floored at 0.0001 BTC (one tick).
- **Hedge:** every hour, on Deribit BTC-PERPETUAL hourly closes:
  - hold 2N(d1) − 1 BTC of the perpetual, with N(d1) from Black-Scholes at the entry σ and the time left;
  - the last rebalance is at 07:00 UTC on expiry day.
- **Settlement:** Deribit's delivery price for that day (`get_delivery_prices`). The payoff is |delivery − K|.
- **Costs, primary:**
  - option fee 0.03% of the underlying per leg, capped at 12.5% of that leg's price;
  - a 0.015% delivery fee on the leg that finishes in the money;
  - perpetual hedges pay 0.05% (taker) on traded notional.
- **Costs, stress:** twice the half-spread, option fees 0.04% per leg, and perpetual fees 0.075%.
- **Funding** on the small hedge is ignored. The hedge averages near zero delta.
- **Statistic:** daily net in USD ÷ S at entry (the return on 1 BTC of notional); mean, sd, t over days, and the daily Sharpe = mean ÷ sd.
- **Control:** cash (0). The book is delta-hedged, so it holds no market exposure by design.

## Pass rule (fixed before the replay)
J takes a slot only if both hold at primary costs:
1. The mean daily net is above 0 (break-even, and it beats cash).
2. The daily Sharpe is at least 0.31. Below that, a 42-day stage cannot reach t ≥ 2 even at its expected value (power).

The replay also reports:
- the worst day;
- the last 6 months on their own;
- the stress-cost result;
- the leverage on notional that +5% a month would need.

If J fails, it gets a dev-dead row, and no variant (other strikes, tenors or hedge rules) is chosen from this same replay.

## A bug in the first pass, fixed before reading the result
`get_delivery_prices` returns at most 100 records a call, and the pager stepped its offset by 1,000. The first pass therefore kept only 99 days (2026-08 to 11). `coverage.py` found the gap: every day's trades were cached and none were empty. The rerun pages by the records returned and uses all 364 days. Nothing else changed.

## Result (`results.json`): fails
- 364 days: mean −0.267% of notional a day (t −8.4), daily Sharpe −0.44.
- 1-day IV averaged 37.6%, against 41.0% realized from entry to delivery. Fees and hedging cost 0.24% a day, so before them the book still lost about 0.03% a day.
- All 13 months were negative. The last 6 months: −0.30% a day (t −7.4). Stress costs: −0.41% a day.
