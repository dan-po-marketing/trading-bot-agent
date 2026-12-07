# Screen 37 (2026-12-07): locked pairs across Polymarket and Kalshi during US games

S = 37, screen bar t ≥ 2.69 (√(2 ln 37) = 2.687, rounded up). Family G, cross-venue prediction markets (map; closed on costs since 11-27): this is the first test of the family's locked pair itself. One idea, one rule; any variant is a new screen in a new folder. Numbers: `params.json`. Gates: `gates.json`. Run, in order: `screen.py list`, `screen.py candles`, `screen.py results`, `screen.py sim` (the lines in `runs`). The download phases print "complete" or "incomplete" and are rerun until "complete".

## Mechanism
- **Claim.** During US games, Polymarket's book and Kalshi's quotes for the same game sometimes cross by more than both taker fees, and stay crossed from one recorded minute to the next. Buying a team at Polymarket's ask and "that team does not win" at Kalshi's price then locks the difference, whatever the score.
- **Why it could exist.** In-game prices jump on every score. The two venues have different traders and different market makers, and the slower venue's resting quotes can lag the other for a while. Polymarket's college books are thin, and Kalshi's are quoted by professional market makers, so the venue that lags may differ by league.
- **Not yet tested.**
  - #38 (G) placed one Polymarket bid set by Kalshi's bid before the game.
  - #15 tested baskets inside Polymarket, and #45 ladders inside Kalshi.
  - No strategy row has bought both legs across two venues, or anything across venues during a game.
  - The map's G line ("needs a gap of about 3¢ after both fees") was never measured on executable quotes in-game.
- **Who pays.** The resting quotes of whichever venue lags: a maker whose price is a minute behind the other venue's.
- **The number that shows whether they pay.**
  - The share of signals (a fee-inclusive cross at a recorded minute) still crossed at the next minute (`still_crossed_at_next_minute_share`).
  - The locked gain a pair at the fill (positions in `results.json`).
- **Against.**
  - On 11-27 (map, G), Polymarket's best ask sat above Kalshi's bid on 52 of 54 heavy favourites (median +3¢), never 1¢ below.
  - #38 found 2¢ gaps only in college games whose Polymarket books nobody traded.
  - Bots that trade between the two venues are public knowledge.
  - The two fees together are about 3¢ a pair at 50¢ and about 1.1¢ at 90¢/10¢.
  - Kalshi's depth at its best quote is not recorded, so the fill assumes it holds N contracts; the tape is reported (Control).
  - Prior: about 70% void (too few games with a fill), about 4% pass.

