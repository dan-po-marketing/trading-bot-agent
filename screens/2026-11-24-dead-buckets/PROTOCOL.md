# Screen 2026-11-24: selling YES on temperature buckets the airport has already ruled out (family F)

Written by the director on 2026-11-24 at about 03:00 UTC, before any data from the window below. The probes
(`probe.py`, `probe2.py`) read field meanings only: the METAR archive's format for two stations on 11-01, one day's
resolution text, and the timing fields of one closed event. They compared no bucket outcome with any observation.

This is a development screen (charter, "Funnel"). It never counts toward any bar. It is screen S = 12, so it passes
only at t ≥ max(2, √(2 ln 12)) = 2.23.

The director role cannot run `git commit`. As in screen 26, every phase of `screen.py` first logs this file's sha256
with the time, so any later edit would show.

## Why this screen: a mechanism not yet in `knowledge/strategies.md`
- **Settlement lag.** A daily-temperature market resolves on the highest routine METAR temperature at one named
  airport on the local date (rounding in the market text, probe 2). The daily maximum can only rise during the day.
  So once a routine report shows a value above a bucket's range, that bucket's YES is certain to pay 0 and its NO
  certain to pay 1. The market still trades until the next day's first report, often many hours later.
- No row of `strategies.md` trades an outcome that public data have already decided. #16 bought favourites at
  90-98¢ whose outcome was still open. #19 and #26 sold long shots that could still win, and #26's fills were
  adversely selected for that reason. Here the outcome is settled, so a fill cannot be adversely selected.
