# E5: Claude forecasts new short-dated Polymarket questions in their first day (the short-hold twin of E4, family D)

Written 2026-12-04 by the director, before any forward data, at the request of lead directive 2
(`reports/lead-20261204.md`, "Next" item 3).

Every number below is in `params.json`, frozen with this file. There is no development replay, because a model asked
today about past questions knows how they ended; the experiment runs forward only.

`exp.py` is E4's code, unchanged except for its docstrings (`diff` against `experiments/E4-llm-early/exp.py` shows
only those). Every difference is in `params.json`:

| Parameter | E4 | E5 |
|---|---|---|
| Life after the tick (`life_min_days`, `life_max_days`) | 14-150 days | **1-13 days** |
| Buffer before the stage end (`end_buffer_days`) | 14 days | 3 days |
| Stage (`forward_days`) | 180 days | 120 days |
| Bank and cap on open positions (`bank_usd`, `max_open_usd`) | $1,000 | $400 |
| Checkpoints | days 7-175 | days 7-119 |

The prompt, model, 6¢ threshold, exclusions, $5 stake, books and fill rule are E4's.

**Why a twin.**
- E4's questions live 14-150 days, so its positions take about 45 days to resolve, and its 300th unit resolves near
  day 135.
- The same rule on questions that end within 13 days resolves in about a week. It reaches the same unit count in
  about 3-4 months, and it tests the rule where most new questions live: the median life of new question markets in
  the 12-03 survey was 8.4 days.
- **One arm, not two.** The directive allowed two arms split by id parity, one forecast against the median of three,
  if the flow allowed. Two arms need about 600 resolved bets within 90 days, and the survey (Power) supports about
  300, so E5 has one arm: E4's single forecast.

## Hypothesis
**A new question's first price is rough, and a frontier model with web search can beat it, also for questions that
end within two weeks.**
- In its first 24 hours a new Polymarket question has few traders. The price is set by the market maker who listed
  it and a handful of early takers, before news and base rates are worked through.
- Claude Opus 5.5 with web search, forecasting blind (no market prices), estimates each market's YES probability.
  When its estimate beats the price of buying a side by at least 6¢ after the fee, the experiment buys $5 of that
  side and holds it to the result.

**Who pays, and why they keep paying:**
- **Early makers and takers** who price a new question before researching it. New short-dated questions arrive every
  weekday (Power), so the supply renews itself.
- **Liquidity is thin early,** so mispricings are not arbitraged away at once.

**Evidence for:** TimeSeek (arXiv 2604.04220, ICLR 2026) studied 150 Kalshi binary markets with 10 frontier models.
Claude Opus 4.5 with web search had a Brier skill score against the market price of +0.167 at 1% of a market's life
and +0.059 at 25%.

**Evidence against:**
- For a question that lives 7 days, its first 24 hours are 0-14% of its life, later than E4's 1-7%. TimeSeek's skill
  falls with the share of life elapsed: −0.136 at 50%, and −0.068 pooled. TimeSeek also charged no spread or fee.
- Short-dated questions are often about scheduled events whose facts are public, where the first price may already be
  close.
- The lab's own blind LLM tests found nothing: strategy 12 and strategies 22-24. All were far too small to see a real
  edge.
- The price we pay is an ask, often several cents above the midpoint the papers compare against.

## Data
All are keyless public APIs, read at the tick, as in E4. The decision uses only what is read before it.
- **Listing:** gamma `GET https://gamma-api.polymarket.com/markets?closed=false&start_date_min=…&start_date_max=…`.
  - It runs in 3-hour slices covering the 24 hours before the tick, 100 rows a page.
  - A slice that reaches gamma's 2,100-row offset cap is split in two.
  - Only open markets are listed: gamma answered HTTP 500 to `closed=true` with a start-date window on 2026-12-03.
    The markets this rule needs end at least 1 day after the tick, so they are still open. A market resolved early
    cannot be bought anyway.
  - Fields used: `id`, `question`, `description`, `startDate`, `endDate`, `outcomes`, `clobTokenIds`, `conditionId`,
    `events[0].id` and `.title`, `enableOrderBook`, `active`, `closed`, `acceptingOrders`, `feeSchedule`,
    `sportsMarketType`, `gameStartTime`.
- **Books:** CLOB `GET https://clob.polymarket.com/book?token_id=<YES token>`, sorted locally with bids and asks each
  best first.
  - A NO ask is 1 − a YES bid, with the same size.
  - Every book read is recorded with its time.
