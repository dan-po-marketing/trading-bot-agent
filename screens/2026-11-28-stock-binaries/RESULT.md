# Screen 25 result: FAIL (dev-dead, strategies #41)

Protocol `PROTOCOL.md`, sha256 `f4b1e9d3…a65ee`, logged unchanged at every phase (`protocol-hashes.jsonl`: perps and
poly at about 21:00 UTC, sim after them). Outcomes were first read in the `sim` phase. Bar t ≥ 2.54 (S = 25).

## Order of work
1. `probe.py`, `probe2.py` (coverage only: counts, rules text, listing times, trade counts by session; no price,
   midpoint or outcome). `probe2.py` saved the market listing used by the screen (`work/list-probe2.json.gz`, no prices).
2. `PROTOCOL.md` written, then `screen.py perps` and `screen.py poly` (data), then `screen.py sim` (outcomes, verdict).
3. `explore.py`, after the verdict: exploratory only (below).

## Data
- 2,466 markets in the 17-ticker universe (target days 2026-04-01..11-27); 2,219 eligible (σ and at least one decision
  time with a perp price and a midpoint); 165 target days, 7.92 months; all taker tapes complete; 0 unresolved among
  the positions. Binance 1m archives for all 17 perps with no missing file in the window (TTWO's June file is before its
  listing).

## Result (main rule: θ = 8¢, evidenced ask, $25 a position, $1,000 bank)
| | Value | Gate |
|---|---|---|
| Positions / dates | 186 / 100 | void needs < 100 / < 40: not void |
| Won | 108 of 186 at a mean entry of 48.1¢ (model 59.4%) | |
| Net a dollar | +25.2% (stress +21.8%) | |
| t by date | **2.38** (by position 2.49; stress 2.15) | luck ≥ 2.54: **FAIL** |
| Bank | +$1,169.91 = **+14.8% a month** (stress +12.8%) | money ≥ 5%: pass; stress > 0: pass |
| Without the best date (08-05) | +12.2% a month | ≥ 2.5%: pass |
| Without the best ticker (SPY) | +11.8% a month | ≥ 2.5%: pass |

**Verdict: FAIL** on the luck gate alone.

## Information (pre-registered, no gate)
- **The model beat the midpoint:** Brier 0.2270 against 0.2320 at 15,989 decision times (log score −0.645 against
  −0.655); the daily mean gain had t 3.54 by date. Polymarket's stock binaries lag the 24/7 perps while the exchange is
  shut.
- **Thresholds:** θ 5¢: 407 positions, +14.0% a dollar (t 2.07); θ 12¢: 54, +11.8% (t 0.55); θ 20¢: 8, +79.7% (t 1.41).
- **At the midpoint + 1¢ without trade evidence:** 836 positions, +32.2% a dollar (t 5.42 by date), +84.9% a month.
  Not executable as evidenced; it shows where the gap sits.
- **By decision hour (ET):** 09:00 +61.7% a dollar (53), 01:00 +27.6% (32), 17:00 +11.1% (19), 21:00 +9.0% (41),
  05:00 −1.3% (41).
- **By kind:** ETFs (SPY, QQQ, EWY) +29.2% (54), single stocks +23.5% (132).
- **Evidence:** the median taker buy that set an entry's ask was **$6.68**, smaller than the $25 stake. Capacity at the
  evidenced ask is small.

## Exploratory, after the verdict (`explore.py`, `explore.json`; never a basis for a bar)
- **The taker rule faded:** April-August +36.5% a dollar (136 positions), September-November −5.7% (50); Welch z 2.13.
  By month: Apr +43%, May +2%, Jun +41%, Jul +35%, Aug +50%, Sep −8%, Oct −17%, Nov +9.5%.
- **The midpoint gap did not fade:** the midpoint + 1¢ version made +58%, +12% and +33% a dollar in September,
  October and November (84, 95 and 100 positions). The model's Brier gain was positive in every month (November
  t 1.98, October 0.16).
- **Fewer evidenced asks:** the share of decision times with a taker buy in the previous hour fell from 36% (April) to
  17.5% (November).
- **ETFs carry the clearest lag:** Brier gain 12.3 (×1,000) with t 4.3, against 2.5 (t 2.1) for single stocks. Hours
  21:00 and 09:00 ET are the strongest (t 3.6 and 3.3).
- **Reading:** the gap sits at the quoted midpoint, and since September takers paying the evidenced ask no longer
  captured it. The same pattern as screens 28-29, 32 and 38: an edge at the midpoint, smaller or none at the price a
  taker pays.

## Disclosures
- The protocol's sentence on Eastern time names only the November switch. The code also applies the March 8 switch
  (2026-03-08 07:00 UTC) and the Presidents' Day holiday (02-16). Both touch only the 16:00 ET closes in February and
  early March that feed σ for April targets. Each is a calendar fact, not a parameter.
- `probe2.py` read market listings and taker-trade counts by session before the protocol; no price was printed.

## Forward power (for the revive)
- At θ 8¢, about 1.1 positions a target day; a 42-day stage would hold about 33. At a per-position sd of about 1.4 a
  dollar, 80% power at t 2 would need an edge of about 70% a dollar. Even a pass here could not be confirmed forward.
- A design with entries near the midpoint (a maker bid at the midpoint, filled by trade-through), over all of
  Polymarket's daily stock and index markets, could hold 3 or more units a day; it is the natural next screen.
