#!/usr/bin/env python3
"""Check A of PROTOCOL-2026-11-18.md: did buying the favourite on resolved Polymarket markets pay after costs?

  favourites.py fetch                                 # resolved markets + hourly prices (resumable)
  favourites.py analyze --part dev [--cats politics]  # development cells; writes results/favourites-dev.*
  favourites.py analyze --part holdout [--cats ...]   # one look per cell: refuses before dev, and a second time
  favourites.py report [--dry-run]                    # push the result to Daniel's phone (ntfy)
A category is analyzed once its price histories are complete; the bars are the same whatever the order.
"""
from __future__ import annotations

import argparse
import bisect
import hashlib
import heapq
import json
import math
import sqlite3
import sys
import time
from collections import defaultdict
from concurrent.futures import ThreadPoolExecutor, as_completed
from datetime import datetime, timezone
from pathlib import Path

sys.path.insert(0, str(Path(__file__).resolve().parent))
import pm  # noqa: E402

DB = pm.DATA / "favourites.sqlite3"
DEV, HOLDOUT = pm.RESULTS / "favourites-dev", pm.RESULTS / "favourites-holdout"   # .md for people, .json for code
DAY = 86400.0
CLEAN = {(1.0, 0.0), (0.0, 1.0), (0.5, 0.5)}
CATS = ["politics", "sports", "crypto", "other", "all"]


def db(readonly: bool = False) -> sqlite3.Connection:
    """Analysis opens read-only, so it can run while `fetch` is still writing other categories."""
    pm.DATA.mkdir(exist_ok=True)
    if readonly:
        c = sqlite3.connect(f"file:{DB}?mode=ro", uri=True, timeout=120)
        c.row_factory = sqlite3.Row
        return c
    c = sqlite3.connect(DB, timeout=120)
    c.row_factory = sqlite3.Row
    c.executescript("""
    CREATE TABLE IF NOT EXISTS windows (start REAL PRIMARY KEY, n INTEGER, done_at REAL);
    CREATE TABLE IF NOT EXISTS markets (id TEXT PRIMARY KEY, event_id TEXT, category TEXT, end_ts REAL, closed_ts REAL,
      token0 TEXT, pay0 REAL, pay1 REAL, fee_rate REAL, volume REAL, question TEXT);
    CREATE TABLE IF NOT EXISTS skipped (id TEXT PRIMARY KEY, why TEXT);
    CREATE TABLE IF NOT EXISTS hist (market_id TEXT PRIMARY KEY, status TEXT, points TEXT, fetched_at REAL);""")
    if "start_ts" not in [r[1] for r in c.execute("PRAGMA table_info(markets)")]:
        c.execute("ALTER TABLE markets ADD COLUMN start_ts REAL")   # rows listed before this column stay NULL
    return c


def zulu(t: float) -> str:
    return datetime.fromtimestamp(t, timezone.utc).strftime("%Y-%m-%dT%H:%M:%SZ")


def category(tags, cats: dict) -> str:
    slugs = {t.get("slug") for t in tags or []}
    for name, wanted in cats.items():
        if slugs & set(wanted):
            return name
    return "other"


def parse(m: dict, f) -> tuple[dict | None, str]:
    """The stored row of a market in the universe, or None and why it is out (protocol, Check A: Data)."""
    try:
        outcomes, prices, tokens = (json.loads(m.get(k) or "[]") for k in ("outcomes", "outcomePrices", "clobTokenIds"))
        pay = tuple(float(x) for x in prices)
    except (json.JSONDecodeError, TypeError, ValueError):
        return None, "unparseable outcomes/prices/tokens"
    if len(outcomes) != 2 or len(pay) != 2 or len(tokens) != 2:
        return None, "not binary"
    if pay not in CLEAN:
        return None, "unclean outcomePrices"
    if m.get("umaResolutionStatus") != "resolved":
        return None, f"umaResolutionStatus={m.get('umaResolutionStatus')}"
    end, closed = pm.ts(m.get("endDate")), pm.ts(m.get("closedTime"))
    if not end or not closed:
        return None, "missing endDate or closedTime"
    fee = float((m.get("feeSchedule") or {}).get("rate") or 0) if m.get("feesEnabled") else 0.0
    ev = (m.get("events") or [{}])[0]
    starts = [t for t in (pm.ts(m.get("startDate")), pm.ts(m.get("createdAt"))) if t]
    return {"id": str(m["id"]), "event_id": str(ev.get("id") or "m" + str(m["id"])),
            "category": category(m.get("tags"), f.categories), "end_ts": end, "closed_ts": closed,
            "token0": tokens[0], "pay0": pay[0], "pay1": pay[1], "fee_rate": fee,
            "volume": float(m.get("volumeNum") or 0), "question": m.get("question") or "",
            "start_ts": min(starts) if starts else None}, ""


