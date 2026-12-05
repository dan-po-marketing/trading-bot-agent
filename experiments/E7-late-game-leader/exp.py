"""E7 (family T): the late-game leader of lead directive 5 (reports/lead-20261205.md), its rule frozen as written, on
the game record lab/gamedata/ (cloud/gamerec/) from registration on. Rules: protocol.md; every number in params.json.

Each tick processes, in time order, the recorded snapshots after the cursor whose decision time T plus fill_max_lag_s
is at or before the record's last snapshot (rule 12), so every snapshot that could fill them is in the record. At
each snapshot, every eligible game (live, not ended, last regulation period or OT, clock <= 5:00, state <= 120 s old,
not tied; rule 3) whose leader's best ask is 95-98.5 cents (rule 6) sends an order for min($100, free cash) (rule 7),
which fills at the next snapshot within 120 s at the leader's asks at or under 98.5 cents (rule 8). Results come
from Gamma (conditionId, closedTime) and the CLOB (winner flags) (rule 11); free cash counts a position until
Gamma's closedTime of its market.

State (state/): signals.jsonl (one row per signal, fills included; key "<game>|<T>"), games.jsonl (one row per game
the first time it is eligible; key = game), resolved.jsonl (key = game), cursor.json (the last processed snapshot and
cumulative counts), checkpoints.jsonl, ticks.jsonl. A rerun after a crash reuses the rows it finds, so it adds
nothing twice and decides the same way."""
from __future__ import annotations

import gzip
import json
import math
import re
from collections import Counter, defaultdict
from datetime import datetime, timedelta, timezone
from statistics import NormalDist

UTC = timezone.utc
GAMMA = "https://gamma-api.polymarket.com"
CLOB = "https://clob.polymarket.com"
CLOCK = re.compile(r"^(\d{1,2}):(\d{2})$")
SCORE = re.compile(r"^(\d+)-(\d+)$")
ND = NormalDist()

P: dict = {}
EPS = 1e-9
GAMEDIR = None          # the selftest points this at a fake record; None = lab/gamedata
FETCH = None            # the selftest replaces the network read of a result; None = fetch_result


def init(params: dict) -> None:
    global P, EPS
    P = params
    EPS = P["float_eps"]


# ---------------------------------------------------------------- the record

def gamedir(c):
    return GAMEDIR if GAMEDIR is not None else c.LAB / "gamedata"


def record_last_ts(c) -> int | None:
    v = c.read_json(gamedir(c) / "status.json", {}).get("last_ts")
    return int(v) if v else None


def load_games(c) -> dict:
    return c.read_json(gamedir(c) / "games.json", {})


def load_snaps(c, lo: int, hi: int) -> list[dict]:
    """Snapshots with lo < ts <= hi, in time order, one per ts (day files are named by the UTC day of each slot)."""
    out: dict = {}
    d = datetime.fromtimestamp(lo, UTC).date() - timedelta(days=1)
    last = datetime.fromtimestamp(hi, UTC).date() + timedelta(days=1)
    while d <= last:
        p = gamedir(c) / f"{d.isoformat()}.jsonl.gz"
        if p.exists():
            with gzip.open(p, "rt") as f:
                for line in f:
                    if line.strip():
                        s = json.loads(line)
                        if lo < int(s["ts"]) <= hi:
                            out.setdefault(int(s["ts"]), s)
        d += timedelta(days=1)
    return [out[k] for k in sorted(out)]


def decision_time(s: dict) -> int:
    """Rule 2 (choice): the later of the book's arrival (ts) and the state's (state_ts)."""
    return max(int(s["ts"]), int(s.get("state_ts") or s["ts"]))


# ---------------------------------------------------------------- the rule

def clock_s(x) -> int | None:
    m = CLOCK.match(str(x if x is not None else ""))
    return int(m.group(1)) * 60 + int(m.group(2)) if m else None


def eligible(row: list, state_ts) -> tuple | None:
    """Rule 3: (k, a, b, clock seconds, state age) when the game is eligible in this row, else None. k = 0 when the
    first outcome leads (A > B), 1 when the second does. The caller checks that the game has no position."""
    if len(row) < 11 or state_ts is None or row[10] is None:
        return None
    score, period, clock, live, ended = row[1], row[2], row[3], row[4], row[5]
    if live is not True or ended is not False:
        return None
    if str(period) not in P["last_periods"]:
        return None
    cs = clock_s(clock)
    if cs is None or cs > P["clock_max_s"]:
        return None
    try:
        age = float(state_ts) - float(row[10])
    except (TypeError, ValueError):
        return None
    if age > P["state_max_age_s"] + EPS:
        return None
    m = SCORE.match(str(score if score is not None else "").strip())
    if not m:
        return None
    a, b = int(m.group(1)), int(m.group(2))
    if a == b:
        return None
    return (0 if a > b else 1), a, b, cs, age


