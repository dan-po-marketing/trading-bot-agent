# Screen 2026-11-23: resting NO bids on Polymarket weather long shots (family K)

Written by the director on 2026-11-23 at about 16:00 UTC. Nothing in the replay window below has been downloaded yet:
no midpoint, no fill and no outcome. The probes (`probe.py`, `probe2.py`, `probe3.py`) read field meanings on a few
closed markets and scored nothing.

This is a development screen (charter, "Funnel"). It never counts toward any bar. It is screen S = 11, so it passes
only at t ≥ max(2, √(2 ln 11)) = 2.19.

## Why this screen: a revive condition that now holds
- **Strategy 19's revive condition now holds.** #19 bought NO on weather long shots as a taker. It died because long
  shots are overpriced by only about 1¢ at midpoints, less than the 2¢ a taker pays. Its revive condition was "only as
  a maker, which paper fills cannot simulate honestly" (`knowledge/plain.json`, reasons 19).
  - Polymarket's Data API v2 now serves every fill of a market keyless from US runners (map log 2026-11-22, and probes
    here). Each row has its token, side, price, size, time and transaction.
  - So a resting order's paper fills can be replayed by trade-through, as #20 did on Kalshi.
- **Family K's next step** ("first find an honest way to check fills on history") now holds for fills. Liquidity
  rewards still cannot be replayed, so they are not counted.
- **Not an excluded design.** The map excludes single-feature *taker* rules on Polymarket midpoints. This is a maker
  rule.
- **Venue:** Polymarket, which Daniel can use.
- **Rank:** K is the best-ranked family that passes the director's five rules and can be screened at zero tokens
  (report `director-20261123-1526.md`).

## Hypothesis
Retail buyers of temperature long shots overpay by about 1¢. In #19's calibration, 0-5¢ buckets were priced 2.27¢ and
won 1.55%, and 5-10¢ buckets were priced 7.09¢ and won 6.17%.

A maker who sells those long shots (rests a NO bid) earns that premium, plus part of the spread instead of paying it.
- **Who pays:** people who buy cheap tickets on unlikely temperatures.
- **Why it could persist:** they want cheap upside. Makers must carry the risk, at small size.
- **The danger is adverse selection.** A resting order fills when someone buys the long shot through it, and that
  happens more often when the forecast moves toward that bucket. #20 died of exactly this on Kalshi.

## Data (keyless GET, reachable from a US runner)
- **Events:** gamma `/events?tag_slug=highest-temperature&closed=true&end_date_min&end_date_max`, one end day at a
  time.
  - City and target date D come from the slug.
  - Buckets come from `groupItemTitle`, with the parser of screen 2026-11-21.
  - Each bucket's payout is its final `outcomePrices`.
- **Midpoints:** CLOB `/prices-history?market=<YES token>&startTs&endTs&fidelity=10` over the order window. This is the
  book midpoint, sampled about every 10 minutes (`LEARNINGS.md`, "Ops").
- **Fills:** Data API v2 `/v2/trades?condition=<conditionId>`, fetched twice:
  - `taker_only=true` gives one row per taker transaction;
  - `taker_only=false` gives every fill, takers and makers.
  - A row of the full tape that matches a taker row (same transaction hash, wallet, token and side) is a taker row.
    Every other row is a maker row, at its own price. Probe 3 showed that a taker row's price is the size-weighted
    average of its makers' prices, so only maker rows give exact price levels.
  - Time filters do not apply to a condition query (probe 1). Each tape is fetched whole, newest first, by cursor, up
    to 50 pages of 1,000 rows.
- **Cache:** raw data go to `experiments/_screens/cache/2026-11-23-weather-maker/`, which git ignores.

## Universe
- Closed highest-temperature events for the 49 cities listed in `screen.py`, each with its IANA time zone. Target
  dates D run from 2026-09-01 to 2026-11-20.
- An event needs at least 3 buckets parsed in one unit, and a final `outcomePrices` of 0, 0.5 or 1 on every bucket.
  Other events are skipped and counted.

## Rule (maker)
1. **Decision hours** for the event (city, D): every full UTC hour t with L0 ≤ t < L1.
   - L0 is 08:00 local time on D − 1, and L1 is 00:00 local time on D. That makes 16 hours in whole-hour time zones.
   - Nothing rests on the target day itself, when observed temperatures inform buyers.
2. **Midpoint** m_t: the last prices-history point at or before t, at most 60 minutes old. A bucket without a fresh
   point gets no order that hour.
3. **Eligible:** 0.03 ≤ m_t ≤ 0.15, and the bucket has no position yet. Orders go to eligible buckets highest m_t
   first, at most 3 minus the event's positions so far, so an event never holds more than 3 positions.
4. **Order:** sell YES at a_t, which is the same as a NO bid at 1 − a_t.
   - a_t = m_t + 0.005, rounded up to 0.001 when it is below 0.04, and to the whole cent otherwise. These are
     Polymarket's tick sizes.
   - Size: $10 of NO, which is S = 10 ÷ (1 − a_t) shares.
   - The order rests for one hour, (t, t + 1 h].
