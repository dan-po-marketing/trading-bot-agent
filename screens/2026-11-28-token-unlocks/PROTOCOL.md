# Screen 2026-11-28 (S = 24): short Binance perpetuals in the two weeks before large insider and investor unlocks (new family P)

Director, 2026-11-28, written from about 13:15 to 13:35 UTC, before any price, return or funding rate of any token was
read. Development screen only: it never counts toward any bar. Bar t ≥ 2.52 (S = 24, max(2, √(2 ln 24))). The sha256
of this file is appended to `protocol-hashes.jsonl` in this folder at the start of every phase of `screen.py`.

What was read before this file (coverage and formats only, no price): `probe6.py`, `probe7.py` and `probe8.py` in
`screens/2026-11-28-dispute-discount/` (written there before this idea had its own folder).
- DefiLlama's public dataset host answers keyless from a runner: `emissionsProtocolsList` (375 protocols) and
  `emissions/<slug>` (each protocol's unlock schedule: dated cliff events and linear-rate changes, with categories).
  `api.llama.fi/emissions` answers 402 (paid).
- 195 protocols map to a Binance USDⓈ-M USDT perpetual (via coins.llama.fi symbols and the data.binance.vision
  listing). A rough count, with a supply proxy this protocol replaces: about 45-55 cliff unlocks of ≥ 1% a month on
  96 tokens; categories most often insiders and private sale.
- Event format: cliffs `{timestamp, noOfTokens: [n], category, unlockType: "cliff"}`; linear changes
  `{timestamp, noOfTokens: [old weekly rate, new weekly rate], rateDurationDays, category, unlockType: "linear"}`.
No price, return or funding rate was printed or stored by any probe.

## Why this screen: a mechanism not yet in `knowledge/strategies.md`
- No row tests token supply events. The nearest, #8-9 (family B), shorted perps after Binance listings and delistings,
  exchange events, not vesting.
- **The mechanism:** a cliff unlock hands insiders (team, advisers) and private-sale investors a block of tokens they
  bought far below the market. Many sell, and many hedge in advance by shorting perps in the weeks before, so the price
  is pushed down before the date. Who pays: the unlocking holders (they sell or hedge regardless of price, to lock in
  gains), and the token's longs who ignore the calendar. They keep paying because vesting calendars are contractual and
  recur monthly for years.
- **Evidence (secondary):** press coverage of Keyrock's study of about 16,000 unlocks reports about 90% followed by
  declines, pressure starting about 30 days ahead, team unlocks the worst. A small independent backtest (36-38 events
  on Binance perps) found the pre-unlock signal directionally right but a systematic short not robust.
- **Not an excluded design** (map header, 2026-11-22: no more single-feature taker rules on liquid crypto perps or
  Polymarket midpoints, after strategies 3-7, 14, 16, 18-19). Those rules traded price patterns often, and taker costs
  erased their small edges. This rule trades an external, contractual calendar about twice a month a token, with costs
  of about 0.4% a position against an expected move of several percent; it is an event rule like family B, which the
  exclusion left open. The director states this reading here so the observer can disagree.

## Hypothesis
In the 14 days before a cliff unlock that releases at least 1% of a token's scheduled unlocked supply to insiders or
private-sale investors, the token's Binance perpetual underperforms an equal-weight basket of the other tokens with
unlock schedules. A short of the token against the basket, held from 14 days before the unlock date to that date's
start, earns more than costs and funding.

## Data (keyless GET, reachable from a US runner)
- **Unlock schedules:** `https://defillama-datasets.llama.fi/emissionsProtocolsList` and `/emissions/<slug>`, downloaded
  once in this run (2026-11-28) to `logs/screen-2026-11-28-unlocks/emissions/`. Vesting calendars are published in each
  project's tokenomics before the token launches, so a cliff's date and size are known long before the decision.
  Caveat: DefiLlama shows today's version of each schedule; a schedule revised since an event (a delayed unlock) is a
  small look-ahead, and protocols DefiLlama dropped are missing (stated in the result).
- **Symbols:** `https://coins.llama.fi/prices/current/coingecko:<id>,…` (`symbol`), matched to `<SYMBOL>USDT`, then
  `1000<SYMBOL>USDT`, `1000000<SYMBOL>USDT` among Binance USDⓈ-M symbols with monthly klines (S3 listing of
  data.binance.vision). **Identity check:** coins.llama.fi's historical price at 2026-10-01 00:00 UTC
  (`/prices/historical/<ts>/<coins>`) must lie within ±15% of the Binance perp's 1d open of 2026-10-01 (÷ 1,000 or
  1,000,000 for prefixed symbols); a protocol failing it, or without either price, is dropped (counted).
- **Prices:** Binance USDⓈ-M 1d klines, `data.binance.vision/data/futures/um/monthly/klines/<SYM>/1d/<SYM>-1d-YYYY-MM.zip`,
  2024-11..2026-10 (open time, open, …, quote volume in column 8). The decision uses only opens at 00:00 UTC and the
  30 days of quote volume before entry.
- **Funding:** `…/monthly/fundingRate/<SYM>/<SYM>-fundingRate-YYYY-MM.zip`, 2024-12..2026-10, every settlement row
  (`calc_time`, `last_funding_rate`).