def side_asks(row: list, k: int) -> list[tuple[float, float]]:
    """Rule 4: the asks of outcome k, cheapest first, from the recorded book of the first outcome's token: its asks
    (k = 0), or 1 - its bids with the same sizes (k = 1). Price strictly in (0, 1), size > 0; no book, no asks."""
    if row[6] is None:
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


def in_band(best: float) -> bool:
    """Rule 6: the leader's best ask is at least the floor and at most the limit."""
    return P["price_floor"] - EPS <= best <= P["price_limit"] + EPS


def walk_limit(levels: list, usd: float) -> tuple[float, float, float]:
    """Rule 8: buy up to `usd` dollars from levels (cheapest first) priced at or under the limit. Returns (dollars
    spent, shares bought, dollars that all levels at or under the limit held)."""
    left, spent, shares, depth = usd, 0.0, 0.0, 0.0
    for p, s in levels:
        if p > P["price_limit"] + EPS:
            break
        cost = p * s
        depth += cost
        if left > 1e-12:
            take = min(left, cost)
            spent += take
            shares += take / p
            left -= take
    return spent, shares, depth


def fee_params(g: dict | None) -> tuple[float, float]:
    """Rule 10: (rate, exponent) from the game's fee schedule; 0 when fees are not enabled."""
    fs = (g or {}).get("fee_schedule") or {}
    if fs.get("feesEnabled") is False:
        return 0.0, 1.0
    sch = fs.get("feeSchedule") or {}
    try:
        r = float(sch["rate"]) if sch.get("rate") is not None else P["fee_rate_default"]
    except (TypeError, ValueError):
        r = P["fee_rate_default"]
    try:
        e = float(sch["exponent"]) if sch.get("exponent") is not None else P["fee_exponent_default"]
    except (TypeError, ValueError):
        e = P["fee_exponent_default"]
    return r, e


def fee_of(rate: float, exp_: float, price: float, shares: float) -> float:
    """Rule 10: shares x rate x (price x (1 - price))^exponent."""
    return shares * rate * (price * (1 - price)) ** exp_


def try_fill(row: list | None, have_snapshot: bool, k: int, order: float) -> tuple[str, dict]:
    """Rule 8 at the fill snapshot's row of the game."""
    if not have_snapshot:
        return "no_fill_snapshot", {}
    if row is None:
        return "absent_at_fill", {}
    if row[6] is None:
        return "no_book_at_fill", {}
    lv = side_asks(row, k)
    spent, shares, depth = walk_limit(lv, order)
    if spent <= 1e-12:
        return "no_ask_at_limit", {"depth_f": round(depth, 4)}
    if spent < P["stake_min_usd"] - EPS:
        return "thin", {"depth_f": round(depth, 4)}
    s6, sh6, _ = walk_limit(lv, P["capacity_probe_usd"])
    return "fill", {"price": round(spent / shares, 8), "stake": round(spent, 6), "shares": round(shares, 6),
                    "depth_f": round(depth, 4), "stake600": round(s6, 6), "shares600": round(sh6, 6)}


# ---------------------------------------------------------------- results

def parse_ts(s) -> int | None:
    """Gamma's closedTime ("2026-12-05 01:48:06.922564+00") to unix seconds."""
    if not s:
        return None
    t = str(s).strip().replace(" ", "T").replace("Z", "+00:00")
    if re.search(r"[+-]\d\d$", t):
        t += ":00"
    try:
        d = datetime.fromisoformat(t)
    except ValueError:
        return None
    return int((d if d.tzinfo else d.replace(tzinfo=UTC)).timestamp())


def payout_of(cm: dict | None, token: str, name: str) -> float | None:
    """Rule 11: $ a share of the bought token: 1 or 0 by the winner flags, 0.5 for a 50-50 result, else None. The
    token is found by its id, else by its outcome name; a token that cannot be found stays unresolved."""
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