- **Lab evidence that someone is paid for this:** screen L1 (#25) found Polymarket wallets that earned about 0.1% an
  event harvesting near-certain outcomes, at event-level t up to 208.
- **Family F** ("locked arbitrage inside one venue"): a certain payout bought below $1 is a single-leg locked gain.
  It needs no simultaneous books, so a replay on public fills is honest. F is the best-ranked family (2% ÷ 1 week).
  Check B, still running, scans baskets and ladders, not outcomes settled by public data.
- **Not an excluded design.** The map excludes single-feature taker rules priced at Polymarket midpoints. This rule is
  a maker rule, its signal is the airport's report and not a price, and its fills come from the public fill tape.
- **Venue:** Polymarket, which Daniel can use.

## Hypothesis
After a bucket is ruled out, some YES is still bought: by people who have not looked at the airport's reports, or by
order flows that net across buckets. A resting YES ask on a ruled-out bucket (a NO bid at 1 − a) earns a per share
with certainty when such a buyer trades through it.
- **Who pays:** buyers of YES on buckets that can no longer win.
- **Why they might keep paying:** it is cheap lottery-style buying in retail markets, 49 cities a day, each open until
  local midnight.
- **What could kill it:** other sellers already sit at the lowest prices (0.1¢), so a lab that quotes only every few
  hours is never first in line, or the flow is too small for a $1,000 bank to earn +5% a month at gains of a few
  tenths of a cent a share.

## Data (keyless GET, reachable from a US runner)
- **Events:** gamma `/events?tag_slug=highest-temperature&closed=true&end_date_min&end_date_max`, one end day at a
  time. City and date D come from the slug. Buckets come from `groupItemTitle` with screen 26's parser. Each bucket's
  payout is its final `outcomePrices`. The close is the event's `closedTime`; markets resolve at that moment
  (`automaticallyResolved`, probe 1), so a position's money is free again then.
- **Station:** the ICAO code in each event's `resolutionSource` (`ids=XXXX`). An event without one is skipped.
- **Observations:** the IEM METAR archive (`mesonet.agron.iastate.edu/cgi-bin/request/asos.py`), raw text, IEM report
  type 3 (routine hourly reports), one request per station for 10-31..11-23 UTC.
  - Type 3 is a subset of the reports that count for resolution (half-hourly routine reports, IEM type 4 at some
    stations, also count). Fewer reports can only make the lab's running maximum lower than the official one, so
    they can delay a ruling-out but never cause a false one.
  - Each report's value: the T-group (tenths of °C) when present, else the body's whole °C. Reports starting with
    SPECI are dropped.
  - A report is known to the lab 20 minutes after its time stamp.
- **Midpoints:** CLOB `/prices-history?market=<YES token>&fidelity=10` over the target day.
- **Fills:** Data API v2 `/v2/trades?condition=<conditionId>`, with `taker_only=true` and `false`, whole tapes newest
  first. Maker rows are full-tape rows that are not the taker row of their transaction (screen 26's method).
- **Cache:** `experiments/_screens/cache/2026-11-24-dead-buckets/`, which git ignores.

## Universe
Closed highest-temperature events of the 49 cities in screen 26's time-zone table, target dates D from 2026-11-01 to
2026-11-21, with at least 3 parsed buckets in one unit, final prices of 0, 0.5 or 1, a station code, and at least 12
routine reports on the local date D. Skipped events are counted by reason.

## Rule (maker)
1. **Qualifying value** of a report, in the market's unit, exactly as the market text says (probe 2):
   - °C markets: tenths rounded to the nearest whole degree, halves up;
   - °F markets: °F = °C × 9/5 + 32 from the tenths, then rounded the same way;
   - a body-only report uses its whole °C, converted the same way for °F.
2. **Ruled out:** a bucket with upper bound hi (an "X or below" bucket has hi = X; an "X or higher" bucket is never
   ruled out) is ruled out at the first routine report on the local date D whose qualifying value is at least
   hi + 1 + margin, known at that report's time + latency. Primary: margin 0, latency 20 minutes.
3. **Decision times:** a fixed grid every 6 hours, at 00:00, 06:00, 12:00 and 18:00 UTC. That is 4 a day, within the
   lab's real 3-5 ticks a day.
4. **Order:** at each decision time T after a bucket is ruled out and before the close, if the bucket's fill cap is not
   yet used:
   - midpoint m_T: the last YES prices-history point at or before T, at most 60 minutes old; without one, no order;
   - ask a = m_T rounded down to 0.001 when m_T < 0.04, otherwise down to 0.01, and at least 0.001;
   - the order sells YES at a (a NO bid at 1 − a) for the shares left under the cap, and rests until the next
     decision time or the close, whichever comes first.
5. **Fill (trade-through):** maker rows in (T, end of rest] that the order would have preceded on price: a YES SELL at
   a price above a, or a NO BUY at a price below 1 − a. Filled shares = min(shares left, the sum of their sizes),
   dated at the first such row.
6. **Cap:** 100 shares a bucket over the whole day.
7. **Hold to the close.** NO pays 1 − (the bucket's YES payout) a share.

## Bank
$1,000. Fills are taken in time order across all events. A fill is cut to the money not held in open positions.
Money returns at the event's close.

## Costs
- **Primary:** none. Polymarket charges makers no fee on weather markets (`feeSchedule.takerOnly`, screen 26). No
  rewards or rebates are counted.
- **Stress:** run as its own replay, with four changes: maker rows count only at least 0.002 beyond the order; margin 1
  degree; latency 60 minutes; and a fee of 0.01 × p(1 − p) a share on each fill, at the taker rate.

## Control (pre-registered)
**Holding cash, at 0%.** The rule holds no market exposure by design, so the charter's "holding the same exposure"
is cash. The t against the control is the t of the mean against 0. Every NO bought on a ruled-out bucket must win. A
loss means a false ruling-out, and each one is listed.

## Statistics
- **Unit:** a fill's net per dollar, (shares × NO payout − cost − fee) ÷ (cost + fee).
- **Mean and t:** t clustered by event (city-day), and separately by date.
- **Reported:** fills, events and days; the NO win rate; the mean ask; net per dollar at primary and stress; the
  bank's P&L, peak open money and monthly return on $1,000; the monthly return without the best event; and cuts by
  unit (°C, °F), by ask level (0.001; 0.002-0.009; 0.01 and up) and by half of the window.
- **Information only, not in the gate:**
  - **Taker arm:** at each decision time, NO taken from maker rows in the next 30 minutes that show a NO ask (a NO SELL
    at q, or a YES BUY at p read as q = 1 − p), at those prices, under the same cap and bank, with the taker fee
    0.01 × q(1 − q). This leans on the assumption that those asks already rested at T, so it is not a gate.
  - **Supply after the ruling-out:** shares and dollars of YES bought by takers on ruled-out buckets, and of NO bought
    by takers, by delay since the ruling-out (≤ 15 min, 15-60 min, 1-6 h, over 6 h) and by price.

## Gate (decided now)
**PASS-SCREEN** when all four hold:
1. the mean net per dollar at primary is above 0, with min(t by event, t by date) ≥ 2.23;
2. the mean net per dollar at stress is above 0;
3. it beats the control: the bank's primary P&L is above 0;
4. **money:** the bank's primary monthly return is at least +5%, and at least +2.5% without the best event.

**FAIL** otherwise. A FAIL gets a "dev-dead" row in `knowledge/strategies.md` and a reason in `knowledge/plain.json`,
and F's P is revised in the map.

**VOID** (no verdict) when more than 10% of ruled-out buckets lack a complete tape, or more than 10% of events lack
station data.

**After a PASS,** registration still needs the charter's three conditions: venue (Polymarket), stress net positive
(gate 2), and power: the bar's effect detectable at 80% power within a stage of at most 42 days. The forward
experiment would run this exact rule from the same public sources: METARs from aviationweather.gov, the CLOB midpoint
at each tick, and fills by trade-through from the Data API v2 tape.

## Power (before data)
- **Units:** about 49 events a day × 21 days ≈ 1,000 events. A typical event lists 11 buckets around the forecast, and
  those well below the day's maximum are ruled out during the day, so about 3,000-5,000 ruled-out buckets.
- **The t condition will not bind.** With certain payouts, each fill's net is a ÷ (1 − a) > 0, so the t against 0 is
  large unless rulings-out are false.
- **The money condition binds.** Money freed at each close comes back the same day, so the $1,000 bank can turn over
  about once or twice a day. +5% a month needs about 0.17% of the bank a day: for example 1,000 shares filled a day at
  an average ask of 0.17¢, or 200 shares at 0.85¢.
- **Forward, if it passes:** a 21-day stage sees the same number of events as this window, and the result is nearly
  deterministic, so the stage can confirm the money bar as clearly as the replay shows it.

## Known limits, stated before the result
- **Trade-through is conservative.** An order at the touch also fills when takers buy exactly at a, which is not
  counted.
- **Queue:** others' asks at exactly a are ignored. Only trades at worse prices count, so the lab is never credited
  with a place in a queue it would not have had.
- **The 6-hour grid** is a little slower than the lab's real ticks.
- **IEM type 3 only:** stations with half-hourly routine reports may be ruled out later here than in reality.
- **Disputes:** settled at the final `outcomePrices`.

## Files
- `probe.py`, `probe2.py`: field meanings only.
- `screen.py`: phases `list`, `metar`, `hist`, `tapes` and `sim`.
- `results.json`: the result.
