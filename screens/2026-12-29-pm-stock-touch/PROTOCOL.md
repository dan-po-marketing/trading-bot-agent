# Screen 53 (2026-12-29): touch pricing on Polymarket's weekly stock "hit" ladders

S = 53, screen bar t ≥ 2.82 (√(2 ln 53) = 2.818, rounded up). One idea, one rule; a variant is a new screen in a new folder. Numbers: `params.json`. Gates: `gates.json`. Run, in order: `screen.py yahoo`, `screen.py outcomes`, `screen.py sim` (the lines in `runs`). The download phases print "complete" or "incomplete" and are rerun until "complete".

## Mechanism
- **Claim.** Polymarket's weekly stock ladders ("Will Apple (AAPL) hit (HIGH) $384 Week of November 30 2026?") are one-touch contracts: YES pays if any regular-hours 1-minute candle reaches the level during the week. A touch is about twice as likely as a close beyond the level (the reflection principle). Buyers who read "hit $384" like "close above $384", or who buy far touches as lottery tickets, leave each strike's price away from the touch probability that the stock's own recent volatility implies. A taker buys the side that a driftless barrier model, fed with the stock's last 20 daily returns, beats by at least 8¢ after the fee.
- **New mechanism (director.md, "next screen").** No row of `knowledge/strategies.md` priced a one-touch contract. The 12-09 survey (map log 12-09 16:45, "Surveyed and dropped: touch pricing in crypto hit markets") named this mechanism and dropped it only because no book history existed; the `pm-stock-hit` record (from 2026-12-03 23:30 UTC) is that history, on stocks. This is not family Q's mechanism (a quote left stale while the exchange is shut): decisions here fall only inside regular hours, 10:00-15:30 ET, while the stock trades.
- **The hold on this record.** Lead directive 2 (12-04, item 4) said to do nothing with `pm-stock-hit` until a Q measurement said GO, and then to measure Q's stale-quote rule on it. Both Q measurements said NO-GO (#66, #67) and Q closed (`no_signal`, 12-19), so Q's rule on this record will never be measured. The hold kept Q's sister markets for Q's mechanism. Lead directive 3 (12-04) lifted the pause on unrelated screens, and this screen tests an unrelated mechanism. The director records this reading in its report; it is not a lead instruction.
- **Who pays.** The side the model calls mispriced: buyers of far touches at lottery prices, or sellers of near touches who price them like a close.
- **The number that shows whether they pay.** Among decision market-snapshots with both quotes, the share where the model's touch probability is ≥ 8¢ from the midpoint (`gap_share_8c`), and on the bought positions the side's outcome minus its decision midpoint (`side_signed_outcome_minus_mid`, t by event). Information: the mean absolute distance of the midpoint from the touch model and from the close model (`mae_mid_vs_touch_model`, `mae_mid_vs_close_model`); a midpoint nearer the close model would show the "touch read as close" error.
- **Against.**
  - Every Polymarket and Kalshi midpoint the lab measured was about fair (#19, #21, #29, #41's later months, #44, #48, #71, #72, #73), and arXiv 2612.15568 found taker rules on Polymarket lost 14-53% after costs.
  - Quoting bots may price these ladders from option-implied volatility, which usually sits above realized volatility. Then the model calls NO cheap on many strikes, and whether NO wins depends on whether the volatility premium is paid in these weeks.
  - Gaps and jumps break the continuous model; one week's market-wide move can touch many strikes at once (`one_bet` removes the best week).
  - Only about 3.5 weeks are recorded. Prior: about 30% void, about 3% pass.

## Data
All keyless and public. A decision at T uses only data published before T.
- **Books:** the lab's record `pm-stock-hit` (`lab/books.py`; best 5 levels of the YES token, a rotating batch of up to 100 markets every 5 minutes, each market seen about every 20-60 minutes). The NO side is the mirror (asks = 1 − YES bids, same sizes). Markets: `lab/bookdata/pm-stock-hit/markets.json` (ticker, week, direction, level, end time, fee schedule).
- **Universe:** the 20 equity tickers in `params.json` (`tickers`) and the weeks of 2026-11-30, 12-07, 12-14 and 12-21 (`weeks`), whose events ended by 2026-12-24. Commodity and FX ladders (DXY, NG, WTI, XAUUSD, XAGUSD) are left out: they settle on Pyth's futures or spot sessions, which Yahoo's regular-hours bars do not cover. The week of 12-28 ends 12-31 and is not used.
- **Rules (probe, `work/probe_rules.json`):** a stock market resolves YES if any Pyth 1-minute candle during the week's regular trading hours (9:30-16:00 ET) has a high (↑) or low (↓) at or beyond the level, after market creation; pre- and after-market prices do not count. Tick 0.001; fees `rate` 0.05, `exponent` 1, taker only.
- **Reference prices:** Yahoo's chart API, 5-minute regular-hours bars (`includePrePost=false`, 60 days) and daily bars (6 months) per ticker. A 5-minute bar starting at t is used only at T ≥ t + 300 + 60 s (`bar_s`, `bar_publish_lag_s`). Yahoo's tape and Pyth's feed are different sources for the same stock; the difference is noise around the level.
- **Outcomes:** Gamma `/events/<id>`: each market's `closed` and `outcomePrices`, read only by `screen.py outcomes`, after the freeze.
- **Before this freeze** nothing read a price, a size, a trade or an outcome for this rule: `probe_coverage.py` counted markets, weeks, tickers and how often a market had a book (presence only) and read the rules text; `probe_rules.py` read the rules text; `probe_yahoo.py` counted Yahoo bars and split events (none); `probe_selftest.py` checked the calendar and the formulas on made-up numbers. No rule has read this record before (map, `pm-stock-hit` held since 12-04).
- **Coverage (probe):** 24 tickers a week, 20 of them equities (SPY only in the first two weeks); 596-643 markets a week in total; markets seen in a median 58 (week of 11-30, recorded from 12-03 23:30) to 416 snapshots a week. Yahoo: 1,213 five-minute bars for every ticker in 12-03..12-24, no splits.

## Rules
1. **Events.** An event is one ticker's ladder for one week (Gamma event id). Its window runs from the week's Monday 09:30 ET to the event's end time (`end_ts`; 16:00 ET Friday, 13:00 ET on 2026-12-24).
2. **Calendar.** Regular sessions are weekdays 09:30-16:00 ET (ET = UTC − 5 h in this window), with holidays 2026-11-26 and 12-25 and early closes at 13:00 on 11-27 and 12-24 (`holidays`, `early_close`).
3. **Decision times.** Every snapshot T whose batch asked for market m and holds its book, with T inside the event's window, on a session day, between 10:00 ET (`decide_from`) and the earlier of 15:30 ET (`decide_to`) and the session close − 30 minutes.
4. **Reference at T.** S = the close of the latest 5-minute bar available at T (rule in Data), if that bar ended at most 900 s before T (`bar_max_age_s`); else no decision. The week's running high and low are the max high and min low of the ticker's bars that started at or after the window's start and are available at T.
5. **Range check.** At the event's first decision, if S lies outside [lowest level, highest level] of the event's markets, the whole event is skipped (the reference is not the ladder's stock).
6. **Already reached.** An ↑ market whose running high is at or above its level, or a ↓ market whose running low is at or below it, gets no decision.
7. **Model.** σ_d = the root mean square of the last 20 daily log returns (`vol_sessions`) from Yahoo's daily closes of sessions before T's ET date. R = regular-session minutes from T to the event's end. V = σ_d² × R ÷ 390. x = ln(level ÷ S) for ↑, ln(S ÷ level) for ↓. p_touch = min(1, 2 × (1 − Φ(x ÷ √V))).
8. **Quotes and edge.** YES ask a = the best recorded ask; NO ask = 1 − the best recorded bid. f(p) = 0.05 × p × (1 − p) a share (the market's fee schedule; 0 if fees are disabled). Edge of YES = p_touch − a − f(a); of NO = (1 − p_touch) − a_NO − f(a_NO). A side is eligible only if its ask lies in [0.05, 0.95] (`band_lo`, `band_hi`).
9. **Signal.** The eligible side with the larger edge, if that edge ≥ 0.08 (`signal_edge_min`), and if the market has no position or pending signal and the event has fewer than 3 positions plus pending signals (`max_positions_per_event`).
10. **Fill.** At the next snapshot T′ whose batch asks for market m:
    - if T′ − T > 5,400 s (`fill_max_lag_s`), T′ is at or after the event's end, or the market has no book at T′, there is no fill ("gone_at_fill");
    - else walk the side's asks at T′, cheapest first, at prices ≤ the decision ask + 1¢ (`fill_limit_add`), taking whole shares while the cost with the fee stays within the stake: min($10 (`stake_usd`), free cash);
    - at least 5 shares (`min_shares`), else no fill ("cap" when free cash was under $10, else "gone_at_fill");
    - a signal with no fill leaves the market free for a later signal.
11. **Cash.** Bank $600 (`bank_usd`). A position's cost is held from its fill to the event's end + 24 h (`release_after_end_s`).
12. **Settlement.** YES pays `outcomePrices[0]` (1, 0 or 0.5) a share on a closed market; NO pays 1 minus that. A position whose market is not closed with such a price when `sim` runs is left out and counted (`unresolved_positions`). P&L = shares × payout − cost.
13. **Units and t.** The unit is the event (one ticker-week): its P&L is the sum over its positions. `units` = events with a resolved position. t = mean event P&L ÷ its standard error (n − 1); 0 below 2 events.
14. **Monthly figures.** days = (the last event's end − the first decision time) ÷ 86,400. pct_month = 100 × total P&L × (30.4 ÷ days) ÷ $600; stress_pct_month the same at stress costs. pct_month_without_best removes the largest of the best event's P&L and the best week's summed P&L, if positive.

## Costs
- **Primary.** Polymarket's taker fee, 0.05 × p × (1 − p) a share at each walked level (1.25¢ at 50¢), and the recorded asks walked for the stake: decide on one snapshot, fill on the market's next recorded book, 20-90 minutes later, at no more than the decision ask + 1¢.
- **Stress** (`stress_add`): every walked level 1¢ dearer, with the fee at the dearer price, for the same shares.
- No maker fills, no rebates, no exit before settlement.

## Control
- **Cash.** t is the mean P&L an event over its standard error, against zero. A position bought at a fair price has an expected P&L of minus its costs, so t ≥ 2.82 means the model's side won more than the ask paid.
- **Information only, not gates:** `net_before_fees_usd`; P&L by week, side (YES or NO) and direction (↑ or ↓); `t_clustered_by_week`; signal statuses; the calibration of the midpoint by the model's gap (outcome minus midpoint where the model sat ≥ 8¢ above, ≥ 8¢ below, or within 8¢ of the midpoint; first decision row per market and ET date); `gap_share_8c`; the two mean absolute distances.

## Bar
- `gates.json`. VOID if units < 30 or unresolved_positions > 10.
- Otherwise PASS only if all hold: luck t ≥ 2.82; stress stress_pct_month > 0; money pct_month ≥ 20; one_bet pct_month_without_best ≥ 10.
- Else FAIL. `VERDICT.json` is the record. A pass on under 50 units registers nothing until the same frozen protocol passes on weeks it has not read (charter, "Small samples").

## Power
- **Units.** About 20 tickers × 3.3 weeks (the week of 11-30 has one recorded day) ≈ 66 events, less those the range check skips or that never signal. A positive answer needs about 30-60 events with a position.
- **Luck.** At 50 events the bar needs a mean event P&L of about 0.40 standard deviations (2.82 ÷ √50). With up to 3 positions of $10 an event, an event's P&L has an sd of roughly $10-15, so the mean must be about $4-6 an event, about +15-20% a dollar staked. Only a large, systematic mispricing can show; a small one is a FAIL here, not a VOID.
- **Money.** +20% a month on $600 is $120 a month. At about 20 events a week × about 2 positions × $10 ≈ $400 staked a week (about $1,700 a month), that needs about +7% a dollar after costs: the luck gate binds first.
- **If it passes on ≥ 50 units:** a forward stage can run on the same record (recording since 12-03), about 20 events a week, about 480 in 180 days. Its power is set after the verdict from this screen's mean and sd.
- Daniel can trade Polymarket.