def fetch_result(c, slug: str, token: str, name: str) -> dict:
    """One read of a game's market (raises on a network failure): closed, published_ts (Gamma closedTime), payout
    (CLOB winner flags), cid, and Gamma's price of the bought token (a cross-check, not used for the payout)."""
    ms = c.get(f"{GAMMA}/markets", slug=slug, closed="true")
    if not ms:
        ms = c.get(f"{GAMMA}/markets", slug=slug)
    m = ms[0] if isinstance(ms, list) and ms else {}
    closed = bool(m.get("closed"))
    out = {"closed": closed, "published_ts": parse_ts(m.get("closedTime")) if closed else None, "payout": None,
           "cid": m.get("conditionId"), "gamma_price": None}
    try:
        toks = [str(t) for t in json.loads(m.get("clobTokenIds") or "[]")]
        prices = json.loads(m.get("outcomePrices") or "[]")
        if str(token) in toks:
            out["gamma_price"] = float(prices[toks.index(str(token))])
    except (ValueError, TypeError, IndexError):
        pass
    if closed and out["cid"]:
        out["payout"] = payout_of(c.get(f"{CLOB}/markets/{out['cid']}"), token, name)
    return out


def read_result(c, x: dict) -> dict:
    return (FETCH or fetch_result)(c, x["slug"], x["token"], x["leader"])


# ---------------------------------------------------------------- stage

def stage_window(ctx) -> tuple[datetime, datetime]:
    """[start, end): registration to stage_end; a confirming stage lasts as long from `confirm_start`. In test mode
    the start is the run's own time, so a test never reads a snapshot recorded before it ran."""
    c = ctx.c
    end1 = c.parse(P["stage_end"])
    if ctx.registered_at is None:
        return ctx.now, max(end1, ctx.now)
    reg = c.read_json(c.LAB / "registry.json", {"experiments": []})
    e = next((x for x in reg.get("experiments", []) if x["id"] == ctx.id), {})
    if e.get("confirm_start"):
        s = c.parse(e["confirm_start"])
        return s, s + (end1 - ctx.registered_at)
    return ctx.registered_at, end1


def first_by_key(rows: list[dict]) -> dict:
    out: dict = {}
    for r in rows:
        out.setdefault(r["key"], r)
    return out


class NeedRead(Exception):
    """A result that rule 7 needs could not be read: processing stops before this snapshot."""


# ---------------------------------------------------------------- the step

