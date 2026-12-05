-- lab-gamerec D1 schema. Apply with:
--   npx wrangler d1 execute lab-gamerec --remote --file schema.sql --config wrangler.jsonc
-- Every statement is idempotent.

-- One row per game: its Polymarket moneyline market. id = Gamma's integer market id.
CREATE TABLE IF NOT EXISTS games (
  id INTEGER PRIMARY KEY,
  slug TEXT NOT NULL,                -- e.g. nba-phi-atl-2026-12-04 (market slug = event slug)
  league TEXT NOT NULL,              -- nba, nhl, nfl, cfb, cbb
  event_id INTEGER,
  game_id INTEGER,                   -- Gamma's gameId (the score provider's id)
  start_ts INTEGER NOT NULL,         -- gameStartTime, unix seconds
  t0 TEXT NOT NULL,                  -- CLOB token of outcomes[0]; its book is the one recorded
  t1 TEXT NOT NULL,                  -- CLOB token of outcomes[1] (its book mirrors t0's)
  outcomes TEXT NOT NULL,            -- JSON [first, second]
  tick REAL,                         -- orderPriceMinTickSize at discovery
  fee_schedule TEXT,                 -- JSON {"feesEnabled": ..., "feeSchedule": {...}}
  first_seen INTEGER NOT NULL,
  last_seen INTEGER NOT NULL,
  ended_seen INTEGER,                -- unix seconds when a state read first showed the event ended
  done INTEGER NOT NULL DEFAULT 0,   -- 1 = no longer recorded (market closed, 15 min after the end, or 8 h after start)
  final TEXT                         -- JSON of the last state read: {score, period, elapsed, live, ended, closed, prices}
);
CREATE INDEX IF NOT EXISTS games_start ON games (done, start_ts);

-- One row per minute in which at least one game was being recorded. slot = scheduled time floored to 60 s.
-- rows = JSON [[game_id, score, period, elapsed, live, ended, book_ts_ms, bids, asks, last_trade_price, state_upd], ...]
-- (state_upd = the event's updatedAt in unix seconds, added 2026-12-05 03:10 UTC; earlier rows have 10 fields);
-- bids/asks = best 10 levels of token t0, best first, as [price, size]. A game whose book was not returned has
-- book_ts_ms null and empty bids/asks. state_ts = Worker clock when the Gamma state answer arrived; ts = when the
-- CLOB books answer arrived.
CREATE TABLE IF NOT EXISTS snaps (
  ts INTEGER PRIMARY KEY,
  slot INTEGER NOT NULL,
  state_ts INTEGER,
  n INTEGER NOT NULL,
  rows TEXT NOT NULL
) WITHOUT ROWID;
CREATE UNIQUE INDEX IF NOT EXISTS snaps_slot ON snaps (slot);

CREATE TABLE IF NOT EXISTS errors (
  id INTEGER PRIMARY KEY AUTOINCREMENT,
  ts INTEGER NOT NULL,
  what TEXT NOT NULL,
  status INTEGER
);

CREATE TABLE IF NOT EXISTS meta (k TEXT PRIMARY KEY, v TEXT NOT NULL) WITHOUT ROWID;
