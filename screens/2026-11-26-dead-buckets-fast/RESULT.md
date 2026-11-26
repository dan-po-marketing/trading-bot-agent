# Result: screen 2026-11-26, buying NO on ruled-out temperature buckets one minute after publication (family F)

**Verdict: FAIL (dev-dead), on gates 4 (money) and 5 (fresh dates).** Scored once, at 05:39 UTC on 2026-11-26. All
numbers below are in `results.json`.

## Gate (S = 17, bar t ≥ 2.38)
| Condition | Needed | Got | Holds |
|---|---|---|---|
| 1. Primary net > 0; t by event and date ≥ 2.38; t of daily bank P&L ≥ 2.38 | | +0.298% a dollar; t ∞ / ∞ (no loss); daily t 5.02 | yes |
| 2. Stress net > 0 and P&L > 0 | | +0.286% a dollar, +$0.63 | yes |
| 3. Beats cash | P&L > 0 | +$6.55 | yes |
| 4. Money on $1,000 | ≥ +5% a month; ≥ +2.5% without the best event and without the best city | +0.73%; +0.65% and +0.65% | **no** |
| 5. Fresh dates | ≥ +5% a month | +0.69% | **no** |

## Numbers
- **Universe:** 1,322 events listed for D 10-29..11-24. The 27 Hong Kong events have no station code and were
  skipped (2.0%), which left 1,295 events and 14,245 buckets.
  - 7,405 buckets were ruled out under the primary rule. Every one had a complete taker tape.
  - Reports dropped: 2,306 SPECI and 3 without a value.
- **Primary:** 159 fills on 60 events, on 20 of the 27 dates. They bought 2,204 shares for $2,197.60.
  - Every NO won; there was no false ruling-out.
  - P&L +$6.55, or +0.73% a month on $1,000.
  - The bank never bound: peak open money was $384, and no fill was cut.
  - The median fill came 33 minutes after publication, 16 hours before the close.
- **Stress:** 19 fills on 5 events, $220.90, P&L +$0.63, or +0.07% a month.
- **Fresh dates** (10-29..10-31, 11-22..11-24): 46 fills on 15 events, $463.90, P&L +$1.38, or +0.69% a month.
- **Information arms:**
  - paying each evidenced trade's own price (99.25¢ on average): +0.78% a dollar, +1.84% a month;
  - also counting taker sales of YES as evidence: +0.73% a month, unchanged.
- **Cuts** (each one's share of the full window's +0.73% a month; the shares add up):
  - by unit: °C +0.61%, °F +0.12%;
  - by half: first half +0.58%, second half +0.15%;
  - seen dates +0.57%.

## Where the money went (information): NO bought by takers on the 7,405 ruled-out buckets
| After publication (`receiptTime`) | NO bought | Mean price | Of it at ≤ 99.7¢ |
|---|---|---|---|
| Before (from 1 h before the report's time stamp) | $2,425k | 95.07¢ | $1,353k |
| 0-1 min | $493k | 99.82¢ | $37k |
| 1-2 min | $49k | 99.86¢ | $2k |
| 2-5 min | $53k | 99.84¢ | $2k |
| 5-10 min | $55k | 99.84¢ | $4k |
| 10-30 min | $110k | 99.85¢ | $5k |
| 30-60 min | $92k | 99.84¢ | $5k |
| 1-6 h | $242k | 99.86¢ | $8k |
| over 6 h | $113k | 99.85¢ | $6k |

- **Publication delay:** the median per station ran from 0.5 minutes (Jeddah) to 16 minutes (Ankara, Mexico City).
  It was about 3-4 minutes at US airports and 5-6 minutes in China and Japan.
- **Reading:** the race is over before the public feed publishes the report. Takers paid 95¢ on average up to
  publication. One minute after it, NO already traded at 99.8-99.9¢. After the first minute, only about $33k of NO
  was bought at ≤ 99.7¢ in 27 days.
  - Even with no cap a bucket, half of that at 0.3% would make about $49, or +5.4% a month. That needs the whole bank
    on a few large trades, and the stress would halve it.
- **Who wins the race:** traders with sources faster than aviationweather.gov, or who buy on rising temperatures
  before the report. The lab cannot record when such sources publish, so it cannot replay or run that race honestly.

## Integrity notes
- **Protocol hash:** `PROTOCOL.md` sha256 `772cbe8a3b130eb245ef4bbe6da40931a42dc82beed1dde5956f51ed3adaa27b`, logged
  by every phase in `protocol-hashes.jsonl`: list 05:25:11, metar 05:25:32, tapes 05:30:05 and sim 05:39:13 UTC.
- **Header time:** the protocol's header says it was written "between about 05:40 and 06:10 UTC". That is a
  misestimate: it was finished before 05:25:11, when the first phase logged its hash. The file stays unedited so the
  hash still matches.
- **Probes** (`probe.py`, `probe2.py`) read field meanings, publication delays at three stations, resolution sources
  and history depth. They read no price and no outcome.
- **Overlap:** 21 of the 27 dates fall inside #27's window. Gate 5, on the 6 fresh dates, failed the same way
  (+0.69% against +0.57% on the seen dates).
