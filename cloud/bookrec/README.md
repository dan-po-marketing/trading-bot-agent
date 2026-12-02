# lab-bookrec: a 24/7 record of Polymarket order books

A Cloudflare Worker that snapshots real Polymarket order books (asks and bids with size) every 5 minutes, around the
clock, and keeps them 30 days in D1. The lab's `lab/bookpull.py` copies them into the repo (`lab/bookdata/`) on every
GitHub run, and experiments read them with `lab/books.py`. It exists because Polymarket's price history has only
midpoints, not executable prices, and ten history screens died on that. Public, keyless market data only.

- URL: `https://lab-bookrec.daniel-polozhy.workers.dev` (account `8a97f45565ccc813f2b072a426525be8`)
- D1 database `lab-bookrec` (`61e44f48-6d71-463d-811d-aed11c836438`, region EEUR), schema in `schema.sql`
- Recording started 2026-12-01 15:35 UTC (first snapshot, 18 markets; all 60 open markets from 15:50 UTC, once
  discovery had passed every page). There is no data before that. Four empty warm-up rows (15:15-15:30,
  taken before the first discovery) were deleted by hand.

## What it records (set `pm-updown`)
- **Universe:** Polymarket's daily stock/ETF/index/commodity "Up or Down" markets (screen
  `screens/2026-11-28-stock-binaries/`): Gamma events of tag `daily-close` whose title matches
  `\(([A-Z][A-Z.]{0,6})\) Up or Down on <Month> <day>` and does not contain "Opens", with end date in
  [today 00:00 UTC, + 5 days). About 30 markets a day; each is listed ~32 h before its end, so ~30-60 are open.
