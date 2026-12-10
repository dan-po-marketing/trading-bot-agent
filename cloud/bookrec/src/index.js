// lab-bookrec: a forward, 24/7 record of real Polymarket order books for the paper-trading lab
// (dan-po-marketing/trading-bot-agent, lab/bookpull.py pulls it into the repo). Public keyless market data only.
//
// Two recorded sets (SETS below), four crons (wrangler.jsonc), one job per cron, one minute each:
//   "*/5 * * * *"          pm-updown snapshot: one POST /books for the Up tokens of all its markets whose end date has
//                          not passed and that Gamma does not mark closed -> one row in snaps (:00, :05, ...)
//   "2,7,...,57 * * * *"   pm-updown discovery: one page of 20 Gamma events per run, continuing at an offset kept in
//                          table meta (~100 events: each re-read every ~25 minutes); the 03:02 UTC run also deletes
//                          snaps and errors older than 30 days, for every set
//   "1,6,...,56 * * * *"   pm-stock-hit snapshot: one batch of at most 100 open markets (YES tokens), id ascending after
//                          a cursor kept in meta, wrapping at the end -> one row in snaps that names its batch
//   "3,4,8,9,...,58,59 * * * *"  pm-stock-hit discovery: one Gamma event per run (an event carries ~24 markets and
//                          ~140 KB of JSON), offset in meta (~24 events: each re-read every ~60 minutes)
// HTTP: GET /health (no auth); /export, /markets, /stats, /snap?dry=1 take ?set= and need
// "Authorization: Bearer <EXPORT_KEY>".
//
// Only one token's book is recorded per market. On 2026-12-01 the Down book was the exact mirror of the Up book at
// full depth (Down ask = 1 - Up bid, Down bid = 1 - Up ask, same sizes) in 359 of 360 pairs over 6 calls (the one
// exception was read mid-change); on 2026-12-03 the NO book mirrored the YES book in 180 of 180 hit-ladder pairs.
// last_trade_price is per market, not per token (both books carry the same value), so its side is unknown.

const GAMMA = "https://gamma-api.polymarket.com";
const CLOB = "https://clob.polymarket.com";
const STEP_S = 300;          // every cron fires every 5 minutes; a snapshot's slot is its scheduled time floored to this
const LEVELS = 5;
const RETENTION_DAYS = 30;
const DAY = 86400;
const MAX_OFFSET = 400;      // a runaway discovery offset (Gamma ignoring a filter) wraps to 0 and is logged
const MONTHS = ["January", "February", "March", "April", "May", "June", "July", "August", "September", "October",
  "November", "December"];

// CPU: parsing one 100-event Gamma page (~1.1 MB of JSON) cost ~15 ms of CPU on Cloudflare, over the free plan's
// 10 ms; a 20-event daily-close page (~0.2 MB) cost 1-14 ms (median 4.5). So discovery reads one small page per run in
// a stable order (id ascending) at an offset kept in table meta, moving on, or back to 0 after a short page.
// The list must not shift under the offset between runs, so a query has no closed=false filter (a market closing
// mid-cycle would move every later event one place up, and one would be skipped: seen on 2026-12-01) and its end-date
// window is anchored to the UTC day: [today 00:00, + windowDays). It changes only at midnight UTC and by new events,
// which get higher ids and so append at the end. Each market's `closed` flag comes from Gamma.
const SETS = {
  // Daily stock/ETF/index "Up or Down" markets (screens/2026-11-28-stock-binaries). Titles with "Opens" are excluded.
  // Tag daily-close alone held all 60 matching open markets on 2026-12-01, the whole union of the tags finance-updown
  // (44), daily-close (60) and equities (25). README.md, "Deviations".
  "pm-updown": {
    kind: "full", tag: "daily-close", exclude: null, page: 20, windowDays: 5,
    rx: /\(([A-Z][A-Z.]{0,6})\) Up or Down on [A-Z][a-z]+ \d{1,2}/, tickerGroup: 1, weekGroup: 0,
    outcomes: ["Up", "Down"], offsetKey: "discover_offset",
  },
  // Weekly stock "hit" ladders: "What will Apple (AAPL) hit Week of November 30 2026?", one market per price level
  // ("↑ $384" = reaches 384 from below, "↓ $120" = falls to 120). Tag hit-price without crypto (tag 21) and with end
  // date in [today, + 8 days) returned exactly the 24 open weekly events (574 markets) on 2026-12-03; the tag alone
  // also holds crypto and monthly ladders. One event is 76-208 KB of JSON, so a page is one event.
  "pm-stock-hit": {
    kind: "rotating", tag: "hit-price", exclude: 21, page: 1, windowDays: 8,
    rx: /^What will (.+?) \(([A-Z][A-Z.]{0,6})\) hit Week of ([A-Z][a-z]+ \d{1,2},? \d{4})\?$/, tickerGroup: 2,
    weekGroup: 3, outcomes: ["Yes", "No"], offsetKey: "hit_discover_offset", cursorKey: "hit_snap_after_id",
    batch: 100,
  },
};
const CRONS = {
  "*/5 * * * *": ["snapshot", "pm-updown"],
  "2,7,12,17,22,27,32,37,42,47,52,57 * * * *": ["discover", "pm-updown"],
  "1,6,11,16,21,26,31,36,41,46,51,56 * * * *": ["snapshot", "pm-stock-hit"],
  "3,4,8,9,13,14,18,19,23,24,28,29,33,34,38,39,43,44,48,49,53,54,58,59 * * * *": ["discover", "pm-stock-hit"],
};

