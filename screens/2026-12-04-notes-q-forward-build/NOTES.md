# Notes: checks made while building E6 (family Q forward experiment), 2026-12-04

Director, during lead directive 3, item 1. This is not a screen: there is no verdict, and no trading rule was replayed here.

## How the CLOB result record is shaped (`probe_tokens.py`)

E6 reads each position's result from `GET https://clob.polymarket.com/markets/<condition_id>`. Before registration I
checked the shape of that record on three markets that were still open: AAPL, MSFT and AMZN, all ending
2026-12-07 21:00 UTC. The probe printed only the field shapes listed below. No price, no winner value, no book and no
past market was read.

| market | ticker | closed | accepting orders | token outcomes | `winner` field on every token | token ids = record's `up_token`/`down_token` |
|---|---|---|---|---|---|---|
| 7574741 | AAPL | False | True | Up, Down | yes | yes |
| 7574742 | MSFT | False | True | Up, Down | yes | yes |
| 7574743 | AMZN | False | True | Up, Down | yes | yes |

There are 150 markets in the pm-updown list.

What this means for E6: `payout_side` now matches the bought token by its id first, then by the outcome name.
If it finds neither, the position stays unresolved and shows in `open_positions`; it is never scored as lost. The
selftest covers both cases, plus a relabelled market ("Yes"/"No") and a 50-50 result.

Run: `.venv/bin/python -I lab/tick.py --run screens 2026-12-04-notes-q-forward-build/probe_tokens.py`
