# Screen 35 (2026-12-06): NO on mid-priced words in Kalshi's Mentions markets: result

**`VERDICT.json`: FAIL: luck t -2.82 < 2.67; stress stress_pct_month -39.41 <= 0; money pct_month -25.89 < 20; one_bet pct_month_without_best -30.57 < 10.** It is strategy #51 in `knowledge/strategies.md`, family E, class `costs`: the result was above zero at the midpoint with no fee (+$433.60) and below zero after the protocol's primary costs (−$652.06).

## What ran
- Frozen at 2026-12-06 19:35:13 UTC (commit `7af86d267eab`, PROTOCOL.md `7335fc87a04f`, S = 35, bar t 2.6666, written 2.67). Verdict at 20:21:51 UTC.
- Before the freeze only `probe_listing.py` ran. It read listing fields only: series (category, title, frequency, fee settings) and markets' tickers, events, open times, expected and latest expiration times, type, `can_close_early`, and each event's latest close. It read no price, quote, volume, result or settlement value.
- After the freeze: `screen.py data` six times (8.2, 8.4, 8.3, 8.3, 8.2 and 1.6 minutes; the last exited 0), then `screen.py sim`, then `--screen-verdict`.
- Universe: 458 Mentions series without an excluded title word. Their listings returned 58,855 markets: 44,222 closed outside the window and 636 opened outside it. That left 13,997 markets in 860 events (8,989 on the historical route, 5,008 on the live route). 0 markets were refused by every route (`missing_share` 0.0), and 3 had no candle in their window.
- After the verdict, one `--fix` added `explore.py`, an exploration script; `screen.py` was not changed (commit `b128ddc3c8d8`, diff in `fixes/`). Its output is `work/explore.json`. It is information, not a verdict.

## The numbers (`results.json`; the verdict is above)
- **Decisions (rules 5-7), per market:**
  - 9,848 markets had no qualifying hour, and 1,367 closed before one;
  - of the markets that qualified, 795 were not filled because the NO price rose more than 1¢ within the hour, and 223 had no two-sided quote at the fill hour;
  - 3 closed within the fill hour with a "no" result (no position), and 3 closed within it with "yes" (counted as losses at the decision ask);
  - 1,755 filled.
- **The bank** ($500) skipped 56 positions, and its peak cost at work was $499.92. 1,702 positions remained, on 416 events.
- **Primary:**
  - −$652.06 on $8,672.06 staked: −7.52% a dollar;
  - −25.89% a month on the $500 bank, −$129.47 a month over 5.036 months;
  - t −2.82 (by event −2.71, clustered by series −2.82, by week −2.16; 118 series, 22 weeks).
- **Stress (+2¢):** −$992.42, −39.41% a month (−$197.05 a month).
- **Without the best unit:** −30.57% a month. The best event was KXWCMENTION-26JUL10ESPBEL (+$37.79), the best series KXWCMENTION (+$98.84; by its event tickers, words in World Cup match broadcasts, which no excluded title word caught), and the best week 2026-W28 (+$117.73).
- **Information:**
  - at the fill hour's NO midpoint with no fee: +$433.60, +5.0% a dollar, +17.22% a month, t 1.39;
  - the mirror (YES at its ask at the fill hour): −$1,026.15, −10.27% a dollar, t −4.24.
- **Who paid, on the 1,702 positions:**
  - NO won 47.12% at a 49.39¢ mean fill, −2.27¢ a contract before the fee;
  - the YES midpoint at the decision hour was 0.99¢ below the share of words said.
- **By month of decision:**

  | Month | P&L | Per dollar | At the fill-hour midpoint |
  |---|---|---|---|
  | July | +$169.93 | +5.45% | +8.76¢ |
  | August | −$167.06 | −8.20% | +2.31¢ |
  | September | −$171.62 | −15.72% | −1.37¢ |
  | October | −$244.00 | −19.15% | −2.62¢ |
  | November | −$239.31 | −20.82% | −4.00¢ |

- **By title group:**

  | Group | Positions | P&L | Per dollar |
  |---|---|---|---|
  | earnings | 102 | +$40.70 | +8.32% |
  | politicians | 1,061 | −$383.17 | −7.12% |
  | other | 488 | −$306.09 | −11.88% |
  | press | 43 | −$5.73 | −3.09% |
  | Fed | 8 | +$2.23 | +5.90% |

- **Forward power:** the stress mean per event is −$2.39, so no number of units reaches the bar.

## Where the loss came from (`work/explore.json`, after the verdict; information only)
- **The published premium was there in July and faded.** These numbers cover all 2,779 markets that reached a decision hour, before rule 7's fill test and the bank. Each is the YES midpoint at the decision hour minus the share of those words said.
  - The whole window: +4.20¢ (t 3.50 by event, 468 events).
  - By month:

    | Month | Premium | t by event |
    |---|---|---|
    | July | +9.81¢ | 5.32 |
    | August | +3.17¢ | 1.24 |
    | September | +5.31¢ | 1.93 |
    | October | −2.50¢ | −0.92 |
    | November | −4.28¢ | −1.01 |

  July matches the WSJ's 10¢ at 50¢. By October-November the premium was at or below the 3¢ that `PROTOCOL.md` named as the sign the payers had stopped.
- **The hour between the decision and the fill carried the news.**
  - Rule 7 skipped the 795 decisions whose NO price rose more than 1¢. Their YES midpoint fell 9.13¢ within the hour, and their premium was +15.14¢ (t 8.03).
  - It filled the 1,755 whose YES midpoint rose 3.52¢. Their premium at the decision was −0.73¢ (t −0.53).
  - So the screen bought mostly the words whose chances were rising.
- **The filled NO per contract before the fee, at five prices** (the fee averaged 1.56¢):

  | Price | Result | t |
  |---|---|---|
  | the protocol's fill (the worse of the two hours) | −2.01¢ | −1.45 |
  | the decision ask | −1.92¢ | −1.38 |
  | the fill hour's own ask | +0.90¢ | 0.65 |
  | the decision midpoint | −0.73¢ | −0.53 |
  | the fill hour's midpoint | +2.79¢ | 2.03 |

  Even at the fill hour's own ask, the fee took more than the gain.

## What it says
- The YES premium in Kalshi's speech-mention markets was real in mid-2026 at the midpoint, about the size the press reported, and it shrank to nothing by October-November 2026.
- A taker who decides on one hourly quote and fills at the next loses it: the quotes that move within the hour carry news, and the fill test keeps the wrong half.
- Faster fills on Kalshi's 1-minute candles could keep the skipped half. But the window 07-01..11-30 has now been read, and the latest months show no premium. A new test needs events no screen has read and a premium back above the cost of crossing.

## Capacity
Not measured: hourly candles carry no sizes. Every position was 10 contracts.