// Provider rate limits (docs.polymarket.com/quickstart/introduction/rate-limits, read 2026-12-01; IP-based, over-limit
// requests are throttled; ~/agent-hub/platforms/polymarket.md #7 and #18):
//   CLOB POST /books 500 req / 10 s;  Gamma /events 500 req / 10 s (Gamma answered 429 at ~16 req/s in practice).
// This Worker sends at most one request a minute to each host, plus at most 2 retries each: under 0.05 req/s, far
// below 90% of any limit above, so no limiter is needed.
const RETRIES = 3;                // attempts per request; 429/5xx/network errors are retried, other 4xx fail at once
const BACKOFF_MS = [2000, 4000];  // exponential: 2 s, then 4 s
const TIMEOUT_MS = 20000;         // per attempt; bounds an invocation to ~70 s per request
const UA = "paper-lab-bookrec/1 (read-only research)";

class FetchError extends Error {
  constructor(what, status, body) {
    super(`${what}: HTTP ${status}${body ? " " + body : ""}`);
    this.what = what;
    this.status = status;
  }
}

const sleep = (ms) => new Promise((r) => setTimeout(r, ms));
const isoS = (s) => new Date(s * 1000).toISOString().replace(/\.\d{3}Z$/, "Z");

async function fetchRetry(url, init, what) {
  let status = 0, body = "";
  for (let i = 0; i < RETRIES; i++) {
    if (i) await sleep(BACKOFF_MS[i - 1]);
    let r;
    try {
      r = await fetch(url, { ...init, signal: AbortSignal.timeout(TIMEOUT_MS) });
    } catch (e) {
      status = 0;
      body = String(e && e.message ? e.message : e).slice(0, 160);
      continue;
    }
    if (r.ok) return r;
    status = r.status;
    body = (await r.text()).slice(0, 160).replace(/\s+/g, " ");
    if (status !== 429 && status < 500) break;
  }
  throw new FetchError(what, status, body);
}

function parseJsonish(x) {
  if (typeof x !== "string") return x;
  try { return JSON.parse(x); } catch { return null; }
}

async function metaGet(env, k) {
  const r = await env.DB.prepare("SELECT v FROM meta WHERE k = ?1").bind(k).first();
  return r ? r.v : 0;
}

function metaSet(env, k, v) {
  return env.DB.prepare("INSERT INTO meta (k, v) VALUES (?1, ?2) ON CONFLICT (k) DO UPDATE SET v = excluded.v").bind(k, v);
}

// ---------- discovery ----------

// "November 30 2026" -> "2026-11-30"; null when it does not parse.
function weekOf(s) {
  const m = /^([A-Z][a-z]+) (\d{1,2}),? (\d{4})$/.exec(s || "");
  const mo = m ? MONTHS.indexOf(m[1]) : -1;
  return mo < 0 ? null : `${m[3]}-${String(mo + 1).padStart(2, "0")}-${m[2].padStart(2, "0")}`;
}

