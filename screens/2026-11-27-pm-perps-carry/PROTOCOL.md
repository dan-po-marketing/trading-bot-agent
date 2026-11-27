# Screen 2026-11-27: Polymarket Perps against Binance, funding carry (A) and weekend convergence (B)

Director, slot-free run of 2026-11-27 (woken 02:25 UTC). Written before any price, funding or trade of either venue
was read for this purpose. The probe `screens/2026-11-27-pm-perps-probe/probe.py` read only the instrument list,
field names and the first candle's time of two instruments. Every phase of `screen.py` appends this file's sha256
to `protocol-hashes.jsonl` before it downloads or computes anything.

Two candidates, two verdicts, two rows in `knowledge/strategies.md`:
- **A (family I, cross-exchange funding spreads):** S = 20, screen bar t >= max(2, sqrt(2 ln 20)) = **2.45**.
- **B (family N, weekend closure):** S = 21, screen bar t >= max(2, sqrt(2 ln 21)) = **2.47**.

## Why now (new information)
- Polymarket runs its own perpetual futures (`docs.polymarket.com/perps`; API `api.perpetuals.polymarket.com`).
  The instrument list holds 91 markets: about 45 coins, about 35 stocks, gold, silver, oil, indices, pre-IPO and
  GPU-rental perps. `ui_live_time` for SP500-USD is 2026-08-01 (public launch); candles exist from late May (beta).
- Funding (docs, read 2026-11-27): hourly, F_8h = scale x (mean premium + clamp(0.0001 - mean premium, +-0.0005)),
  charged as F_8h / 8 each hour, capped at +-4% an hour; scale 1.0 for crypto and 0.5 for other markets. It runs
  through weekends. Perps trade 24/7; the index uses session-specific feed sets (Regular, Overnight, Weekend).
- Fees at the $0 volume tier: taker 0.05%, maker 0.02%. Liquidation fee 1% (instrument field).
- Family I's only evidence is the 11-18 dev check on OKX, Gate and Hyperliquid (mean absolute spread about 6% a
  year; a top-5 pair book -2.3% a month). None of those is Daniel's venue, and none is a new retail venue.
  Polymarket and Binance both are. No row of `strategies.md` tests funding spreads or a weekend convergence
  between two venues.

## Hypotheses
- **A.** A new venue whose traders are mostly retail and whose market makers have little capital pays a funding
  premium that Binance, with deep arbitrage capital, does not. Holding the same asset short on the venue that
  charges more and long on the other collects the difference with no market exposure. Leveraged longs (or shorts)
  on the dearer venue pay, and keep paying while capital moving between the venues is slow.
- **B.** From Friday 20:00 ET to Sunday 20:00 ET no stock trades. Each venue's stock perp then follows its own
  book and its own weekend index, so the two prices of one stock can part. Both return to the same stock price once
  it trades again. Shorting the dearer venue and buying the cheaper on Sunday collects the gap at Monday's open,
  paid by whoever moved the thinner book.

## Data (all keyless, all answer from a GitHub runner)
- **Polymarket Perps (PM):** `/v1/info/instruments` (category, `ui_live_time`, max leverage); `/v1/info/klines`
  1-hour candles `[open_ms, open, high, low, close, base volume, trade count]`; `/v1/info/funding`
  `{funding_rate, timestamp}`, one row an hour. Rate cap 4 requests a second (no published limit).
- **Binance USDS-M (BN):** `data.binance.vision` 1-hour klines (monthly 2026-08..10, daily 11-01..11-24); monthly
  `fundingRate` 2026-08..10 (every settlement: time, interval, rate); November funding estimated from daily
  1-hour `premiumIndexKlines` by the method of screen 19 (below). Rate cap 5 a second (lab default).
- **Point in time:** every decision uses candles that closed and settlements stamped strictly before the decision
  time. Fills use the close of the candle that opens at the decision time, an hour later.
- **PM funding units, fixed now:** `funding_rate` is the fraction of notional paid at that hourly settlement,
  positive when longs pay. If the median over all crypto instrument-hours lies in [5e-5, 2e-4] (an 8-hour scale),
  every PM rate is divided by 8 before use. The phase prints which applied.
