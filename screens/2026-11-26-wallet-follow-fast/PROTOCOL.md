# Screen 2026-11-26 (S = 18): follow the wallets whose buys a two-minute follower would have profited from (family L)

Written by the director on 2026-11-26 from about 15:30 to 15:55 UTC, before any data of the windows below. One probe
(`probe.py`) read field meanings only:
- Data API v2 `/v2/trades?user=…` honours `taker_only`, `side`, `start` and `end` (epoch seconds), 1,000 rows a page;
  `start_ts`/`end_ts` and `after`/`before` are ignored.
- The public tape was 4-14 seconds behind live (age of the newest global trade, three looks).
- CLOB `/prices-history` answers a 12-minute window at `fidelity=1` for an August market, with a point about every
  minute.
- Gamma `/markets` takes several `condition_ids` only as repeated parameters.
It compared no price with any outcome.

This is a development screen (charter, "Funnel"). It never counts toward any bar. It is screen S = 18, so it passes
only at t ≥ max(2, √(2 ln 18)) = 2.40.

The director role cannot run `git commit`. Every phase of `screen.py` first appends this file's sha256 and the time to
`protocol-hashes.jsonl` in this folder, which the workflow commits with the folder, so any later edit would show. The
selection file's sha256 is appended there too, before any request about the test window.

## Why this screen: #25's revive condition, met by design
- **Strategy #25** (dev-dead, 2026-11-23) copied the 50 Polymarket wallets with the most consistent own profit in
  Jul-Sep, one hour after each of their buys, at the taker's price: −14.5% a dollar (t −4.3) in October, worse than 50
  random wallets (−7.2%). Its selection favoured wallets whose profit lay in the price they got (near-certain outcomes
  bought at 99¢, fast or maker fills), which a late follower cannot share.
- **Its revive condition** (`knowledge/strategies.md` row 25; `plain.json` reason 25): "a selection that measures what a
  delayed follower can capture, or a follower fast enough (minutes) to share their price".
- **This screen does both:**
  - each wallet is scored on what a follower would have made buying the same outcome 2 minutes after its buy, at the
    then midpoint plus a half-spread and the taker fee, held to the result;
  - the follower acts 2 minutes after the wallet (5 at stress), not an hour.
- **Why 2 minutes is honest:** the probe found the public tape 4-14 seconds behind live, so a bot polling it sees a fill
  within about a minute. A forward experiment can replay that bot after the fact from the time-stamped tape and the
  1-minute midpoint history (the catch-up design that screen 17 confirmed).
- **Family L** ("following skilled wallets"). **Venue:** Polymarket. **Not an excluded design:** the signal is another
  wallet's trade, not a price.

## Hypothesis
Some wallets buy on information the price has not yet absorbed: sharper models, faster news, or inside knowledge. If
the price kept moving their way for minutes to days after their past buys, it will after their next ones. A follower
who buys the same outcome 2 minutes later, and holds it to the result, keeps the part the market had not priced.
- **Who pays:** the other side of those trades, retail takers and makers who have not updated.
- **Why they keep paying:** the follower is small and does not compete for the wallet's own fills; a wallet on a public
  chain cannot hide its trades.
