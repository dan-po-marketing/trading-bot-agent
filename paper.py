#!/usr/bin/env python3
"""Honest paper ledger for the autonomous agent. The agent decides; this file prices, charges and settles.
Keyless public data only: Binance USD-M perps (fapi) and Polymarket (gamma). Nothing is ever sent to a venue.

  paper.py quote binance BTCUSDT            | paper.py quote polymarket <market_id>
  paper.py open binance BTCUSDT long 200 --stop 0.05 --target 0.10 --days 14 --idea E1 --why "..." --expect "..."
  paper.py open polymarket <market_id> yes 50 --idea E1 --why "..." --expect "..."
  paper.py close <position_id> --why "..."
  paper.py mark          # settle stops/targets/expiries/resolutions, then print the account
  paper.py report        # account summary (no settling), with each idea's own line
  paper.py fetch 'https://fapi.binance.com/fapi/v1/klines?symbol=BTCUSDT&interval=1d&limit=30'   # allowlisted public APIs
  paper.py questions 'election'                       # Polymarket questions WITHOUT prices (forecast blind)
  paper.py forecast polymarket <id> 0.62 --by 2026-11-03T00:00Z --idea E1 --why "..."   # p = P(YES); append-only
  paper.py forecast binance SOLUSDT 0.40 --by 2026-10-28T12:00Z --idea E1 --why "..."   # p = P(price higher at --by)
  paper.py score         # score due forecasts; your Brier vs the market's, and skill slope (share of your gap that came true)
--idea must name an active idea in state/experiment.json (GOAL.md: register an idea before its first forecast or position).
"""
from __future__ import annotations

import argparse
import json
import sqlite3
import ssl
import sys
import time
import urllib.parse
import urllib.request
from datetime import datetime, timezone
from pathlib import Path

import certifi

HERE = Path(__file__).resolve().parent
DB = HERE / "ledger.sqlite3"
EXPERIMENT = HERE / "state" / "experiment.json"
BANK = 1000.0
FEE = 0.0005      # Binance USD-M taker fee per side at the base VIP 0 tier; fills at the live best bid/ask
MAX_LEV = 20      # conservative: Binance allows more on majors, but less on many alts at higher size
# Polymarket: fills at the live best ask (buy) / best bid (sell); taker fee per share = rate * x * (1 - x),
# with rate from the market's own feeSchedule when feesEnabled (docs.polymarket.com/trading/fees).
CTX = ssl.create_default_context(cafile=certifi.where())
MIN = 60_000
FETCH_HOSTS = {"fapi.binance.com", "api.binance.com", "data-api.binance.vision", "www.binance.com",
               "gamma-api.polymarket.com", "clob.polymarket.com", "data-api.polymarket.com",
               "www.deribit.com", "api.coingecko.com", "api.llama.fi", "stablecoins.llama.fi"}


def get(url: str, **params):
    q = f"{url}?{urllib.parse.urlencode(params)}" if params else url
    for attempt in range(3):
        try:
            req = urllib.request.Request(q, headers={"User-Agent": "paper-agent/1"})
            with urllib.request.urlopen(req, timeout=30, context=CTX) as r:
                return json.loads(r.read())
        except urllib.error.HTTPError as e:
            if e.code < 500 and e.code != 429:
                raise SystemExit(f"{e.code} from {q}: {e.read()[:200]!r}")
        except OSError:
            pass
        time.sleep(2 * 2 ** attempt)
    raise SystemExit(f"network failure: {q}")


def now_ms() -> int:
    return int(time.time() * 1000)


def iso(ms) -> str:
    return datetime.fromtimestamp(ms / 1000, timezone.utc).strftime("%Y-%m-%d %H:%M UTC") if ms else "-"