## Data
All are keyless and public; a decision uses only what was recorded or published before it.
- **The game record** `lab/gamedata/` (format in E7's protocol, Data):
  - one snapshot a minute;
  - `ts` is when the CLOB's book answer arrived;
  - each row is `[game_id, score, period, elapsed, live, ended, book_ts_ms, bids, asks, last_trade_price, state_upd]`, with the best 10 levels of the first outcome's token;
  - the second outcome's asks are 1 − the first's bids, with the same sizes.
  - **Window:** snapshots with 2026-12-04 21:00:00 UTC ≤ ts ≤ 1796618048 (2026-12-07 04:34:08 UTC, `status.json` `last_ts` at this freeze; `window_start`, `window_end_ts`). A pull only appends snapshots with a later ts, so the window cannot change.
  - `list` and `sim` print the sha256 of the window's snapshot stream; `results.json` keeps it.
- **Kalshi** (`https://api.elections.kalshi.com/trade-api/v2`), the five game series `KXNBAGAME`, `KXNHLGAME`, `KXNFLGAME`, `KXNCAAFGAME`, `KXNCAAMBGAME` (`series`):
  - **Listing:** markets with close times from 2026-12-04 20:00 to 2026-12-07 12:00 UTC (`kalshi_close_from`, `kalshi_close_to`). It gives ticker, event, team label (`yes_sub_title`), close time, status, result and settlement value.
  - **Candles:** 1-minute candles of both markets of each matched event: the yes bid and yes ask closes, from the game's first live row − 600 s to the later of its last live row + 600 s and the close + 60 s (`candle_pad_s`).
  - **Tape** (information): trades within 60 s of each fill.
- **Polymarket results:** Gamma `/markets?slug=<game slug>&closed=true` for the condition id, then CLOB `/markets/<condition id>` for the tokens' winner flags.
- **What earlier rules read here (disclosure).**
  - E7 read this record's late-game leader asks (last 5:00, 95-98.5¢) from 12-05 23:32 UTC and filled at the next minute; no other rule has read the record.
  - Screen 32's Kalshi download covered markets closing 10-06..12-04.
  - No rule has compared the two venues in this window.
- **Before this freeze** nothing read a price, a size, a trade or a result for this rule:
  - `probe_match.py` read Kalshi's listing fields (tickers, labels, close times) and the record's ids, slugs, outcome names and live/ended flags;
  - `probe_order.py` ran rule 2 on that listing and checked its side assignment against the Kalshi labels and Polymarket's public team table (names and abbreviations);
  - `probe_selftest.py` checked the rule's functions on made-up numbers.
- **Coverage before the freeze** (`work/probe_match.json`, `work/probe_order.json`):
  - The record holds 243 games of the five leagues with a live row; rule 2 matched 211 of them: men's college basketball 151, college football 17, NBA 11, NFL 11, NHL 21.
  - By method: 56 on both codes, 60 on one code, 95 on names; 3 ambiguous, 29 unmatched.
  - Side check: the first slug code was the first outcome on 22 of 22 NBA and 42 of 42 NHL codes in Polymarket's team table, and every college side that a Kalshi label names agreed (135 code-matched sides, 0 disagreements). NFL codes were not in the team table under the outcome names; `winner_mismatch_share` (rule 13) checks every league.

## Rules
1. **Games.** A record game of the five leagues with at least one row live and not ended in the window (`live`, `ended` flags). A Kalshi event of the five series in the listing with exactly two markets; a market's code is its ticker's last part.
2. **Matching.** Same league, and the slug's date equals the event ticker's date. For each candidate event, tried in order:
   - (a) the slug's two team codes equal the event's two market codes;
   - (b) exactly one slug code is a market code, and that code belongs to no other event of the league and date;
   - (c) each market's team label names exactly one outcome, and the two labels name different outcomes. A label names an outcome when, both normalized (lower case, "&" to "and", punctuation to spaces, "st" and "saint" to "state"), the outcome equals the label or starts with it as whole words. Failing any such prefix, the outcome's first words (as many as the label has) must reach a difflib ratio ≥ 0.85 (`name_ratio_min`).

   A game is matched when exactly one event qualifies, and an event is used when exactly one game claims it. In (a) and (b) slug code i is outcome i; in (c) each label's outcome.
3. **Decision times.** Every window snapshot at T where a matched game's row is live, not ended, has a book (`book_ts_ms` not null), and both Kalshi markets have a quote at T (rule 4).
4. **Quotes.**
   - Polymarket: outcome 0's asks are the row's asks; outcome 1's asks are 1 − the row's bids, with the same sizes.
   - Kalshi: a market's (yes bid, yes ask) at T are the closes of its last 1-minute candle ending at or before T and after T − 120 s (`quote_max_age_s`).
   - A price is valid when it lies strictly between 0 and 1.
5. **Pairs.** For each outcome k (0, then 1):
   - a = outcome k's best Polymarket ask.
   - The Kalshi leg "outcome k does not win" at price q is the cheaper of NO on outcome k's market (1 − its yes bid) and YES on the other outcome's market (its yes ask); a tie takes NO.
   - edge = 1 − a − f(a) − q − 0.07·q·(1 − q), where f(p) = rate·(p·(1 − p))^exponent a share from the game's fee schedule (0.05 and 1 if absent).
6. **Signal.** edge ≥ 0.005 (`signal_edge_min`).
7. **Fill.** At the next snapshot T′, if T′ − T ≤ 120 s (`fill_max_lag_s`), and the game's row at T′ is live, not ended and has a book:
   - **Kalshi price.** q′ is the same instrument's price at the worse (higher) of two candle closes: the last ending in (T′ − 60 s, T′] (`fill_quote_max_age_s`) and the first ending in (T′, T′ + 60 s] (`kalshi_fill_next_s`). Both must exist.
   - **Walk.** Outcome k's Polymarket asks at T′ are walked cheapest first, taking each level while its own pair edge with q′ is ≥ 0.005 (`fill_edge_min`), within the stake counting both fees.
   - **Size.** N is the whole number of pairs taken, at least 5 (`min_pairs`). N is lowered until the order's total cost fits the stake, with Kalshi's fee rounded up to the cent on N contracts. The order's gain must be ≥ 0.005·N, and its cost ≥ $5 (`stake_min_usd`).
   - Otherwise there is no fill ("gone_at_fill"), and a later signal of the game may fill.
8. **One position a game.** A game's first fill is its position; later signals of the game do not fill. Snapshots are taken in time order, games within a snapshot by id, outcome 0 before 1.
9. **Cash.**
   - Bank $500 (`bank_usd`); stake = min($100 (`stake_usd`), free cash).
   - A position's cost is held from its fill until the later of the record's `ended_seen` + 3 h (`release_after_ended_s`; `last_seen`, or the last live row, if absent) and the event's latest Kalshi close + 1 h (`release_after_kalshi_close_s`).
   - A signal with under $5 free is skipped ("cap").
10. **Settlement.**
    - Polymarket pays $1 a share to the outcome the CLOB marks winner, $0.50 on an even split of a closed market.
    - Kalshi pays $1 a contract to the side its `result` names, or the recorded settlement value.
    - A fill with either leg unresolved when `sim` runs is left out of units and counted (`unresolved_fills`).
11. **P&L and units.** P&L of a game = N × (Polymarket payout + Kalshi payout) − the order's total cost. The unit is the game; units are games with a resolved fill.
12. **Monthly figures.**
    - days = (window end − the earliest live row of a matched game) ÷ 86,400.
    - pct_month = 100 × total P&L × (30.4 ÷ days) ÷ $500; stress_pct_month the same at stress costs.
    - pct_month_without_best removes the larger of the best game's P&L and the best US Eastern date's sum (UTC − 5 h, by decision time), if positive.
    - t is the mean P&L a game over its standard error: 0 below 2 games, 99 if every game made the same positive amount.
13. **Identity check.** winner_mismatch_share is the share of matched games, with results on both venues, whose payouts per outcome differ between the venues.

## Costs
- **Primary.**
  - Polymarket's taker fee, rate·(p·(1 − p))^exponent a share by the game's fee schedule: every record game carries rate 0.05, exponent 1, taker only, so 1.25¢ a share at 50¢.
  - Kalshi's taker fee, 0.07·N·q·(1 − q) rounded up to the cent per order: 1.75¢ a contract at 50¢.
  - Together about 3¢ a pair at 50¢ and about 1.1¢ at 90¢/10¢.
  - Every price is a recorded ask (Polymarket) or a quote a taker meets (Kalshi: 1 − yes bid for NO, yes ask for YES). Decide on one snapshot, fill on the next.
- **Stress** (`stress_add_per_leg`): each Polymarket level and Kalshi's price 1¢ dearer, with both fees at the dearer prices, for the same pairs.
- No maker fills, no rebates, no exit before settlement.

## Control
- **Cash.** t is the mean P&L a game over its standard error; one position a game keeps units separate. A locked pair's P&L equals its gain at the fill whenever both venues settle alike, so the gates test whether fee-clearing crosses that last a minute exist often and wide enough.
- **Information only, not gates:**
  - `net_before_fees_usd`: the same positions without either fee;
  - the share of signals still crossed at the next minute, and signals by league;
  - minutes with a cross of ≥ 1¢ before fees (`pre_fee_gap_info`), by league;
  - Kalshi's tape within 60 s of each fill: contracts traded at our price or better against N;
  - fills by league;
  - signal statuses;
  - settlement agreement.

## Bar
- `gates.json`. VOID if units < 30, matched games < 60, or winner_mismatch_share > 0.05 (the matching would be broken).
- Otherwise PASS only if all hold:
  - luck: t ≥ 2.69;
  - stress: stress_pct_month > 0;
  - money: pct_month ≥ 20;
  - one_bet: pct_month_without_best ≥ 10.
- Else FAIL. `VERDICT.json` is the record. A pass on under 50 units would register nothing until repeated on unused data (charter).

## Power
- **Units.** About 211 matched games over about 2.3 days. A game counts only if a cross of about 1.6-3.5¢ before fees shows at one minute and is still there at the next on both venues. If 15% of matched games get one, that is about 30 units, the void line.
- **Luck** is nearly automatic once fills exist, because a locked gain does not depend on the score. Two things could break that: a venue settling differently, which rule 13 and its void line watch, and a fill at a quote that was not there, which rule 7's two-sided Kalshi check guards against.
- **Stress is the binding gate after the units.** It takes 2¢ a pair plus the fee change, so the mean locked gain must exceed about 2¢ a pair after fees.
- **Money.** +20% a month on $500 is $100 a month, about $7.60 over the window. At about 100 pairs a $100 fill, 30 fills with a mean locked gain of 1¢ make about $30.
- **If it passes on ≥ 50 units:**
  - A forward stage can run in arrears on the record as it is pulled, about every 3 hours, with Kalshi's candles of settled games, under the deadline stage to 2027-01-03.
  - Whether its power allows that is decided after the verdict, not here.
  - Daniel can trade Polymarket but not Kalshi (US residents only; E3's stop, 11-22), so a pass measures the venues' gap, not a book he can run as is.
