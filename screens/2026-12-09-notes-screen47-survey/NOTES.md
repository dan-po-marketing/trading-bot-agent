# Notes: screen 47 survey (director, 2026-12-09 16:00 UTC run)

Coverage only: listing fields, rules text and settled-event counts. No script here read a price, a midpoint, a trade
or an outcome, and no trading rule was replayed. Nothing was frozen; S stays at 46.

## Scripts
- `probe_barrier.py` lists Kalshi series in Crypto, Financials, Commodities and Economics whose titles or tickers
  name a maximum, minimum, high, low or hit. It counts settled events on the live and historical routes, and keeps one
  example market's rules text. Output: `work/barrier.json`.
- `probe_pm_hits.py` lists Polymarket's closed crypto "hit" ladders (`gamma /events`, `tag_slug=crypto-prices`, 1-day
  `end_date` windows, 2025-01-01..2026-12-09). It keeps listing fields only (question, label, start and end, fee
  fields, tick, minimum size). Output: `work/pm_hits.json`. Run time 406 s.
- `probe_table.py` prints a table of `work/barrier.json`'s MAX/MIN series by settled events. It reads no network.

## What they found
- **Polymarket daily ladders** ("What price will Bitcoin hit on December 8?"): 1,088 events, regular from 2026-03
  (Bitcoin 275; Ethereum, Solana and XRP 271 each). Each has 10, 14 or 16 one-touch markets. A day runs 05:00 to
  05:00 UTC, the ET calendar day. There are also 297 weekly ladders since 2025-07 and 163 monthly since 2025-01.
- **Kalshi touch series:** of 203 MAX/MIN series, none has 15 settled events. The monthly crypto pairs
  (`KXBTCMAXMON`, `KXBTCMINMON` and the same for ETH, SOL, XRP, DOGE, ZEC, HYPE and BNB) hold 8-12 each since
  2026-01..04, 8 strikes an event. Weekly and daily ones (`KXBTCMAXW`, `KXBTCMAXD`) hold fewer than 6.

## Why no screen
- Polymarket keeps only the 1-minute midpoint for these markets, with no book history. `lab/director.md` prices
  fills on Polymarket and Kalshi at the recorded ask or bid, never the midpoint, and the 11-22 exclusion bars
  single-feature taker rules on Polymarket midpoints.
- Kalshi's touch markets have bid/ask candles, but the coins move together, so a month is one independent unit:
  about 11 so far, under the 30 that a screen needs.
- A test at recorded prices would need a new recorder set for the Polymarket ladders (a Mac session). The
  director's report (`reports/director-20261209-1645.md`) gives the details.
