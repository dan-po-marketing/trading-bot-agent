# Screen 38 (2026-12-07): forced selling on liquid crypto perps — FAIL (`no_signal`)

Lead directive 8 (Daniel: «Да, запускай проверку»), kind (a) of directive 6: liquid perps with stated leverage. New family X. Rules: `PROTOCOL.md` (frozen 12:38:20 UTC, commit `a992d995`, PROTOCOL.md `d1edec1aa8e1`). Director, 2026-12-07.

## Verdict (`VERDICT.json`, the primary record)
**FAIL: luck t 0.08 < 2.70; stress stress_pct_month -32.90 <= 0; money pct_month 0.98 < 20; one_bet pct_month_without_best -4.10 < 10.**
- Failed gates: luck, stress, money, one_bet. The extra gate `forced` passed: gap_vs_reversal +0.001582 > 0.
- Not void: 315 units (UTC entry dates) against a void line of 30.
- **Class `no_signal`** (director.md, the first line that fits): the stress gate failed too, so not line 2; the luck gate failed, so not line 3; the result after primary costs is above zero (+0.98% a month), so not `costs`.

## The numbers (`results.json`; information beside the verdict)
- **The book** (cascade arm, one slot, $1,000 bank = the margin of one position, 5× leverage, $5,000 notional): 477 positions on 315 dates over 35.98 months (2022-11-01..2025-10-31).
  - Unlevered (directive 8 asks for it first): **+0.015% a position after costs** (sd 4.34%, t 0.08 clustered by date); **+0.18% before costs** (entry bar's open to the exit bar's open or the stop, no fee or funding).
  - Because the unlevered mean was above zero (by +0.015%), rule 13 applied leverage 5: +$353.53 in 36 months, **+0.98% a month on $1,000 ($9.83 a month)**; stress −32.90% a month (−$329.01 a month; −0.50% a position).
  - Without the best date (2023-07-13, +$1,830.28): −4.10% a month. Best symbol XRPUSDT +$1,765.11.
  - **No liquidation:** the 4σ stop exited first in all 477 positions. 128 positions (27%) ended at the stop.
- **Arms (uncapped, every filled signal):** 3,623 signals (3,506 filled, 117 too thin): cascade 1,220 (1,168 filled), plain reversal 2,398 (2,333 filled), unclassified 5, unresolved 0.
  - Cascade arm −0.022% a position after costs; reversal arm −0.180%. Gap +0.16 points (Welch t 1.19): the fall in open interest helped a little, and neither arm earned its costs.
- **Exposure:** holding the same coins for the same 4 hours at random grid times returned +0.012%.
- **Directive 8's list:**
  - events a month: 32.5 cascade signals on 8.8 dates; the one-slot book took 13.3;
  - gain per event unlevered: +0.015% net (book), −0.022% (all cascade signals);
  - the worst event: the worst date 2024-11-13 (−$736.04 at 5× on $1,000); the worst position BIGTIMEUSDT 2023-12-05, stopped at −10.5% unlevered (−$525.08);
  - capacity: the median of 10% of the entry minute's taker-buy volume was $67,575, so a $5,000 stake was about 0.7% of the minute's buying;
  - measured crossing cost in entry minutes (taker-buy VWAP minus taker-sell VWAP): a median 0.019% of price.

## Diagnosis (directive 7's addendum): where the money went
- **Costs took the small gain.** Before costs +0.18% a position (+$4,253 at $5,000 notional over 477 positions); after costs +0.015% (+$353.53). At leverage: fees $2,386.35, the VWAP fills against the bar opens $1,547.23, funding −$40.97 (received).
- **Stops against holds.** 349 horizon exits made +1.54% each (+$26,941.47 at notional); 128 stop exits lost −4.15% each (−$26,587.94). About one cascade in four kept falling by another 4σ.
- **It faded over time.** Book by year (Nov-Oct): 2022-23 +$5,633.82 (202 positions, +0.56% each, t 1.77), 2023-24 −$939.65 (152, −0.12%), 2024-25 −$4,340.68 (123, −0.71%, t −1.89). The cascade arm alone: +0.27% (590, t 1.91), +0.09% (366), −1.04% (212, t −3.58). The last year lost before costs too (book −0.54% a position).
- **Which coins.** The losses sat in 2024-25 memecoins and DOGE: 1000PEPE −$1,321.46 (16), NEIRO −$1,181.97 (4), PEOPLE −$851.73 (8), BIGTIME −$737.08 (3), PNUT −$707.58 (5), DOGE −$1,442.91 (32); BTC −$659.31 (45). Gains: XRP +$1,765.11 (48), SOL +$1,691.38 (23), LTC +$1,034.38 (12), ADA +$995.71 (9). All at $5,000 notional; slices read after the verdict.
- **Other slices (book, post-hoc):** falls of 4-5σ −$1,528.85 (346), 5-6σ +$1,109.41 (84), ≥ 8σ +$695.04 (17); open-interest falls of 2-4% −$3,489.77 (271), 4-8% +$3,949.70 (182), ≥ 8% −$106.40 (24); UTC 00-08 +$3,350.88 (119), 08-16 −$3,210.38 (166); one coin falling −$506.79 (231), 2-4 coins +$777.38 (128), ≥ 5 +$82.94 (118). None of these slices reaches t 1.3.
- **Could a different mechanism remove the loss?** Not one this lab can test honestly: what a 10-minute buyer gets is a 0.18% rebound against a 0.16% taker round trip, and in the latest year nothing; the part of the rebound that pays belongs to buyers inside the first minutes, which 5-minute open interest cannot time. The one population change the slices suggest (majors such as SOL, XRP, BNB, LTC against memecoins) is post-hoc and confounded with the year; if the lead wants it, it is one refinement round on the held-out 2025-11..2026-11, counted in S.

## Fixes before the verdict (`fixes/`; no rule, number or threshold changed)
1. `fetch()` did not percent-encode paths; a symbol with a non-ASCII name failed the universe phase.
2. Added `probe_files.py` (names and HTTP status only).
3. The archive's `1mo` bars stop in mid-2023 (ETH and SOL end 2023-06; 404 on both hosts), so rule 1's previous-month quote volume was empty from the 2023-08 quarter. Where the `1mo` file is absent, the month's quote volume is now the sum of the same month's `1d` bars (the same trades).
4. A halted contract's 30-day σ of exactly 0 made the fall test `r ≤ 0`; a zero σ now counts as no σ (rule 3).
5. Per-symbol checkpoints are keyed by the script's hash, so the rerun after fix 4 recomputed every symbol. The
   final run read only `work/syms-f71860c47db0/`. `work/syms/` holds the stale checkpoints from before fix 4: the
   final script never reads them, and the director role cannot delete them.
- Every command in `runs` ran once after the last fix (`VERDICT.json`, `runs`).

## Data used
- data.binance.vision through its S3 host: `1mo`/`1d` bars of 935 USDT perps for 12 ranking months; 1-minute bars and funding of 61 symbols in 180 symbol-quarters (1,290 files, 2 absent); 2,605 daily open-interest files on signal dates. No liquidation archive exists in the USDⓈ-M dumps.
- Nothing from 2025-11-01 on was read: the 13 months to 2026-11-30 stay held out.
