# E5: Claude forecasts new short-dated Polymarket questions in their first day (the short-hold twin of E4, family D)

Written 2026-12-04 by the director, before any forward data, at the request of lead directive 2
(`reports/lead-20261204.md`, "Next" item 3). **Re-cut the same day, before registration and before any forward data,
to lead directive 3** (`reports/lead-20261204-3.md`, item 1):
- the money bar is +20% a month and "not one bet" +10% a month (charter, "Pass", as changed 2026-12-04);
- the stage lasts 30 days and ends on 2027-01-03, a deadline stage (charter, "Scale", Length);
- Power is recomputed for the new bar.

The rule, the prompt, the 6¢ threshold and the exclusions are unchanged by the re-cut.

Every number below is in `params.json`, frozen with this file. There is no development replay, because a model asked
today about past questions knows how they ended; the experiment runs forward only.

`exp.py` is E4's code. `diff` against `experiments/E4-llm-early/exp.py` shows only two kinds of change: the
docstrings, and dollar fields added to `metrics` (`bank_usd`, `net_usd`, `usd_month`, `net_stress_usd`,
`money_bar_usd`, and the dollars in the headline), which `lab/director.md` asks for. Neither touches a decision.
Every difference in the rule is in `params.json`:

| Parameter | E4 | E5 |
|---|---|---|
| Life after the tick (`life_min_days`, `life_max_days`) | 14-150 days | **1-13 days** |
| Buffer before the stage end (`end_buffer_days`) | 14 days | 3 days |
| Stage (`forward_days`) | 180 days | **30 days** |
| Bank and cap on open positions (`bank_usd`, `max_open_usd`) | $1,000 | $400 |
| Checkpoints | days 7-175 | days 7, 14, 21, 28 |
| Money bar, "not one bet" (`money_bar_monthly`, `one_bet_bar_monthly`) | +5%, +2.5% a month (frozen before 12-04) | **+20%, +10% a month** |

The prompt, model, 6¢ threshold, exclusions, $5 stake, books and fill rule are E4's.

**Why a twin.**
- E4's questions live 14-150 days, so its positions take about 45 days to resolve. Its 300th unit resolves near
  day 135, long after the lab's deadline answer on 2027-01-04 (charter, "When the lab ends").
- The same rule on questions that end within 13 days resolves in about a week, so its units resolve inside a 30-day
  stage. It also tests the rule where most new questions live: the median life of new question markets in the 12-03
  survey was 8.4 days.
- **One arm, not two.** Lead directive 2 allowed two arms split by id parity if the flow allowed. It does not (Power),
  so E5 has one arm: E4's single forecast.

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
- **The number that would show they stopped paying:** `brier_vs_mid`, the model's Brier score minus the S1
  midpoint's on the same resolved markets. If the first prices are already as good as the model's, its mean is at or
  above zero; the falsifier fires at t ≥ +2.0.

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
- The +20% bar on this bank needs about +21% a dollar over the stage (Power), a large edge for any forecaster.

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
13. **The stage** runs **30 days** (`forward_days`) from registration. Registered on 2026-12-04, it ends on
    2027-01-03 at the hour of registration.
    - From about day 14 the 3-day end buffer (rule 2) shortens the longest life a market may have; new positions stop
      by themselves about 4 days before the end, because no market then meets rule 2.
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
max(2.0, √(2 ln 4)) = 2.0. It is recomputed if more experiments are registered before the verdict; it stays 2.0 up to
N = 7.

Over the 30-day stage (one month), at primary costs, every condition must hold:
1. **Money:** net on the $400 bank ≥ **+20%** (+20% a month, pro-rated over 30 days), i.e. **$80**, with open
   positions at their bid. `metrics` reports `net_usd`, `usd_month` and `money_bar_usd` beside `net_pct`.
2. **Not luck:** the t (Control) ≥ max(2.0, √(2 ln N)).
3. **Not one bet:** net without the single best event ≥ **+10%** (+10% a month, pro-rated), i.e. **$40**.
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
As in E4, with E5's days and bars. `step` records both tests once per checkpoint, in `state/checkpoints.jsonl`:
- **When:** at the first tick at or after each stage day 7, 14, 21 and 28 (`checkpoint_days`).
- **On what:** the book as it stands, at primary costs, with open positions at their bid.
- **Minimum:** both tests need at least 30 resolved positions (`min_units_for_flags`).

**Early pass (`early_pass`):** at a checkpoint with e days elapsed, all of these hold:
- net on the bank ≥ +20% × e ÷ 30;
- net without the best event ≥ +10% × e ÷ 30;
- t ≥ max(2.0, √(2 ln N)) + 1.0 (`early_pass_t_add`), which is 3.0 while N ≤ 7.

**Futility (`futile`):**
- The optimistic edge is e⁺ = m + 1.3 × se (`futility_se_mult`), where m is the resolved positions' mean per-dollar
  net and se its standard error.
- New stakes continue at the pace so far until 4 days before the end (`life_min_days` + `end_buffer_days`).
- The projected end net is (realized P&L + e⁺ × (open stakes + pace × days of new stakes left)) ÷ $400.
- The flag is raised if that projection is below +20% ($80), the stage's money bar.

## Power
This is a deadline stage (charter, "Scale", Length, added 2026-12-04): registered by 2026-12-13 and ending by
2027-01-03, it may hold less than an 80% chance to reach the luck bar if this section states the number. It does:
**about 50-75%, centrally about 60%, if the true effect sits exactly at the money bar.** The arithmetic follows.

- **Units:** resolved positions, one per event. Every position's market ends 1-13 days after its fill and at least
  3 days before the stage ends, so nearly all of them resolve inside the stage.
