#!/usr/bin/env python3
"""Check B of PROTOCOL-2026-11-18.md: is there locked-profit arbitrage on Polymarket that a slow taker could fill?

  arbscan.py scan [--dry-run]     # one scan (launchd runs it every 600 s). Once the 7-day window is over it pushes the
                                  # report and removes its launchd job; --dry-run prints the report and keeps the job.
  arbscan.py report [--dry-run]   # B1/B2 from the scans so far
  arbscan.py install | uninstall  # the launchd job (~/Library/LaunchAgents/<label>.plist)
"""
from __future__ import annotations

import argparse
import hashlib
import json
import os
import plistlib
import sqlite3
import statistics
import subprocess
import sys
import time
from collections import Counter, defaultdict
from pathlib import Path

sys.path.insert(0, str(Path(__file__).resolve().parent))
import pm  # noqa: E402

DB = pm.DATA / "arbscan.sqlite3"
DAY = 86400.0
CLEAN = {(1.0, 0.0), (0.0, 1.0), (0.5, 0.5)}
KIND_RU = {"yes_basket": "корзина ДА", "no_basket": "корзина НЕТ", "date_ladder": "лестница дат"}
# A YES basket is locked only if some listed outcome must win; negRisk promises at most one, not one
# (protocol amendment 2026-11-17), so B1/B2 count only the kinds that are locked by construction.
LOCKED = {"no_basket", "date_ladder"}


def db() -> sqlite3.Connection:
    pm.DATA.mkdir(exist_ok=True)
    c = sqlite3.connect(DB, timeout=60)
    c.row_factory = sqlite3.Row
    c.executescript("""
    CREATE TABLE IF NOT EXISTS scans (slot INTEGER PRIMARY KEY, started REAL, finished REAL, events INTEGER,
      candidates INTEGER, opps INTEGER, slept_s REAL, error TEXT);
    CREATE TABLE IF NOT EXISTS opps (slot INTEGER, key TEXT, kind TEXT, event_id TEXT, title TEXT, legs TEXT,
      n_legs INTEGER, payout REAL, end_ts REAL, best_q REAL, best_cost REAL, best_profit REAL, curve TEXT,
      PRIMARY KEY (slot, key));
    CREATE TABLE IF NOT EXISTS meta (k TEXT PRIMARY KEY, v TEXT);""")
    return c


def meta(c: sqlite3.Connection, k: str) -> str | None:
    r = c.execute("SELECT v FROM meta WHERE k=?", (k,)).fetchone()
    return r["v"] if r else None


def set_meta(c: sqlite3.Connection, k: str, v) -> None:
    c.execute("INSERT OR REPLACE INTO meta VALUES (?,?)", (k, str(v)))
    c.commit()


# ---------------------------------------------------------------- finding candidates (gamma top of book)

def active_events() -> list[dict]:
    """All open events. Offsets stop at 2,000, so page the keyset endpoint (polymarket.md #14)."""
    out, seen, cursor = [], set(), None
    while True:
        params = {"active": "true", "closed": "false", "limit": 100, **({"after_cursor": cursor} if cursor else {})}
        got = pm.get(pm.GAMMA + "/events/keyset", **params)
        page = got.get("events") or []
        fresh = [e for e in page if e.get("id") not in seen]
        if page and not fresh:
            raise RuntimeError("events keyset returned a page already seen; paging is not advancing")
        seen.update(e.get("id") for e in fresh)
        out += fresh
        cursor = got.get("next_cursor")
        if not page or not cursor:
            return out


def tradable(m: dict) -> bool:
    return bool(m.get("active") and not m.get("closed") and m.get("enableOrderBook") and m.get("acceptingOrders")
                and m.get("clobTokenIds"))


def payouts(m: dict) -> tuple | None:
    try:
        p = tuple(float(x) for x in json.loads(m.get("outcomePrices") or "[]"))
    except (json.JSONDecodeError, TypeError, ValueError):
        return None
    return p if m.get("closed") and p in CLEAN else None


def fee_rate(m: dict) -> float:
    return float((m.get("feeSchedule") or {}).get("rate") or 0) if m.get("feesEnabled") else 0.0


def num(x) -> float | None:
    return None if x in (None, "") else float(x)


