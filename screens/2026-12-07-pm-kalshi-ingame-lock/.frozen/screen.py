"""Screen 37 (2026-12-07): locked pairs across Polymarket and Kalshi during US games. Rules: PROTOCOL.md (rules 1-12);
every number: params.json.

    --run screens 2026-12-07-pm-kalshi-ingame-lock/screen.py list      # Kalshi listing with results, matches (rule 2)
    --run screens 2026-12-07-pm-kalshi-ingame-lock/screen.py candles   # Kalshi 1-minute candles of matched events
    --run screens 2026-12-07-pm-kalshi-ingame-lock/screen.py results   # Polymarket results (Gamma + CLOB winner flags)
    --run screens 2026-12-07-pm-kalshi-ingame-lock/screen.py sim       # signals, fills, cash, P&L -> results.json

Downloads go to work/ compressed. Each download phase prints "complete" or "incomplete" and exits 0; rerun it until it
prints "complete". `sim` exits 3 while a download is incomplete."""
from __future__ import annotations

import bisect
import difflib
import gzip
import hashlib
import json
import math
import re
import statistics as st
import sys
import time
import urllib.error
from collections import Counter, defaultdict
from datetime import datetime, timezone

from lab import common as c

HERE = c.ROOT / "screens" / "2026-12-07-pm-kalshi-ingame-lock"
WORK = HERE / "work"
K = "https://api.elections.kalshi.com/trade-api/v2"
KHOST = "api.elections.kalshi.com"
GAMMA = "https://gamma-api.polymarket.com"
CLOB = "https://clob.polymarket.com"
P = json.loads((HERE / "params.json").read_text())
SER = P["series"]
EPS = float(P["float_eps"])
T_LIMIT_S = 17 * 60
MON = {m: i + 1 for i, m in enumerate("JAN FEB MAR APR MAY JUN JUL AUG SEP OCT NOV DEC".split())}
KEEP = ("ticker", "event_ticker", "yes_sub_title", "close_time", "status", "result", "settlement_value_dollars")


def ts(s) -> int:
    return int(c.parse(s).timestamp())


def wgz(path, obj) -> None:
    path.parent.mkdir(parents=True, exist_ok=True)
    tmp = path.with_suffix(path.suffix + ".tmp")
    tmp.write_bytes(gzip.compress(json.dumps(obj, separators=(",", ":")).encode()))
    tmp.replace(path)


def rgz(path):
    return json.loads(gzip.decompress(path.read_bytes()))


def rate() -> None:
    # Kalshi basic tier: 20 reads a second published (docs.kalshi.com, rate limits); its listing and candle routes drew
    # HTTP 429 above about 4 a second (LEARNINGS, 2026-11-30), so params.json kalshi_rate_per_s. Gamma and the CLOB
    # keep the caps declared in lab/common.py.
    c.set_rate(KHOST, float(P["kalshi_rate_per_s"]))


def get_retry(url: str, tries: int = 6, **q):
    for k in range(tries):
        try:
            return c.get(url, **q)
        except urllib.error.HTTPError as e:
            if e.code in (400, 404) or k == tries - 1:
                raise
        except Exception:  # noqa: BLE001 - transient after the lab's own retries
            if k == tries - 1:
                raise
        time.sleep(5 * (k + 1))


def dollars(d: dict | None, key: str = "close") -> float | None:
    if not d:
        return None
    s = d.get(f"{key}_dollars")
    if s in (None, ""):
        s = d.get(key)
    if s in (None, ""):
        return None
    s = str(s)
    return float(s) if "." in s else float(s) / 100.0


# ---------- the record (rule 1, rule 3) ----------

def load_record() -> tuple[list[dict], str]:
    """Snapshots with window_start <= ts <= window_end_ts, one per ts, in time order, plus a sha256 of their stream."""
    lo, hi = ts(P["window_start"]), int(P["window_end_ts"])
    out = {}
    for p in sorted((c.LAB / "gamedata").glob("2026-12-*.jsonl.gz")):
        with gzip.open(p, "rt") as f:
            for line in f:
                if not line.strip():
                    continue
                s = json.loads(line)
                t = int(s["ts"])
                if lo <= t <= hi:
                    out.setdefault(t, s)
    snaps = [out[k] for k in sorted(out)]
    h = hashlib.sha256()
    for s in snaps:
        h.update(json.dumps(s, sort_keys=True, separators=(",", ":")).encode())
    return snaps, h.hexdigest()