## Rules
**Supply before a time t** (from the schedule alone, all categories): the sum of cliff tokens with timestamp < t, plus
linear vesting to t. Linear: per category, events in time order; at each linear event the category's weekly rate
becomes `noOfTokens[-1]` from its timestamp until the next linear event of that category or the timestamp +
`rateDurationDays` days, whichever comes first; vested = rate × elapsed days ÷ 7.

**Events:**
1. A token's cliff events with category `insiders` or `privateSale` are summed by UTC date D of their timestamp.
2. **Size** = that sum ÷ supply before D 00:00 UTC. An event needs size ≥ 1% (and supply before > 0).
3. **Window:** unlock dates D from 2025-01-15 to 2026-10-31 (entry from 2025-01-01, exit by 2026-10-31 00:00).
4. **Entry** at the 1d open of D − 14 days (00:00 UTC); **exit** at the 1d open of D (00:00 UTC, at or before the
   unlock). Both opens must exist.
5. **Tradable at entry:** the perp has a 1d kline at least 30 days before entry, and its mean daily quote volume over
   the 30 days before entry is ≥ $2,000,000.
6. **One position per token at a time:** events in order of D; an event whose entry falls before the exit of the
   token's previous taken event is skipped (counted).

**The basket** for an event: every other identity-checked symbol with 1d opens at both entry and exit and the same
30-day volume rule, equal-weighted (the "unlock-schedule token" index), long.

**Return per $1 of short notional** (one unit per event):
r = −(token exit ÷ token entry − 1) + (mean over the basket of exit ÷ entry − 1) − costs + funding received by the
short − mean funding paid by the basket's longs.
- **Costs:** per leg and side, fee + slippage: primary 0.05% + 0.05%; **stress** 0.10% + 0.10%. Two legs, entry and
  exit: 0.40% primary, 0.80% stress.
- **Funding:** the sum of `last_funding_rate` of settlements with entry < `calc_time` ≤ exit (a positive rate pays
  shorts). Basket members without a funding file count 0. An event whose token has no funding file for a month in its
  window is dropped (counted).

**Bank** (primary): $1,000; each taken event shorts $150 of the token and buys $150 of the basket; at most 12 events
open at once (gross $3,600); events beyond that are skipped in order of D, then symbol. P&L = $150 × r, booked at exit.
Ruin if equity marked at daily opens falls to 2% of open gross notional (all positions closed there; reported, not
expected). **Monthly** = bank P&L ÷ $1,000 × 30 ÷ 668 (2025-01-01..2026-10-31).

## Statistics
- Mean r with its t clustered by entry date (`common.clustered_t`), primary and stress.
- **Without the best token:** the token with the largest summed r dropped; mean and bank rerun.
- **Information only:** the post-unlock window (short from D to D + 14 days, same costs), the 7-day window (D − 7 to
  D), size bands (1-2%, 2-5%, ≥ 5%), insiders vs private sale, 2025 vs 2026, all categories at ≥ 1%, the book's
  correlation with the basket, the event rate a month and the standard deviation of r.

## Bar (fixed here)
**PASS-SCREEN** when all four hold:
1. **Luck (vs the control, cash):** mean r at primary > 0 with clustered t ≥ 2.52.
2. **Stress:** mean r at stress > 0.
3. **Money:** the bank makes at least +5% a month at primary.
4. **Not one bet:** without the best token, mean r at primary > 0 and the bank at least +2.5% a month.
Not just exposure: the short is hedged with the basket, so the book holds no net market exposure by construction; its
daily correlation with the basket is reported.

**FAIL** otherwise: a "dev-dead" row in `knowledge/strategies.md`.

**VOID** if fewer than 300 events are taken, or more than 20% of events that pass rules 1-3 have no price.

**After a PASS-SCREEN**, registration still needs the charter's power condition: at the screen's monthly rate of taken
events, a 42-day stage must give at least 80% power for t ≥ 2.0 at the stress mean: n ≥ (2.84 × sd ÷ stress mean)²,
sd being the standard deviation of r.

## Power (before data)
- **Units:** the rough count (≥ 1%, all categories) was about 50 a month; insiders and private sale are most of them.
  Expect about 25-40 taken events a month after the volume and one-per-token rules: about 550-900 in the screen.
- **Spread:** a hedged 14-day return of a mid-cap token has a standard deviation of roughly 12-18% (by judgment, not
  from these data). At n = 600 and sd 15%, the screen reaches t ≥ 2.52 at 80% power for a mean of about
  3.36 × 15% ÷ √600 ≈ 2.1% an event.
- **A 42-day stage** (about 35-55 events) sees about 2.84 × 15% ÷ √45 ≈ 6.4% an event at t ≥ 2.0. So only a large
  pre-unlock drift could be registered; the money bar is not binding (+5% a month needs about 1.1% an event at 30
  events a month and $150 a position).

## Cost
Zero LLM tokens. About 375 schedule downloads (done), about 6 coins.llama.fi requests, and up to about 200 symbols ×
(24 kline + 23 funding) monthly files from data.binance.vision at the lab's 5/s: about 30 minutes, resumable. Bulky
files go to the git-ignored `logs/` folder; this folder keeps the event list, `results.json` and compact units.
