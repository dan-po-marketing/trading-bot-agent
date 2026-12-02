// lab-bookrec: a forward, 24/7 record of real Polymarket order books for the paper-trading lab
// (dan-po-marketing/trading-bot-agent, lab/bookpull.py pulls it into the repo). Public keyless market data only.
//
// Crons (wrangler.jsonc):
//   "*/5 * * * *"   snapshot: one POST /books for the Up tokens of the markets whose end date has not passed and that
//                   Gamma does not mark closed -> one row in snaps
//   "2,7,...,57 * * * *" discovery: one page of 20 Gamma events (tag daily-close, end date in [today 00:00 UTC,
//                   + 5 days), no closed filter, id ascending) per run, continuing at the offset in table meta and
//                   wrapping after a short page (~100 events: each re-read every ~25 minutes); the 03:02 UTC run also
//                   deletes snaps and errors older than 30 days
// HTTP: GET /health (no auth); /export, /markets, /stats, /snap?dry=1 need "Authorization: Bearer <EXPORT_KEY>".
//
// Only the Up token's book is recorded: on 2026-12-01 the Down book was the exact mirror of the Up book at full depth
// (Down ask = 1 - Up bid, Down bid = 1 - Up ask, same sizes) in 359 of 360 pairs over 6 calls; the one exception had
// different book timestamps (read mid-change). See README.md. last_trade_price is per market, not per token (both
// books carry the same value), so its side is unknown.

const SETS = ["pm-updown"];
const SET = "pm-updown";
const GAMMA = "https://gamma-api.polymarket.com";
const CLOB = "https://clob.polymarket.com";
const CRON_SNAP = "*/5 * * * *";
const CRON_DISCOVER = "2,7,12,17,22,27,32,37,42,47,52,57 * * * *";
const STEP_S = 300;
const LEVELS = 5;
const RETENTION_DAYS = 30;
const DAY = 86400;
// Daily stock/ETF/index "Up or Down" markets (screens/2026-11-28-stock-binaries). Titles with "Opens" are excluded.
// Gamma tag "daily-close" alone: on 2026-12-01 it held all 60 matching open markets, which was the whole union of the
// tags finance-updown (44), daily-close (60) and equities (25); querying all three would parse ~7.7 MB of JSON per
// run, far over the free plan's 10 ms CPU. README.md, "Deviations".
const TAG = "daily-close";
const TITLE_RX = /\(([A-Z][A-Z.]{0,6})\) Up or Down on [A-Z][a-z]+ \d{1,2}/;
// CPU: parsing one 100-event Gamma page (~1.1 MB of JSON) cost ~15 ms of CPU on Cloudflare, over the free plan's
// 10 ms, and a 20-25-event page cost 3-10 ms. So each discovery run reads one page of PAGE events in a stable order
// (id ascending) at the offset kept in table meta, then moves the offset on, or back to 0 after a short page. Any
// number of events is covered; the cycle just gets longer (~100 events: 5 runs, 25 minutes).
// The list must not shift under the offset between runs, so the query has no closed=false filter (a market closing
// mid-cycle would move every later event one place up, and one of them would be skipped: seen on 2026-12-01) and its
// end-date window is anchored to the UTC day: [today 00:00, today + 5 days). It changes only at midnight UTC and by
// new events, which get higher ids and so append at the end. Each market's `closed` flag comes from Gamma.
const PAGE = 20;
const MAX_OFFSET = 400;   // a runaway offset (Gamma ignoring a filter) wraps to 0 and is logged

// Provider rate limits (docs.polymarket.com/quickstart/introduction/rate-limits, read 2026-12-01; IP-based, over-limit
// requests are throttled; ~/agent-hub/platforms/polymarket.md #7 and #18):
//   CLOB POST /books 500 req / 10 s;  Gamma /events 500 req / 10 s (Gamma answered 429 at ~16 req/s in practice).
// This Worker sends one POST /books and one Gamma page every 5 minutes, plus at most 2 retries each: under
// 0.02 req/s, far below 90% of any limit above, so no limiter is needed.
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

// ---------- discovery ----------