def live_games(snaps: list[dict]) -> dict:
    """Rule 1: game id -> first and last ts of a live, not-ended row in the window."""
    out = {}
    for s in snaps:
        for row in s.get("rows") or []:
            if len(row) >= 6 and row[4] is True and row[5] is False:
                gid = str(int(row[0]))
                a, b = out.get(gid, (int(s["ts"]), int(s["ts"])))
                out[gid] = (min(a, int(s["ts"])), max(b, int(s["ts"])))
    return out


# ---------- rule 2: matching ----------

def norm(s: str) -> str:
    s = (s or "").lower().replace("&", " and ").replace("é", "e")
    s = re.sub(r"[.'()’-]", " ", s)
    s = re.sub(r"\bst\b", "state", s)
    s = re.sub(r"\bsaint\b", "state", s)
    return " ".join(s.split())


def ev_date(event_ticker: str) -> str | None:
    m = re.match(r"^[A-Z]+-(\d\d)([A-Z]{3})(\d\d)", event_ticker or "")
    return f"20{m.group(1)}-{MON[m.group(2)]:02d}-{m.group(3)}" if m and m.group(2) in MON else None


def slug_parts(slug: str):
    m = re.match(r"^([a-z]+)-(.+)-(\d{4}-\d{2}-\d{2})$", slug or "")
    if not m:
        return None, []
    codes = m.group(2).upper().split("-")
    return m.group(3), (codes if len(codes) == 2 else [])


def name_side(label: str, outcomes: list[str]) -> int | None:
    """Rule 2(c): the outcome whose name starts with the label (normalized), else whose first words match it with a
    difflib ratio >= name_ratio_min; exactly one, else None."""
    lab = norm(label)
    if not lab:
        return None
    outs = [norm(o) for o in outcomes]
    pre = [i for i, o in enumerate(outs) if o == lab or o.startswith(lab + " ")]
    if len(pre) == 1:
        return pre[0]
    if pre:
        return None
    n = len(lab.split())
    fuzzy = [i for i, o in enumerate(outs)
             if difflib.SequenceMatcher(None, lab, " ".join(o.split()[:n])).ratio() >= float(P["name_ratio_min"])]
    return fuzzy[0] if len(fuzzy) == 1 else None


def match(games: dict, live: dict, kal: list[dict]) -> tuple[list[dict], Counter]:
    """Rule 2. Returns matched games {gid, league, slug, outcomes, t0, t1, fee, kalshi: [ticker of outcome 0, of
    outcome 1], markets: {ticker: {close, result, sv}}, first_live, last_live, ended_seen, last_seen, how}."""
    cnt = Counter()
    ev = defaultdict(dict)
    for m in kal:
        tk = m.get("ticker") or ""
        if "-" not in tk:
            continue
        ev[(m["league"], m["event_ticker"])][tk.rsplit("-", 1)[1]] = m
    ev = {k: v for k, v in ev.items() if len(v) == 2}
    by_date = defaultdict(list)
    for (lg, et), mk in ev.items():
        by_date[(lg, ev_date(et))].append(et)
    code_count = Counter()
    for (lg, et), mk in ev.items():
        for code in mk:
            code_count[(lg, ev_date(et), code)] += 1
    cand = defaultdict(list)                     # event -> [(gid, how, mapping)]
    for gid, g in sorted(games.items()):
        lg = g.get("league")
        if lg not in SER or gid not in live:
            continue
        cnt["record_live_games"] += 1
        d, codes = slug_parts(g.get("slug"))
        outs = g.get("outcomes") or []
        if d is None or len(outs) != 2:
            cnt["bad_slug"] += 1
            continue
        found = []
        for et in by_date.get((lg, d), []):
            mk = ev[(lg, et)]
            kc = list(mk)
            mapping, how = None, None
            if codes and set(codes) == set(kc):
                mapping, how = {codes[0]: 0, codes[1]: 1}, "codes"
            elif codes and len(set(codes) & set(kc)) == 1:
                hit = (set(codes) & set(kc)).pop()
                if code_count[(lg, d, hit)] == 1:
                    other = [x for x in kc if x != hit][0]
                    i = codes.index(hit)
                    mapping, how = {hit: i, other: 1 - i}, "one_code"
            if mapping is None:
                sides = {code: name_side(mk[code].get("yes_sub_title") or "", outs) for code in kc}
                if all(v is not None for v in sides.values()) and len(set(sides.values())) == 2:
                    mapping, how = sides, "names"
            if mapping is not None:
                found.append((et, how, mapping))
        if len(found) == 1:
            et, how, mapping = found[0]
            cand[(lg, et)].append((gid, how, mapping))
        elif len(found) > 1:
            cnt["ambiguous_game"] += 1
        else:
            cnt["unmatched_game"] += 1
    out = []
    for (lg, et), lst in sorted(cand.items()):
        if len(lst) != 1:
            cnt["ambiguous_event"] += 1
            continue
        gid, how, mapping = lst[0]
        g = games[gid]
        mk = ev[(lg, et)]
        tick = [None, None]
        for code, i in mapping.items():
            tick[i] = mk[code]["ticker"]
        out.append({"gid": gid, "league": lg, "slug": g.get("slug"), "outcomes": g.get("outcomes"),
                    "t0": g.get("t0"), "t1": g.get("t1"), "fee": g.get("fee_schedule"), "event": et, "how": how,
                    "kalshi": tick, "first_live": live[gid][0], "last_live": live[gid][1],
                    "ended_seen": g.get("ended_seen"), "last_seen": g.get("last_seen"),
                    "markets": {mk[code]["ticker"]: {"close": ts(mk[code]["close_time"]) if mk[code].get("close_time")
                                                     else None, "result": mk[code].get("result"),
                                                     "sv": mk[code].get("settlement_value_dollars"),
                                                     "label": mk[code].get("yes_sub_title")} for code in mk}})
        cnt[f"matched_{how}"] += 1
        cnt[f"matched_{lg}"] += 1
    cnt["matched_games"] = len(out)
    return out, cnt


