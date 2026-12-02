# Screen 29 result: linked contracts on Kalshi

**Verdict (`VERDICT.json`, the primary record): VOID: units 0 < 30.** No pass gate was judged. Class
(`lab/director.md`, first line that fits): `no_answer`.

- Frozen 2026-12-02 11:11:31 UTC (commit `bc28208`, "screen freeze: 2026-12-02-linked-contracts 7d80412863cd"), S = 29,
  bar t 2.5951 (gate 2.60). Verdict 11:56:08 UTC.
- Runs, all after the freeze, exactly as `gates.json` lists them: `screen.py list` (exit 0), `screen.py candles`
  three times (exit 3, 3, 0: the 20-minute limit cut the first two passes, which resumed from the files written),
  `screen.py sim` (exit 0, wrote `results.json`). No `--fix`.

## The numbers (`results.json`)
| Metric | Value |
|---|---|
| units (series-dates with a fill) | 0 (void below 30) |
| t, pct_month, stress_pct_month, pct_month_without_best | 0 (no fill; the protocol writes 0 when there is no unit) |
| ladder events / markets in ladders / markets with candles | 8,237 / 190,709 / 190,331 |
| ladder event-hours (an event with two or more eligible markets at a decision hour) | 350,362 |
| signals (a crossed nested pair net of one-contract fees at H) | 1 (0.003 per 1,000 event-hours) |
| selected / filled | 1 / 0 (the one signal was no longer crossed after fees at H + 1 h) |
| nesting breaks, unknown settlements, cash skips | 0, 0, 0 |

**Information only (no gate):**
- **Decisions every 4 hours (UTC 00, 04, …), about the lab's tick rate:** 0 signals.
- **The fee not rounded (as for a large order), in the signal and the fill:** 7 signals, 7 selected, 2 fills on 2
  series-dates, +$1.0037 in 7 days (+0.44% a month on $1,000; stress +$0.9636). `results.json` does not split that
  sum into locked gains and between-strikes payouts.

## Data shape, checked before the verdict (`screens/2026-12-02-notes-ladder-quotes/shape.py`, no rule replayed)
- 4,532,136 hourly candles: a valid bid on 82.7%, a valid ask on 89.6%, both on 76.5%.
- Spread at the candle close where both were valid: 1¢ 15.4%, 2-3¢ 23.8%, 4-10¢ 33.0%, over 10¢ 27.8%; none crossed
  within one market.
- Three sample ladders at one hour (a 10-year yield ladder, an Asian football totals ladder, the BNB daily price
  ladder) showed quotes falling with the strike. Where lower strikes' bids sat below a higher strike's (the football
  totals), the lower strikes had no real ask (99¢), so nothing could be bought there.

## What it means
- **Who pays, measured:** nobody, at the speed the lab can act. In 350,362 ladder event-hours over 7 days (11-24..11-30)
  Kalshi's nested "above X" and "below X" quotes crossed by more than both one-contract taker fees once at an hourly
  close, and not an hour later. With fees not rounded, 7 times.
- **Why, as far as the data show:** the quotes are wide (85% of valid quotes 2¢ or more), and the sample ladders were
  in order. In the one sample where lower strikes' bids looked out of line, those strikes had no seller.
- **For family F:** the lead's last candidate is answered. Locked gaps between linked contracts did not last 10 minutes
  on Polymarket (#15) and did not appear at all on Kalshi at hourly quotes. Settlement lag was real but too small
  (#27, #33). The void comes from rarity itself: at this rate a 180-day stage would see about 26 signals, and none of
  the screen's signals survived an hour.
- **Revive only if** crossed nested quotes net of fees appear more often than about 1 in 1,000 ladder event-hours and
  survive to the next recorded quote; here it was 1 in 350,362, and none survived.

## Files
- `PROTOCOL.md`, `gates.json`, `params.json`, `screen.py`, `probe.py`, `probe2.py` (frozen); `.frozen/` (harness).
- `results.json`, `VERDICT.json`, `fills.json.gz` (empty list), this file.
- Raw downloads (listing slices, `ladders.json.gz`, 8,237 candle files) are in the git-ignored
  `logs/screen-2026-12-02-linked-contracts/`.
