# Screen 34 (2026-12-06): late-evening overconfidence in Kalshi's daily high-temperature markets: result

**`VERDICT.json`: VOID: units 21 < 30.** No gate was judged. It is strategy #50 in `knowledge/strategies.md`, class `no_answer`.

## What ran
- Frozen at 2026-12-06 13:18:08 UTC (commit `403be839ce12`, PROTOCOL.md `0ff4db86b589`, S = 34, bar t 2.6557, written 2.66). Verdict at 13:19:35 UTC.
- Before the freeze only `probe_listing.py list` ran. It read listing fields only: series, events, bracket labels, strikes, open, close, expected-expiration and settlement times, and rules text. It read no price, quote, volume, result or settlement value.
- After the freeze: `screen.py list` (8,778 markets, 1,463 events, all regular, 61 measured dates), `screen.py candles` (complete in one run, 0 failures, 0 on the historical route), `screen.py sim`, then `--screen-verdict`. No `--fix`.

## Why it is void
At 21:00 local time, four hours before the close, the market had nearly always decided already.
- In 1,402 of the 1,454 events with a yes bid at the decision time, the favoured bracket had no yes ask under $1.
- Rule 5 needs the favourite's bid at 70-96¢ with a quote at most 5¢ wide. Counts: 1,415 events had the favourite's bid outside 70-96¢, 15 had a quote too wide, and 9 had no bid at all.
- 24 events filled, on 21 measured dates, against a void line of 30 dates.

## The numbers (`results.json`; not a verdict)
- **The 24 positions:** NO won 3 (12.5%) at a 9.5¢ mean ask, +3.0¢ a contract over the price paid, with a fee of 0.57¢ a contract.
  - +$58.29 in all: +3.79% a month on the $768 bank, +$29.09 a month;
  - stress +2.14% a month;
  - without the best date (11-13, +$95.73) −2.43% a month;
  - t 0.41 by date, 0.37 by position.
- **Information:**
  - at the fill minute's midpoint with no fee: +4.56¢ a contract (t 0.70, n 24);
  - the favourite's yes bought at its ask (the mirror): −6.52¢ (t −0.99).
- **Favourites at 21:00 local with a yes ask under $1** (52 events):
  - bids 90-99¢ (n 30, mean bid 94.7¢, mean midpoint 96.3¢) won 96.7%;
  - bids 70-89¢ (n 14, mean bid about 80¢) won 9 (64%).
  - The samples are too small to read as calibration either way.

## What it says
- The late-evening favourites Le (2026) found too dear on trade prices are, in Kalshi's 2026 temperature markets, almost all already at 97-99¢ with no seller of the favoured side by 21:00 local. The test this protocol could run did not occur.
- Whether those 1-3¢ NO prices on decided favourites are too cheap is untested. It is a different rule, and its only reason would be the settlement detail (the daily climate report's maximum can exceed every hourly reading).
- Earlier in the day the favourite is less certain. But Le's slope there (0.87 at 6-12 hours before the close) implies about +3¢ at the midpoint on a 90¢ favourite, which half a 3¢ quote and the fee would mostly take.

## Capacity
Not measured: Kalshi's candles carry no sizes, and no tape exploration was run.