def db() -> sqlite3.Connection:
    c = sqlite3.connect(DB)
    c.row_factory = sqlite3.Row
    c.executescript("""
    CREATE TABLE IF NOT EXISTS pos (id INTEGER PRIMARY KEY, venue TEXT, instrument TEXT, side TEXT, usd REAL,
      qty REAL, entry REAL, opened_ms INTEGER, stop REAL, target REAL, expiry_ms INTEGER, why TEXT, expect TEXT,
      status TEXT DEFAULT 'OPEN', exit REAL, closed_ms INTEGER, pnl REAL, close_why TEXT, checked_ms INTEGER);""")
    c.execute("""CREATE TABLE IF NOT EXISTS fc (id INTEGER PRIMARY KEY, logged_ms INTEGER, venue TEXT, instrument TEXT,
      p REAL, by_ms INTEGER, why TEXT, market_p REAL, ref_price REAL, outcome REAL, scored_ms INTEGER)""")
    if "lev" not in [r[1] for r in c.execute("PRAGMA table_info(pos)")]:
        c.execute("ALTER TABLE pos ADD COLUMN lev REAL DEFAULT 1")
    for table in ("pos", "fc"):  # which registered idea each position and forecast belongs to (GOAL: several ideas)
        if "idea" not in [r[1] for r in c.execute(f"PRAGMA table_info({table})")]:
            c.execute(f"ALTER TABLE {table} ADD COLUMN idea TEXT")
    return c


def active_idea(idea: str) -> str:
    """The idea must be registered in state/experiment.json, active, and started, before anything is logged under it."""
    try:
        doc = json.loads(EXPERIMENT.read_text())
    except OSError:
        raise SystemExit(f"refused: state/{EXPERIMENT.name} is missing; register the idea there first (GOAL.md)")
    except json.JSONDecodeError as e:
        raise SystemExit(f"refused: state/{EXPERIMENT.name} is not valid JSON ({e}); fix it first")
    ideas = doc.get("ideas") if isinstance(doc, dict) else None
    if not isinstance(ideas, list):
        raise SystemExit(f'refused: state/{EXPERIMENT.name} needs {{"ideas": [...]}} (GOAL.md)')
    for e in ideas:
        if isinstance(e, dict) and str(e.get("id")) == idea:
            start = str(e.get("start") or "")
            try:
                started = datetime.fromisoformat(start.replace("Z", "+00:00"))
                started = started if started.tzinfo else started.replace(tzinfo=timezone.utc)
            except ValueError:
                raise SystemExit(f"refused: idea {idea} has no valid start in {EXPERIMENT.name}")
            if e.get("status", "active") != "active":
                raise SystemExit(f"refused: idea {idea} is {e.get('status')}, not active")
            if started > datetime.now(timezone.utc):
                raise SystemExit(f"refused: idea {idea} starts at {start}")
            return idea
    raise SystemExit(f"refused: no idea {idea!r} in state/{EXPERIMENT.name}; register it there first (GOAL.md)")


# ---------------------------------------------------------------- prices

def pm_fee_rate(m) -> float:
    return float((m.get("feeSchedule") or {}).get("rate") or 0.0) if m.get("feesEnabled") else 0.0


FAPI, SPOT = "https://fapi.binance.com/fapi/v1", "https://data-api.binance.vision/api/v3"
_MODE = []


def bmode() -> str:
    """'fapi' normally; 'spot' where Binance blocks this IP (HTTP 451, e.g. US cloud runners): then perps are
    priced from the public spot mirror and funding is unavailable (reported on close)."""
    if not _MODE:
        try:
            urllib.request.urlopen(FAPI + "/ping", timeout=15, context=CTX)
            _MODE.append("fapi")
        except urllib.error.HTTPError as e:
            _MODE.append("spot" if e.code == 451 else "fapi")
        except OSError:
            _MODE.append("fapi")
    return _MODE[0]


def binance_book(sym):
    b = get((FAPI if bmode() == "fapi" else SPOT) + "/ticker/bookTicker", symbol=sym)
    return float(b["bidPrice"]), float(b["askPrice"])


