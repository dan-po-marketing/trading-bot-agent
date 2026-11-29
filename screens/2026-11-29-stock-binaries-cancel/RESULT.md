# Screen 27 result: FAIL (dev-dead, strategies #43), on the luck gate alone

Protocol `PROTOCOL.md`, sha256 `e17cd41a…bf59736`, logged unchanged at the perps (18:31:23 UTC), poly (18:31:24) and
sim (18:35:00) phases (`protocol-hashes.jsonl`). Outcomes were first read in the `sim` phase. Bar t ≥ 2.57 (S = 27).
Revive of #42 (`knowledge/plain.json` reasons 42, marked cheap on 11-29 08:50).

## Order of work
1. `PROTOCOL.md` written before any data of this screen. The role cannot commit (tried again this run), so the hash log
   is the proof of order.
2. `screen.py perps` and `screen.py poly` side by side: 18 perps' 1-minute bars (Feb-Nov) kept as minute arrays, under
   3 minutes; 2,815 markets' hourly midpoints and full tapes, 3.1 minutes, 0 errors. `wait.py` only counted files.
3. `screen.py sim`: outcomes, replays, verdict (`results.json`, `units.json.gz`).

## Data
2,815 markets in the universe, 2,470 eligible, 0 incomplete tapes, 0 unresolved; 165 target days (04-01..11-27),
7.92 months. Rule 6 made 569,461 minute checks inside bid windows; none lacked a perp bar.

## Result (screen 26's bids, cancelled at the first minute the model's edge fell below θ = 8¢)
| | Value | Gate |
|---|---|---|
| Fills / filled markets / dates | 505 / 331 / 129 | void needs < 150 markets or < 40 dates: not void |
| Cost / P&L | $8,389 / +$899.57 = **+10.7% a dollar** | |
| t by date | **0.84** (by market 1.20) | luck ≥ 2.57: **FAIL** |
| Bank | **+11.4% a month** | money ≥ 5%: pass |
| Stress (fills ≥ 1¢ through, +0.5¢, cancel 60 s late) | +$787.63, +9.0% a dollar, +9.9% a month | > 0: pass |
| Without the best date (04-13) / ticker (AMZN) | +3.9% / +7.2% a month | ≥ 2.5%: pass |
| Gate-5 control: the same bids without cancels | 722 fills, +1.8% a dollar (t 0.19), +3.5% a month | beats it: pass |

**Verdict: FAIL** on luck alone. Registration test (information, since it applies only to a pass): per-date Sharpe
0.074, projected t in a 42-day stage 0.35 against 2.84.

## Information (pre-registered, no gate)
- **Cancels:** 3,420 of 12,292 hourly bids (28%) were cancelled before their end. Fills from bids that were later
  cancelled (the fill came before the cancel) lost −10.4% a dollar (199 fills); bids never cancelled made +28.3%
  (306 fills, t 1.75).
- **Fill rate:** 331 of 1,461 quoted markets (23%); 3.1 fills and 2.0 filled markets a trading day; median fill $7.80.
- **Adverse selection, smaller:** at the first quote's price, markets that later filled returned +25.9% a dollar
  (t 3.42, n 331) and markets never filled +41.4% (t 9.66, n 1,130). Without cancels (screen 26) it was +19.6% against
  +46.6%.
- **The half hour before the open:** 09:00 ET fills −16.0% a dollar (49 fills), against −56.6% (61) without cancels;
  08:00 ET +37.9% (54).
- **By month:** April +110.9%, May −27.5%, June +42.9%, July −32.8%, August +29.0%, September −22.0%, October −16.4%,
  November +1.0% a dollar. September-November together −$234.72 (−10.4% a dollar).
- **By kind:** stocks +24.2% a dollar (264 fills, t 1.20), ETFs +2.7% (114), indices +1.9% (127).
- **Cancel threshold:** 4¢ +7.0% a dollar (679 fills, t 0.66); 0¢ +3.8% (708, t 0.38). A 60-second cancel at primary
  prices +10.4% (525, t 0.83).
- **θ with cancels:** 5¢ +4.7% a dollar (1,038 fills, t 0.59); 12¢ +29.8% (184 fills on 62 dates, t 1.29).
- **Coin-flip-side maker (no model, no cancel):** 4,384 fills, −8.8% a dollar (t −3.45), as in screen 26.

## Reading
- Cancelling within the minute does keep part of the gap: +10.7% a dollar against +1.8% for the same bids left to
  rest, and the pre-open losses shrink from −56.6% to −16.0% a dollar. Fills that came just before the perp turned
  still lost.
- But the money arrives in a few dates and months. With about two filled markets a date, each a coin-flip-sized
  outcome at a mean price of 34¢, the date P&L is too noisy: t 0.84 over 129 dates. The months alternated, and
  September-November lost, as the taker version (#41) faded from September.
- Q's last cheap revive is spent. A taker (#41), a resting bid (#42) and a bid cancelled within the minute (#43) all
  fail, and even the best of them would need far more dates than a stage holds (projected t 0.35 in 42 days; about
  0.7 in six months at the same rate). Family Q closes as "costs", as the protocol set before the data.

## Disclosures
- **The protocol's time line is wrong:** it says "about 18:50 UTC", an estimate written before checking the clock. The
  file existed before 18:31:23 UTC, the first hash entry, and was not changed afterwards (sha256 above).
- **Re-downloaded data differ slightly from screen 26's:** the gate-5 control (screen 26's rule) gave 722 fills and
  +$275.55, against screen 26's 721 fills and +$325.55. One tape row or midpoint point appears to have changed between
  the two downloads (10 hours apart). The difference is far smaller than the gap between the strategy and its control.
- The cancel rule uses only the bar ending at each minute; a move inside the minute of a fill could not be avoided,
  which is why fills from bids that were cancelled later still count.
