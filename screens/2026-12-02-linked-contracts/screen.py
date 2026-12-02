"""Screen 29 (2026-12-02): linked contracts on Kalshi, crossed nested strike ladders. Rules: PROTOCOL.md (numbered
rules 1-12); numbers: params.json.

    --run screens 2026-12-02-linked-contracts/screen.py list      # series fees and the settled ladder markets
    --run screens 2026-12-02-linked-contracts/screen.py candles   # hourly quotes per event; exit 3 until complete
    --run screens 2026-12-02-linked-contracts/screen.py sim       # signals, fills, P&L -> results.json

Downloads go to logs/ (git-ignored), one compressed file per listing slice and per event, written atomically, so a cut
run resumes where it stopped. `list` stores results but prints none; only `sim` scores positions."""
from __future__ import annotations

import bisect
import gzip
import heapq
import json
import math
import re
import statistics as st
import sys
import time
from collections import Counter, defaultdict
from concurrent.futures import ThreadPoolExecutor
from datetime import datetime, timezone

from lab import common as c

HERE = c.ROOT / "screens" / "2026-12-02-linked-contracts"
LOGS = c.ROOT / "logs" / "screen-2026-12-02-linked-contracts"
K = "https://api.elections.kalshi.com/trade-api/v2"
HOST = "api.elections.kalshi.com"
P = json.loads((HERE / "params.json").read_text())
H = 3600
UP = {"greater", "greater_or_equal"}
DOWN = {"less", "less_or_equal"}
NUM = re.compile(r"[-+]?\$?\d[\d,]*(?:\.\d+)?")          # rule 2
SAFE = re.compile(r"[^A-Za-z0-9._-]")
T_LIMIT_S = 17.5 * 60                                     # tick.py stops a --run at 20 minutes


def ts(s) -> int:
    return int(c.parse(s).timestamp())


W0, W1, C0 = ts(P["decision_from"]), ts(P["decision_to"]), ts(P["candles_from"])
DELAY = int(P["fill_delay_s"])
BANK = float(P["bank_usd"])
SCALE = P["month_days"] / P["days"]


def wgz(path, obj) -> None:
    path.parent.mkdir(parents=True, exist_ok=True)
    tmp = path.with_suffix(path.suffix + ".tmp")
    tmp.write_bytes(gzip.compress(json.dumps(obj, separators=(",", ":")).encode()))
    tmp.replace(path)


def rgz(path):
    return json.loads(gzip.decompress(path.read_bytes()))


def fl(v):
    return None if v in (None, "") else float(v)


def rate() -> None:
    # Kalshi basic tier: 20 reads a second published (docs.kalshi.com, rate limits); the market listing and the batch
    # candle route drew HTTP 429 above about 4 a second (LEARNINGS, 2026-11-30), so params.json rate_per_s (4.0).
    c.set_rate(HOST, float(P["rate_per_s"]))


def get_retry(url: str, **q):
    for k in range(6):
        try:
            return c.get(url, **q)
        except Exception:  # noqa: BLE001 - retried in place; a final failure is reported, never cached
            if k == 5:
                raise
            time.sleep(5 * (k + 1))


# ---------- list ----------

def series_all() -> dict:
    p = LOGS / "series.json.gz"
    if p.exists():
        return rgz(p)
    out, cur = {}, None
    for _ in range(60):
        q = {"limit": 1000}
        if cur:
            q["cursor"] = cur
        r = get_retry(f"{K}/series", **q)
        for s in r.get("series") or []:
            out[s["ticker"]] = {"cat": s.get("category") or "", "ft": s.get("fee_type") or "",
                                "m": s.get("fee_multiplier")}
        cur = r.get("cursor")
        if not cur or not r.get("series"):
            break
    wgz(p, out)
    return out


