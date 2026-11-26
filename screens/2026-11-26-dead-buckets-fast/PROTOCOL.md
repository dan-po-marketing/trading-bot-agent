# Screen 2026-11-26: buying NO on ruled-out temperature buckets one minute after the report is published (family F)

Written by the director on 2026-11-26 between about 05:40 and 06:10 UTC, before any data of the window below. The two
probes read field meanings only:
- `probe.py`: the aviationweather.gov METAR fields and publication delays of three stations (KLGA about 3 minutes,
  EGLC about 5, RJTT 5-10 after the report's time stamp); the resolution text of one 10-15 event; IEM report types.
- `probe2.py`: each day's resolution source for target dates 10-16..11-03, and how far back aviationweather.gov answers.
They compared no price with any observation and read no outcome.

This is a development screen (charter, "Funnel"). It never counts toward any bar. It is screen S = 17, so it passes
only at t ≥ max(2, √(2 ln 17)) = 2.38.

The director role cannot run `git commit`. Every phase of `screen.py` first appends this file's sha256 and the time to
`protocol-hashes.jsonl` in this folder, which the workflow commits with the folder, so any later edit would show.

## Why this screen: #27's revive condition, met by design
- **Strategy #27** (dev-dead, 2026-11-24) sold YES on daily-temperature buckets that a routine airport report had
  already ruled out. Every fill won, but a quote re-placed every 6 hours earned only +1.5% a month on $1,000.
- **Its revive condition** (`knowledge/plain.json`, reason 27): act within minutes of each routine report, with an
  honest model of the race with other fast takers.
- **Why it can now be met.** #27's report equated the lab's speed with its tick interval. But an experiment's `step`
  catches up decisions from time-stamped public records, as E1 replayed each day's open hours later. Here the records
  are:
  - the time aviationweather.gov received each report (`receiptTime`, kept about 30 days, probe 1);
  - the public fill tape with second time stamps.
  So the lab can replay, honestly and forward, a bot that acts one minute after each report is published. Only the
  deployed version needs a real bot, which Daniel would run. That is his choice after a confirmation.
- **The honest race model:**
  - the clock starts at publication (`receiptTime`), not at the report's time stamp;
  - fills come only from asks that the tape shows were still there after the decision;
  - the lab takes half of each such trade (a quarter at stress) and always pays its own limit price, never the better
    price someone else got.
- **What #27's exploratory delay table showed** (`results-delay.json`, D 11-01..11-21), by delay after the report's time
  stamp:
  - 0-5 minutes: $934k of NO bought, at +0.8-1.8% a dollar;
  - after 5 minutes: about $755k more, at +0.15-0.5%.
  Publication comes 3-10 minutes after the time stamp (probe 1), so most of the early money goes to traders with
  faster sources. This screen asks whether what is left after publication pays the money bar.
- **Family F** ("locked arbitrage inside one venue"): a certain payout bought below $1. **Venue:** Polymarket.
- **Not an excluded design:** its signal is the airport's report, not a price, and every fill is evidenced on the tape.

## Hypothesis
After a routine report rules out a bucket, NO is certain to pay $1. Minutes to hours later, the book still holds
sellers of that NO below 99.7¢: stale asks, and lottery bids for YES at 0.3¢ or more, which a NO buyer meets by
minting.
- **Who pays:** owners of stale orders who have not looked at the airport's report.
- **Why they keep paying:** 48 cities a day, each market open until after local midnight, with many small orders left
  resting.
- **What could kill it:**
  - faster traders leave nothing at ≤ 99.7¢ after publication, so the $1,000 bank seldom fills;
  - a report later corrected, which would make a ruling-out false.

## Data (keyless GET, reachable from a US runner)
- **Events:** gamma `/events?tag_slug=highest-temperature&closed=true&end_date_min&end_date_max`, one end day at a
  time. City and date D come from the slug. Buckets come from `groupItemTitle` (#27's parser). The payout is the
  final `outcomePrices`, and the close is the event's `closedTime`, when the money is free again.
- **Station:** the ICAO code in `resolutionSource` (`ids=XXXX`). Every event from D = 10-23 on names one, except Hong
  Kong (probe 2).
- **Reports:** aviationweather.gov `/api/data/metar?ids=<ICAO>&format=json&date=<end>&hours=96`, in chunks covering
  2026-10-28 06:00 UTC to 2026-11-25 12:00 UTC.
  - Fields used: `obsTime` (the report's time stamp), `receiptTime` (publication), `metarType` and `rawOb`.
  - Only `metarType` "METAR" counts; SPECI is dropped, as the market text says.
  - The value is the T-group in tenths of °C when present, else the body's whole °C (#27's code).
  - A report without a value or a `receiptTime` is dropped and counted.
- **Fills:** Data API v2 `/v2/trades?condition=<conditionId>&taker_only=true`, the whole taker tape walked newest
  first until it passes 1 hour before the ruling-out report's time stamp.
  - Each row has the token (YES or NO), the side, the size-weighted price and the size.
  - Rows from 1 hour before that time stamp to 1 hour after the close are stored.
- **Storage:** compressed batches under `work/` in this folder, committed with it.

## Universe
Closed highest-temperature events for target dates D from **2026-10-29 to 2026-11-24** (27 dates). Each must have:
- a city in #27's time-zone table and a station code;
- at least 3 parsed buckets in one unit;
- final prices of 0, 0.5 or 1;
- a close time;
- at least 12 routine reports with a value and a receipt time on the local date D.
Skipped events are counted by reason.

**Fresh dates.** D = 10-29, 10-30, 10-31, 11-22, 11-23 and 11-24. No earlier screen looked at what traders did after a
ruling-out on these dates. #27 and its delay table covered 11-01..11-21.

## Rule
1. **Qualifying value** of a report, in the market's unit (#27, probe 2):
   - °C markets: tenths rounded to the nearest whole degree, halves up;
   - °F markets: °F = °C × 9/5 + 32 from the tenths, rounded the same way.
2. **Ruled out.** A bucket with upper bound hi is ruled out by the first routine report on the local date D, in order
   of `receiptTime`, whose qualifying value is at least hi + 1 + margin. An "X or below" bucket has hi = X; an
   "X or higher" bucket is never ruled out. Its known time is K = that report's `receiptTime`.
   - Primary margin: 0.
3. **Decision time:** T0 = K + latency, and it must come before the close.
   - Primary latency: 60 seconds.
4. **Order:** buy NO with a limit of P_MAX = 0.997, for at most $50 of cost (shares × price + fee) a bucket. It rests
   from T0 until the close.
5. **Fills (evidence):** taker rows of the bucket's tape with T0 ≤ time < close, in time order, where a taker bought NO
   at a price at most P_MAX − beyond (primary beyond: 0).
   - Each such row fills φ × its shares (primary φ = 0.5) until the bucket's $50 is used.
   - **Price paid:** P_MAX, always. An ask that was resting before T0 would have been taken at its own lower price,
     and one that arrived later would have crossed the lab's bid at P_MAX. Paying P_MAX covers both cases and never
     credits a better price.
6. **Fee:** shares × rate × P_MAX × (1 − P_MAX). The primary rate is 0.01, the weather taker rate in the markets'
   `feeSchedule`.
7. **Hold to the close.** NO pays 1 − (the bucket's YES payout) a share.

## Bank
$1,000. Fills are taken in time order across all events. A fill is cut to the money not held in open positions, and
money comes back at the event's close.

## Costs and stress
- **Primary:** as above. The price paid is the lab's own limit, so there is no further spread to charge.
- **Stress**, run as its own replay with five changes:
  - latency 300 seconds;
  - φ = 0.25;
  - margin 1 degree;
  - beyond 0.001 (the evidenced price must be at most 0.996);
  - fee rate 0.05.

## Control (pre-registered)
**Holding cash, at 0%.** The rule holds no market exposure, so the charter's "holding the same exposure" is cash. Every
NO bought on a ruled-out bucket must win. A loss means a false ruling-out, and each one is listed.

## Statistics
- **Unit:** a fill's net per dollar, (shares × NO payout − cost) ÷ cost.
- **t by event and by date:** cluster-robust t of the units, clustered by event (city-day) and by date D.
  - When every unit has the same positive value, which happens when nothing is lost, the standard error is 0. The t is
    then taken as infinite.
- **t of daily bank P&L:** the bank's P&L per date D (positions grouped by their event's date), divided by $1,000,
  across all 27 dates with 0 for a date without fills. This is the t a forward stage would report against cash.
- **Reported:**
  - fills, events, dates, shares and dollars;
  - the NO win rate and false rulings-out;
  - net per dollar and the three t values;
  - the bank's P&L, its peak open money, and its monthly return on $1,000 (P&L ÷ 1,000 ÷ 27 × 30);
  - the monthly return without the best event, and without the best city;
  - the same for the fresh dates alone, on the bank's positions from those dates (÷ 6 × 30);
  - cuts by unit (°C, °F), by half of the window (D ≤ 11-11), and by fresh and seen dates.
- **Information only, not in the gate:**
  - the same rule paying each evidenced trade's own price instead of P_MAX;
  - the same rule also counting taker sales of YES as evidence (a YES bid at p is NO at 1 − p by minting);
  - NO bought by takers on ruled-out buckets, by delay after publication (the hour before; 0-1, 1-2, 2-5, 5-10, 10-30
    and 30-60 minutes; 1-6 hours; over 6 hours), with dollars, mean price and the share at ≤ P_MAX;
  - each station's median delay from time stamp to publication.

## Gate (decided now)
**PASS-SCREEN** when all five hold:
1. the primary net per dollar is above 0; min(t by event, t by date) ≥ 2.38; and the t of daily bank P&L ≥ 2.38;
2. **stress:** net per dollar above 0, and P&L above 0;
3. **beats cash:** the bank's primary P&L is above 0;
4. **money:**
   - the bank's primary monthly return is at least +5%;
   - at least +2.5% without the best event;
   - at least +2.5% without the best city;
5. **fresh dates:** the primary monthly return on the 6 fresh dates is at least +5%.

**FAIL** otherwise. A FAIL gets a "dev-dead" row in `knowledge/strategies.md` and a reason in `knowledge/plain.json`,
and F's P is revised in the map.

**VOID** (no verdict) when:
- more than 10% of the primary rule's ruled-out buckets lack a complete tape; or
- more than 10% of listed events in the window are skipped for want of reports (no station code, or fewer than 12
  routine reports with receipt times).

## Power (before data)
- **Units:** about 48 events a day × 27 dates ≈ 1,300 events. #27 found 5.7 ruled-out buckets an event, so about
  7,000 buckets.
- **The t will not bind** unless rulings-out are false, because every fill earns the same 0.3% a dollar.
- **The money binds.** +5% a month needs $50 a month on $1,000, or about $1.67 a day. At 0.3% a fill that is about
  $560 of fills a day. Money comes back at each local close, so the bank can turn over about once a day.
- **Fresh dates:** 6 dates hold about 290 events. Daily P&L varies with how many buckets the weather rules out early,
  so this gate can fail by chance if the true rate sits near +5%. A rate near +5% would not be worth a slot anyway.
- **Forward, if it passes:** a 21-day stage sees about 1,000 events under the same rule and data, and its daily bank
  P&L has the same spread as here. So the stage can confirm the money bar about as clearly as this replay shows it.

## Known limits, stated before the result
- **Speed is assumed.** A bot must poll aviationweather.gov at least every 30 seconds and send its order within 60
  seconds of publication. The stress allows 5 minutes. A faster public source would only help.
- **Queue:** other bidders at exactly P_MAX are not in the data. If they had existed, an arriving ask would have met
  them first. φ = 0.5 (0.25 at stress) stands for that.
- **Corrections:** a report corrected after publication could make a ruling-out false. Any loss shows it.
- **Overlap:** 21 of the 27 dates were inside #27's window and its exploratory delay table. Gate 5 exists because of
  that.
- **Fees** before 2026-11-20 may have been higher for weather. At 0.997 even the stress rate of 0.05 costs 0.015% a
  dollar.

## After a PASS
Registration still needs the charter's three conditions: venue (Polymarket), stress net positive (gate 2), and power
(the bar's effect detectable within 21 days, above). The forward experiment would run this exact rule from the same
public sources at each tick. It would catch up every ruling-out since the last tick from aviationweather.gov's
`receiptTime` and the Data API v2 tape.

## Files
- `probe.py`, `probe2.py`: field meanings only.
- `screen.py`: phases `list`, `metar`, `tapes` and `sim`.
- `work/`: compressed downloads.
- `protocol-hashes.jsonl`: this file's sha256 at the start of every phase.
- `results.json`, `RESULT.md`: the result.
