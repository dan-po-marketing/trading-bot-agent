# Screen 42 (2026-12-08): Binance stock perps against their own stock during US hours: result

**`VERDICT.json`: FAIL: luck t −3.64 < 2.74; stress stress_pct_month −6.19 ≤ 0; money pct_month −2.06 < 20; one_bet pct_month_without_best −2.18 < 10.**
- The extra gate `closure` passed: closure_pct +0.02414.
- Not void: 81 units.
- It is strategy #59 in `knowledge/strategies.md`, class `no_signal`:
  - luck and stress both failed, so it is not class `no_answer`;
  - luck failed, so it is not class `small`;
  - the book was below zero before costs (−0.0133% a position), so it is not class `costs`.
- Kind (b) of lead directive 6. Family Q, third sub-family.

## What ran
- **Probes before the freeze** (no price read):
  - `probe_coverage.py`: listings and which files exist;
  - `probe_selftest.py`: 37 checks of the rule's functions on made-up numbers, all ok, plus the universe's 869 symbol-months counted from listing dates.
- **Frozen** at 2026-12-08 04:46:33 UTC (commit `ca2e348341d8`, PROTOCOL.md `ea7148cd3880`, S = 42, bar t 2.7341, written 2.74).
- **Runs**, each once, in order, no `--fix`. Verdict at 04:49:36 UTC.
  - `premium`: 869 premium files, 868 present. EWYUSDT's May file is absent; May was lookback only.
  - `klines`: 142 symbol-months with a signal, 284 files, 0 missing.
  - `trades`: 3,403 signals: 1,640 filled, 1,693 thin, 70 no_bar.
  - `sim`.

## The numbers (`results.json`)
- **Who pays (the gap's frequency).**
  - Across 180 symbols, 4,367,940 decision minutes had both premium closes.
  - Only 5,320 of them (0.12%) stood beyond ±0.30% at two consecutive closes.
  - 3,403 of those were also 0.30% beyond the trailing level: the signals.
  - Half the signals (1,693) were too thin for $100: a tenth of the recent taker flow on their side was less than that.
  - So the perp sits within 0.30% of its stock's price nearly all of the time.
- **The book** (5 slots, one position a symbol): 310 positions on 81 dates.
  - That is 3.83 positions a traded date, with a mean notional of $688.57 and a median cap of $1,237.52.
  - Unlevered after costs: −0.2131% a position (sd 1.309%, t −3.64 by date).
  - Before costs (entry bar's open to exit bar's open): −0.0133%. At stress: −0.669%.
  - The unlevered mean is below zero, so the money metrics are at leverage 1 (rule 14):
    - −2.06% a month on the $1,000 bank (−$20.55 a month, −$123.72 in 6.02 months);
    - stress −6.19% (−$61.90 a month);
    - without the best date or symbol −2.18%.
  - No liquidations.
  - All 1,640 filled signals: −0.218% a position (t −4.20).
- **Who moved (rule 17).**
  - The premium closed by +0.305% a position from the decision to the exit, on average.
  - The perp's own price moved +0.024% of that: 7.9% of the closure (the gate `closure` passed, just above zero).
  - The other 92% came from the stock's price moving toward the perp, or from the perp's book refilling at the impact size. Neither is something a taker on the perp can collect.
  - 197 of 310 positions (63.5%) exited because the gap was back at its level within 30 minutes.
- **Information exits** (book, after fees, no funding):
  - 5 minutes: −0.163% (t −4.12);
  - 10 minutes: −0.203% (t −3.14);
  - 60 minutes: −0.362% (t −1.88).
  - Holding longer did not help.

## Diagnosis (lead directive 7's addendum)
Where the money was lost, in counts (book, leverage 1, primary costs; total −$123.72):
- **The costs, not the move, made the loss.**
  - Fees took $42.70 (0.10% a position). Funding added +$1.25.
  - The other −$82.27 is price: the move before costs (−0.013% a position) plus crossing at the takers' VWAPs instead of the bars' opens (about 0.10% a position by the means: −0.213% after costs, −0.013% before, 0.10% fees).
  - The median gap between the taker-buy and taker-sell VWAPs at entry was 0.047% of the price.
- **By month:** below zero after costs in all six.
  - June −0.220% (19 positions)
  - July −0.382% (40)
  - August −0.111% (35)
  - September −0.154% (43)
  - October −0.177% (49)
  - November −0.222% (124, t −2.49, −$48.81)
- **By side:** sells 190, −0.215% (t −2.53, −$78.52); buys 120, −0.210% (t −1.65, −$45.20).
- **By gap:**
  - 0.30-0.50%: 249 positions, −0.203% (t −3.23, −$87.30);
  - 0.50-1.00%: 55, −0.246% (−$32.18);
  - 1.00% or more: 6, −0.353% (−$4.24).
  - Larger gaps did no better.
- **By size:**
  - full $1,000 positions (the most liquid names): 167, −0.338% (t −3.42, −$112.91; −0.104% before costs);
  - $500-999: 38, −0.124% (−$7.94);
  - under $500: 105, −0.047% (−$2.87; +0.122% before costs).
  - The liquid names, where professional quoting is densest, lost the most.
- **By exit:** closed 197, −0.231% (−$94.22); horizon 113, −0.183% (−$29.49).
- **By ET hour:** 10:00 had 119 positions at −0.316% (t −3.36, −$78.16). 12:00 was the only hour above zero: 56 positions, +0.164% (t 0.85, +$21.60). That is a slice read after the data, not a rule.
- **Dates and symbols:** worst date 2026-11-24 (−$17.51), best date 2026-06-09 (+$7.48), best symbol BWETUSDT (+$3.48 on 22 positions).

**Could another mechanism remove the loss?** Not as a taker. The perp's price did not follow the gap: it made 7.9% of the closure and −0.013% a position before costs from the entry. So all of the loss is the about 0.20% a position of fees and crossing. Only a resting order could avoid those costs. It would be filled mostly when the perp leads, the adverse selection of family K, and the charter counts no resting order assumed filled.

## What it says
- During US hours, Binance's stock perps stay tied to their stock at the 4,000-USDT impact size. Only 0.12% of the minutes with both closes stood 0.30% or more away at two consecutive closes. Market makers tie them to the exchange, as #37 found for two perp venues at weekends.
- When a gap of 0.30% does open, the perp's own price barely moves toward the stock afterwards. The gap closes mostly from the stock's side, or by the book refilling. A taker pays about 0.20% a round trip for nothing.
- Q's third sub-family is closed (`no_signal`). Q stays open with E6. Nothing is registered: the screen failed.