def pm_market(mid):
    m = get(f"https://gamma-api.polymarket.com/markets/{mid}")
    return m


def pm_prices(m, side):
    """(buy price, sell price) for the YES or NO share."""
    bid, ask = float(m.get("bestBid") or 0), float(m.get("bestAsk") or 1)
    return (ask, bid) if side == "yes" else (1 - bid, 1 - ask)


def quote(venue, inst):
    if venue == "binance":
        bid, ask = binance_book(inst)
        return {"bid": bid, "ask": ask}
    m = pm_market(inst)
    return {"question": m.get("question"), "end": m.get("endDate"), "yes_bid": m.get("bestBid"), "yes_ask": m.get("bestAsk"),
            "fees": bool(m.get("feesEnabled")), "closed": m.get("closed"), "outcomePrices": m.get("outcomePrices")}


# ---------------------------------------------------------------- account

def committed(p) -> float:
    """Cash a real account would tie up: the whole stake on Polymarket, the margin on a perp."""
    return p["usd"] if p["venue"] == "polymarket" else p["usd"] / (p["lev"] or 1)


def equity(c) -> tuple[float, float, float]:
    """(equity, realized, free cash) with open positions marked at a sellable price."""
    realized = sum(r["pnl"] for r in c.execute("SELECT pnl FROM pos WHERE status!='OPEN'"))
    unreal, tied = 0.0, 0.0
    for p in c.execute("SELECT * FROM pos WHERE status='OPEN'"):
        unreal += mark_value(p) - p["usd"]
        tied += committed(p)
    return BANK + realized + unreal, realized, BANK + realized - tied


def mark_value(p) -> float:
    if p["venue"] == "binance":
        bid, ask = binance_book(p["instrument"])
        px = bid if p["side"] == "long" else ask
        gross = p["usd"] * (px / p["entry"] - 1) * (1 if p["side"] == "long" else -1)
        return p["usd"] + max(gross - 2 * p["usd"] * FEE, -p["usd"] / (p["lev"] or 1))
    m = pm_market(p["instrument"])
    if m.get("closed") and m.get("outcomePrices"):
        yes = float(json.loads(m["outcomePrices"])[0])
        return p["qty"] * (yes if p["side"] == "yes" else 1 - yes)
    _, sell = pm_prices(m, p["side"])
    return p["qty"] * (sell - pm_fee_rate(m) * sell * (1 - sell))


def cmd_open(c, a):
    idea = active_idea(a.idea)
    eq, _, cash = equity(c)
    lev = a.lev if a.venue == "binance" else 1
    if not 1 <= lev <= MAX_LEV:
        raise SystemExit(f"refused: leverage must be 1-{MAX_LEV}")
    if a.usd / lev > cash:
        raise SystemExit(f"refused: needs ${a.usd / lev:.2f} of free cash, only ${cash:.2f} available")
    t = now_ms()
    if a.venue == "binance":
        bid, ask = binance_book(a.inst)
        entry = ask if a.side == "long" else bid
        qty = a.usd / entry
        stop = a.stop and (entry * (1 - a.stop) if a.side == "long" else entry * (1 + a.stop))
        target = a.target and (entry * (1 + a.target) if a.side == "long" else entry * (1 - a.target))
        usd = a.usd
    else:
        m = pm_market(a.inst)
        if m.get("closed") or not m.get("active"):
            raise SystemExit("refused: market not open")
        entry, _ = pm_prices(m, a.side)
        per_share = entry + pm_fee_rate(m) * entry * (1 - entry)
        qty, stop, target, usd = a.usd / per_share, None, None, a.usd
    expiry = t + int(a.days * 86400_000) if a.days else None
    cur = c.execute("INSERT INTO pos (venue,instrument,side,usd,qty,entry,opened_ms,stop,target,expiry_ms,why,expect,checked_ms,lev,idea)"
                    " VALUES (?,?,?,?,?,?,?,?,?,?,?,?,?,?,?)", (a.venue, a.inst, a.side, usd, qty, entry, t, stop, target,
                                                                expiry, a.why, a.expect, t, lev, idea))
    c.commit()
    print(f"opened #{cur.lastrowid} [{idea}]: {a.venue} {a.inst} {a.side} ${usd:.0f}" + (f" ({lev:g}x, margin ${usd / lev:.2f})" if lev > 1 else "") + f" at {entry:.6g}"
          + (f", stop {stop:.6g}" if stop else "") + (f", target {target:.6g}" if target else "") + (f", expires {iso(expiry)}" if expiry else ""))


