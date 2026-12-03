# E4: Claude forecasts new Polymarket questions in their first day (family D)

Written 2026-12-03 by the director, before any forward data. Every number below is in `params.json`, frozen with this
file. There is no development replay: a model asked today about past questions knows how they ended, so the idea
cannot be replayed honestly and skips the screen (director role, "Choosing"). It runs forward only.

**Why this idea now:** strategy 12 (`knowledge/strategies.md`) tested blind Claude forecasts late in a market's life
and found nothing. Its revive condition, "early in a market's life (TimeSeek)", is this experiment. It became testable
on 2026-12-01, when the charter allowed stages of up to 180 days (Power).

## Hypothesis
**A new question's first price is rough, and a frontier model with web search can beat it.**
- In its first 24 hours a new Polymarket question has few traders. The price is set by the market maker who listed it
  and a handful of early takers, before news and base rates are worked through.
- Claude Opus 5.5 with web search, forecasting blind (no market prices), estimates each market's YES probability. When
  its estimate beats the price of buying a side by at least 6¢ after the fee, the experiment buys $5 of that side and
  holds it to the result.

**Who pays, and why they keep paying:**
- **Early makers and takers** who price a new question before researching it. New questions arrive every weekday
  (Data), so the supply renews itself.
- **Liquidity is thin early,** so mispricings are not arbitraged away at once: on 1,434 two-sided books of new
  question markets (notes survey, 12-03), the median spread was 11.8¢ and the median dollars at the best ask $11.

**Evidence for:** TimeSeek (arXiv 2604.04220, ICLR 2026): 150 Kalshi binary markets in five categories, 10 frontier
models. Claude Opus 4.5 with web search had a Brier skill score against the market price of +0.167 at 1% of a
market's life and +0.059 at 25%.

**Evidence against:**
- In the same paper the skill turned negative later in a market's life (−0.136 at 50%, −0.829 one day before close)
  and was −0.068 pooled. TimeSeek charged no spread or fee.
- The lab's own blind LLM tests found nothing: strategy 12 (18 forecasts, late life) and 22-24 (two models, 21-26
  bets each). All were far too small to see a real edge.
- The price we pay is an ask, often several cents above the midpoint the papers compare against.

## Data
All keyless public APIs, read at the tick. The decision uses only what is read before it.
- **Listing:** gamma `GET https://gamma-api.polymarket.com/markets?closed=false&start_date_min=…&start_date_max=…`
  in 3-hour slices covering the 24 hours before the tick, 100 rows a page.
  - A slice that reaches gamma's 2,100-row offset cap is split in two.
  - With `closed=true` and a start-date window, gamma answered HTTP 500 on 2026-12-03, so only open markets are
    listed. The markets this rule needs live at least 14 days, so they are still open.
  - Fields used: `id`, `question`, `description`, `startDate`, `endDate`, `outcomes`, `clobTokenIds`, `conditionId`,
    `events[0].id` and `.title`, `enableOrderBook`, `active`, `closed`, `acceptingOrders`, `feeSchedule`,
    `sportsMarketType`, `gameStartTime`.
- **Books:** CLOB `GET https://clob.polymarket.com/book?token_id=<YES token>`, sorted locally (bids best first,
  asks best first).
  - A NO ask is 1 − a YES bid, with the same size: Polymarket matches the two tokens of a binary market against
    each other.
  - Every book read is recorded with its time.
- **Results:** CLOB `GET https://clob.polymarket.com/markets/<conditionId>`. A closed market pays $1 a share to the
  token flagged `winner`. A closed market with neither flag, both token prices at 0.50 and orders no longer accepted
  is a 50-50 resolution, and pays $0.50 a share to each side.
- **The model:** `c.llm` (`lab/common.py`) runs one headless `claude -p` call with `claude-opus-5-5`, effort high,
  WebSearch and WebFetch, a $1.50 budget and a 540-second timeout.
  - WebFetch is denied on prediction-market, odds and bookmaker domains (`deny_domains`, with their `www.` forms).
  - The prompt names no price and asks the model not to look up odds. Search snippets may still show a price. That
    can only pull the forecast toward the price, which means fewer bets, not a false edge.
