# E3: Kalshi sports favourites at a 90-98¢ ask, before the game (family E)

Written 2026-11-22 by the director, after the development screen `screens/2026-11-22-kalshi-maker/` (rule E) and
before any forward data. Every number below is in `params.json`, frozen with this file.

## Hypothesis
**The favourite-longshot bias at the top of the price range, on Kalshi.** Before a game starts, the side of a Kalshi
game market that asks 90-98¢ wins more often than its ask plus the taker fee implies. Buying it and holding to the
result earns money.

**Who pays, and why they keep paying:**
- **Longshot buyers.** On Kalshi's game markets about 80% of taker volume buys YES (probe 2026-11-22: NBA 3,773 of
  4,532 trades, NFL 24,362 of 30,000), much of it on underdogs. Their demand lifts the cheap side and depresses the
  favourite.
- **Holders of the favourite** who sell before the game to free capital.

**Evidence for:** Bürgi, Deng & Whelan (CEPR DP 20631, 2025; 300,000+ Kalshi contracts): low-priced contracts lose,
high-priced contracts win more often than priced and earn small positive returns.

**Evidence against:**
- Polymarket favourites lost in the lab's screens (`knowledge/strategies.md` #14, #16), although those replays saw
  midpoints, not asks.
- This rule's own development screen was only break-even. Over 29 days and 350 games it made +0.27% a dollar after
  fees (t 0.21), and −0.79% at stress costs (`dev.json`).

The stage therefore tests whether a premium the size Bürgi et al. report (about +3% a dollar at 95¢) exists on fresh
games. **Deployability:** Kalshi serves US residents only, so a pass may not be usable by Daniel as it stands.

## Data
Kalshi's public trade API (`https://api.elections.kalshi.com/trade-api/v2`) is keyless and answered from a GitHub
runner on 2026-11-21 and 2026-11-22 (`screens/2026-11-21-kalshi-probe/`, `screens/2026-11-22-kalshi-maker/probe*.py`).
The lab caps it at 15 requests a second; Kalshi's basic tier allows 20 (`lab/common.py`).
- **Markets:** `GET /markets?series_ticker=S&min_close_ts=…`, any status, for the six series in `params.json`:
  - KXNBAGAME, KXNHLGAME, KXNCAAMBGAME, KXNCAAFGAME, KXNFLGAME and KXEPLGAME;
  - one event per game, with one market per team (and one for the draw in soccer);
  - all six have `fee_type` `quadratic_with_maker_fees` and `fee_multiplier` 1.
- **E**, the market's `occurrence_datetime`, is the game's expected end. In-play volume starts about 3 h before it
  (`probe2.py`), so a decision at or before E − 5 h is before the game.
- **Quote at hour t:** from `GET /series/S/markets/T/candlesticks?period_interval=1`, the `yes_bid.close` and
  `yes_ask.close` of the last 1-minute candle ending at or before t. It is published once the minute closes, so it is
  known at t. Ticks catch up past hours from these candles.
- **Result:** `GET /markets/T`. `result` is yes or no; a void game settles at `settlement_value_dollars` a YES contract.

## Rules
1. **Decision hours.** Every full UTC hour t after registration, for each market of the six series with
   E − 29 h < t ≤ E − 5 h and `open_time` ≤ t ≤ `close_time`. A tick processes, oldest first, every hour
   t ≤ now − 15 min not processed before (a cursor), at most 48 hours per tick.
2. **Quote.** The YES bid yb and ask ya at t (Data). The market is skipped at t if there is no candle, or if yb ≤ 0,
   ya ≥ 1 or ya ≤ yb.
3. **Side.** The expensive side is YES if (yb + ya) ÷ 2 ≥ 0.5, with bid yb and ask ya. Otherwise it is NO, with bid
   1 − ya and ask a = 1 − yb.
4. **Eligible.** The side's ask a is within [0.90, 0.98], and the game (event) has no position yet in this
   experiment. Each game is bought at most once, ever.
5. **Choice.** Among a game's eligible markets at t, take the lowest ask, then the first ticker.
6. **Capacity.** Skip the buy if 50 positions (`max_open`) occupy places at t. A position occupies a place from its
   decision hour until its game's E + 2 h (`settle_hours`). This keeps the $1,000 bank funded at $20 a position.
7. **Buy** $20 (`stake_usd`) of the side at a: contracts = 20 ÷ a, plus the fee (Costs).
8. **Hold** to the result. The position pays $1 a contract if its side won. A void game pays the settlement value.
   There are no stops and no early exits.
9. **Accounting.**
   - The bank is $1,000.
   - A position's P&L is contracts × payout − cost − fee.
   - Open positions are marked at their side's best bid, as last read at a tick.
10. **The stage** runs 21 days (`forward_days`) from registration, and positions are bought only within it.
    - It closes at the first tick at or after its end, and open positions are marked at their best bid then.
    - Resolutions recorded after the close never change the stage's result.
    - A confirming stage repeats these rules over its own window, read from `confirm_start` in `lab/registry.json`,
      with only its own positions.