def close(c, p, px_exit, why, t=None):
    t = t or now_ms()
    if p["venue"] == "binance":
        sign = 1 if p["side"] == "long" else -1
        if bmode() == "fapi":
            fund = sum(float(f["fundingRate"]) for f in get(FAPI + "/fundingRate", symbol=p["instrument"],
                                                            startTime=p["opened_ms"], endTime=t, limit=1000))
        else:
            fund, why = 0.0, why + " (funding n/a: Binance futures blocked here, spot-priced)"
        pnl = max(p["usd"] * (sign * (px_exit / p["entry"] - 1) - 2 * FEE - sign * fund), -p["usd"] / (p["lev"] or 1))
    else:
        pnl = p["qty"] * px_exit - p["usd"]  # px_exit is net of the exit fee (or the 0/1 payout)
    c.execute("UPDATE pos SET status='CLOSED', exit=?, closed_ms=?, pnl=?, close_why=? WHERE id=?", (px_exit, t, pnl, why, p["id"]))
    c.commit()
    print(f"closed #{p['id']} {p['instrument']} {p['side']}: {why}, P&L {pnl:+.2f}")


def cmd_close(c, a):
    p = c.execute("SELECT * FROM pos WHERE id=? AND status='OPEN'", (a.id,)).fetchone()
    if not p:
        raise SystemExit("no such open position")
    if p["venue"] == "binance":
        bid, ask = binance_book(p["instrument"])
        px = bid if p["side"] == "long" else ask
    else:
        m = pm_market(p["instrument"])
        _, sell = pm_prices(m, p["side"])
        px = sell - pm_fee_rate(m) * sell * (1 - sell)
    close(c, p, px, a.why or "closed by agent")


def settle(c):
    t = now_ms()
    for p in c.execute("SELECT * FROM pos WHERE status='OPEN'").fetchall():
        if p["venue"] == "polymarket":
            m = pm_market(p["instrument"])
            if m.get("closed") and m.get("umaResolutionStatus") == "resolved":
                yes = float(json.loads(m["outcomePrices"])[0])
                close(c, p, yes if p["side"] == "yes" else 1 - yes, "market resolved")  # payout, no fee
            continue
        end = min(t, p["expiry_ms"] or t)
        cursor, hit = p["checked_ms"] or p["opened_ms"], None
        while cursor < end and not hit:
            k = get((FAPI if bmode() == "fapi" else SPOT) + "/klines", symbol=p["instrument"], interval="1m",
                    startTime=cursor, endTime=end, limit=1000)
            k = [x for x in k if int(x[6]) < t]
            if not k:
                break
            lev = p["lev"] or 1
            liq = p["entry"] * (1 - 1 / lev) if p["side"] == "long" else p["entry"] * (1 + 1 / lev)  # margin gone
            for x in k:
                op, hi, lo = float(x[1]), float(x[2]), float(x[3])
                long = p["side"] == "long"
                if lev > 1 and ((long and lo <= liq) or (not long and hi >= liq)) and \
                        not (p["stop"] and ((long and p["stop"] > liq and lo <= p["stop"] and op > p["stop"]) or
                                            (not long and p["stop"] < liq and hi >= p["stop"] and op < p["stop"]))):
                    hit = (liq, "liquidated", int(x[0]))
                    break
                stop_hit = p["stop"] and ((long and lo <= p["stop"]) or (not long and hi >= p["stop"]))
                tgt_hit = p["target"] and ((long and hi >= p["target"]) or (not long and lo <= p["target"]))
                if stop_hit:  # stop counts first inside a minute; a gap through it fills at the open
                    gap = (long and op < p["stop"]) or (not long and op > p["stop"])
                    hit = (op if gap else p["stop"], "stop", int(x[0]))
                    break
                if tgt_hit:
                    hit = (p["target"], "target", int(x[0]))
                    break
            cursor = int(k[-1][0]) + MIN
        if hit:
            close(c, p, hit[0], hit[1], hit[2])
        elif p["expiry_ms"] and t >= p["expiry_ms"]:
            bid, ask = binance_book(p["instrument"])
            close(c, p, bid if p["side"] == "long" else ask, "expired")
        else:
            c.execute("UPDATE pos SET checked_ms=? WHERE id=?", (cursor, p["id"]))
    c.commit()


