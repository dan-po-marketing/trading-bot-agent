# Result: screen 2026-11-28 (S = 24), token unlocks, family P: FAIL (dev-dead)

Director, 2026-11-28 13:31 UTC. Protocol `PROTOCOL.md` (sha256 `65c40a05…a973`, logged unchanged at every phase in
`protocol-hashes.jsonl`, first at 12:59:19 UTC, before the first price request). Numbers from `results.json`; units in
`units.json.gz`.

**A correction to the protocol's header:** it says it was written "from about 13:15 to 13:35 UTC". That time is wrong.
The file was saved at 12:56 UTC (file time) and its hash was logged at 12:59:19, before any price was fetched. The
header's time was my estimate, made while writing; the file was not changed after the first hash.

## Verdict: FAIL on three of four gates
| Gate | Needed | Result |
|---|---|---|
| Luck (vs cash) | mean > 0, clustered t ≥ 2.52 | +0.64% an event, t 0.65 (437 events, 307 entry dates) |
| Stress | mean > 0 | +0.24% an event (t 0.24): passes |
| Money | bank ≥ +5% a month | +2.49% a month ($554 over 668 days on $1,000) |
| Not one bet | without the best token, mean > 0 and bank ≥ +2.5% a month | without OP: +0.44%, bank +2.25% a month |

Not void: 437 events taken (300 needed); 3 of 493 identity-checked events lacked a price (0.6%).

## Counts
512 events of ≥ 1% (insider and private-sale cliffs, unlock dates 2025-01-15..2026-10-31); 19 on tokens that failed
the identity check (16 symbol mismatches and 3 without a price among 195 symbols), 33 not tradable (age or volume),
20 overlapping the same token's open position, 3 without a price; **437 taken on 61 tokens**. The bank took 422
(15 skipped at 12 open positions). No ruin. The book's daily change moved against the basket's daily return at a
correlation of −0.15.

## Where the return came from (per event, averages)
- The token leg (short) gained +3.98%: these tokens fell about 4% in the two weeks before an unlock.
- The basket leg (long) lost −2.69%: the other unlock-schedule tokens fell almost as much.
- Funding cost the book −0.25% net; costs 0.40% (stress 0.80%).
- Hedged and net: +0.64% (sd 20.2%).

## Information only (not gates)
- **Timing:** the two weeks after the unlock made the same +0.64% (t 0.82, 423 events); the last 7 days before it
  +0.55% (t 0.75). So the result shows no pressure specific to the run-up: unlocking tokens drift down against the basket
  at about the same small rate before and after the date.
- **Size:** 1-2% of supply +0.69% (n 145), 2-5% −0.28% (n 192), ≥ 5% +2.34% (t 0.87, n 100).
- **Category:** insider cliffs alone −0.48% (n 115), private sale alone −13.3% (n 18), both on one date +1.89%
  (t 1.75, n 304). Sub-groups seen after the data, not a basis.
- **Years:** 2025 +0.56% (n 216), 2026 +0.72% (n 221).
- **Power:** 19.6 taken events a month, so a 42-day stage would hold about 27. At the stress mean (+0.24%) and sd
  20.2%, 80% power for t ≥ 2.0 would need about 56,000 events; even the +2.3% of the largest unlocks would need about
  1,000 (at that group's sd of 26%).

## What it means
- The press figure (about 90% of unlocks followed by declines) is visible in the raw token leg (−4% in two weeks), but
  the same tokens' peers fell nearly as much in the same weeks. Hedged against them, an unlock's run-up carried no
  measurable extra decline in 2025-2026.
- Even a real effect of the size the largest unlocks showed (+2.3% an event) could not be confirmed forward: about
  20 events a month pass the rules, and only about 5 a month are that large.

## Caveats
- DefiLlama shows today's version of each schedule (revised dates are a small look-ahead) and only protocols it still
  lists; delisted or dropped tokens, which likely fell, are missing, which leans against the short.
- The supply measure counts the schedule's own unlocked tokens, not market circulating supply.
- Entries and exits are 00:00 UTC daily opens, not the unlock's hour.