// A hit market's bar: "↑ $384" / "↓ 103.80" (groupItemTitle), else "(HIGH)" / "(LOW)" and "$384" in the question.
function hitBar(label, question) {
  const m = /^\s*([↑↓])\s*\$?([\d,]+(?:\.\d+)?)\s*$/.exec(label || "");
  if (m) return { direction: m[1] === "↑" ? "up" : "down", level: Number(m[2].replace(/,/g, "")) };
  const q = question || "";
  const lv = /\$([\d,]+(?:\.\d+)?)/.exec(q);
  const dir = q.includes("(HIGH)") ? "up" : q.includes("(LOW)") ? "down" : null;
  return { direction: dir, level: lv ? Number(lv[1].replace(/,/g, "")) : null };
}

// One page of a set's Gamma events with end date in [today 00:00 UTC, + windowDays), id ascending.
async function discover(set, nowS, offset) {
  const cfg = SETS[set];
  const d0 = Math.floor(nowS / DAY) * DAY;
  const u = `${GAMMA}/events?tag_slug=${cfg.tag}${cfg.exclude ? `&exclude_tag_id=${cfg.exclude}` : ""}` +
    `&order=id&ascending=true&limit=${cfg.page}&offset=${offset}` +
    `&end_date_min=${isoS(d0)}&end_date_max=${isoS(d0 + cfg.windowDays * DAY)}`;
  const what = `gamma events ${set} offset ${offset}`;
  const r = await fetchRetry(u, { headers: { "Accept": "application/json", "Accept-Encoding": "gzip", "User-Agent": UA } }, what);
  const page = await r.json();
  if (!Array.isArray(page)) throw new FetchError(what, r.status, "not a list");
  const found = new Map();
  for (const ev of page) {
    const title = ev.title || "";
    const m = cfg.rx.exec(title);
    if (!m || title.includes("Opens")) continue;
    for (const mk of ev.markets || []) {
      const id = Number(mk.id);
      const tokens = parseJsonish(mk.clobTokenIds), outs = parseJsonish(mk.outcomes);   // JSON strings (gotcha)
      if (!Number.isSafeInteger(id) || !mk.conditionId || !Array.isArray(tokens) || !Array.isArray(outs)) continue;
      const i0 = outs.indexOf(cfg.outcomes[0]), i1 = outs.indexOf(cfg.outcomes[1]);
      const endMs = Date.parse(mk.endDate || ev.endDate || "");
      if (i0 < 0 || i1 < 0 || !tokens[i0] || !tokens[i1] || !Number.isFinite(endMs)) continue;
      const bar = cfg.kind === "rotating" ? hitBar(mk.groupItemTitle, mk.question) : { direction: null, level: null };
      found.set(id, {
        id, condition_id: mk.conditionId, up_token: String(tokens[i0]), down_token: String(tokens[i1]),
        ticker: m[cfg.tickerGroup], title, end_ts: Math.floor(endMs / 1000), end_date: mk.endDate || ev.endDate || null,
        created_at: mk.createdAt || null, closed: mk.closed ? 1 : 0,
        fee_schedule: JSON.stringify({ feesEnabled: mk.feesEnabled ?? null, feeSchedule: mk.feeSchedule ?? null }),
        outcomes: JSON.stringify(cfg.outcomes), question: mk.question || null,
        label: cfg.kind === "rotating" ? (mk.groupItemTitle || null) : null, direction: bar.direction, level: bar.level,
        event_id: Number(ev.id) || null, week_of: cfg.weekGroup ? weekOf(m[cfg.weekGroup]) : null,
        event_start: ev.startDate || null, event_end: ev.endDate || null,
      });
    }
  }
  return { markets: [...found.values()], events: page.length, full: page.length === cfg.page };
}

// One statement for all markets: the list goes in as one JSON parameter (D1 allows 100 bound parameters per query).
const COLS = ["condition_id", "up_token", "down_token", "ticker", "title", "end_ts", "end_date", "created_at", "closed",
  "fee_schedule", "outcomes", "question", "label", "direction", "level", "event_id", "week_of", "event_start", "event_end"];
const UPDATED = ["end_ts", "end_date", "title", "closed", "fee_schedule", "outcomes", "question", "label", "direction",
  "level", "event_id", "week_of", "event_start", "event_end"];
