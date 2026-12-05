# lab-gamerec

A Cloudflare Worker that records, once a minute, the live state and the order book of US-league games on Polymarket. Built by the lead on 2026-12-04 for the candidate "late-game leader" (`reports/lead-20261204-4.md`, earners survey): a rule that buys the leader's moneyline at about 98¢ in the last minutes needs the score, the period, the clock and the executable book every minute. `lab-bookrec` records other markets every 5 minutes and is not changed by this.

- **Worker:** `lab-gamerec`, https://lab-gamerec.daniel-polozhy.workers.dev, one cron `* * * * *` (the account's fifth and last free cron trigger; `lab-bookrec` uses four).
- **Database:** D1 `lab-gamerec` (`adfab993-06d6-461d-958e-614296e4fa40`), its own. Schema in `schema.sql`.
- **Leagues:** NBA, NHL, NFL, college football, college basketball (Gamma tags in `src/index.js`, `LEAGUES`). One moneyline market per game.
- **What a minute does:** reads one page of 20 games of one league (rotation of 16 pages, so each page is re-read every 16 minutes); for every game from 5 minutes before its start until it is over, reads Gamma's `score`, `period`, `elapsed`, `live`, `ended` (stored as Gamma wrote them) and the best 10 bids and asks of the first outcome's token. One row in `snaps` per minute. Details and limits are in the header of `src/index.js`.
- **Kept:** 45 days.

## Reading it
`GET /health` needs no key. `/export?since_ts=&limit=`, `/games?since_start=&after_id=`, `/stats?days=`, `/snap?dry=1` need `Authorization: Bearer <EXPORT_KEY>`.

The key is a Worker secret. On 2026-12-04 it is **not** a GitHub secret yet: the lead's cloud session cannot write repository secrets. Until someone runs `gh secret set GAMEREC_KEY` (after `npx wrangler secret put EXPORT_KEY` with the same new value), the lab's runs on GitHub cannot read the Worker; the lead's session can, and can also query D1 through the Cloudflare API.

## Deploy
From this directory, with `CLOUDFLARE_API_TOKEN` and `CLOUDFLARE_ACCOUNT_ID` set:

```bash
npx wrangler d1 execute lab-gamerec --remote --file schema.sql --config wrangler.jsonc
```

```bash
npx wrangler deploy --config wrangler.jsonc
```

## First night (2026-12-04 21:00 to 2026-12-05 03:00 UTC)
- 366 of 366 minutes written, up to 24 games in one minute, no errors.
- **Formats.** `period`: NBA and college football `Q1`..`Q4`, `End Q1`.., `HT`; college basketball `H1`, `HT`, `H2`, `OT`; NHL `P1`..`P3`; then `FT` (about 6 minutes) and `VFT`; `NS` or null before the start. `elapsed` is the clock left in the period, `MM:SS`, empty at a break. `score` is two numbers, `A-B`; whether A is the first of `outcomes` is not checked yet (see below).
- **Stale state, fixed 03:10 UTC.** Gamma served `/markets` from a cache up to 300 s old, so in 8-16% of rows the score was lower than in an earlier row. The state query now carries a changing parameter, and each row ends with the event's `updatedAt`. Rows before 2026-12-05 03:10 UTC have the stale states and no `updatedAt`: do not use them for timing.
- A game stops being recorded 15 minutes after the end; the book then already stands at 0.999.

## Not known yet
- Whether `score` is always in the order of `outcomes` (home/away differs by league).
- How far Gamma's fresh state lags the real game.
- CPU per invocation against the free plan's 10 ms on a full Saturday (about 100 college basketball games).
