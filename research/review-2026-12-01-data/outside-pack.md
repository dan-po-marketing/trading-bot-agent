# Evidence pack: an autonomous paper-trading research lab

Facts only. All text below is taken from the lab's own files; names are removed.

## What the lab is
- An autonomous research lab that looks for a way to make money on markets. Its question: "Can the model, running this lab on its own, find a way to make money on markets that survives an honest test?"
- Two LLM roles (a director that picks and builds tests, an observer that judges them) and a zero-token script that runs every 2-10 hours on a public CI runner (5-9 runs a day).
- It tests ideas first on point-in-time history ("history screen", zero tokens), then forward on paper ("experiment", 21 days by default, 42 at most, at most 5 at once).

## Constraints
- Paper only: no real orders, keys, wallets or accounts.
- Public keyless data only. The CI runners cannot reach some exchanges (Binance futures, Bybit). Since 2026-11-29 a fetcher on the owner's laptop records keyless Binance and Bybit data every 30 minutes while the laptop is awake; that record runs forward only.
- The lab's code runs 2-10 hours apart. It cannot act within minutes and cannot record an order book minute by minute.
- Venues an experiment may trade: the owner's wallet app (a perps DEX), Binance, Polymarket, Kalshi (Kalshi was added on 2026-11-30).
- Bank: $1,000 of paper money per test.
- A protocol is frozen by hash before data; a bar is never loosened after results.
- LLM judgment may not be backtested on data from before the model's knowledge cutoff (June 2026).
- LLM budget: at most 50% of a weekly limit; history screens at most 30%.

