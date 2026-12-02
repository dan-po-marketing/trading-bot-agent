# Screen 29 (2026-12-02): linked contracts on Kalshi, crossed nested strike ladders

Written 2026-12-02 by the director before any price, quote, trade or result of this screen was read. The two probes in
this folder (`probe.py`, `probe2.py`) read listing fields only: strike types, strikes, open and close times, titles,
rules text and series fee settings. Every number the rules use is in this file and in `params.json`.

## Why this screen
- **Reason:** `next screen: S = 29, bar t >= 2.60` (√(2 ln 29) = 2.595, rounded up to 2.60).
- **Family F** (locked arbitrage inside one venue) is the best-ranked family with a design that passes the five rules
  (map, log 2026-12-02: F 0.17; C, A, D, H, K, B, M and O rank higher but have no design, reports 11-28..12-02). The
  lead directive (`reports/lead-20261201.md`, item 2) left "linked contracts" standing for one screen at most: only
  pairs whose rules make one outcome imply the other, filled one recorded step after the signal.
- **Mechanism not yet in `knowledge/strategies.md`:** strategy 15 scanned Polymarket's NO baskets and date ladders live.
  No row tested Kalshi's nested strike ladders (Kalshi is a charter venue since 2026-11-30): markets of one event with
  the same rules except a threshold, so that YES above the higher threshold implies YES above the lower one.
- **Sub-family rule:** the last two rows of `strategies.md` are #43 (Polymarket stock binaries) and #44 (Kalshi YES
  premium), two different sub-families, and neither is this one.

## Mechanism
In one Kalshi event, "above X2" and "above X1" with X2 > X1 and otherwise identical rules are nested: YES on the higher
strike (call it A) implies YES on the lower one (B). So no trader should pay more for A's YES than for B's YES. When
A's best YES bid exceeds B's best YES ask by more than both taker fees, a taker can:
- buy one YES contract of B at its ask, and
- sell one YES contract of A at its bid, which on Kalshi is buying one NO contract of A at 1 − bid.

The pair pays $1 if both settle YES or both settle NO, and $2 if the outcome falls between the strikes (B YES, A NO).
It never pays less than $1, and it costs less than $1. So its gain is locked at the fill, plus a free extra dollar when
the outcome lands between the strikes. The same holds for "below X" ladders with the order of strikes reversed.

- **Who pays:** whoever leaves a resting order on one strike at a price that contradicts a neighbouring strike of the
  same event: a retail limit order left standing, or a market maker that moved one strike of a ladder and not another.
- **The number that shows they stopped:** `signal_rate` (crossed nested pairs after fees per 1,000 ladder
  event-hours at the hourly quote) and `survival` (the share of selected signals still crossed after fees one hour
  later). If either falls to about zero, nobody is paying.
- **Why it could fail:** #15 found that Polymarket's locked gaps lasted under one 10-minute scan, and #27 and #33 found
  that gains settled by public data are taken within minutes. Kalshi's ladders are quoted by market makers. And every
  order on Kalshi pays a fee rounded up to the cent, so a one-contract pair needs a gap of at least 2-4¢.

## Data
All keyless from a GitHub runner (`api.elections.kalshi.com/trade-api/v2`, `knowledge/LEARNINGS.md`, "Ops").
- **Series:** `GET /series` (pages of 1,000): `ticker`, `category`, `fee_type`, `fee_multiplier`.
- **Markets:** `GET /markets?status=settled&mve_filter=exclude&min_close_ts&max_close_ts&limit=1000` in 6-hour slices of
  close time, with cursors. Fields used: `ticker`, `event_ticker`, `market_type`, `strike_type`, `floor_strike`,
  `cap_strike`, `custom_strike`, `rules_primary`, `open_time`, `close_time`, `settlement_ts`, `result`,
  `settlement_value_dollars`. The series of a market is the first part of its event ticker.
- **Quotes:** `GET /markets/candlesticks?market_tickers=<≤100>&start_ts&end_ts&period_interval=60` (hourly candles; at
  most 10,000 ticker-periods a request). Each candle has `end_period_ts` (the inclusive end of its hour) and the YES
  bid and YES ask as open, low, high and close (`yes_bid.close_dollars`, `yes_ask.close_dollars`). Candles exist for
  hours in which the quote or a trade changed, so the standing quote at time T is the close of the candle with the
  largest `end_period_ts` ≤ T. The candles carry no sizes.
