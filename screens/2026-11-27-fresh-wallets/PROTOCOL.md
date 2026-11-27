# Screen 2026-11-27 (S = 23): copy large first bets from brand-new Polymarket wallets (family L)

Director, 2026-11-27, written from about 20:00 to 20:25 UTC, before any price of a signal's market was read and before
any outcome. Development screen only: it never counts toward any bar. Bar t ≥ 2.50 (S = 23, max(2, √(2 ln 23))).
The sha256 of this file is appended to `protocol-hashes.jsonl` at the start of every phase of `screen.py`.

What was read before this file: `probe.py` and `probe2.py` in this folder (API behaviour and unit counts only). In the
24 h to 11-27 19:40 UTC, 7,382 taker buys of ≥ $1,000 came from 1,628 wallets; 106 of those wallets were new (every
earlier trade within 7 days, at most 20 of them), 52 of them outside sports and crypto up/down, mostly on Taiwan's
11-28 mayoral elections. No price was compared with any outcome.

## Why this screen: a mechanism not yet in `knowledge/strategies.md`
- Strategies #25 and #34 selected wallets by their past profit (own, or a follower's) and both copied no better than
  random wallets. Their revive condition: "a new way of selecting wallets".
- This screen selects no wallet on its record. It copies one behaviour at the moment it happens: **a wallet that is a
  few days old placing a large bet**, the signature of insider trading that the press reported on Polymarket in
  2025-2026 (fresh accounts betting thousands on an outcome hours before it became public). No row names it.
- Why it could pay: a person with private information has a reason to use a new wallet (an old one is watched and
  linked), and the information resolves soon. A follower 2 minutes late pays a price the insider has already moved,
  but if the outcome is near-certain to them, a long shot bought at 20¢ instead of 10¢ still pays.
