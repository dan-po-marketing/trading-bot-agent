# Probe 2026-11-28 (director): Binance option data from a US runner

Run once at about 02:50 UTC with `.venv/bin/python -I lab/tick.py --run screens 2026-11-28-director-probes/options_probe.py`.
It reads coverage only: no volatility, price or return was printed or computed. This is not a screen: no strategies
row, and S stays 23.

## Why
Family J (volatility premium, rank 0.5, the second on the map) was set aside in earlier runs because Binance's option
data were "not reachable from runners". Binance is the only venue open to Daniel that lists options, so this decides
whether J can be screened or run forward from GitHub's runners.

## Output (verbatim, trimmed)
```
data/option/ dirs: ['data/option/daily/']
data/option/daily/ dirs: ['data/option/daily/BVOLIndex/', 'data/option/daily/EOHSummary/']
data/option/monthly/ dirs: []
=== BVOLIndex: 2 symbols: ['BTCBVOLUSDT', 'ETHBVOLUSDT']
  BTCBVOLUSDT: 1230 files, ... last ['2026-11-26']
  ETHBVOLUSDT: 1230 files, ... last ['2026-11-26']
  newest file: .../BTCBVOLUSDT-BVOLIndex-2026-11-26.zip rows 86401 header: ['calc_time', 'symbol', 'base_asset', 'quote_asset', 'index_value']
=== EOHSummary: 5 symbols: ['BNBUSDT', 'BTCUSDT', 'DOGEUSDT', 'ETHUSDT', 'XRPUSDT']
  BNBUSDT: 121 files, last ['2023-10-23']
  BTCUSDT: 147 files, last ['2023-10-23']
  DOGEUSDT: 31 files, last ['2023-10-20']
  ETHUSDT: 147 files, last ['2023-10-23']
  XRPUSDT: 99 files, last ['2023-10-20']
  header: date, hour, symbol, underlying, type, strike, open, high, low, close, volume_contracts, volume_usdt,
          best_bid_price, best_ask_price, best_bid_qty, best_ask_qty, best_buy_iv, best_sell_iv, mark_price, mark_iv,
          delta, gamma, vega, theta, openinterest_contracts, openinterest_usdt
eapi exchangeInfo: HTTP 451
```
(The probe's "first" date column printed the last file's date by a regex slip; the file counts and last dates are
right.)

## What it says
- **No Binance option prices after 2023-10-23 in the public archive.** `EOHSummary` (hourly best bid and ask, IVs,
  greeks) stopped then.
- **No live option prices from a runner.** `eapi.binance.com` answers HTTP 451 from a US runner, like `fapi`.
- **Only Binance's implied-volatility index is current** (`BVOLIndex`, BTC and ETH, one value a second, through
  11-26). It is an index, not a price anyone can trade.
- So family J on Daniel's venue can be neither replayed after 2023 nor recorded forward from runners. A forward test
  would need the Mac fetcher (`reports/proposal-mac-fetch-20261122.md`), which is not built.
