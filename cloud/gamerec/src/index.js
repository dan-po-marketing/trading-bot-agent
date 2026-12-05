// lab-gamerec: a forward, minute-by-minute record of live US-league games on Polymarket for the paper-trading lab
// (dan-po-marketing/trading-bot-agent). Public keyless market data only. Built 2026-12-04 for the candidate
// "late-game leader" (buy the leader's moneyline at ~98c in the last minutes): it needs the score, the period, the
// clock and the executable book once a minute, which lab-bookrec (5-minute books of other markets) does not hold.
//
// One cron, every minute, three steps:
//   1. discovery: one small Gamma /markets page (moneyline markets of one league tag, 20 a page, by game start time)
//      from a fixed rotation (ROTATION), upserted into table games;
//   2. state: Gamma /markets?slug=... for every game that has started and is not done -> the event's score, period,
//      elapsed, live, ended as Gamma wrote them (nothing is interpreted here);
//   3. books: one POST CLOB /books for token t0 of the same games -> one row in snaps.
// A game is recorded from 5 minutes before its start time until the market closes, 15 minutes after Gamma first shows
// the event ended, or 8 hours after the start time, whichever comes first.
// Only token t0's book is recorded: the other outcome's book is its mirror (cloud/bookrec/src/index.js, header).
// HTTP: GET /health (no auth); /export, /games, /stats, /snap?dry=1 need "Authorization: Bearer <EXPORT_KEY>".

const GAMMA = "https://gamma-api.polymarket.com";
const CLOB = "https://clob.polymarket.com";
const LEVELS = 10;
const RETENTION_DAYS = 45;
const DAY = 86400;
const PAGE = 20;
const PRE_S = 300, POST_END_S = 900, MAX_GAME_S = 8 * 3600;
const MAX_ACTIVE = 100;     // games recorded in one minute; more than this are logged as an error, oldest start first
const SLUG_CHUNK = 20;

// Gamma tag ids read on 2026-12-04 (/tags/slug/<slug>): nba 745, nhl 899, nfl 450, cfb 100351, ncaa-basketball 102114.
// A page of 20 moneyline markets is ~120 KB of JSON. One page a minute; the list is ordered by game start time with
// closed=false, so the earliest unresolved games come first. College basketball has the most games: 5 pages.
const LEAGUES = { nba: 745, nhl: 899, nfl: 450, cfb: 100351, cbb: 102114 };
const ROTATION = [["nba", 0], ["cbb", 0], ["nhl", 0], ["cbb", 20], ["nfl", 0], ["cbb", 40], ["cfb", 0], ["cbb", 60],
  ["nba", 20], ["cbb", 80], ["nhl", 20], ["cbb", 100], ["nfl", 20], ["cbb", 120], ["cfb", 20], ["cbb", 140]];
// 16 pages: each is re-read every 16 minutes. Markets stay unclosed for hours after a game, so on a Saturday the
// first 100 college basketball markets by start time were all started games (2026-12-05); hence pages to 160.

const RETRIES = 2;
const BACKOFF_MS = [1500];
const TIMEOUT_MS = 12000;
const UA = "paper-lab-gamerec/1 (read-only research)";
const HEADERS = { "user-agent": UA, "accept": "application/json", "accept-encoding": "gzip" };

class FetchError extends Error {
  constructor(what, status, body) {
    super(`${what}: HTTP ${status}${body ? " " + body : ""}`);
    this.what = what;
    this.status = status;
  }
}
const sleep = (ms) => new Promise((r) => setTimeout(r, ms));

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
const toTs = (s) => {
  if (!s) return null;
  const t = Date.parse(String(s).replace(" ", "T").replace(/\+00$/, "Z"));
  return Number.isFinite(t) ? Math.floor(t / 1000) : null;
};

// ---- 1. discovery ----
async function discover(league, offset) {
  const url = `${GAMMA}/markets?tag_id=${LEAGUES[league]}&sports_market_types=moneyline&closed=false&limit=${PAGE}` +
    `&offset=${offset}&order=gameStartTime&ascending=true`;
  const r = await fetchRetry(url, { headers: HEADERS }, `gamma markets ${league}@${offset}`);
  const page = await r.json();
  const out = [];
  for (const m of page) {
    const slug = m.slug || "";
    if (!slug.startsWith(league + "-")) continue;            // futures ("will-...") carry the same market type
    const toks = parseJsonish(m.clobTokenIds), outs = parseJsonish(m.outcomes);
    const ev = (m.events && m.events[0]) || {};
    const start = toTs(m.gameStartTime) || toTs(ev.startTime);
    if (!Array.isArray(toks) || toks.length !== 2 || !Array.isArray(outs) || outs.length !== 2 || !start) continue;
    out.push({
      id: Number(m.id), slug, league, event_id: ev.id ? Number(ev.id) : null, game_id: ev.gameId ?? null,
      start_ts: start, t0: String(toks[0]), t1: String(toks[1]), outcomes: JSON.stringify(outs),
      tick: m.orderPriceMinTickSize ?? null,
      fee_schedule: JSON.stringify({ feesEnabled: m.feesEnabled ?? null, feeSchedule: m.feeSchedule ?? null }),
    });
  }
  return { n: page.length, games: out };
}