- **The CLI:** the lab installs the Claude CLI only for roles, which run after experiments in a tick. On a GitHub
  runner, `exp.py` therefore installs it the same way (`npm install -g @anthropic-ai/claude-code`) when it is
  missing. If the CLI is still missing, the tick forecasts nothing and records `llm_unavailable`.

## Rules
1. **Listing.** At each tick, list the open markets whose `startDate` is within the last 24 hours (`window_hours`).
2. **Eligible market.** A market is eligible when all of these hold:
   - its outcomes are exactly Yes and No, with two CLOB tokens;
   - its order book is enabled, and it is active, not closed, and accepting orders;
   - it is not sports. That means no `sportsMarketType` or `gameStartTime`, and the event title and question match
     none of the `exclude` patterns: `sports`, `asset_price` (price ladders, "Up or Down", crypto prices),
     `weather`, or `mention` (word and post counts);
   - its `endDate` is between 14 days (`life_min_days`) and 150 days (`life_max_days`) after the tick, and at least
     14 days (`end_buffer_days`) before the stage ends.
3. **Events.** Eligible markets are grouped by event (`events[0].id`).
   - Each event is forecast at most once, ever.
   - Events not yet forecast are taken newest first, by their earliest market's `startDate`, then by event id
     (TimeSeek's edge was largest at 1% of a market's life).
4. **Caps.**
   - At most 4 events a tick (`forecasts_per_tick`), and 12 a UTC day (`forecasts_per_day`).
   - No new event is started once fewer than the model's timeout plus 120 seconds remain of the tick's 960-second
     budget (`tick_budget_s`).
5. **First book read (S1).** Read the YES book of each of the event's eligible markets, at most the 30 with the lowest
   ids (`max_markets_listed_per_event`).
   - Keep a market if its book is two-sided, its spread is above 0 and at most 6¢ (`max_spread`), and its midpoint
     is between 0.05 and 0.95.
   - Keep at most 12 markets (`max_markets_per_event`): the tightest spreads, then the lowest ids.
   - For each kept market, record the walked ask of each side for $5 (`stake_usd`): YES from the YES asks, NO from
     the YES bids.
   - An event with no kept market is not forecast at this tick. It may be tried again at a later tick while its
     markets are within the 24-hour window.
6. **Forecast.** One model call for the event, giving:
   - the event title;
   - each kept market's id, question, scheduled end and rules (the first 700 characters of `description`).
   The answer's last `{"forecasts": [...]}` JSON gives `p_yes` for each id. Values outside 0-1 and unknown ids are
   dropped. A call with no usable value is recorded as `no_forecast`. A call that fails before spending anything
   (no login, no CLI) is not recorded, and the event may be tried again at a later tick. A call that times out
   counts as spent.
7. **Choice.**
   - For each kept market with a forecast, and each side whose S1 walked ask a is between 0.35 and 0.92
     (`side_ask_min`, `side_ask_max`; the band in which the survey measured a bet's noise, Power), the edge is
     q − a − fee(a). Here q is p_yes for YES, or 1 − p_yes for NO.
   - Take the largest edge if it is at least 6¢ (`theta`). An exact tie goes to the market id that sorts last as
     text, then YES before NO.
   - Otherwise the event is recorded as `no_edge`.
8. **Second book read (S2) and fill.**
   - At least 300 seconds (`fill_wait_s`) after S1, and after the forecast has returned, read the chosen market's
     YES book again and walk $5 on the chosen side.
   - Fill there if the walked price is at most the S1 walked ask + 1¢ (`fill_tolerance`).
   - Otherwise record `missed_thin_book` (the book cannot fill $5) or `missed_price_moved`. Missed events are
     never retried.
9. **Capacity.** Skip a fill if the open positions' cost plus fees, plus $5, would exceed $1,000 (`max_open_usd`),
   recorded as `capacity`. The bank funds every position.
10. **Position.**
    - shares = 5 ÷ fill price; cost $5; fee = shares × fee(fill price) (Costs).
    - Hold to the result, with no stops and no early exits.
    - One position per event.
11. **Accounting.**
    - The bank is $1,000. A position's P&L is shares × payout − cost − fee.
    - Open positions are marked at their side's best bid as last read at a tick (YES: the best YES bid; NO: 1 − the
      best YES ask).