def cmd_list() -> int:
    rate()
    rows = []
    for lg, s in SER.items():
        cur = None
        for _ in range(100):
            q = {"series_ticker": s, "limit": 1000, "min_close_ts": ts(P["kalshi_close_from"]),
                 "max_close_ts": ts(P["kalshi_close_to"]) - 1}
            if cur:
                q["cursor"] = cur
            r = get_retry(f"{K}/markets", **q)
            rows += [{"league": lg, **{k: m.get(k) for k in KEEP}} for m in r.get("markets", [])]
            cur = r.get("cursor")
            if not cur or not r.get("markets"):
                break
    wgz(WORK / "kalshi_listing.json.gz", rows)
    snaps, sha = load_record()
    games = c.read_json(c.LAB / "gamedata" / "games.json", {})
    live = live_games(snaps)
    matched, cnt = match(games, live, rows)
    wgz(WORK / "matched.json.gz", matched)
    print(json.dumps({"phase": "list", "status": "complete", "kalshi_markets": len(rows), "snapshots": len(snaps),
                      "record_sha256": sha, **cnt}))
    return 0


# ---------- candles ----------

def cmd_candles() -> int:
    rate()
    t0 = time.monotonic()
    matched = rgz(WORK / "matched.json.gz")
    p = WORK / "candles.json.gz"
    have = rgz(p) if p.exists() else {}
    fails = Counter()
    pad = int(P["candle_pad_s"])
    for g in matched:
        if g["event"] in have:
            continue
        if time.monotonic() - t0 > T_LIMIT_S:
            break
        a = (g["first_live"] - pad) // 60 * 60
        closes = [m["close"] for m in g["markets"].values() if m["close"]]
        b = max([g["last_live"] + pad] + [x + 60 for x in closes])
        try:
            r = get_retry(f"{K}/markets/candlesticks", tries=4, market_tickers=",".join(sorted(g["markets"])),
                          start_ts=a, end_ts=b, period_interval=1)
            got = {}
            for m in r.get("markets", []):
                got[m["market_ticker"]] = [[int(cd["end_period_ts"]), dollars(cd.get("yes_bid")),
                                            dollars(cd.get("yes_ask"))]
                                           for cd in (m.get("candlesticks") or []) if cd.get("end_period_ts")]
            for tk in g["markets"]:
                got.setdefault(tk, [])
            have[g["event"]] = got
        except Exception:  # noqa: BLE001
            fails[g["event"]] += 1
        if len(have) % 25 == 0:
            wgz(p, have)
    wgz(p, have)
    left = [g for g in matched if g["event"] not in have]
    print(json.dumps({"phase": "candles", "status": "complete" if not left else "incomplete", "done": len(have),
                      "left": len(left), "failed_now": len(fails)}))
    return 0


# ---------- Polymarket results (rule 9) ----------

def payout_of(cm: dict | None, token: str, name: str) -> float | None:
    if not cm or not cm.get("closed"):
        return None
    toks = cm.get("tokens") or []
    mine = [t for t in toks if str(t.get("token_id")) == str(token)]
    if not mine:
        mine = [t for t in toks if str(t.get("outcome", "")).strip().lower() == str(name).strip().lower()]
    if len(mine) != 1:
        return None
    if any(t.get("winner") for t in toks):
        return 1.0 if mine[0].get("winner") else 0.0
    px = [float(t.get("price") or 0) for t in toks]
    if len(px) == 2 and all(abs(x - 0.5) < 0.01 for x in px) and not cm.get("accepting_orders"):
        return 0.5
    return None


