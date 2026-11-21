# Screen: Polymarket daily-temperature buckets vs the public ECMWF forecast (family O)

Director, 2026-11-21. A development screen (charter, "Funnel"); it never counts toward any bar. This file was written
before any outcome was scored. `probe.py` only checked data access, live spreads and the resolution rules.

## What the probe established (2026-11-21, `probe.py`, `books-probe.json`)
- **Listing:** gamma `/events?tag_slug=highest-temperature&closed=true&end_date_min/max` returns every city's event
  of a day (51 on 2026-09-10), with its bucket markets, `outcomePrices` and `clobTokenIds`.
- **Resolution:** the highest routine METAR temperature (tenths °C) at one airport, on the station's **local** date.
  °C buckets: the value rounded to the nearest whole degree, halves up. °F buckets: 2 °F wide in the US.
  Events close about 0-6 h after the local day ends.
- **Forecast, point-in-time:** Open-Meteo's Single Runs API (`single-runs-api.open-meteo.com/v1/forecast`,
  `run=YYYY-MM-DDT00:00`) answers keyless with one ECMWF IFS run by its initialisation time. Open-Meteo says a
  00 UTC run is published about 04-06 UTC.
- **Live costs:** 600 books of open temperature markets on 11-21. Median spread: 4¢ at 15-70¢ midpoints, 3¢ at
  5-15¢, 0.7¢ below 5¢. Ask depth within 1¢ of the best ask: median $16 at 15-40¢, $49 at 40-70¢, $5 at 5-15¢.
  One-sided books are almost all deep tails (asks of 0.1-0.4¢). Taker fee: 0.01 × p(1 − p) a share (`feeSchedule`).

## Design (fixed before scoring)
- **Universe:** closed `highest-temperature-in-<city>-on-<date>` events for the 48 cities with coordinates in
  `screens/2026-11-19-weather-probe/stations.json`.
  - Warm-up, calibration only: target dates 2026-09-06 .. 2026-10-05.
  - Replay, trades: target dates 2026-10-06 .. 2026-11-19 (45 days).
- **Decision time** for target local date D: T = D − 1 at 12:00 UTC.
- **Forecast** f: the maximum of the hourly 2 m temperature on local date D in the ECMWF IFS run initialised at
  D − 1 00:00 UTC (`models=ecmwf_ifs025`), at the station's coordinates, in the market's unit. At least 20 hourly values
  on D, or the event is skipped.
- **Calibration at T, per city** (only events whose `closedTime` is before T, target dates D − 31 .. D − 2):
  - observed value o of an event: the winning bucket's centre; "x or below" counts as x − (w − 1)/2 and
    "x or higher" as x + (w − 1)/2, where w is the bucket width (1 °C, 2 °F);
  - error e = o − f; bias b = Σe ÷ (n + 5);
  - spread s = √((Σ(e − b)² + 5·s_pool²) ÷ (n + 5)), where s_pool is the same-unit pooled RMS of e − b over all
    cities in the window; floor 0.8 °C or 1.4 °F;
  - the city trades only with n ≥ 10.
- **Model probability** of a bucket [lo, hi]: F(hi + 0.5) − F(lo − 0.5), with
  F(x) = 0.8 Φ((x − μ) ÷ 0.8s) + 0.2 Φ((x − μ) ÷ 1.6s) and μ = f + b (a fat-tailed mixture with variance ≈ s²).
  Open-ended buckets take the matching one-sided tail.
- **Market price:** each bucket's YES midpoint m, the last CLOB `/prices-history` point (fidelity 10) at or before T,
  at most 60 minutes old. A bucket without one cannot be traded.
- **Primary rule:**
  - tradable buckets have 0.03 ≤ m ≤ 0.97;
  - YES edge = q − (m + h); NO edge = (m − h) − q, i.e. (1 − q) − (1 − m + h), a share;
  - a side qualifies when its edge is at least θ = 0.08;
  - per event, take the qualifying sides with the largest edges, at most 3, $10 each; hold to resolution.
- **Costs:** primary h = 2¢ above the midpoint (the live median half-spread), fee rate max(own, 0.01).
  Stress h = 3¢, fee rate 0.05.
- **Units:** per-dollar net of each position, t clustered by event (city-day). Robustness: t clustered by target date.
- **Control:** cash (net 0). Placebo: for every event the rule trades, the same number of random tradable buckets and
  random sides (seeded by a hash of the event id), same costs.

## Deviation, logged 2026-11-21 before any outcome was scored
The Single Runs API answered too slowly for the screen: about 25-30 city-runs a minute, whether one city or 48 cities
per request, so the 3,600 city-runs would take over two hours. No outcome had been scored and no replay had been run.
**The forecast is now built from Open-Meteo's Previous Runs API** (`previous-runs-api.open-meteo.com`, one request per
city for the whole window, `models=ecmwf_ifs025`), which is the same ECMWF IFS model archived by lead day:
- `temperature_2m_previous_dayN` at valid hour H is the value predicted N × 24 h before H, from the latest run
  initialised at or before H − 24N h.