12. **Resolution checks.** At each tick, check:
    - every open position's market;
    - every forecast market whose scheduled end has passed, oldest first, up to 400 a tick in total.
13. **The stage** runs 180 days (`forward_days`) from registration.
    - New positions stop by themselves about 28 days before the end, because no market then meets rule 2.
    - The stage closes at the first tick at or after its end; open positions are marked at their bid then.
    - Resolutions recorded after the close never change the stage's result.
    - A confirming stage repeats these rules over its own window, from `confirm_start` in `lab/registry.json`, with
      only its own forecasts and positions.

## Costs
- **Fee, primary:** each market's taker fee from gamma's `feeSchedule`, rate × (p(1 − p))^exponent a share at fill
  price p. The exponent is 1 when none is listed, and the rate is 0.05 when none is listed (`default_fee_rate`).
  - In the 12-03 survey, 2,784 new question markets listed rate 0.05, 1,545 rate 0.01, 316 none and 2 zero.
  - At p = 0.5 and rate 0.05 that is 2.5% of the stake.
- **Spread:** paid in full, because every buy fills at the ask.
- **Slippage:** the $5 is walked through the S2 book; the median $10 walk on new books cost 0¢ over the best ask.
- **Stress:** 1¢ more a share on every position (`stress_per_share`), about 1.5-4% of the stake.
- **Funding:** none (paper cash).
- **Model calls:** not charged to P&L. They are counted in the lab's spend and reported as `llm_cost_usd`.

## Control
**Cash, at 0%.**
- If prices were calibrated at the ask, each position's expected net would be minus its spread and fee. Beating 0
  is therefore stricter than beating a calibrated-price null.
- **The test statistic** is the t of resolved positions' net returns per dollar, (payout × shares − cost − fee) ÷
  (cost + fee). There is one position per event, so the units are events, treated as independent.
- **Reported for information, not part of the bar:**
  - `brier_vs_mid`: for each forecast event, the mean over its resolved markets of (p_yes − y)² − (S1 midpoint − y)²,
    with its t. This is the model against the price, as in TimeSeek. 50-50 results are left out.
  - `placebo`: per forecast event, one side picked by a hash of the event id among the S1 sides priced 0.35-0.92,
    with its net per dollar at the S1 walked ask and fee (an unselected baseline).

## Bar
**The luck bar** uses N = the number of experiments ever registered: 3 with this one (E1, E3, E4), so
max(2.0, √(2 ln 3)) = 2.0. It is recomputed if more experiments are registered before the verdict.

Over the 180-day stage, at primary costs, every condition must hold:
1. **Money:** net on the $1,000 bank ≥ +30% (+5% a month, pro-rated), with open positions at their bid.
2. **Not luck:** the t (Control) ≥ max(2.0, √(2 ln N)).
3. **Not one bet:** net without the single best event ≥ +15% (+2.5% a month, pro-rated).
4. **Not just exposure:** positions hold event outcomes, not an asset. Each event's exposure is that question alone,
   and P&L is reported by side (`pnl_by_side`).

**"Real, too small":** t ≥ 2.0 and net > 0 at stress costs, with condition 1 failing.

## Falsifier
`metrics` sets `falsified` if either of these holds:
- **The model is worse than the price:** at least 100 forecast events have a resolved market
  (`falsifier_min_events`), and the t of `brier_vs_mid` is ≥ +2.0 (`falsifier_brier_t`);
- **The bets lose:** at least 60 positions have resolved (`falsifier_min_positions`), with a mean of −10% a dollar
  or worse (`falsifier_mean_per_usd`) and t ≤ −2.0 (`falsifier_money_t`).

## Early stop
`step` records both tests once per checkpoint, in `state/checkpoints.jsonl`.
- **When:** at the first tick at or after each stage day 7, 14, …, 175 (`checkpoint_days`).
- **On what:** the book as it stands then, at primary costs, with open positions at their bid.
- **Minimum:** both tests need at least 30 resolved positions (`min_units_for_flags`).
- `metrics` raises the flags from the latest checkpoint of the current stage.

