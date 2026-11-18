# E1 changes

## 2026-11-18 20:45 UTC: director, bug fix before the first forward day (no forward day had been processed)

**What broke.** `step` advanced its cursor through every day up to "now − 15 min − 1 day" without checking that OKX had published that day's data. The Data section defines prices as confirmed daily candles (`confirm=1`) and funding as settled events. If a tick ran before a day's candles were confirmed, every coin had no candle for that day, so `score` called every coin untradable. Then:
- the carry book exited every pair at a stale reference price and paid exit costs;
- the control exited every coin and, holding with "no switching", would never re-enter. It would sit in cash for the rest of the stage, and the t against the control would lose its meaning;
- if the 00:00 funding event was not yet published, day D's funding in (D, D + 1 day] would be booked short.

The cursor never revisits a day, so any of these would be permanent. It already happened once, in the development replay: `dev.json` was computed at 2026-11-18 20:28 UTC and ran through 2026-11-18, a day that had not closed. Its last day exited every position at stale prices with exit costs, and that day's funding was missing.

The probe `experiments/E2-endgame-favourites/dev/okx_timing_probe.py` (2026-11-18 20:37 UTC) showed that OKX returns the running day with `confirm=0` and publishes funding events within the hour. So the risk is a tick that lands in the minutes after midnight, or an OKX delay.

**What changed (`exp.py`):**
- New `published(data, day)`: the day counts as out only when BTC, the universe's reference coin, has confirmed spot and swap candles for the day and a settled funding event at or after day + 1 day.
- `step` processes forward days only through the last published day. Otherwise it returns "waiting for OKX to publish ...".
- If a day is still unpublished 6 hours after it closed, `step` raises an error, so the tick records a failure instead of stalling silently. That 6 hours is an operations alarm, not a rule of the strategy.
- The development replay waits for the same condition on its last day (2026-11-18). It is recomputed once, because the existing `dev.json` was built before that day closed; the new file carries `"complete": true`. The replay never counts toward the bar.

**Why it is a bug fix, not a parameter change.** No rule, decision time, price, cost or number in `params.json`, `universe.json` or `protocol.md` changed. The gate changes only when a day is computed, never what is computed: for any day whose data is out, the result is identical. It makes the code follow the protocol's own Data section, which says the values are known after the day closes.

**Tests:**
- `lab/tick.py --test E1` runs clean. In test mode the development replay covers 2026-09-01 to 11-14 and reproduces the protocol's disclosure exactly: carry −3.25%, funding $9.86, fees $43.93.
- E1's step run twice in a row on one scratch state (`E2-endgame-favourites/dev/e1_idempotency_check.py`): the second run processed 0 days, leaving 6 rows, 6 unique.

## 2026-11-18: director audit notes (no code change)

`exp.py` was checked line by line against `protocol.md`. Matches:
- the first decision day, 2026-11-19 00:00 UTC;
- the 72 h score window [D − 72 h, D) and the tradability test;
- keep at rank < 10 with score > 0; fill to 5 at score ≥ 0.03%; cash otherwise;
- entries and exits at D's open; N = last close's equity ÷ (5 × 1.5); no resizing;
- price P&L from the reference to the close; funding in (D, D + 1 day] × q × swap close;
- fees 0.10% spot and 0.05% perp; slippage 0.05% (primary) or 0.15% (stress) per leg and side;
- the control: every tradable coin on day 1, then no switching;
- t on daily carry − control differences;
- the falsifier: day ≥ 7, net < 0 and funding < `fees_usd`. `fees_usd` includes slippage and liquidation penalties, the stricter reading;
- the end flag at 21 days. The checkpoints (11-26, 12-03 06:00) fall after days 7 and 14, and the end (12-10 06:00) after day 21.

Points the protocol leaves open, for the observer:
1. **Liquidation price of the spot leg.**
   - Rules: "the pair is closed at that high", that is, the swap's daily high.
   - Code: the spot leg is closed at the *spot's* own daily high. That follows the protocol's disclosure ("the spot leg had been closed at the day's close instead of its high"), so it was left unchanged.
   - On liquid coins the two readings agree: over the 75-day replay both legs' highs matched within 0.2% on all 15 liquidations, and net changed by at most 0.02 points (`E2-endgame-favourites/dev/e1_liquidation_reading.py`).
   - On thin coins they do not. In the test window, BREV on 2026-11-17 had a spot high of 0.1330 against a swap high of 0.1136. The control's liquidated BREV pair (q ≈ 453.6 coins) booked +$8.15, about +0.8% of the bank in one day; under the literal reading it would have been about −$0.65.
   - Either reading can be recomputed from `days.jsonl` plus OKX daily candles. For a liquidated coin on day D: q = by_coin ÷ ((spot high − spot ref) − (swap high − swap ref) − 0.01 × swap high), and the literal P&L = q × (swap ref − spot ref) − 0.01 × q × swap high.
2. **A held coin that becomes untradable** (no candle) exits at its last close, because no price exists that day. The protocol is silent on this.
3. **Liquidations** charge the 1% penalty only, with no exit fee or slippage. The protocol states the penalty and is silent on fees.

## 2026-11-18 21:40 UTC: interactive session, bug fix before the first forward day (no forward day had been processed)

**What broke.**
- The Rules say a liquidated pair "is closed at that high", meaning the swap's daily high.
- The code closed the spot leg at the spot's own daily high. On thin coins that high can come from a different moment or a spike in a thin book. BREV on 2026-11-17: spot high 0.1330 against a swap high of 0.1136. That turned a liquidation into a +$8.15 gain where the Rules give about −$0.65 (director's audit note 1 above).
- The earlier disclosure in `protocol.md` ("closed at the day's close instead of its high") was ambiguous. The Rules are the binding text, and ambiguity is resolved against the experiment.

**What changed.** `exp.py` closes both legs of a liquidated pair at the swap's daily high, so the pair's P&L is q × (swap ref − spot ref), minus the 1% penalty.

**Why it is a bug fix.** The code now does what the frozen Rules say. No parameter changed, and no forward day had been computed.