const UPSERT = `INSERT INTO markets (id, set_id, ${COLS.join(", ")}, first_seen, last_seen)
  SELECT json_extract(j.value, '$.id'), ?1, ${COLS.map((c) => `json_extract(j.value, '$.${c}')`).join(", ")}, ?2, ?2
  FROM json_each(?3) AS j WHERE true
  ON CONFLICT (id) DO UPDATE SET last_seen = excluded.last_seen, ${UPDATED.map((c) => `${c} = excluded.${c}`).join(", ")}`;

async function runDiscovery(env, set, scheduledMs) {
  const cfg = SETS[set];
  const nowS = Math.floor(Date.now() / 1000);
  const offset = await metaGet(env, cfg.offsetKey);
  const { markets, events, full } = await discover(set, nowS, offset);
  let next = full ? offset + cfg.page : 0;
  const stmts = [];
  if (markets.length) stmts.push(env.DB.prepare(UPSERT).bind(set, nowS, JSON.stringify(markets)));
  if (next > MAX_OFFSET) {
    stmts.push(errStmt(env, set, nowS, `gamma: offset passed ${MAX_OFFSET}, wrapped to 0`, null));
    next = 0;
  }
  stmts.push(metaSet(env, cfg.offsetKey, next));
  const d = new Date(scheduledMs);
  let retention = false;
  if (set === "pm-updown" && d.getUTCHours() === 3 && d.getUTCMinutes() < 5) {   // once a day: the 03:02 run
    const cut = nowS - RETENTION_DAYS * DAY;
    for (const s of Object.keys(SETS)) {
      stmts.push(env.DB.prepare("DELETE FROM snaps WHERE set_id = ?1 AND ts < ?2").bind(s, cut));
      stmts.push(env.DB.prepare("DELETE FROM errors WHERE set_id = ?1 AND ts < ?2").bind(s, cut));
    }
    retention = true;
  }
  await env.DB.batch(stmts);
  console.log(JSON.stringify({ job: "discover", set, offset, events, markets: markets.length, next, retention }));
}

// ---------- snapshot ----------

function levels(arr, bids) {
  const out = [];
  for (const l of arr || []) {
    const p = Number(l.price), s = Number(l.size);
    if (Number.isFinite(p) && Number.isFinite(s) && s > 0) out.push([p, s]);
  }
  out.sort(bids ? (a, b) => b[0] - a[0] : (a, b) => a[0] - b[0]);   // best first (the API sends best last)
  return out.length > LEVELS ? out.slice(0, LEVELS) : out;
}

// open = [{id, up_token}] (up_token = the recorded token: Up or YES). Returns {ts, rows, missing: [ids without a book]}.
async function takeBooks(open) {
  if (!open.length) return { ts: Math.floor(Date.now() / 1000), rows: [], missing: [] };
  const r = await fetchRetry(`${CLOB}/books`, {
    method: "POST",
    headers: { "Content-Type": "application/json", "Accept": "application/json", "Accept-Encoding": "gzip", "User-Agent": UA },
    body: JSON.stringify(open.map((m) => ({ token_id: m.up_token }))),
  }, "clob books");
  const books = await r.json();
  const ts = Math.floor(Date.now() / 1000);   // the Worker clock advances on I/O: this is when the response arrived
  if (!Array.isArray(books)) throw new FetchError("clob books", r.status, "not a list");
  const byToken = new Map();
  for (const b of books) byToken.set(String(b.asset_id), b);
  const rows = [];
  const missing = [];
  for (const m of open) {
    const b = byToken.get(m.up_token);
    if (!b) { missing.push(m.id); continue; }
    const bt = Number(b.timestamp);
    const ltp = b.last_trade_price === undefined || b.last_trade_price === null || b.last_trade_price === ""
      ? null : Number(b.last_trade_price);
    rows.push([m.id, Number.isFinite(bt) ? bt : null, levels(b.bids, true), levels(b.asks, false),
      Number.isFinite(ltp) ? ltp : null]);
  }
  return { ts, rows, missing };
}