def ladder(live: list[dict]) -> list[dict]:
    """The markets of one cumulative 'by <date>' series, earliest endDate first; [] if the event is not one."""
    shapes, ends = set(), []
    for m in live:
        q, g = m.get("question") or "", m.get("groupItemTitle") or ""
        if not g or g not in q or " by " not in q.lower():
            return []
        shapes.add(q.replace(g, "{}"))
        ends.append(pm.ts(m.get("endDate")))
    if len(shapes) != 1 or None in ends or len(set(ends)) != len(ends):
        return []
    return [m for _, m in sorted(zip(ends, live), key=lambda x: x[0])]


def candidates(events: list[dict], tol: float) -> list[dict]:
    """Opportunities that look locked at gamma's top of book (within tol); the CLOB books decide."""
    out = []
    for e in events:
        ms = e.get("markets") or []
        live = [m for m in ms if tradable(m)]
        if len(live) < 2:
            continue
        base = {"event": str(e.get("id")), "title": e.get("title") or ""}
        if e.get("negRisk"):
            if any((payouts(m) or (0,))[0] == 1.0 for m in ms):
                continue  # an outcome already won
            pending = [m for m in ms if not tradable(m) and payouts(m) is None]
            asks = [num(m.get("bestAsk")) for m in live]
            if not e.get("negRiskAugmented") and not pending and None not in asks and sum(asks) <= 1 + tol:
                out.append({**base, "kind": "yes_basket", "payout": 1.0,
                            "legs": [(json.loads(m["clobTokenIds"])[0], fee_rate(m), m) for m in live]})
            if sum(num(m.get("bestBid")) or 0.0 for m in live) >= 1 - tol:
                out.append({**base, "kind": "no_basket", "payout": len(live) - 1.0,
                            "legs": [(json.loads(m["clobTokenIds"])[1], fee_rate(m), m) for m in live]})
        else:
            series = ladder(live)
            for i, early in enumerate(series):
                for late in series[i + 1:]:
                    ask_late, bid_early = num(late.get("bestAsk")), num(early.get("bestBid"))
                    if ask_late is not None and bid_early is not None and ask_late <= bid_early + tol:
                        out.append({**base, "kind": "date_ladder", "payout": 1.0,
                                    "legs": [(json.loads(late["clobTokenIds"])[0], fee_rate(late), late),
                                             (json.loads(early["clobTokenIds"])[1], fee_rate(early), early)]})
    return out


# ---------------------------------------------------------------- confirming on the CLOB books

def books(token_ids: list[str]) -> dict:
    ids, out = list(dict.fromkeys(token_ids)), {}
    for i in range(0, len(ids), 50):
        for b in pm.post(pm.CLOB + "/books", [{"token_id": t} for t in ids[i:i + 50]]):
            out[b["asset_id"]] = b
    return out


def leg_cost(levels: list[tuple], q: float, rate: float) -> float | None:
    """Dollars to buy q shares walking the asks, taker fee rate*p*(1-p) per share at each level; None if too thin."""
    cost, left = 0.0, q
    for price, size in levels:
        take = min(left, size)
        cost += take * price * (1 + rate * (1 - price))
        left -= take
        if left <= 1e-9:
            return cost
    return None


def evaluate(cand: dict, bk: dict, caps: list[float]) -> dict | None:
    legs = []
    for token, rate, _m in cand["legs"]:
        b = bk.get(token)
        levels = sorted((float(x["price"]), float(x["size"])) for x in (b or {}).get("asks") or [])
        if not levels:
            return None
        legs.append((levels, rate, float(b.get("min_order_size") or 0)))
    qmin = max(l[2] for l in legs)
    qmax = min(sum(s for _, s in l[0]) for l in legs)
    if qmax <= 0 or qmax < qmin:
        return None

    def total(q):
        return sum(leg_cost(levels, q, rate) for levels, rate, _ in legs)

    def profit(q):
        return cand["payout"] * q - total(q)

    points, run = {qmin, qmax}, 0.0
    for levels, _, _ in legs:
        run = 0.0
        for _, size in levels:
            run += size
            if qmin < run < qmax:
                points.add(run)
    points = sorted(points)
    lo, hi = 0, len(points) - 1           # profit is concave in q: binary-search its peak over the kinks
    while lo < hi:
        mid = (lo + hi) // 2
        if profit(points[mid + 1]) > profit(points[mid]):
            lo = mid + 1
        else:
            hi = mid
    best = points[lo]
    if profit(best) <= 0:
        return None
    curve = []
    for cap in caps:                       # the most shares whose cost stays within each stake cap
        if total(qmin) > cap:
            curve.append([cap, 0.0, 0.0, 0.0])
            continue
        a, b = qmin, qmax
        if total(b) > cap:
            for _ in range(50):
                m = (a + b) / 2
                a, b = (m, b) if total(m) <= cap else (a, m)
        curve.append([cap, a if total(b) > cap else b, total(a if total(b) > cap else b),
                      profit(a if total(b) > cap else b)])
    return {"best_q": best, "best_cost": total(best), "best_profit": profit(best), "curve": curve}