def pages(params: dict):
    """Gamma /markets pages; past offset 2,000 (HTTP 422) it restarts on the keyset endpoint (polymarket.md #14)."""
    off = 0
    while off <= 2000:
        page = pm.get(pm.GAMMA + "/markets", offset=off, **params)
        yield page
        if len(page) < 100:
            return
        off += len(page)
    cursor = None
    while True:
        got = pm.get(pm.GAMMA + "/markets/keyset", **params, **({"after_cursor": cursor} if cursor else {}))
        yield got.get("markets") or []
        cursor = got.get("next_cursor")
        if not got.get("markets") or not cursor:
            return


def list_markets(c: sqlite3.Connection, f) -> None:
    """Resolved markets by day of endDate; a finished day is never listed again."""
    t, stop = pm.ts(f.dev_from), pm.ts(f.holdout_to)
    while t < stop:
        hi = min(t + DAY, stop)
        if not c.execute("SELECT 1 FROM windows WHERE start=? AND done_at IS NOT NULL", (t,)).fetchone():
            n = 0
            for page in pages({"closed": "true", "include_tag": "true", "limit": 100, "end_date_min": zulu(t),
                               "end_date_max": zulu(hi), "volume_num_min": int(f.min_volume_usd)}):
                for m in page:
                    row, why = parse(m, f)
                    if row:
                        c.execute("INSERT OR IGNORE INTO markets (id, event_id, category, end_ts, closed_ts, token0, pay0,"
                                  " pay1, fee_rate, volume, question, start_ts) VALUES (:id,:event_id,:category,:end_ts,"
                                  ":closed_ts,:token0,:pay0,:pay1,:fee_rate,:volume,:question,:start_ts)", row)
                    else:
                        c.execute("INSERT OR IGNORE INTO skipped VALUES (?,?)", (str(m.get("id")), why))
                n += len(page)
            c.execute("INSERT OR REPLACE INTO windows VALUES (?,?,?)", (t, n, time.time()))
            c.commit()
            print(f"listed endDate day {zulu(t)[:10]}: {n} markets", flush=True)
        t = hi


def fetch_history(c: sqlite3.Connection, f) -> None:
    """Hourly mids covering every entry time; failures are recorded and retried by the next run."""
    hmax, hmin = max(f.horizons_days) * DAY, min(f.horizons_days) * DAY
    # Only markets that were open at the earliest entry time can yield a bet; the primary category goes first.
    todo = [dict(r) for r in c.execute(
        """SELECT m.* FROM markets m LEFT JOIN hist h ON h.market_id = m.id
           WHERE (h.market_id IS NULL OR h.status LIKE 'error%') AND m.closed_ts > m.end_ts - ?
             AND (m.start_ts IS NULL OR m.start_ts < m.end_ts - ?)
           ORDER BY m.category != ?, m.category = 'sports', m.category = 'crypto'""", (hmin, hmin, f.primary_category))]
    print(f"price histories to fetch: {len(todo)}", flush=True)

    def one(m):
        got = pm.get(pm.CLOB + "/prices-history", market=m["token0"], fidelity=60,
                     startTs=int(m["end_ts"] - hmax - f.stale_hours * 3600), endTs=int(m["end_ts"] - hmin))
        return sorted([int(p["t"]), float(p["p"])] for p in got.get("history", []))

    done = 0
    with ThreadPoolExecutor(f.workers) as ex:
        futures = {ex.submit(one, m): m["id"] for m in todo}
        for fut in as_completed(futures):
            try:
                pts = fut.result()
                status = "ok" if pts else "empty"
            except Exception as e:  # one market's permanent error must not stop the others; recorded, retried later
                pts, status = [], f"error: {e!r}"[:300]
            c.execute("INSERT OR REPLACE INTO hist VALUES (?,?,?,?)", (futures[fut], status, json.dumps(pts), time.time()))
            done += 1
            if done % 1000 == 0:
                c.commit()
                print(f"  {done}/{len(todo)} histories", flush=True)
    c.commit()


