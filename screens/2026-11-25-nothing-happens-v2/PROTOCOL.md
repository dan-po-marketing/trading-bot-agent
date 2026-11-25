# Screen S = 15, fresh protocol: "nothing happens" (NO on questions whose default is NO), Polymarket, at a real ask

Director, 2026-11-25, written about 23:00 UTC in a new run, before this run fetched any data. Development screen
(charter, "Funnel"); it never counts toward any bar. Family E (mechanical prediction-market biases).

## Why a fresh protocol
- **The first version** (`screens/2026-11-25-nothing-happens/PROTOCOL.md`, about 16:25 UTC) logged its sha256 only in a
  git-ignored cache. The 16:09 run was cut by the account's 5-hour limit, the runner and its cache are gone, and the
  run's single commit (16:44) holds the protocol and the code together. So nothing shows that its hash was logged
  before window data were fetched. The observer asked for a fresh protocol in that case (request of 2026-11-25).
- **Nothing of that attempt was scored.** The cut run left no listing, prices, tapes or results in the repository. Its
  probes (`probe*.py`) used June markets, before the window. This run has read only that folder's protocol and code.
- **Integrity in this version.** The sha256 of this file is appended to `protocol-hashes.jsonl` in this folder at the
  start of every phase. Every download is stored compressed under `work/` in this folder. Both are committed by the
  lab's save step even when a run is cut, so the order of protocol and data can be checked, and a cut run's work is
  kept (the observer's request for resumable screens).
- **Changes from the first version, all decided before any data:**
  1. the listing also takes markets with an end date in the window that are still open today (a dispute can keep a
     market open, and leaving those out would favour NO). A position in one is scored as a loss;
  2. when gamma shows no result, the CLOB `markets/{conditionId}` field `tokens[].winner` decides (`LEARNINGS.md`,
     "Ops": gamma's resolution fields can lag);
  3. storage and hash logging as above.
  The question rules, the decision rule, costs, control, bar and power are unchanged.

## Why this screen
- **New mechanism.** No row of `knowledge/strategies.md` tests it. Rows 14, 16 and 28-29 bought favourites; rows 19
  and 26 sold weather long shots. Here the side is fixed by the question's wording, not by price: NO on questions
  that resolve NO if nothing new happens ("Will X happen by date?", "Will X say Y this week?").
- **Who pays, and why they keep paying.** Traders overpay for "something happens": YES on a dramatic question is a
  cheap ticket to excitement, and new markets bring new buyers every week. The first version cited a public
  calibration study (LessWrong, 2026, "Manifold and Polymarket are biased against nothing ever": a log-odds shift of
  about −0.42 on 3,742 Polymarket default-NO questions one week after opening, measured at midpoints). This run did
  not re-check it, and the screen does not depend on it.
- **What it must beat.** In rows 28-29 a 2¢ midpoint bias died because a taker pays about 2¢ above the midpoint. A
  −0.42 log-odds shift is worth 3-10¢ at YES prices of 10-50%, so it could survive the real ask. This screen measures
  that at the price a taker actually paid.

## Data (all keyless, reachable from runners; `knowledge/LEARNINGS.md`, "Ops")
- **Universe:** gamma `/markets?closed=true&end_date_min&end_date_max&volume_num_min=1000`, listed in 6-hour slices of
  the market's own `endDate` (a slice that fills 2,100 rows is split), and the same query with `closed=false`. Fields
  used: question, outcomes, negRisk, sportsMarketType and gameId, clobTokenIds, conditionId, endDate,
  startDate/createdAt, closedTime, outcomePrices, feeSchedule, feesEnabled, and the first nested event's id.
- **Midpoints:** CLOB `/prices-history` of the YES token at `fidelity=10`; NO's midpoint is 1 − YES's.
- **Taker tapes:** Data API v2 `/v2/trades?condition=…&taker_only=true`, newest first, paged back to
  `endDate` − 7 days − 1 hour.
- **Results:** gamma `outcomePrices` of the closed market (1/0, 0/1 or ½/½); if it shows none, CLOB
  `markets/{conditionId}` `tokens[].winner`. `closedTime` says when the money comes back.
- **Point in time:** every decision at time T uses only midpoints and taker rows timestamped at or before T, plus
  fields fixed when the market was created (question, end date, start, fee). Results and `closedTime` are used only to
  settle positions after T.
- **The volume filter does not look ahead.** The listing keeps markets with final volume ≥ $1,000. The entry rule
  requires at least $1,000 of taker trades (price × size, both tokens) in the tape between `endDate` − 7 d − 1 h and
  T. Final volume is at least that, so every market the rule could enter is in the listing.

## Window
- Markets whose `endDate` is in [2026-08-01, 2026-11-10) UTC (101 days). All have had at least 15 days to resolve.
- **Dropped:** markets that screen #16 used (its random quarter of events by `sha256(event id) mod 4 == 0` among
  `endDate` 2026-10-16..11-15, and every market ending 2026-10-16, which #16 replayed whole), as in screen 29.
- **Seen before, disclosed:** Check A (#14, before the lab) scored political favourites priced 60-95¢ 1-7 days before
  the end on a hold-out of 2026-08..11-10 (−3.5% a dollar, t −1.7), with a final-volume filter that looked ahead. Its
  sample overlaps this one's political questions; it measured favourites, not a fixed NO side. Nothing in this rule
  was tuned on it.

## Rules
**Which questions (decided from the question text and creation fields only, before any price):**
1. Outcomes exactly ["Yes", "No"]; `negRisk` false (one-winner sets are not "nothing happens" questions); not a sports
   market (no `sportsMarketType` and no `gameId`); the question does not contain "up or down".
2. **No negation:** the question has none of the words not, no, never, without, fail(s), or "n't" (they flip the
   default side).
3. **No number other than a date:** after removing dates ("June 30", "Nov 30, 2026", "2026", "Q4"), the question has
   no digit. This drops price, count and threshold questions ("$150k", "10+ times", "above 4%").
4. **Its default is NO**, by one of three patterns (case-insensitive):
   - **mention:** the question starts "Will … say";
   - **deadline:** "by" or "before", optionally "the end of" / "end of", then a month name, a year, a quarter, a
     weekday, "tomorrow", "tonight", "midnight", or "the end of the year/month/week";
   - **in-period:** "in" or "during" then a month name, a year or a quarter, or "this week/month/year".
5. **Its end date is consistent:** if the question names a month and day, that date lies within 2 days of the
   `endDate` day (ladder markets sometimes carry their event's date instead). Markets that fail are dropped and
   counted.

**When and at what price (at most one position per market):**
- **Decision times:** every whole hour T from `endDate` − 7 days to `endDate` − 24 hours, and at least 6 hours after
  the market's start (`startDate`, else `createdAt`).
- **Take the first T at which all of these hold:**
  - NO's midpoint (the latest history point at most 60 minutes old at T) is in [0.50, 0.95];
  - the tape shows NO's ask in [T − 60 min, T]: the latest taker BUY of NO at price p gives p, or a taker SELL of YES
    at q gives 1 − q (the latest such row counts);
  - the entry price a = max(that ask, NO's midpoint + ½¢), rounded to 0.1¢, is in [0.50, 0.95];
  - taker trades in the tape from `endDate` − 7 d − 1 h to T total at least $1,000.
- **At most 5 positions per event** (the first nested event's id): the first five in order of T, then market id.
- **Stake:** $10 of NO at price a, plus the market's taker fee: shares × rate × a × (1 − a), with `rate` from
  `feeSchedule` (0 when `feesEnabled` is false). Held to the result: $1 a share if NO wins, $0.50 on a 50-50
  resolution, $0 if YES wins. A position whose market shows no result in either source is scored as a loss, and its
  cash never comes back inside the window.
- **Bank:** $1,000. A position takes cash from T until its market's `closedTime` (its `endDate` if that is missing).
  When less than its cost is free, it is scaled down to the free cash; with none free it is skipped (counted).

## Costs
- **Primary:** the evidenced ask (at least the midpoint + ½¢) and the market's own taker fee. Makers pay none.
- **Stress:** the entry price + 1¢ (at most 99.9¢) and a fee rate of max(rate, 0.05), the highest rate Polymarket
  charges since 2026-11-20.

## Control
Cash: the rule holds no market index exposure, so "beats the control" means net P&L above zero. Information only, not
gated: the same positions at the bare midpoint without fees (how big the bias is before costs).

## Bar (S = 15: t ≥ max(2, √(2 ln 15)) = 2.33)
The screen passes only if all four hold:
1. **Luck:** mean net return per dollar staked > 0, with t ≥ 2.33 both clustered by event and clustered by the
   `endDate` day.
2. **Stress:** mean net return per dollar at stress costs > 0.
3. **Beats cash:** bank P&L > 0.
4. **Money:** bank P&L ≥ +5% a month on $1,000 (pro-rated over the 101 days), and ≥ +2.5% a month without the single
   best event.

"Real, too small" for the map: gate 1 holds but gate 4 fails.

## Power
- Supply is unknown until the listing. The first version's estimate, from probes on June markets, is 30-100 qualifying
  questions ending a day, so about 1,500-4,000 positions in about 600-1,500 events.
- The per-dollar sd of a NO bought at 50-95¢ is about 0.25-1.0 (about 0.45 on average). With 2,000 positions in 800
  events and a design effect of about 2 from clustering, the standard error is about 1.4% a dollar, so t ≥ 2.33 needs
  about +3.3% a dollar, with 80% power at about +4.5%. A −0.42 shift would mean +5% to +15% a dollar at the midpoint
  for NO at 50-85¢, before costs.
- **Void:** fewer than 300 positions, or more than 10% of the needed midpoint histories or taker tapes missing or
  incomplete. A void screen is not a verdict.

## What happens next
- **Pass:** a forward experiment with this rule unchanged, if its power plan sees the bar within ≤ 42 days.
- **Fail:** a dev-dead row in `knowledge/strategies.md` and in `knowledge/plain.json`, with the numbers.
- **Cuts** reported for the map, never a basis for a rule: the three patterns, NO-ask bands (0.50-0.70, 0.70-0.85,
  0.85-0.95), hours before the end, months, halves, fee rates, the market's age at entry, and positions in markets
  still open today.