def scan(cfg: pm.Config, dry_run: bool) -> None:
    a = cfg.arb
    t0, m0 = time.time(), time.monotonic()
    print(f"=== scan start {pm.iso(t0)} pid {os.getpid()} via {os.environ.get('XPC_SERVICE_NAME', 'shell')}", flush=True)
    c = db()
    first = meta(c, "first_start")
    if first and t0 >= float(first) + a.window_days * DAY:
        finish(c, cfg, dry_run)
        return
    slot = int(t0 // a.scan_interval_s)
    try:
        c.execute("INSERT INTO scans (slot, started) VALUES (?, ?)", (slot, t0))
        c.commit()
    except sqlite3.IntegrityError:
        print("this slot already has a scan; nothing to do", flush=True)
        return
    n_ev = n_cand = n_opp = 0
    err = None
    try:
        events = active_events()
        n_ev = len(events)
        cands = candidates(events, a.screen_tolerance)
        n_cand = len(cands)
        bk = books([leg[0] for cd in cands for leg in cd["legs"]]) if cands else {}
        caps = [a.min_stake_usd, a.report_stake_usd, a.max_stake_usd]
        for cd in cands:
            r = evaluate(cd, bk, caps)
            if not r:
                continue
            tokens = ",".join(sorted(leg[0] for leg in cd["legs"]))
            key = f"{cd['kind']}:{cd['event']}:{hashlib.sha1(tokens.encode()).hexdigest()[:16]}"
            end = max(pm.ts(leg[2].get("endDate")) or 0.0 for leg in cd["legs"])
            names = [(leg[2].get("groupItemTitle") or leg[2].get("question") or "")[:60] for leg in cd["legs"]]
            c.execute("INSERT OR REPLACE INTO opps VALUES (?,?,?,?,?,?,?,?,?,?,?,?,?)",
                      (slot, key, cd["kind"], cd["event"], cd["title"][:200], json.dumps(names), len(cd["legs"]),
                       cd["payout"], end, r["best_q"], r["best_cost"], r["best_profit"], json.dumps(r["curve"])))
            n_opp += 1
        if not first:
            set_meta(c, "first_start", t0)
    except Exception as e:  # recorded on the scan row; the next slot tries again
        err = repr(e)[:500]
    slept = (time.time() - t0) - (time.monotonic() - m0)   # macos-launchd.md #9: monotonic stops while asleep
    c.execute("UPDATE scans SET finished=?, events=?, candidates=?, opps=?, slept_s=?, error=? WHERE slot=?",
              (time.time(), n_ev, n_cand, n_opp, slept, err, slot))
    c.commit()
    print(f"=== scan end {pm.iso(time.time())}: events {n_ev}, candidates {n_cand}, locked {n_opp}, "
          f"slept {slept:.0f} s, error {err}", flush=True)


# ---------------------------------------------------------------- the report (B1, B2)

def fill(o: dict, cap: float) -> tuple[float, float]:
    """(cost, profit) of the curve point at this stake cap."""
    for cp, _q, cost, profit in json.loads(o["curve"]):
        if cp == cap:
            return cost, profit
    return 0.0, 0.0


def build_report(c: sqlite3.Connection, cfg: pm.Config) -> tuple[str, str, int]:
    a = cfg.arb
    scans = [dict(r) for r in c.execute("SELECT * FROM scans WHERE finished IS NOT NULL AND error IS NULL ORDER BY started")]
    failed = c.execute("SELECT COUNT(*) FROM scans WHERE error IS NOT NULL").fetchone()[0]
    if not scans:
        return "[WARN] Check B: no scans", "Проверка Б: ни одного успешного скана. Смотри research/data/arbscan.sqlite3", 4
    first, last = scans[0]["started"], scans[-1]["started"]
    by_slot = defaultdict(dict)
    for r in c.execute("SELECT * FROM opps"):
        by_slot[r["slot"]][r["key"]] = dict(r)

    def at_min(o):
        cost, profit = fill(o, a.min_stake_usd)
        return cost >= 0.9 * a.min_stake_usd and profit > 0

    capturable, runs, prev, current = defaultdict(list), [], None, {}
    for s in scans:
        joined = prev is not None and s["started"] - prev["started"] <= a.max_gap_minutes * 60
        here = by_slot.get(s["slot"], {})
        for key, o in here.items():
            if o["kind"] in LOCKED and joined and key in by_slot.get(prev["slot"], {}) and at_min(o) \
                    and at_min(by_slot[prev["slot"]][key]):
                capturable[s["slot"]].append(o)
        nxt = {}
        for key, o in here.items():  # runs of consecutive sightings of locked kinds, for the persistence line
            if o["kind"] in LOCKED:
                nxt[key] = (current[key][0], s["started"]) if joined and key in current else (s["started"], s["started"])
        runs += [v for k, v in current.items() if k not in nxt]
        current, prev = nxt, s
    runs += list(current.values())

    seen = {k: o for slot in by_slot.values() for k, o in slot.items()}
    b1 = {}
    for slot, os_ in capturable.items():
        for o in os_:
            cost, profit = fill(o, a.report_stake_usd)
            if cost >= 0.9 * a.report_stake_usd and profit >= a.min_profit_usd:
                b1[o["key"]] = max(profit, b1.get(o["key"], 0.0))

    cash, positions, last_taken, rates = a.bank_usd, [], {}, []
    for s in scans:
        now = s["started"]
        keep = []
        for p in positions:
            if p["release"] <= now:
                cash += p["cost"] + p["profit"]
            else:
                keep.append(p)
        positions, offers = keep, []
        for o in capturable.get(s["slot"], []):
            if now - last_taken.get(o["key"], -1e18) < a.retake_hours * 3600:
                continue
            hold = max(1 / 24, (o["end_ts"] - now) / DAY + a.settle_days)
            pick = None
            for cap in (a.min_stake_usd, a.report_stake_usd, a.max_stake_usd):
                cost, profit = fill(o, cap)
                if 0 < cost <= cash and profit > 0:
                    pick = (cost, profit)
            if pick and pick[1] / pick[0] * 30 / hold >= a.min_monthly_return:
                offers.append((pick[1] / pick[0] * 30 / hold, o, *pick, hold))
        for _r, o, cost, profit, hold in sorted(offers, key=lambda x: -x[0]):
            if cost <= cash:
                cash -= cost
                positions.append({"cost": cost, "profit": profit, "release": now + hold * DAY, "hold": hold})
                last_taken[o["key"]] = now
        rates.append((now, sum(p["profit"] / p["hold"] for p in positions) * 30 / a.bank_usd))
    late = [r for t, r in rates if t >= first + 3 * DAY]
    b2 = sum(late) / len(late) if late else None
    days = (last - first) / DAY
    expected = int(min(days, a.window_days) * DAY / a.scan_interval_s) + 1
    kinds = Counter(o["kind"] for o in seen.values())
    yes = [o for o in seen.values() if o["kind"] == "yes_basket"]
    persist = [(e - s) / 60 for s, e in runs]
    best = sorted(((p, k) for k, p in b1.items()), reverse=True)[:3]
    passed = b2 is not None and b2 >= a.min_monthly_return and days >= a.window_days - 0.5
    lines = [
        f"Проверка Б: арбитраж на Polymarket, {days:.1f} дня. Итог: {'ДА' if passed else 'НЕТ'}.",
        f"Сканов: {len(scans)} из ~{expected} (остальное: Mac спал или ошибки, ошибок {failed}).",
        f"Где все ноги стоили дешевле выплаты: {len(seen)} ("
        + ", ".join(f"{KIND_RU[k]} {n}" for k, n in kinds.items()) + ")." if seen else "Где все ноги стоили дешевле выплаты: 0.",
        *([f"Корзины ДА не засчитаны: они в плюсе, только если какой-то исход обязательно выиграет "
           f"(лучшая: ${max(o['best_profit'] for o in yes):.2f})."] if yes else []),
        f"Корзины НЕТ и лестницы дат, державшиеся два скана подряд (10+ мин) с ≥${a.min_profit_usd:.0f} "
        f"на ${a.report_stake_usd:.0f}: {len(b1)}.",
        *([f"Сколько держались: медиана {statistics.median(persist):.0f} мин." ] if persist else []),
        f"Банк $1000 с заморозкой денег до развязки: "
        + (f"{b2:+.1%} в месяц в дни 4–7" if b2 is not None else "нет данных за дни 4–7")
        + f" (нужно +{a.min_monthly_return:.0%}).",
        *[f"• {KIND_RU[seen[k]['kind']]}: {seen[k]['title'][:50]} — ${p:.2f} на ${a.report_stake_usd:.0f}, "
          f"развязка через {max(0, (seen[k]['end_ts'] - last) / DAY):.0f} дн." for p, k in best],
        "Подробно: research/data/arbscan.sqlite3"]
    warn = failed > len(scans) * 0.1 or len(scans) < expected * 0.5
    return ("[WARN] " if warn else "") + "Check B: arbitrage", "\n".join(lines), 4 if warn else 3


def finish(c: sqlite3.Connection, cfg: pm.Config, dry_run: bool) -> None:
    if not meta(c, "report_sent"):
        title, body, prio = build_report(c, cfg)
        pm.ntfy(cfg, title, body, prio, dry_run)
        if dry_run:
            return
        pm.RESULTS.mkdir(exist_ok=True)
        (pm.RESULTS / "arbscan.md").write_text(f"# {title}, written {pm.iso(time.time())}\n\n{body}\n")
        set_meta(c, "report_sent", time.time())
    if not dry_run:
        print("window over and report sent: removing the launchd job", flush=True)
        uninstall(cfg)          # last step: bootout ends this process


# ---------------------------------------------------------------- launchd

def plist_path(cfg: pm.Config) -> Path:
    return Path.home() / "Library" / "LaunchAgents" / f"{cfg.arb.label}.plist"


def install(cfg: pm.Config) -> None:
    stamp = time.strftime("%Y%m%d-%H%M%S")
    logs = Path.home() / "Library" / "Logs"   # fresh file names: launchd must create them (macos-launchd.md, exit 78)
    plist = {"Label": cfg.arb.label, "ProgramArguments": [sys.executable, str(Path(__file__).resolve()), "scan"],
             "StartInterval": cfg.arb.scan_interval_s, "RunAtLoad": True, "WorkingDirectory": str(pm.HERE),
             "StandardOutPath": str(logs / f"tradingbot-arbscan-{stamp}.log"),
             "StandardErrorPath": str(logs / f"tradingbot-arbscan-{stamp}.err.log"),
             "EnvironmentVariables": {"PYTHONUNBUFFERED": "1"}}
    path = plist_path(cfg)
    with open(path, "wb") as fh:
        plistlib.dump(plist, fh)
    r = subprocess.run(["launchctl", "bootstrap", f"gui/{os.getuid()}", str(path)], capture_output=True, text=True)
    if r.returncode:
        raise SystemExit(f"launchctl bootstrap failed ({r.returncode}): {r.stderr.strip()} — plist kept at {path}")
    print(f"installed {cfg.arb.label}: every {cfg.arb.scan_interval_s} s; logs {plist['StandardOutPath']}")


def uninstall(cfg: pm.Config) -> None:
    plist_path(cfg).unlink(missing_ok=True)
    subprocess.run(["launchctl", "bootout", f"gui/{os.getuid()}/{cfg.arb.label}"], capture_output=True, text=True)


def main() -> None:
    ap = argparse.ArgumentParser(description=__doc__, formatter_class=argparse.RawDescriptionHelpFormatter)
    sub = ap.add_subparsers(dest="cmd", required=True)
    for name in ("scan", "report"):
        sub.add_parser(name).add_argument("--dry-run", action="store_true")
    sub.add_parser("install")
    sub.add_parser("uninstall")
    args = ap.parse_args()
    cfg = pm.load_config()
    if args.cmd in ("scan", "report", "install") and not getattr(args, "dry_run", False):
        pm.topic(cfg)  # the final push needs it: fail now, not after 7 days
    if args.cmd == "scan":
        scan(cfg, args.dry_run)
    elif args.cmd == "report":
        title, body, prio = build_report(db(), cfg)
        pm.ntfy(cfg, title, body, prio, args.dry_run)
    elif args.cmd == "install":
        install(cfg)
    else:
        uninstall(cfg)


if __name__ == "__main__":
    main()