def ret(pay: float, q: float, rate: float) -> float:
    """Return per dollar of buying at q with the taker fee rate*q*(1-q) per share, held to resolution."""
    return pay / (q * (1 + rate * (1 - q))) - 1


def bets(c: sqlite3.Connection, f, lo: float, hi: float, cats: list[str]) -> list[dict]:
    out = []
    only = [] if "all" in cats else cats
    rows = c.execute("SELECT m.*, h.points FROM markets m JOIN hist h ON h.market_id = m.id "
                     "WHERE h.status = 'ok' AND m.end_ts >= ? AND m.end_ts < ?"
                     + (f" AND m.category IN ({','.join('?' * len(only))})" if only else ""), (lo, hi, *only))
    for m in rows:
        pts = json.loads(m["points"])
        times = [p[0] for p in pts]
        week = "%d-%02d" % datetime.fromtimestamp(m["end_ts"], timezone.utc).isocalendar()[:2]
        for h in f.horizons_days:
            entry = m["end_ts"] - h * DAY
            i = bisect.bisect_right(times, entry) - 1
            if m["closed_ts"] <= entry or i < 0 or entry - times[i] > f.stale_hours * 3600:
                continue
            p = pts[i][1]
            side = 0 if p >= 0.5 else 1
            fav = p if side == 0 else 1 - p
            if not f.fav_min <= fav < f.fav_max:
                continue
            pays = (m["pay0"], m["pay1"])
            coin = int(hashlib.sha256(f"{m['id']}:{h}".encode()).hexdigest(), 16) & 1   # placebo side, reproducible
            p_side, p_price = (side, fav) if coin else (1 - side, 1 - fav)
            out.append({"id": m["id"], "h": h, "cat": m["category"], "event": m["event_id"], "week": week,
                        "fav": fav, "pay": pays[side], "fee": m["fee_rate"], "entry": entry, "closed": m["closed_ts"],
                        "r1": ret(pays[side], fav + f.cost_primary, m["fee_rate"]),
                        "r2": ret(pays[side], fav + f.cost_stress, m["fee_rate"]),
                        "rp": ret(pays[p_side], p_price + f.cost_primary, m["fee_rate"])})
    return out


def stat(bs: list[dict], key: str) -> dict | None:
    """Mean return per dollar; SE clustered by event and by week of endDate, the larger one counts."""
    n = len(bs)
    if n < 2:
        return None
    xs = [b[key] for b in bs]
    mean = sum(xs) / n

    def se(cluster: str) -> float:
        g = defaultdict(float)
        for b, x in zip(bs, xs):
            g[b[cluster]] += x - mean
        k = len(g)
        return math.sqrt(k / (k - 1) * sum(v * v for v in g.values())) / n if k > 1 else math.inf

    s = max(se("event"), se("week"))
    return {"n": n, "events": len({b["event"] for b in bs}), "mean": mean, "se": s, "t": mean / s if s else 0.0}


def cell(bs: list[dict], h: int, cat: str) -> list[dict]:
    return [b for b in bs if b["h"] == h and (cat == "all" or b["cat"] == cat)]


def bank(bs: list[dict], f) -> dict:
    """$25 on every qualifying bet in entry order while cash lasts; cash comes back at closedTime."""
    cash, open_, taken = f.bank_usd, [], 0
    for b in sorted(bs, key=lambda b: b["entry"]):
        while open_ and open_[0][0] <= b["entry"]:
            cash += heapq.heappop(open_)[1]
        if cash < f.stake_usd:
            continue
        cash -= f.stake_usd
        heapq.heappush(open_, (b["closed"], f.stake_usd * (1 + b["r1"])))
        taken += 1
    while open_:
        cash += heapq.heappop(open_)[1]
    if not bs:
        return {"taken": 0, "monthly": 0.0, "days": 0.0, "final": f.bank_usd}
    days = max(1.0, (max(b["closed"] for b in bs) - min(b["entry"] for b in bs)) / DAY)
    return {"taken": taken, "days": days, "final": cash, "monthly": (cash / f.bank_usd) ** (30 / days) - 1}


def row(label: str, s: dict | None, s2: dict | None, sp: dict | None, bs: list[dict]) -> str:
    if not s:
        return f"| {label} | <2 bets | | | | | |"
    win = sum(b["pay"] for b in bs) / len(bs)
    price = sum(b["fav"] for b in bs) / len(bs)
    return (f"| {label} | {s['n']} / {s['events']} | {s['mean']:+.2%} (t {s['t']:+.2f}) | {s2['mean']:+.2%} | "
            f"{sp['mean']:+.2%} (t {sp['t']:+.2f}) | {win:.3f} vs {price:.3f} |")