- **Results:** CLOB `GET https://clob.polymarket.com/markets/<conditionId>`.
  - A closed market pays $1 a share to the token flagged `winner`.
  - A closed market with neither flag, both token prices at 0.50, and orders no longer accepted is a 50-50 resolution.
    It pays $0.50 a share to each side.
- **The model:** `c.llm` (`lab/common.py`) runs one headless `claude -p` call: `claude-opus-5-5`, effort high,
  WebSearch and WebFetch, a $1.50 budget and a 540-second timeout.
  - WebFetch is denied on prediction-market, odds and bookmaker domains (`deny_domains`, with their `www.` forms).
  - The prompt names no price and asks the model not to look up odds. Search snippets may still show a price. That can
    only pull the forecast toward the price, which means fewer bets, not a false edge.
- **The CLI:** on a GitHub runner, `exp.py` installs the Claude CLI the same way the lab does for roles, when it is
  missing. If it is still missing, the tick forecasts nothing and records `llm_unavailable`.

## Rules
E4's rules 1-13, with E5's numbers.
1. **Listing.** At each tick, list the open markets whose `startDate` is within the last 24 hours (`window_hours`).
2. **Eligible market.** All of these hold:
   - its outcomes are exactly Yes and No, with two CLOB tokens;
   - its order book is enabled, and it is active, not closed, and accepting orders;
   - it is not sports: no `sportsMarketType` or `gameStartTime`, and the event title and question match none of the
     `exclude` patterns (`sports`; `asset_price`, which covers price ladders, "Up or Down" and crypto prices;
     `weather`; `mention`, which covers word and post counts);
   - its `endDate` is **between 1 day (`life_min_days`) and 13 days (`life_max_days`) after the tick**, and at least
     3 days (`end_buffer_days`) before the stage ends.
3. **Events.** Eligible markets are grouped by event (`events[0].id`).
   - Each event is forecast at most once, ever.
   - Events not yet forecast are taken newest first, by their earliest market's `startDate`, then by event id.
   - An event can also have markets that end 14 days or more after the tick, which E4 may forecast. E5 sees only its
     own 1-13-day markets, and the two experiments are judged separately.
4. **Caps.**
   - At most 4 events a tick (`forecasts_per_tick`), and 12 a UTC day (`forecasts_per_day`).
   - No new event is started once fewer than the model's timeout plus 120 seconds remain of the tick's 960-second
     budget (`tick_budget_s`).
5. **First book read (S1).** Read the YES book of each of the event's eligible markets, at most the 30 with the
   lowest ids (`max_markets_listed_per_event`).
   - Keep a market if its book is two-sided, its spread is above 0 and at most 6¢ (`max_spread`), and its midpoint is
     between 0.05 and 0.95.
   - Keep at most 12 markets (`max_markets_per_event`): the tightest spreads, then the lowest ids.
   - For each kept market, record the walked ask of each side for $5 (`stake_usd`): YES from the YES asks, NO from
     the YES bids.
   - An event with no kept market is not forecast at this tick. It may be tried again at a later tick while its
     markets are within the 24-hour window.
6. **Forecast.** One model call for the event, giving its title and, for each kept market, the id, question,
   scheduled end and rules (the first 700 characters of `description`). The prompt is E4's.
   - The answer's last `{"forecasts": [...]}` JSON gives `p_yes` for each id. Values outside 0-1 and unknown ids are
     dropped.
   - A call with no usable value is recorded as `no_forecast`.
   - A call that fails before spending anything (no login, no CLI) is not recorded, and the event may be tried again.
   - A call that times out counts as spent.
7. **Choice.**
   - For each kept market with a forecast, and each side whose S1 walked ask a is between 0.35 and 0.92
     (`side_ask_min`, `side_ask_max`), the edge is q − a − fee(a). Here q is p_yes for YES, or 1 − p_yes for NO.
   - Take the largest edge if it is at least 6¢ (`theta`). An exact tie goes to the market id that sorts last as
     text, then YES before NO.
   - Otherwise the event is recorded as `no_edge`.
8. **Second book read (S2) and fill.**
   - At least 300 seconds (`fill_wait_s`) after S1, and after the forecast has returned, read the chosen market's
     YES book again and walk $5 on the chosen side.
   - Fill there if the walked price is at most the S1 walked ask + 1¢ (`fill_tolerance`).
   - Otherwise record `missed_thin_book` or `missed_price_moved`. Missed events are never retried.