// Markets not past their end date and not closed on Gamma. Some resolve hours early (Hang Seng for 2026-12-01 closed at
// 16:13 UTC, end 21:00) and lose their book; until discovery sees `closed` they are logged as "book missing".
async function openMarkets(env, set, nowS) {
  return (await env.DB.prepare("SELECT id, up_token FROM markets WHERE set_id = ?1 AND end_ts > ?2 AND closed = 0 ORDER BY id")
    .bind(set, nowS).all()).results;
}

async function runSnapshot(env, set, scheduledMs) {
  const slot = Math.floor(scheduledMs / 1000 / STEP_S) * STEP_S;
  const open = await openMarkets(env, set, Math.floor(Date.now() / 1000));
  const { ts, rows, missing } = await takeBooks(open);
  const stmts = [env.DB.prepare("INSERT OR IGNORE INTO snaps (set_id, ts, slot, n, rows) VALUES (?1, ?2, ?3, ?4, ?5)")
    .bind(set, ts, slot, rows.length, JSON.stringify(rows))];
  if (missing.length) {
    stmts.push(errStmt(env, set, ts, `clob books: ${missing.length} of ${open.length} books missing, markets ${missing.slice(0, 8).join(",")}`, 200));
  }
  await env.DB.batch(stmts);
  console.log(JSON.stringify({ job: "snapshot", set, slot, ts, markets: rows.length, missing: missing.length }));
}

// The next batch of a rotating set: open markets with id > after_id, id ascending, at most cfg.batch. Keyed on id, not
// on a position, so markets closing between runs never shift the rest out of a cycle.
async function batchMarkets(env, set, nowS, afterId, n) {
  return (await env.DB.prepare(`SELECT id, up_token FROM markets WHERE set_id = ?1 AND end_ts > ?2 AND closed = 0
      AND id > ?3 ORDER BY id LIMIT ?4`).bind(set, nowS, afterId, n).all()).results;
}

// One batch per invocation. The row's `batch` = {after_id, count, ids, next_after_id}: ids are the markets asked for,
// so a market in ids but not in rows had no book, and a market not in ids was not in this batch.
async function runBatch(env, set, scheduledMs) {
  const cfg = SETS[set];
  const slot = Math.floor(scheduledMs / 1000 / STEP_S) * STEP_S;
  const nowS = Math.floor(Date.now() / 1000);
  let after = await metaGet(env, cfg.cursorKey);
  let pick = await batchMarkets(env, set, nowS, after, cfg.batch);
  if (!pick.length && after > 0) {   // the previous batch ended exactly at the last market: start the next cycle now
    after = 0;
    pick = await batchMarkets(env, set, nowS, 0, cfg.batch);
  }
  const next = pick.length === cfg.batch ? pick[pick.length - 1].id : 0;
  const { ts, rows, missing } = await takeBooks(pick);
  const batch = { after_id: after, count: pick.length, ids: pick.map((m) => m.id), next_after_id: next };
  const res = await env.DB.prepare("INSERT OR IGNORE INTO snaps (set_id, ts, slot, n, rows, batch) VALUES (?1, ?2, ?3, ?4, ?5, ?6)")
    .bind(set, ts, slot, rows.length, JSON.stringify(rows), JSON.stringify(batch)).run();
  if (res.meta && res.meta.changes) await metaSet(env, cfg.cursorKey, next).run();   // a retried slot does not advance
  console.log(JSON.stringify({ job: "batch", set, slot, ts, after, asked: pick.length, markets: rows.length,
    missing: missing.length, next }));
}

function errStmt(env, set, ts, what, status) {
  return env.DB.prepare("INSERT INTO errors (set_id, ts, what, status) VALUES (?1, ?2, ?3, ?4)")
    .bind(set, ts, String(what).slice(0, 300), status);
}

async function recordFailure(env, set, job, e) {
  const status = e instanceof FetchError ? e.status : null;
  const what = e instanceof FetchError ? e.message : `${job}: ${e && e.message ? e.message : e}`;
  try {
    await errStmt(env, set, Math.floor(Date.now() / 1000), what, status).run();
  } catch (e2) {
    console.error(JSON.stringify({ job, set, error: "could not record the failure in D1", detail: String(e2).slice(0, 200) }));
  }
}

// ---------- HTTP ----------

function json(obj, status = 200) {
  return new Response(typeof obj === "string" ? obj : JSON.stringify(obj), {
    status, headers: { "Content-Type": "application/json; charset=utf-8", "Cache-Control": "no-store" },
  });
}