def cmd_forecast(c, a):
    idea = active_idea(a.idea)
    if not 0 < a.p < 1:
        raise SystemExit("p must be strictly between 0 and 1")
    by = int(datetime.fromisoformat(a.by.replace("Z", "+00:00")).timestamp() * 1000)
    t = now_ms()
    if by <= t:
        raise SystemExit("--by must be in the future")
    cur = c.execute("INSERT INTO fc (logged_ms,venue,instrument,p,by_ms,why,idea) VALUES (?,?,?,?,?,?,?)",
                    (t, a.venue, a.inst, a.p, by, a.why, idea))
    c.commit()  # the probability is on record before any price is fetched
    if a.venue == "polymarket":
        m = pm_market(a.inst)
        mp, ref = (float(m.get("bestBid") or 0) + float(m.get("bestAsk") or 1)) / 2, None
    else:
        bid, ask = binance_book(a.inst)
        mp, ref = 0.5, (bid + ask) / 2
    c.execute("UPDATE fc SET market_p=?, ref_price=? WHERE id=?", (mp, ref, cur.lastrowid))
    c.commit()
    print(f"forecast #{cur.lastrowid} [{idea}] logged: p={a.p:.2f} by {iso(by)}; market at logging: {mp:.3f}" + (f", price {ref:.6g}" if ref else ""))


def cmd_questions(_c, a):
    rows = get("https://gamma-api.polymarket.com/markets", active="true", closed="false", limit=500,
               order="volume24hr", ascending="false")
    q = a.search.lower()
    for m in [m for m in rows if q in (m.get("question") or "").lower()][:40]:
        print(f"{m['id']} | {m.get('question')} | ends {m.get('endDate')}")


