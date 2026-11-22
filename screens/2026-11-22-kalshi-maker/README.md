# Screen 2026-11-22: Kalshi sports games, favourite side as a maker (family K), and as a taker (family E)

Written by the director on 2026-11-22 at about 02:00 UTC, **before any outcome was scored**. The probes (`probe.py`,
`probe2.py`) read data access and timing fields only.

## Why this screen
- Bürgi, Deng & Whelan (CEPR DP 20631, 2025; 300,000+ Kalshi contracts): prices show a favourite-longshot bias;
  high-priced contracts win more often than priced and earn small positive returns; **makers earn more than takers** at
  every price (VoxEU: takers lose about 32% on average, makers about 10%).
- So the cleanest test of family K (liquidity provision) is: rest a bid on the expensive side of a sports game market,
  get filled only by takers who buy the cheap side, hold to the result.
- Polymarket could not be replayed for makers: its history has midpoints only. Kalshi's public API has, keyless from a
  runner (probes): 1-minute candlesticks with the best YES bid and ask, and every trade with the taker's side.

## Data (point in time)
- **Markets:** `GET /markets?series_ticker=S&status=settled&min_close_ts&max_close_ts`, for S in KXNBAGAME,
  KXNHLGAME, KXNCAAMBGAME, KXNCAAFGAME, KXNFLGAME, KXEPLGAME. All six series have `fee_type`
  `quadratic_with_maker_fees`. Window: `expected_expiration_time` (E) from 2026-10-23 00:00 to 2026-11-21 00:00 UTC.
  Markets with a result other than yes/no are dropped.
- **Quotes:** `GET /series/S/markets/T/candlesticks?period_interval=1` from E − 30 h to E − 5 h. The quote at decision
  time t is the `yes_bid.close` and `yes_ask.close` of the last candle whose `end_period_ts` ≤ t.
- **Trades:** `GET /markets/trades?ticker=T&min_ts&max_ts`, E − 30 h to E − 5 h. Block trades are ignored.
- **Pre-game only:** `occurrence_datetime` = E is the expected end of the game, and in-play volume starts about 3 h
  before it (`probe2.py`). Every order is cancelled at E − 5 h, so no order rests in play.

## Rule K (maker, family K)
1. **Decision times:** every full UTC hour t with open_time ≤ t ≤ min(E − 5 h, close_time) and t ≥ E − 29 h.
2. **Side:** with YES bid yb and ask ya at t, the side S is YES if (yb + ya)/2 ≥ 0.5, else NO. S's bid b_S and ask a_S
   are (yb, ya) for YES and (1 − ya, 1 − yb) for NO. Skip if yb ≤ 0 or ya ≥ 1 or ya ≤ yb.
3. **Eligible:** 0.60 ≤ b_S ≤ 0.95, the event has no position yet, and this market has no fill yet.
4. **Order:** a bid for S at b = min(b_S + 0.01, a_S − 0.01) (improve by 1¢ when the spread is at least 2¢, else join),
   for $20 ÷ b contracts. It rests until t + 1 h, then the rule runs again.
5. **Fill (trade-through):** a non-block trade in (t, t + 1 h] in which the taker bought the other side and S's price
   was strictly below b. Fills accumulate up to the order size. If anything filled in the hour, that is the event's
   position, at price b, and every other order in the event stops.
6. **Hold** to the result. Payout $1 a contract if S won.
- **Costs, primary:** Kalshi maker fee 0.0175 × contracts × b × (1 − b). **Stress:** that fee rounded up to the whole
  cent, plus 1¢ a contract.
- **Control (same exposure, taken instead of made):** at the decision time t of the order that filled, buy the same
  side at a_S for $20, taker fee 0.07 × C × p × (1 − p).

## Rule E (taker, family E)
At the first decision time (same grid, same pre-game cutoff) where S's ask a_S is within [0.90, 0.98] and the event has
no position, buy S at a_S for $20, taker fee 0.07 × C × p × (1 − p). Hold to the result. Control: cash.
Stress: fee rounded up to the cent plus 1¢ a contract.

## Gate (charter "Funnel")
- **Rule K passes** if its mean net per dollar at primary costs is above 0 **and** above the control's mean net per
  dollar on the same events.
- **Rule E passes** if its mean net per dollar at primary costs is above 0.
- Each event holds at most one position, so the t is over events. If both pass, the one with the higher t is the
  candidate for a slot.
- Reported for both: positions, events, win rate against the average price, net per dollar (primary, stress), t, by
  sport, by price band, by half of the window, and a $1,000-bank daily book (realized when each game settles).

## Known limits, stated before the result
- **Trade-through fills are conservative on fill count** (a real maker at the touch also fills without trade-through) and
  **select adverse fills** (the price moved through the order). Real makers would see better fills than this replay.
- **Queue and our own impact are ignored.** A 1¢ improvement would make the paper order the best bid. Real
  competitors would also improve, so trade-through fills could come later.
- **Kalshi is US-only.** A pass may not be deployable for Daniel; the mechanism would then need a Polymarket test.

## Run log (after the design above)
- **Download** (`screen.py download`, 01:52-02:34 UTC): 3,678 markets listed in the window. 3,673 were cached after
  one rerun to fill transient HTTP errors; 5 failed twice and are missing, at random with respect to outcomes. No trade
  list was truncated.
- `--run` stops a script after 20 minutes, so the download ran in two resumable passes. No outcome was scored
  before the full download.

## Results (`screen.py analyze` → `results.json`), scored once
**Rule K (maker) fails the gate: dev-dead** (`knowledge/strategies.md` #20).
- 926 games filled: won 73.7% at an average price of 75.5%. **−3.2% a dollar (t −1.64)**, stress −4.9%.
- On the same games, the control (taking the same side at the decision hour's ask) lost −6.0% (t −3.1). The maker beat
  it by +2.8% a dollar (paired t 31), so the gate's second condition held, but not the first.
- Fills come when the favourite's price falls through the bid, and those games went on to lose more often than priced.
- Cuts, for the record only, since none is a basis for a new rule on these data:
  - NBA +6.0% (n 167), NHL +4.9% (n 68), NFL −0.8% (n 16), college basketball −5.9% (n 388), college football
    −6.5% (n 258), EPL −11% (n 29);
  - price band 90-96¢ +2.4% (n 119), every lower band negative;
  - halves −1.2% and −5.2%.
- Bank view: −21.8% over the 29 days with $20 orders, and a peak of $1,577 staked.

**Rule E (taker at 90-98¢) passes the gate, barely** (`knowledge/strategies.md` #21).
- 349 games: won 95.1% at an average ask of 94.4%. **+0.29% a dollar (t 0.24)**, stress −0.77%.
- Almost all of it was college basketball (288) and college football (48).
- Halves +1.8% and −1.2%. Bank view: +2.0% over the window with no cap, peaking at $1,284 staked.
- **Void check** (`void_check.py`, written after the result; a known limit of the download): 5 void games (10 markets)
  had been dropped. Rule E would have bought one of them, a 97¢ favourite that settled at 91¢: −6.4%. With it, 350
  games make **+0.27% a dollar (t 0.21)**. The gate still holds.

`e3/exp.py` is a forward version of **rule K**, drafted while the download ran. It was never run, tested or
registered. It is kept as a starting point for a later maker design with a different fill rule.

**Decision:** rule E took the free slot as **E3**, registered 2026-11-22 02:40 UTC at p 0.03.
- Its protocol adds two things the screen lacked: a 50-position cap for the $1,000 bank, and void games settled at
  their value.
- Its power section says plainly that the 21-day stage detects only an edge of about +3% a dollar or more.