function upsertStmts(env, games, nowS) {
  const st = env.DB.prepare(`INSERT INTO games (id, slug, league, event_id, game_id, start_ts, t0, t1, outcomes, tick,
      fee_schedule, first_seen, last_seen) VALUES (?1, ?2, ?3, ?4, ?5, ?6, ?7, ?8, ?9, ?10, ?11, ?12, ?12)
    ON CONFLICT (id) DO UPDATE SET start_ts = excluded.start_ts, game_id = excluded.game_id, tick = excluded.tick,
      fee_schedule = excluded.fee_schedule, last_seen = excluded.last_seen`);
  return games.map((g) => st.bind(g.id, g.slug, g.league, g.event_id, g.game_id, g.start_ts, g.t0, g.t1, g.outcomes,
    g.tick, g.fee_schedule, nowS));
}

// ---- 2. state ----
async function activeGames(env, nowS) {
  const res = await env.DB.prepare(`SELECT id, slug, t0, start_ts, ended_seen FROM games
      WHERE done = 0 AND start_ts <= ?1 ORDER BY start_ts LIMIT ?2`).bind(nowS + PRE_S, MAX_ACTIVE + 1).all();
  return res.results;
}

// Gamma answers /markets from a cache for up to 300 s (cache-control max-age=300; seen 2026-12-05: in the first night
// 8-16% of rows showed a score lower than an earlier one). A query parameter that changes every call gets a fresh
// answer. upd = the event's updatedAt, i.e. when Gamma last changed the state it returned.
async function readStates(games) {
  const by = new Map();
  for (let i = 0; i < games.length; i += SLUG_CHUNK) {
    const q = games.slice(i, i + SLUG_CHUNK).map((g) => "slug=" + encodeURIComponent(g.slug)).join("&");
    const r = await fetchRetry(`${GAMMA}/markets?${q}&limit=${SLUG_CHUNK}&_=${Date.now()}`, { headers: HEADERS }, "gamma state");
    for (const m of await r.json()) {
      const ev = (m.events && m.events[0]) || {};
      by.set(Number(m.id), {
        score: ev.score ?? null, period: ev.period ?? null, elapsed: ev.elapsed ?? null, live: ev.live ?? null,
        ended: ev.ended ?? null, closed: m.closed ? 1 : 0, upd: toTs(ev.updatedAt), prices: parseJsonish(m.outcomePrices) ?? null,
      });
    }
  }
  return { ts: Math.floor(Date.now() / 1000), by };
}

// ---- 3. books ----
function levels(arr, bids) {
  if (!Array.isArray(arr)) return [];
  const a = arr.map((x) => [Number(x.price), Number(x.size)]).filter((x) => Number.isFinite(x[0]) && Number.isFinite(x[1]));
  a.sort((x, y) => (bids ? y[0] - x[0] : x[0] - y[0]));
  return a.slice(0, LEVELS);
}

async function readBooks(games) {
  const by = new Map();
  if (!games.length) return { ts: Math.floor(Date.now() / 1000), by };
  const r = await fetchRetry(`${CLOB}/books`, {
    method: "POST", headers: { ...HEADERS, "content-type": "application/json" },
    body: JSON.stringify(games.map((g) => ({ token_id: g.t0 }))),
  }, "clob books");
  const books = await r.json();
  const ts = Math.floor(Date.now() / 1000);
  for (const b of Array.isArray(books) ? books : []) {
    by.set(String(b.asset_id), [Number(b.timestamp) || null, levels(b.bids, true), levels(b.asks, false),
      b.last_trade_price != null ? Number(b.last_trade_price) : null]);
  }
  return { ts, by };
}