9. **Capacity.** Skip a fill if the open positions' cost plus fees, plus $5, would exceed **$400** (`max_open_usd`).
   It is recorded as `capacity`. The bank funds every position.
10. **Position.**
    - shares = 5 ÷ fill price; cost $5; fee = shares × fee(fill price) (Costs).
    - Hold to the result, with no stops and no early exits.
    - One position per event.
11. **Accounting.**
    - The bank is **$400**, the cap on capital at work (charter, Pass condition 1, as amended 2026-12-04).
    - A position's P&L is shares × payout − cost − fee.
    - Open positions are marked at their side's best bid as last read at a tick (YES: the best YES bid; NO: 1 − the
      best YES ask).
12. **Resolution checks.** At each tick, check every open position's market, and every forecast market whose
    scheduled end has passed, oldest first, up to 400 a tick in total.
13. **The stage** runs **120 days** (`forward_days`) from registration.
    - New positions stop by themselves about 4 days before the end, because no market then meets rule 2.
    - The stage closes at the first tick at or after its end, and open positions are marked at their bid then.
    - Resolutions recorded after the close never change the stage's result.
    - A confirming stage repeats these rules over its own window, from `confirm_start` in `lab/registry.json`, with
      only its own forecasts and positions.

## Costs
As in E4:
- **Fee, primary:** each market's taker fee from gamma's `feeSchedule`, rate × (p(1 − p))^exponent a share at fill
  price p. The exponent is 1 when none is listed, and the rate is 0.05 when none is listed (`default_fee_rate`). At
  p = 0.5 and rate 0.05 the fee is 2.5% of the stake.
- **Spread:** paid in full, because every buy fills at the ask.
- **Slippage:** the $5 is walked through the S2 book.
- **Stress:** 1¢ more a share on every position (`stress_per_share`), about 1.5-4% of the stake.
- **Funding:** none (paper cash).
- **Model calls:** not charged to P&L. They are counted in the lab's spend and reported as `llm_cost_usd`.

## Control
**Cash, at 0%,** as in E4.
- If prices were calibrated at the ask, each position's expected net would be minus its spread and fee, so beating 0
  is stricter than beating a calibrated-price null.
- **The test statistic** is the t of resolved positions' net returns per dollar, (payout × shares − cost − fee) ÷
  (cost + fee). With one position per event, the units are events, treated as independent.
- **Reported for information, not part of the bar:**
  - `brier_vs_mid`: for each forecast event, the mean over its resolved markets of (p_yes − y)² − (S1 midpoint − y)²,
    with its t.
  - `placebo`: per forecast event, one side picked by a hash of the event id among the S1 sides priced 0.35-0.92,
    with its net per dollar at the S1 walked ask and fee.

## Bar
**The luck bar** uses N = the number of experiments ever registered: 4 with this one (E1, E3, E4, E5), so
max(2.0, √(2 ln 4)) = 2.0. It is recomputed if more experiments are registered before the verdict.

Over the 120-day stage, at primary costs, every condition must hold:
1. **Money:** net on the $400 bank ≥ +20% (+5% a month, pro-rated), i.e. $80, or $20 a month, with open positions
   at their bid.
2. **Not luck:** the t (Control) ≥ max(2.0, √(2 ln N)).
3. **Not one bet:** net without the single best event ≥ +10% (+2.5% a month, pro-rated), i.e. $40.
4. **Not just exposure:** positions hold event outcomes, not an asset. Each event's exposure is that question alone,
   and P&L is reported by side (`pnl_by_side`).

**"Real, too small":** t ≥ 2.0 and net > 0 at stress costs, with condition 1 failing.

## Falsifier
As in E4. `metrics` sets `falsified` if either holds:
- **The model is worse than the price:** at least 100 forecast events have a resolved market
  (`falsifier_min_events`), and the t of `brier_vs_mid` is ≥ +2.0 (`falsifier_brier_t`).
- **The bets lose:** at least 60 positions have resolved (`falsifier_min_positions`), with a mean of −10% a dollar or
  worse (`falsifier_mean_per_usd`) and t ≤ −2.0 (`falsifier_money_t`).

## Early stop
As in E4, with E5's days. `step` records both tests once per checkpoint, in `state/checkpoints.jsonl`:
- **When:** at the first tick at or after each stage day 7, 14, …, 119 (`checkpoint_days`).
- **On what:** the book as it stands, at primary costs, with open positions at their bid.
- **Minimum:** both tests need at least 30 resolved positions (`min_units_for_flags`).

