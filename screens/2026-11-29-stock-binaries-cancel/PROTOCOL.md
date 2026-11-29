# Screen 27 (2026-11-29): screen 26's maker bids, cancelled at the first minute the perp turns against them

Director, `next screen: S = 27, bar t >= 2.57`. Written at 2026-11-29 about 18:50 UTC, before this screen read any
price, midpoint, trade or outcome. Its sha256 is appended to `protocol-hashes.jsonl` at the start of every phase of
`screen.py`; if the role cannot commit, that log is the proof of order.

## Why this screen: a revive condition that now holds
- Strategy #42 (screen 26, family Q) is dev-dead. Its revive condition (`knowledge/plain.json` reasons 42, marked cheap
  on 11-29 08:50, before this run): "cancel the bid in the same minute the 24/7 stock price turns against us; check on
  the same days of history". This screen is exactly that, with no other change to screen 26's rules.
- **Seen data, disclosed.** Screen 26 read these markets' midpoints, tapes, fills and outcomes (target days
  04-01..11-27), so the no-cancel result (+2.2% a dollar, t 0.22) and its adverse selection are known. No newer trading
  day exists (11-27 was the last before this weekend). The cancel rule adds no free parameter: a bid rests only while
  the entry condition that placed it still holds (threshold θ = 8¢, screen 26's).
- **Why run it although registration is not expected.** A 42-day stage needs a per-date Sharpe of about 0.54 (screen
  26's registration test); screen 25's unexecutable midpoint version showed 0.43. So a pass would most likely be "real,
  but a stage cannot confirm it". The screen settles Q's last cheap revive: whether any execution the lab can replay
  keeps the midpoint gap. That decides whether family Q closes as "costs" in the map and in the end test.

## Mechanism
As screen 26: while the exchange is shut, Polymarket's daily "Up or Down" midpoints lag Binance's 24/7 perp. Screen 26's
resting bids were filled mostly when the gap was wrong. **Bet:** some of those fills followed a perp move against the
bid that a minute-level process would have seen; cancelling then keeps the fills that come while the edge still holds.
**Against:** fills inside the minute of a move, and sellers who watch the real stock's pre-market quotes, are not
avoided by a perp-based cancel at 1-minute grain.

## Universe and data
Exactly screen 26's (`../2026-11-29-stock-binaries-maker/PROTOCOL.md`, "Universe" and "Data"): the markets of screen
25's listing on the 17 own-perp tickers plus SPX (SPYUSDT), NDX (QQQUSDT) and RUT (IWMUSDT); target days that are
trading days; Binance 1-minute klines (data.binance.vision monthly 2026-02..10, daily 11-01..11-27); CLOB
`/prices-history` midpoints (fidelity 1, ≤ 10 minutes old); full Data API v2 tapes (`taker_only=false`); outcomes from
CLOB `/markets/<id>`, read only in the `sim` phase; the same calendar and DST dates.
- **New input:** every 1-minute bar close inside the bid windows. The bar with open time o closes at o + 60 s, and its
  close is known then.

## Rules
1-5. **Screen 26's rules 1-5 unchanged:** σ and the model P_up = Φ(r ÷ (σ √f)); hourly decision times from 17:00 ET on C
   to 09:00 ET on D; a bid on side k at b_k = the side's midpoint rounded down to the cent when P_k − b_k ≥ θ = 0.08,
   resting until the next full hour (the 09:00 bid until 09:30 ET); trade-through fills on the full tape at b_k, no fee;
   at most $50 of cost per market; $1,000 bank.
6. **Cancel (new).** For a bid placed at t with end E, at every minute end e = t + 60 s, t + 120 s, … < E where the perp
   bar ending at e exists: r_e = ln(M_e ÷ M_C), f_e = 0.75 + 0.25 × (1 − h_e ÷ T) with h_e the hours from C to e, and
   P_k(e) from rule 1 with the same σ. At the first such e with P_k(e) − b_k < θ, the bid is cancelled at e + 1 s.
   A minute without a bar triggers nothing. No new bid is placed before the next full hour.
7. **Fill window.** Rule 4's rows count only when t < row time ≤ E and row time < the cancel time (if any).

## Costs
- **Primary:** rules 4 and 7 at b_k, no fee; cancel effective 1 s after the bar's close.
- **Stress:** only rows at least 1¢ beyond the bid count (screen 26's stress), the price paid is b_k + 0.5¢, and the
  cancel takes effect 60 s after the bar's close.

## Control
- **Gate control: cash** (the strategy's P&L against zero), as in screens 25 and 26.
- **Gate 5 control: the same bids without rule 6** (screen 26's rule, replayed here on the same data). The cancel must
  add value per dollar. Screen 26's coin-flip-side maker is reported as information.

## Statistics and bar
- **Unit:** the target date; a date's P&L is the sum of its markets' fills. t = mean ÷ sd × √n over dates with fills.
- **Pass needs all five:** (1) luck: t ≥ 2.57; (2) stress: total P&L at stress > 0; (3) money: total P&L ÷ $1,000 ÷
  months ≥ +5% a month, months = (last − first target date with an eligible market + 1 day) ÷ 30.44; (4) not one bet:
  ≥ +2.5% a month without the best date, and without the best ticker; (5) net a dollar above the gate-5 control's.
- **Void:** fewer than 150 filled markets, fewer than 40 dates with fills, more than 2% of eligible markets with an
  incomplete tape, or more than 5% of the minute checks of rule 6 without a perp bar.
- **Screen power (stated before data):** screen 26's 147 dates with fills give t ≥ 2.57 only at a per-date Sharpe of
  about 0.21; screen 26 showed 0.018 without cancels, and the midpoint upper bound is 0.43.

## Registration test (applies only to a PASS)
Unchanged from screen 26: projected t in a 42-day stage = per-date Sharpe × √(28 × dates with fills ÷ trading days)
must be ≥ 2.84. A pass below it is recorded as a real effect a stage cannot confirm; Q then stays parked, not closed.

## Information (no gate)
Cancel rate (bids cancelled before their end); fills and per-dollar return with and without rule 6; by decision hour
(the 09:00 ET half hour), month and kind; adverse selection at the first quote's price (filled against never filled);
the cancel threshold at 4¢ and 0¢ instead of θ; a 60-second cancel latency alone; θ 5¢ and 12¢ with rule 6; the
coin-flip-side maker.

## After the verdict
A fail gets a "dev-dead" row in `knowledge/strategies.md` and family Q closes as "costs" (the gap sits at the quoted
midpoint, and neither a taker, a resting bid, nor a bid cancelled within the minute keeps it). A void gets an
"untested" row. A pass that meets the registration test becomes an experiment replaying these decisions forward from
the daily 1-minute archives, the CLOB midpoint history and the full tape; a pass that does not is recorded as above.
