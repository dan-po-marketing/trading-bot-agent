# Trading Bot: what we learned (Aug–Oct 2026)

Read this before designing any new money-making experiment. Every number here comes from a run whose files were moved to the macOS Trash on 2026-10-20 (folder names are listed under each item). The gotcha files in `~/agent-hub/platforms/` (binance, ntfy, macos-launchd, polymarket, claude-code) survive.

## Results, in order

1. **Trader v2: GPT-5.6 Pro (via Surplus) vs Prime (Sol max), Aug 3-17, on Galantra; daily discretionary paper portfolios.** Folders: `trader/`, `.tmp/`, `runs/`, `.codex-*`.
   - Only 5 paired cycles were ever committed. 10 of 20 paid Pro calls were unusable (resellers: timeouts, EOF, 502), and Pro cost 22.82 USDC.
   - It died on 2026-08-17 when the Surplus balance ran out.
   - Pro was about 90% invested, Prime about 45%: exposure, not skill, drove the difference.
   - Daniel's own ZEC-heavy portfolio beat both, at +118% vs Pro +25% and Prime +18% (books frozen, marked 10-11).
   - **Lesson:** a heavy structured harness was built before the hypothesis was tested, and the transport ate the project.
2. **Manual 20 bets at 10x, Oct 13** (`bets/bets.py`): 18 of 20 closed, 5 won, −$398.
   - **Lesson:** at 10x the stop sits inside one day's normal move on altcoins, so noise triggers it. 20 simultaneous crypto bets are about 1-3 independent bets.
3. **Hourly paper autopilot, Oct 13-20** (`bets/autopilot.py`): 120 rule variants (5 signal families × params × exits), a Bayesian posterior per variant on daily units, retire/promote rules, daily exploration, phone reports via ntfy.
   - Live result: +$115 on 72 closed bets (36 won). That is noise.
   - Bugs found by the 10-19 audit (99 agents): a stop clamp that silently tightened stops on micro-caps, twin variants with identical outcomes, learning stuck for 5 days, old-rule bets mixed into the learning, a missed-expiry minute, an xsmom universe drifting between cycles, silent failures.
4. **3-year walk-forward** (49 coins, 4h bars, strategies chosen only from prior data): with learning −33%, without −50%, 13 of 28 months up.
   - 10 shifted rounds: learning positive in 1/10, static in 0/10.
   - A coin-flip-direction placebo averaged −64%, so the real signals beat it in 10/10.
5. **Round 1** (`research/PROTOCOL-2026-10-20.md`): 4 pre-declared ideas, 6 settings, 0 passed. The best was weekly top-20 leaders/laggards: +2.6% over 28 months (t 0.67).
   - The fill rule was not the cause: target-first, it is still −29%.
6. **Round 2** (684 price-based configurations): the luck bar from 3 placebo searches was t 2.49. The best real configuration reached 2.44 (trend252), so 0 passed. 59% of configurations were positive: a broad weak signal.
7. **Round 3** (equal-weight ensemble of all 684, nothing selected): −0.8% over 28 months at taker costs, +1.8% at optimistic maker costs. Placebos −6% to −10%.
8. **Crypto events** (408 Binance announcements since 2023, short the perp after the event):
   - New perps: +1.6% to +3.2% per event, t ≤ 1.33. Confirming that would take about 1,000 events, roughly 7 years.
   - Delisting short, 7 days: +11% and 71% wins on development (48 events), then −8.3% on the 6-month hold-out (15 events). The pattern flipped in 2026, with squeezes after delisting notices.
