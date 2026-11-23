# Result: screen 2026-11-23, resting NO bids on weather long shots (family K): FAIL, dev-dead

Scored once, on 2026-11-23 at 16:33 UTC (`screen.py sim` → `results.json`). The design and gate are in `PROTOCOL.md`,
which is unchanged.
- **The protocol came before the data.** Its sha256 `10aad193…507f6e` was logged at the start of every phase
  (`results.json`, `_protocol_hashes`). The first entry is the `list` phase at 15:43:17 UTC, before any download.
- **A wrong time in the protocol.** It says "written at about 16:00 UTC". That was a wrong estimate: it was written
  before 15:43. It stays unedited, so that its hash still matches.
- **How it reached git.** The director role cannot run `git commit`, so the protocol reached git with the tick's
  commit after this run, the same way as earlier director screens.

## Run log
- **list** (15:43 UTC): 49 events a day for every end day. 3,969 city-days were in the window. 62 were skipped for a
  city outside the 49-zone list.
- **hist** (15:43-16:05 UTC, two passes): midpoints over every bucket's order window, with no errors.
- **tapes** (three passes):
  - 11,386 ever-eligible buckets, each with both tapes, and every tape complete.
  - The first pass ran at 40/s, above Data API v2's published `/v2/trades` limit of 300 per 10 s. It drew 168 HTTP
    429s. The second pass ran at 25/s and drew 74; the third, at 12/s, drew none.
  - Failed tapes were never cached, so the missing tapes were refetched. No transaction was dropped for a missing
    taker row.
- **sim:** scored once.
- **Code changes after the first download (15:43 UTC):** only the Data API rate cap in `screen.py` (40/s, then 25/s,
  then 12/s) and its comment. The replay logic, fill rule, control and gate were all written before 15:43.
  `PROTOCOL.md`'s file time on the runner is 15:39.

## Numbers (`results.json`)
| | Positions | City-days | NO won | NO price paid | Net per $ | t (event) | t (date) |
|---|---|---|---|---|---|---|---|
| Maker, primary | 7,140 | 3,757 | 91.18% | 91.31¢ | **−0.17%** | −0.47 | −0.44 |
| Maker, stress | 6,638 | 3,688 | 90.87% | 91.55¢ | −0.76% | −2.07 | −1.96 |
| Control: taker, primary | 9,818 | 3,956 | 93.21% | 94.21¢ (midpoint 92.21¢) | −1.12% | −4.38 | −4.03 |
| Control: taker, stress | 9,818 | 3,956 | 93.21% | 95.20¢ | −2.33% | −9.25 | −8.53 |

**Gate:**
1. Primary positive with t ≥ 2.19: **no** (t −0.47).
2. Stress positive: **no**.
3. Beats the control: yes, by about 1% a dollar.

**Verdict: FAIL.**

**Where the premium went (adverse selection).**
- NO bought at the midpoint of each bucket's first order hour:
  - buckets that later filled: **+0.04% (t 0.1)**, 7,140 buckets;
  - buckets that never filled: **+2.83% (t 8.7)**, 3,666 buckets.
- At the fill hour's own midpoint, the filled NO lost 0.95% a dollar. The maker's quote, 0.73¢ above the midpoint on
  average, won back most of that, but not all.
- The long-shot premium is real: across all eligible buckets, NO won 93.2% at a 92.2¢ midpoint, the same +1¢ as #19.
  But it sits on buckets whose price drifts down, which nobody buys. An order rests there and never fills.
  Fills come when buyers push a long shot up, and those buckets come in more often.

**Cuts** (maker, primary; for the record only, none is a basis for a rule):
- by price band: 3-6¢ +0.13% (n 2,737), 6-10¢ −0.50% (n 1,997), 10-15¢ −0.22% (n 2,406);
- by unit: °C −0.05%, °F −0.53%;
- by half: first −0.45%, second +0.13%.
- No cut reaches |t| 1.

**Bank view** (information only):
- 88 fills a day at $10, with a peak of $2,809 open;
- −$199 over 81 days, which is −7.4% a month on $1,000;
- 66% of ordered buckets filled at some hour, and 12% of order-hours filled.

## What it means for the map
- **K (liquidity provision):** a second maker screen is dead.
  - The first was Kalshi sports favourites (#20). This one is the most retail-heavy Polymarket category, with a
    measured premium.
  - Both times the trade-through fills came exactly when the price moved against the order.
  - What is left in K is Polymarket's liquidity rewards. They are paid for quotes sampled every minute, which a lab
    that ticks every 2-10 hours cannot simulate or run honestly.
- **E (weather long shots as a taker):** the control repeats #19 on a window almost twice as long: +1¢ at the
  midpoint, −1.1% a dollar after a 2¢ half-spread.
