# Capital at work for strategies 27, 33, 41 and 43

Computed by `analyze.py` in this folder on 2026-12-03 23:28 UTC from the lab repo at commit `036d6d4` (read-only). Stdlib Python, run with the lab's venv and `-I`.

**Population used for capital (items 2-3).** 27: the 106 raw primary fills before the $1,000 bank cut them (rebuilt, see item 1; the screen's banked file has 104 because the bank skipped 2 fills and cut 1). 33: the 159 primary fills (the bank never bound, so raw = banked). 41: the 186 positions of `units.json.gz` (17 × $25 open at most, so the bank never bound). 43: the 505 fills of `units.json.gz` (`cut_by_bank` 0; see item 2 for why no fill was skipped either).

**Conventions.**
- Dollars locked by a position = its cost at entry: 27 and 33 shares × price + fee (27's primary fee is 0); 41 the $25 stake + the taker fee 0.05 × p(1 − p) a share, i.e. $25 + $1.25 × (1 − ask); 43 shares × bid (no fee).
- Entry time: 27 and 33 the fill's tape time (`t`); 41 the decision time `ts` (the evidenced taker buy is up to 1 h earlier, the entry is at `ts`); 43 the decision time `ts` of the hourly bid whose fill it is. 43's units do not store the fill's own time, which lies in (`ts`, `ts` + 1 h]; using `ts` locks the money up to 1 h early (conservative), as the screen's own bank did.
- Resolution time (money free again): 27 and 33 the event's `closedTime` (`closed` in the position rows), as the protocols define it. 41 and 43: the market's `closed` time in `screens/2026-11-28-stock-binaries/work/list-probe2.json.gz` (gamma's close time). The protocols and 43's bank used `endDate` (16:00 ET on D) instead; `closed` is later than `end` by a median of 0.46 h (41's markets) and 0.66 h (43's), at most 90.3 h (41) and 133.7 h (43), and earlier by at most 2.7 h. Item 2 shows both.
- Concurrent capital is sampled once per position at its entry time and includes every position entered at or before that second and not yet resolved (the entering one included). Percentiles interpolate linearly between order statistics.
- A month is the protocol's: 27 and 33 use P&L ÷ days × 30 (21 and 27 days); 41 and 43 use 30.44-day months over 241 days (04-01..11-27), 7.9172 months.

## 1. Reconciliation (`analyze.py: main`, item 1)

### 27: the per-position file is not on disk; rebuilt
The screen wrote its positions to `experiments/_screens/cache/2026-11-24-dead-buckets/positions-primary.json`, a gitignored cache that does not exist on this Mac. `rebuild27.py` re-ran the screen's own `list`, `metar`, `tapes` and `sim` phases (imported unmodified from the lab repo; only the cache path, the request rate (≤ 5/s together on Polymarket hosts) and the thread count changed). `hist` fetched midpoints only for ruled-out buckets with at least one maker row the rule could ever count (a bucket without one cannot fill at any ask ≥ 0.001). Downloads ran 2026-12-03 22:35 UTC onward, nine days after the screen's.

| Quantity | RESULT.md | lab results.json | rebuilt results.json | recomputed from rebuilt positions |
|---|---|---|---|---|
| Positions (banked) | 104 | 104 | 104 | 104 |
| Raw fills before the bank | 106 (results.json only) | 106 | 106 | 106 |
| Events / dates | 73 / 18 | 73 / 18 | 73 / 18 | 73 / 18 |
| P&L $ | 10.48 | 10.475 | 10.475 | 10.475386 |
| Net per dollar (mean of fills) | +0.124% | 0.001243 | 0.001243 | 0.001243 |
| t by event / by date | 12.48 / 13.03 | 12.48 / 13.03 | 12.48 / 13.03 | 12.4822 / 13.0308 |
| % a month on $1,000 | +1.50% | 1.496 | 1.496 | 1.496484 |
| % a month w/o best event | +1.35% | 1.354 | 1.354 | 1.353627 |
| Shares | 8,160 | 8160.1 | 8160.1 | 8,160.145531 |
| Fills cut or skipped by the bank | 3 | 3 | 3 | 3 |
| Ruled-out buckets / events | 5,746 / 1,008 | 5746 / 1008 | 5746 / 1008 | 5746 / 1008 |
| Stress fills / P&L $ | 30 / 3.11 | 30 / 3.106 | 30 / 3.106 | (not recomputed) |

### 33: from `work/positions-primary.json.gz` (on disk)
`extract33.py` also re-ran the screen's own replay on its committed `work/` downloads: 159 positions, identical to the file (`replay_equals_disk_positions` = True).

| Quantity | RESULT.md | results.json | recomputed |
|---|---|---|---|
| Positions | 159 | 159 | 159 |
| P&L $ | +6.55 | 6.546 | 6.546423 |
| Dollars filled | 2,197.60 | 2197.6 | 2,197.569455 |
| Net per dollar | +0.298% | 0.002979 | 0.002979 |
| t by event / by date | ∞ / ∞ | inf / inf | inf / inf |
| t of daily bank P&L | 5.02 | 5.02 | 5.015550 |
| % a month on $1,000 | +0.73% | 0.727 | 0.727380 |
| % a month w/o best event / city | +0.65% / +0.65% | 0.645 / 0.645 | 0.644632 / 0.644632 |

### 41: from `units.json.gz` (on disk; P&L per row is rounded to 0.001 there)
| Quantity | RESULT.md | results.json | recomputed |
|---|---|---|---|
| Positions / dates / wins | 186 / 100 / 108 | 186 / 100 / 108 | 186 / 100 / 108 |
| Mean entry | 48.1¢ | 0.4811987636204301 | 0.481199 |
| P&L $ (sum of rounded rows) | +1,169.91 | 1169.9095771772918 | 1,169.902000 |
| P&L $ recomputed from ask and win |  |  | 1,169.907638 |
| Stress P&L $ |  | 1013.4406020067689 | 1,013.437000 |
| Net per dollar (P&L ÷ $25 × n) | +25.2% | 0.25159345745748213 | 0.251592 |
| t by date / by position | 2.38 / 2.49 | 2.37573400804823 / 2.485862720499279 | 2.375722 / 2.485848 |
| % a month on $1,000 | +14.8% | 14.776783207168782 | 14.776688 |
| % a month w/o best date / ticker | +12.2% / +11.8% | 12.158952496135147 / 11.775853291064564 | 12.158860 / 11.775796 |
| Median taker-buy $ that set the ask | $6.68 | 6.675000000000001 | 6.675000 |
| Asks reproduced from the re-fetched tape and midpoints |  |  | 186 of 186 |

### 43: from `units.json.gz` (on disk; shares and P&L per row rounded to 0.001 there)
| Quantity | RESULT.md | results.json | recomputed |
|---|---|---|---|
| Fills / filled markets / dates | 505 / 331 / 129 | 505 / 331 / 129 | 505 / 331 / 129 |
| Cost $ | 8,389 | 8389.002256950002 | 8,389.003000 |
| P&L $ (sum of rounded rows) | +899.57 | 899.5689274361324 | 899.571000 |
| P&L $ recomputed from shares, bid, win |  |  | 899.570000 |
| Net per dollar | +10.7% | 0.107231932938255 | 0.107232 |
| t by date / by market | 0.84 / 1.20 | 0.8383854606443577 / 1.2023237224945937 | 0.838388 / 1.202327 |
| % a month on $1,000 | +11.4% | 11.362190104214054 | 11.362216 |
| % a month w/o best date / ticker | +3.9% / +7.2% | 3.87477809200324 / 7.248801431012142 | 3.874810 / 7.248812 |
| Median fill $ | $7.80 | 7.8000001800000005 | 7.799940 |
| Per-date Sharpe | 0.074 | 0.07381572386745504 | 0.073816 |

## 2. Capital at work (`analyze.py: capital_table`, `concurrency`)

| Strategy | Positions | Resolution | Max $ | P99 $ | P95 $ | P90 $ | Median $ | Time-weighted mean $ | Mean $ newly deployed a calendar day | … a day with entries (days) | Median / max hold, h |
|---|---|---|---|---|---|---|---|---|---|---|---|
| 27 | 106 | closed | 1,202.99 | 1,103.09 | 800.63 | 725.54 | 391.91 | 245.67 | 397.75 | 491.33 (17) | 16.1 / 24.1 |
| 33 | 159 | closed | 384.27 | 369.40 | 336.09 | 267.17 | 95.77 | 51.36 | 81.39 | 99.89 (22) | 16.1 / 25.2 |
| 41 | 186 | closed | 128.93 | 128.09 | 103.82 | 101.87 | 50.78 | 15.77 | 19.80 | 41.13 (116) | 15.4 / 101.3 |
| 41 | 186 | endDate | 128.93 | 127.93 | 102.25 | 89.79 | 50.56 | 14.22 | 19.80 | 41.13 (116) | 15.0 / 87.0 |
| 43 | 505 | closed | 305.29 | 258.01 | 175.60 | 156.00 | 52.80 | 31.15 | 34.81 | 49.35 (170) | 17.0 / 151.7 |
| 43 | 505 | endDate | 248.52 | 218.21 | 172.16 | 150.36 | 50.83 | 27.35 | 34.81 | 49.35 (170) | 15.0 / 88.0 |
| 27 (banked file) | 104 | closed | 1,000.00 | 903.29 | 789.45 | 683.19 | 383.04 | 239.10 | 388.08 | 479.39 (17) | 16.1 / 24.1 |

Calendar days: 27 21 (D 11-01..11-21), 33 27 (10-29..11-24), 41 and 43 241 (04-01..11-27). Time-weighted mean = Σ cost × hold ÷ window length. 43's screen ran its $1,000 bank with `endDate` as the release time; the maximum under that convention is $248.52 < $1,000, so its bank skipped no fill (its `bank` skips only when nothing is free).

## 3. Return on a right-sized bank (`analyze.py: replay`, `metrics`)

Positions replayed in entry-time order (ties by id); a position whose cost does not fit in B minus the money open at its entry is skipped whole; money returns at `closed`. Protocol units: 27 a fill's net per dollar, t = min(t clustered by event, by date); 33 the same unit (every fill has the same return, so t is infinite; the protocol's third t, of daily bank P&L over all 27 dates, is shown); 41 and 43 the target date's P&L, t = mean ÷ sd × √n over dates with positions.

**27**

| Bank | B $ | Kept | Skipped | P&L $ | P&L $ a month | % a month on B | t (protocol) | t of daily bank P&L | % a month w/o best fill | % a month w/o best event (protocol gate) |
|---|---|---|---|---|---|---|---|---|---|---|
| max | 1,202.99 | 106 | 0 | 10.779 | 15.40 | 1.280 | 12.76 | 4.55 | 1.209 | 1.161 |
| P99 | 1,103.09 | 105 | 1 | 10.679 | 15.26 | 1.383 | 12.65 | 4.61 | 1.305 | 1.253 |
| P95 | 800.63 | 101 | 5 | 9.579 | 13.68 | 1.709 | 13.60 | 4.90 | 1.620 | 1.531 |
| P90 | 725.54 | 99 | 7 | 9.404 | 13.43 | 1.852 | 13.39 | 5.03 | 1.753 | 1.655 |
| $1,000 | 1,000.00 | 103 | 3 | 10.379 | 14.83 | 1.483 | 12.39 | 4.79 | 1.397 | 1.340 |

**33**

| Bank | B $ | Kept | Skipped | P&L $ | P&L $ a month | % a month on B | t (protocol) | t of daily bank P&L | % a month w/o best fill | % a month w/o best event (protocol gate) |
|---|---|---|---|---|---|---|---|---|---|---|
| max | 384.27 | 159 | 0 | 6.546 | 7.27 | 1.893 | inf | 5.02 | 1.850 | 1.678 |
| P99 | 369.40 | 158 | 1 | 6.397 | 7.11 | 1.924 | inf | 5.21 | 1.879 | 1.700 |
| P95 | 336.09 | 158 | 1 | 6.397 | 7.11 | 2.115 | inf | 5.21 | 2.066 | 1.869 |
| P90 | 267.17 | 151 | 8 | 6.198 | 6.89 | 2.577 | inf | 5.41 | 2.516 | 2.351 |
| $1,000 | 1,000.00 | 159 | 0 | 6.546 | 7.27 | 0.727 | inf | 5.02 | 0.711 | 0.645 |

**41**

| Bank | B $ | Kept | Skipped | P&L $ | P&L $ a month | % a month on B | t by date | Dates | % a month w/o best date | % a month w/o best ticker (protocol gate) |
|---|---|---|---|---|---|---|---|---|---|---|
| max | 128.93 | 186 | 0 | 1,169.90 | 147.77 | 114.61 | 2.376 | 100 | 94.31 | 91.34 |
| P99 | 128.09 | 185 | 1 | 1,057.04 | 133.51 | 104.24 | 2.209 | 100 | 83.80 | 80.81 |
| P95 | 103.82 | 180 | 6 | 1,120.33 | 141.51 | 136.29 | 2.347 | 100 | 111.08 | 104.26 |
| P90 | 101.87 | 175 | 11 | 1,151.76 | 145.47 | 142.81 | 2.536 | 100 | 120.05 | 106.92 |
| $1,000 | 1,000.00 | 186 | 0 | 1,169.90 | 147.77 | 14.78 | 2.376 | 100 | 12.16 | 11.78 |
| P95, endDate convention | 102.25 | 180 | 6 | 1,036.88 | 130.97 | 128.08 | 2.306 | 100 | 105.41 | 95.50 |

**43**

| Bank | B $ | Kept | Skipped | P&L $ | P&L $ a month | % a month on B | t by date | Dates | % a month w/o best date | % a month w/o best ticker (protocol gate) |
|---|---|---|---|---|---|---|---|---|---|---|
| max | 305.29 | 505 | 0 | 899.57 | 113.62 | 37.22 | 0.838 | 129 | 12.69 | 23.74 |
| P99 | 258.01 | 500 | 5 | 705.13 | 89.06 | 34.52 | 0.720 | 129 | 15.02 | 18.58 |
| P95 | 175.60 | 489 | 16 | 600.86 | 75.89 | 43.22 | 0.658 | 129 | 17.91 | 23.58 |
| P90 | 156.00 | 476 | 29 | 539.29 | 68.12 | 43.66 | 0.610 | 129 | 15.18 | 17.13 |
| $1,000 | 1,000.00 | 505 | 0 | 899.57 | 113.62 | 11.36 | 0.838 | 129 | 3.87 | 7.25 |
| P95, endDate convention | 172.16 | 491 | 14 | 658.02 | 83.11 | 48.28 | 0.701 | 129 | 22.47 | 28.24 |

- The $1,000 row for 27 differs from the screen's own bank, which cut the fill that did not fit to the money left instead of skipping it, and skipped only when under $0.01 was free.
- Skipping is path-dependent and which positions fall out decides the P&L: 41's P99 replay skips one position, a +$112.86 GOOGL winner (D 08-04); its P95 replay skips that one plus three −$25 losers and two small winners, so it earns more than the P99 bank. Each row is one greedy replay in time order, not an optimum.
- On a bank sized to the history's own peak, the % a month uses capital the strategy needed only at its busiest moment of this sample; a forward period with more simultaneous signals would skip positions or need more.

## 4. Dollars and size evidence (`analyze.py: main`, item 4)

| Strategy | P&L $ a month at the protocol's stake ($1,000 bank, screen's positions) | Size evidence | P&L $ a month with each stake capped at its evidence |
|---|---|---|---|
| 27 | 14.965 | Each fill is min(shares left of the 100-share cap, the trade-through shares q in its 6-h window). Fill $: median 99.90, quartiles 67.67-99.90, max 99.90; fills where the cap (not q) bound: 77 of 106; q: median 304.4 shares | Same as the protocol: every fill is already capped at its evidence |
| 33 | 7.274 | Each fill is half (φ = 0.5) of one taker NO buy at ≤ 99.7¢, up to $50 a bucket. Fill $: median 5.08, quartiles 2.51-22.25, max 50.00; the evidencing taker buy (where φ × size set the fill, 127 fills): median $9.99, quartiles $5.00-$19.94; fills where the $50 cap bound: 32 of 159 | Same as the protocol: every fill is already ≤ half its evidence |
| 41 | 147.77 | The latest taker buy of the side in the hour before `ts` (price × size, the screen's `ev_usd`), re-fetched for 186 of 186 entries: median $6.68, quartiles $3.00-$20.00, mean $21.43, max $238.50; at least $25 in 40 of 186 (21.5%). All taker buys of that side in the hour: median $20.08, ≥ $25 in 89 | 55.52 (stake min($25, that buy); 186 entries; total stake $1,992.80 against $4,650); 98.55 if capped at the hour's taker buys |
| 43 | 113.62 | Each fill is min($50 left in the market ÷ bid, the trade-through shares in its hour). Fill $: median 7.80, quartiles 2.16-29.14, max 50.00; fills after which the market's $50 cap was used (within 1¢): 122 of 505; $ filled a market: median 18.20, markets reaching the cap 122 of 331 | Same as the protocol: every fill is already capped at its evidence |

- 41, how each ask was set (recomputed exactly as `build` does from the re-fetched tape and midpoints): mid_floor: 92 entries, +36.2% a dollar; trade: 94 entries, +14.4% a dollar. Where the midpoint floor set the ask, the evidencing taker buy was at a lower price than the ask paid, so no trade at the ask itself is evidenced.
- 41 with each stake capped at min($25, the evidencing buy): concurrent capital max $89.82, P95 $54.40, median $19.53; replayed on a P95 bank: 8 skipped, $61.04 a month, 112.19% a month on $54.40, t by date 2.239.
- 27 and 43 fills that used up their cap are those where more size traded through than the cap allowed; the data do not say how much of that extra size a larger order would have taken.

## 5. Stability (`analyze.py: stability`; positions of the screens' own $1,000 runs)

**27** (by month of the target date D)

| Month | Positions | Cost $ | P&L $ |
|---|---|---|---|
| 2026-11 | 104 | 8,149.67 | 10.475 |

Worst month 2026-11 (P&L +10.475 $); longest run of losing units (fills, in time order): 0 (losing units 0 of 104); losing positions 0 of 104; no loss (smallest P&L +$0.00122); longest run of losing positions in entry order 0; by ISO week of D: 2026-W44 7 / $0.444, 2026-W45 63 / $5.793, 2026-W46 18 / $2.414, 2026-W47 16 / $1.824.

**33** (by month of the target date D)

| Month | Positions | Cost $ | P&L $ |
|---|---|---|---|
| 2026-10 | 44 | 439.95 | 1.311 |
| 2026-11 | 115 | 1,757.62 | 5.236 |

Worst month 2026-10 (P&L +1.311 $); longest run of losing units (fills, in time order): 0 (losing units 0 of 159); losing positions 0 of 159; no loss (smallest P&L +$0.00028); longest run of losing positions in entry order 0; by ISO week of D: 2026-W44 48 / $1.795, 2026-W45 50 / $2.221, 2026-W46 50 / $2.036, 2026-W47 9 / $0.423, 2026-W48 2 / $0.071.

**41** (by month of the target date D)

| Month | Positions | Cost $ | P&L $ |
|---|---|---|---|
| 2026-04 | 25 | 639.30 | 270.824 |
| 2026-05 | 24 | 615.04 | 13.574 |
| 2026-06 | 32 | 817.88 | 327.893 |
| 2026-07 | 16 | 410.26 | 139.252 |
| 2026-08 | 39 | 1,007.93 | 489.766 |
| 2026-09 | 19 | 488.06 | -37.649 |
| 2026-10 | 16 | 407.08 | -69.301 |
| 2026-11 | 15 | 385.06 | 35.543 |

Worst month 2026-10 (P&L -69.301 $); longest run of losing units (dates with positions, in date order): 4 (losing units 44 of 100); losing positions 78 of 186; largest single loss −$26.175; longest run of losing positions in entry order 5.

**43** (by month of the target date D)

| Month | Positions | Cost $ | P&L $ |
|---|---|---|---|
| 2026-04 | 48 | 811.02 | 899.581 |
| 2026-05 | 47 | 1,140.64 | -313.716 |
| 2026-06 | 82 | 1,007.04 | 431.604 |
| 2026-07 | 63 | 1,304.27 | -428.208 |
| 2026-08 | 123 | 1,879.47 | 545.030 |
| 2026-09 | 44 | 703.70 | -154.548 |
| 2026-10 | 38 | 551.50 | -90.210 |
| 2026-11 | 60 | 991.36 | 10.038 |

Worst month 2026-07 (P&L -428.208 $); longest run of losing units (dates with positions, in date order): 9 (losing units 71 of 129); losing positions 268 of 505; largest single loss −$50.000; longest run of losing positions in entry order 21.

## 6. Forward power (`analyze.py: power`; units = (2.84 × sd ÷ mean)², sd with n − 1)

| Strategy | Case | Unit | Units in history | Mean | sd | Units needed | Units a calendar day | Calendar days needed | Information: daily bank P&L over all window days, days needed |
|---|---|---|---|---|---|---|---|---|---|
| 27 | (a) protocol stake, $1,000 | fill's net per dollar | 104 | 0.001243 | 0.000835 | 3.6 | 4.9524 | 0.7 | 7.5 |
| 27 | (b) P95 bank $800.63 | fill's net per dollar | 101 | 0.001190 | 0.000692 | 2.7 | 4.8095 | 0.6 | 7.0 |
| 33 | (a) protocol stake, $1,000 | fill's net per dollar | 159 | 0.002979 | 0.000000 | 0.0 | 5.8889 | 0.0 | 8.7 |
| 33 | (b) P95 bank $336.09 | fill's net per dollar | 158 | 0.002979 | 0.000000 | 0.0 | 5.8519 | 0.0 | 8.0 |
| 41 | (a) protocol stake, $1,000 | date P&L ($), dates with positions | 100 | 11.699020 | 49.244066 | 142.9 | 0.4149 | 344.4 | 353.8 |
| 41 | (b) P95 bank $103.82 | date P&L ($), dates with positions | 100 | 11.203280 | 47.732751 | 146.4 | 0.4149 | 352.9 | 362.2 |
| 43 | (a) protocol stake, $1,000 | date P&L ($), dates with positions | 129 | 6.973419 | 94.470394 | 1,480.3 | 0.5353 | 2,765.4 | 2,762.5 |
| 43 | (b) P95 bank $175.60 | date P&L ($), dates with positions | 129 | 4.657806 | 80.411671 | 2,403.9 | 0.5353 | 4,491.0 | 4,481.7 |

For 33 every fill returned exactly the same net per dollar, so sd = 0 and the protocol's unit needs 0 units (any one fill 'confirms' it); the daily bank P&L column is the only finite power figure for it.

## Supplementary: money held by resting orders (not asked; affects the bank a maker rule needs)

Items 2-3 count only filled positions. 27, 33 and 43 are maker rules: their orders rest before they fill. Assumption, unverified in this run (docs.polymarket.com could not be fetched): Polymarket's CLOB sizes a new order against the balance minus the unfilled part of open orders, so a live bot would need this money too.

| Strategy | Orders | Concurrent $ at order start: max | P95 | Median | Protocol P&L $ a month ÷ max, % | How computed |
|---|---|---|---|---|---|---|
| 27 | 5732 | 20,779.20 | 20,379.60 | 18,081.90 | 0.072 (on an upper bound of the need) | Upper bound: a NO bid of 100 × (1 − 0.001) = $99.90 from the first 6-hour decision time after each ruling-out to the close, for every ruled-out bucket (an order needs a midpoint ≤ 60 min old, which was not checked for all buckets) |
| 33 | 7405 | 12,850.00 | 11,300.00 | 9,450.00 | 0.057 | Exact under the protocol: a $50 NO bid at 99.7¢ from T0 = receipt + 60 s to the close, on each of the 7405 ruled-out buckets (filled or not, the $50 stays committed to the close) |
| 43 | 12292 hourly bids | not on disk | | | | Each bid rests ≤ 1 h for ≤ $50; the bid-level records (midpoints, tapes, perps under `logs/`) are not on this Mac. Bound from results.json: 12292 bids × ≤ $50 × ≤ 1 h over the window |

## Files (this folder)
- `rebuild27.py` → `rebuild27/` (27's downloads and its own `sim` output, `rebuild27/results.json`, identical to the lab's results.json in every field except the protocol-hash log); `extract27.py` → `out27.json`.
- `extract33.py` → `out33.json` (33's replay from its committed `work/`, evidence rows, ruled-out bucket windows).
- `fetch41.py` → `rebuild41/poly/` (41's tapes and midpoints for the 186 position markets) and `out41.json`.
- `analyze.py` → `capital.md`, `capital.json` (every number above, unrounded).