def step(ctx) -> dict:
    c = ctx.c
    init(ctx.params)
    start, end = stage_window(ctx)
    s_ts, e_ts = int(start.timestamp()), int(end.timestamp())
    stage = c.iso(start)
    existing = first_by_key(c.read_jsonl(ctx.state / "signals.jsonl"))
    res = first_by_key(c.read_jsonl(ctx.state / "resolved.jsonl"))
    seen = first_by_key(c.read_jsonl(ctx.state / "games.jsonl"))
    cur = c.read_json(ctx.state / "cursor.json", {})
    if cur.get("stage") != stage:
        cur = {"stage": stage, "ts": s_ts, "T": s_ts, "counts": {}}
    counts = Counter(cur.get("counts") or {})
    games = load_games(c)
    last = record_last_ts(c)
    now_ts = int(ctx.now.timestamp())
    n: Counter = Counter()
    reads: dict = {}
    new_sig, new_seen, new_res = [], [], []
    seen_new: set = set()
    # positions decided at snapshots already processed: open from their decision until their result is published
    pos = {r["gid"]: r for r in existing.values()
           if r.get("status") == "fill" and r.get("stage") == stage and r["ts"] <= cur["ts"]}

    def known_result(gid: str) -> dict | None:
        return res.get(gid) or next((r for r in new_res if r["key"] == gid), None)

    def read(x: dict, strict: bool) -> dict | None:
        gid = x["gid"]
        if gid in reads:
            return reads[gid]
        try:
            r = read_result(c, x)
        except Exception as ex:  # noqa: BLE001 - a failed read is retried; rule 7 stops the batch on it
            n["result_read_errors"] += 1
            if strict:
                raise NeedRead(f"{gid}: {ex!r}"[:200]) from ex
            return None
        reads[gid] = r
        if r.get("payout") is not None and not known_result(gid):
            new_res.append({"key": gid, "payout": r["payout"],
                            "published_ts": r["published_ts"] or now_ts,
                            "published_from": "gamma_closedTime" if r["published_ts"] else "first_read",
                            "cid": r.get("cid"), "gamma_price": r.get("gamma_price"), "at": c.iso(ctx.now)})
        return r

    def released(x: dict, T: int, allow_read: bool) -> bool | None:
        """Rule 7: was x's result published at or before T? None = unknown without a read (allow_read False).
        A market that is not closed now, or closed with no closedTime (published at its first read, rule 11, so
        after T), was not published by T."""
        kr = known_result(x["gid"])
        if kr is not None:
            return kr["published_ts"] <= T
        r = reads.get(x["gid"])
        if r is None:
            ended = (games.get(x["gid"]) or {}).get("ended_seen")
            if ended is not None and int(ended) >= T:
                return False                    # the record had not seen the game end by T
            if ended is None and T - x["T"] < P["result_fallback_after_decision_s"]:
                return False
            if not allow_read:
                return None
            r = read(x, strict=True)
        return bool(r.get("published_ts")) and r["published_ts"] <= T

    def free_cash(T: int, reserved: float) -> float:
        open_ = [x for x in pos.values() if x["T"] < T]
        pess = P["bank_usd"] - reserved - sum(x["stake"] for x in open_ if released(x, T, False) is not True)
        if pess >= P["stake_usd"] - EPS:
            return pess
        n["cash_checks_with_reads"] += 1
        return P["bank_usd"] - reserved - sum(x["stake"] for x in open_ if not released(x, T, True))

    stop = None
    processed_to = cur["ts"]
    processed_T = cur.get("T", cur["ts"])
    if last and cur["ts"] < e_ts:
        snaps = load_snaps(c, cur["ts"], last)
        for i, s in enumerate(snaps):
            T = decision_time(s)
            if T + P["fill_max_lag_s"] > last:
                break
            if T <= s_ts or T >= e_ts:
                processed_to, processed_T = int(s["ts"]), T
                if T >= e_ts:
                    break
                continue
            nxt = None
            for s2 in snaps[i + 1:]:
                if int(s2["ts"]) > T:
                    nxt = s2 if int(s2["ts"]) <= T + P["fill_max_lag_s"] else None
                    break
            fill_rows = {int(r[0]): r for r in nxt["rows"]} if nxt else {}
            snap_sig, snap_seen, snap_pos, snap_seen_keys = [], [], {}, set()
            reserved = 0.0
            sn = Counter()
            try:
                for row in sorted(s.get("rows") or [], key=lambda r: int(r[0])):
                    gid = str(int(row[0]))
                    g = games.get(gid)
                    if g is None:
                        sn["rows_unknown_game"] += 1
                        continue
                    if g.get("league") not in P["leagues"] or gid in pos or gid in snap_pos:
                        continue
                    el = eligible(row, s.get("state_ts"))
                    if el is None:
                        continue
                    k, a, b, cs, age = el
                    sn["eligible_rows"] += 1
                    if gid not in seen and gid not in seen_new and gid not in snap_seen_keys:
                        snap_seen.append({"key": gid, "T": T, "league": g.get("league"), "stage": stage})
                        snap_seen_keys.add(gid)
                    lv = side_asks(row, k)
                    if not lv:
                        sn["eligible_no_ask"] += 1
                        continue
                    best = lv[0][0]
                    if not in_band(best):
                        continue
                    key = f"{gid}|{T}"
                    if key in existing:                     # a rerun after a crash: the same decision again
                        x = existing[key]
                        reserved += x.get("order") or 0.0
                        if x.get("status") == "fill":
                            snap_pos[gid] = x
                        sn["signals"] += 1
                        sn["status_" + x.get("status", "?")] += 1
                        continue
                    _, _, depth_d = walk_limit(lv, 0.0)
                    free = free_cash(T, reserved)
                    order = min(P["stake_usd"], free)
                    toks = (g.get("t0"), g.get("t1"))
                    outs = g.get("outcomes") or [None, None]
                    x = {"key": key, "gid": gid, "stage": stage, "T": T, "ts": int(s["ts"]),
                         "league": g.get("league"), "slug": g.get("slug"), "k": k, "leader": outs[k],
                         "token": toks[k], "score": f"{a}-{b}", "period": row[2], "clock_s": cs,
                         "age_s": round(age, 1), "best_ask": best, "depth_d": round(depth_d, 4),
                         "free": round(free, 6)}         # exact under $100; at least this much otherwise
                    if order < P["stake_min_usd"] - EPS:
                        x.update(status="cap", order=0.0)
                    else:
                        reserved += order
                        status, f = try_fill(fill_rows.get(int(gid)), nxt is not None, k, order)
                        x.update(status=status, order=round(order, 6),
                                 ts_f=int(nxt["ts"]) if nxt else None, **f)
                        if status == "fill":
                            rate, ex_ = fee_params(g)
                            x["fee_rate"], x["fee_exp"] = rate, ex_
                            x["fee"] = round(fee_of(rate, ex_, x["price"], x["shares"]), 8)
                            snap_pos[gid] = x
                    snap_sig.append(x)
                    sn["signals"] += 1
                    sn["status_" + x["status"]] += 1
            except NeedRead as ex:
                stop = str(ex)
                break
            new_sig += snap_sig
            new_seen += snap_seen
            seen_new |= snap_seen_keys
            pos.update(snap_pos)
            n.update(sn)
            n["snapshots"] += 1
            processed_to, processed_T = int(s["ts"]), T
    # results of positions whose game ended at least result_after_end_s ago (rule 11)
    todo = []
    for x in pos.values():
        if known_result(x["gid"]):
            continue
        ended = (games.get(x["gid"]) or {}).get("ended_seen")
        due = (now_ts >= int(ended) + P["result_after_end_s"]) if ended is not None else \
            (now_ts >= x["T"] + P["result_fallback_after_decision_s"])
        if due:
            todo.append(x)
    for x in todo[:P["result_max_per_tick"]]:
        read(x, strict=False)
    old_pos = [r for r in existing.values() if r.get("status") == "fill" and r.get("stage") != stage]
    for x in old_pos:                                       # an earlier stage's positions still waiting
        if not known_result(x["gid"]) and now_ts >= x["T"] + P["result_fallback_after_decision_s"]:
            read(x, strict=False)
    add = [x for x in new_sig if x["key"] not in existing]
    if add:
        c.append_jsonl(ctx.state / "signals.jsonl", add)
    add_seen = [x for x in new_seen if x["key"] not in seen]
    if add_seen:
        c.append_jsonl(ctx.state / "games.jsonl", add_seen)
    add_res = [x for x in new_res if x["key"] not in res]
    if add_res:
        c.append_jsonl(ctx.state / "resolved.jsonl", add_res)
    counts.update(n)
    cur.update(ts=processed_to, T=processed_T, counts=dict(counts), record_last_ts=last, at=c.iso(ctx.now))
    c.write_json(ctx.state / "cursor.json", cur)
    out = {"snapshots": n["snapshots"], "signals_new": len(add), "fills_new": sum(1 for x in add if x["status"] == "fill"),
           "results_new": len(add_res), "processed_through": c.iso(processed_T),
           "record_through": c.iso(last) if last else None}
    if stop:
        out["stopped"] = stop
    if n["result_read_errors"]:
        out["result_read_errors"] = n["result_read_errors"]
    sigs = c.read_jsonl(ctx.state / "signals.jsonl")
    resolved = first_by_key(c.read_jsonl(ctx.state / "resolved.jsonl"))
    cp = checkpoint(ctx, start, end, sigs, resolved, cur)
    if cp:
        out["checkpoint"] = cp
    c.append_jsonl(ctx.state / "ticks.jsonl", {"at": c.iso(ctx.now), **{k: v for k, v in out.items() if k != "checkpoint"}})
    return out