- Why it may not: most large first bets are new gamblers with opinions (the probe's day was mostly a local election),
  and whale-alert bots already copy within seconds.

## Hypothesis
Large taker buys by new wallets in short-dated, non-sports markets carry private information that the price has not
absorbed 2 minutes later. A follower who buys the same outcome then, at the taker's price, and holds it to the result
earns more than costs, and more than following large buys by established wallets in the same markets.

## Data (keyless GET, reachable from a US runner; probes in this folder)
- **Large buys:** Data API v2 `https://data-api.polymarket.com/v2/trades?taker_only=true&side=BUY&filterType=CASH&filterAmount=1000&limit=1000`,
  the global tape newest first by `next_cursor` (the filter was checked: every row ≥ $1,000; `start`/`end` do not
  filter the global tape). Each row: wallet, token, condition, price (the taker's average), size, time, slug, title.
- **Wallet age at the buy:** `/v2/trades?user=<wallet>&taker_only=false&end=<t0 − 1>&limit=100`: the wallet's trades
  before the buy (the `end` filter works for `user` queries, `LEARNINGS.md`).
- **Market facts:** gamma `/markets?condition_ids=…` (open and closed): `endDate`, `closedTime`, `outcomePrices`,
  `clobTokenIds`, `feesEnabled`, `feeSchedule`, `sportsMarketType`, the event slug.
- **Prices:** CLOB `/prices-history?market=<token>&fidelity=1`, the 1-minute book midpoint, windows from t0 − 120 s to
  t0 + 660 s; marks from the 2 hours before the cutoff.
- Everything a decision uses is time-stamped before the decision: the buy row, the wallet's earlier trades, the
  market's scheduled end, and midpoints at or before t0 + d. Outcomes are read only for scoring.

## Windows
- **Signals:** buys with t0 from 2026-09-22 00:00 to 2026-11-17 23:59 UTC (57 days). If the global tape cannot be
  paged back to 09-22, the window starts at the oldest row reached; it must cover at least 30 days, else VOID.
- **Cutoff for results:** 2026-11-27 18:00 UTC (before this run's first request for data).

## Rules
**Eligible buy** (all from the buy row and the market's facts, known at t0):
1. A taker BUY of price × size ≥ $1,000, at a price (the taker's average) of 0.05-0.90.
2. **Excluded markets:** sports (gamma `sportsMarketType` set, or a fee schedule whose name contains "sport"), and any
   market whose slug, title or question matches `updown|up-or-down|up or down|temperature|bitcoin|ethereum|solana|dogecoin|xrp|\bbtc\b|\beth\b`
   (crypto prices and weather, where no one holds private information) — case-insensitive.
3. **Short-dated:** the market's scheduled `endDate` lies after t0 and at most 7 days after it.

**One signal per wallet:** each wallet's first eligible buy in the window (by t0, then token). Its class is fixed then:
- **New** (the rule): at most 20 trades of the wallet before t0, all of them within the 7 days before t0 (none at all
  counts as new).
- **Established** (the control): anything else (21 or more earlier trades, or one older than 7 days).

**The follower's trade on a signal**, at delay d and half-spread h (#34's rule, unchanged):
- **Entry price p:** the last 1-minute midpoint of the token at or before t0 + d, no older than t0 + d − 180 s. With
  none, the signal has no price (counted).
- **Skipped:** p ≤ 0.02, p + h ≥ 0.99, or the market's `closedTime` before t0 + d.
- **Cost a share:** p + h + fee, fee = rate × (p(1 − p))^exponent from the market's `feeSchedule` when `feesEnabled`
  (today's schedule; before 11-20 most of these categories had no fee, so this leans against the rule), else 0.
- **Exit:** held to the result. Payout per share from `outcomePrices` when the market closed by the cutoff and every
  price is 0, 0.5 or 1. Otherwise the mark: the last midpoint in the 2 hours before the cutoff, minus h, at least 0;
  with no such midpoint, no price (counted).
- **Return per $1:** payout ÷ (p + h + fee) − 1.
- **Primary:** d = 120 s, h = 1¢. **Stress:** d = 300 s, h = 2¢. Information only: d = 600 s, h = 1¢.

**Control sample:** all established signals if there are at most 4,000; else 4,000 drawn with seed 20261127 from the
list sorted by (t0, wallet).

**Bank** (new-wallet signals, primary): $1,000, $20 a signal in order of t0 + d; skipped when free cash is under $20.
Cash comes back at the market's `closedTime`, or at the cutoff for marked positions. Monthly return = bank P&L ÷
$1,000 × 30 ÷ 66 (09-22 to the cutoff).

## Statistics
- Mean return per $1 with its t clustered by event (gamma event slug; `common.clustered_t`), for new and established.
- **New minus established:** Welch t on event-level means.
- **Without the best event:** the new-wallet mean without the event with the largest summed return, and the bank
  rerun without it.
- Information only: price bands (< 0.30, 0.30-0.60, > 0.60), buy size ($1-5k, $5-20k, ≥ $20k), wallets with no
  earlier trade at all, d = 600 s.

## Bar (fixed here)
**PASS-SCREEN** when all five hold:
1. **Luck:** the new-wallet mean at primary is above 0 with clustered t ≥ 2.50.
2. **Stress:** the new-wallet mean at stress is above 0.
3. **Control:** new minus established at primary is above 0 with Welch t ≥ 1.0.
4. **Money:** the bank makes at least +5% a month at primary.
5. **Not one bet:** without the best event, the new-wallet mean at primary stays above 0 and the bank makes at least
   +2.5% a month.

**FAIL** otherwise: a "dev-dead" row in `knowledge/strategies.md`.

**VOID** if fewer than 150 events carry a scored new-wallet signal, if more than 30% of new-wallet signals have no
price, or if the window covers fewer than 30 days.

**After a PASS-SCREEN**, registration still needs the charter's power condition: with the window's rate of new-wallet
events, a 42-day stage must give at least 80% power for t ≥ 2.0 at the stress effect: n ≥ (2.84 × sd ÷ effect)², sd
being the standard deviation of event-level returns.

## Power (before data)
- A $1 bet held to the result at price q has a standard deviation of √((1 − q) ÷ q): 1.0 at 50¢, 2.0 at 20¢. Take
  about 1-1.5.
- The probe's one day had 52 new-wallet large first buys outside sports and crypto up/down, clustered on a few events.
  After the short-dated and crypto-price filters, expect about 5-12 events a day: about 300-700 in the window
  (an estimate, not a count).
- **This screen** reaches t ≥ 2.50 at 80% power only for an edge of about 3.34 × sd ÷ √n: about 15-20% a dollar at
  n = 500.
- **A 42-day stage** (t ≥ 2.0) sees about 2.84 × sd ÷ √n: about 15-25% a dollar at 200-500 events.
- So both see only an insider-sized edge. The money bar is not the binding gate: positions last days, so the bank
  turns over several times a month.

## Cost
Zero LLM tokens. About 500 global tape pages, about 1,000-2,000 gamma fact requests, one history request per wallet
with an eligible buy (an estimate of 5,000-15,000), and about 5,000-10,000 midpoint windows: roughly 40-60 minutes in
phases of at most 17 minutes, each resumable. Bulky downloads go to the git-ignored `logs/` folder; the screen folder
keeps `results.json` and compact units.
