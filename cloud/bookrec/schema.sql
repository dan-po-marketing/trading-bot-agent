-- lab-bookrec D1 schema. Apply with:
--   npx wrangler d1 execute lab-bookrec --remote --file schema.sql --config wrangler.jsonc
-- Every statement is idempotent (IF NOT EXISTS), so applying it twice changes nothing.

-- One row per Polymarket market the discovery cron found (Gamma /events). id is Gamma's integer market id.
CREATE TABLE IF NOT EXISTS markets (
  id INTEGER PRIMARY KEY,
  set_id TEXT NOT NULL,              -- 'pm-updown'
  condition_id TEXT NOT NULL,
  up_token TEXT NOT NULL,            -- CLOB token id of outcome "Up"
  down_token TEXT NOT NULL,          -- CLOB token id of outcome "Down"
  ticker TEXT NOT NULL,              -- from the title, e.g. AAPL
  title TEXT NOT NULL,
  end_ts INTEGER NOT NULL,           -- endDate, unix seconds
  end_date TEXT,                     -- endDate as Gamma wrote it
  created_at TEXT,                   -- createdAt as Gamma wrote it
  fee_schedule TEXT,                 -- JSON {"feesEnabled": ..., "feeSchedule": {...}}
  first_seen INTEGER NOT NULL,       -- unix seconds of the discovery run that first saw it
  last_seen INTEGER NOT NULL,        -- unix seconds of the latest discovery run that saw it
  closed INTEGER NOT NULL DEFAULT 0  -- Gamma's closed flag at the last discovery (1 = resolved; snapshots skip it).
                                     -- Added 2026-12-01 to the live DB with ALTER TABLE markets ADD COLUMN, hence last.
);
CREATE INDEX IF NOT EXISTS markets_set_end ON markets (set_id, end_ts);

-- One row per 5-minute snapshot. ts = Worker clock (unix seconds) when the /books response arrived.
-- slot = the cron's scheduled time floored to 300 s: the UNIQUE index makes a retried invocation of the same slot a
-- no-op under INSERT OR IGNORE.
-- rows = compact JSON [[market_id, book_ts_ms, bids, asks, last_trade_price], ...], bids/asks = best 5 levels,
-- best first, as [price, size] numbers.
CREATE TABLE IF NOT EXISTS snaps (
  set_id TEXT NOT NULL,
  ts INTEGER NOT NULL,
  slot INTEGER NOT NULL,
  n INTEGER NOT NULL,                -- number of markets in rows
  rows TEXT NOT NULL,
  PRIMARY KEY (set_id, ts)
) WITHOUT ROWID;
CREATE UNIQUE INDEX IF NOT EXISTS snaps_slot ON snaps (set_id, slot);

-- Failed snapshots and discovery runs, so gaps in snaps are explainable.
CREATE TABLE IF NOT EXISTS errors (
  id INTEGER PRIMARY KEY AUTOINCREMENT,
  set_id TEXT NOT NULL,
  ts INTEGER NOT NULL,               -- unix seconds
  what TEXT NOT NULL,                -- e.g. 'clob books: HTTP 503 ...'
  status INTEGER                     -- HTTP status, 0 for a network error, NULL when not an HTTP failure
);
CREATE INDEX IF NOT EXISTS errors_set_ts ON errors (set_id, ts);

-- Small state of the crons: 'discover_offset' = Gamma offset the next discovery run reads.
CREATE TABLE IF NOT EXISTS meta (
  k TEXT PRIMARY KEY,
  v INTEGER NOT NULL
);
