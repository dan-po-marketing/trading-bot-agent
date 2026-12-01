# Screen 28 result (2026-12-01 00:05 UTC): FAIL, dev-dead (strategies #44)

Protocol `PROTOCOL.md` (sha256 `399cb169…d3ac85`), logged unchanged at every phase in `protocol-hashes.jsonl` (the
role cannot commit). Full numbers in `results.json`; one row per position in `units.json.gz`.

## Disclosed deviation (route only, before any price met an outcome)
The protocol named the per-series listing route. Kalshi answered it at about 4 requests a second (HTTP 429 above), so
15,000 mostly empty series would have taken about an hour. After 1,500 series (nothing printed), the screen switched to
the exchange-wide listing (`status=settled&mve_filter=exclude`, 6-hour slices of close time), which returns the same
markets of every series; the category filter, window and rules are unchanged. The per-series files were not used.

## Data
- 551,936 candidate markets (rule 1) in 60,539 events and 1,498 series; expected expirations 11-06..11-27; decision
  dates 11-05..11-27 (23). Sports 528,843, Economics 11,930, Climate and Weather 7,069, Entertainment 1,831, Science and
  Technology 1,448, Politics 728, Mentions 60, Elections 27.
- 5,520 batch candle requests, 0 missing. No quote by T: 16,981; one-sided or spread > 5¢: 341,488; outside the band:
  139,029. **Eligible: 54,438 positions** in 16,644 events (median 2,168 a day).

## Verdict
| Gate | Value | Bar | |
|---|---|---|---|
| 1 luck (unconstrained book, t by date) | −10.52 | ≥ 2.58 | fail |
| 2 stress (bank) | −$806.17 | > 0 | fail |
| 3 money (bank) | −74.8% a month | ≥ +5% | fail |
| 4 not one bet (bank, without best date / series / event) | −80.3% / −77.2% / −75.4% a month | ≥ +2.5% | fail |
| 5 beats cash (book per dollar) | −2.09% | > 0 | fail |

- **Book:** NO won 91.1% at a 92.5¢ mean ask: −2.09% a dollar (t −10.5 by date, −12.6 by event); stress −3.11%.
- **Bank:** 5,107 positions, −$565.43 in 23 days; per-date Sharpe −0.88. Registration test: not met (−5.7).

## Information
- **At the midpoint, no fee:** +0.12% a dollar (t 0.58). Cheap YES contracts were priced fairly at the midpoint; the
  taker's half-spread and fee (about 2.2 cents a dollar) are the whole loss. There was no YES premium to collect.
- **Mirror (YES at its ask, same markets):** −20.8% a dollar (t −6.7): both sides lose their costs.
- **Sports** −2.15% (52,962; props, spreads, totals and goals dominate; game-winner series −1.24%, n 2,048);
  **everything else** +0.03% (1,476; Economics +0.96% n 688, Weather −1.35% n 524, Politics +0.92% n 169).
- **By spread:** 1¢ −0.81%, 2-3¢ −1.74%, 4-5¢ −3.09%. **By band:** 85-90¢ −2.58%, 90-95¢ −2.13%, 95-98¢ −1.75%.
- **One position per event** (lowest NO ask): −2.02% (t −6.3).
- Every top series was negative (NHL goals −2.8%, NFL receiving yards −2.7%, NBA spreads −6.0%).