def cmd_results() -> int:
    t0 = time.monotonic()
    matched = rgz(WORK / "matched.json.gz")
    p = WORK / "pm_results.json.gz"
    have = rgz(p) if p.exists() else {}
    for g in matched:
        if g["gid"] in have and have[g["gid"]].get("pay0") is not None:
            continue
        if time.monotonic() - t0 > T_LIMIT_S:
            break
        try:
            ms = get_retry(f"{GAMMA}/markets", tries=4, slug=g["slug"], closed="true")
            if not ms:
                ms = get_retry(f"{GAMMA}/markets", tries=4, slug=g["slug"])
            m = ms[0] if isinstance(ms, list) and ms else {}
            rec = {"closed": bool(m.get("closed")), "cid": m.get("conditionId"), "closed_time": m.get("closedTime"),
                   "pay0": None, "pay1": None}
            if rec["closed"] and rec["cid"]:
                cm = get_retry(f"{CLOB}/markets/{rec['cid']}", tries=4)
                rec["pay0"] = payout_of(cm, g["t0"], g["outcomes"][0])
                rec["pay1"] = payout_of(cm, g["t1"], g["outcomes"][1])
            have[g["gid"]] = rec
        except Exception:  # noqa: BLE001
            have.setdefault(g["gid"], {"pay0": None, "pay1": None, "error": True})
    wgz(p, have)
    left = [g for g in matched if have.get(g["gid"], {}).get("pay0") is None]
    print(json.dumps({"phase": "results", "status": "complete" if not left else "incomplete", "done": len(have),
                      "unresolved": len(left)}))
    return 0


# ---------- the rule (rules 3-8) ----------

class Quotes:
    def __init__(self, rows: list):
        rows = sorted(r for r in rows if r and r[0] is not None)
        self.end = [int(r[0]) for r in rows]
        self.rows = rows

    def at(self, t: int, max_age: int | None = None):
        """Rule 4: (bid, ask) of the last candle ending at or before t and later than t - max_age (quote_max_age_s at
        a decision, fill_quote_max_age_s at a fill)."""
        age = int(P["quote_max_age_s"]) if max_age is None else int(max_age)
        i = bisect.bisect_right(self.end, t) - 1
        if i < 0 or self.end[i] <= t - age:
            return None
        return self.rows[i][1], self.rows[i][2]

    def next_after(self, t: int, within: int):
        """Rule 7: (bid, ask) of the first candle ending after t and at or before t + within, else None."""
        i = bisect.bisect_right(self.end, t)
        if i < len(self.end) and self.end[i] <= t + within:
            return self.rows[i][1], self.rows[i][2]
        return None


def valid(x) -> bool:
    return x is not None and 0 < x < 1


def pm_fee_params(fee: dict | None) -> tuple[float, float]:
    fs = fee or {}
    if fs.get("feesEnabled") is False:
        return 0.0, 1.0
    sch = fs.get("feeSchedule") or {}
    try:
        r = float(sch["rate"]) if sch.get("rate") is not None else float(P["pm_fee_rate_default"])
    except (TypeError, ValueError):
        r = float(P["pm_fee_rate_default"])
    try:
        e = float(sch["exponent"]) if sch.get("exponent") is not None else float(P["pm_fee_exponent_default"])
    except (TypeError, ValueError):
        e = float(P["pm_fee_exponent_default"])
    return r, e


def pm_fee(rate_: float, exp_: float, p: float) -> float:
    """Rule 5: Polymarket's taker fee a share at price p."""
    return rate_ * (p * (1 - p)) ** exp_


def k_fee_unit(q: float) -> float:
    """Rule 5: Kalshi's taker fee a contract before the per-order rounding."""
    return float(P["kalshi_fee_rate"]) * q * (1 - q)


def k_fee_order(q: float, n: int) -> float:
    """Rule 7: Kalshi's taker fee of an order of n contracts at q, rounded up to the cent."""
    return math.ceil(round(float(P["kalshi_fee_rate"]) * n * q * (1 - q) * 100, 9)) / 100.0


def pm_asks(row: list, k: int) -> list[tuple[float, float]]:
    """Rule 4: outcome k's asks, cheapest first: the row's asks (k = 0) or 1 - its bids with the same sizes (k = 1)."""
    if row is None or len(row) < 9 or row[6] is None:
        return []
    out = []
    for lv in (row[8] if k == 0 else row[7]) or []:
        try:
            p, s = float(lv[0]), float(lv[1])
        except (TypeError, ValueError, IndexError):
            continue
        p = round(p if k == 0 else 1.0 - p, 6)
        if 0 < p < 1 and s > 0:
            out.append((p, s))
    out.sort()
    return out