// One page of the Gamma events of tag TAG with end date in [today 00:00 UTC, + 5 days), id ascending.
async function discover(nowS, offset) {
  const d0 = Math.floor(nowS / DAY) * DAY;
  const u = `${GAMMA}/events?tag_slug=${TAG}&order=id&ascending=true&limit=${PAGE}&offset=${offset}` +
    `&end_date_min=${isoS(d0)}&end_date_max=${isoS(d0 + 5 * DAY)}`;
  const r = await fetchRetry(u, { headers: { "Accept": "application/json", "Accept-Encoding": "gzip", "User-Agent": UA } },
    `gamma events offset ${offset}`);
  const page = await r.json();
  if (!Array.isArray(page)) throw new FetchError(`gamma events offset ${offset}`, r.status, "not a list");
  const found = new Map();
  for (const ev of page) {
    const title = ev.title || "";
    const m = TITLE_RX.exec(title);
    if (!m || title.includes("Opens")) continue;
    for (const mk of ev.markets || []) {
      const id = Number(mk.id);
      const tokens = parseJsonish(mk.clobTokenIds), outs = parseJsonish(mk.outcomes);   // JSON strings (gotcha)
      if (!Number.isSafeInteger(id) || !mk.conditionId || !Array.isArray(tokens) || !Array.isArray(outs)) continue;
      const iu = outs.indexOf("Up"), idn = outs.indexOf("Down");
      const endMs = Date.parse(mk.endDate || ev.endDate || "");
      if (iu < 0 || idn < 0 || !tokens[iu] || !tokens[idn] || !Number.isFinite(endMs)) continue;
      found.set(id, {
        id, condition_id: mk.conditionId, up_token: String(tokens[iu]), down_token: String(tokens[idn]),
        ticker: m[1], title, end_ts: Math.floor(endMs / 1000), end_date: mk.endDate || ev.endDate || null,
        created_at: mk.createdAt || null, closed: mk.closed ? 1 : 0,
        fee_schedule: JSON.stringify({ feesEnabled: mk.feesEnabled ?? null, feeSchedule: mk.feeSchedule ?? null }),
      });
    }
  }
  return { markets: [...found.values()], events: page.length, full: page.length === PAGE };
}

// One statement for all markets: the list goes in as one JSON parameter (D1 allows 100 bound parameters per query).
const UPSERT = `INSERT INTO markets (id, set_id, condition_id, up_token, down_token, ticker, title, end_ts, end_date,
    created_at, closed, fee_schedule, first_seen, last_seen)
  SELECT json_extract(j.value, '$.id'), ?1, json_extract(j.value, '$.condition_id'),
    json_extract(j.value, '$.up_token'), json_extract(j.value, '$.down_token'), json_extract(j.value, '$.ticker'),
    json_extract(j.value, '$.title'), json_extract(j.value, '$.end_ts'), json_extract(j.value, '$.end_date'),
    json_extract(j.value, '$.created_at'), json_extract(j.value, '$.closed'), json_extract(j.value, '$.fee_schedule'),
    ?2, ?2
  FROM json_each(?3) AS j WHERE true
  ON CONFLICT (id) DO UPDATE SET last_seen = excluded.last_seen, end_ts = excluded.end_ts,
    end_date = excluded.end_date, title = excluded.title, closed = excluded.closed, fee_schedule = excluded.fee_schedule`;

async function discoverOffset(env) {
  const r = await env.DB.prepare("SELECT v FROM meta WHERE k = 'discover_offset'").first();
  return r ? r.v : 0;
}