function errStmt(env, ts, what, status) {
  return env.DB.prepare("INSERT INTO errors (ts, what, status) VALUES (?1, ?2, ?3)")
    .bind(ts, String(what).slice(0, 300), status ?? null);
}
const errOf = (env, nowS, e) => errStmt(env, nowS, e && e.message ? e.message : e, e instanceof FetchError ? e.status : null);

// One minute's work. dry = compute and return, write nothing.
async function tick(env, scheduledMs, dry) {
  const nowS = Math.floor(Date.now() / 1000);
  const slot = Math.floor(scheduledMs / 60000) * 60;
  const stmts = [];
  const report = { slot };

  const [league, offset] = ROTATION[(slot / 60) % ROTATION.length];
  try {
    const d = await discover(league, offset);
    report.discovery = { league, offset, page: d.n, games: d.games.length };
    if (dry) report.discovery.sample = d.games.slice(0, 3);
    stmts.push(...upsertStmts(env, d.games, nowS));
  } catch (e) {
    report.discovery = { league, offset, error: String(e.message || e) };
    stmts.push(errOf(env, nowS, e));
  }

  let games = await activeGames(env, nowS);
  if (games.length > MAX_ACTIVE) {
    stmts.push(errStmt(env, nowS, `more than ${MAX_ACTIVE} active games; recording the ${MAX_ACTIVE} that started first`));
    games = games.slice(0, MAX_ACTIVE);
  }
  report.active = games.length;
  if (games.length) {
    let states = null, books = null;
    const [s, b] = await Promise.allSettled([readStates(games), readBooks(games)]);
    if (s.status === "fulfilled") states = s.value; else stmts.push(errOf(env, nowS, s.reason));
    if (b.status === "fulfilled") books = b.value; else stmts.push(errOf(env, nowS, b.reason));
    const rows = [];
    const doneSt = env.DB.prepare("UPDATE games SET done = 1, final = ?2, ended_seen = COALESCE(ended_seen, ?3) WHERE id = ?1");
    const endSt = env.DB.prepare("UPDATE games SET ended_seen = ?2 WHERE id = ?1 AND ended_seen IS NULL");
    for (const g of games) {
      const st = states ? states.by.get(g.id) : null;
      const bk = books ? books.by.get(g.t0) : null;
      rows.push([g.id, st ? st.score : null, st ? st.period : null, st ? st.elapsed : null, st ? st.live : null,
        st ? st.ended : null, bk ? bk[0] : null, bk ? bk[1] : [], bk ? bk[2] : [], bk ? bk[3] : null, st ? st.upd : null]);
      const endedSeen = g.ended_seen || (st && st.ended ? nowS : null);
      const over = (st && st.closed) || (endedSeen && nowS - endedSeen >= POST_END_S) || nowS - g.start_ts >= MAX_GAME_S;
      if (over) stmts.push(doneSt.bind(g.id, JSON.stringify(st || null), endedSeen));
      else if (st && st.ended && !g.ended_seen) stmts.push(endSt.bind(g.id, nowS));
    }
    if (states || books) {
      stmts.push(env.DB.prepare("INSERT OR IGNORE INTO snaps (ts, slot, state_ts, n, rows) VALUES (?1, ?2, ?3, ?4, ?5)")
        .bind(books ? books.ts : nowS, slot, states ? states.ts : null, rows.length, JSON.stringify(rows)));
    }
    if (dry) report.rows = rows;
  }
  if (slot % DAY === 3 * 3600 + 120) {     // 03:02 UTC: retention
    const cut = nowS - RETENTION_DAYS * DAY;
    stmts.push(env.DB.prepare("DELETE FROM snaps WHERE ts < ?1").bind(cut), env.DB.prepare("DELETE FROM errors WHERE ts < ?1").bind(cut));
  }
  if (!dry && stmts.length) await env.DB.batch(stmts);
  return report;
}

// ---- HTTP ----
function json(obj, status = 200) {
  return new Response(JSON.stringify(obj), { status, headers: { "content-type": "application/json", "cache-control": "no-store" } });
}
async function authorized(req, env) {
  const h = req.headers.get("authorization") || "";
  const enc = new TextEncoder();
  const [a, b] = await Promise.all([crypto.subtle.digest("SHA-256", enc.encode(h)),
    crypto.subtle.digest("SHA-256", enc.encode("Bearer " + env.EXPORT_KEY))]);
  const x = new Uint8Array(a), y = new Uint8Array(b);
  let d = 0;
  for (let i = 0; i < x.length; i++) d |= x[i] ^ y[i];
  return d === 0;
}
function intParam(url, name, dflt, lo, hi) {
  const s = url.searchParams.get(name);
  if (s === null) return dflt;
  const v = Number(s);
  if (!Number.isInteger(v) || v < lo || v > hi) throw new RangeError(`${name} must be an integer in [${lo}, ${hi}]`);
  return v;
}