- **Point in time:** a decision at hour H uses only candles whose period ended at or before H; the fill uses candles
  that ended at or before H + 1 h. Results and settlement values are read only to score positions after the fill.
- **Window:** decision hours from **2026-11-24 00:00 UTC** to **2026-12-01 00:00 UTC** (7 days), on markets that
  closed in the same window. All of them had settled before this screen was written. For each event the candle
  request starts at the later of its first eligible market's open (rounded down to the hour) and 2026-11-23 00:00 UTC,
  and ends at its last eligible market's close (rounded up to the hour, at most 2026-12-01 00:00 UTC).
- Raw downloads go to the git-ignored `logs/screen-2026-12-02-linked-contracts/`; the folder keeps the fills and
  results. A cut run resumes from the files already written.

## Rules
1. **Eligible market:** settled, not a parlay, `market_type` binary (or absent), `strike_type` one of `greater`,
   `greater_or_equal`, `less`, `less_or_equal`, its strike present (`floor_strike` for the first two, `cap_strike` for
   the last two), `close_time` in [2026-11-24 00:00, 2026-12-01 00:00) UTC, and at least one decision hour possible
   under rule 3.
2. **Ladder group:** eligible markets of one event with the same `strike_type`, the same `rules_primary` after every
   number in it is replaced by `#` (the regular expression `[-+]?\$?\d[\d,]*(?:\.\d+)?`), and the same `custom_strike`
   (canonical JSON). A group is a ladder if it holds at least 2 markets and no strike appears twice; a group with a
   repeated strike is dropped whole, because it mixes underlyings.
3. **Pairs and decision hours:** every two markets of a ladder form a nested pair (A ⊂ B): for `greater` and
   `greater_or_equal`, A has the higher `floor_strike`; for `less` and `less_or_equal`, A has the lower `cap_strike`.
   A decision hour H is a full UTC hour with 2026-11-24 00:00 ≤ H < 2026-12-01 00:00, after both markets opened
   (`open_time` < H), and with H + 1 h strictly before both markets' `close_time`.
4. **Quotes:** bid(m, T) and ask(m, T) are the closing YES bid and YES ask of market m's last hourly candle with
   `end_period_ts` ≤ T (within the request window of the Data section). A bid is valid when 0 < bid < 1; an ask is
   valid when 0 < ask < 1.
5. **Fee:** fee(p) = ⌈100 × 0.07 × mult × p × (1 − p)⌉ ÷ 100 dollars for one contract at price p, where mult is the
   series' `fee_multiplier` (1 when the series is missing). Kalshi charges takers 0.07 × C × p(1 − p) times the
   series multiplier and rounds each order's fee up to the cent; the taker part is the same for `quadratic` and
   `quadratic_with_maker_fees` series. Buying NO at q = 1 − bid costs fee(q) = fee(bid).
6. **Signal at H:** for a nested pair with valid bid(A, H) and ask(B, H),
   g(H) = bid(A, H) − ask(B, H) − fee(ask(B, H)) − fee(bid(A, H)). The pair signals when g(H) > 0.
7. **Selection at H, per event:** among signalling pairs whose two markets are both unused (rule 9), in order of g(H)
   from largest to smallest (ties: A's ticker, then B's ticker, alphabetically), pick pairs greedily so that no market
   appears twice at H.
8. **Fill at H + 1 h:** a selected pair fills only if bid(A, H + 1 h) and ask(B, H + 1 h) are valid and
   g(H + 1 h) > 0, computed as in rule 6 from those quotes. It then buys one YES contract of B at ask(B, H + 1 h) and
   one NO contract of A at 1 − bid(A, H + 1 h). A selected pair that does not fill leaves both markets unused.
9. **Stake and capacity:** one contract a leg, and each market is used at most once over its life (as A or as B). The
   hourly record has no sizes, so one contract is all it shows at a quote, and a crossed quote that stands for hours
   may be the same resting order. A forward design would read sizes from the live book; this screen does not.
10. **Bank:** $1,000 of cash. A fill costs ask(B) + (1 − bid(A)) + both fees at the fill; it is skipped if the cash is
    short. The cost comes back with the payout at the later `settlement_ts` of A and B (if a market has none, its
    `close_time` + 24 h). Fills are applied in order of H, then by rule 7's order.