def cmd_score(c, _a=None):
    t = now_ms()
    for f in c.execute("SELECT * FROM fc WHERE outcome IS NULL").fetchall():
        o = None
        try:
            if f["venue"] == "polymarket":
                m = pm_market(f["instrument"])
                if m.get("closed") and m.get("umaResolutionStatus") == "resolved":
                    o = float(json.loads(m["outcomePrices"])[0])
            elif t >= f["by_ms"] and f["ref_price"]:
                k = get((FAPI if bmode() == "fapi" else SPOT) + "/klines", symbol=f["instrument"], interval="1m",
                        startTime=f["by_ms"], limit=1)
                if k:
                    o = 1.0 if float(k[0][1]) > f["ref_price"] else 0.0
        except SystemExit as e:  # a bad id or a dead symbol must not block scoring the rest
            print(f"  fc #{f['id']} skipped: {e}")
            continue
        if o is not None:
            c.execute("UPDATE fc SET outcome=?, scored_ms=? WHERE id=?", (o, t, f["id"]))
    c.commit()
    rows = [dict(r) for r in c.execute("SELECT * FROM fc WHERE outcome IS NOT NULL AND market_p IS NOT NULL")]
    pending = c.execute("SELECT COUNT(*) n FROM fc WHERE outcome IS NULL").fetchone()["n"]
    print(f"forecasts scored {len(rows)}, pending {pending}")
    for r in c.execute("SELECT COALESCE(idea, 'untagged') i, COUNT(*) n, SUM(outcome IS NOT NULL) s FROM fc GROUP BY i ORDER BY i"):
        print(f"  idea {r['i']}: logged {r['n']}, scored {r['s']}")
    groups = [("all", rows), ("polymarket", [r for r in rows if r["venue"] == "polymarket"]),
              ("binance", [r for r in rows if r["venue"] == "binance"])]
    groups += [(f"idea {i}", [r for r in rows if (r["idea"] or "untagged") == i])
               for i in sorted({r["idea"] or "untagged" for r in rows})]
    for label, sel in groups:
        if len(sel) < 2:
            continue
        n = len(sel)
        b_you = sum((r["p"] - r["outcome"]) ** 2 for r in sel) / n
        b_mkt = sum((r["market_p"] - r["outcome"]) ** 2 for r in sel) / n
        xs = [r["p"] - r["market_p"] for r in sel]
        ys = [r["outcome"] - r["market_p"] for r in sel]
        mx, my = sum(xs) / n, sum(ys) / n
        vx = sum((x - mx) ** 2 for x in xs) / n
        slope = sum((x - mx) * (y - my) for x, y in zip(xs, ys)) / n / vx if vx else float("nan")
        resid = [y - my - slope * (x - mx) for x, y in zip(xs, ys)] if vx else []
        se = (sum(e * e for e in resid) / max(n - 2, 1) / (n * vx)) ** 0.5 if vx else float("nan")
        print(f"  {label}: n={n} Brier you {b_you:.4f} vs market {b_mkt:.4f} | skill slope {slope:+.2f} +- {se:.2f} "
              f"(1 = your whole gap to the price comes true, 0 = none)")


def cmd_report(c, _a=None):
    eq, realized, cash = equity(c)
    first = c.execute("SELECT MIN(opened_ms) m FROM pos").fetchone()["m"]
    days = (now_ms() - first) / 86400_000 if first else 0
    closed = [dict(r) for r in c.execute("SELECT * FROM pos WHERE status='CLOSED' ORDER BY closed_ms")]
    opens = c.execute("SELECT * FROM pos WHERE status='OPEN' ORDER BY id").fetchall()
    vals = {p["id"]: mark_value(p) for p in opens}
    print(f"equity ${eq:,.2f} (start ${BANK:,.0f}, {eq / BANK - 1:+.2%}) after {days:.1f} days; realized {realized:+.2f}; "
          f"free cash ${cash:,.2f}")
    if days >= 1:
        print(f"monthly pace {((eq / BANK) ** (30 / days) - 1):+.1%} (target +5.0%)")
    print(f"closed {len(closed)}: {sum(r['pnl'] > 0 for r in closed)} won, total {sum(r['pnl'] for r in closed):+.2f}")
    by = {}
    for p in opens:
        d = by.setdefault(p["idea"] or "untagged", {"open": 0, "tied": 0.0, "marked": 0.0, "closed": 0, "won": 0, "realized": 0.0})
        d["open"] += 1; d["tied"] += committed(p); d["marked"] += vals[p["id"]] - p["usd"]
    for r in closed:
        d = by.setdefault(r["idea"] or "untagged", {"open": 0, "tied": 0.0, "marked": 0.0, "closed": 0, "won": 0, "realized": 0.0})
        d["closed"] += 1; d["won"] += r["pnl"] > 0; d["realized"] += r["pnl"]
    for i, d in sorted(by.items()):
        print(f"  idea {i}: net {d['realized'] + d['marked']:+.2f} (realized {d['realized']:+.2f}, open marked {d['marked']:+.2f});"
              f" {d['open']} open, ${d['tied']:.0f} tied up; closed {d['closed']}, {d['won']} won")
    for p in opens:
        print(f"  OPEN #{p['id']} [{p['idea'] or 'untagged'}] {p['venue']} {p['instrument']} {p['side']} ${p['usd']:.0f} @ {p['entry']:.6g} since {iso(p['opened_ms'])}"
              f" | value {vals[p['id']]:.2f} | expect: {p['expect'] or '-'}")
    for r in closed[-10:]:
        print(f"  CLOSED #{r['id']} [{r['idea'] or 'untagged'}] {r['instrument']} {r['side']} {r['close_why']}: {r['pnl']:+.2f} ({iso(r['closed_ms'])})")