async function runDiscovery(env, scheduledMs) {
  const nowS = Math.floor(Date.now() / 1000);
  const offset = await discoverOffset(env);
  const { markets, events, full } = await discover(nowS, offset);
  let next = full ? offset + PAGE : 0;
  const stmts = [];
  if (markets.length) stmts.push(env.DB.prepare(UPSERT).bind(SET, nowS, JSON.stringify(markets)));
  if (next > MAX_OFFSET) {
    stmts.push(errStmt(env, nowS, `gamma: offset passed ${MAX_OFFSET}, wrapped to 0`, null));
    next = 0;
  }
  stmts.push(env.DB.prepare("INSERT INTO meta (k, v) VALUES ('discover_offset', ?1) ON CONFLICT (k) DO UPDATE SET v = excluded.v")
    .bind(next));
  const d = new Date(scheduledMs);
  let retention = false;
  if (d.getUTCHours() === 3 && d.getUTCMinutes() < 5) {   // once a day: the 03:02 run (scheduledTime has jitter)
    const cut = nowS - RETENTION_DAYS * DAY;
    stmts.push(env.DB.prepare("DELETE FROM snaps WHERE set_id = ?1 AND ts < ?2").bind(SET, cut));
    stmts.push(env.DB.prepare("DELETE FROM errors WHERE set_id = ?1 AND ts < ?2").bind(SET, cut));
    retention = true;
  }
  if (stmts.length) await env.DB.batch(stmts);
  console.log(JSON.stringify({ job: "discover", offset, events, markets: markets.length, next, retention }));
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

// open = [{id, up_token}]. Returns {ts, rows, missing: [market ids without a book]}.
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
async function openMarkets(env, nowS) {
  return (await env.DB.prepare("SELECT id, up_token FROM markets WHERE set_id = ?1 AND end_ts > ?2 AND closed = 0 ORDER BY id")
    .bind(SET, nowS).all()).results;
}

async function runSnapshot(env, scheduledMs) {
  const slot = Math.floor(scheduledMs / 1000 / STEP_S) * STEP_S;
  const open = await openMarkets(env, Math.floor(Date.now() / 1000));
  const { ts, rows, missing } = await takeBooks(open);
  const stmts = [env.DB.prepare("INSERT OR IGNORE INTO snaps (set_id, ts, slot, n, rows) VALUES (?1, ?2, ?3, ?4, ?5)")
    .bind(SET, ts, slot, rows.length, JSON.stringify(rows))];
  if (missing.length) {
    stmts.push(errStmt(env, ts, `clob books: ${missing.length} of ${open.length} books missing, markets ${missing.slice(0, 8).join(",")}`, 200));
  }
  await env.DB.batch(stmts);
  console.log(JSON.stringify({ job: "snapshot", slot, ts, markets: rows.length, missing: missing.length }));
}

function errStmt(env, ts, what, status) {
  return env.DB.prepare("INSERT INTO errors (set_id, ts, what, status) VALUES (?1, ?2, ?3, ?4)")
    .bind(SET, ts, String(what).slice(0, 300), status);
}

async function recordFailure(env, job, e) {
  const status = e instanceof FetchError ? e.status : null;
  const what = e instanceof FetchError ? e.message : `${job}: ${e && e.message ? e.message : e}`;
  try {
    await errStmt(env, Math.floor(Date.now() / 1000), what, status).run();
  } catch (e2) {
    console.error(JSON.stringify({ job, error: "could not record the failure in D1", detail: String(e2).slice(0, 200) }));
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
  const [a, b] = await Promise.all([crypto.subtle.digest("SHA-256", enc.encode(got)),
    crypto.subtle.digest("SHA-256", enc.encode(env.EXPORT_KEY))]);
  return crypto.subtle.timingSafeEqual(a, b) && got.length > 0;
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
  const s = url.searchParams.get("set") || SET;
  if (!SETS.includes(s)) throw new RangeError(`unknown set ${JSON.stringify(s).slice(0, 40)}; known: ${SETS.join(", ")}`);
  return s;
}

async function health(env) {
  const r = await env.DB.prepare("SELECT ts, n FROM snaps WHERE set_id = ?1 ORDER BY ts DESC LIMIT 1").bind(SET).first();
  const now = Math.floor(Date.now() / 1000);
  const last = r ? r.ts : null, age = r ? now - r.ts : null;
  const ok = age !== null && age <= 3 * STEP_S;
  return json({ ok, last_ts: last, age_s: age, markets_open: r ? r.n : null }, ok ? 200 : 503);
}

async function exportSnaps(env, url) {
  const set = setParam(url);
  const after = intParam(url, "after", 0, 0, 1e10);
  const limit = intParam(url, "limit", 100, 1, 500);
  const res = await env.DB.prepare("SELECT ts, n, rows FROM snaps WHERE set_id = ?1 AND ts > ?2 ORDER BY ts LIMIT ?3")
    .bind(set, after, limit).raw();
  // rows is stored as JSON text: splice it in as is instead of parsing and re-serialising (CPU budget).
  const parts = res.map((r) => `{"ts":${r[0]},"n":${r[1]},"rows":${r[2]}}`);
  const next = res.length === limit ? res[res.length - 1][0] : null;
  return json(`{"set":${JSON.stringify(set)},"snaps":[${parts.join(",")}],"next_after":${next}}`);
}

async function listMarkets(env, url) {
  const set = setParam(url);
  const since = intParam(url, "since_id", 0, 0, 1e15);
  const res = await env.DB.prepare(`SELECT id, condition_id, up_token, down_token, ticker, title, end_ts, end_date,
      created_at, closed, fee_schedule, first_seen, last_seen FROM markets WHERE set_id = ?1 AND id > ?2 ORDER BY id LIMIT 500`)
    .bind(set, since).all();
  const rows = res.results.map((m) => ({ ...m, fee_schedule: parseJsonish(m.fee_schedule) }));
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
  return json({ set, step_s: STEP_S, days: out });
}

// What the crons would store now: the next discovery page (or ?offset=n), and a snapshot of the open markets already
// in D1. Nothing is written.
async function dryRun(env, url) {
  if (url.searchParams.get("dry") !== "1") throw new RangeError("only /snap?dry=1 is supported: snapshots are taken by the cron");
  const nowS = Math.floor(Date.now() / 1000);
  const offset = intParam(url, "offset", await discoverOffset(env), 0, MAX_OFFSET);
  const disc = await discover(nowS, offset);
  const open = await openMarkets(env, nowS);
  const { ts, rows, missing } = await takeBooks(open);
  return json({ dry: true, set: SET, offset, events: disc.events, discovered: disc.markets, open: open.length,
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
    const job = controller.cron === CRON_DISCOVER ? "discover" : controller.cron === CRON_SNAP ? "snapshot" : null;
    if (!job) throw new Error(`unknown cron ${controller.cron}`);
    try {
      if (job === "snapshot") await runSnapshot(env, controller.scheduledTime);
      else await runDiscovery(env, controller.scheduledTime);
    } catch (e) {
      await recordFailure(env, job, e);
      throw e;   // the invocation shows as failed in `wrangler tail` and the dashboard
    }
  },
};