- **Discovery** (cron `2,7,...,57 * * * *`, 2 minutes after each snapshot): one page of 20 Gamma events of tag
  `daily-close` per run, id ascending, at the offset stored in table `meta`; the offset moves on by 20, or back to 0
  after a short page. With ~100 events (2026-12-01) every event is re-read every ~25 minutes; more events only lengthen
  the cycle. The query has no `closed=false` filter and its window changes only at midnight UTC, so the list does not
  shift under the offset during the day (with `closed=false`, a market closing mid-cycle moved later events up and one
  was skipped). Matching markets are upserted into `markets` (Gamma id, condition id, Up and Down token ids, ticker,
  title, end, created, Gamma's `closed` flag, fee schedule, first and last seen).
- **Snapshot** (cron `*/5 * * * *`): one `POST https://clob.polymarket.com/books` with the Up token of every market whose
  end date has not passed and that Gamma does not mark `closed`. Some markets resolve hours before their end date
  (Hang Seng and Nikkei for 2026-12-01 closed by 16:13 UTC, end 21:00) and lose their book; until discovery reads the
  `closed` flag (≤ one cycle) each snapshot logs them in `errors` as "book missing". Per market: the best 5 levels per side, best first, as `[price, size]`, the book's own
  `timestamp` (ms, time of its last change) and `last_trade_price`. One row per 5-minute slot in `snaps`:
  `ts` (Worker clock when the response arrived), `slot`, `n` markets, `rows` = compact JSON
  `[[market_id, book_ts_ms, bids, asks, last_trade_price], ...]`. A slot with no open market is stored with `n = 0`, so
  a gap always means the recorder failed, never that the market was quiet.
- **Failures** go to `errors` (ts, what failed, HTTP status), so gaps are explainable.
- **Retention:** the 03:02 UTC discovery run deletes `snaps` and `errors` rows older than 30 days.

### Only the Up book is stored: the Down book is its mirror
Checked on 2026-12-01 with `POST /books` for both tokens of every open market, 6 calls between 14:58 and 15:14 UTC:
359 of 360 Up/Down pairs were exact mirrors at full depth (Down asks = 1 − Up bids, Down bids = 1 − Up asks, same
sizes, same book `timestamp`). The one exception (EWY, 15:13) had different timestamps on its two books, i.e. the book
moved between the two reads; no pair with equal timestamps differed. So a reader derives Down from Up.
`last_trade_price` is per market, not per token: both books carry the same value, the price of whichever outcome traded
last (60 of 60 equal; checked against Data API v2 trades). Its side is unknown.

## HTTP API
| Route | Auth | Answer |
|---|---|---|
| `GET /health` | none | `{ok, last_ts, age_s, markets_open}`; HTTP 503 when the newest snapshot is over 15 min old |
| `GET /export?set=pm-updown&after=<ts>&limit=<1..500>` | key | snapshots with `ts > after`, ascending, and `next_after` (null when caught up) |
| `GET /markets?set=pm-updown&since_id=<id>` | key | market rows with `id > since_id` (500 a page) and `next_since_id` |
| `GET /stats?set=pm-updown&days=<1..31>` | key | per UTC day: `snaps`, `min_ts`, `max_ts`, `errors` (used by reconciliation) |
| `GET /snap?dry=1[&offset=n]` | key | dry run: what the next discovery page and a snapshot of the known open markets would store now; writes nothing |

Auth is `Authorization: Bearer <key>`, compared in constant time (SHA-256 digests, `crypto.subtle.timingSafeEqual`)
with the Worker secret `EXPORT_KEY`. If `EXPORT_KEY` or the D1 binding is missing, every route answers HTTP 500 and
says which one (fail closed).

## Deploy
From this folder, with a wrangler login that can write Workers and D1 (`npx wrangler whoami`):

```sh
npx wrangler d1 execute lab-bookrec --remote --file schema.sql   # idempotent; only needed for a new database
npx wrangler deploy
```

A new database: `npx wrangler d1 create lab-bookrec`, put its id into `wrangler.jsonc`, apply `schema.sql`, deploy,
then set the key (below). New cron triggers took ~9 minutes after the first deploy to start firing.

## Rotate the key
One command generates the key and sets it on both sides without printing it or writing it anywhere:

```sh
KEY=$(openssl rand -hex 32); printf %s "$KEY" | npx wrangler secret put EXPORT_KEY; \
printf %s "$KEY" | gh secret set BOOKREC_KEY -R dan-po-marketing/trading-bot-agent; unset KEY
```

For a local test, run the test inside the same command (`BOOKREC_KEY="$KEY" .venv/bin/python -I lab/bookpull.py`)
after `sleep 90`: for up to ~1 minute after `secret put`, some requests still meet the old key and get HTTP 401
(seen 10-12 s and again 31 s after a put, while other requests in between already accepted the new key).

## Stop it
`npx wrangler delete` (from this folder) removes the Worker and its crons. The D1 database stays until
`npx wrangler d1 delete lab-bookrec`. Data already pulled into `lab/bookdata/` stays in the repo.

## Measured (2026-12-01)
Up to 2026-12-02 00:00 UTC, from the live D1 database (`wrangler d1 execute --remote`) unless said otherwise.
- **Snapshots stored:** 98 from 2026-12-01 15:35:24 to 23:55:23 UTC (`COUNT(*)`, `MIN/MAX(ts)` of `snaps`). Between
  the first and the newest slot 101 slots were due; **3 are missing** (19:40, 22:40, 23:35 UTC), each with an
  `errors` row "clob books: HTTP 451 ... Error 1026: Cloudflare Error" (see Known gaps). Coverage 98/101 = 97.0%.
- **Error rows by kind** (`GROUP BY` on `errors.what`): 13 in all. 10 "books missing" (HTTP 200 answer without that
  token's book): markets that resolved before their end date, Hang Seng and Nikkei 16:15-16:35 (5 rows, before the
  `closed` flag was deployed), FTSE (7474248) 19:15-19:30 (4) and DAX (7474250) 20:00 (1), each until discovery read
  `closed`. 3 HTTP 451 (the missing slots). No discovery errors, no 429 or 5xx.
- **Markets per snapshot:** min 18 (the first snapshot, before discovery had passed every page), median 56.5, max 60
  (`n` of `snaps`). 56-60 while two days of markets are open (until the US close at 21:00 UTC), 30-34 after it.
- **Bytes per stored row** (`length(rows)`): 2,340-6,258, mean 4,662; about 104 bytes per market (6,197 at 60).
- **Repo chunk format** (`lab/books.py` `encode` run on the 99 real rows of 15:35-00:00, one chunk per clock hour):
  9.8 KB of gz for 16:00-17:00 (60 markets, US session), 7.2-9.1 KB for 17:00-21:00, 2.8-3.3 KB for 21:00-24:00
  (30 markets, US closed). All 99 snapshots as one chunk (one pull every ~8 h): 47.6 KB = 5.7 KB per hour, 10.4% of
  the raw row JSON, so about 0.14-0.24 MB a day in git. The real rows round-trip exactly.
- **CPU per invocation** (`cpuTime` from `wrangler tail --format json`, filtered through `jq` to outcome, cpuTime,
  wallTime, cron, url and logs). Free-plan limit 10 ms.
  - 2026-12-01 sample, 206 cron runs from 15:15 to 23:52 UTC: snapshots (101 completed) min 1, median 4, p90 7,
    max 11 ms (2-3 ms with no market); discovery pages with events (98) min 1, median 4.5, p90 9, max 14 ms; empty
    pages 0-1 ms. 3 snapshots and 3 discovery runs went over 10 ms and still completed (outcome ok). The only failed
    runs were the 3 HTTP 451 snapshots (outcome exception, 2 ms).
  - Fresh sample after the last deploy (version 705e3e24, 2026-12-02 00:00-00:08 UTC): snapshots of 30 markets 6 and
    6 ms; discovery pages of 20 and 16 events 5 and 3 ms; all outcome ok.
  - HTTP: `/export` 0-5 ms, `/markets` 1-3, `/stats` 1-3, `/health` 2, `/snap?dry=1` 2-9 (18 ms once with the first
    design's 100-event Gamma page; that request was not killed).
  - No run in either sample ended with `exceededCpu`.
- **D1 usage** (`wrangler d1 info`, last 24 h, i.e. the first 8.5 hours of recording plus setup): 14,056 rows read,
  2,465 rows written, 803 kB stored. Free plan: 5 million read and 100,000 written a day, 500 MB.
- **Up/Down mirror and `last_trade_price`:** see "Only the Up book is stored" above.

## Limits (Workers free plan, checked 2026-12-01 on developers.cloudflare.com)
- CPU: 10 ms per invocation (HTTP and cron). Subrequests: 50 per invocation (D1 calls count). Cron triggers: 5 per
  account (this Worker uses 2). Requests: 100,000 a day per account. Cron wall time: 15 min.
- D1 free: 5 million rows read and 100,000 rows written a day, 500 MB per database, 5 GB per account, 50 queries per
  invocation, 100 bound parameters per query.
- Polymarket (docs.polymarket.com rate limits, read 2026-12-01): CLOB `POST /books` 500 req/10 s, Gamma `/events`
  500 req/10 s (429s seen at ~16 req/s). The Worker sends one `/books` and one Gamma request every 5 minutes (plus at
  most 2 retries each, 2 s then 4 s apart, for 429/5xx/network errors; other 4xx fail at once).

## Deviations from the original brief
- **Discovery reads tag `daily-close` only, one 20-event page every 5 minutes** instead of three tags every 30
  minutes. One 100-event page of `daily-close` cost ~15-18 ms of CPU to parse (free plan: 10 ms), a 25-event page
  3-10 ms, and the three tags together were 7.7 MB of JSON. On 2026-12-01 `daily-close` alone held all 60 matching open
  markets, the whole union of the three tags. Each event is re-read about every 25 minutes.
- **Discovery window [today 00:00 UTC, + 5 days) without `closed=false`** instead of [now − 1 day, now + 4 days] open
  only: it keeps the paged list stable (see Discovery). A table `meta` holds the discovery offset; `markets` has a
  `closed` column.
- **`snaps` has a `slot` column with a UNIQUE index** besides `PRIMARY KEY (set_id, ts)`. `ts` is the response time,
  so a retried invocation of the same slot would get a new ts; the slot index makes that retry a no-op.

## Known gaps and risks
- **Redeploys need an interactive wrangler login,** which expired within 3 days on this Mac before
  (`~/agent-hub/platforms/cloudflare.md`). The running Worker does not need it: crons keep recording without any login.
  A code change needs Daniel to run `npx wrangler login` first.
- `/health` is public, so anyone who knows the URL could spend the account's 100,000 free requests a day; the routes
  that touch data need the key.
- A market is recorded only from its first discovery (within ~25 minutes of listing, longer when Gamma holds more open
  events) until its end date.
- **CPU sits close to the free plan's 10 ms:** snapshots of 56-60 markets took 4-10 ms and discovery pages up to 10 ms.
  The plan did not kill an 18 ms request, so the limit is not enforced per request, but if `wrangler tail` ever shows
  `exceededCpu`, cut `PAGE`, and for snapshots `LEVELS` or the market count per call, or move to Workers Paid.
- **Polymarket sometimes refuses the Worker:** `POST /books` answered HTTP 451 with Cloudflare's JSON error
  "Error 1026: Cloudflare Error" in 3 of 101 slots on 2026-12-01 (19:40, 22:40, 23:35 UTC); the other runs got 200.
  Crons run in whichever Cloudflare location is free, so this is most likely Polymarket's geoblock meeting that run's
  location (not verified; 1026 is not on Cloudflare's 1xxx error list). The slot is lost and logged in `errors`; a 4xx
  is not retried, and nothing works around the block. It costs ~3% coverage against the 95% target.
- The Worker keeps 30 days. If the lab's GitHub runs stop for longer, the oldest days are lost; reconcile
  (`lab/bookpull.py --reconcile`) shows which days are short.
