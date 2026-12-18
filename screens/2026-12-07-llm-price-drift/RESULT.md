# Result: measurement, does the price follow Claude's early forecasts? (family D, lead directive 9)

**Verdict (`VERDICT.json`, 2026-12-18 00:09:12 UTC): NO-GO: slope slope_t_7d 1.88 < 2.** The other gate,
`beats_spread`, passed: move_minus_spread_c +1.83¢. Units 100 (the void line). Frozen 2026-12-07 16:41:21 UTC; kind
`measurement`, outside S. Strategy row #65.

**Class: `no_answer`** (by the role's rule 2 applied to a measurement: the luck-type gate failed and the cost gate
passed, so the drift cannot be told from luck at the frozen horizon; it is not a cost problem).

## One fix (2026-12-18 00:06 UTC, `fixes/20261218-000631-*.diff`)
- The first `final` run (00:03 UTC) wrote units 0: every fetch of the CLOB's `/prices-history` answered **410 Gone**.
  Polymarket's changelog (docs.polymarket.com/changelog/predictions) says the CLOB route returns 410 since 2026-12-11
  and that Data API v2 `/prices-history` replaced it. The 12-07 interim had 0 failed fetches.
- The fix reads rule 3's point (the last history point at or before t0 + k days, kept only if not before t0) from the
  Data API v2 with `as_of`, one call per horizon. Rules, gates and the window are unchanged. The notes probes
  (`screens/2026-12-18-notes-drift-fetch/`) printed only error texts, point counts and timestamp offsets.
- The v2 series is the one strategy 25 measured as about a midpoint (5-minute grain), where the CLOB series was the
  book midpoint at 10-minute points; this is the one way the source differs from the protocol's Data section.
- The fix also froze `probe_fetch.py`, which I had first written into this folder by mistake. The tick refused to run
  it there. I moved a copy to the notes folder and could not delete the stray (no permission for `rm` in this run).
  It never ran here.

## Numbers (`results.json`; 182 forecast markets in 100 events, 0 failed fetches)
| Horizon | Slope (t by event) | Gap ≥ 6¢: move toward forecast (t) | Share toward | Minus 3.73¢ round trip | Ended |
|---|---|---|---|---|---|
| 1 day | 0.17 (1.93) | +3.01¢ (2.17) | 58.5% | −0.72¢ | 0 |
| 3 days | 0.33 (2.31) | +5.56¢ (2.67) | 63.8% | +1.83¢ | 5 |
| 7 days | 0.30 (1.88) | +4.22¢ (1.76) | 55.3% | +0.49¢ | 29 |

- Gap bands at 3 days: under 3¢ −1.00¢ (44 rows), 3-6¢ +3.66¢ (44), 6-12¢ +4.32¢ (34), 12¢ or more +6.26¢ (60).
- Bought rows (35) at 3 days +6.13¢ (t 2.29), slope t 2.44; unbought rows (147) +2.90¢ (t 2.20).
- Diagnosis of no bet: E4 49 bought, 5 missed (price moved), 62 best edge under 6¢, 19 no ask in the 35-92¢ band;
  E5 14 bought, 2 no forecast, 51 and 20. The ticks skipped 289 (E4) and 481 (E5) events with no book 6¢ wide or less.

## What it means for the map (information, not a verdict on E4 or E5)
- The frozen gate says no. The readings say the midpoint moved toward the forecasts by about a third of the gap within
  three days, and the move faded by day seven. The 3-day line was a pre-registered horizon of `beats_spread`, but the
  slope gate was 7 days, so this is a lead, not a pass.
- A forward test of "enter at the ask, leave at the bid after 3 days" would need forecast events no reading has used
  (from 12-10 on). The +1.83¢ above the spread shrinks to about +1.3¢ after the fee (0.01 × p(1 − p) a share, about
  0.25¢ a leg near 50¢). On a mean entry near 50¢ that is about +2.6% a dollar in 3 days, before any stress cost, so the
  margin is thin before any design.