- **BN funding in November (estimated):** for each settlement at time t with interval h hours (h from the symbol's
  last archived row, default 8), P = the 1..h-weighted mean of the h hourly premium-index closes before t;
  rate = P + clamp(I - P, +-0.0005), with I = 0 for TradFi (stock, index, commodity) perps and I = 0.0001 x h / 8
  for crypto perps; capped at +-2%. The estimator is checked on October against the archive (information only;
  mean absolute error printed in % a year).

## Universe and identity
- **Mapping:** PM `base_asset` X maps to BN `XUSDT`, except KPEPE -> 1000PEPEUSDT, KSHIB -> 1000SHIBUSDT,
  GOLD -> XAUUSDT, SILVER -> XAGUSDT. Excluded before data: SP500 (BN's SPXUSDT is a memecoin), NAS100, ANT,
  H100, WTIOIL, BRENTOIL (no clear BN twin). A mapped symbol must appear in BN's daily 1-hour kline listing.
- **Identity check:** over the first 48 hours from 2026-08-01 (or PM's `ui_live_time`, if later) in which both
  venues have a candle, the median |ln(PM close / BN close)| must be < 2%. Pairs that fail are dropped as
  different assets. The check reads no return.
- **PM listing:** an instrument is eligible from its `ui_live_time` + 7 days, and never before 2026-08-08 00:00 UTC.

## Rules A (funding carry)
- **Decisions:** daily at 00:00 UTC, D = 2026-08-08 .. 2026-11-24 (109 days). Fills at the close of each venue's
  candle opening at D 00:00 (about 01:00 UTC).
- **Signal:** S = 365/7 x (sum of PM rates stamped in [D - 7 days, D)) - 365/7 x (sum of BN rates stamped in
  [D - 7 days, D)), a yearly rate. S > 0 means PM's longs paid more.
- **Eligible at D:** identity passed; listed as above; PM has a candle in >= 90% of the 168 hours before D; BN has
  at least one settlement and a candle at D - 1 h; both venues have the execution candle (opening at D 00:00).
- **Exit** (checked first, at each D): a held pair exits if |S| < 0.10, S changed sign, or it is no longer
  eligible. All pairs exit at the last decision's next day (2026-11-25, fills at the 11-25 00:00 candles); if a
  candle is missing then, the latest earlier close is used.
- **Entry:** among eligible pairs not held, in decreasing |S|, enter while fewer than 5 are held and |S| >= 0.25.
  Direction: S > 0 -> short PM, long BN; S < 0 -> long PM, short BN.
- **Size:** bank $1,000, no compounding. Each pair holds $400 of notional on each venue at entry (5 pairs = $2,000 a
  leg, 4x on $500 of margin a venue). Quantity = $400 / entry price, kept until exit.
- **Funding P&L:** at every settlement stamped in (entry fill time, exit fill time], each leg pays or receives
  rate x quantity x that venue's latest close at or before the settlement (longs pay positive rates).
- **Price P&L:** quantity x (exit fill - entry fill) x side, per leg.
- **Liquidation:** each venue's margin is reset to half of (bank + cumulative P&L) at each daily fill time. Within the
  day, at each hour, a venue's equity = margin + funding since the reset + every leg's P&L on that venue at the
  hour's worst price for it (high for shorts, low for longs). If equity < 5% of that venue's notional, every leg on
  that venue is closed at those worst prices with a 1% fee on notional, and the paired legs on the other venue at
  that hour's close with taker costs. Liquidated pairs may re-enter at a later decision.
- **Daily unit:** the P&L of [D 01:00, D+1 01:00): funding, mark-to-market change of every leg (marks = the
  venues' closes of the candle opening at D+1 00:00, last earlier close if missing), costs and liquidation losses.

## Rules B (weekend convergence)
- **Weekends:** Sundays 2026-08-09 .. 2026-11-22 (16). Exit session = the next US trading day (Tuesday 09-08 after
  Labor Day).
- **Eligible names:** pairs of PM category `equity` or `index` that passed identity and listing (as of the Sunday),
  where both venues have a candle opening at Sunday 19:00 UTC (PM trade count >= 1, BN volume > 0).
- **Signal:** g = ln(PM close / BN close) of the candles opening at Sunday 19:00 UTC.
- **Entry:** the 5 names with the largest |g| among those with |g| >= 0.006; short the dearer venue, long the
  cheaper; $400 of notional a leg; fills at the close of each venue's candle opening at Sunday 20:00 UTC (a name
  without that candle on either venue is skipped, and the next-largest qualifying |g| does not replace it).
- **Exit:** at the close of each venue's candle opening at 10:00 ET of the exit session (14:00 UTC in EDT, 15:00 UTC
  from 11-01), or the latest earlier close if that candle is missing.
- **Funding:** as settled on each venue between the fills, as in A. No liquidation model (one night, 4x, paired).
- **Unit:** one weekend's total P&L.

## Costs
- **Primary:** taker fee 0.05% plus slippage 0.05% of notional, per leg per fill (each pair pays 4 x 0.10% = 0.40%
  of one leg's notional for a round trip).
- **Stress:** taker fee 0.05% plus slippage 0.15% (0.80% a round trip).
- Funding as settled (BN November estimated). Liquidation fee 1% (A).

## Control
- **Cash** for both (both books are market-neutral by construction: the same asset long and short).
- **Information:** the all-pairs gross spread, the mean of |S| over every eligible pair-day, and the share of
  pair-days with |S| >= 0.25 (A); the mean |g| of all eligible names (B).

## Gates (a candidate passes only if all hold)
1. **Luck.** A: t of the daily units, clustered by ISO week, >= 2.45. B: t of the weekend units >= 2.47.
2. **Stress.** Net over the window at stress costs > 0.
3. **Money.** Net at primary costs >= +5% a month on $1,000 (A: total / 1,000 / (109 / 30.44); B: total / 1,000 /
   (window from the first Sunday to the last exit, in months)).
4. **Not one bet.** Without the single best pair (A: the instrument with the largest total P&L; B: likewise),
   net >= +2.5% a month.
5. **Stability.** The second half of the window (A: decisions from 10-02; B: the last 8 weekends) is net positive at
   primary costs.

**Void:** A is void if fewer than 10 pairs pass identity, or if PM funding is missing for more than 5% of the hours a
held pair is held. B is void if fewer than 10 weekends have at least one position.

## Power before data
- A: 109 daily units in about 16 week clusters. With 16 clusters, t >= 2.45 at 80% power needs a weekly Sharpe of
  about 0.82. Money: a full book (5 pairs, $2,000 a leg) at 30% a year gross makes 5% a month before costs, so A can
  pass the money gate only if PM's spreads over BN reach about 30% a year or more on the pairs it holds.
- B: 16 weekends. t >= 2.47 at 80% power needs a per-weekend Sharpe of about 0.83. Costs need |g| above about
  0.4% before any profit.
- **Registration** (if a candidate passes): a forward stage of at most 42 days holds 6 weeks (6 weekends for B), so
  80% power for t >= 2.0 needs a weekly (per-weekend) Sharpe >= 1.16 in the replay. A candidate below that is
  recorded as dev-dead for power even if it passes the screen gates.
- Venue: Polymarket Perps' access rules for Daniel's country are not yet checked; a pass must check them before
  registration.

## Information only (never gates)
- A and B by category (crypto, equity, index, commodity) and by month; A on Aug-Oct only (archived BN funding);
  the October estimator check; counts of liquidations; the median PM funding by category.

## Order of work
1. `list`: instruments, mapping, BN listing, `universe.json`.
2. `pm`: PM candles (07-25 .. 11-25) and funding (08-01 .. 11-25) to `logs/` (git-ignored).
3. `bn`: BN candles, archived funding, premium-index files to `logs/`.
4. `sim`: identity, both rules, gates, `results.json`, printed once.
