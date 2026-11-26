# Result: screen 2026-11-26, resting bids on heavy sports favourites (family K)

**Verdict: FAIL (dev-dead), on gates 1 (luck) and 2 (stress).** Scored once (`screen.py sim`), 2026-11-26 about
01:29 UTC. Strategy #32 in `knowledge/strategies.md`.

## Run
- **Protocol:** `PROTOCOL.md`, sha256 b66c333af7bf8e2abb8f87ec81606d632ef8a1fc28a65679aaf57b3832c0a827. Every phase
  logged it at its start (`protocol-hashes.jsonl`: `list`, `hist` and `tapes` from 00:59 UTC, their restarts, and
  `sim`). The file was not edited after the first phase started.
- **Correction:** the protocol's header says it was written "about 01:10 UTC". That time was a misestimate. The file
  existed, with the hash above, when the first phase logged it at 00:59:53 UTC, before any download. It was left
  unedited so that the hash still proves the order.
- **Universe:** end dates 10-01..12-03 listed. 45,379 games started in the window (10-01..11-23). Skipped: 7,474
  outside the window, 284 unresolved, 56 without a moneyline market, 32 of another shape, 4 with a missing or
  inconsistent start.
- **Data:** 58,938 midpoint histories (0 failed) and 3,643 full tapes (all complete, 0 errors). 90% of the tapes were
  one page. The three download phases ran side by side for about 28 minutes.
- **Not VOID:** 1,336 positions (at least 500 needed); no tape or history missing.

## Result (`results.json`)
| | Positions | Won | Mean price | Net a dollar | t (date / game) |
|---|---|---|---|---|---|
| Primary (maker, no fee) | 1,336 | 92.5% | 91.4¢ | **+1.21%** | **1.63 / 1.56** |
| Stress (fills ≥ 1¢ beyond, +0.5¢) | 936 | 91.3% | 91.7¢ | **−0.42%** | −0.41 / −0.43 |

- **Bank** ($10 a position, $1,000): +$142.72 over 54 days, **+7.9% a month** (+6.1% without the best date,
  11-07). Peak open money $368; the bank never bound. At stress: −2.4% a month.
- **Gate:** 1 (t ≥ 2.35) failed, 2 (stress > 0) failed, 3 (beats cash) held, 4 (money) held.
- **Supply:** 3,206 games had an eligible favourite; 37,418 hourly bids were placed, and 1,336 games filled (42%),
  about 25 a day.

## Information (not in the gate)
| On the 3,206 eligible games, at their first eligible hour | n | Net a dollar | t (date) |
|---|---|---|---|
| Unselected, at the bare midpoint, no fee | 3,206 | +2.79% | 5.57 |
| Taker baseline (midpoint + 2¢, plus the market's fee) | 3,206 | +0.24% | 0.50 |
| Games that later filled, at that midpoint | 1,336 | +1.49% | 1.98 |
| Games that never filled, at that midpoint | 1,870 | +3.71% | 6.39 |

## Cuts (information; none is a basis for a rule)
- **Halves:** start before 10-28 +0.25% (n 606); after +2.0% (n 730, t 2.21).
- **Bands (bid):** 87-90¢ −0.15% (452), 90-93¢ +2.1% (450), 93-97¢ +1.7% (434).
- **Hours before the start:** 2-8 h +0.5% (553), 8-20 h +1.5% (571), 20-26 h +2.1% (212).
- **Shape:** two-outcome +1.7% (781), soccer three-way +0.5% (555).
- **Leagues:** ATP +2.3% (155), college basketball +1.4% (112), CS2 +4.1% (107), WTA +0.9% (63), Dota 2 −1.4% (48),
  college football −2.9% (45), all others pooled +0.6% (698).

## What it says
- **The premium is real, for the third time.** Heavy favourites bought at the bare midpoint made +2.8% a dollar
  (t 5.57) on these 3,206 games, after +2.1% in #29 and +4.6% in #28.
- **A maker keeps about 1% of it.** The bid made +1.2% a dollar against +0.2% for a taker on the same games. That is
  not enough for the luck bar, and it turns negative when fills need a trade 1¢ through the bid.
- **Adverse selection took most of the rest, as in #20 and #26.** At the first eligible midpoint, games that never
  filled made +3.7% a dollar; games that filled made +1.5%. Sellers of a favourite are better informed than the
  average price.
- **A forward stage could not confirm +1.2%.** The date se here was about 0.74% on 1,336 fills over 54 days. A 42-day
  stage (about 1,040 fills) would have a se of about 0.84%, so +1.2% gives t ≈ 1.4: about 30% power. 80% power needs
  about +2.4% a dollar.
