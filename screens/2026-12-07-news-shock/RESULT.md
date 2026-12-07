# Screen 39 (2026-12-07): news shocks on liquid crypto and index perps, judged by the model — VOID (`no_answer`)

Lead directive 7 (Daniel's idea: a liquid market keeps moving after a large news shock; his example is broken encryption and bitcoin). The lead lifted the 4-hour wait for this run. Kind (a) of directive 6 with a different signal: liquid perps with stated leverage. New family Y. Rules: `PROTOCOL.md` (frozen 14:40:15 UTC, commit `c57df2a5`, PROTOCOL.md `9ab053f38dec`). Director, 2026-12-07.

## Verdict (`VERDICT.json`, the primary record)
**VOID: units 20 < 30.**
- Failed gates: none listed (`"failed": []`). A void screen's pass gates are not judged.
- **Class `no_answer`** (director.md, line 1: `VOID`).
- **Known before the run.** The judge traded 20 of the 76 events, so the void was known before any price was read. PROTOCOL.md, Power, says so in its frozen text. The void line was not lowered, and no calls were added to reach it. The screen ran in full as directive 7's measurement ("if under 30 … a measurement, not a verdict").

## The numbers (`results.json`; information beside the verdict)
- **Events.** 76 bursts of coverage (39 crypto, 37 market), 15.3 a month, decisions 07-01..11-28. All 76 had prices; none was thin or unresolved.
- **The judge** (Claude Opus 5.5, blind; calls recorded 14:29:42..14:38:58 UTC, one at a time in order of D):
  - 20 trades: 10 long, 10 short; 18 at size 0.5 and 2 at size 1;
  - 56 none; known = yes 0;
  - 11 of the 20 trades went the mechanical arm's way.
- **Model arm** (20 units on 19 dates):
  - **+0.148% an event unlevered after costs** (size-weighted), t 0.42 by date.
  - The mean is above zero, so rule 16 applied leverage 5: **+$74.07 in 4.96 months, +1.49% a month on $1,000 ($14.94 a month)**.
  - Stress +0.62% a month ($6.18 a month). Without the best event, −1.84% a month.
  - 72-hour readout: +2.53% a month (t 0.37).
  - 0 liquidations.
- **Mechanical arm** (the first move's direction, all 76 events): **−0.274% an event (t −1.29), −10.51% a month (−$105.07 a month)**. With the first hour only (`mech1h`): −0.320% (t −1.63), −12.26% a month. At 72 hours the two arms made −3.41% and −2.04% a month.
- **Continuation, the mechanism's number** (`info.continuation_gross`): the mean log return from the decision to +24 hours, signed by the shock's move, was **−0.33% (t −1.22, 76 events)**. It is not above zero. By the protocol's own test, nobody arrived late enough to pay a reader who is an hour behind. The first moves reversed a little, not significantly.
- **Controls.**
  - Exposure: the judge's mean signed size was −0.013, which made −0.03% a month.
  - Gaps: model minus exposure +1.53 points a month; model minus mechanical +12.00 points a month. The second gap is mostly the mechanical arm's loss.
  - Always long: +0.051% an event (+1.94% a month), and at 72 hours +0.53% (t 1.20).
  - Always short: −0.066% (−2.52% a month).
- **Capacity.** The median quote volume of the entry minute was $3.77M on BTCUSDT/ETHUSDT and $57,768 on SPYUSDT/QQQUSDT. The index perps are thin, but every fill reached its volume (20 × the leg notional) within 15 minutes.

## Diagnosis (directive 7's addendum): where the money went
- **One event carried the model arm.**
  - C-202608190045, the SEC's proposed crypto rules plus a Treasury stablecoin step (long 0.5), made +6.61% at its size, +$165.33.
  - The other 19 calls lost −$91.26 together.
  - Best after it: +$28.67, +$18.17, +$13.98, +$11.70.
- **The losing calls, by slice** (post-hoc; read after the verdict):
  - Security shocks: 7 calls, −$69.39. The worst was the long after the FBI seized $1.2B of the stolen Binance funds, −$56.44.
  - Shorts: 10 calls, −$26.75, against +$100.82 for the 10 longs.
  - Index perps: 10 calls, −$10.44, against +$84.51 for crypto.
  - Regulation calls made +$123.28 (8) and macro calls +$20.18 (5).
- **Stops.**
  - 3 calls stopped on both legs: −$101.08.
  - 17 calls held to the horizon: +$175.15.
- **Costs of the model arm** (at 5×): fees $27.56, funding $0.32 paid. Fill slippage against the bar's open was $3.88, already inside the VWAP fills.
- **The mechanical arm** lost −$521.13 on 76 events because the shocks' first moves did not continue. Continuation was −0.33% a day after the decision. Each trade also paid the taker fees.
- **Could a different mechanism remove the loss?**
  - **Mechanical arm.** Only by fading the first move. That is a post-hoc rule: before fees its edge would be about the 0.33% reversal (t 1.22 with the sign flipped), and two taker fees take about 0.1% a trade. It falls far short of the 2.71 bar, so I do not propose it.
  - **Model arm.** No other mechanism is indicated. Its 20 calls cannot tell +0.15% an event from zero, so the only route is more events judged the same way: at least 30 model-traded events that no screen has read. The judge trades about 4 events a month, so that means about 7.5 months of news after 11-28.

## Departures and notes
- **Scan dates.** PROTOCOL.md's Data says the GDELT extraction covered 2026-06-17..12-04. It completed 06-17..11-30: 167 days, 16,032 batches, 0 missing (`screens/2026-12-07-notes-news-shock-source/work/scan_check.json`); 12-01..12-04 were never scanned. The rules read only 06-17..11-28 (`params.json`), and `screen.py check` rebuilt the 76 events identically, so nothing the screen used is affected.
- **Publish step.** `probe_judge.py` gained a `publish` command before the freeze. It copies `work/events.json` and `work/judgments.json` byte for byte to the folder's top level, because the director's shell cannot run `cp`.
- **Blindness.** The judge saw each later event's headlines only after its earlier calls were recorded. Some later headlines told what an earlier shock had done, as a live reader would also learn. No price was read before the freeze, and no web tool was used.
- **No fix.** Every command in `runs` ran once (`VERDICT.json`, `runs`).

## Data used
- GDELT 2.0 GKG English 15-minute files, 2026-06-17..11-28, through the notes folder's `scan.py` (238,819 titles kept out of 16,109,708 articles over 06-17..11-30).
- data.binance.vision through its S3 host: 1-minute bars of BTCUSDT, ETHUSDT, SPYUSDT and QQQUSDT (monthly 2026-06..11, daily 12-01..12-02) and monthly funding 2026-06..11. 56 files, 0 missing.
