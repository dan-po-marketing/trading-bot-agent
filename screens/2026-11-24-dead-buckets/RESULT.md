# Result: screen 2026-11-24, selling YES on buckets the airport has ruled out (family F)

**Verdict: FAIL (dev-dead), on gate 4 (money).** Scored once, at 03:14 UTC on 2026-11-24. Numbers: `results.json`.

## Gate
| Condition | Needed | Got | Holds |
|---|---|---|---|
| 1. Primary net > 0, min(t by event, t by date) ≥ 2.23 | | +0.124% a dollar, t 12.48 / 13.03 | yes |
| 2. Stress net > 0 | | +0.119% a dollar (30 fills) | yes |
| 3. Beats cash | P&L > 0 | +$10.48 | yes |
| 4. Money | ≥ +5% a month on $1,000, ≥ +2.5% without the best event | +1.50%, +1.35% | **no** |

## Numbers
- **Universe:** 1,008 city-days (D 11-01..11-21), with 21 Hong Kong events skipped for having no station code.
  11,088 buckets; 5,746 ruled out before the close under the primary rule. Every one had a complete tape.
- **Maker, primary:** 104 fills on 73 city-days over 18 dates, 8,160 shares. Every NO won, with no false ruling-out.
  The mean ask was 0.124¢, and 92 of the 104 fills were at 0.1¢. P&L $10.48 in 21 days. The bank's peak open money
  was $1,000, and 3 fills were cut to fit it.
- **Maker, stress:** 2-tick trade-through, a 1-degree margin, 60-minute latency and the taker fee. 30 fills, +$3.11,
  +0.44% a month.
- **Taker arm (information):** NO asks shown by maker rows in the 30 minutes after each decision time. 209 fills,
  +0.19% a dollar, +1.01% a month.
- **Cuts (primary):** °C +1.31% a month, °F +0.19%; first half +1.11%, second half +0.39%. Every cut is far below +5%.

## Where the money is (information; `delay.py` written after the verdict)
Takers' NO buys on ruled-out buckets, by delay after the time stamp of the report that ruled them out:

| Delay | NO bought | Mean price | Gain a dollar |
|---|---|---|---|
| hour before the report | $1,080k | 93.4¢ | (outcome still open) |
| 0-2 min | $465k | 98.22¢ | +1.81% |
| 2-5 min | $469k | 99.21¢ | +0.80% |
| 5-10 min | $222k | 99.83¢ | +0.17% |
| 10-15 min | $43k | 99.50¢ | +0.50% |
| 15-60 min | $169k | 99.68¢ | +0.32% |
| 1-6 h | $217k | 99.85¢ | +0.15% |
| over 6 h | $104k | 99.85¢ | +0.15% |

- The first 15 minutes held gross gains of about $608 a day across 48 cities.
- YES bought by takers after the ruling-out came to $5,234 in 21 days, and only $1,296 of that came after the first
  hour. That is the whole pool a resting ask could have served.

## Reading
- **The mechanism is real.** Ruled-out buckets never paid YES (0 of 104 fills lost), and fast takers earned 1-2% a
  dollar in minutes.
- **It is not reachable at the lab's speed.** Within 5-10 minutes of each routine report the price is 99.8-99.9¢. A
  lab that ticks every 2-10 hours gets about 0.1-0.15% a dollar, on a few hundred shares a day: +1.5% a month on $1,000.
- **Trading before the report:** a lot of NO is bought in the hour before the report, so some traders use faster data
  (5-minute station feeds or half-hourly reports).

## Integrity notes
- **Protocol hash:** `PROTOCOL.md` sha256 `f6d3b401dfd1d3e6f220dbf0c38ed39f06bd9c9dccee18a7a4de00a5b6e813b8`, logged by
  every phase: list 02:55:14, metar 02:55:24, tapes 02:57:27, hist 02:57:28 and sim 03:14:19 UTC. The director role
  cannot commit, so this log stands in for the commit.
- **Header time:** the protocol's header says "about 03:00 UTC", but it was written before 02:55. It stays unedited so
  its hash still matches.
- **Probes inside the window:** `probe.py` and `probe2.py` read the resolution text and timing fields of events dated
  11-02, which is inside the window. They compared no outcome with any observation.
- **IEM type 3 only:** stations that also issue half-hourly routine reports are ruled out here later than in reality.
  That is conservative for the rule.
- **Phase order:** tapes ran beside hist (both need only the list and the METARs).