- **Against:** #25 lost money; liquid markets may absorb an informed trade within seconds; and selecting wallets on
  40 noisy bets each picks many lucky ones, so the test may regress to the average copy (about −5% a dollar in #25).

## Data (keyless GET, reachable from a US runner)
- **Gamma `/markets`** (`gamma-api.polymarket.com`, 4 requests a second, the lab's cap):
  - **pool listing:** `closed=true`, `end_date_min`/`end_date_max` one UTC day at a time from 2026-08-01 to 2026-09-30,
    `volume_num_min=20000`, 100 rows a page (a day that reaches 2,100 rows is split by `volume_num_max`);
  - **market facts by `condition_ids`** (100 a request, repeated parameter), once with `closed=true` and once without,
    for every condition a scored signal touches: `closedTime`, `closed`, `outcomePrices`, `clobTokenIds`, `feesEnabled`,
    `feeSchedule` (`rate`, `exponent`), the event slug, the market slug and question.
- **Data API v2 `/v2/trades`** (`data-api.polymarket.com`; 300 requests per 10 s published, the screen uses 18/s):
  - **pool tapes:** `condition=<id>&taker_only=true`, newest first, at most 5 pages of 1,000;
  - **wallet records:** `user=<wallet>&taker_only=true&side=BUY&start=<s>&end=<e>`, at most 10 pages. Rows whose
    `proxy_wallet` is not the wallet asked about are dropped.
- **CLOB `/prices-history`** (`clob.polymarket.com`; 1,000 requests per 10 s published, the screen uses 60/s):
  `market=<token>&startTs=t0−120&endTs=t0+660&fidelity=1`, one window per scored signal. This is the book midpoint,
  sampled about once a minute while a book exists. For marks: `startTs=cut−7200&endTs=cut&fidelity=1`.
- **Point in time.** Each decision uses the wallet's fill (public within seconds) and midpoints up to the decision
  time. Payouts are the markets' final `outcomePrices`, read only to score.

## Windows
- **Formation:** the wallets' buys from 2026-08-01 00:00:00 to 2026-09-24 23:59:59 UTC, scored only on markets closed
  with a final payout by 2026-09-30 23:59:59 UTC.
- **Test:** the selected wallets' buys from 2026-10-01 00:00:00 to 2026-11-15 23:59:59 UTC. A position whose market has
  no final payout by the cutoff, 2026-11-25 00:00:00 UTC, is marked there (below).

## Rules
**Excluded markets.** Crypto "Up or Down" series: slug containing `updown` or `up-or-down`, or a title or question
containing "up or down" (any case). A follower cannot trade 5- and 15-minute markets.

**Pool** (phase `pool`):
1. List the formation markets (above). Drop excluded ones.
2. Draw 1,500 with seed 20261126 (`random.Random(seed).sample` of the list sorted by condition id).
3. Read their taker tapes (above).
4. For each wallet, count the distinct sampled markets where it made a taker BUY inside the formation window.
5. The pool is every wallet with at least 3, capped at the 2,000 with the most (ties by address).

**Signals** (both windows), from a wallet's taker BUY rows inside the window:
- drop rows on excluded markets, and rows whose own price is below 0.03 or above 0.97;
- a signal is the wallet's first remaining buy (earliest `timestamp`) in each event (`event_slug`, or the market slug
  when it is empty): time t0, the token it bought, its condition, its event.

**Wallet records** (phase `records`): each pool wallet's formation rows. A wallet whose record fills all 10 pages
(10,000 or more taker buys in 55 days) is an automated trader and is dropped.

**The follower's trade on a signal**, at delay d and half-spread h:
- **Entry price p:** the last 1-minute midpoint of the token at or before t0 + d, no older than t0 + d − 180 s. With
  none, the signal has no price (counted).
- **Skipped:** p ≤ 0.02, p + h ≥ 0.99, or the market's `closedTime` before t0 + d.
- **Cost a share:** p + h + fee, with fee = rate × (p(1 − p))^exponent from the market's `feeSchedule` when
  `feesEnabled`, else 0. Makers' fees do not apply: the follower takes.
- **Exit:** held to the result. Payout per share from `outcomePrices` when the market is closed by the window's cutoff
  and every price is 0, 0.5 or 1. Otherwise (test only) the mark: the last midpoint in the 2 hours before the cutoff,
  minus h, at least 0; with no such midpoint, the signal has no price (counted).
- **Return per $1:** payout ÷ (p + h + fee) − 1.
- **Primary:** d = 120 s, h = 1¢. **Stress:** d = 300 s, h = 2¢.

**Selection** (phases `fmarkets`, `fprices`, `select`):
1. Per wallet, order its formation signals with seed 20261127 (shuffle of the list sorted by t0). Facts are read for
   the first 80; the scored signals are the first 40 of those whose market closed with a final payout by 09-30.
2. **Eligible:** at least 20 primary returns.
3. **Score:** the wallet's t of its primary returns (`common.mean_t`, each signal a different event).
4. **Followed:** the 50 eligible wallets with the highest score and a mean above 0.
5. **Control** (the unselected baseline): 50 wallets drawn with seed 20261128 from the eligible wallets ranked 101st
   or lower.
6. `selection.json` is written, and its sha256 logged, before any test-window request.

**Test** (phases `trecords`, `tmarkets`, `tprices`, `score`): every followed and control wallet's test-window signals,
traded as above, with no cap a wallet.

**Bank** (followed wallets only, primary): $1,000, $10 a signal in order of t0 + d. A signal is skipped when free cash
is under $10. Cash comes back at the market's `closedTime`, or at the cutoff for marked positions. Monthly return =
bank P&L ÷ $1,000 × 30 ÷ 55 (2026-10-01 to the cutoff).

## Statistics
- Mean return per $1 and its t clustered by event (`common.clustered_t`), for the followed and the control wallets.
- **Followed minus control:** Welch t on event-level means (each group's mean return in each event).
- **Without the best event:** the followed group's mean without the event with the largest summed return, and the
  bank rerun without it.
- Information only: delays 60 s and 600 s at h = 1¢; the followed group's own formation score; followed results by
  fee rate (≥ 0.03, mostly sports; below).

## Bar (fixed here)
**PASS-SCREEN** when all five hold on the test window:
1. **Luck:** the followed mean at primary is above 0 with clustered t ≥ 2.40.
2. **Stress:** the followed mean at stress is above 0.
3. **Control:** followed minus control at primary is above 0 with Welch t ≥ 1.0.
4. **Money:** the bank makes at least +5% a month at primary.
5. **Not one bet:** without the best event, the followed mean at primary stays above 0 and the bank makes at least
   +2.5% a month.

**FAIL** otherwise: a "dev-dead" row in `knowledge/strategies.md`.

**VOID** if fewer than 25 followed wallets have a scored test signal, or more than 30% of the followed test signals
have no price.

**After a PASS-SCREEN**, registration still needs the charter's power condition: with the test window's rate of
followed events, a 42-day stage must give at least 80% power for t ≥ 2.0 at the stress effect, that is
n ≥ (2.84 × sd ÷ effect)², sd being the standard deviation of event-level returns.

## Power (before data)
- A $1 bet held to the result at price q has a standard deviation of √((1 − q) ÷ q): 1.0 at 50¢, 0.65 at 70¢.
  Take about 1.
- #25's 25 active followed wallets gave 778 events in 38 days. With 50 wallets and one signal a wallet-event, expect
  600-2,000 followed signals in the 46-day test window.
- **This screen** reaches t ≥ 2.40 at 80% power only for an edge of (2.40 + 0.84) ÷ √n: about 13% a dollar at
  n = 600, 9.4% at 1,200 and 7.2% at 2,000.
- **A 42-day forward stage** (t ≥ 2.0) sees 2.84 ÷ √n: about 11.6% at 600 and 8.2% at 1,200.
- So both see only a large edge, of the size informed trading could give. A sharp bettor's few cents would pass
  neither, and the report will say so.
- **Money is not the binding gate:** at $10 a signal and about 25 signals a day, the bank turns over several times a
  month, so +5% a month needs only about 1-2% a dollar.

## Cost
Zero LLM tokens. About 60 gamma listing requests, at most 7,500 pool tape pages, about 4,000 record pages, about 2,000
gamma fact requests, at most 80,000 formation windows and about 10,000 test windows: roughly 1-1.5 hours in phases of
at most 17 minutes, each resumable from compressed batch files.
- The downloads are tens of MB of high-entropy ids, so they go to the git-ignored `logs/` folder and die with the
  runner. If the run is cut, the next run downloads them again.
- The screen folder keeps what proves the order and the result: `sample.json`, `pool.json`, `selection.json` (hash
  logged before any test-window request), `results.json` and `units.jsonl` (one row per scored test signal).