# ---------------------------------------------------------------- the book

def binom_cdf(k: int, n: int, p: float) -> float:
    """P(Binomial(n, p) <= k)."""
    if k < 0:
        return 0.0
    if k >= n:
        return 1.0
    if p <= 0:
        return 1.0
    if p >= 1:
        return 0.0
    lp, lq = math.log(p), math.log1p(-p)
    tot = 0.0
    for i in range(k + 1):
        tot += math.exp(math.lgamma(n + 1) - math.lgamma(i + 1) - math.lgamma(n - i + 1) + i * lp + (n - i) * lq)
    return min(1.0, tot)


def luck(pnls: list[float], stakes: list[float], wins_per: list[float], loss_per: list[float], lost: list[bool]):
    """Control: (t, t of the per-game P&L, z of the exact binomial test, q*, losses). t = the smaller of the two."""
    n = len(pnls)
    if n < 2:
        return None, None, None, None, sum(lost)
    m = sum(pnls) / n
    var = sum((x - m) ** 2 for x in pnls) / (n - 1)
    t1 = m / math.sqrt(var / n) if var > 0 else None
    den = sum(s * (w + l) for s, w, l in zip(stakes, wins_per, loss_per))
    qs = sum(s * w for s, w in zip(stakes, wins_per)) / den if den > 0 else None
    L = sum(lost)
    z = None
    if qs is not None:
        pv = binom_cdf(L, n, qs)
        z = ND.inv_cdf(min(max(1.0 - pv, 1e-15), 1 - 1e-15))
    cands = [x for x in (t1, z) if x is not None]
    return (min(cands) if cands else None), t1, z, qs, L