5. **Fill (trade-through):** count the maker rows in (t, t + 1 h] that our order would have preceded on price:
   - a YES SELL at a price above a_t, or
   - a NO BUY at a price below 1 − a_t.
   - Filled shares = min(S, the sum of their sizes).
   - If anything filled in the hour, that is the bucket's position: the filled shares of NO, at 1 − a_t. The bucket
     gets no further orders. Otherwise the order is replaced the next hour, at the new midpoint.
6. **Hold** to resolution. NO pays 1 − (the bucket's YES payout) a share.

**Costs:**
- **Primary:** none. Polymarket charges makers no fee (`feeSchedule.takerOnly`). Rebates and liquidity rewards are left
  out.
- **Stress:** run as its own replay, with two changes:
  - fills count only from maker rows at least 1¢ beyond the order (a YES SELL at a_t + 0.01 or more, or a NO BUY at
    1 − a_t − 0.01 or less);
  - 0.5¢ a share is added to the price.

## Control (pre-registered): the same buckets, taken instead of made
- **The unselected taker baseline.** At each eligible bucket's first eligible hour, with the same eligibility and the
  same 3-per-event cap but no fill needed, buy NO at (1 − m_t) + 0.02, plus a fee of 0.01 × p(1 − p) a share.
  - 2¢ is the live median half-spread of 3-15¢ buckets (screen 2026-11-21).
  - This is #19's rule, on this screen's decision hours.
- **Stress:** + 0.03, and a fee rate of 0.05.

## Statistics
- **Unit:** a position's net per dollar, (shares × payout − cost) ÷ cost.
- **Mean and t:** t clustered by event (city-day), and separately by target date.
- **Reported:**
  - positions and events, and the share of eligible bucket-hours that filled;
  - the NO win rate against the mean NO price;
  - net per dollar at primary and stress costs, and without the best event;
  - cuts by price band (3-6¢, 6-10¢, 10-15¢), by unit (°C, °F) and by half of the window;
  - the adverse-selection measure: the NO-at-midpoint return on filled buckets against eligible buckets that never
    filled.
- **Bank arithmetic** (information only): positions a day, the peak open dollars at $10 a position, and the monthly
  return on a $1,000 bank.

## Gate (decided now)
**PASS-SCREEN** when all three hold:
1. the maker's mean net per dollar at primary costs is above 0, with min(t by event, t by date) ≥ 2.19;
2. the maker's mean net per dollar at stress costs is above 0;
3. the maker's mean is above the control's mean, at primary costs.

**FAIL** otherwise. A FAIL gets a "dev-dead" row in `knowledge/strategies.md`, a reason in `knowledge/plain.json`, and
a revision of K's P in the map.

**VOID** (no verdict) when there are fewer than 500 primary positions, or when more than 10% of eligible buckets lack
a complete tape.

**After a PASS**, registration still needs the charter's three conditions:
- venue: Polymarket;
- stress net positive: gate 2;
- power: the effect seen here must be detectable at 80% power within a stage of at most 42 days.

The forward experiment would run this exact rule, catching up each tick from the same two public sources.

## Power (before data)
- NO bought at about 92¢ has an sd of about 0.28 a dollar.
- **Supply:** about 49 events a day × 81 days ≈ 3,900 events. #19 found 1.8 eligible buckets per event at a single
  decision time. If 30-60% fill, that is 2,000-4,000 positions.
- **What the screen can see:** se ≈ 0.28 ÷ √2,500 ≈ 0.56% a dollar. t ≥ 2.19 at 80% power needs an edge of about
  1.7% a dollar.
- **What the hypothesis expects:** the premium (about 1¢) plus the maker's half-cent to cent and a half above the
  midpoint is about 2% a dollar, before adverse selection.
- **Forward, if it passes:** about 49 events a day.
  - A 21-day stage gives about 700-1,000 positions (se about 1%).
  - A 42-day stage gives about 1,500-2,000 (se about 0.7%).
- **Money bar:** at $10 a position and about 40 positions a day, an edge of 0.5% a dollar already gives +6% a month on
  $1,000. The t condition binds, not the money condition.

## Known limits, stated before the result
- **Trade-through is conservative on fill count,** because a real order at the touch fills without it. It also selects
  adverse fills.
- **Our own order's effect on others is ignored,** because the size is small.
- **Wide books:** midpoints in wide books may show the last trade (`LEARNINGS.md`). Long shots at 3-15¢ have spreads of
  about 3¢, so this should be rare here.
- **No rewards or rebates are counted,** so a real maker would earn more.
- **Disputes** are settled at the final `outcomePrices`.

## Files
- `probe.py`, `probe2.py`, `probe3.py`: field meanings only.
- `screen.py`: phases `list`, `hist`, `tapes` and `sim`.
- `results.json`: the result.
