"""Screen 28 (2026-11-30): the YES premium on Kalshi. Rules: PROTOCOL.md in this folder (hash logged at every phase).

    --run screens 2026-11-30-kalshi-yes-premium/screen.py list K N     # shard K of N: settled markets per series
    --run screens 2026-11-30-kalshi-yes-premium/screen.py quotes K N   # shard K of N: hourly quotes at each T
    --run screens 2026-11-30-kalshi-yes-premium/screen.py sim          # the verdict (reads outcomes)

Downloads go to logs/ (git-ignored), one compressed file per series or quote chunk, written atomically, so a cut run
resumes where it stopped. The list phase stores outcomes but prints none; only `sim` compares prices with results."""
from __future__ import annotations

import gzip
import hashlib
import json
import math
import statistics as st
import sys
import time
from collections import Counter, defaultdict
from concurrent.futures import ThreadPoolExecutor
from datetime import datetime, timezone

from lab import common as c

K = "https://api.elections.kalshi.com/trade-api/v2"
HOST = "api.elections.kalshi.com"
HERE = c.ROOT / "screens" / "2026-11-30-kalshi-yes-premium"
LOGS = c.ROOT / "logs" / "screen-2026-11-30-kalshi-yes-premium"
H = 3600
EXCL = {"Crypto", "Financials", "Commodities", "Exotics"}


def ts(s) -> int:
    return int(c.parse(s).timestamp())


E0, E1 = ts("2026-11-06T00:00:00Z"), ts("2026-11-28T00:00:00Z")
CL0, CL1 = ts("2026-11-04T00:00:00Z"), ts("2026-11-29T00:00:00Z")
LO, HI, MAXSPREAD, N_CT, CAP, BANK, BAR = 0.85, 0.98, 0.05, 5, 200, 1000.0, 2.58


def log_hash(phase: str) -> None:
    c.append_jsonl(HERE / "protocol-hashes.jsonl", {"phase": phase, "at": c.iso(c.now()),
                                                     "sha256": c.sha256(HERE / "PROTOCOL.md")})


def wgz(path, obj) -> None:
    path.parent.mkdir(parents=True, exist_ok=True)
    tmp = path.with_suffix(path.suffix + ".tmp")
    tmp.write_bytes(gzip.compress(json.dumps(obj, separators=(",", ":")).encode()))
    tmp.replace(path)


def rgz(path):
    return json.loads(gzip.decompress(path.read_bytes()))


def shard_rate(n: int) -> None:
    # Kalshi basic tier: 200 read tokens a second at 10 tokens a request = 20 requests/s (docs.kalshi.com, "Rate Limits
    # and Tiers"). N processes share it: 18/s in all, 90% of the published limit.
    c.set_rate(HOST, 18.0 / max(n, 1))


# ---------- list ----------

def series_all() -> list[dict]:
    p = LOGS / "series.json.gz"
    if p.exists():
        return rgz(p)
    out, cursor = [], None
    for _ in range(50):
        q = {"limit": 1000}
        if cursor:
            q["cursor"] = cursor
        r = c.get(f"{K}/series", **q)
        out += [{"t": s["ticker"], "cat": s.get("category") or "", "ft": s.get("fee_type") or "",
                 "m": s.get("fee_multiplier")} for s in r.get("series", [])]
        cursor = r.get("cursor")
        if not cursor or not r.get("series"):
            break
    wgz(p, out)
    return out