def book(start: datetime, end: datetime, sigs: list[dict], res: dict) -> dict:
    """Per-position P&L at primary and stress costs; a resolved position is a unit; an unresolved one counts at its
    cost (P&L = minus its fee) in the net."""
    s_ts, e_ts = int(start.timestamp()), int(end.timestamp())
    allx = first_by_key(sigs)
    mine = sorted((x for x in allx.values() if x.get("status") == "fill" and s_ts < x["T"] < e_ts),
                  key=lambda x: (x["T"], x["gid"]))
    stress_add = P["stress_add"]
    pnl = stress = pnl600 = 0.0
    units, stakes, wins_per, loss_per, lost = [], [], [], [], []
    by_league, n_league, per_game = Counter(), Counter(), {}
    open_n = 0
    for x in mine:
        r = res.get(x["gid"])
        rate, ex_ = x.get("fee_rate", P["fee_rate_default"]), x.get("fee_exp", P["fee_exponent_default"])
        ps = min(x["price"] + stress_add, 0.999999)
        sh_s = x["stake"] / ps
        fee_s = fee_of(rate, ex_, ps, sh_s)
        p6 = x["stake600"] / x["shares600"] if x.get("shares600") else None
        fee6 = fee_of(rate, ex_, p6, x["shares600"]) if p6 else 0.0
        if r is None:
            v, vs, v6 = -x["fee"], -fee_s, -fee6
            open_n += 1
        else:
            pay = r["payout"]
            v = x["shares"] * pay - x["stake"] - x["fee"]
            vs = sh_s * pay - x["stake"] - fee_s
            v6 = (x["shares600"] * pay - x["stake600"] - fee6) if p6 else 0.0
            units.append(v)
            stakes.append(x["stake"])
            wins_per.append((x["shares"] - x["stake"] - x["fee"]) / x["stake"])
            loss_per.append((x["stake"] + x["fee"]) / x["stake"])
            lost.append(pay < 1.0)
        pnl += v
        stress += vs
        pnl600 += v6
        by_league[x["league"]] += v
        n_league[x["league"]] += 1
        per_game[x["gid"]] = v
    return {"mine": mine, "pnl": pnl, "stress": stress, "pnl600": pnl600, "units": units, "stakes": stakes,
            "wins_per": wins_per, "loss_per": loss_per, "lost": lost, "by_league": dict(by_league),
            "n_league": dict(n_league), "per_game": per_game, "open": open_n}


def processed_days(start: datetime, cur: dict, end: datetime | None = None) -> float:
    """Days of record processed from the stage's start (the flow falsifier's denominator), at most to the end."""
    t = cur.get("T", int(start.timestamp()))
    if end is not None:
        t = min(t, int(end.timestamp()))
    return max(0.0, (t - int(start.timestamp())) / 86400)