async function authorized(req, env) {
  const h = req.headers.get("Authorization") || "";
  const got = h.startsWith("Bearer ") ? h.slice(7) : "";
  const enc = new TextEncoder();
  // Compare SHA-256 digests in constant time, so neither the key's length nor its content leaks through timing.
  // EXPORT_KEY is the GitHub runner's key; EXPORT_KEY2 (optional) is the lead session's, so either can be rotated alone.
  const a = await crypto.subtle.digest("SHA-256", enc.encode(got));
  let ok = false;
  for (const k of [env.EXPORT_KEY, env.EXPORT_KEY2]) {
    if (!k) continue;
    const b = await crypto.subtle.digest("SHA-256", enc.encode(k));
    if (crypto.subtle.timingSafeEqual(a, b)) ok = true;
  }
  return ok && got.length > 0;
}

function intParam(url, name, dflt, lo, hi) {
  const v = url.searchParams.get(name);
  if (v === null || v === "") return dflt;
  if (!/^\d+$/.test(v)) throw new RangeError(`${name} must be a non-negative integer`);
  const n = Number(v);
  if (n < lo || n > hi) throw new RangeError(`${name} must be between ${lo} and ${hi}`);
  return n;
}

function setParam(url) {
  const s = url.searchParams.get("set") || "pm-updown";
  if (!Object.hasOwn(SETS, s)) {
    throw new RangeError(`unknown set ${JSON.stringify(s).slice(0, 40)}; known: ${Object.keys(SETS).join(", ")}`);
  }
  return s;
}

// ok, last_ts, age_s and markets_open are pm-updown's, as before; `sets` adds every set's newest row.
async function health(env) {
  const now = Math.floor(Date.now() / 1000);
  const sets = {};
  for (const s of Object.keys(SETS)) {
    const r = await env.DB.prepare("SELECT ts, n FROM snaps WHERE set_id = ?1 ORDER BY ts DESC LIMIT 1").bind(s).first();
    sets[s] = { last_ts: r ? r.ts : null, age_s: r ? now - r.ts : null, markets: r ? r.n : null };
  }
  const u = sets["pm-updown"];
  const ok = u.age_s !== null && u.age_s <= 3 * STEP_S;
  return json({ ok, last_ts: u.last_ts, age_s: u.age_s, markets_open: u.markets, sets }, ok ? 200 : 503);
}

async function exportSnaps(env, url) {
  const set = setParam(url);
  const after = intParam(url, "after", 0, 0, 1e10);
  const limit = intParam(url, "limit", 100, 1, 500);
  const res = await env.DB.prepare("SELECT ts, n, rows, batch FROM snaps WHERE set_id = ?1 AND ts > ?2 ORDER BY ts LIMIT ?3")
    .bind(set, after, limit).raw();
  // rows and batch are stored as JSON text: splice them in as is instead of parsing and re-serialising (CPU budget).
  const parts = res.map((r) => `{"ts":${r[0]},"n":${r[1]},"rows":${r[2]}${r[3] ? `,"batch":${r[3]}` : ""}}`);
  const next = res.length === limit ? res[res.length - 1][0] : null;
  return json(`{"set":${JSON.stringify(set)},"snaps":[${parts.join(",")}],"next_after":${next}}`);
}

async function listMarkets(env, url) {
  const set = setParam(url);
  const since = intParam(url, "since_id", 0, 0, 1e15);
  const res = await env.DB.prepare(`SELECT id, ${COLS.join(", ")}, first_seen, last_seen FROM markets
      WHERE set_id = ?1 AND id > ?2 ORDER BY id LIMIT 500`).bind(set, since).all();
  const rows = res.results.map((m) => ({ ...m, fee_schedule: parseJsonish(m.fee_schedule), outcomes: parseJsonish(m.outcomes) }));
  return json({ set, markets: rows, next_since_id: rows.length === 500 ? rows[rows.length - 1].id : null });
}

