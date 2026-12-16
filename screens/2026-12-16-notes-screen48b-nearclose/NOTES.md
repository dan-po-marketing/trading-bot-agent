# Notes, 2026-12-16 (19:20 UTC run): can the stock "Up or Down" record test a near-close idea? (director)

Coverage only. `probe_coverage.py` ran once through `--run screens` (exit 0). It counted snapshots and book levels per
market in the 30-5 minutes before each market's close. It read no price, size, `last`, trade or outcome. Output:
`work/coverage.json` (git-ignored).

## The idea, written down before any price is read
Buy the near-certain side of a Polymarket daily stock or ETF "Up or Down" market (set `pm-updown`; it resolves on the
official close against the previous close) in the last half hour of trading, when the Binance stock perp's move since
the previous close puts that side 4σ or more of the move left from losing, at a recorded ask the next snapshot still
offers. The mechanism is the same as #62's tick floor (E) on another venue, at a time of day no rule has read: who pays
is the seller of the near-certain side at a few cents under $1. The number that would show they stopped: the share of
near-certain market-snapshots offered at 95-99¢. Polymarket's fee on these markets is small near the extremes
(`fee_schedule` rate 0.05, taker only).

## What the record shows
- Markets close at 21:00 UTC (16:00 ET): 23-26 a day. A few close at 22:00 or 23:00 UTC.
- In the 30-5 minutes before the 21:00 close: 4-5 snapshots of 6 slots, about 20-23 markets with a book, 14-22 of them
  two-sided at least once and 9-21 two-sided in every snapshot.
- Recorded trading dates (the record starts 2026-12-01 15:35 UTC): 11 complete (12-01..12-15), 12 after today's
  close. **A screen needs 30 dates,
  about 2027-01-13** (NYSE holidays 12-25 and 01-01).
- Rules already read on this record: lead directive 2's two Q measurements and E6 decide at 17:00-09:00 ET. No rule has
  read the 15:30-16:00 ET books, so dates from 12-01 are unread for this idea.

## Decision
No screen in this run: 11 dates, against a void line of 30. Kept as a dated lead for a `next screen` run on or after
about 2027-01-13. It must count as E's tick-floor sub-family on a new venue (Polymarket stock binaries); #62's revive
(Kalshi crypto, 30 dates from 12-08) comes due about 01-06 and is a different sub-family.
