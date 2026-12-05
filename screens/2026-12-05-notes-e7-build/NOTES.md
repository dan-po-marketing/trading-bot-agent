# Notes: building E7 (late-game leader), 2026-12-05

The director's reads for lead directive 5 (`reports/lead-20261205.md`). No rule was replayed. The probes did not read
any book price, size, last-trade price, settled price or outcome. `power.py` reads no data.

## probe_format.py (work/format.json): the game record's shape
- **Snapshots:** 577 snapshots, 2026-12-04 20:55 to 2026-12-05 06:31 UTC. Every gap between snapshots was 60 seconds.
  - `ts − slot` was 8 s at the median and 14 s at most; `ts − state_ts` was −2 to +1 s.
  - At most 24 games were recorded in one minute.
- **Games:** 253 games known (122 cbb, 42 nba, 39 nhl, 31 nfl, 19 cfb); 31 were done by 06:31 UTC.
  - All 253 have the fee schedule `{"exponent": 1, "rate": 0.05, "rebateRate": 0.15, "takerOnly": true}` with fees
    enabled.
  - The tick size was 0.01 on 214 games and 0.001 on 39.
- **Rows:** 1,207 rows have 11 fields, the ones from 03:10 UTC on that carry `state_upd`; 4,072 rows have 10.
- **State fields:**
  - `period` values: `Q1`-`Q4`, `End Q1`-`End Q4`, `H1`, `H2`, `HT`, `End H1`, `End H2`, `OT`, `End OT`, `P1`-`P3`,
    `End P1`, `End P2`, `NS`, `FT`, `VFT`, null.
  - `elapsed` was `MM:SS`, empty, or null; no other shape appeared.
  - `live` and `ended` were booleans or null.
- **State age** (`state_ts − state_upd`, live rows after the fix): median 22-36 s and 90th percentile 96-97 s by
  league; every one was ≤ 120 s.
- **Books:** 10 bid and 10 ask levels in 3,311 rows; one-sided books were common (0 bids in 564 rows, 0 asks in 261).
  Only 2 rows had no book.
- **Games that reached the rule's state** (live, last regulation period or OT, clock ≤ 5:00, fresh state, not tied):
  10 games, all after 03:10 UTC. Before 03:10 rows carry no `state_upd`, so the rule cannot use them.

## probe_ends.py (work/ends.json): the last rows before each game's end
- **The clock counts down** within a period (`elapsed` is the time left).
- **Before the 03:10 fix**, stale reads made the clock jump back often. After it, NBA, NHL and college basketball
  clocks ran down cleanly. College football clocks still jumped back at times (00:02 → 01:12).
- **How a game ends in the record:**
  - basketball and hockey usually show `End Q4` / `End H2` with `live` true for a minute or more, then `FT` with
    `live` false and `ended` true;
  - college football can show `Q4` with `ended` true.
- **The last minute** is shown as `MM:SS` (`00:34`, `00:05`), not tenths, so the rule's clock test works to the end.

## probe_gamma.py (work/gamma.json): result routes, 8 finished games (2 nba, 2 nhl, 2 cfb, 2 cbb)
- Gamma `/markets?slug=<slug>` answered **nothing** for a closed market. With `closed=true` it answered one market,
  with `conditionId`, `closedTime`, `umaResolutionStatus` "resolved" and `automaticallyResolved` true.
  - Its `clobTokenIds` and `outcomes` equalled the record's `t0`, `t1` and outcomes.
- CLOB `/markets/<conditionId>` answered `closed` true and tokens with `token_id`, `outcome`, `price` and `winner`,
  with ids equal to the record's.
- `closedTime − ended_seen`: 911, 911, 975, 1,003, 1,379 and 1,656 s for six games, and 7,207 and 10,499 s for two
  college basketball games. So a result is published 15-28 minutes after the record sees the end, sometimes 2-3 hours.

## power.py (work/power.json): pass chances by simulation, no data
20,000 stages a cell, 28 days, $100 positions, fee 0.05 × p(1 − p). A stage passes when all three hold: money (net ≥
$186.67), luck (min(t, binomial z) ≥ 2.0) and one-bet. At a flat 97.5¢, break-even is a loss rate of 2.378%.

| True loss rate | 4 fills a day | 8 a day | 12 a day | 16 a day |
|---|---|---|---|---|
| 0% | 0% | 100% | 100% | 100% |
| 0.5% | 0% | 32% | 76% | 92% |
| 1.0% | 0% | 10% | 34% | 53% |
| 1.5% | 0% | 3% | 12% | 20% |
| 2.0% | 0% | 1% | 4% | 5% |

**The ordinary t alone** would pass 100% of 0%-loss stages at 4 a day, 33% of 1%-loss stages at 4 a day, and 61% of
1%-loss stages at 8 a day.

**Fills spread evenly over 95-98¢** (mean 96.5¢) give 58% at 0% loss and 4 a day, 59% at 1% loss and 8 a day, and 75%
at 1% loss and 12 a day.