**Differences from the development screen,** all fixed before any forward data:
- the capacity rule 6 (the screen had no cap, and its open stakes peaked at $1,284);
- void games are held and settled at their value. The screen dropped them; `void_check.py` found one it would have
  bought, at −6.4%.

## Costs
- **Fee, primary:** Kalshi's taker fee, 0.07 × contracts × a × (1 − a), unrounded. That is about 0.35% of the stake at
  a 95¢ ask.
- **Spread:** paid in full, because every buy fills at the ask.
- **Slippage:** none at primary. $20 is about 21 contracts at the best ask.
- **Stress:** the fee rounded up to the whole cent per position (Kalshi rounds up), plus 1¢ a contract
  (`stress_extra_per_contract`).
- **Not charged:** deposit and withdrawal costs.

## Control
**Cash, at 0%.**
- If prices were calibrated, each position's expected net would be minus its fee. Beating 0 is therefore stricter
  than beating the calibrated-price null.
- **The test statistic** is the t of resolved positions' net returns per dollar, (payout − cost − fee) ÷ (cost + fee).
  There is one position per game, so the units are games, and games are treated as independent.
- `metrics` also reports the calibration gap, win rate − average price, with its t.

## Bar
**The luck bar** uses N = the number of experiments ever registered: 2 at registration (E1, E3), so
max(2.0, √(2 ln 2)) = 2.0. It is recomputed if more experiments are registered before the verdict.

Over the 21-day stage, at primary costs, every condition must hold:
1. **Money:** net on the $1,000 bank ≥ +3.5% (+5% a month, pro-rated), with open positions at their bid.
2. **Not luck:** the t (Control) ≥ max(2.0, √(2 ln N)).
3. **Not one bet:** net without the single best game ≥ +1.75% (+2.5% a month, pro-rated).
4. **Not just exposure:** no position holds an asset. The exposure is the game's outcome itself, and P&L by series is
   reported (`pnl_by_series`).

**"Real, too small":** t ≥ 2.0 and net > 0 at stress costs, with condition 1 failing.

## Falsifier
From stage day 7, `metrics` sets `falsified` if all three hold:
- at least 100 positions (`falsifier_min_resolved`) have resolved;
- the bank's net is below 0;
- the resolved favourites won less often than their average price.

That is the opposite of the hypothesis, after enough games to see it.

## Early stop
`step` records both tests once per checkpoint, in `state/checkpoints.jsonl`.
- **When:** at the first tick at or after stage days 7 and 14 (`checkpoint_days`).
- **On what:** the book as it stands then, at primary costs, with open positions at their bid.
- `metrics` raises the flags from the latest checkpoint of the current stage.

**Early pass (`early_pass`):** at a checkpoint with e days elapsed, all of these hold:
- net on the bank ≥ +5% × e ÷ 30 (`money_bar_month`);
- net without the best game ≥ +2.5% × e ÷ 30 (`wo_best_bar_month`);
- t ≥ max(2.0, √(2 ln N)) + 1.0 (`early_pass_luck_add`), with N the experiments registered at that moment.

**Futility (`futile`):** evaluated only with at least 60 resolved positions (`futility_min_resolved`).
- m is the mean per-dollar net of resolved positions, and se is its standard error.
- The optimistic edge is e⁺ = m + 1.3 × se (`futility_z`).
- The pace is the dollars staked so far ÷ the days elapsed.
- The projected end net = (realized P&L + e⁺ × (stakes in open positions + pace × days left)) ÷ $1,000.
- The flag is raised if the projected end net is below +3.5%, the stage's money bar.

## Power
- **Units:** resolved positions, one per game.
- **Supply:** the screen bought 350 games in 29 days, about 12 a day, 289 of them men's college basketball. The test
  run on 2026-11-22 bought 14 in the 8 hours before 02:00 UTC, a busy Saturday. Over 21 days expect about 200-300.
  College football ends in early December and basketball schedules fill, so the mix shifts toward basketball.
- **Noise:** a $1 bet at price a has a per-dollar standard deviation of √(a(1 − a)) ÷ a, about 0.24 at the screen's
  mean ask of 0.944. With 250 games the standard error is about 0.24 ÷ √250 ≈ 1.5% a dollar.
- **Detectable edge:** t = 2 needs about +3.1% a dollar, and 80% power needs about +4.4%.
  - A premium the size Bürgi et al. report (95¢ contracts winning about 98%, about +2.8% after the fee) would be seen
    with about 45% power.
  - The screen's +0.27% cannot be detected, and would end as "done".
- **Money is not the binding condition.** About $5,000 staked over the stage earns +3.5% of the bank at +0.7% a
  dollar, so the t binds.
- **Why 21 days and not 42:** 42 days would lower the t = 2 threshold only to about +2.2% a dollar, still far above
  the screen's estimate, and would double the slot time for about 1.5 times the chance of a pass.
- **What it cannot detect:** an edge below about +2% a dollar. That would show as "real, too small" at best.

## Stop
- The stage ends 21 days after registration, with checkpoints after days 7 and 14.
- The observer judges at the flags and at the end, against the Bar.
- A pass starts a 21-day confirming stage with the same files.
- Otherwise the experiment closes, and its open positions stay marked at their bid as of the close.