HEADER = ("| cell | bets / events | mean @1c (t) | mean @2c | coin-flip placebo @1c (t) | payout vs price |\n"
          "|---|---|---|---|---|---|")


def pending(c: sqlite3.Connection, f) -> dict:
    """Markets per category still missing their price history."""
    hmin = min(f.horizons_days) * DAY
    return dict(c.execute(
        """SELECT m.category, COUNT(*) FROM markets m LEFT JOIN hist h ON h.market_id = m.id
           WHERE (h.market_id IS NULL OR h.status LIKE 'error%') AND m.closed_ts > m.end_ts - ?
             AND (m.start_ts IS NULL OR m.start_ts < m.end_ts - ?) GROUP BY m.category""", (hmin, hmin)).fetchall())


def require_complete(c: sqlite3.Connection, f, cats: list[str]) -> None:
    left = pending(c, f)
    need = left if "all" in cats else {k: v for k, v in left.items() if k in cats}
    if need:
        raise SystemExit(f"refused: price histories still missing {need}; finish `fetch` first")


def load(path: Path) -> dict:
    return json.loads(path.read_text()) if path.exists() else {}


def append_md(path: Path, text: str) -> None:
    path.write_text((path.read_text() + "\n" if path.exists() else "") + text + "\n")


def analyze_dev(c: sqlite3.Connection, f, cats: list[str], rerun: str | None) -> None:
    require_complete(c, f, cats)
    dev, hold = load(DEV.with_suffix(".json")), load(HOLDOUT.with_suffix(".json"))
    keys = [f"{cat}:{h}" for h in f.horizons_days for cat in cats]
    looked = [k for k in keys if k in hold.get("results", {})]
    if looked and not rerun:
        raise SystemExit(f"refused: the hold-out of {looked} was already looked at; a rerun needs --rerun-after-bugfix")
    bs = bets(c, f, pm.ts(f.dev_from), pm.ts(f.holdout_from), cats)
    luck = math.sqrt(2 * math.log(f.secondary_cells))
    primary = f"{f.primary_category}:{f.primary_horizon_days}"
    decisions, lines = dev.get("decisions", {}), [HEADER]
    for h in f.horizons_days:
        for cat in cats:
            key = f"{cat}:{h}"
            sel = cell(bs, h, cat)
            s, s2, sp = stat(sel, "r1"), stat(sel, "r2"), stat(sel, "rp")
            lines.append(row(f"**{cat} {h}d** (primary)" if key == primary else f"{cat} {h}d", s, s2, sp, sel))
            bar_t = f.min_dev_t if key == primary else luck
            decisions[key] = {"primary": key == primary, "placebo_t": sp and sp["t"],
                              "dev_pass": bool(s and s["mean"] >= f.min_dev_mean and s["t"] >= bar_t and s2["mean"] > 0),
                              "mean1": s and s["mean"], "t": s and s["t"], "mean2": s2 and s2["mean"],
                              "n": s and s["n"], "events": s and s["events"]}
    placebo_ok = dev.get("placebo_ok")
    if primary in keys:
        pt = decisions[primary]["placebo_t"]
        placebo_ok = pt is not None and pt < f.placebo_max_t
    to_check = sorted(k for k, d in decisions.items() if d["dev_pass"] or d["primary"])
    out = [f"## Development, {', '.join(cats)} ({f.dev_from[:10]} to {f.holdout_from[:10]}), written {pm.iso(time.time())}",
           "", *([f"**Rerun after a bug fix:** {rerun}", ""] if rerun else []),
           f"Bets in these categories: {len(bs)} across horizons. Secondary luck bar: t >= {luck:.2f}.", "", *lines, ""]
    if primary in keys:
        d = decisions[primary]
        out += [f"- Primary ({primary}) bar 1: {'PASS' if d['dev_pass'] else 'FAIL'} (needs mean >= {f.min_dev_mean:.0%} "
                f"@1c, t >= {f.min_dev_t}, mean @2c > 0).",
                f"- Machinery (coin-flip placebo t < {f.placebo_max_t} on the primary cell): {'OK' if placebo_ok else 'VOID'}."]
    out.append(f"- Cells whose hold-out will be looked at once: {', '.join(k for k in to_check if k in keys) or 'none'}.")
    pm.RESULTS.mkdir(exist_ok=True)
    append_md(DEV.with_suffix(".md"), "\n".join(out))
    DEV.with_suffix(".json").write_text(json.dumps({"decisions": decisions, "placebo_ok": placebo_ok,
                                                    "to_check": to_check, "written": time.time()}, indent=1))
    print("\n".join(out))