**Early pass (`early_pass`):** at a checkpoint with e days elapsed, all of these hold:
- net on the bank ≥ +5% × e ÷ 30;
- net without the best event ≥ +2.5% × e ÷ 30;
- t ≥ max(2.0, √(2 ln N)) + 1.0 (`early_pass_t_add`).

**Futility (`futile`):**
- The optimistic edge is e⁺ = m + 1.3 × se (`futility_se_mult`), where m is the resolved positions' mean per-dollar
  net and se its standard error.
- New stakes continue at the pace so far until 4 days before the end (`life_min_days` + `end_buffer_days`).
- The projected end net is (realized P&L + e⁺ × (open stakes + pace × days of new stakes left)) ÷ $400.
- The flag is raised if that projection is below +20%, the stage's money bar.

## Power
- **Units:** resolved positions, one per event. Every position's market ends 1-13 days after its fill and at least
  3 days before the stage ends, so nearly all of them resolve inside the stage.
- **Supply:** from the notes survey `screens/2026-12-03-notes-short-hold-survey/` (2026-12-03 23:49 UTC). It counts
  only: no forecast, no outcome and no profit.
  - **The last 24 hours** (Wednesday to Thursday): 6,243 new Yes/No markets; 277 passed E4's exclusions.
    - **15 events** had a market ending 1-13 days after the survey (71 markets).
    - 10 had a market that rule 5 keeps.
    - **6** had a kept market with a side whose $5 walked ask is 0.35-0.92.
  - **The 7 days before, by day back** (open markets only, so lower bounds): events with a market ending 1-13 days
    after listing numbered 10, 16, 17, 14, 0, 4 and 42, which is 103 in 7 days. The 0 and 4 are the weekend; the 42
    is Friday 11-27.
  - **Life from listing** of these markets: median 7.1 days (p25 6.3, p75 9.1, p90 11.1; 642 markets).
  - **Forecastable events:** with about 40% of events forecastable at a single read, that is about 41 a week, or 5.9 a
    day on average. That is about 6-8 on a weekday and 0-2 on a weekend day. An event without a kept market can be
    retried at later ticks within its first 24 hours, so this is near a floor.
- **Positions:** E4's first 8 forecasts made 6 buys, 1 `missed_price_moved` and 1 `no_edge`.
  - If 50-75% of forecasts buy, that is 2.9-4.4 positions a day, centrally 3.7.
  - Buys are possible on 116 days, giving 340-510 positions, centrally 430.
- **Noise:** sd per dollar 0.61, as E4 measured for sides priced 35-92¢. Rule 7 buys only in that band.
- **Units needed** = ((luck bar + 0.84) × sd ÷ mean)² at stress costs:
  - at +10% a dollar: ((2.0 + 0.84) × 0.61 ÷ 0.10)² ≈ **300**;
  - at +8% a dollar: ≈ 469, beyond the central 430.

  The stage can see an edge of about +9-10% a dollar or more.
- **When the stage holds them:**
  - Central case: the 300th position fills near day 81 and resolves by about day 90, with holds of about 7-9 days.
    This is the directive's "about 300 resolved bets within 90 days".
  - At 2.9 a day: day 103, resolving by about day 112.
  - The stage runs 120 days so that the low end of the flow still holds 300.
- **Bank:** $400.
  - About 3.7 positions a day, each held about 9 days, keep about 33 open on average, which is about $170.
  - High weeks peak near $250-330. A skip at the cap is recorded as `capacity`.
- **Money:** the bar is +20% of $400 = $80 over the stage.
  - With about 430 positions × $5 ≈ $2,150 staked, that needs about +3.7% a dollar at primary costs, far below what
    the luck bar needs. The luck bar binds.
  - At +10% a dollar the stage would make about $215, about $54 a month: +13% a month on the $400 bank.
- **Spend:** E4's first 8 calls cost $1.81 (about $0.23 each).
  - About 6 forecasts a day at that cost is about $10 a week.
  - The cap of 12 a day at the $1.50 call budget bounds it at $126 a week. It is counted in the lab's spend.

## Stop
- The stage ends 120 days after registration, with checkpoints every 7 days.
- The observer judges at the flags and at the end, against the Bar.
- A pass starts a confirming stage with the same files.
- Otherwise the experiment closes. Positions still open at the close stay marked at their bid as of then.