def decision_hour(op: int, e: int, cl: int):
    """Rule 1: the first full hour at or after max(open + 1 h, E − 24 h); None unless T ≤ E − 6 h and T < close."""
    base = max(op + H, e - 24 * H)
    t = -(-base // H) * H
    return t if (t <= e - 6 * H and t < cl) else None


def list_one(s: dict):
    p = LOGS / "list" / f"{s['t']}.json.gz"
    if p.exists():
        return "skip"
    rows, n_all, cursor = [], 0, None
    try:
        for _ in range(200):
            q = {"series_ticker": s["t"], "status": "settled", "limit": 1000, "min_close_ts": CL0, "max_close_ts": CL1}
            if cursor:
                q["cursor"] = cursor
            r = c.get(f"{K}/markets", **q)
            ms = r.get("markets", [])
            for m in ms:
                n_all += 1
                if m.get("market_type", "binary") != "binary" or not m.get("expected_expiration_time"):
                    continue
                e = ts(m["expected_expiration_time"])
                if not (E0 <= e < E1) or not m.get("open_time") or not m.get("close_time"):
                    continue
                t = decision_hour(ts(m["open_time"]), e, ts(m["close_time"]))
                if t is None:
                    continue
                sv = m.get("settlement_value_dollars")
                rows.append({"t": m["ticker"], "ev": m["event_ticker"], "s": s["t"], "cat": s["cat"], "ft": s["ft"],
                             "m": s["m"], "E": e, "T": t, "r": m.get("result") or "",
                             "sv": None if sv in (None, "") else float(sv),
                             "st": ts(m["settlement_ts"]) if m.get("settlement_ts") else None})
            cursor = r.get("cursor")
            if not cursor or not ms:
                break
    except Exception as e:  # noqa: BLE001 - not cached, so a rerun fills it
        return f"error {repr(e)[:120]}"
    wgz(p, {"rows": rows, "n_all": n_all})
    return len(rows)


def glist_slice(a: int, sermap: dict):
    """The same universe through the exchange-wide listing (parlays excluded by `mve_filter`), one 6-hour slice of
    close times: Kalshi answered the per-series route at about 4 requests a second (HTTP 429 above), so 15,000
    mostly empty series would take an hour, while full pages of 1,000 markets cover the window in a few thousand."""
    p = LOGS / "glist" / f"{a}.json.gz"
    if p.exists():
        return "skip"
    b = a + 6 * H - 1
    rows, n_all, cursor = [], 0, None
    try:
        for _ in range(2000):
            q = {"status": "settled", "limit": 1000, "min_close_ts": a, "max_close_ts": b, "mve_filter": "exclude"}
            if cursor:
                q["cursor"] = cursor
            r = None
            for k in range(6):          # a failed page is retried in place, so the slice's cursor chain survives
                try:
                    r = c.get(f"{K}/markets", **q)
                    break
                except Exception:  # noqa: BLE001
                    if k == 5:
                        raise
                    time.sleep(5 * (k + 1))
            ms = r.get("markets", [])
            for m in ms:
                n_all += 1
                s = sermap.get(m["event_ticker"].split("-")[0])
                if not s or s["cat"] in EXCL:
                    continue
                if m.get("market_type", "binary") != "binary" or not m.get("expected_expiration_time"):
                    continue
                e = ts(m["expected_expiration_time"])
                if not (E0 <= e < E1) or not m.get("open_time") or not m.get("close_time"):
                    continue
                t = decision_hour(ts(m["open_time"]), e, ts(m["close_time"]))
                if t is None:
                    continue
                sv = m.get("settlement_value_dollars")
                rows.append({"t": m["ticker"], "ev": m["event_ticker"], "s": s["t"], "cat": s["cat"], "ft": s["ft"],
                             "m": s["m"], "E": e, "T": t, "r": m.get("result") or "",
                             "sv": None if sv in (None, "") else float(sv),
                             "st": ts(m["settlement_ts"]) if m.get("settlement_ts") else None})
            cursor = r.get("cursor")
            if not cursor or not ms:
                break
    except Exception as e:  # noqa: BLE001 - not cached, so a rerun fills it
        return f"error {repr(e)[:120]}"
    wgz(p, {"rows": rows, "n_all": n_all})
    return len(rows)


def phase_glist(k: int, n: int) -> None:
    log_hash(f"glist {k}/{n}")
    # Kalshi's listing route sustained about 4 requests a second in all (more drew HTTP 429: it costs more read
    # tokens than the default 10 of the 200 a second the basic tier allows), so the shards share 4.4 a second.
    c.set_rate(HOST, 4.4 / max(n, 1))
    sermap = {s["t"]: s for s in series_all()}
    slices = list(range(CL0, CL1, 6 * H))
    mine = [a for i, a in enumerate(slices) if i % n == k]
    t0, res = time.monotonic(), Counter()
    with ThreadPoolExecutor(max_workers=4) as ex:
        for out in ex.map(lambda a: glist_slice(a, sermap), mine):
            res["skip" if out == "skip" else "error" if isinstance(out, str) else "done"] += 1
            if isinstance(out, int):
                res["rows"] += out
    print(f"glist shard {k}/{n}: {len(mine)} slices, {dict(res)}, {time.monotonic() - t0:.0f} s")


def phase_list(k: int, n: int) -> None:
    log_hash(f"list {k}/{n}")
    shard_rate(n)
    ser = [s for s in series_all() if s["cat"] not in EXCL]
    mine = [s for i, s in enumerate(sorted(ser, key=lambda x: x["t"])) if i % n == k]
    t0, res = time.monotonic(), Counter()
    with ThreadPoolExecutor(max_workers=12) as ex:
        for i, out in enumerate(ex.map(list_one, mine)):
            res["skip" if out == "skip" else "error" if isinstance(out, str) else "done"] += 1
            if isinstance(out, int):
                res["rows"] += out
            if time.monotonic() - t0 > 17.5 * 60:
                print("time limit near; stopping (rerun to resume)")
                break
    print(f"list shard {k}/{n}: {len(mine)} series, {dict(res)}, {time.monotonic() - t0:.0f} s")


# ---------- quotes ----------

def candidates() -> list[dict]:
    """Candidate markets from the exchange-wide listing (complete once all 100 slices exist), deduplicated by ticker."""
    seen = {}
    for p in sorted((LOGS / "glist").glob("*.json.gz")):
        for x in rgz(p)["rows"]:
            seen.setdefault(x["t"], x)
    rows = list(seen.values())
    rows.sort(key=lambda x: (x["T"], x["t"]))
    return rows


def chunks(rows: list[dict]) -> list[list[dict]]:
    """Consecutive rows (sorted by T), at most 100 a chunk and (span + 24 h) × tickers ≤ 10,000 hourly periods."""
    out, cur = [], []
    for x in rows:
        if cur and (len(cur) >= 100 or ((x["T"] - cur[0]["T"]) // H + 25) * (len(cur) + 1) > 10000):
            out.append(cur)
            cur = []
        cur.append(x)
    if cur:
        out.append(cur)
    return out


def fl(v):
    return None if v in (None, "") else float(v)


def quote_chunk(arg):
    i, ch = arg
    p = LOGS / "quotes" / f"{i:06d}.json.gz"
    if p.exists():
        return "skip"
    a = ch[0]["T"] - 24 * H
    b = ch[-1]["T"]
    r = None
    for k in range(5):
        try:
            r = c.get(f"{K}/markets/candlesticks", market_tickers=",".join(x["t"] for x in ch), start_ts=a, end_ts=b,
                      period_interval=60)
            break
        except Exception as e:  # noqa: BLE001
            if k == 4:
                return f"error {repr(e)[:120]}"
            time.sleep(5 * (k + 1))
    got = {m["market_ticker"]: m.get("candlesticks") or [] for m in r.get("markets", [])}
    q = {}
    for x in ch:
        best = None
        for cd in got.get(x["t"], []):
            end = cd.get("end_period_ts")
            if end is not None and x["T"] - 24 * H < end <= x["T"] and (best is None or end > best[0]):
                best = [end, fl((cd.get("yes_bid") or {}).get("close_dollars")),
                        fl((cd.get("yes_ask") or {}).get("close_dollars"))]
        q[x["t"]] = best
    wgz(p, q)
    return "done"


def phase_quotes(k: int, n: int) -> None:
    log_hash(f"quotes {k}/{n}")
    # the share of Kalshi's read budget measured for the listing route (see phase_glist); 429s are retried in place
    c.set_rate(HOST, (float(sys.argv[4]) if len(sys.argv) > 4 else 4.4) / max(n, 1))
    chs = chunks(candidates())
    mine = [(i, ch) for i, ch in enumerate(chs) if i % n == k]
    t0, res = time.monotonic(), Counter()
    with ThreadPoolExecutor(max_workers=12) as ex:
        for out in ex.map(quote_chunk, mine):
            res["skip" if out == "skip" else "done" if out == "done" else "error"] += 1
            if time.monotonic() - t0 > 17.5 * 60:
                print("time limit near; stopping (rerun to resume)")
                break
    print(f"quotes shard {k}/{n}: {len(chs)} chunks in all, {len(mine)} mine, {dict(res)}, {time.monotonic() - t0:.0f} s")


# ---------- sim ----------

def fee(a: float, mult) -> float:
    m = 0.0 if mult in (None, "") else float(mult)
    if m <= 0:
        return 0.0
    return math.ceil(100 * 0.07 * m * N_CT * a * (1 - a) - 1e-9) / 100


def tstat(xs):
    xs = list(xs)
    if len(xs) < 2:
        return None
    sd = st.stdev(xs)
    return st.mean(xs) / sd * math.sqrt(len(xs)) if sd > 0 else None


def day(t: int) -> str:
    return datetime.fromtimestamp(t, timezone.utc).strftime("%Y-%m-%d")


def summary(ps: list[dict], key: str = "net") -> dict:
    if not ps:
        return {"n": 0}
    cost = sum(p["cost"] for p in ps)
    net = sum(p[key] for p in ps)
    byd = defaultdict(float)
    for p in ps:
        byd[p["d"]] += p[key]
    _, te = c.clustered_t([p[key] / p["cost"] for p in ps], [p["ev"] for p in ps])
    return {"n": len(ps), "events": len({p["ev"] for p in ps}), "dates": len(byd), "per_usd": net / cost,
            "net_usd": round(net, 2), "t_by_date": tstat(byd.values()), "t_by_event": te,
            "win": sum(p["pay"] for p in ps) / len(ps), "mean_price": sum(p["a"] for p in ps) / len(ps)}


def phase_sim() -> None:
    log_hash("sim")
    rows = candidates()
    chs = chunks(rows)
    have = {p.stem.split(".")[0] for p in (LOGS / "quotes").glob("*.json.gz")}
    missing = [i for i in range(len(chs)) if f"{i:06d}" not in have]
    q = {}
    for p in (LOGS / "quotes").glob("*.json.gz"):
        q.update(rgz(p))
    n_series = len(list((LOGS / "list").glob("*.json.gz")))
    cnt = Counter()
    ps = []
    for x in rows:
        cnt["candidates"] += 1
        qt = q.get(x["t"], "absent")
        if qt == "absent":
            cnt["no_chunk"] += 1
            continue
        if not qt or qt[1] is None or qt[2] is None:
            cnt["no_quote"] += 1
            continue
        yb, ya = qt[1], qt[2]
        if not (0 < yb < ya < 1) or ya - yb > MAXSPREAD + 1e-9:
            cnt["not_two_sided_or_wide"] += 1
            continue
        a = round(1 - yb, 4)
        if not (LO - 1e-9 <= a <= HI + 1e-9):
            cnt["out_of_band"] += 1
            continue
        if x["r"] == "no":
            pay = 1.0
        elif x["r"] == "yes":
            pay = 0.0
        elif x["sv"] is not None:
            pay = 1.0 - x["sv"]
        else:
            cnt["no_outcome"] += 1
            continue
        f = fee(a, x["m"])
        a_s = min(a + 0.01, 0.99)
        f_s = fee(a_s, x["m"])
        mid = 1 - (yb + ya) / 2
        fy = fee(ya, x["m"])
        ps.append({"t": x["t"], "ev": x["ev"], "s": x["s"], "cat": x["cat"], "T": x["T"], "E": x["E"], "d": day(x["T"]),
                   "a": a, "ya": ya, "sp": round(ya - yb, 4), "pay": pay, "fee": f, "cost": N_CT * a + f,
                   "net": N_CT * pay - N_CT * a - f, "net_s": N_CT * pay - N_CT * a_s - f_s,
                   "net_mid": N_CT * pay - N_CT * mid, "cost_mid": N_CT * mid,
                   "net_yes": N_CT * (1 - pay) - N_CT * ya - fy, "cost_yes": N_CT * ya + fy,
                   "st": x["st"] or (x["E"] + 6 * H), "h": (x["E"] - x["T"]) / H})
        cnt["eligible"] += 1
    # the bank (rule 6)
    order = sorted(ps, key=lambda p: (p["T"], hashlib.sha256(p["t"].encode()).hexdigest()))
    open_, taken = [], []
    for p in order:
        open_ = [s for s in open_ if s > p["T"]]
        if len(open_) < CAP:
            open_.append(p["st"])
            taken.append(p)
            p["bank"] = 1
    dates = sorted({p["d"] for p in ps})
    months = ((datetime.fromisoformat(dates[-1]) - datetime.fromisoformat(dates[0])).days + 1) / 30.44 if dates else 1
    bd, bds = defaultdict(float), defaultdict(float)
    by_s, by_e = defaultdict(float), defaultdict(float)
    for p in taken:
        bd[p["d"]] += p["net"]
        bds[p["d"]] += p["net_s"]
        by_s[p["s"]] += p["net"]
        by_e[p["ev"]] += p["net"]
    tot = sum(bd.values())
    bank_sharpe = (st.mean(bd.values()) / st.stdev(bd.values())) if len(bd) > 1 and st.stdev(bd.values()) > 0 else None
    bank = {"positions": len(taken), "net_usd": round(tot, 2), "monthly_pct": tot / BANK / months * 100,
            "stress_net_usd": round(sum(bds.values()), 2),
            "wo_best_date_monthly_pct": (tot - max(bd.values())) / BANK / months * 100 if bd else None,
            "wo_best_series_monthly_pct": (tot - max(by_s.values())) / BANK / months * 100 if by_s else None,
            "wo_best_event_monthly_pct": (tot - max(by_e.values())) / BANK / months * 100 if by_e else None,
            "best_series": max(by_s, key=by_s.get) if by_s else None, "per_date_sharpe": bank_sharpe,
            "projected_t_42d": bank_sharpe * math.sqrt(42) if bank_sharpe is not None else None,
            "t_by_date": tstat(bd.values()), "per_usd": tot / sum(p["cost"] for p in taken) if taken else None}
    book = summary(ps)
    book_s = summary(ps, "net_s")
    void = (len(ps) < 1000 or book.get("dates", 0) < 15 or (len(missing) > 0.03 * max(len(chs), 1)))
    gates = {"1_luck": (book.get("t_by_date") or -9) >= BAR, "2_stress": bank["stress_net_usd"] > 0,
             "3_money": bank["monthly_pct"] >= 5.0,
             "4_not_one_bet": all((bank[k] or -9) >= 2.5 for k in ("wo_best_date_monthly_pct",
                                                                    "wo_best_series_monthly_pct",
                                                                    "wo_best_event_monthly_pct")),
             "5_beats_control": (book.get("per_usd") or -9) > 0}
    verdict = "VOID" if void else ("PASS" if all(gates.values()) else "FAIL")
    reg = (bank["projected_t_42d"] or -9) >= 2.84

    def cut(fn):
        g = defaultdict(list)
        for p in ps:
            g[fn(p)].append(p)
        return {k: summary(v) for k, v in sorted(g.items(), key=lambda kv: -len(kv[1]))}

    game = ("GAME", "MATCH", "FIGHT")
    one = {}
    for p in sorted(ps, key=lambda p: (p["a"], p["t"])):
        one.setdefault(p["ev"], p)
    mid = [dict(p, net=p["net_mid"], cost=p["cost_mid"]) for p in ps]
    yes = [dict(p, net=p["net_yes"], cost=p["cost_yes"], pay=1 - p["pay"], a=p["ya"]) for p in ps]
    sup = Counter(p["d"] for p in ps)
    info = {
        "by_category": cut(lambda p: p["cat"]),
        "sports_vs_rest": cut(lambda p: "Sports" if p["cat"] == "Sports" else "rest"),
        "sports_game_vs_other": cut(lambda p: ("game" if p["s"].endswith(game) else "other")
                                    if p["cat"] == "Sports" else "not sports"),
        "band": cut(lambda p: "85-90" if p["a"] < 0.90 else "90-95" if p["a"] < 0.95 else "95-98"),
        "spread": cut(lambda p: "1c" if p["sp"] <= 0.0101 else "2-3c" if p["sp"] <= 0.0301 else "4-5c"),
        "hours_to_E": cut(lambda p: "6-12" if p["h"] <= 12 else "12-18" if p["h"] <= 18 else "18-24"),
        "month": cut(lambda p: p["d"][:7]),
        "top_series": dict(list(cut(lambda p: p["s"]).items())[:25]),
        "one_per_event": summary(list(one.values())),
        "midpoint_no_fee": summary(mid),
        "mirror_yes_at_ask": summary(yes),
        "supply_per_day": {"median": st.median(sup.values()) if sup else 0, "min": min(sup.values()) if sup else 0,
                           "max": max(sup.values()) if sup else 0},
    }
    res = {"screen": 28, "bar_t": BAR, "verdict": verdict, "gates": gates, "registration_test_42d": reg,
           "counts": dict(cnt), "series_listed": n_series, "quote_chunks": len(chs), "quote_chunks_missing": len(missing),
           "dates": [dates[0], dates[-1]] if dates else None, "months": months, "book": book, "book_stress": book_s,
           "bank": bank, "info": info,
           "protocol_sha256": c.sha256(HERE / "PROTOCOL.md")}
    c.write_json(HERE / "results.json", res)
    wgz(HERE / "units.json.gz", [[p["t"], p["ev"], p["s"], p["cat"], p["T"], p["a"], p["ya"], p["pay"], p["fee"],
                                  p.get("bank", 0)] for p in ps])
    print(json.dumps({k: res[k] for k in ("verdict", "gates", "registration_test_42d", "counts", "quote_chunks",
                                          "quote_chunks_missing", "dates", "book", "book_stress", "bank")},
                     indent=1, default=str))


def main() -> None:
    a = sys.argv[1:]
    if a[0] == "list":
        phase_list(int(a[1]), int(a[2]))
    elif a[0] == "glist":
        phase_glist(int(a[1]), int(a[2]))
    elif a[0] == "quotes":
        phase_quotes(int(a[1]), int(a[2]))
    elif a[0] == "sim":
        phase_sim()


if __name__ == "__main__":
    main()