- **Supply of events** (notes survey `screens/2026-12-03-notes-short-hold-survey/`, 2026-12-03 23:49 UTC; counts
  only, no forecast, outcome or profit):
  - **the last 24 hours** (Wednesday to Thursday): 15 events after E4's exclusions had a market ending 1-13 days
    later; 10 had a market that rule 5 keeps; 6 had a kept market with a side whose $5 walked ask is 0.35-0.92;
  - **the 7 days before**, by day back (open markets only, so lower bounds): 10, 16, 17, 14, 0, 4 and 42 events, 103
    in 7 days (the 0 and 4 are the weekend; the 42 is Friday 11-27);
  - **life from listing** of these markets: median 7.1 days (p25 6.3, p75 9.1, p90 11.1; 642 markets).
- **Bets a day.** E4's live record, the only measurement of the rule's buy rate (its first 17 forecasts,
  12-03 14:20 to 12-04 14:35 UTC): 8 bought (47%), 1 `missed_price_moved`, 8 `no_edge`.
  - About 10 of every 15 such events get a forecast (rule 5), which is about 69 forecasts a week at the 7-day count.
    At E4's 47% that is about 4.6 bets a day; at the earlier plan's 40% forecastable × 50-75% it is 2.9-4.4.
  - This section uses **3.0-4.5 bets a day, centrally 3.7**, averaged over weekdays and weekends.
- **Days that can buy.** The stage lasts 30 days, and rule 2's 3-day buffer bars any market ending after day 27.
  - Days 0-14 buy from the whole 1-13-day flow.
  - From day 15 only markets with a life of at most 27 − d days remain. Most lives from the tick are 6-9 days, so
    about half the flow fits on day 20 and little after day 22. The last buys fall near day 26.
  - That is about **20-21 full days of flow.** The stage also spans Christmas and New Year, when listings may slow;
    most of that falls in days 20-27, where the buffer already cuts the flow.
- **Positions:** about 3.7 × 20.5 ≈ **76** (range about 60-95), of which about **72 resolve** inside the stage
  (range about 57-90).
- **The bar's effect.** The money bar is +20% of $400 over the stage, **$80**.
  - At the central 76 positions about $380 is staked (fees on top), so the bar needs about **+21% a dollar** at
    primary costs: 60 positions would need about +27%, and 95 about +17%.
  - At stress costs (1¢ a share more, about 1.6% of a dollar at a mean fill near 62¢), the bar's effect is about
    **+19.5% a dollar**.
- **Noise (sd of one unit per dollar):** a $1 bet bought at price a has sd √((1 − a) ÷ a).
  - **0.61:** the mean over sides priced 35-92¢ on 1,434 new books (E4's survey, as E4's Power used).
  - **0.84:** the root mean square over E4's first 8 fills (0.76, 0.41, 0.51, 0.80, 0.45, 0.63, 0.89 and 0.56).
    These are the rule's own picks, which lean toward the middle of the band.
- **Units needed** = ((luck bar + 0.84) × sd ÷ mean)², at stress costs (mean +19.5% a dollar):
  - sd 0.61: ((2.0 + 0.84) × 0.61 ÷ 0.195)² ≈ **79**;
  - sd 0.84: ((2.0 + 0.84) × 0.84 ÷ 0.195)² ≈ **150**.

  The stage holds about 72. So it reaches the 80% that the Length rule asks only if the sd is near 0.61.
- **The chance to reach t ≥ 2.0 if the effect is exactly at the bar** is Φ(mean ÷ sd × √72 − 2.0):
  - at stress costs, about 76% (sd 0.61) and 49% (sd 0.84);
  - at primary costs, where `metrics` computes t, about 82% and 55%.
  - With fewer positions the bar's per-dollar effect grows, so the chance barely moves: 57 resolved at sd 0.84 give
    about 60%.
- **The smallest effect seen with 80% power** on 72 units: 2.84 × sd ÷ √72, about **+20% a dollar** (sd 0.61) to
  **+28% a dollar** (sd 0.84).
- **Why 30 days and not more:** the lab's deadline answer is on 2027-01-04 (charter, "When the lab ends"). A longer
  stage would hold more units, but its verdict would come after the deadline.
- **Bank:** $400, the cap rule 9 sets.
  - **It is larger than the capital the rule holds at once.** About 3.7 positions a day held about 7 days keep about
    $130 at work once the flow is steady (days 7-20), with peaks near $200-250 in busy weeks. The cap binds only in a
    burst like Friday 11-27's 42 events.
  - **It stays $400**, as lead directive 3 asks. A smaller bank lowers the bar's dollars, so it lowers the per-dollar
    effect too, and the stage holds too few bets to see a smaller effect at t ≥ 2. A $200 bank, for example, makes
    the bar about +10% a dollar, which needs about 300-700 resolved bets (sd 0.61-0.84). A larger bank makes the money condition
    stricter, never looser.
- **Money at the bar:** $80 in the month on $400, which is about $80 a month.
- **Spend:** E4's first 17 calls cost $3.40, about $0.20 each.
  - About 10 forecasts a day at that cost is about $2 a day, or $14 a week.
  - The cap of 12 a day at the $1.50 call budget bounds it at $18 a day. It is counted in the lab's spend.

## Stop
- The stage ends 30 days after registration, on 2027-01-03, with checkpoints on days 7, 14, 21 and 28.
- The observer judges at the flags and at the end, against the Bar. The lab's deadline answer on 2027-01-04
  (charter, "When the lab ends") reads E5's `metrics` from that close.
- A pass starts a confirming stage of the same length with the same files.
- Otherwise the experiment closes. Positions still open at the close stay marked at their bid as of then.