def k_leg(qa, qb, k: int):
    """Rule 5: the Kalshi way to hold 'outcome k loses' at quotes qa (outcome 0's market) and qb (outcome 1's market):
    the cheaper of NO on outcome k's market (1 - its yes bid) and YES on the other market (its yes ask). Returns
    (price, instrument) with instrument ('no', k) or ('yes', 1 - k), or None."""
    q = [qa, qb]
    opts = []
    own, oth = q[k], q[1 - k]
    if own is not None and valid(own[0]):
        opts.append((round(1.0 - own[0], 6), ("no", k)))
    if oth is not None and valid(oth[1]):
        opts.append((round(oth[1], 6), ("yes", 1 - k)))
    if not opts:
        return None
    opts.sort(key=lambda x: (x[0], x[1][0]))
    return opts[0]


def k_price(qa, qb, inst) -> float | None:
    """The price of a fixed Kalshi instrument at quotes (qa, qb)."""
    side, j = inst
    q = [qa, qb][j]
    if q is None:
        return None
    if side == "no":
        return round(1.0 - q[0], 6) if valid(q[0]) else None
    return round(q[1], 6) if valid(q[1]) else None


def edge_unit(a: float, kq: float, fr: float, fe: float) -> float:
    """Rule 5: the locked gain a pair (one share and one contract) after both fees, before Kalshi's rounding."""
    return 1.0 - a - pm_fee(fr, fe, a) - kq - k_fee_unit(kq)


def order_of(take: list, n: int, kq: float, fr: float, fe: float):
    """The first n shares of the walked levels, and the order's total cost with both fees (Kalshi's rounded up)."""
    left, legs = float(n), []
    for p, x in take:
        y = min(x, left)
        if y > EPS:
            legs.append((p, y))
            left -= y
        if left <= EPS:
            break
    pm_cost = sum(p * y for p, y in legs)
    pm_fees = sum(y * pm_fee(fr, fe, p) for p, y in legs)
    kf = k_fee_order(kq, n)
    return legs, pm_cost, pm_fees, kf, pm_cost + pm_fees + n * kq + kf


def fill_pair(asks: list, kq: float, fr: float, fe: float, stake: float):
    """Rule 7: walk outcome k's asks while each level keeps the pair's gain >= fill_edge_min, within the stake counting
    both fees; N pairs = the whole number of shares taken, lowered until the total cost (Kalshi's fee rounded up to the
    cent) fits the stake; then the whole order's gain is re-checked. Returns a dict or None."""
    th = float(P["fill_edge_min"])
    take = []
    shares, cost = 0.0, 0.0
    for p, s in asks:
        if edge_unit(p, kq, fr, fe) < th - EPS:
            break
        unit = p + pm_fee(fr, fe, p) + kq + k_fee_unit(kq)
        room = (stake - cost) / unit
        if room <= EPS:
            break
        x = min(s, room)
        take.append((p, x))
        shares += x
        cost += x * unit
    n = int(math.floor(shares + EPS))
    while n >= int(P["min_pairs"]):
        legs, pm_cost, pm_fees, kf, total = order_of(take, n, kq, fr, fe)
        if total <= stake + EPS:
            break
        n -= 1
    if n < int(P["min_pairs"]):
        return None
    gain = n - total
    if gain < th * n - EPS or total < float(P["stake_min_usd"]) - EPS:
        return None
    return {"n": n, "pm_avg": round(pm_cost / n, 6), "pm_cost": round(pm_cost, 6), "pm_fee": round(pm_fees, 6),
            "kq": kq, "k_fee": kf, "cost": round(total, 6), "locked_gain": round(gain, 6),
            "legs": [[round(p, 6), round(y, 6)] for p, y in legs]}


def stress_pnl(f: dict, fr: float, fe: float, pay_pm: float, pay_k: float) -> float:
    """Rule 11: each leg stress_add_per_leg worse (each Polymarket level and Kalshi's price), fees at the worse prices,
    same pairs."""
    d = float(P["stress_add_per_leg"])
    n = f["n"]
    pm_cost = sum((p + d) * y for p, y in f["legs"])
    pm_fees = sum(y * pm_fee(fr, fe, min(p + d, 0.999999)) for p, y in f["legs"])
    kq = f["kq"] + d
    kf = k_fee_order(min(kq, 0.999999), n)
    return n * (pay_pm + pay_k) - pm_cost - pm_fees - n * kq - kf


def k_payout(m: dict, side: str) -> float | None:
    r = (m or {}).get("result")
    if r in ("yes", "no"):
        y = 1.0 if r == "yes" else 0.0
    else:
        try:
            y = float((m or {}).get("sv"))
        except (TypeError, ValueError):
            return None
        if not 0 <= y <= 1:
            return None
    return y if side == "yes" else 1.0 - y