async function stats(env, url) {
  const set = setParam(url);
  const days = intParam(url, "days", 7, 1, RETENTION_DAYS + 1);
  const start = (Math.floor(Date.now() / 1000 / DAY) - days + 1) * DAY;
  const [s, e] = await env.DB.batch([
    env.DB.prepare(`SELECT ts / 86400 AS d, COUNT(*) AS snaps, MIN(ts) AS min_ts, MAX(ts) AS max_ts
      FROM snaps WHERE set_id = ?1 AND ts >= ?2 GROUP BY d`).bind(set, start),
    env.DB.prepare(`SELECT ts / 86400 AS d, COUNT(*) AS errors FROM errors WHERE set_id = ?1 AND ts >= ?2 GROUP BY d`)
      .bind(set, start),
  ]);
  const by = new Map();
  for (const r of s.results) by.set(r.d, { snaps: r.snaps, min_ts: r.min_ts, max_ts: r.max_ts, errors: 0 });
  for (const r of e.results) {
    const x = by.get(r.d) || { snaps: 0, min_ts: null, max_ts: null, errors: 0 };
    x.errors = r.errors;
    by.set(r.d, x);
  }
  const out = [...by.entries()].sort((a, b) => a[0] - b[0])
    .map(([d, x]) => ({ day: isoS(d * DAY).slice(0, 10), ...x }));
  return json({ set, kind: SETS[set].kind, step_s: STEP_S, days: out });
}

// What the crons would store now for ?set=: the next discovery page (or ?offset=n), and a snapshot (pm-updown: every
// open market; a rotating set: the next batch) of the markets already in D1. Nothing is written.
async function dryRun(env, url) {
  if (url.searchParams.get("dry") !== "1") throw new RangeError("only /snap?dry=1 is supported: snapshots are taken by the cron");
  const set = setParam(url);
  const cfg = SETS[set];
  const nowS = Math.floor(Date.now() / 1000);
  const offset = intParam(url, "offset", await metaGet(env, cfg.offsetKey), 0, MAX_OFFSET);
  const disc = await discover(set, nowS, offset);
  let pick, after = null;
  if (cfg.kind === "rotating") {
    after = await metaGet(env, cfg.cursorKey);
    pick = await batchMarkets(env, set, nowS, after, cfg.batch);
  } else {
    pick = await openMarkets(env, set, nowS);
  }
  const { ts, rows, missing } = await takeBooks(pick);
  return json({ dry: true, set, offset, events: disc.events, discovered: disc.markets, asked: pick.length, after_id: after,
    missing, snapshot: { ts, n: rows.length, rows } });   // missing = market ids whose book was not returned
}

export default {
  async fetch(req, env) {
    if (!env.DB) return json({ ok: false, error: "D1 binding DB is missing; the Worker serves nothing until it is bound" }, 500);
    if (!env.EXPORT_KEY) return json({ ok: false, error: "secret EXPORT_KEY is not set; the Worker serves nothing until it is" }, 500);
    if (req.method !== "GET") return json({ ok: false, error: "GET only" }, 405);
    const url = new URL(req.url);
    const routes = { "/export": exportSnaps, "/markets": listMarkets, "/stats": stats, "/snap": dryRun };
    try {
      if (url.pathname === "/health") return await health(env);
      const h = routes[url.pathname];
      if (!h) return json({ ok: false, error: "not found" }, 404);
      if (!(await authorized(req, env))) return json({ ok: false, error: "unauthorized" }, 401);
      return await h(env, url);
    } catch (e) {
      if (e instanceof RangeError) return json({ ok: false, error: e.message }, 400);
      if (e instanceof FetchError) return json({ ok: false, error: e.message }, 502);
      console.error(JSON.stringify({ route: url.pathname, error: String(e).slice(0, 300) }));
      return json({ ok: false, error: "internal error" }, 500);
    }
  },

  async scheduled(controller, env, ctx) {
    if (!env.DB) throw new Error("D1 binding DB is missing");
    const [job, set] = CRONS[controller.cron] || [];
    if (!job) throw new Error(`unknown cron ${controller.cron}`);
    try {
      if (job === "discover") await runDiscovery(env, set, controller.scheduledTime);
      else if (SETS[set].kind === "rotating") await runBatch(env, set, controller.scheduledTime);
      else await runSnapshot(env, set, controller.scheduledTime);
    } catch (e) {
      await recordFailure(env, set, job, e);
      throw e;   // the invocation shows as failed in `wrangler tail` and the dashboard
    }
  },
};