def main():
    ap = argparse.ArgumentParser(description=__doc__, formatter_class=argparse.RawDescriptionHelpFormatter)
    s = ap.add_subparsers(dest="cmd", required=True)
    q = s.add_parser("quote"); q.add_argument("venue", choices=["binance", "polymarket"]); q.add_argument("inst")
    o = s.add_parser("open")
    o.add_argument("venue", choices=["binance", "polymarket"]); o.add_argument("inst")
    o.add_argument("side", choices=["long", "short", "yes", "no"]); o.add_argument("usd", type=float)
    o.add_argument("--stop", type=float); o.add_argument("--target", type=float); o.add_argument("--days", type=float)
    o.add_argument("--lev", type=float, default=1.0, help=f"perp leverage 1-{MAX_LEV} (margin = usd / lev)")
    o.add_argument("--idea", required=True, help="id of an active idea in state/experiment.json, e.g. E1")
    o.add_argument("--why", required=True); o.add_argument("--expect", required=True)
    cl = s.add_parser("close"); cl.add_argument("id", type=int); cl.add_argument("--why", default="")
    s.add_parser("mark"); s.add_parser("report")
    f = s.add_parser("fetch"); f.add_argument("url"); f.add_argument("--max-chars", type=int, default=20000)
    fc = s.add_parser("forecast"); fc.add_argument("venue", choices=["binance", "polymarket"]); fc.add_argument("inst")
    fc.add_argument("p", type=float); fc.add_argument("--by", required=True); fc.add_argument("--why", required=True)
    fc.add_argument("--idea", required=True, help="id of an active idea in state/experiment.json, e.g. E1")
    qs = s.add_parser("questions"); qs.add_argument("search")
    s.add_parser("score")
    a = ap.parse_args()
    c = db()
    if a.cmd == "quote":
        print(json.dumps(quote(a.venue, a.inst), indent=1))
    elif a.cmd == "open":
        if (a.venue == "binance") != (a.side in ("long", "short")):
            raise SystemExit("binance takes long/short, polymarket takes yes/no")
        if a.venue == "binance" and (a.days is None or a.days > 21):
            raise SystemExit("binance positions need --days <= 21")
        cmd_open(c, a)
    elif a.cmd == "close":
        cmd_close(c, a)
    elif a.cmd == "forecast":
        cmd_forecast(c, a)
    elif a.cmd == "questions":
        cmd_questions(c, a)
    elif a.cmd == "score":
        cmd_score(c)
    elif a.cmd == "fetch":
        host = urllib.parse.urlparse(a.url).hostname
        if urllib.parse.urlparse(a.url).scheme != "https" or host not in FETCH_HOSTS:
            raise SystemExit(f"refused: only https GET to {sorted(FETCH_HOSTS)}")
        print(json.dumps(get(a.url), separators=(",", ":"))[:a.max_chars])
    elif a.cmd == "mark":
        settle(c)
        cmd_report(c)
    else:
        cmd_report(c)


if __name__ == "__main__":
    main()