def assess(ctx, start: datetime, end: datetime, sigs: list[dict], res: dict, cur: dict) -> dict:
    """protocol.md, Early stop."""
    c = ctx.c
    B = book(start, end, sigs, res)
    bank = P["bank_usd"]
    el = max((min(ctx.now, end) - start).total_seconds() / 86400, 1e-9)
    D = (end - start).total_seconds() / 86400
    t, t1, z, qs, L = luck(B["units"], B["stakes"], B["wins_per"], B["loss_per"], B["lost"])
    n_reg = len(c.read_json(c.LAB / "registry.json", {"experiments": []}).get("experiments", []))
    t_bar = c.luck_bar(max(n_reg, 1)) + P["early_pass_t_add"]
    net = B["pnl"] / bank
    best = max(B["per_game"].values()) if B["per_game"] else 0.0
    wo_best = (B["pnl"] - best) / bank
    nu = len(B["units"])
    early = bool(nu >= P["min_units_for_flags"] and t is not None and t >= t_bar
                 and net >= P["money_bar_monthly"] * el / 30 and wo_best >= P["one_bet_bar_monthly"] * el / 30)
    pdays = processed_days(start, cur, end)
    fpd = len(B["mine"]) / pdays if pdays > 0 else 0.0
    left = max(0.0, (end.timestamp() - cur.get("T", start.timestamp())) / 86400)
    m = sum(B["units"]) / nu if nu else None
    se = (math.sqrt(sum((x - m) ** 2 for x in B["units"]) / (nu - 1)) / math.sqrt(nu)) if nu >= 2 else None
    opt = proj = None
    futile = False
    if m is not None and se is not None and nu >= P["min_units_for_flags"]:
        opt = m + P["futility_se_mult"] * se
        proj = (B["pnl"] + opt * fpd * left) / bank
        futile = proj < P["money_bar_monthly"] * D / 30
    return {"elapsed_days": round(el, 3), "net_pct": net, "net_wo_best_pct": wo_best, "t": t, "t_classic": t1,
            "z_binomial": z, "q_star": qs, "losses": L, "t_bar_early": t_bar, "units": nu, "mean_game_usd": m,
            "optimistic_game_usd": opt, "fills_per_day": fpd, "days_left": round(left, 3),
            "projected_end_net_pct": proj, "early_pass": early, "futile": futile}


def checkpoint(ctx, start, end, sigs, res, cur) -> dict | None:
    """Record the early-stop tests once per checkpoint day of this stage (keys: stage start, day)."""
    c = ctx.c
    el = (ctx.now - start).total_seconds() / 86400
    f = ctx.state / "checkpoints.jsonl"
    have = {(r.get("stage"), r.get("day")) for r in c.read_jsonl(f)}
    due = [k for k in P["checkpoint_days"] if el >= k and (c.iso(start), k) not in have]
    if not due:
        return None
    a = assess(ctx, start, end, sigs, res, cur)
    c.append_jsonl(f, [{"stage": c.iso(start), "day": k, "at": c.iso(ctx.now), **a} for k in due])
    return {"days": due, "early_pass": a["early_pass"], "futile": a["futile"]}


