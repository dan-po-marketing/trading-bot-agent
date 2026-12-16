# Notes, 2026-12-16: candidate survey for screen S = 48 (director)

Coverage only. No price, bid, ask, trade, volume or result was read. `probe_earnings.py` ran twice (logged at 08:23:56 and
08:29:11 UTC, 310 s each, exit 0, `lab/state/screens.jsonl` lines 404-405); the second run repeated the first by
mistake and overwrote the same file. Output: `work/earnings.json`
(git-ignored).

## What was asked
Does Kalshi or Polymarket hold enough settled markets on company quarterly reports (earnings per share, revenue, "beat"
against a consensus) for a screen of the "beat base rate" idea? The idea: companies beat the analysts' consensus most
quarters (published S&P 500 beat rates are about 75% for earnings per share), so a market that prices a beat near a
coin flip would pay the side that bets on the beat. Who would pay: bettors who treat the consensus as a median.

## What the listing shows
- **Kalshi quarterly report ladders are new.** `KXORCLEPS`, `KXORCLREV`, `KXCOSTEPS`, `KXCOSTREV`, `KXAVGOEPS`,
  `KXAVGOREV`, `KXADBEEPS`, `KXADBEREV`, `KXCRMEPS`, `KXCRMREV`, `KXMRVLEPS`, `KXMRVLREV` (frequency `quarterly`) hold
  **one settled event each**, all closing 2026-12-01..12-14, with 9-21 strikes an event. Rules text: "If Oracle reports
  total revenue above $21.68 billion in Q2 2027, then the market resolves to Yes." No consensus is named in the rules.
- **Everything else with "earnings" in the title is a mention market** (`KXEARNINGSMENTION*`, `KXMENTIONEARN*`):
  hundreds of one-off series with 1-8 settled events each. Those are the markets #51 read (Mentions series not naming
  Trump or a sport, opened 07-01..11-30), so any rule on them before 12-07 is not clean.
- Polymarket's gamma listing with `tag_slug=earnings&closed=true` stopped at the 2,100-row cap and returned rows with
  end dates in 2027-2029; it found no "beat" questions in that slice. Not pursued.

## Decision
No screen. The report ladders have 12 events in all, against a void line of 30; at about 6 companies a month outside
the season they reach 30 events only inside the January-February 2027 season, and a screen then would also need a
point-in-time consensus, which no keyless source in `LEARNINGS.md` (Ops) gives. Kept as a lead for after the season.
