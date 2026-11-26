# Screen S = 18 (family L, #25's revive): FAIL

Scored once, 2026-11-26 at 16:37 UTC (`screen.py score`, `results.json`). Protocol sha256 `5b822459…f36f351`, logged
at the start of every phase (`protocol-hashes.jsonl`, 15:36:40 to 16:41:13). The selection (`selection.json`, sha256
`a86a1ee7…214d5`) was logged at 16:17:14 UTC, before the first test-window request (phase `trecords`, started
16:17:22).

**Storage rerun, 16:41 UTC.** The first score wrote the units as 22 MB of plain JSONL with condition ids, too large to
commit. `score` was rerun only to write them as `units.json.gz` (1.5 MB: a header row, then one row per scored test
signal, without the condition id) instead of the protocol's `units.jsonl`.
- `results.json` was byte-identical before and after (sha256 `f382807a…d51a2`, `hashes.py`; logged as phase "results").
- No input changed: the rerun read the same downloads.

## Data
- **Pool:** 54,881 closed markets with ≥ $20k volume ending 08-01..09-30; 33,131 after dropping crypto "Up or Down"
  series; 1,500 sampled; their taker tapes showed 54,298 wallets, 17,138 in ≥ 3 sampled markets; the pool is the
  2,000 with the most.
- **Formation:** 2,000 wallet records; 1,744 not automated; 48,939 markets' facts; 68,954 one-minute windows;
  1,723 wallets eligible (≥ 20 scored buys).
- **Test:** 100 wallets' buys 10-01..11-15 (39 followed and 35 control wallets traded); 23,664 markets' facts; 35,847
  windows; 422 tokens marked at the cutoff. No request failed in any phase.

## Selection (formation, in-sample)
- The average eligible wallet, followed 2 minutes later, made −2.75% a dollar.
- The 50 followed wallets made +32.5% a dollar on average in formation (t 1.63-2.94 each). The control wallets made
  −4.3%.
- The best t among 1,723 wallets was 2.94, about what the largest of 1,723 draws of pure noise would show.

## Test (10-01..11-15, cutoff 11-25)
| | Signals | Events | Wallets | Mean a dollar | t (by event) |
|---|---|---|---|---|---|
| Followed, primary (2 min, 1¢) | 14,299 | 8,523 | 39 | −3.13% | −3.76 |
| Followed, stress (5 min, 2¢) | 13,873 | 8,323 | 39 | −5.60% | −6.81 |
| Control, primary | 19,926 | 12,157 | 35 | −2.90% | −3.31 |

- Followed minus control: −0.23% a dollar (Welch t 0.08 on event means).
- Without the best event: −3.26% a dollar.
- **Bank** ($1,000, $10 a signal): 2,194 positions taken, 12,105 skipped for lack of cash; −$931.66, that is
  −50.8% a month.
- Signals without a price: 2.85% (263 markets without facts, 162 without an entry midpoint).

## Gates
| Gate | Needed | Result | |
|---|---|---|---|
| 1. Luck | t ≥ 2.40, mean > 0 | t −3.76 | fail |
| 2. Stress | mean > 0 | −5.60% | fail |
| 3. Control | diff > 0, Welch t ≥ 1.0 | −0.23%, 0.08 | fail |
| 4. Money | ≥ +5% a month | −50.8% | fail |
| 5. Not one bet | mean > 0 and ≥ +2.5% a month without the best event | −3.26%, −50.8% | fail |

**Verdict: FAIL** (not void: 39 followed wallets traded; 2.85% without a price).

## Information only (no gate)
- **Delay, followed, at a 1¢ half-spread:** 1 minute −2.22% (t −2.57), 2 minutes −3.13%, 10 minutes −4.37% (t −4.79).
  Later followers paid more for the same outcomes: the wallets' buys did move or lead the price their way within
  minutes, but by 2 minutes less was left than the follower's costs.
  - The 1-minute line is the least reliable: the midpoint history is sampled about once a minute, so the latest
    point at 60 s can predate the wallet's own trade. That error favours the follower.
  - The control's 1-minute line was +2.81% (t 2.86), against −2.90% at 2 minutes, which fits that sampling artifact
    better than a real 1-minute edge.
- **By market fee:** markets with a taker fee rate ≥ 0.03 (mostly sports) held 13,782 of the followed signals:
  −3.56% (t −4.25). The other 517 signals (349 events, 22 wallets) made +8.5% (t 1.59), +6.4% without the best event.
  A sub-group found after the data is not a basis; a 42-day stage at that rate would hold about 320 such events and
  see only about 16% a dollar.
- **Costs on sports** (arithmetic at the followed mean price of 59¢, not a measured split): the fee
  (0.05 × p(1 − p)) is about 2.0% a dollar and a 1¢ half-spread about 1.7%. So costs account for most of the −3.1%;
  what the wallets knew, if anything, was mostly priced within 2 minutes.
- **Power, had it passed:** about 7,600 followed events per 42 days, event sd 0.82; the stress effect was negative.