def mean_t(xs: list[float]) -> tuple[float, float]:
    """Mean and t of per-game P&L; t = 0 below 2 games; t = 99 when every game made the same positive amount."""
    if len(xs) < 2:
        return (xs[0] if xs else 0.0), 0.0
    m, s = st.mean(xs), st.stdev(xs)
    return m, (m / (s / math.sqrt(len(xs))) if s > 0 else (99.0 if m > 0 else 0.0))


def tape(ticker: str, lo: int, hi: int) -> list[tuple[float, float]]:
    """Information only: Kalshi's trades of a market with lo <= time <= hi as (yes price, contracts)."""
    out, cur = [], None
    for _ in range(20):
        q = {"ticker": ticker, "min_ts": lo, "max_ts": hi, "limit": 1000}
        if cur:
            q["cursor"] = cur
        r = get_retry(f"{K}/markets/trades", tries=3, **q)
        for t in r.get("trades", []):
            p = t.get("yes_price_dollars")
            p = float(p) if p not in (None, "") else (float(t["yes_price"]) / 100 if t.get("yes_price") is not None
                                                      else None)
            n = t.get("count_fp")
            n = float(n) if n not in (None, "") else float(t.get("count") or 0)
            if p is not None:
                out.append((p, n))
        cur = r.get("cursor")
        if not cur or not r.get("trades"):
            break
    return out


