# Result: screen 2026-11-25, replication of #28 on unseen games (family E)

**Verdict: FAIL (dev-dead) on all four gates.** Scored once (`screen.py sim`), 2026-11-25 about 06:42 UTC.
Strategy #29 in `knowledge/strategies.md`.

## Run
- **Protocol:** `PROTOCOL.md`, sha256 043ec0ffb716c9960a6bf19855f574491ec17b1b3220200bd1068e8dcc7aa1f5, logged at
  the start of every phase (`list`, `hist`, `tapes` from 05:53 UTC, their restarts, and `sim`;
  `results.json` → `_protocol_hashes`). The file was not edited after the first phase started.
- **Probe before the protocol** (`probe.py`): July games only (before the window). It found 1-minute midpoints, whole
  taker tapes, fee rate 0.05, and MLB and pickleball events whose `endDate` lies 7-8 days after the start. That is
  why the listing reaches 10 days past the window. No outcome was read.
- **Universe:** end dates 08-01..11-19 listed (111 days). 75,046 games entered the replay. Skipped: 9,533 outside the
  window, 6,858 used by screen #16, 380 unresolved, 113 without a moneyline market, 52 of another shape, 6 with a
  missing or inconsistent start.
- **Data:** 98,840 midpoint histories (0 failed) and 35,293 taker tapes (all complete, 0 errors). The three download
  phases ran side by side for about 48 minutes. With the Data API at 18 requests a second, no tape failed after
  the lab's retries (retried 429s, if any, were not logged).
- **Not VOID:** no tape missing, no history missing.

## Result (`results.json`)
| | Positions | Won | Mean price | Net a dollar | t (date / game) |
|---|---|---|---|---|---|
| Primary | 3,065 | 92.4% | 92.7¢ | **−0.69%** | **−1.55 / −1.36** |
| Stress (+1¢, fee 0.05) | 3,065 | | | −1.71% | −3.88 (date) |
| At the bare midpoint, no fee (information) | 3,065 | | 90.7¢ | +2.13% | 4.54 (date) |
| Pooled with #28 (information) | 3,465 | | | −0.45% | −1.07 / −0.98 |

- **Bank** ($10 a position, $1,000): −$211.98 over 100 days, **−6.4% a month** (−7.1% without the best date,
  11-01). Peak open money $873; the bank never bound.
- **Gate:** 1 (t ≥ 2.30) failed, 2 (stress > 0) failed, 3 (beats cash) failed, 4 (money) failed.
- **Power:** 3,065 positions, twice the 1,500 planned. The standard error was about 0.45% by date, so an edge of
  +1% a dollar would have shown at t ≈ 2.2.

## Cuts (information; about 30 were reported, none is a basis for a rule)
- **Months:** August −1.2% (n 1,031), September −0.6% (958), October −0.4% (830), November 1-8 +0.2% (246).
- **Halves:** −0.69% and −0.69%.
- **Leagues:** ATP −1.5% (292), ITF −0.3% (279), CS2 −4.3% (218, t −2.28), college football −0.9% (177), WTA +1.5%
  (174), LoL +0.3% (143), college basketball +1.1% (54), all others pooled −0.65% (1,598).
- **Bands:** 90-93¢ −0.8% (1,659), 93-96¢ −1.3% (963), 96-98¢ +1.0% (443, t 1.47).
- **Shape:** two-outcome −1.2% (1,788), soccer three-way +0.06% (1,277).

## What it says
- **The bias is real, but a taker cannot keep it.** At the midpoint, heavy favourites won 92.4% against 90.7¢, so they
  were cheap by about 2¢ (t 4.54), as in #28 (t 3.16). The evidenced ask sat 2.1¢ above the midpoint, and the taker
  fee adds about 0.3¢ a share. That turns +2.1% into −0.7% a dollar.
- **#28's +1.34% did not replicate.** On ten times the dates, the same rule lost. Pooled, the two screens show −0.45%
  a dollar (t −1.07).
- **The ask evidence is conservative** (a size-weighted taker price from up to an hour before). Even if a live best
  ask sat only 1¢ above the midpoint, the same arithmetic leaves about +0.5% a dollar (92.4 won against 92.0¢ paid
  with the fee). A 42-day forward stage could not confirm that.
- **For family K:** this premium is what a maker buying favourites below the midpoint would need to keep. #20 (the
  same side as a maker on Kalshi) lost it to adverse selection.
