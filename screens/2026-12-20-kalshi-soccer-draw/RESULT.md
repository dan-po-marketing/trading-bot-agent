# Screen 50 (2026-12-20): buy the draw before kickoff in Kalshi's soccer game markets — RESULT

## Verdict (`VERDICT.json`, the primary record)
**FAIL: luck t -4.61 < 2.80; stress stress_pct_month -81.99 <= 0; money pct_month -51.79 < 20; one_bet pct_month_without_best -54.13 < 10**

- No void condition held: units 236 (void line 30), candle_fail_share 0.0, unresolved_share 0.0.
- **Class: `costs`** (director.md, first line that fits). It is not VOID. The luck gate failed, so lines 2 and 3 do not apply. Line 4 fits: at the fill minute's midpoint with no fee the positions made +0.193¢ a contract (t 0.49), above zero, and after the primary costs they lost.
- Strategy row #71, dev-dead.

## Numbers (`results.json`)
- **Events.** `list`: 71,730 markets in 23,910 events of the 142 series. 14,798 were regular (rule 1). The rest:
  - 6,653 had no occurrence or open time on their listing;
  - 1,304 had a close outside 90-18 minutes before the occurrence time (postponed or odd timings);
  - 1,137 were not three-way with one Tie;
  - 18 were listed after the decision time.
- **Window in practice.** Every regular event fell on 236 decision dates, 2026-04-19..12-19. The older listings lacked the occurrence or open time. `pct_month` uses the frozen 627.5-day window (20.616 months), as rule 11 says. Over the 8 months that held positions, the loss per month was about 2.6 times larger.
- **Candles.** 14,798 of 14,798 downloaded (four `candles` runs, 0 failed, 11 empty).
- **Signals.**
  - 12,051 positions;
  - 1,753 skipped at the 40-slot cap;
  - 829 with the ask outside 15-45¢;
  - 140 quotes wider than 4¢;
  - 16 without a two-sided quote;
  - 9 where the fill ask moved.
- **Result.**
  - **Win rate.** The Tie won 25.259% of positions at a mean fill of 25.688¢: −0.429¢ a contract at the ask before the fee. The fee averaged 1.346¢ a contract.
  - **Totals.** −$4,271.03, −6.56% a dollar. −51.79% a month on $400 (−$207.17 a month), t −4.61 by date. Stress −81.99% (−$6,760.88).
  - **Other t's.** By position −4.50; clustered by date −4.74.
  - **Without the best unit.** The best unit removed was the EPL series sum (+$192.40), leaving −54.13% a month.
  - **Largest stake:** $8.14.
- **The mechanism's own number: no draw discount.** Over every regular event with a quote ≤ 4¢ wide at the decision (about 14,600), the draw rate minus the Tie midpoint was +0.085¢ (t 0.24).
  - By 5¢ band of the midpoint, from 10¢ to 35¢ (the bulk, 14,234 events), it was −0.18¢ to +0.42¢.
  - Only the thin edges (under 10¢: 324 events; 35-40¢: 84) were +1.5¢ to +3.4¢.
- **Information only (seen after the data, no weight).**
  - The EPL's 100 positions made +36.5% a dollar (t 2.01). That is one of 138 leagues, and the largest of 138 t's from chance alone is usually about 2.5.
  - La Liga's 166 made +1.2% (t 0.09), MLS's 378 +3.8% (t 0.42), the Champions League's 111 −6.3% (t −0.39).
  - The historical route's positions made −6.28% a dollar (t −3.64).

## What it says
- **Kalshi prices the soccer draw fairly at its midpoint an hour before kickoff.** That held over 12,051 positions in 138 leagues. The "fear of the draw" that Lezana (2026) found in bookmaker odds is not there.
- **What the taker pays.** About 0.62¢ of half quote and 1.35¢ of fee a contract, about 7.7% of a 25.7¢ stake. That is the whole loss.
- **One more fair Kalshi midpoint in sports.** It joins #21 (favourites), #44 (cheap YES), #48/#49/#52 (in-game) and #69 (the sportsbook line).

## Revive only if
The draw rate beats Kalshi's Tie midpoint by at least 3¢ (half quote plus fee) on at least 3,000 games that no screen has read, in some league group fixed before the data. Here it was +0.085¢ over about 14,600 games. The EPL slice above is a look after the data and does not qualify by itself.
