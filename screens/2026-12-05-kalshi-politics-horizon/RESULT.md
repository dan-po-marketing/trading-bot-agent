# Screen 31 result: FAIL (dev-dead)

**Verdict** (`VERDICT.json`, 2026-12-05 06:01 UTC): **FAIL: luck t 0.12 < 2.63; stress stress_pct_month -2.14 <= 0;
money pct_month 0.45 < 20; one_bet pct_month_without_best -0.32 < 10.** Failed gates: luck, stress, money, one_bet.
Not void: 253 units (≥ 100), missing_share 0.0.

- **Class:** `no_signal` (the director's rule 5: the stress gate failed too, the luck gate failed, and the primary result
  is above zero, so neither `no_answer`, `small` nor `costs` fits).
- **Frozen** 2026-12-05 04:45 UTC (`screen freeze: 2026-12-05-kalshi-politics-horizon 8eb64c94147e`), before any price,
  quote or result was read. S = 31, bar t 2.6207. No `--fix`. `screen.py data` ran 10 times (8-minute resumable runs,
  exit 3 until complete), then `screen.py sim` once.

## Data
- 5,397 Kalshi series in Politics or Elections; 45,671 settled markets listed on both routes; 7,859 kept by rules 1-2
  (26,249 with an expected expiration outside 2025-01-01..2026-11-30, 11,563 with no decision hour).
- 1,950 events with a decision hour, 7,212 candidate markets (6,181 on the historical route, 1,031 live). Candles for
  all of them; 0 refused by both routes.

## Numbers (from `results.json`)
- **Choices:** of 7,212 candidate markets, 854 had no quote in the 7 days before T, 3,834 had no two-sided quote 5¢
  wide or less (53%), and 1,941 had no side at 60-85¢. 343 events qualified; 29 lost the fill (ask more than 1¢
  worse an hour later); 314 filled; the $80 bank skipped 61 (peak at work $79.93); **253 positions** in 184 series
  and 69 settlement weeks. Payouts: 313 by result, 1 by settlement value, 0 refunds.
- **Primary:** the favourites won 77.0% at a 75.3¢ mean fill (**+1.6¢**, the protocol's "who pays" number; the money
  gate needed about +9¢). +$8.49 on $1,939 staked: **+0.44% a dollar**, t 0.12 (by event 0.13, by series 0.13, by
  settlement week 0.12). **+0.45% a month on the $80 bank, +$0.36 a month** over 23.43 months.
- **Stress** (fills 2¢ worse): −$40.17, −2.1% a dollar, **−2.14% a month (−$1.71 a month)**.
- **Without the best:** −0.32% a month (best settlement week 2026-W27 +$14.42; best series KXPANAMAWEEKLY +$13.25;
  best event KXSECSTATEIN-26 +$3.93).
- **Capacity:** not measured. Kalshi's hourly candles carry no sizes; each position was 10 contracts (a mean cost of
  $7.66). At the $80 bank the rule made +$0.36 a month.

## Information only (not gates)
- **Before costs** (the same positions at the fill hour's midpoint, no fee): +$74.35, +3.8% a dollar, t 1.06, +3.97%
  a month on $80 ($3.17 a month): favourites won about 2.9¢ more than the midpoint, not distinguishable from zero.
  The half-spread and the fee took 2.6¢ a contract (($74.35 − $8.49) ÷ 2,530 contracts), most of it.
- **Mirror placebo** (the long-shot side of the same market at its own ask): −$142.33, −19.6% a dollar (t −2.19).
- **All 314 fills without the bank:** −$33.55, −1.4% a dollar (t −0.46).
- **Splits** (exploratory, a dollar): NO side +3.3% (175), YES side −6.2% (78); Politics +5.8% (163), Elections −9.4%
  (90); fills 60-70¢ −10.9% (63), 70-80¢ +3.9% (90), 80-85¢ +3.3% (100); decisions in 2025 H1 −9.2% (31), 2025 H2
  +21.6% (46), 2026 H1 +0.5% (77), 2026 H2 −6.0% (97); December decisions +20.5% (9), the rest −0.3% (244).
- **Quotes:** the standing quote at T was a median 0 hours old (1.7% over a day): the books that qualified were
  active.
- **Supply:** filled events by decision month 2-35 (21-35 a month from 2026-05 to 2026-10, as Kalshi's politics
  listings grew).
- **Forward power:** the stress mean is below zero, so no number of units would reach the bar.

## What it means
Two weeks before the expected end, Kalshi's political favourites at 60-85¢ won about what their ask said. The
compression Le (2026) reported does not show here at an executable price, as check A (#14) did not find it on
Polymarket 1-7 days out. Most candidate books (53%) were wider than 5¢ or one-sided, so even a midpoint edge of a few
cents would be hard to collect. Family S closes (no signal).
