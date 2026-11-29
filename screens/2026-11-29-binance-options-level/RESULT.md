# Binance option prices against realized volatility: a level check (2026-11-29, director, slot-free run)

**What it is.** A level check, not a screen: no rule was replayed and no P&L was computed, so S does not change. It
asks whether family J's blocker (Binance option prices invisible from runners) hid a premium that a seller on
Daniel's venue could collect. Screen #17 had found none on Deribit (BTC 1-day IV 37.6% against 41.0% realized over a
year).

**Data.** The Mac fetcher's first 15 hourly records (`lab/macdata/binance-options-mark` and `-ticker`, fetched
2026-11-28 23:03 to 11-29 16:06 UTC, with gaps at 12:00, 13:00 and 15:00). Trailing realized volatility comes from
Binance hourly closes (spot from `data-api.binance.vision`; the XAUUSDT and XAGUSDT perp archives for gold and
silver), annualized over 365 × 24 hours. Deribit trade IVs on the same expiry, within 1.5% of the index and 30
minutes of each record, come from `history.deribit.com`. Scripts: `peek.py` (structure), `probe.py` (levels);
output in `probe.json`.

**Method.** At each record, for each underlying: the nearest expiry with at least 6 hours left, the strike nearest the
index (`exercisePrice`), and the mean of its call and put `bidIV`, `markIV` and `askIV` (`/eapi/v1/mark`).

## Result (medians over the 15 records)

| Underlying | Nearest expiry | Bid IV | Mark IV | Ask IV | Realized 7 d | Realized 30 d | Bid − realized 30 d |
|---|---|---|---|---|---|---|---|
| BTC | daily | 46.6% | 47.5% | 47.5% | 59.7% | 56.4% | −9.8 points |
| ETH | daily | 62.1% | 61.1% | 62.7% | 66.5% | 68.5% | −6.5 |
| BNB | daily | 37.2% (12 of 15 quoted) | 42.5% | 47.4% | 53.3% | 53.5% | −16.3 |
| SOL | daily | 58.8% | 64.8% | 67.8% | 73.1% | 72.2% | −13.4 |
| XRP | weekly (12-04) | 72.2% | 74.2% | 75.9% | 68.3% | 68.2% | +4.0 |
| DOGE | weekly (12-04) | 68.7% | 76.4% | 83.4% | 70.2% | 71.0% | −2.4 |
| XAU | weekly | 2.5% (no real bid) | 36.2% | none | 34.1% | 28.4% | no market |
| XAG | weekly | 17.4% (no real bid) | 53.7% | none | 67.6% | 54.0% | no market |

- **Binance's prices match Deribit's.** BTC: Deribit's trade IVs sat a median of 2.0 points above Binance's mark at
  the same hours (15 records, 1-41 trades each). ETH: −0.3 points (12 records with trades, 1-28 each).
- **Liquidity** (trades on the expiry in 24 h): BTC 1,528-4,171, ETH 1,748-4,191, SOL 50-286, BNB 23-68; the weeklies
  XRP 216-354, DOGE 25-32, gold 35, silver 6.
- Numbers from `summary.py` (`summary.json`).
- **Context:** BTC's index was about $59,000 and ETH's about $1,645, with 30-day realized volatility of 56% and 69%.

## Reading
- A seller on Binance hits the bid. At these levels the bid sat below trailing realized volatility on BTC, ETH, BNB,
  SOL and DOGE, and 4 points above it on XRP's weekly, against the roughly 9 points after costs that a 42-day stage
  of daily units needs (map log 2026-11-19). So #17's verdict carries over to Daniel's venue at today's prices.
- **Limits:** 17 hours of quotes on a weekend, and trailing realized volatility is not a forecast. This is a level
  comparison, like the funding-level check that carried E1's verdict to Binance (map log 2026-11-25), not a test.
- **What would change it:** 1-day bids on Binance sitting about 9 points or more above realized volatility for weeks.
  The Mac record now shows that directly.
