# lab-gamerec

A Cloudflare Worker that records, once a minute, the live state and the order book of US-league games on Polymarket. Built by the lead on 2026-12-04 for the candidate "late-game leader" (`reports/lead-20261204-4.md`, earners survey): a rule that buys the leader's moneyline at about 98¢ in the last minutes needs the score, the period, the clock and the executable book every minute. `lab-bookrec` records other markets every 5 minutes and is not changed by this.

- **Worker:** `lab-gamerec`, https://lab-gamerec.daniel-polozhy.workers.dev, one cron `* * * * *` (the account's fifth and last free cron trigger; `lab-bookrec` uses four).
- **Database:** D1 `lab-gamerec` (`adfab993-06d6-461d-958e-614296e4fa40`), its own. Schema in `schema.sql`.
- **Leagues:** NBA, NHL, NFL, college football, college basketball (Gamma tags in `src/index.js`, `LEAGUES`). One moneyline market per game.
- **What a minute does:** reads one page of 20 games of one league (rotation of 12 pages, so each page is re-read every 12 minutes); for every game from 5 minutes before its start until it is over, reads Gamma's `score`, `period`, `elapsed`, `live`, `ended` (stored as Gamma wrote them) and the best 10 bids and asks of the first outcome's token. One row in `snaps` per minute. Details and limits are in the header of `src/index.js`.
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

## Not known yet (2026-12-04)
- What `period` and `elapsed` look like for each league during play and at the end (first seen on the games of the evening of 2026-12-04), and how far Gamma's score lags the game.
- CPU per invocation against the free plan's 10 ms on a full Saturday (college basketball).