async function health(env) {
  const nowS = Math.floor(Date.now() / 1000);
  const [s, g, e] = await env.DB.batch([
    env.DB.prepare("SELECT MAX(ts) AS last_ts, COUNT(*) AS snaps FROM snaps WHERE ts >= ?1").bind(nowS - DAY),
    env.DB.prepare("SELECT COUNT(*) AS games, SUM(done = 0 AND start_ts <= ?1) AS active, MAX(last_seen) AS last_seen FROM games").bind(nowS + PRE_S),
    env.DB.prepare("SELECT COUNT(*) AS errors FROM errors WHERE ts >= ?1").bind(nowS - DAY),
  ]);
  return json({ ok: true, now: nowS, snaps_24h: s.results[0].snaps, last_snap_ts: s.results[0].last_ts,
    games: g.results[0].games, active: g.results[0].active || 0, last_discovery_ts: g.results[0].last_seen,
    errors_24h: e.results[0].errors });
}
async function exportSnaps(env, url) {
  const since = intParam(url, "since_ts", 0, 0, 1e12), limit = intParam(url, "limit", 100, 1, 300);
  const res = await env.DB.prepare("SELECT ts, slot, state_ts, n, rows FROM snaps WHERE ts > ?1 ORDER BY ts LIMIT ?2").bind(since, limit).all();
  const snaps = res.results.map((r) => ({ ...r, rows: JSON.parse(r.rows) }));
  return json({ snaps, next_since_ts: snaps.length === limit ? snaps[snaps.length - 1].ts : null });
}
async function listGames(env, url) {
  const since = intParam(url, "since_start", 0, 0, 1e12), after = intParam(url, "after_id", 0, 0, 1e15);
  const res = await env.DB.prepare(`SELECT * FROM games WHERE start_ts >= ?1 AND id > ?2 ORDER BY id LIMIT 500`).bind(since, after).all();
  const rows = res.results.map((m) => ({ ...m, outcomes: parseJsonish(m.outcomes), fee_schedule: parseJsonish(m.fee_schedule), final: parseJsonish(m.final) }));
  return json({ games: rows, next_after_id: rows.length === 500 ? rows[rows.length - 1].id : null });
}
async function stats(env, url) {
  const days = intParam(url, "days", 7, 1, RETENTION_DAYS + 1);
  const start = (Math.floor(Date.now() / 1000 / DAY) - days + 1) * DAY;
  const [s, e, g] = await env.DB.batch([
    env.DB.prepare("SELECT ts / 86400 AS d, COUNT(*) AS snaps, SUM(n) AS game_minutes FROM snaps WHERE ts >= ?1 GROUP BY d").bind(start),
    env.DB.prepare("SELECT ts / 86400 AS d, COUNT(*) AS errors FROM errors WHERE ts >= ?1 GROUP BY d").bind(start),
    env.DB.prepare("SELECT start_ts / 86400 AS d, league, COUNT(*) AS games, SUM(done) AS done FROM games WHERE start_ts >= ?1 GROUP BY d, league").bind(start),
  ]);
  const recent = await env.DB.prepare("SELECT ts, what, status FROM errors ORDER BY id DESC LIMIT 10").all();
  return json({ snaps: s.results, errors: e.results, games: g.results, recent_errors: recent.results });
}
async function dryRun(env, url) {
  if (url.searchParams.get("dry") !== "1") throw new RangeError("only /snap?dry=1 is supported");
  return json({ dry: true, ...(await tick(env, Date.now(), true)) });
}

export default {
  async fetch(req, env) {
    if (!env.DB) return json({ ok: false, error: "D1 binding DB is missing" }, 500);
    if (!env.EXPORT_KEY) return json({ ok: false, error: "secret EXPORT_KEY is not set" }, 500);
    if (req.method !== "GET") return json({ ok: false, error: "GET only" }, 405);
    const url = new URL(req.url);
    const routes = { "/export": exportSnaps, "/games": listGames, "/stats": stats, "/snap": dryRun };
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
  async scheduled(controller, env) {
    if (!env.DB) throw new Error("D1 binding DB is missing");
    try {
      await tick(env, controller.scheduledTime, false);
    } catch (e) {
      try { await errOf(env, Math.floor(Date.now() / 1000), e).run(); } catch {}
      throw e;
    }
  },
};