def cmd_sim() -> int:
    for f in ("matched.json.gz", "candles.json.gz", "pm_results.json.gz"):
        if not (WORK / f).exists():
            print(json.dumps({"phase": "sim", "status": "missing", "file": f}))
            return 3
    matched = rgz(WORK / "matched.json.gz")
    candles = rgz(WORK / "candles.json.gz")
    pmr = rgz(WORK / "pm_results.json.gz")
    if any(g["event"] not in candles for g in matched):
        print(json.dumps({"phase": "sim", "status": "candles incomplete"}))
        return 3
    snaps, sha = load_record()
    by_gid = {g["gid"]: g for g in matched}
    qs = {g["gid"]: [Quotes(candles[g["event"]].get(g["kalshi"][0]) or []),
                     Quotes(candles[g["event"]].get(g["kalshi"][1]) or [])] for g in matched}
    fee_of = {g["gid"]: pm_fee_params(g.get("fee")) for g in matched}
    cnt = Counter()
    lag, nxt_w, fq_age = int(P["fill_max_lag_s"]), int(P["kalshi_fill_next_s"]), int(P["fill_quote_max_age_s"])
    pos = {}                                     # gid -> position
    sigs = []
    open_pos = []                                # (release_ts, cost)
    bank = float(P["bank_usd"])
    pre_fee_cross = Counter()

    def release_of(g: dict) -> int:
        base = g.get("ended_seen") or g.get("last_seen") or g["last_live"]
        kc = max([m["close"] for m in g["markets"].values() if m["close"]] or [0])
        return max(int(base) + int(P["release_after_ended_s"]), kc + int(P["release_after_kalshi_close_s"]))

    for i, s in enumerate(snaps):
        T = int(s["ts"])
        nxt = snaps[i + 1] if i + 1 < len(snaps) and int(snaps[i + 1]["ts"]) - T <= lag else None
        fill_rows = {str(int(r[0])): r for r in nxt["rows"]} if nxt else {}
        for row in sorted(s.get("rows") or [], key=lambda r: int(r[0])):
            gid = str(int(row[0]))
            g = by_gid.get(gid)
            if g is None or len(row) < 9 or row[4] is not True or row[5] is not False or row[6] is None:
                continue
            cnt["decision_minutes"] += 1
            qa, qb = qs[gid][0].at(T), qs[gid][1].at(T)
            if qa is None or qb is None:
                cnt["no_kalshi_quote"] += 1
                continue
            fr, fe = fee_of[gid]
            cnt["quoted_minutes"] += 1
            for k in (0, 1):
                asks = pm_asks(row, k)
                leg = k_leg(qa, qb, k)
                if not asks or leg is None:
                    continue
                a = asks[0][0]
                kq, inst = leg
                if 1.0 - a - kq >= float(P["pre_fee_gap_info"]) - EPS:
                    pre_fee_cross[g["league"]] += 1
                e = edge_unit(a, kq, fr, fe)
                if e < float(P["signal_edge_min"]) - EPS:
                    continue
                cnt["signals"] += 1
                rec = {"gid": gid, "league": g["league"], "T": T, "k": k, "inst": inst, "a": a, "kq_signal": kq,
                       "edge": round(e, 6), "persist": None}
                # the fill-time quotes (rule 7), looked up for every signal so that the share still crossed at the
                # next recorded minute (the mechanism's number) counts signals of games that already hold a position
                why, asks2, kq2, T2 = None, [], None, None
                if nxt is None:
                    why = "no_fill_snapshot"
                else:
                    T2 = int(nxt["ts"])
                    r2 = fill_rows.get(gid)
                    ok2 = r2 is not None and len(r2) >= 9 and r2[4] is True and r2[5] is False
                    asks2 = pm_asks(r2, k) if ok2 else []
                    qa2, qb2 = qs[gid][0].at(T2, fq_age), qs[gid][1].at(T2, fq_age)
                    kq_now = k_price(qa2, qb2, inst)
                    na, nb = qs[gid][0].next_after(T2, nxt_w), qs[gid][1].next_after(T2, nxt_w)
                    kq_next = k_price(na, nb, inst)
                    if not asks2:
                        why = "no_pm_book_at_fill"
                    elif kq_now is None or kq_next is None:
                        why = "no_kalshi_quote_at_fill"
                    else:
                        kq2 = max(kq_now, kq_next)
                        rec["persist"] = bool(edge_unit(asks2[0][0], kq2, fr, fe) >= float(P["fill_edge_min"]) - EPS)
                if gid in pos:
                    rec["status"] = "has_position"
                elif why is not None:
                    rec["status"] = why
                else:
                    open_pos = [x for x in open_pos if x[0] > T2]
                    free = bank - sum(x[1] for x in open_pos)
                    stake = min(float(P["stake_usd"]), free)
                    f = fill_pair(asks2, kq2, fr, fe, stake) if stake >= float(P["stake_min_usd"]) - EPS else None
                    if stake < float(P["stake_min_usd"]) - EPS:
                        rec["status"] = "cap"
                    elif f is None:
                        rec["status"] = "gone_at_fill"
                    else:
                        rec.update({"status": "fill", "T2": T2, **f})
                        pos[gid] = rec
                        open_pos.append((release_of(g), f["cost"]))
                sigs.append(rec)
    # rule 9: settle
    per_game, per_game_s, rows_out = {}, {}, []
    mism = Counter()
    for g in matched:
        r = pmr.get(g["gid"], {})
        pay = [r.get("pay0"), r.get("pay1")]
        kres = [k_payout(g["markets"].get(g["kalshi"][0]), "yes"), k_payout(g["markets"].get(g["kalshi"][1]), "yes")]
        if None not in pay and None not in kres:
            mism["both_results"] += 1
            if [round(x, 3) for x in pay] != [round(x, 3) for x in kres]:
                mism["winner_mismatch"] += 1
    unresolved = 0
    for gid, x in pos.items():
        g = by_gid[gid]
        r = pmr.get(gid, {})
        pay_pm = r.get(f"pay{x['k']}")
        side, j = x["inst"]
        pay_k = k_payout(g["markets"].get(g["kalshi"][j]), side)
        if pay_pm is None or pay_k is None:
            unresolved += 1
            continue
        fr, fe = fee_of[gid]
        pnl = x["n"] * (pay_pm + pay_k) - x["cost"]
        per_game[gid] = pnl
        per_game_s[gid] = stress_pnl(x, fr, fe, pay_pm, pay_k)
        rows_out.append({"gid": gid, "league": g["league"], "T": x["T"], "T2": x["T2"], "k": x["k"],
                         "inst": x["inst"], "n": x["n"], "pm_avg": x["pm_avg"], "pm_cost": x["pm_cost"],
                         "pm_fee": x["pm_fee"], "kq": x["kq"], "k_fee": x["k_fee"], "cost": x["cost"],
                         "locked_gain": x["locked_gain"], "pay_pm": pay_pm, "pay_k": pay_k, "pnl": round(pnl, 6),
                         "pnl_stress": round(per_game_s[gid], 6)})
    snaps_t = [int(s["ts"]) for s in snaps]
    first_live = min(g["first_live"] for g in matched) if matched else (snaps_t[0] if snaps_t else 0)
    days = max((int(P["window_end_ts"]) - first_live) / 86400.0, 1e-9)
    month = float(P["days_per_month"]) / days
    xs = list(per_game.values())
    tot = sum(xs)
    tot_s = sum(per_game_s.values())
    best = max(per_game, key=per_game.get) if per_game else None
    # rule 12: without the best game or the best US Eastern date (UTC-5 in December) of the decision, whichever is
    # larger, if positive
    by_date = defaultdict(float)
    for row in rows_out:
        by_date[datetime.fromtimestamp(row["T"] - int(P["eastern_offset_s"]), timezone.utc).strftime("%Y-%m-%d")] \
            += row["pnl"]
    best_date = max(by_date, key=by_date.get) if by_date else None
    cut = max([0.0] + ([per_game[best]] if best else []) + ([by_date[best_date]] if best_date else []))
    tot_wo = tot - cut
    before_fees = sum(r["n"] * (r["pay_pm"] + r["pay_k"]) - r["pm_cost"] - r["n"] * r["kq"] for r in rows_out)
    m, t = mean_t(xs)
    st_counts = Counter(x["status"] for x in sigs)
    pers = [x["persist"] for x in sigs if x["persist"] is not None]
    # information: Kalshi's tape around each fill (contracts traded within kalshi_fill_next_s of T' at our price or
    # better), against the N contracts the fill assumed at the best quote
    rate()
    tp = WORK / "tape.json.gz"
    tcache = rgz(tp) if tp.exists() else {}
    tape_cover, tape_seen = 0, 0
    for row in rows_out:
        g = by_gid[row["gid"]]
        side, j = row["inst"]
        tk = g["kalshi"][j]
        key = f"{tk}|{row['T2']}"
        if key not in tcache:
            try:
                tcache[key] = tape(tk, row["T2"] - nxt_w, row["T2"] + nxt_w)
            except Exception:  # noqa: BLE001
                continue
        tr = tcache[key]
        q = row["kq"]
        ok = sum(n for p, n in tr if (p <= q + EPS if side == "yes" else 1.0 - p <= q + EPS))
        row["tape_contracts_at_or_better"] = ok
        tape_seen += 1
        tape_cover += ok >= row["n"]
    wgz(tp, tcache)
    metrics = {
        "units": len(xs),
        "t": round(t, 4) if math.isfinite(t) else 99.0,
        "pct_month": round(100 * tot * month / bank, 4),
        "stress_pct_month": round(100 * tot_s * month / bank, 4),
        "pct_month_without_best": round(100 * tot_wo * month / bank, 4),
        "usd_month": round(tot * month, 2),
        "bank_usd": bank,
        "matched_games": len(matched),
        "winner_mismatch_share": round(mism["winner_mismatch"] / mism["both_results"], 4) if mism["both_results"]
        else 0.0,
        "net_usd": round(tot, 4),
        "net_stress_usd": round(tot_s, 4),
        "net_before_fees_usd": round(before_fees, 4),
        "removed_for_one_bet_usd": round(cut, 4),
        "days": round(days, 4),
        "signals": cnt["signals"],
        "fills": len(pos),
        "unresolved_fills": unresolved,
    }
    out = {"metrics": metrics,
           "record_sha256": sha, "snapshots": len(snaps),
           "counts": dict(cnt), "signal_status": dict(st_counts),
           "who_pays": {"quoted_minutes": cnt["quoted_minutes"],
                        "signal_share_of_quoted_minutes": round(cnt["signals"] / cnt["quoted_minutes"], 6)
                        if cnt["quoted_minutes"] else None,
                        "signals_with_fill_quotes": len(pers),
                        "still_crossed_at_next_minute_share": round(sum(pers) / len(pers), 6) if pers else None,
                        "signal_games": len({x["gid"] for x in sigs}),
                        "fill_share_of_new_signals": round(len(pos) / max(1, cnt["signals"] -
                                                                          st_counts.get("has_position", 0)), 6),
                        "pre_fee_cross_minutes_by_league": dict(pre_fee_cross),
                        "signals_by_league": dict(Counter(x["league"] for x in sigs))},
           "kalshi_tape": {"fills_checked": tape_seen, "fills_covered_by_tape": tape_cover},
           "settlement": dict(mism),
           "by_league_fills": dict(Counter(x["league"] for x in pos.values())),
           "best_game": best, "best_date": best_date, "by_eastern_date_usd": {k: round(v, 4) for k, v in
                                                                             sorted(by_date.items())},
           "positions": rows_out,
           "mean_game_usd": round(m, 6) if xs else None}
    (WORK / "signals.json.gz").write_bytes(gzip.compress(json.dumps(sigs).encode()))
    (HERE / "results.json").write_text(json.dumps(out, indent=1))
    print(json.dumps({"phase": "sim", "status": "complete", **metrics}))
    return 0


if __name__ == "__main__":
    cmd = sys.argv[1] if len(sys.argv) > 1 else ""
    fn = {"list": cmd_list, "candles": cmd_candles, "results": cmd_results, "sim": cmd_sim}.get(cmd)
    if fn is None:
        print(__doc__)
        raise SystemExit(2)
    raise SystemExit(fn())