- For each hour H of local date D the screen takes the smallest N whose run is certainly initialised by
  D − 1 00:00 UTC: N = 1 if H < D 06:00 UTC, N = 2 if H < D + 1 06:00 UTC, else N = 3. A 00 UTC run is published by
  about 06 UTC, so every value was public before T = D − 1 12:00 UTC.
- f is the maximum over the local hours of D of these values. Everything else in the design is unchanged.
- This forecast is the same age as the D − 1 00 UTC run or older (by up to a day for hours with N = 2 or 3), so it is
  no better than what the design named. The forward experiment uses the same construction, so the screen tests what
  it would run.

## Gate (decided now)
Register a forward experiment only if the primary rule's mean net per dollar at primary costs is above 0 and above the
placebo's. The screen's t and effect then set p and the forward power plan. Failing that, the rule is dev-dead.

## Result of the forecast rule (2026-11-21 01:04 UTC, `results.json`): fails the gate, dev-dead
- Primary: 4,229 positions in 1,935 events, −15.9% a dollar (t −6.3 by event, −7.7 by day); stress −20.3%.
  The placebo lost less: −10.5%.
- The market's normalized midpoints beat the model on the winning bucket: log score −1.24 against −1.75 per event
  (paired t −27.5), Brier 0.638 against 0.786, over all 2,115 replayed events.
- Every cut is negative: θ 0.05/0.12, YES-only −33%, NO-only −6.1%, °F −12%, °C −17%, every price band, both
  halves, every region.

## Candidate 2, written 2026-11-21 about 01:06 UTC, before it was run: NO on long-shot buckets (family E)
**Idea:** temperature buckets priced as long shots win less often than their price (a favourite-longshot bias in a
retail market). No forecast is used.

**Disclosure:** the forecast rule's printout above was seen first. It showed that the YES positions the model chose at
fills below 15¢ won 5.6% at an average fill of 8.8%. Those were a model-selected subset of the buckets below.

**Rule, on the same cached data:** every replay event (target dates 2026-10-06..11-19) with a unique winner. At
T = D − 1 12:00 UTC, buckets with a fresh YES midpoint m (as above) in [0.03, 0.15]. Buy NO at (1 − m) + h, h = 2¢,
fee 0.01 × p(1 − p), $10 each, at most 3 per event, highest m first. Hold to resolution. Stress: h = 3¢, fee rate 0.05.

**Gate:** mean net per dollar at primary costs above 0 (beats cash), t clustered by event.

**Diagnostics:** m bands 3-6¢, 6-10¢, 10-15¢; °F/°C; halves; the market's calibration (win rate against mean midpoint)
in bands across all fresh buckets.

**Result (about 01:07 UTC, `results-longshot.json`): fails the gate, dev-dead.**
- 3,610 positions in 1,994 events: NO won 93.2% at a 92.4% midpoint, −1.33% a dollar after costs (t −3.1 by event,
  −3.4 by day); stress −2.5%. At the bare midpoint with no costs: +0.87% (t 1.97).
- Every band is negative after costs (3-6¢ −1.5%, 6-10¢ −0.6%, 10-15¢ −1.9%), as are °F, °C and both halves.
- The market is calibrated at midpoints in every band with 100+ buckets: 5-10¢ 7.1% priced, 6.2% won;
  10-15¢ 12.1%/11.7%; 30-35¢ 32.4%/32.0%; 45-50¢ 47.1%/47.2%. Long shots are overpriced by about 1¢, less than the
  2¢ half-spread a taker pays.

## Integrity check after both verdicts (`check_alignment.py`)
The lead-day forecast (Deviation) against the exact D − 1 00 UTC single runs cached before the switch, on the same
city-days: °C (1,666 city-days, 36 cities) error sd 1.58 vs 1.57, the two forecasts differing by 0.66 °C RMS; °F
(519, 11 cities) 3.44 vs 3.39. No day shift, and a fresher run would not have changed the result.

## Files
- `probe.py` (data access, live books, rules), `books-probe.json`, `screen.py` (list, forecasts, midpoints, replay),
  `results.json`, `longshot.py`, `results-longshot.json`, `check_alignment.py`, `wait.py`.
- `e3/exp.py` and `e3/params.json`: a forward version of the forecast rule, drafted while the downloads ran and
  **never run or tested**. It was kept out of `experiments/` so a failed screen would leave no experiment folder.
  Its forecast is the D − 1 00 UTC single run, not the screen's lead-day construction. Reuse it only after a test.

## Diagnostics, never the gate
θ 0.05 and 0.12; YES-only and NO-only; °F vs °C; price bands; the two halves of the window; region; stress costs; net
without the best event; the model's and the market's log score and Brier on the winning bucket; the bank arithmetic
(positions a day, open dollars, monthly return on a $1,000 bank).