def analyze_holdout(c: sqlite3.Connection, f, cats: list[str], rerun: str | None) -> None:
    dev, hold = load(DEV.with_suffix(".json")), load(HOLDOUT.with_suffix(".json"))
    keys = [f"{cat}:{h}" for h in f.horizons_days for cat in cats]
    missing = [k for k in keys if k not in dev.get("decisions", {})]
    if missing:
        raise SystemExit(f"refused: write the development results first (analyze --part dev) for {missing}")
    todo = [k for k in dev["to_check"] if k in keys]
    again = [k for k in todo if k in hold.get("results", {})]
    if again and not rerun:
        raise SystemExit(f"refused: the hold-out of {again} was already looked at once (protocol); a rerun after a "
                         "bug fix needs --rerun-after-bugfix 'what was fixed'")
    require_complete(c, f, cats)
    bs = bets(c, f, pm.ts(f.holdout_from), pm.ts(f.holdout_to), cats)
    results, lines = hold.get("results", {}), [HEADER]
    for key in todo:
        cat, h = key.split(":")
        sel = cell(bs, int(h), cat)
        s, s2, sp = stat(sel, "r1"), stat(sel, "r2"), stat(sel, "rp")
        b = bank(sel, f)
        lines.append(row(f"{cat} {h}d", s, s2, sp, sel))
        lines.append(f"| bank: {b['taken']} bets of ${f.stake_usd:.0f} over {b['days']:.0f} days -> ${b['final']:,.2f}, "
                     f"{b['monthly']:+.2%}/month | | | | | |")
        results[key] = {"dev_pass": dev["decisions"][key]["dev_pass"], "bank": b, "n": s and s["n"],
                        "hold_pass": bool(s and s["mean"] > 0 and s["t"] >= f.min_holdout_t),
                        "money_pass": b["monthly"] >= f.target_monthly, "mean1": s and s["mean"], "t": s and s["t"],
                        "events": s and s["events"], "mean2": s2 and s2["mean"]}
    primary = f"{f.primary_category}:{f.primary_horizon_days}"
    verdict = hold.get("verdict")
    out = [f"## Hold-out, {', '.join(cats)} ({f.holdout_from[:10]} to {f.holdout_to[:10]}), written {pm.iso(time.time())}",
           "", *([f"**Rerun after a bug fix:** {rerun}", ""] if rerun else [])]
    out += [*lines, ""] if todo else ["No cell in these categories passed development, so there was nothing to look at.", ""]
    if primary in todo:
        p = results[primary]
        verdict = p["dev_pass"] and p["hold_pass"] and p["money_pass"] and bool(dev["placebo_ok"])
        out += [f"- Primary bars: dev {'PASS' if p['dev_pass'] else 'FAIL'}, hold-out {'PASS' if p['hold_pass'] else 'FAIL'}, "
                f"money {'PASS' if p['money_pass'] else 'FAIL'}, machinery {'OK' if dev['placebo_ok'] else 'VOID'}.",
                f"- **Verdict: {'YES, the bias paid in history (a forward paper test comes next)' if verdict else 'NO'}.**"]
    for key in todo:
        if key != primary:
            r = results[key]
            out.append(f"- Secondary {key}: hold-out {'PASS' if r['hold_pass'] else 'FAIL'}, "
                       f"money {'PASS' if r['money_pass'] else 'FAIL'}.")
    append_md(HOLDOUT.with_suffix(".md"), "\n".join(out))
    HOLDOUT.with_suffix(".json").write_text(json.dumps({"results": results, "verdict": verdict, "primary": primary,
                                                        "written": time.time()}, indent=1))
    print("\n".join(out))