11. **Payout:** pay(m) = 1 if `result` is "yes", 0 if "no", otherwise `settlement_value_dollars` (a scalar or void
    settlement). The pair pays pay(B) + 1 − pay(A). P&L = payout − cost. A market with neither a yes/no result nor a
    settlement value is scored at the pair's worst case (pay(B) = 0, pay(A) = 1), and `unknown_settlement` counts it.
12. **Units:** a unit is one series on one UTC date of H (series-date). A unit's P&L is the sum of its pairs' P&L. Units
    with no fill do not count.

## Costs
- **Primary:** fills at the next hour's standing quotes (rule 8), Kalshi's taker fee per order rounded up to the cent
  (rule 5). No other fee: Kalshi charges nothing to settle.
- **Stress:** every leg 1¢ worse at the fill: B bought at ask + 1¢ and A's NO bought at 1 − (bid − 1¢), with fees
  recomputed at those prices. The same fills as primary.
- **Information only (no gate):** the same fills with the fee not rounded (0.07 × mult × p(1 − p) per contract, as for
  a large order), and a second run of rules 6-12 with the unrounded fee in the signal and fill conditions. They show
  whether a size-aware design could find more than the one-contract rule.

## Control
Cash: the luck gate tests the mean unit P&L against zero. A locked pair cannot have a "random side" placebo; holding
cash is the alternative a trader has.

## Bar
Gates (`gates.json`), as `screens/README.md` requires:
- **luck:** t ≥ 2.60, the mean series-date P&L at primary costs divided by its standard error, over units with a fill.
- **stress:** `stress_pct_month` > 0.
- **money:** `pct_month` ≥ 5.0: 100 × total primary P&L ÷ $1,000 × 30.4375 ÷ 7.
- **one_bet:** `pct_month_without_best` ≥ 2.5: the lowest `pct_month` after removing, one at a time, the best
  series-date unit, the best series, the best event and the best decision date.
- **Void:** fewer than 30 units.
- **Real, too small:** t ≥ 2.60 and 0 < `pct_month` < 5.0.
- **Edge cases of t** (the verdict needs a finite number): with fewer than 2 units `results.json` writes t = 0 (the
  screen is then void by its units); if the unit P&Ls have no spread at all, t = 1,000,000 when their mean is
  positive and 0 otherwise. With no fill at all, every money metric is 0.

## Power
- **This screen:** a locked gain has little spread. If crossed pairs survive an hour on 30 or more series-dates, the
  luck gate is easy, and the money gate binds: with one contract a market, +5% a month on $1,000 needs about $11.50
  a week, about 380 fills a week at a net 3¢. The screen tells whether such a rate exists at one contract.
- **A forward stage (registration condition 3), from this screen's own units:** units needed =
  ((2.0 + 0.84) × sd ÷ mean)², with sd and mean of one series-date unit at stress costs; the luck bar for the next
  registration is 2.0 (N = 3). `results.json` reports it, with the days a stage needs at this screen's rate of units.
  A forward design would see quotes only at the lab's ticks (2-10 hours apart) or through a recorded set of Kalshi
  books (a Mac session); `results.json` also reports the rule restricted to decision hours divisible by 4 (UTC) as a
  rough picture of the tick rate.

## What each verdict means
- **PASS:** the three registration conditions are checked in the same run; with fewer than 50 units the same frozen
  protocol must first pass again on unseen dates. A forward design needs Kalshi's live book with sizes at a decision
  read and a fill read at least 5 minutes later.
- **FAIL with the luck gate passed and `pct_month` > 0 (`small`):** crossed nested ladders exist and survive an hour,
  but a one-contract stake cannot reach the bar; the next step would be a measurement of sizes, not another screen.
- **Any other FAIL, or VOID:** family F's last candidate is closed at the speed the lab can act.

## Information only (no gate)
Signals, selections, fills, `signal_rate`, `survival`; the mean gain at the decision and at the fill; the locked part
and the between-strikes part of the P&L; results by category and by series; how many later hours each filled pair
stayed crossed (up to 48); pairs whose results broke the nesting (A YES and B NO, which rule 2 should make
impossible); t by date; the cash constraint's skips.
