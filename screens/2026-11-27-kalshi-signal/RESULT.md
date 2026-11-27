# Result: screen 2026-11-27, Kalshi's price as a signal for Polymarket's heavy favourites (family G, S = 22)

**Verdict: VOID** by the protocol's rule: 14 primary positions against the 150 required. Scored once, at 10:59 UTC
(`sim`, `results.json`).

## Order of work
- **Probes first** (`probe.py`, `probe2.py`, `probe3.py`, 09:54-10:06 file times). They read field names, coverage,
  live books and team names only.
- **Protocol:** `PROTOCOL.md`, sha256 `dff58cda…74f37a31`. Every phase logged it, from `plist` (10:12:02) to `sim`
  (10:59:08).
  - Its header says it was written "between about 10:20 and 10:45 UTC". That is a misestimate: the file was finished
    at 10:09 (file time), before the first phase. It is left unedited so the hash still matches.
- **Kalshi downloads:** the candle route answered HTTP 429 to about 13% of requests at about 4.6 a second. Failed
  requests were retried by three reruns of `kcand`. In the end 7,269 quote sets were fetched and 9 failed three times
  (9 of 3,639 games).
- **`explore.py`** was written after the verdict. Its two checks below are information only.

## Data
- **Matched games:** 3,639 of 4,120 Kalshi games (`matching.json`): NBA 321, NHL 380, NFL 116, college football 789,
  men's college basketball 1,021, women's 1,012. 3,407 matched on both team names and 232 on one ("weak").
- **Completeness:**
  - Polymarket histories: 3,639 of 3,639.
  - Full tapes: 3,639 of 3,639 (2,715 of them one page).
  - Kalshi quotes: all but 9 games (0.25%, under the 10% void line).

## The rule's result
| | Positions | Won | Mean price | Net a dollar | t (date / game) | A month on $1,000 |
|---|---|---|---|---|---|---|
| Signal, primary | 14 | 14 | 87.3¢ | +14.7% | 13.6 / 11.4 | +1.02% (+0.70% without the best date) |
| Signal, stress | 14 | 14 | 87.8¢ | +14.0% | 13.2 / 11.0 | +0.98% |
| Same bid, no gap condition (control) | 65 | 91.5% | 89.2¢ | +2.7% | 0.71 | +0.46% |

- **The 14 positions:**
  - 10 women's college basketball, 3 men's, 1 college football.
  - $138.6 staked, +$19.36.
  - The t values come from 14 positions that all won (sd 0.047 a dollar). They are not evidence of anything.
  - For the same reason, `power_42d` (1.0) is meaningless.
- **Fill rate:**
  - The signal rule placed 1,074 one-hour bids at Kalshi's bid − 1¢. 14 filled (1.3%).
  - The control placed 14,013 bids, and 65 filled.
- **Gates:**
  - luck held (min t 11.37), but only on 14 positions;
  - stress held;
  - money failed (+1.02% a month < 5%);
  - not one bet failed (+0.70% < 2.5%);
  - the control was beaten.
  - None of this matters, because the screen is void.

## What the information lines show (pre-registered, never gates)
- **Signals:** 395 games signalled at least once: Polymarket's midpoint at least 2¢ under Kalshi's bid, with a
  heavy favourite on Kalshi. The mean gap was 7.2¢.
- **Returns at the first signal:**

| Price used | Net a dollar | t (date) | n |
|---|---|---|---|
| Polymarket's midpoint | +13.4% | 8.72 | 395 |
| Kalshi's mid | +3.0% | 2.13 | 395 |
| Kalshi's bid | +4.4% | 3.07 | 395 |
| Polymarket midpoint + 2¢ + fee (a taker proxy) | +10.0% | 6.72 | 395 |
| Band games that never signalled, at Polymarket's midpoint | +0.6% | 0.42 | 486 |

- **So Kalshi's price picks the games whose Polymarket midpoint is far too low.** The favourite won 94.9% against a
  midpoint of 83.8¢ and a Kalshi bid of 91.0¢.
- **Whether anyone could buy at those prices is a different question,** and the checks below say no.

## Exploratory checks (written after the verdict; information only)
**History (`explore.py hist`):**
- **Leagues:** the 395 first signals were all college games (men's basketball 167, women's 225, football 3). None
  came from the NBA, NHL or NFL.
- **No trading:** only 15 of the 395 games traded at all on Polymarket in the hour after the signal. No game had a
  sale of the favourite in the hour before.
- **When it did trade:** the mean price was 2.5¢ above Polymarket's midpoint and 2¢ under Kalshi's bid (n 15).
- **What that means:** the cheap midpoints were quotes in wide books nobody traded in.

**Live, 11:00 UTC (`explore.py live`):**
- **Coverage:** 353 matched open games starting in more than 2 hours, 55 of them with a heavy favourite on Kalshi.
- **Polymarket's best ask against Kalshi's bid:**
  - at or below it in 2 of 54 books (one book had no ask);
  - 1¢ or more below it in none;
  - median +3¢ (p10 +1¢, p90 +8¢).
- **What a buyer pays:** a taker on Polymarket pays more than Kalshi's bid.

## Reading
- **Kalshi prices these college games far better than Polymarket's quoted midpoints.** At Kalshi's bid the favourites
  were themselves slightly cheap.
- **The gap is not money on Polymarket.**
  - The cheap side of a wide, inactive book has no sellers there: a bid 1¢ under Kalshi's bid was filled by a real
    trade in 1.3% of hours.
  - Where an ask exists, it sits above Kalshi's bid.
- **Classes:**
  - Pre-registered for a void screen: `no_answer` for the strategy row.
  - For the family, the evidence reads as costs: a signal at the midpoint that the spread erases.
- **The locked pair stays closed by venue,** since Kalshi is US-only.
- **Revive only if** Polymarket's live asks on heavy favourites sit at least 1¢ under Kalshi's bid often enough to
  fill a forward stage. On 11-27 that held in 0 of 54 books.
