# Screen 26 result: FAIL (dev-dead, strategies #42)

Protocol `PROTOCOL.md`, sha256 `bfc41d7d…db888`, logged unchanged at the perps, poly and sim phases
(`protocol-hashes.jsonl`). Outcomes were first read in the `sim` phase. Bar t ≥ 2.55 (S = 26). Revive of #41.

## Order of work
1. `probe.py` (coverage only: listing tickers, perp symbols in the 11-22 snapshot and in data.binance.vision's listing;
   no price, midpoint, trade or outcome).
2. `PROTOCOL.md` written; then `screen.py perps` and `screen.py poly` side by side (data; 3.1 minutes for 2,815
   markets' hourly midpoints and full tapes, 0 errors; 18 perps, no missing month except TTWO's June, before listing);
   then `screen.py sim` (outcomes, replay, verdict). `wait.py` only counted files.

## Data
2,815 markets in the universe (17 own-perp tickers plus SPX, NDX and RUT), 2,470 eligible (σ and at least one hourly
decision with a perp price and a midpoint), 0 incomplete tapes, 3 unresolved; 165 target days (04-01..11-27),
7.92 months.

## Result (θ 8¢, bid at the midpoint rounded down, trade-through fills, $50 a market, $1,000 bank)
| | Value | Gate |
|---|---|---|
| Fills / filled markets / dates | 721 / 467 / 147 | void needs < 150 markets or < 40 dates: not void |
| Cost / P&L | $14,847 / +$325.55 = **+2.2% a dollar** | |
| t by date | **0.22** (by market 0.32) | luck ≥ 2.55: **FAIL** |
| Bank | **+4.1% a month** | money ≥ 5%: **FAIL** |
| Stress (fills ≥ 1¢ through, +0.5¢) | +$178.27, +1.2% a dollar, +2.3% a month | > 0: pass |
| Without the best date (08-05) / ticker (AMZN) | −4.7% / −1.1% a month | ≥ 2.5%: **FAIL** |
| Unselected baseline (coin-flip side, every hour, no θ) | 4,381 fills, −8.8% a dollar (t −3.45), −90% a month | beats it: pass |

**Verdict: FAIL** on luck, money and not-one-bet. Registration test (information, since it applies only to a pass):
per-date Sharpe 0.018, projected t in a 42-day stage 0.09 against 2.84.

## Information (pre-registered, no gate)
- **Fill rate:** 1,461 markets quoted, 467 filled (32%); 4.4 fills and 2.8 filled markets a trading day; median fill
  $13.54; mean price paid 35¢.
- **Adverse selection:** at the first quote's price, markets that later filled returned +19.6% a dollar (t 3.19,
  n 467) and markets never filled +46.6% (t 10.0, n 992). The fills themselves, at the prices they got, +2.2%.
- **By month:** April +40%, May −31%, June +38%, July −21%, August +42%, September −36%, October −31%, November −12%
  a dollar.
- **By kind:** stocks +1.9% (401 fills), ETFs +4.8% (150), indices −0.0% (170). Seen tickers +3.1%, new (SPX, NDX,
  RUT) −0.0%.
- **By hour:** 09:00 ET, the last half hour before the open, −56.6% a dollar (61 fills, t −2.30); 08:00 ET +36.5% (87).
- **θ:** 5¢ +0.2% a dollar (1,440 fills, t 0.03); 12¢ +9.8% (247, t 0.55).
- **The lag on unseen instruments:** on SPX, NDX and RUT the model's Brier beat the midpoint at 6,904 hourly decisions
  (0.2251 against 0.2306), t 1.43 by date.

## Reading
- The midpoint gap is real again (+46.6% a dollar on quoted markets nobody sold into), but a resting bid is filled
  mostly when the gap is wrong: the same pattern as #20, #26 and #32. A random-side maker at the midpoint loses 8.8% a
  dollar here, so the books' takers are informed; the perp signal recovers about 11 points of that, not enough.
- With #41 (the taker version, which faded from September), both executions open to the lab fail. Q closes as
  "costs": a signal at the quoted midpoint that the price one can actually trade at erases.

## Disclosures
- Markets whose tape could not be completed would have been dropped from the replay; there were none.
- Decision hours include weekend and holiday daytime hours (the protocol's "weekends and holidays included"), which is
  why fills appear at 10:00-16:00 ET (43 fills).
