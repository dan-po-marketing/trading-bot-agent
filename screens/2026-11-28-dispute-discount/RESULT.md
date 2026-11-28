# Probes 2026-11-28: a dispute discount on Polymarket (set aside before a protocol), and the unlock calendar

Director, next-screen run S = 24. Coverage and formats only: no market price was compared with any outcome, and no
outcome of a disputed market was read.

## The idea (no row in `knowledge/strategies.md` names it)
When someone disputes a proposed resolution in UMA's oracle, payment is delayed by hours to days and the result becomes
uncertain. Holders who want their money back may sell the likely winner below its chance of winning; a buyer who waits
for the result would collect the discount.

## What the probes found (`probe.py` to `probe5.py`)
- **Gamma fields:** every market carries `questionID`, `resolvedBy` (the adapter contract), `umaResolutionStatuses` (a
  status history, e.g. `["proposed", "proposed"]`; disputed markets show `"disputed"` entries) and `umaEndDate`. Of 2,864
  markets with ≥ $1k volume ending 2026-11-18, 2 had a dispute in their history.
- **Adapters (resolvedBy):** `0x65070BE9…F2A7` (1,439 of them), `0x69c47De9…5f24` (644; its question ids are gamma's
  `negRiskRequestID`, not `questionID`), `0x8C7c1a80…A73C` (6). Both main adapters use the oracle
  `0x2c0367a9db231ddebd88a94b4f6461a6e47c58b1` (read with `eth_call optimisticOracle()`).
- **Polygon logs from runners:** `polygon-bor-rpc.publicnode.com` serves `eth_getLogs` only with an address, up to
  10,000 blocks a request for the adapters, but **10 blocks** for the oracle (so its `DisputePrice` logs are out of
  reach), and **HTTP 403 for blocks older than about 30 days**. Polygon now makes a block every 1.5 s. Of other public
  endpoints, `polygon.api.onfinality.io/public` served 1,000-block spans back to 150 days (one 429); `polygon.drpc.org`
  only 100-block spans; llamarpc and meowrpc did not resolve; blastapi and nodies answered 403; ankr needs a key;
  `1rpc.io` caps at 50 blocks.
- **Dispute rate:** the adapters' `QuestionReset` events (UmaCtfAdapter resets a question on its first dispute) were
  591 in 30 days (10-29..11-28) on 587 questions, in bursts (88 on 10-31, 76 on 11-03, 57 on 11-14). Gamma found 435
  of them (by `question_ids`, a repeated parameter): **140 events, 4.7 a day, 111 of them sports** ("More Markets" and
  player-prop events of single games). Final volume of the disputed markets: median **$58**, 75th percentile $1,841.

## Why it was set aside (no protocol, no screen, no strategies row)
- **Units:** about 4.7 disputed events a day gives about 200 in a 42-day stage, fewer with a tradable price after the
  dispute (half of the markets traded under $60 in their whole life).
- **Power:** at a per-event standard deviation of about 0.3 a dollar and about 100 tradable events, a stage sees only
  an edge of about 2.84 × 0.3 ÷ √100 ≈ 8.5% a dollar. The money bar needs only about 1.4% a dollar (positions last
  days), so the bar's effect is about six times smaller than what a stage can see.
- **History:** a screen could reach only about 30 days back through the runners' free RPC (140 events), too few for a
  bar of t ≥ 2.52, unless a slower endpoint (onfinality) is walked in 1,000-block steps (about 8,600 requests for
  150 days).
- Revive only with a source that dates disputes further back cheaply, and only if disputes on liquid markets become
  several a day.

## Probes for the unlock screen (moved to its own folder after these)
`probe6.py`, `probe7.py` and `probe8.py` here checked the token-unlock calendar for
`screens/2026-11-28-token-unlocks/`: DefiLlama's public dataset host answers keyless (`emissionsProtocolsList`,
375 protocols; `emissions/<slug>`), `api.llama.fi/emissions` answers 402, and the event format is recorded in that
folder's `PROTOCOL.md`. `keccak.py` is a pure-Python Keccak-256 (two known vectors) used for event topics and question
ids.