def metrics(ctx) -> dict:
    c = ctx.c
    init(ctx.params)
    start, end = stage_window(ctx)
    stage = c.iso(start)
    sig_rows = c.read_jsonl(ctx.state / "signals.jsonl")
    res_rows = c.read_jsonl(ctx.state / "resolved.jsonl")
    seen_rows = c.read_jsonl(ctx.state / "games.jsonl")
    res = first_by_key(res_rows)
    cur = c.read_json(ctx.state / "cursor.json", {})
    if cur.get("stage") != stage:
        cur = {"stage": stage, "ts": int(start.timestamp()), "T": int(start.timestamp()), "counts": {}}
    B = book(start, end, sig_rows, res)
    bank = P["bank_usd"]
    D = (end - start).total_seconds() / 86400
    el = (min(ctx.now, end) - start).total_seconds() / 86400
    day = max(0, int(el))
    t, t1, z, qs, L = luck(B["units"], B["stakes"], B["wins_per"], B["loss_per"], B["lost"])
    nu = len(B["units"])
    m = sum(B["units"]) / nu if nu else None
    have = bool(B["mine"])
    net = B["pnl"] / bank if have else None
    best_game = max(B["per_game"], key=B["per_game"].get) if B["per_game"] else None
    wo_best = (B["pnl"] - B["per_game"][best_game]) / bank if best_game else None
    pdays = processed_days(start, cur, end)
    fills = len(B["mine"])
    mine_sigs = [x for x in first_by_key(sig_rows).values() if x.get("stage") == stage]
    status = Counter(x.get("status") for x in mine_sigs)
    games_signalled = len({x["gid"] for x in mine_sigs})
    seen_mine = [x for x in seen_rows if x.get("stage") == stage]
    first60 = B["mine"][:P["falsifier_loss_first_n"]]
    lost60 = sum(1 for x in first60 if x["gid"] in res and res[x["gid"]]["payout"] == 0.0)
    flags = []
    if pdays >= P["falsifier_flow_days"] and fills / pdays < P["falsifier_flow_min_per_day"]:
        flags.append("falsified")
    elif lost60 >= P["falsifier_loss_max"]:
        flags.append("falsified")
    cps = [r for r in c.read_jsonl(ctx.state / "checkpoints.jsonl") if r.get("stage") == stage]
    last_cp = max(cps, key=lambda r: r["day"]) if cps else None
    if last_cp and last_cp.get("early_pass"):
        flags.append("early_pass")
    if last_cp and last_cp.get("futile"):
        flags.append("futile")
    if ctx.now >= end:
        flags.append("end")
    if len(sig_rows) != len(first_by_key(sig_rows)) or len(res_rows) != len(res) \
            or len(seen_rows) != len(first_by_key(seen_rows)):
        flags.append("duplicate_rows")
    usd_month = B["pnl"] * 30 / el if (have and el >= 1) else None
    if have:
        head = (f"{net:+.2%} ({B['pnl']:+.0f} $) за {day}/{round(D)} дн; ставок {fills}, "
                f"проиграно {sum(1 for x in B['mine'] if x['gid'] in res and res[x['gid']]['payout'] == 0.0)}")
    else:
        head = f"старт {stage[:10]}; разобрано до {c.iso(cur.get('T'))[:16]}, ставок пока нет"
    n_reg = len(c.read_json(c.LAB / "registry.json", {"experiments": []}).get("experiments", []))
    depths = sorted(x.get("depth_f") or 0.0 for x in B["mine"])
    stakes_all = [x["stake"] for x in B["mine"]]
    resolved_pos = [x for x in B["mine"] if x["gid"] in res]
    mism = sum(1 for x in resolved_pos if res[x["gid"]].get("gamma_price") is not None
               and abs(res[x["gid"]]["gamma_price"] - res[x["gid"]]["payout"]) > 0.01)
    return {
        "headline": head[:70], "day": day, "days": round(D), "units": nu,
        "net_pct": net, "monthly_pct": (net * 30 / el) if (net is not None and el >= 1) else None,
        "bank_usd": bank, "net_usd": round(B["pnl"], 2) if have else None,
        "usd_month": round(usd_month, 2) if usd_month is not None else None,
        "net_stress_usd": round(B["stress"], 2) if have else None,
        "net_stress_pct": B["stress"] / bank if have else None,
        "money_bar_usd": round(bank * P["money_bar_monthly"] * D / 30, 2),
        "one_bet_bar_usd": round(bank * P["one_bet_bar_monthly"] * D / 30, 2),
        "control_net_pct": 0.0, "t": t, "t_classic": t1, "z_binomial": z, "q_star": qs,
        "luck_bar_now": c.luck_bar(max(n_reg, 1)),
        "losses": L, "loss_rate": (L / nu) if nu else None, "lost_in_first_60": lost60,
        "mean_game_usd": m, "net_wo_best_pct": wo_best, "best_game": best_game,
        "pnl_by_league": {k: round(v, 2) for k, v in sorted(B["by_league"].items())},
        "positions_by_league": dict(sorted(B["n_league"].items())),
        "positions": fills, "open_positions": B["open"], "resolved": len(resolved_pos),
        "win_rate": (sum(1 for x in resolved_pos if res[x["gid"]]["payout"] == 1.0) / len(resolved_pos))
        if resolved_pos else None,
        "mean_fill": (sum(x["stake"] for x in B["mine"]) / sum(x["shares"] for x in B["mine"])) if have else None,
        "largest_stake_usd": max(stakes_all, default=None),
        "mean_stake_usd": (sum(stakes_all) / len(stakes_all)) if stakes_all else None,
        "capacity": {"median_depth_under_limit_usd": depths[len(depths) // 2] if depths else None,
                     "share_fills_600_fits": (sum(1 for d in depths if d >= P["capacity_probe_usd"] - EPS) / len(depths))
                     if depths else None,
                     "net_usd_at_600": round(B["pnl600"], 2) if have else None},
        "fills_per_day": (fills / pdays) if pdays > 0 else None,
        "fill_share": (status.get("fill", 0) / sum(status.values())) if status else None,
        "signals": sum(status.values()), "signal_status": dict(status), "games_signalled": games_signalled,
        "games_eligible": len(seen_mine),
        "games_eligible_per_day": (len(seen_mine) / pdays) if pdays > 0 else None,
        "processed_days": round(pdays, 3), "processed_through": c.iso(cur.get("T")),
        "record_through": c.iso(cur.get("record_last_ts")) if cur.get("record_last_ts") else None,
        "result_mismatches": mism, "counts": cur.get("counts") or {},
        "checkpoint": last_cp, "stage_start": stage, "stage_end": c.iso(end), "flags": flags}
