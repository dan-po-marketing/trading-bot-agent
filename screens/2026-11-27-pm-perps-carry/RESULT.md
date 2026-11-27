# Result: screen 2026-11-27, Polymarket Perps against Binance

Protocol `PROTOCOL.md`, sha256 `dae881bc…2351cbc`, logged by every phase (`protocol-hashes.jsonl`: list, pm x2, bn,
sim x2). Scored with `screen.py sim`; numbers from `results.json` (`summarize.py` prints its information fields).

**Disclosure.** The first `sim` run crashed in rule A's first pass, before any result was computed or printed: a
mark lookup returned nothing for a thin instrument (no candle within 72 hours). I lengthened the look-back to 30
days and fell back to the leg's entry price, which is the protocol's "latest earlier close", then reran once. Before
the crash it had printed only the unit check, the identity check and the estimator check, the same as below.

## Data
- 83 pairs mapped (40 coins, 38 stocks, 3 index-like, gold, silver); 81 passed identity (SNDK failed: an 8-for-1
  split between the venues' prices; PRL: a different token).
- PM funding: one row an hour, complete (0 held hours without a PM settlement). The median crypto hourly rate was
  1.25e-5 (0.01% per 8 h / 8), so no rescaling applied.
- BN: archives Aug-Oct; 7,569 November settlements estimated from premium-index hours. On 2,534 October
  settlements the estimator missed the archive by 0.10% a year on average.
- Stocks traded on PM in only about 70-75% of hours, so the 90%-of-hours rule left mostly coins in rule A.

## A: funding carry (S = 20, bar t >= 2.45) — FAIL (dev-dead)

| | Days | Positions | Net | A month on $1,000 | t (by week) | Weekly Sharpe |
|---|---|---|---|---|---|---|
| Primary | 109 | 43 | +$17.18 | +0.48% | 0.61 (daily 0.45) | 0.15 |
| Stress | 109 | 43 | -$50.73 | -1.42% | -1.53 | |

- Without the best pair (ARB, +$10.57): +0.18% a month. Second half (from 10-02): +$25.08. Months: Aug -$15.08,
  Sep +$10.80, Oct +$17.85, Nov (to 11-24) +$3.61. Aug-Oct only (archived BN funding): +0.49% a month.
- By category: coins +$12.53, stocks +$4.76, gold -$0.10. No liquidation.
- Gates: luck no, stress no, money no, not-one-bet no, stability yes. Power for registration: no (0.15 < 1.16).
- Information: over 2,452 eligible pair-days the trailing 7-day spread averaged 10.6% a year in absolute value, and
  11% of pair-days reached 25%. The spreads that triggered entries did not last: the book collected little more
  than its round-trip costs.

## B: weekend convergence (S = 21, bar t >= 2.47) — VOID
- 4 weekends with a position, against the 10 required.
- Information only: at Sunday 19:00 UTC the two venues' prices of the same stock differed by 0.12% on average over
  267 name-weekends with trades on both. Only 4 gaps reached 0.6%, all on thin names (UNITREE 3, SKHYNIX 1), and
  all 4 lost (-$21.94 in all).
- The venues stay aligned through the weekend, so a convergence trade has nothing to collect after costs (0.4% a
  round trip).
