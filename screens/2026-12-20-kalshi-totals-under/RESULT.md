# Screen 51 (2026-12-20): buy the under before the start in Kalshi's game totals — RESULT

## Verdict (`VERDICT.json`, the primary record)
**FAIL: luck t -4.48 < 2.81; stress stress_pct_month -372.76 <= 0; money pct_month -265.58 < 20; one_bet pct_month_without_best -285.70 < 10**

- No void condition held: units 53 (void line 30), candle_fail_share 0.0, unresolved_share 0.0.
- **Class: `no_signal`** (director.md, first line that fits). It is not VOID. The luck gate failed, so lines 2 and 3 do not apply. Line 4 does not fit either: at the fill minute's midpoint with no fee the positions made −0.041¢ a contract (t −0.07), so the result was not above zero before costs. Line 5 applies.
- Strategy row #72, dev-dead.

## Numbers (`results.json`)
- **Events.** `list`: 140,434 settled markets in 11,713 events of the 117 series, on the live route. 10,895 were regular (rule 1), with 119,013 markets open at their decision time, on 53 decision dates (2026-10-27..12-18). The rest:
  - 651 had a decision outside the window;
  - 143 had a market whose YES sub-title did not start "Over";
  - 13 had no single occurrence time;
  - 11 had no market open at the decision.
- **Candles.** 119,013 of 119,013 markets (two `candles` runs, 2,750 batch requests, 0 failed). 5,194 markets had no candle in the 2 hours before the decision.
- **Signals.**
  - 7,007 positions;
  - 1,885 skipped at the 50-slot cap;
  - 1,861 events with no line quoted two-sided and ≤ 3¢ wide;
  - 91 whose nearest line had its midpoint outside 35-65¢;
  - 51 where the fill moved.
- **Result.**
  - **Win rate.** The under won 49.508% of positions at a mean fill of 50.439¢: −0.931¢ a contract at the ask before the fee. The fee averaged 1.742¢ a contract.
  - **Totals.** −$3,468.34, −4.74% a dollar. −265.58% a month on $750 (−$1,991.84 a month), t −4.48 by date. Stress −372.76% (−$4,868.03).
  - **Other t's.** By position −4.17; clustered by date −4.46.
  - **Without the best unit.** The best unit removed was +$262.74 (the best of: one position, the best date 11-14, the best series `KXUECLTOTAL`), leaving −285.70% a month.
  - **Largest stake:** $13.52; mean $10.44.
- **The mechanism's own number: no under discount.** Over every regular event whose nearest line was quoted ≤ 3¢ wide at 35-65¢ (8,943 events), the under's win rate minus its midpoint was +0.368¢ (t 0.70).
  - By sport: NBA −0.28¢ (355 events), NHL −2.51¢ (377), college basketball +0.25¢ (2,596), football +0.30¢ (674), other basketball +1.18¢ (701), soccer +0.63¢ (4,240). No t reached 1.
- **The other side.** The over bought at its ask at the same fill minute lost −2.39¢ a contract (t −4.03). Both sides lose about what a taker pays.
- **By sport, at the ask (information only).** Every group lost: NBA −8.2% a dollar (311 positions), NHL −5.7% (294), college basketball −5.4% (1,927), football −7.7% (335), other basketball −3.9% (655), soccer −3.9% (3,485). Every month lost: October −6.4%, November −4.3%, December −5.1% a dollar.

## What it says
- **Kalshi prices game totals fairly at their midpoint an hour before the start.** That held over 8,943 lines in 117 leagues across six sports. The preference for the over that Paul and Weinbach reported in sportsbook totals twenty years ago is not in Kalshi's quotes.
- **What the taker pays.** About 0.89¢ of half quote (the ask fill's −0.931¢ before the fee against −0.041¢ at the midpoint) and 1.74¢ of fee a contract, about 5.2% of a 50¢ stake. That is the whole loss, and the 50¢ line is where Kalshi's fee is largest.
- **One more fair Kalshi midpoint in sports.** It joins #21 (favourites), #44 (cheap YES), #48/#49/#52 (in-game), #69 (the sportsbook line) and #71 (the draw).

## Revive only if
The under's win rate beats Kalshi's midpoint on the line nearest even by at least 3¢ (half quote plus fee) on at least 3,000 games no screen has read, in a sport group fixed before the data. Here it was +0.37¢ over 8,943 games.
