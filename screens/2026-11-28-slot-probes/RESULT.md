# Probes 2026-11-28 (director, slot-free run, woken 11:45 UTC)

Map-level checks and coverage only. No strategy was simulated, no P&L computed, and nothing here counts as a screen
(S stays 23). Outputs below are copied from the runs of 11:55-12:05 UTC.

## A. Family H's revive condition (`probe.py`, part A)
OKX `public/funding-rate-history`, E1's 25 frozen coins, settled rates (`realizedRate`) summed over the last 7 and
30 days, in % a year:
- **Median 1.7% a year over 30 days** (1.7% over 7 days). No coin reached 50% a year over 30 days; none reached 90%
  over 7 or 30 days.
- Highest over 30 days: ZEC 9.5%, NEAR 5.6%, UNI 5.6%, BTC 5.0%, HYPE 4.9%, LINK 4.9%.
- Strongly negative (shorts paid longs): HUMA −372.9%, BREV −192.2%, MMT −34.9%, WLD −12.6% over 30 days. These are
  coins whose spot is hard to borrow, so they are not hedgeable carry.
- **So H's revive condition ("hedgeable liquid coins pay near 90% a year for weeks") does not hold.** The level is
  below the 11-25 check (Binance 5.1% and OKX 4.7% a year in Sep-Oct on the same coins).

## B. Polymarket Perps coverage (`probe.py`, part B)
- 94 instruments (91 on 11-27). 83 were paired with Binance in screen 36.
- Unpaired: SP500 and NAS100 (index), WTIOIL and BRENTOIL (commodity), CASHCAT (crypto, 3x), NCLD (index), ANT
  (Anthropic pre-IPO, live 10-29), **H100 (GPU rental, live 11-26), B200 and B300 (live 11-27), OPENAI (live 11-28,
  open interest 0)**. The GPU and OpenAI perps have one to three days of history, so nothing on them can be replayed.
  Their funding was not printed.
- Coins' current funding: all 40 at 11.0% a year, the formula's floor (0.01% per 8 h).
- Listings after the 08-01 launch came in batches (08-17/18 equities, 08-27 coins, 09-10 coins), so a design on the
  first days after a listing would have about four independent units in four months.

## C. Lighter, Walt's venue (`probe.py` part C, `probe2.py`)
- `api/v1/orderBooks`: 246 markets (235 perps, 11 spot); Lighter's own maker and taker fees 0.
- `api/v1/orderBookDetails`: per-market `daily_quote_token_volume`, `open_interest_usd`, `index_price`,
  `mark_price`, funding clamps. 209 active perps, 53 with ≥ $1M of daily volume.
- `api/v1/funding-rates`: the current rate of every symbol on Lighter, Binance, Bybit and Hyperliquid (729 rows),
  per 8 h. Lighter's median |rate| 9.60e-5 (its hourly floor 0.0012% × 8, 10.5% a year), Binance's 5.22e-5 (5.7% a
  year), over 176 shared symbols.
- **Family I on Lighter (snapshot):** over 47 perps with ≥ $1M daily volume on Lighter and a Binance rate, the
  absolute gap Lighter − Binance had a median of 3.5% a year and a 90th percentile of 20.0%; 3 reached 30%: WLFI
  −57.5%, CRCL −30.1%, XMR +50.4%. A snapshot is a necessary condition for spreads that "hold for weeks", not a
  sufficient one; here it already fails for all but 3 names.
- `api/v1/fundings?market_id=&resolution=1h&start_timestamp=&end_timestamp=&count_back=` (seconds) returns hourly
  rows `{timestamp, value, rate, direction}`, `rate` in percent (0.0012 = the floor). The first form with
  millisecond times was not needed.

## D. Prediction markets inside Binance Wallet (`probe3.py`, `probe4.py`, web research)
- **News (web):** Binance Wallet has offered prediction markets since 2026-04 through Predict.fun (BNB Chain;
  market and limit orders, funded from Binance spot balances, gas paid by the wallet), and Event Rush since
  2026-05-25 through 42.space (each outcome an ERC-20 token priced on a bonding curve; winners share the pool).
  Jurisdictions are not stated.
- **Predict.fun data:** `api.predict.fun/v1/markets` and `/v1/categories` answer **HTTP 401 without a key**; its
  developer page says "All you need is an API key". Hard rule 2 rules the API out. The keyless testnet shows the
  schema: each market carries `polymarketConditionIds` and `kalshiMarketTicker`, `feeRateBps`, `makerFeeBps`,
  `isYieldBearing`. Fills settle on BNB Chain (public), but the order book is off-chain.
- **Scale (DefiLlama, keyless):** Predict Fun TVL $8.36M (BNB Chain, Blast), OPINION $2.68M, against Polymarket
  International $317.92M. 42.space is not listed; no public API or volume was found for it.
