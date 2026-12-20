# Screen 49 (2026-12-20): the NO of a decided favourite in Kalshi's daily high-temperature markets: result

**`VERDICT.json`: FAIL: luck t -23.56 < 2.79; stress stress_pct_month -392.08 <= 0; money pct_month -199.82 < 20; one_bet pct_month_without_best -206.38 < 10.** It is strategy #70 in `knowledge/strategies.md`, class `no_signal`: the rule lost before costs too.

## What ran
- **Freeze:** 2026-12-20 06:37:01 UTC (commit `077e5c873742`, PROTOCOL.md `58dab4ad492c`, S = 49, bar t 2.7899, written 2.79). Verdict at 08:09:34 UTC.
- **Before the freeze** only two probes ran:
  - `probe_listing.py`: listing fields and counts;
  - `probe_candles.py`: candle counts and field names on the historical route, plus the field names of a historical listing.
  - Neither read a price, a quote, a volume or a result.
- **Three `--fix` commits, none to a rule or number:**
  1. `c1bf13860850`: the live-route batches of 9 events × 6 markets × 364 one-minute candles broke the batch route's cap of 10,000 ticker-minutes. Every live batch then fell back to the historical route, which answers 404 for markets settled after its cutoff. Batches now fit the cap, and live events are read from the batch route only.
  2. `99605d77ba09`: added `probe_routes.py`, which prints HTTP status and error text only.
  3. `899e7131ca71`: the same probe also counts events by route, date and the reason an event is irregular (listing fields).
- **Runs** (`VERDICT.json` "runs"): after the last fix, `screen.py list` once, `screen.py candles` three times (complete: 2,727 of 2,727 regular events, 0 failed, 3 with no candle rows), and `screen.py sim` once. Before the last fix, `list` had run three times and `candles` twice. Their downloads were reused.

## What it found
- **Positions.** 2,681 positions on 164 measured dates, at a mean NO ask of 1.07¢. 2,612 of them were at 1¢ or less. The NO won once (0.037%), a Miami position in the 1-2¢ band.
- **Money and luck.**
  - Net −$2,980.95: −199.82% a month on the $264 bank, which is −$527.52 a month.
  - Stress −392.08% a month.
  - t −23.56 by date.
  - −206.38% a month without the best unit (+$97.86).
- **Before costs.**
  - The NO won 1.037¢ a contract less often than its price, against a fee of 0.075¢ a contract.
  - Where an ask existed at the fill minute (34 positions), the fill minute's midpoint with no fee gave −3.31¢ a contract (t −9.35).
- **The mechanism's own number** (favourite's loss rate at 21:00 local, by yes bid):
  - bid 99¢: 0 losses in 2,619;
  - bid 98¢: 1 loss in 22;
  - bids 90-97¢: 0 losses in 45;
  - under 90¢: 3 losses in 36, at a mean bid of 60¢.
  - In these 172 dates the daily climate report never overturned a favourite the market had already priced at 99¢.
- **No slice is positive.** The historical route (May-October, 2,545 positions) lost 96.6% a dollar, the live route (December 5-10, 136 positions) 100%. Of 24 series, only Miami was positive, and on its one win.
- **Skipped by rule 1** (close off the hour): 934 of 3,661 events. Seven older series closed at :59 through mid-August, and every series has closed at :59 since the 12-11 measured date. So the live window holds 6 dates (12-05..12-10) where 14 were listed.

## What it says
- At 21:00 local, four hours before the close, Kalshi's 99¢ temperature favourites were not too sure: they won all 2,619 times. The 1¢ NO was overpriced, not cheap.
- The settlement detail (the climate report's maximum against the hourly readings) did not show up as a late upset in 172 dates. Two explanations fit: the preliminary report published in the late afternoon, and traders who read the continuous data.
- Le's (2026) steep late slopes do not describe Kalshi's quotes at this hour in 2026.
- The mirror trade (buy the 99¢ favourite) cannot be taken: a decided favourite had no seller under $1 (34 of 2,681 positions had an ask at the fill minute).

## Capacity
Not measured. A position cost $1.15 on average and at most $10.63.