def report(cfg, dry_run: bool) -> None:
    f = cfg.favourites
    dev, hold = load(DEV.with_suffix(".json")), load(HOLDOUT.with_suffix(".json"))
    k = f"{f.primary_category}:{f.primary_horizon_days}"
    if k not in hold.get("results", {}):
        raise SystemExit("nothing to report: the primary cell's hold-out has not been looked at")
    d, p = dev["decisions"][k], hold["results"][k]
    pct = lambda x: "—" if x is None else f"{x:+.1%}"
    waiting = [cat for cat in CATS if not all(f"{cat}:{h}" in dev["decisions"] for h in f.horizons_days)]
    tried = [x for x in dev["to_check"] if x != k]
    confirmed = [x for x in tried if x in hold["results"] and hold["results"][x]["hold_pass"]
                 and hold["results"][x]["money_pass"]]
    body = "\n".join([
        f"Проверка А: фавориты на Polymarket. Главная гипотеза: "
        f"{'ДА, перекос платил в истории' if hold['verdict'] else 'НЕТ'}.",
        f"Гипотеза: политика, покупка фаворита (цена {f.fav_min:.0%}–{f.fav_max:.0%}) за "
        f"{f.primary_horizon_days} дня до конца рынка.",
        f"Январь 2025 – июль 2026: {d['n'] or 0} ставок, {pct(d['mean1'])} на доллар при издержках 1¢ "
        f"(t {d['t'] or 0:.1f}), {pct(d['mean2'])} при 2¢. Нужно было ≥ +1% и t ≥ 2.",
        f"Август – ноябрь 2026 (отложено): {p['n'] or 0} ставок, {pct(p['mean1'])} (t {p['t'] or 0:.1f}).",
        f"Банк $1000 по $25: {p['bank']['monthly']:+.1%} в месяц (нужно +5%).",
        f"Монетка-плацебо: {'в норме' if dev['placebo_ok'] else 'подозрительно в плюсе, прогон недействителен'}.",
        f"Другие ячейки, прошедшие планку удачи: {', '.join(tried) if tried else 'нет'}"
        + (f"; подтвердились на отложенных: {', '.join(confirmed)}" if confirmed else "") + ".",
        *([f"Ещё считаются: {', '.join(waiting)}."] if waiting else []),
        "Подробно: research/results/favourites-*.md"])
    pm.ntfy(cfg, "[WARN] Check A: void" if not dev["placebo_ok"] else "Check A: favourites", body,
            prio=4 if not dev["placebo_ok"] else 3, dry_run=dry_run)


def main() -> None:
    ap = argparse.ArgumentParser(description=__doc__, formatter_class=argparse.RawDescriptionHelpFormatter)
    sub = ap.add_subparsers(dest="cmd", required=True)
    sub.add_parser("fetch")
    a = sub.add_parser("analyze")
    a.add_argument("--part", choices=["dev", "holdout"], required=True)
    a.add_argument("--cats", default=",".join(CATS), help="comma-separated subset of " + ",".join(CATS))
    a.add_argument("--rerun-after-bugfix", metavar="WHAT_WAS_FIXED")
    r = sub.add_parser("report")
    r.add_argument("--dry-run", action="store_true")
    args = ap.parse_args()
    cfg = pm.load_config()
    cats = [x.strip() for x in getattr(args, "cats", "").split(",") if x.strip()]
    if args.cmd == "analyze" and (not cats or set(cats) - set(CATS)):
        raise SystemExit(f"--cats must be a comma-separated subset of {','.join(CATS)}")
    if args.cmd == "report" and not args.dry_run:
        pm.topic(cfg)  # fail now, not after the work, if the phone channel is missing
    c = db(readonly=args.cmd != "fetch")
    if args.cmd == "fetch":
        print(f"=== fetch start {pm.iso(time.time())}", flush=True)
        list_markets(c, cfg.favourites)
        fetch_history(c, cfg.favourites)
        n = c.execute("SELECT status, COUNT(*) n FROM hist GROUP BY status ORDER BY n DESC").fetchall()
        print(f"=== fetch done {pm.iso(time.time())}: markets {c.execute('SELECT COUNT(*) FROM markets').fetchone()[0]}, "
              f"skipped {c.execute('SELECT COUNT(*) FROM skipped').fetchone()[0]}, histories "
              + ", ".join(f"{r['status'][:40]} {r['n']}" for r in n), flush=True)
    elif args.cmd == "analyze" and args.part == "dev":
        analyze_dev(c, cfg.favourites, cats, args.rerun_after_bugfix)
    elif args.cmd == "analyze":
        analyze_holdout(c, cfg.favourites, cats, args.rerun_after_bugfix)
    else:
        report(cfg, args.dry_run)


if __name__ == "__main__":
    main()
