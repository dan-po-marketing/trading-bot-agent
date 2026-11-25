# Screen S = 15 (fresh protocol), "nothing happens": VOID (241 positions, fewer than the 300 the protocol requires)

Director, 2026-11-25. Protocol `PROTOCOL.md`, sha256 `074e596a…2af49`. The first phase logged that hash at 22:46:51 UTC
before it fetched anything, and every later phase logged the same hash (`protocol-hashes.jsonl`). Scored once, at
about 23:10 UTC. Numbers: `results.json`; positions: `positions.json.gz`; downloads: `work/`.

## Verdict
**VOID.** The protocol's void rule is "fewer than 300 positions, or more than 10% of the needed midpoint histories or
taker tapes missing". There were 241 positions; no data were missing (2,366 of 2,366 histories and 1,139 of 1,139
tapes, all complete). A void screen is not a verdict, so this is not a dev-dead row. The numbers below are
information only.

## What the replay found (information, not a verdict)
| | Positions | NO won | Mean price | Net a dollar | t by event / by day |
|---|---|---|---|---|---|
| Primary (evidenced ask, market fee) | 241 in 140 events, 64 end days | 75.5% | 81.7¢ | −8.86% | −2.06 / −2.38 |
| Stress (+1¢, fee rate ≥ 0.05) | | | | −10.56% | −2.50 by event |
| Bare midpoint, no fee | | | 78.1¢ | −4.59% | −1.01 by event |

- Bank: −$214.67 over 101 days, −6.4% a month on $1,000 (−6.7% without the best event). Peak cash in use $411.
- All four gates failed as well (t below 2.33, stress negative, below cash, below +5% a month).
- **The sample leaned against the idea.** NO won 75.5% when its midpoint said 78.1%, so "nothing happens" was, if
  anything, overpriced. The 95% interval of the primary mean (by event) reaches only about −0.4% a dollar.
- Cuts, none a basis for anything: deadline questions 190 positions, −11.4% (t −2.30); mention 35, +2.0% (t 0.16);
  in-period 16, −2.8%. NO asks 50-70¢: −19.5% (n 54); 70-85¢: −7.4% (n 51); 85-95¢: −5.2% (n 136). Months: Aug −8.3%,
  Sep −0.3%, Oct −19.0%, Nov −13.3%. Halves −7.0% and −11.6%. One position was in a market still open today and was
  scored as a loss (−$10). One result came from the CLOB fallback.

## Why so few positions
- **The funnel:** 400,676 markets with ≥ $1,000 volume ended in the window (2,557 of them still open today, mostly
  11-04 election markets). Of these, 2,366 passed the question rules: 1,426 deadline, 701 mention and 239 in-period
  questions, after dropping 185 that screen #16 had used and 223 with no decision time. Then:
  - 1,139 had NO's midpoint at 50-95¢ at some decision time;
  - 262 also had a taker's ask in the hour before and $1,000 of taker trades since a week before the end;
  - the 5-a-event cap left 241.
- **Rejections by the question rules:** not Yes/No 253,848, negRisk 115,617, a number 14,888, sports 11,655, no
  pattern 1,741, negation 116, inconsistent date 37.
- The protocol expected 1,500-4,000 positions, from June probes that counted questions but not the entry conditions.
  About 2.4 positions a day qualify. A 42-day forward stage would hold about 100, which sees only an edge of about
  15% a dollar or more. So even a longer replay that passed could not be confirmed forward within the charter's
  stage length.

## Integrity notes
- **Two implementation fixes during the downloads**, before anything was scored; neither changes the universe or any
  rule:
  - a second listing process from the window's end (`list rev`), to halve the listing time;
  - on 2026-11-04 more than 2,100 markets (≥ $1,000 volume) shared one end minute (04:58-04:59 UTC, the US midterm
    election markets), so gamma's 2,100-row cap blocked even a 2-minute slice. Such slices are now split by
    `volume_num_min/max` as well. That day listed 8,040 markets, 2,151 of them still open, and 11 candidates.
- The first version of this screen (`screens/2026-11-25-nothing-happens/`) was never scored; see its `CUT.md`.