9. **Polymarket, separate experiment, Oct 20-21** (`polymarket/`; stopped and merged into `agent/` on 2026-10-21, because it overlapped the agent's own Polymarket idea and competed for the same budget):
   - Arm B (Black-Scholes on Deribit DVOL vs BTC/ETH daily "above $K" ladders) failed its retro test: 179 days, 214 bets, ROI −1.9% (CI −40% … +50%), below one of 3 placebos. The market's Brier (0.0387) beat the model's (0.0390).
   - Arm A (blind LLM forecaster): 15 forecasts and 1 paper bet, none resolved, so no verdict. It switched from haiku to Opus 5.5 max on Daniel's instruction.
   - Haiku cost about 430k tokens for 15 forecasts.
   - **Lessons:**
     - **"Blind" forecasts leak.** Web search finds the market's own odds (polymarket.com, kalshi.com, bookmaker pages), and the model copies them. Block those domains in searches and flag forecasts whose sources cite odds.
     - **Multi-outcome events invert answers.** The rules text describes the whole event, so name the specific outcome being asked about, or the model may answer the opposite one. Haiku did, on a Hormuz market.

**Bottom line:** price-pattern and announcement rules on liquid crypto carry real but tiny signal, smaller than costs, and unstable across time. Nothing reached even break-even with confidence.

## Method rules that worked (reuse them)

1. **Pre-register before looking.** Write the protocol file (hypothesis, metric, bar, control, hold-out, stop rule) before any result exists. Never loosen a bar after seeing numbers. If a near-miss deserves a look, write a new one-hypothesis protocol and spend the hold-out on it once.
2. **Always use a control.** A coin-flip-direction placebo through the same machinery, or same-coin random timing for events. "Beats placebo" means there is a signal; "beats costs" means there is money. They are different questions.
3. **Lock a hold-out and look at it once.** The last 6 months stayed untouched through 3 rounds. It caught the delisting pattern flipping.
4. **Multiple testing.** Among N zero-edge tries the best t is about √(2 ln N): 1.9 for 6 tries, 3.1 for 126, 3.8 for 1,300. Better: calibrate the bar with the identical search on placebos.
5. **Power math decides feasibility up front.**
   - Months needed for t = 2 at 80% power ≈ 97 / (annual Sharpe)². Sharpe 1 needs 8 years, Sharpe 3 needs 11 months.
   - Per-event: n ≈ (2.84 · sd / edge)².
   - Count independent units (days, events), not bets: same-day bets share one market move.
6. **Costs first.** Fees, spread, slippage, funding and tax sink most small edges. Model them before the signal.
7. **LLM memory contaminates backtests.** An LLM judging pre-cutoff data (cutoff June 2026) has seen the outcomes. Test LLM judgment only forward, or on post-cutoff data with no web search that leaks results.
8. **Execution must match the backtest.** A silent clamp, a different universe, or late entries change the strategy. Audit live against the rules.
9. **Don't tune on days of live data.** Fix bugs and execution mismatches; leave parameters alone.
10. **Survivorship.** Today's liquid coins, and delisted perps missing from the API, bias results. State the direction of the bias.
11. **80/20.** The fastest honest answer came from cheap, cached, compute-only tests (minutes, zero tokens), not from live loops or agent swarms.

## Ops and cost rules (Mac, Claude Code)

- **Mac sleep:** the MacBook sleeps with the lid closed on battery, and nothing local runs. `caffeinate -s` (launchd `com.endless.keep-awake-ac`) keeps it awake on AC. launchd `StartCalendarInterval` plus `RunAtLoad` runs on wake. See `~/agent-hub/platforms/macos-launchd.md`.
- **Phone delivery that works:** ntfy.sh topics from the job itself, at zero tokens.
  - Session-only `CronCreate` jobs die or miss while the session is not live.
  - Desktop scheduled tasks run in separate sessions that are invisible on the phone, and `send_message` from them needs a human approval.
  - This chat is a "side" session (it was opened by another session), so it cannot start new sessions; give Daniel a copy-paste prompt for a top-level session instead.
- **Tokens:**
  - A 99-agent audit plus implementation burned about 13M subagent tokens and hit the 5-hour limit. Don't run multi-agent workflows here unless Daniel asks.
  - Compute-only scripts in the background cost nothing.
  - Plan limits can be read with `mcp__ccd_session_mgmt__get_usage`: 57% of the weekly limit was used on 2026-10-20.
- **Data access:**
  - Binance fapi is keyless and fine from Ukraine, but returns HTTP 451 from US IPs (cloud runners).
  - Binance announcement history is keyless: `https://www.binance.com/bapi/composite/v1/public/cms/article/list/query?type=1&catalogId=48|161&pageNo=N&pageSize=50`.
  - Polymarket is formally blocked in Ukraine; Daniel can access it.
  - Python from python.org needs `certifi` for TLS.
- **Galantra (still open):** Trader v2's monitor may still run there with a Binance key that has Spot trading enabled (`REVOKE.md` #2). Daniel should downgrade or delete that key in the Binance UI.