def first_decision(op: int, cl: int):
    """Rule 3 for one market: the first full UTC hour H >= W0 with open < H and H + 1 h < close, or None before W1."""
    h = max(W0, (op // H + 1) * H)
    return h if (h < W1 and h + DELAY < cl) else None


def glist_slice(a: int):
    p = LOGS / "glist" / f"{a}.json.gz"
    if p.exists():
        return "skip"
    b = a + 6 * H - 1
    rows, n_all, cur = [], 0, None
    try:
        for _ in range(3000):
            q = {"status": "settled", "mve_filter": "exclude", "min_close_ts": a, "max_close_ts": b, "limit": 1000}
            if cur:
                q["cursor"] = cur
            r = get_retry(f"{K}/markets", **q)
            ms = r.get("markets") or []
            for m in ms:
                n_all += 1
                stp = m.get("strike_type")
                if stp not in UP | DOWN or (m.get("market_type") or "binary") != "binary":
                    continue
                kk = m.get("floor_strike") if stp in UP else m.get("cap_strike")
                if kk is None or not m.get("open_time") or not m.get("close_time"):
                    continue
                op, cl = ts(m["open_time"]), ts(m["close_time"])
                if not (W0 <= cl < W1) or first_decision(op, cl) is None:
                    continue
                sv = m.get("settlement_value_dollars")
                rows.append({"t": m["ticker"], "ev": m["event_ticker"], "st": stp, "k": float(kk),
                             "rk": NUM.sub("#", m.get("rules_primary") or "").strip(),
                             "cs": json.dumps(m.get("custom_strike"), sort_keys=True),
                             "op": op, "cl": cl, "r": m.get("result") or "", "sv": fl(sv),
                             "set": ts(m["settlement_ts"]) if m.get("settlement_ts") else None})
            cur = r.get("cursor")
            if not cur or not ms:
                break
    except Exception as e:  # noqa: BLE001 - not cached, so a rerun fills it
        return f"error {repr(e)[:120]}"
    wgz(p, {"rows": rows, "n_all": n_all})
    return len(rows)


def phase_list() -> int:
    rate()
    ser = series_all()
    slices = list(range(W0, W1, 6 * H))
    t0, res = time.monotonic(), Counter()
    with ThreadPoolExecutor(max_workers=4) as ex:
        for out in ex.map(glist_slice, slices):
            res["skip" if out == "skip" else "error" if isinstance(out, str) else "done"] += 1
    print(f"listing: {len(slices)} slices {dict(res)} in {time.monotonic() - t0:.0f} s")
    if res["error"]:
        print("some slices failed; rerun `screen.py list`")
        return 3
    seen, n_all = {}, 0
    for p in sorted((LOGS / "glist").glob("*.json.gz")):
        d = rgz(p)
        n_all += d["n_all"]
        for x in d["rows"]:
            seen.setdefault(x["t"], x)
    groups = defaultdict(list)
    for x in seen.values():
        groups[(x["ev"], x["st"], x["rk"], x["cs"])].append(x)
    events, dropped, n_mk = defaultdict(list), 0, 0
    for key, xs in groups.items():
        if len(xs) < 2:
            continue
        ks = [x["k"] for x in xs]
        if len(set(ks)) != len(ks):
            dropped += 1
            continue
        xs.sort(key=lambda x: x["k"], reverse=key[1] in DOWN)   # B before A: A always comes later (rule 3)
        xs = [{k: v for k, v in x.items() if k not in ("rk", "cs")} for x in xs]
        events[key[0]].append({"st": key[1], "m": xs})
        n_mk += len(xs)
    out, n_req = {}, 0
    for ev, gs in events.items():
        ms = [x for g in gs for x in g["m"]]
        a = max(C0, min(x["op"] for x in ms) // H * H)
        b = min(W1, -(-max(x["cl"] for x in ms) // H) * H)
        hours = max(1, (b - a) // H) + 1
        per = max(1, min(int(P["max_tickers_per_request"]), int(P["max_ticker_periods_per_request"]) // hours))
        n_req += -(-len(ms) // per)
        s = ev.split("-")[0]
        out[ev] = {"s": s, "cat": (ser.get(s) or {}).get("cat", ""), "mult": (ser.get(s) or {}).get("m"),
                   "win": [a, b], "per": per, "groups": gs}
    wgz(LOGS / "ladders.json.gz", out)
    cats = Counter(v["cat"] for v in out.values())
    print(f"settled non-parlay markets closing in the window: {n_all}; eligible nested-type markets: {len(seen)}")
    print(f"ladder groups: {sum(len(v['groups']) for v in out.values())} in {len(out)} events, {n_mk} markets; "
          f"groups dropped for a repeated strike: {dropped}")
    print(f"events by category: {dict(cats.most_common())}")
    print(f"candle requests needed: {n_req}")
    return 0


# ---------- candles ----------

def fetch_event(item):
    ev, info = item
    p = LOGS / "candles" / f"{SAFE.sub('_', ev)}.json.gz"
    if p.exists():
        return "skip"
    ms = sorted({x["t"] for g in info["groups"] for x in g["m"]})
    a, b = info["win"]
    per, out = info["per"], {}
    try:
        for i in range(0, len(ms), per):
            ch = ms[i:i + per]
            r = get_retry(f"{K}/markets/candlesticks", market_tickers=",".join(ch), start_ts=a, end_ts=b,
                          period_interval=60)
            for m in r.get("markets") or []:
                seq = []
                for cd in m.get("candlesticks") or []:
                    e = cd.get("end_period_ts")
                    if e is None:
                        continue
                    seq.append([int(e), fl((cd.get("yes_bid") or {}).get("close_dollars")),
                                fl((cd.get("yes_ask") or {}).get("close_dollars"))])
                seq.sort(key=lambda z: z[0])
                out[m.get("market_ticker")] = seq
    except Exception as e:  # noqa: BLE001 - not cached, so a rerun fills it
        return f"error {repr(e)[:120]}"
    wgz(p, out)
    return "done"


def phase_candles() -> int:
    rate()
    lad = rgz(LOGS / "ladders.json.gz")
    items = sorted(lad.items())
    t0, res = time.monotonic(), Counter()
    with ThreadPoolExecutor(max_workers=8) as ex:
        for out in ex.map(fetch_event, items):
            res["skip" if out == "skip" else "done" if out == "done" else "error"] += 1
            if time.monotonic() - t0 > T_LIMIT_S:
                print("time limit near; stopping (rerun `screen.py candles` to resume)")
                break
    have = {p.name for p in (LOGS / "candles").glob("*.json.gz")}
    missing = sum(1 for ev, _ in items if f"{SAFE.sub('_', ev)}.json.gz" not in have)
    print(f"candles: {len(items)} events, this run {dict(res)}, still missing {missing}, "
          f"{time.monotonic() - t0:.0f} s")
    return 3 if missing else 0


# ---------- sim ----------

def fee_round(p: float, mult: float) -> float:
    """Rule 5: one contract's taker fee, rounded up to the cent."""
    return math.ceil(100 * P["fee_rate"] * mult * p * (1 - p) - 1e-9) / 100


def fee_exact(p: float, mult: float) -> float:
    return P["fee_rate"] * mult * p * (1 - p)


class Quotes:
    """Rule 4: the closing YES bid and ask of the last hourly candle ending at or before T."""

    def __init__(self, seq: list):
        self.ends = [z[0] for z in seq]
        self.seq = seq

    def at(self, t: int):
        i = bisect.bisect_right(self.ends, t) - 1
        if i < 0:
            return None, None
        _, b, a = self.seq[i]
        return (b if b is not None and 0 < b < 1 else None), (a if a is not None and 0 < a < 1 else None)


def pay(m: dict, worst: float, counters: Counter) -> float:
    """Rule 11; `worst` is the pair's worst case for this leg (0 for B, 1 for A) when no settlement is known."""
    if m["r"] == "yes":
        return 1.0
    if m["r"] == "no":
        return 0.0
    if m["sv"] is not None:
        return float(m["sv"])
    counters["unknown_settlement"] += 1
    return worst


def sim_group(g: dict, qs: dict, mult: float, fee, step_h: int, counters: Counter, eh: set | None) -> list[dict]:
    """Rules 3 and 6-9 on one ladder group. Markets are ordered so that A always comes after B."""
    ms = g["m"]
    used = set()
    fills = []
    first = min(first_decision(x["op"], x["cl"]) or W1 for x in ms)
    last = max(x["cl"] for x in ms)
    hh = first
    while hh < W1 and hh + DELAY < last:
        if (hh // H) % step_h:
            hh += H
            continue
        live = [i for i, x in enumerate(ms) if x["op"] < hh and hh + DELAY < x["cl"]]
        if len(live) >= 2:
            if eh is not None:
                eh.add((g["ev"], hh))
            dq = {}
            for i in live:
                if ms[i]["t"] in used:
                    continue
                b, a = qs[ms[i]["t"]].at(hh) if ms[i]["t"] in qs else (None, None)
                dq[i] = (b - fee(b, mult) if b is not None else None, a + fee(a, mult) if a is not None else None, b, a)
            sig = []
            pref = math.inf
            seen_b = []
            for j in sorted(dq):
                d_a = dq[j][0]
                if d_a is not None and pref < d_a:
                    for i in seen_b:
                        if dq[i][1] < d_a:
                            sig.append((d_a - dq[i][1], ms[j]["t"], ms[i]["t"], j, i))
                if dq[j][1] is not None:
                    seen_b.append(j)
                    pref = min(pref, dq[j][1])
            counters["signals"] += len(sig)
            sig.sort(key=lambda z: (-z[0], z[1], z[2]))
            taken = set()
            for g0, _, _, j, i in sig:
                if j in taken or i in taken:
                    continue
                taken.update((j, i))
                counters["selected"] += 1
                A, B = ms[j], ms[i]
                bA, _ = qs[A["t"]].at(hh + DELAY)
                _, aB = qs[B["t"]].at(hh + DELAY)
                if bA is None or aB is None:
                    counters["nofill_quote_gone"] += 1
                    continue
                g1 = bA - aB - fee(aB, mult) - fee(bA, mult)
                if g1 <= 0:
                    counters["nofill_uncrossed"] += 1
                    continue
                used.update((A["t"], B["t"]))
                cost = aB + (1 - bA) + fee(aB, mult) + fee(bA, mult)
                pB, pA = pay(B, 0.0, counters), pay(A, 1.0, counters)
                payout = pB + 1 - pA
                sA, sB = aB + P["stress_per_leg_usd"], bA - P["stress_per_leg_usd"]   # stress: each leg 1¢ worse
                cost_s = sA + (1 - sB) + fee(sA, mult) + fee(sB, mult)
                cost_u = aB + (1 - bA) + fee_exact(aB, mult) + fee_exact(bA, mult)
                pers = 0
                t2 = hh + 2 * H
                while pers < P["persistence_cap_h"] and t2 < min(A["cl"], B["cl"]):
                    b2, _ = qs[A["t"]].at(t2)
                    _, a2 = qs[B["t"]].at(t2)
                    if b2 is None or a2 is None or b2 - a2 - fee(a2, mult) - fee(b2, mult) <= 0:
                        break
                    pers += 1
                    t2 += H
                ret = max((x["set"] if x["set"] else x["cl"] + P["cash_return_fallback_s"]) for x in (A, B))
                fills.append({"ev": g["ev"], "s": g["s"], "cat": g["cat"], "H": hh, "A": A["t"], "B": B["t"],
                              "kA": A["k"], "kB": B["k"], "g0": round(g0, 4), "g1": round(g1, 4), "bA": bA, "aB": aB,
                              "cost": cost, "payout": payout, "pnl": payout - cost, "pnl_s": payout - cost_s,
                              "pnl_u": payout - cost_u, "between": int(pB == 1 and pA == 0),
                              "nest_break": int(pA == 1 and pB == 0), "pers": pers, "ret": ret,
                              "rA": A["r"], "rB": B["r"]})
        hh += H
    return fills


def cash_pass(fills: list[dict], counters: Counter) -> list[dict]:
    """Rule 10: cash, in order of the fill hour, then rule 7's order."""
    fills.sort(key=lambda f: (f["H"], -f["g0"], f["A"], f["B"]))
    cash, heap, kept = BANK, [], []
    for f in fills:
        t = f["H"] + DELAY
        while heap and heap[0][0] <= t:
            cash += heapq.heappop(heap)[1]
        if cash < f["cost"]:
            counters["cash_skips"] += 1
            continue
        cash -= f["cost"]
        heapq.heappush(heap, (f["ret"], f["payout"]))
        kept.append(f)
    return kept


def tval(xs: list[float]) -> float:
    if len(xs) < 2:
        return 0.0
    m = sum(xs) / len(xs)
    sd = st.stdev(xs)
    if sd == 0:
        return float(P["t_no_spread_positive"]) if m > 0 else 0.0
    return m / (sd / math.sqrt(len(xs)))


def pct(x: float) -> float:
    return 100 * x / BANK * SCALE


def day(t: int) -> str:
    return datetime.fromtimestamp(t, timezone.utc).strftime("%Y-%m-%d")


def summary(fills: list[dict], key: str = "pnl") -> dict:
    units = defaultdict(float)
    for f in fills:
        units[(f["s"], day(f["H"]))] += f[key]
    tot = sum(f[key] for f in fills)
    return {"fills": len(fills), "units": len(units), "usd": round(tot, 4), "pct_month": round(pct(tot), 4),
            "t": round(tval(list(units.values())), 3)}


def phase_sim() -> int:
    lad = rgz(LOGS / "ladders.json.gz")
    paths = {ev: LOGS / "candles" / f"{SAFE.sub('_', ev)}.json.gz" for ev in lad}
    missing = sum(1 for p in paths.values() if not p.exists())
    if missing:
        print(f"{missing} events have no candles yet; run `screen.py candles` until it exits 0")
        return 3
    n_mk = sum(len(g["m"]) for v in lad.values() for g in v["groups"])
    n_q, eh = 0, set()
    raw = {"main": [], "tick": [], "unr": []}
    cnt, cnt_tick, cnt_u = Counter(), Counter(), Counter()
    tick_h = int(P["tick_grid_h"])
    for ev in sorted(lad):                    # one event's quotes in memory at a time
        info = lad[ev]
        qs = {t: Quotes(seq) for t, seq in rgz(paths[ev]).items()}
        n_q += sum(1 for q in qs.values() if q.ends)
        mult = float(info["mult"] if info["mult"] is not None else P["default_fee_multiplier"])
        for g in info["groups"]:
            gg = {"m": g["m"], "ev": ev, "s": info["s"], "cat": info["cat"]}
            raw["main"] += sim_group(gg, qs, mult, fee_round, 1, cnt, eh)
            raw["tick"] += sim_group(gg, qs, mult, fee_round, tick_h, cnt_tick, None)
            raw["unr"] += sim_group(gg, qs, mult, fee_exact, 1, cnt_u, None)
    ev_hours = len(eh)
    fills = cash_pass(raw["main"], cnt)
    fills_tick = cash_pass(raw["tick"], cnt_tick)
    fills_u = cash_pass(raw["unr"], cnt_u)
    units = defaultdict(float)
    units_s = defaultdict(float)
    for f in fills:
        units[(f["s"], day(f["H"]))] += f["pnl"]
        units_s[(f["s"], day(f["H"]))] += f["pnl_s"]
    tot = sum(f["pnl"] for f in fills)
    tot_s = sum(f["pnl_s"] for f in fills)
    t = tval(list(units.values()))

    def without(keyf) -> tuple[float, str | None]:
        g = defaultdict(float)
        for f in fills:
            g[keyf(f)] += f["pnl"]
        if not g:
            return 0.0, None
        k = max(g, key=lambda x: g[x])
        return pct(tot - g[k]), str(k)

    wo = {"unit": without(lambda f: (f["s"], day(f["H"]))), "series": without(lambda f: f["s"]),
          "event": without(lambda f: f["ev"]), "date": without(lambda f: day(f["H"]))}
    wo_min = min(v[0] for v in wo.values()) if fills else 0.0
    us = list(units_s.values())
    m_s = sum(us) / len(us) if us else 0.0
    sd_s = st.stdev(us) if len(us) >= 2 else None
    need = (((P["luck_bar_next_registration"] + 0.84) * sd_s / m_s) ** 2) if (sd_s and m_s > 0) else None
    rate_u = len(units) / P["days"]
    by_cat = defaultdict(lambda: Counter())
    by_ser = defaultdict(lambda: Counter())
    for f in fills:
        for d_, k in ((by_cat, f["cat"]), (by_ser, f["s"])):
            d_[k]["fills"] += 1
            d_[k]["usd"] += f["pnl"]
            d_[k]["between"] += f["between"]
    date_units = defaultdict(float)
    for f in fills:
        date_units[day(f["H"])] += f["pnl"]
    pers = Counter(min(f["pers"], 48) for f in fills)
    metrics = {
        "units": len(units),
        "t": round(t, 4),
        "pct_month": round(pct(tot), 4),
        "stress_pct_month": round(pct(tot_s), 4),
        "pct_month_without_best": round(wo_min, 4),
    }
    info = {
        "markets_in_ladders": n_mk, "markets_with_candles": n_q, "events": len(lad),
        "ladder_event_hours": ev_hours, "signals": cnt["signals"], "selected": cnt["selected"],
        "fills": len(fills), "nofill_quote_gone": cnt["nofill_quote_gone"],
        "nofill_uncrossed": cnt["nofill_uncrossed"], "cash_skips": cnt["cash_skips"],
        "unknown_settlement": cnt["unknown_settlement"],
        "signal_rate_per_1000_event_hours": round(1000 * cnt["signals"] / ev_hours, 3) if ev_hours else None,
        "survival": round(len(fills) / cnt["selected"], 4) if cnt["selected"] else None,
        "usd_primary": round(tot, 4), "usd_stress": round(tot_s, 4),
        "usd_unrounded_fee_same_fills": round(sum(f["pnl_u"] for f in fills), 4),
        "locked_usd": round(sum(f["g1"] for f in fills), 4),
        "between_usd": float(sum(f["between"] for f in fills)),
        "nest_breaks": sum(f["nest_break"] for f in fills),
        "mean_gain_decision": round(st.mean(f["g0"] for f in fills), 4) if fills else None,
        "mean_gain_fill": round(st.mean(f["g1"] for f in fills), 4) if fills else None,
        "without_best": {k: {"pct_month": round(v[0], 4), "removed": v[1]} for k, v in wo.items()},
        "t_by_date": round(tval(list(date_units.values())), 3), "dates": {k: round(v, 4) for k, v in
                                                                          sorted(date_units.items())},
        "by_category": {k: {"fills": v["fills"], "usd": round(v["usd"], 4), "between": v["between"]}
                        for k, v in sorted(by_cat.items(), key=lambda kv: -kv[1]["fills"])},
        "by_series_top20": {k: {"fills": v["fills"], "usd": round(v["usd"], 4), "between": v["between"]}
                            for k, v in sorted(by_ser.items(), key=lambda kv: -kv[1]["fills"])[:20]},
        "persistence_hours": dict(sorted(pers.items())),
        "stress_unit_mean_usd": round(m_s, 5), "stress_unit_sd_usd": round(sd_s, 5) if sd_s else None,
        "units_needed_forward": round(need, 1) if need else None, "units_per_day": round(rate_u, 3),
        "stage_days_needed": round(need / rate_u, 1) if (need and rate_u) else None,
        "tick_grid": {"step_h": P["tick_grid_h"], **summary(fills_tick), "signals": cnt_tick["signals"],
                      "selected": cnt_tick["selected"]},
        "unrounded_fee_rule": {**summary(fills_u), "signals": cnt_u["signals"], "selected": cnt_u["selected"],
                               "stress_usd": round(sum(f["pnl_s"] for f in fills_u), 4)},
    }
    wgz(HERE / "fills.json.gz", fills)
    c.write_json(HERE / "results.json", {"metrics": metrics, "info": info, "protocol_sha256": c.sha256(HERE / "PROTOCOL.md"),
                                         "at": c.iso(c.now())})
    print(json.dumps(metrics))
    print(json.dumps({k: info[k] for k in ("events", "markets_in_ladders", "markets_with_candles",
                                           "ladder_event_hours", "signals", "selected", "fills", "survival",
                                           "usd_primary", "usd_stress", "nest_breaks", "cash_skips")}))
    return 0


def main() -> int:
    ph = sys.argv[1] if len(sys.argv) > 1 else ""
    if ph == "list":
        return phase_list()
    if ph == "candles":
        return phase_candles()
    if ph == "sim":
        return phase_sim()
    print(__doc__)
    return 2


if __name__ == "__main__":
    sys.exit(main())
