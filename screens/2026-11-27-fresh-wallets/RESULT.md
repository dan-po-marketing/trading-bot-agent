# Result: screen 2026-11-27 (S = 23), copy large first bets from brand-new wallets — VOID

Protocol: `PROTOCOL.md`, sha256 `6f780662…12703fe9d2`, logged at every phase from `tape` (19:46:54 UTC) to `score`
(20:10:04). `results.json` sha256 `60d68d92…ff05fe7cb` (logged 20:10:08).

## Disclosures
- **Header time.** The protocol's header says it was written "from about 20:00 to 20:25 UTC". That is a misestimate: the
  file was finished before the first phase hashed it at 19:46:54. It stays unedited so the hash still matches.
- **One code edit before scoring, none to the rules.** At 20:00 UTC, after the `tape` phase showed that the global tape
  ends at 09-30 23:00 UTC, and before any price window was fetched or anything was computed from outcomes (the gamma
  facts, which hold final prices, had been downloaded but not read), `screen.py`'s bank divides by the days from the
  window's actual start to the cutoff (57.7), as the protocol's "Windows" and "Bank" sections define it, instead of the
  hard-coded 66 (09-22 to the cutoff). The 66-day figure is still reported (`monthly_pct_66_days`); it is the stricter
  one. Neither changes the verdict.
- `events.py` (the event table below) was written after the verdict, for information.

## Data
- **Global tape** of taker buys ≥ $1,000: 529 pages, 528,144 rows, newest 11-27 19:4x, oldest 09-30 23:00 UTC (the
  cursor ended there). The window is therefore 09-30 23:00 .. 11-17 (48 days), above the 30-day minimum.
- 330,265 rows passed the price band and the slug/title exclusions; facts for all 41,636 of their markets.
- 3,319 wallets had an eligible buy. At their first one, 700 were new (at most 20 earlier trades, all within 7 days)
  and 2,619 established (all used as the control; under the 4,000 cap). 434 of the 682 scored new-wallet copies came
  from wallets with no earlier trade at all.
- Every price window and mark answered; 17 new-wallet signals had no entry midpoint (2.4%).

## Result

| | Copies | Events | Mean a dollar | t (by event) | Won | Mean entry |
|---|---|---|---|---|---|---|
| New wallets, primary (2 min, +1¢) | 682 | 67 | +2.7% | 0.13 | 40.6% | 44.0¢ |
| New wallets, stress (5 min, +2¢) | 688 | 68 | −1.6% | −0.08 | | |
| New wallets, 10 min (information) | 690 | 68 | +1.4% | 0.07 | | |
| Established wallets, primary | 2,576 | 234 | −4.9% | −0.86 | 57.5% | 59.5¢ |

- **VOID:** only 67 events carry a scored new-wallet copy; the protocol required 150.
- Without the best event (Serbia's parliamentary election), the new-wallet mean is −12.8% a dollar (t −0.72).
- New minus established: +7.6% a dollar per copy, but the Welch t on event means is −0.90.
- **Bank** ($20 a signal, $1,000): −$614.73, −32% a month (−28% over 66 days). It took only 139 of 682 signals: 96
  copies sat in markets still open at the cutoff, though every market's `endDate` fell within 7 days of the buy.
- Every pre-registered information line is negative without its best event: prices < 30¢ +18% (25 events, −9.6%
  without Brazil's presidential race), 30-60¢ +19% (30 events, −22% without Serbia), > 60¢ −28% (38 events); buys of
  $1-5k +5.5% (−12% without the best), $5-20k −8.8%, ≥ $20k −15.8% (9 events); wallets with no earlier trade −3.6%.
- **Forward power:** about 60 events in a 42-day stage at an event-level sd of 1.47 a dollar; a stage could see only an
  edge of about 54% a dollar.

## Where the copies were (exploratory, `events.py`)
526 of 682 new-wallet copies (77%) and 36 of 67 events were elections (event slugs naming an election, a vote, a party
or an office). The largest events: Brazil's presidential race 158, Israel's next prime minister 89, Serbia's parliament
79, the Ballon d'Or 59, Israel's legislature 42, Jensen Huang's resignation 39, the US Senate 33, Texas Senate 30; the
Ballon d'Or and Jensen Huang are the only non-elections among them. Established wallets' copies were 65% in election
events.

## Verdict for the map
Untested (void: too few independent events), class `no_answer`. The insider signature exists in the tape, but large
first bets from new wallets fall in about 1.4 separate events a day, mostly elections, and the void sample leaned
nowhere (t 0.13, negative without its best event).