**Early pass (`early_pass`):** at a checkpoint with e days elapsed, all of these hold:
- net on the bank ≥ +5% × e ÷ 30 (`money_bar_monthly`);
- net without the best event ≥ +2.5% × e ÷ 30 (`one_bet_bar_monthly`);
- t ≥ max(2.0, √(2 ln N)) + 1.0 (`early_pass_t_add`), with N the experiments registered at that moment.

**Futility (`futile`):**
- m is the mean per-dollar net of resolved positions, and se is its standard error.
- The optimistic edge is e⁺ = m + 1.3 × se (`futility_se_mult`).
- The pace is the dollars staked so far ÷ the days elapsed.
- New stakes run until 28 days before the end (`life_min_days` + `end_buffer_days`).
- The projected end net = (realized P&L + e⁺ × (open stakes + pace × days of new stakes left)) ÷ $1,000.
- The flag is raised if the projected end net is below +30%, the stage's money bar.

## Power
- **Units:** resolved positions, one per event. Every position's market ends at least 14 days before the stage ends,
  so nearly all of them resolve inside the stage.
- **Supply** (notes survey, `screens/2026-12-03-notes-map-review/`, shape only, no outcome read):
  - From 11-30 to 12-03 (weekdays), new Yes/No question events with a market that lives 14-150 days and has a
    spread of at most 6¢ numbered 28.3 a day.
  - The first test run (Wednesday 12-03, 14:08) found 63 eligible events, after this protocol's exclusions, among
    markets started in the previous 24 hours. On weekdays the cap of 12 a day binds.
  - Weekends are near zero. Expect about 8-12 forecast events a day on average: about 1,200-1,800 forecasts over
    the roughly 152 days on which buys are possible.
- **Positions:** if 30-50% of forecasts clear the 6¢ edge, that is about 360-910 positions before capacity.
  - Capacity bounds them: at $5, the bank holds 200 open positions at a time.
  - New binary questions live a median of about 35 days (survey: p25 19.5, p50 34.6). Holding to the result at an
    average of about 45 days allows roughly 200 × 152 ÷ 45 ≈ 675 positions.
  - Plan on about 350-650 resolved positions, centrally 500, with $5 each staked: about $2,500.
- **The mean the bar needs:** +30% of the bank is $300. With $2,500 staked the money bar needs a net of about +12%
  a dollar at primary costs (+17% with 350 positions, +9% with 650).
  - The stress cost (1¢ a share at a typical price of about 0.6) takes about 2 points off: about +10% a dollar.
- **Noise (recorded measurement):** a $1 bet bought at price a has a per-dollar standard deviation of
  √(a(1 − a)) ÷ a. On the survey's 1,434 two-sided new books, sides priced 35-92¢ averaged 0.61. Rule 7 buys only
  in that band.
- **Units needed** = ((luck bar + 0.84) × sd ÷ mean)² at stress costs:
  - central (500 positions, +10% a dollar): ((2.0 + 0.84) × 0.61 ÷ 0.10)² ≈ 300;
  - 350 positions (+15% at stress): ≈ 133;
  - 650 positions (+7% at stress): ≈ 613, about what the stage holds. Power is thinnest there.
- **When the stage holds them:** about 3.3 positions open a day in the central case, so the 300th opens near
  day 90 and resolves by about day 135 (holds of about 45 days). That is within 180 days. The stage runs the full
  180 days because its money bar is fixed for that length.
- **What it cannot detect:** an edge much below +10% a dollar. TimeSeek's early skill, if it survives the ask and
  fee, is the size this stage can see; a smaller one ends as "done", or "real, too small" at best.
- **Spend:** at about $0.5-1.5 a forecast, 12 a day costs about $40-125 a week, counted in the lab's spend.

## Stop
- The stage ends 180 days after registration, with checkpoints every 7 days.
- The observer judges at the flags and at the end, against the Bar.
- A pass starts a confirming stage with the same files.
- Otherwise the experiment closes. Positions still open at the close stay marked at their bid as of then.