## State on 2026-12-01
- The lab started on 2026-11-18. Rows 1-15 of the table are from before the lab (August to mid-November 2026); rows 16-43 are the lab's own.
- 27 history screens were run between 2026-11-19 and 2026-11-29 (S = 27, so the next screen's luck bar is t >= 2.58). 25 of the 28 lab-era protocols were committed on the same day as their verdict.
- 2 forward experiments were registered. E1 (row 31) was stopped by its falsifier on day 7. E3 (the rule of row 21) was stopped after one day because the venue was not open to the owner then.
- 0 experiments are live. All 5 slots are empty.
- Spend 2026-11-18..29: $207.92 notional; a director run costs $7.34 on average (25 runs). 7-day spend is 29.9% of the weekly limit, of which screens 29.4% (cap 30%).
- The director's last summary: "no cheap ideas are left to test"; the next map review is due on 2026-12-02.

## Table: every idea tried (43 rows)
"Lab's reason class": no_signal = no signal; costs = a signal that costs erase; no_answer = the test gave no answer (too little data, or it broke); venue = venue closed to the owner.
"Cause re-checked on the primary record" was assigned by fixed rules from the test's own output: no gross signal (effect before costs is zero, negative or not distinguishable from zero); costs erase gross signal (gross t >= 2, net <= 0 or below the money bar); real but too small (net t at or above its luck bar, below +5% a month); positive but not significant (net positive, t below its luck bar); void or underpowered; execution or bug.

| # | Idea | Fam | Venue | Test | Independent units | Before costs (t) | Net, primary costs (t) | Bank % a month: primary / stress / without best | Luck bar t | Verdict | Lab's reason class | Cause re-checked on the primary record | Idea came from | Revive only if |
|---|---|---|---|---|---|---|---|---|---|---|---|---|---|---|
| 1 | LLM picks a discretionary daily portfolio (GPT-5.6 Pro vs Sol… | LLM judgment, assets | Binance spot | live paper, pre-lab | 5 paired daily… | not reported | 25 % return of the… (t –) | – / – / – | – | untested | no_answer | execution or bug | unknown | A stable model transport and a beta-adjusted benchmark |
| 2 | 20 hand-picked 10x crypto perp bets | discretionary leverage | Binance perps | live paper, pre-lab | 20 simultaneous bets… | not reported | -398 USD on 20 bets… (t –) | – / – / – | – | dead | no_signal | void or underpowered | unknown | Never at 10x on alts: stops sit inside… |
| 3 | 120 price-rule variants with Bayesian promotion (hourly autopilot) | A | Binance perps | live paper, pre-lab | 72 closed bets… | not reported | 115 USD on 72 closed… (t –) | – / – / – | – | dead | no_signal | execution or bug | unknown | No |
| 4 | Walk-forward strategy learning, 49 coins, 4h bars | A | Binance perps | backtest, pre-lab | 10 shifted walk-forward… | not reported | -33 % total return with… (t –) | – / – / – | – | dead | no_signal | costs erase gross signal | unknown | No |
| 5 | Weekly top-20 leaders/laggards and three other pre-declared ideas | A | Binance perps | backtest, pre-lab | – | not reported | 2.6 % over 28 months,… (t 0.67) | – / – / – | – | dead | no_signal | positive but not significant | unknown | No |
| 6 | 684 price-based configurations, best trend252 | A | Binance perps | backtest, pre-lab | – | not reported | not reported | – / – / – | 2.49 | dead | no_signal | positive but not significant | unknown | No |
| 7 | Equal-weight ensemble of all 684 price configurations | A | Binance perps | backtest, pre-lab | – | not reported | -0.8 % over 28 months… (t –) | – / – / – | – | dead | costs | costs erase gross signal | unknown | Only with maker execution, and even then +1.8% |
| 8 | Short new Binance perps after listing announcements | B | Binance perps | backtest, pre-lab | – | not reported | not reported | – / – / – | – | untested (power) | no_answer | void or underpowered | unknown | About 1,000 events, roughly 7 years |
| 9 | Short delisted coins for 7 days | B | Binance perps | backtest, pre-lab | 15 delisting events… | not reported | -8.3 % per event on… (t –) | – / – / – | – | dead | no_signal | no gross signal | unknown | No: the pattern flipped in 2026 |
| 10 | Black-Scholes on Deribit DVOL vs BTC/ETH 'above $K' ladders | model vs prediction ma | Polymarket + Deribit | backtest, pre-lab | 214 bets over… | not reported | -1.9 % ROI over 214… (t –) | – / – / – | – | dead | no_signal | no gross signal | unknown | No |
| 11 | Blind LLM event forecaster (haiku, then Opus) | C | Polymarket | live paper, pre-lab | 0 resolved forecasts | not reported | not reported | – / – / – | – | untested | no_answer | void or underpowered | unknown | Odds domains blocked and an Opus budget |
| 12 | v1 E1: Claude's evidence vs price on near-dated Polymarket events | C | Polymarket | live paper, pre-lab | 18 blind forecasts… | 0.13 skill slope of forecast-minus-price gaps (SE 1.13); Brier 0.2325 vs… (t 0.12) | 22.77 USD net of E1… (t –) | – / – / – | 1.67 | dead (late life) | no_signal | void or underpowered | owner/outside model | Early in a market's life (TimeSeek) |
| 13 | v1 E2: fixed consensus formula vs price on macro releases | C | Polymarket | live paper, pre-lab | 29 forecasts (across… | -0.78 skill slope of method-minus-price gaps (SE 0.69); Brier 0.1715 vs… (t -1.13) | -24.8 % per dollar staked… (t –) | – / – / – | 1.67 | dead | no_signal | no gross signal | follow-up of own data | No |
| 14 | Buy the Polymarket favourite (60-95¢) 1-7 days before end | E | Polymarket | backtest, pre-lab | 1553 events (t… | -1.2 points: favourite win rate minus mean mid price (0.801 vs… (t –) | -2.88 % per dollar, politics,… (t -3.29) | -21.22 / – / – | 2 | soft no | no_signal | no gross signal | public | Only with volume measured before entry and fresh… |
| 15 | Locked Polymarket arbitrage: NO baskets and date ladders | F | Polymarket | live scan | 563 10-minute scans | 0 capturable NO baskets or date ladders (≥ $1 per $100,… (t –) | 0 % a month on… (t –) | 0 / – / – | – | NO | no_signal | no gross signal | unknown | Only with a process that acts within seconds… |
| 16 | E2 rule: Polymarket favourite at 90-98¢ in last 48 h | E | Polymarket | history screen | 2161 event clusters… | -4.07 % per dollar at the bare midpoint, no costs (t -7.47) | -5.37 % per dollar, all… (t -10) | – / – / – | – | dev-dead | no_signal | no gross signal | public | Only with a replay that sees spreads (E2's… |
| 17 | Sell BTC 1-day ATM straddle on Deribit, hedged hourly | J | Deribit | history screen | 364 days | -0.03 % of notional a day before fees and hedging costs… (t –) | -0.27 % of notional per… (t -8.42) | – / – / – | – | dev-dead | no_signal | no gross signal | public | Only if 1-day implied volatility moves clearly above… |
| 18 | Calibrated ECMWF forecast vs Polymarket daily-temperature buckets | O | Polymarket | history screen | 1935 events (city-days) | not reported | -15.86 % per dollar, 4,229… (t -6.3) | -447.26 / – / – | – | dev-dead | no_signal | no gross signal | follow-up of own data | Only with a forecast sharper than the market's:… |
| 19 | NO on 3-15¢ temperature long shots at D−1 12:00 UTC | E | Polymarket | history screen | 1994 events (city-days) | 0.87 % per dollar at the bare midpoint, no costs (t 1.97) | -1.33 % per dollar, 3,610… (t -3.07) | – / – / – | – | dev-dead | costs | no gross signal | follow-up of own data | Only as a maker, which paper fills cannot… |
| 20 | Kalshi maker: resting bid on sports favourites (60-95¢) | K | Kalshi | history screen | 926 games (one… | not reported | -3.23 % per dollar, 926… (t -1.64) | -22.51 / – / – | – | dev-dead | no_signal | no gross signal | public | Only with a fill rule that is not… |
| 21 | Kalshi taker: buy sports favourites at a 90-98¢ ask | E | Kalshi | history screen | 350 games (one… | not reported | 0.27 % per dollar, 350… (t 0.21) | 2.41 / – / – | – | untested: E3 stopped 2026-11-22 after one… | venue | positive but not significant | public | the owner can trade the same bias on a… |
| 22 | Short stock perps after GDELT bad-news bursts, chosen by Claude | M | Binance stock perps (wallet-app… | history screen | 21 stories shorted… | not reported | 0.32 % a short, net… (t 0.22) | 0.15 / – / – | – | dev-dead (not testable forward: needs about… | no_signal | no gross signal | owner/outside model | A different prompt or source, tested only on… |
| 23 | Claude's blind 24-h predictions from single negative headlines; short drops | M | Binance stock perps (wallet-app… | history screen | 26 headlines shorted… | 1.53 % mean realized 24-h move vs QQQ from publication for… (t –) | -2.17 % a short, net… (t -2.34) | – / – / – | 2 | dev-dead | no_signal | no gross signal | owner/outside model | A different model or source, tested only on… |
| 24 | The same blind headline predictions made by Gemini 4 Neon | M | Binance stock perps | history screen | 22 headlines shorted… | not reported | -1.45 % a short, net… (t -2.08) | – / – / – | 2 | dev-dead | no_signal | no gross signal | owner/outside model | A model with a clearly different reading of… |
| 25 | Copy taker buys of the 50 most consistent Polymarket wallets,… | L | Polymarket | history screen | 778 events (t… | not reported | -12.6 % per $1 copied,… (t -3.65) | – / – / – | 2 | dev-dead | no_signal | no gross signal | public | A selection that measures what a delayed follower… |
| 26 | Maker NO bids on 3-15¢ Polymarket temperature long-shot buckets | K | Polymarket | history screen | 3757 city-days (t… | -0.17 % a dollar at primary, which has no fee (maker… (t -0.47) | -0.17 % a dollar (net… (t -0.47) | -7.35 / -19.63 / – | 2.19 | dev-dead | no_signal | no gross signal | follow-up of own data | Only with a way to tell in advance… |
| 27 | Sell YES on temperature buckets airport METARs already ruled out | F | Polymarket | history screen | 73 city-days (t… | 0.12 % a dollar at primary, which has no fee (maker… (t 12.48) | 0.12 % a dollar (every… (t 12.48) | 1.5 / 0.44 / 1.35 | 2.23 | dev-dead | costs | real but too small | follow-up of own data | Only with a process that acts within about… |
| 28 | Buy Polymarket sports favourites at a real 90-98¢ ask pre-game | E | Polymarket | history screen | 14 game start… | 4.58 % a dollar, the same 400 positions at the bare… (t 3.16) | 1.33 % a dollar (95.4%… (t 0.94) | 11.49 / – / 6.09 | 2.26 | dev-dead | costs | positive but not significant | follow-up of own data | A replication of the same rule on games… |
| 29 | Replication of #28's sports-favourite rule on 3,065 unseen games | E | Polymarket | history screen | 99 game start… | 2.13 % a dollar, the same positions at the bare side… (t 4.54) | -0.69 % a dollar (92.4%… (t -1.55) | -6.36 / – / -7.08 | 2.3 | dev-dead | costs | costs erase gross signal | follow-up of own data | Only with entries near the midpoint (a taker… |
| 30 | 'Nothing happens': buy NO on default-NO Polymarket questions at real… | E | Polymarket | history screen | 140 events (t… | -4.59 % a dollar, the same positions at the bare NO… (t -1.01) | -8.86 % a dollar (NO… (t -2.06) | -6.38 / – / -6.73 | 2.33 | untested (void: too few positions) | no_answer | void or underpowered | public | Only with a rule that qualifies about 10… |
| 31 | E1: delta-neutral OKX funding carry on the top-funding coins | H | OKX | forward paper | 7 forward trading… | 0.31 USD funding collected over the 7 forward days on a… (t –) | -0.29 % return on the… (t 1.08) | – / – / – | 2 | dead (falsifier, day 7) | costs | costs erase gross signal | public | Only if funding on hedgeable liquid coins rises… |
| 32 | Maker bid ½¢ below midpoint on sports favourites before the… | K | Polymarket | history screen | 54 game start… | 1.21 % a dollar at primary, which has no fee (maker… (t 1.63) | 1.21 % a dollar (92.5%… (t 1.63) | 7.93 / -2.38 / 6.09 | 2.35 | dev-dead | costs | positive but not significant | follow-up of own data | Only with a way to avoid fills that… |
| 33 | NO on airport-ruled-out temperature buckets, one minute after publication | F | Polymarket | history screen | 27 dates D… | not reported | 0.3 % per dollar of… (t 5.02) | 0.73 / 0.07 / 0.65 | 2.38 | dev-dead | costs | real but too small | follow-up of own data | Only with a report source faster than the… |
| 34 | Follow Polymarket wallets a two-minute follower would have profited from | L | Polymarket | history screen | 8523 events (t… | not reported | -3.13 % per dollar copied (t -3.76) | -50.82 / – / -50.82 | 2.4 | dev-dead | no_signal | no gross signal | follow-up of own data | Only with a selection that beats random wallets… |
| 35 | Fade weekend moves of US stock perpetuals on Binance | N | Binance stock perps | history screen | 24 weekends (bank… | 407.42 USD price P&L over 24 weekends, before $144.00 costs and… (t –) | 11.17 USD bank P&L per… (t 1) | 4.86 / 2.25 / 2.9 | 2.43 | dev-dead | no_answer | no gross signal | public | Only with a beta-neutral signal and a design… |
| 36 | Funding-spread carry between Polymarket Perps and Binance perps | I | Polymarket Perps + Binance… | history screen | 17 ISO-week clusters… | not reported | 17.18 USD total over 109… (t 0.61) | 0.48 / -1.42 / 0.18 | 2.45 | dev-dead | costs | positive but not significant | public | Only if spreads between venues hold for weeks… |
| 37 | Weekend price-gap convergence of stock perps across two venues | N | Polymarket Perps + Binance… | history screen | 16 weekends (P&L… | not reported | -21.94 USD total over 16… (t -1.98) | -0.63 / -0.82 / -0.59 | 2.47 | untested (void: gaps too rare) | costs | void or underpowered | follow-up of own data | Only if weekend gaps between two venues reach… |
| 38 | Kalshi price as signal for Polymarket heavy-favourite bids | G | Polymarket (Kalshi data as… | history screen | 14 games (one… | 13.45 % per dollar at Polymarket's midpoint at the first signal… (t 8.72) | 14.7 % per dollar (14… (t 11.37) | 1.02 / 0.98 / 0.7 | 2.49 | untested (void: the cheap midpoints sat… | no_answer | void or underpowered | public | Only if Polymarket's live asks on heavy favourites… |
| 39 | Copy large first bets from brand-new Polymarket wallets | L | Polymarket | history screen | 67 events (t… | not reported | 2.69 % per dollar copied (t 0.12) | -31.93 / – / -31.84 | 2.5 | untested (void: too few independent events) | no_answer | void or underpowered | public | Only with a source of insider-like signals spread… |
| 40 | Short tokens against peers before insider and private-sale unlocks | P | Binance perps | history screen | 307 entry-date clusters… | not reported | 0.64 % per $1 of… (t 0.65) | 2.49 / 1.35 / 2.25 | 2.52 | dev-dead | no_signal | no gross signal | public | Only with run-up pressure beyond the peers' drift… |
| 41 | Taker buy of stale Polymarket stock binaries using Binance perp… | Q | Polymarket (Binance perps as… | history screen | 100 target dates… | 32.17 % per dollar at the midpoint + 1c plus taker… (t 5.42) | 25.16 % per dollar (186… (t 2.38) | 14.78 / 12.8 / 12.16 | 2.54 | dev-dead | no_answer | positive but not significant | follow-up of own data | Only with entries near the midpoint, where the… |
| 42 | Maker bid at midpoint on stale stock binaries, perp model… | Q | Polymarket (Binance perps as… | history screen | 147 target dates… | 19.58 % per dollar at the first quote's price, quoted markets… (t 3.19) | 2.19 % per dollar (721… (t 0.22) | 4.11 / 2.25 / -4.7 | 2.55 | dev-dead | costs | costs erase gross signal | follow-up of own data | Only with an entry that is not adversely… |
| 43 | Maker bids on stale stock binaries, cancelled when perp turns | Q | Polymarket (Binance perps as… | history screen | 129 target dates… | 25.88 % per dollar at the first quote's price, markets that… (t 3.42) | 10.72 % per dollar (505… (t 0.84) | 11.36 / 9.95 / 3.87 | 2.57 | dev-dead | costs | positive but not significant | follow-up of own data | Only with far more independent dates than a… |

## The lab's charter: pass rule and funnel (verbatim)
## Pass, confirm, deploy
An experiment **passes** its first stage when all four hold on forward paper data, after the costs stated in its protocol:
1. **Money.** Net return on the bank it uses is at least **+5% per month**, pro-rated over the stage. This is the owner's filter from v1. Leverage counts only as the protocol states it, with liquidations simulated.
2. **Not luck.** Its t-statistic against its pre-registered control is at least max(2.0, √(2 ln N)). N is the number of experiments ever registered in the lab, killed ones included.
3. **Not one bet.** It still makes at least +2.5% per month without its single best position, coin or event cluster.
4. **Not just exposure.** If it held market exposure, it beats simply holding that exposure.

A pass moves the experiment to **confirming**: a fresh forward stage of the same length, with code and parameters unchanged. A pass in confirming makes it a **deployable candidate**. The lab then pushes the owner a message at top priority and keeps the experiment running on paper.

A result that is real but below the money bar (t ≥ the luck bar, net below +5% per month) is recorded as **"real, too small"**. It is useful for the map, but it is not a pass.

## Funnel and early stops
**Forward time is the scarce resource.**
- A slot holds one experiment for up to 21 days.
- Tokens are plentiful.
- So history screens ideas before they get a slot:
  - **Development screen.** When an idea can be replayed honestly on point-in-time history (prices, funding, resolved markets; never LLM judgment on pre-cutoff data), the director replays it first, at zero tokens.
  - **Register an experiment only if all three hold,** and its replay (when one is possible) beats its control:
    1. **Venue.** It trades on a venue the owner can use: the owner's wallet app, Binance, Polymarket or Kalshi.
    2. **Screen.** The development replay is net positive at the stress costs stated in its protocol, not merely break-even. An idea that cannot be replayed honestly skips this condition.
    3. **Power.** Its power calculation shows the bar's effect is detectable within the stage.
  - **An empty slot is fine.** Neither the number of live experiments nor the chance that one passes is a reason to register.
  - Ideas that fail the screen get a "dev-dead" row in `knowledge/strategies.md` and never get a slot.
  - A development result never counts toward the bar.
  - **Screens run back to back** (the owner, 2026-11-23). Development screens do not hold a slot. The director runs them back to back: when a screen reaches its verdict, it starts the next-ranked candidate from the map, within the budget ceiling.
    - Screens spend at most 30% of the weekly limit over any 7 days.
    - A screen passes only at t ≥ max(2, √(2 ln S)), where S is the number of screens run so far (`lab/tick.py --status` shows S and the bar).
    - Each screen names a mechanism not yet in `knowledge/strategies.md`, or a revive condition that now holds.
    - The three registration conditions for live experiments do not change.
- **Early stop.** Every protocol states two rules that `metrics()` checks at each weekly checkpoint:
  - **Early pass (flag `early_pass`):** all four pass conditions hold, with the luck bar raised by 1.0. The experiment then moves to confirming at once.
  - **Futility (flag `futile`):** a mechanical test shows the money bar is out of reach by the end date. The experiment is then killed.
- **No look without a reason.** A checkpoint with no decision flag is recorded as a mechanical continue and costs no tokens.

## The director's rules for choosing the next test (verbatim)
## Choosing the next experiment
1. **Rank the candidates in `knowledge/map.md` by P ÷ weeks.**
   - Tokens change the ranking only when the lab's 7-day spend is above 35% of the weekly limit (`--status`). Then rank families marked mid or high on tokens below every family marked 0 or low.
   - You may add a family when research shows a mechanism the map lacks. Give it a P and the reason.
2. **Take the best-ranked family that passes all five rules:**
   - it trades on a venue the owner can use: the owner's wallet app, Binance, Polymarket or Kalshi (Kalshi added by the owner on 2026-11-30);
   - at most 2 live experiments in that family;
   - the charter's pivot rule;
   - no repeat of a dead strategy in `strategies.md` unless there is new information or a new argument, which you must write down;
   - its data is reachable from GitHub's US runners (`LEARNINGS.md`, "Ops"), or you verified another keyless source with `--run`, or it comes from the Mac fetcher (charter hard rule 2; running since 2026-11-29).
     - **To get Mac data,** add a request to `lab/macfetch.json`; its "about" lists the fields. Only binance.com and bybit.com hosts, GET only, no keys. Read the results with `lab/mac.py`; `lab/macdata/status.json` shows each entry's last success and last error.
     - **The record runs forward only,** from the day you add the entry, every 30 minutes while the Mac is awake, with gaps while it sleeps. A protocol that uses it skips a unit with no record (never fills it from later data) and counts missing hours against its falsifier.
     - Set `experiment` on an entry once a live experiment depends on it, so the tick warns when the data stop.
     - A new host needs a session on the Mac: say so in your report and `summary.txt`.
3. **Break near-ties** (ranks within 20% of each other) in this order:
   1. a family the lab has never tested;
   2. the experiment that answers in fewer weeks;
   3. fewer tokens.
4. **Design the cleanest single test of that family's mechanism.**
   - Before writing code, run the cheapest checks: are the data reachable, are the costs known, and will there be enough independent units by the end date? Do the power arithmetic, including how many units the stage needs to detect the bar's effect.
   - If the answer is no, pick the next family.
5. **Screen on history before taking a slot** (the charter's "Funnel").
   - Screen up to 3 concrete candidates, preferably from different families, with zero-token development replays. Put the scripts in `screens/<YYYY-MM-DD>-<slug>/` and run them with `.venv/bin/python -I lab/tick.py --run screens <YYYY-MM-DD>-<slug>/<script>.py`. Use only point-in-time history, and never LLM judgment on data from before June 2026.
   - Register the best candidate only if it meets the charter's three registration conditions (venue; replay net positive at its protocol's stress costs; power to detect the bar within the stage) and its replay beats its control.
   - Give each candidate that fails a "dev-dead" row in `knowledge/strategies.md`, with its numbers.
   - An idea that cannot be replayed honestly (LLM judgment, live order books) skips the screen. It then needs a power plan that reaches a verdict within the stage.
6. **Record p.** p is your probability that this specific experiment passes, after its screen, as a number between 0 and 1. Calibrate it against the map's P and the screen's strength, and pass it with `--p`. Over-stating p only inflates the digest's number. Every closed experiment shows how calibrated your p values were.
7. Use web research where it can change the decision: papers, API docs, fee schedules. Don't spend tokens on research that cannot.

## The lab's method rules (verbatim)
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
12. **Filter only on what was known at entry.** Final volume, final liquidity and "resolved cleanly" all look ahead. Upsets attract volume, so a final-volume filter over-samples upsets and makes favourites look worse (item 11). A bias called "conservative" protects only one verdict, so say which one.

## The lab's research map (families, the director's own probabilities)
P is the director's probability that a clean forward test in the family finds a strategy that passes the bar within about 6 weeks.

| Family | What it bets on | P | Weeks | Tokens | Status |
|---|---|---|---|---|---|
| A. Price patterns on liquid crypto | Momentum, reversal, trend, ensembles | 1% | 3 | 0 | exhausted |
| B. Exchange-event trades | Listings, delistings | 2% | 8+ | 0 | parked |
| C. LLM judgment late in a market's life | Claude reads news better than the price | 2% | 3 | mid | exhausted |
| D. LLM judgment early in a market's life | TimeSeek: LLMs beat prices early, lose near the close | 2% | 6 | high | candidate, blocked on power: no forward design meets the registration condition. A replay on… |
| E. Mechanical prediction-market biases | Favourite/longshot, "nothing happens", YES premium | 1% | 3-6 | 0 | parked: every bias measured at a real ask sat at or below break-even; "nothing… |
| F. Locked arbitrage inside one venue | Mispriced baskets and ladders; outcomes already settled by public data | 0.5% | 3 | 0 | open: settlement lag closed (harvested before the report is public); Check B reported NO… |
| G. Cross-venue prediction markets | Gaps between two venues on one event: Polymarket vs Kalshi, or vs Binance… | 0.5% | 6 | 0 | closed (costs) on Kalshi: the gap lives in wide Polymarket books nobody trades; a… |
| H. Crypto carry (funding premium) | Leveraged longs pay shorts; collect it delta-neutral | 1% | 3 | 0 | closed (costs): E1 dead, and its verdict holds for Binance at current funding. Revive… |
| I. Cross-exchange funding spreads | The same asset pays different funding on two venues; collect the difference with… | 0.5% | 3 | 0 | closed (costs): spreads fade within days on four venues, and a snapshot of the owner's wallet app's… |
| J. Volatility risk premium | Implied volatility above realized; sell delta-hedged crypto options | 0.5% | 4 | 0 | closed (no signal): a seller on Binance gets no premium at today's prices, as… |
| K. Liquidity provision and rewards | Maker spread and rewards on prediction markets | 1% | 3 | 0 | parked: fills adversely selected three times; a slow maker keeps about 1% a dollar… |
| L. Following skilled wallets | Polymarket wallets with persistent profit; follow their new positions after a delay | 0.3% | 3 | 0 | parked: two screens dev-dead (25, 34) and one void (39); picked wallets copied no… |
| M. LLM reading of company news | Headline or filing tone predicts the next days' stock move | 1% | 4 | mid | exhausted for headlines on perp-listed names |
| N. Equity calendar and structural anomalies | Turn of month, overnight drift, index rebalancing; weekend closures (Binance stock perps trade… | 0.5% | 8+ | 0 | parked: weekly units cannot reach power in a stage; venues stay aligned through the… |
| O. Weather markets vs public forecasts | Polymarket daily-temperature buckets priced by retail traders; a public model forecast (ECMWF/GFS) prices… | 1% | 4 | 0 | parked |
| P. Token unlocks (scheduled supply) | Insiders and private-sale investors receive vested tokens on contractual dates and sell or… | 0.3% | 6 | 0 | closed (no signal): no run-up pressure beyond the peers' drift, and a stage could… |
| Q. Stale stock binaries outside exchange hours | Polymarket's daily "Up or Down" markets on stocks and ETFs (resolved on the… | 0.1% | 6 | 0 | closed (costs): the gap sits at the quoted midpoint; a taker (#41), a resting… |

# Вопрос

Ты независимый рецензент. Выше пакет фактов о лаборатории. С августа 2026 она проверила 43 идеи и не получила ни одной, прошедшей её планку. Опирайся только на пакет. Отвечай по-русски. На строки таблицы ссылайся как #N.

1. Назови три главные причины, почему проходов нет, по убыванию веса. Каждую привяжи к строкам таблицы и к пунктам правил.
2. Что изменить в планке, воронке, источнике идей и ограничениях. Расположи по убыванию ожидаемого влияния на шанс получить хотя бы один честный проход.
3. Предложи до пяти идей или семейств, которых нет в таблице. Для каждой: кто платит и почему продолжает платить, как проверить за 21-42 дня, на какой из разрешённых площадок.
4. Оцени вероятность хотя бы одного прохода за 3 месяца: как есть и с твоими правками. Одно число на каждый случай и одно предложение почему.

Не пересказывай пакет. Если для вывода не хватает данных, назови, каких именно.
