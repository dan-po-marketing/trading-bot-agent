"""Development screen S = 18, family L: follow the Polymarket wallets whose buys a two-minute follower would have
profited from (#25's revive). Director, 2026-11-26. Never counts toward any bar. Design and gates: PROTOCOL.md in this
folder (written first; its sha256 is appended to protocol-hashes.jsonl at the start of every phase).

    --run screens 2026-11-26-wallet-follow-fast/screen.py pool       # formation markets, sample, tapes, pool
    --run screens 2026-11-26-wallet-follow-fast/screen.py records    # pool wallets' formation buys
    --run screens 2026-11-26-wallet-follow-fast/screen.py fmarkets   # facts of formation signals' markets
    --run screens 2026-11-26-wallet-follow-fast/screen.py fprices    # 1-minute midpoint windows, formation
    --run screens 2026-11-26-wallet-follow-fast/screen.py select     # followed and control wallets, selection.json
    --run screens 2026-11-26-wallet-follow-fast/screen.py trecords   # their test-window buys
    --run screens 2026-11-26-wallet-follow-fast/screen.py tmarkets   # facts of test signals' markets
    --run screens 2026-11-26-wallet-follow-fast/screen.py tprices    # windows and marks, test
    --run screens 2026-11-26-wallet-follow-fast/screen.py score      # results.json

Downloads go to work/ in this folder as compressed batch files, written atomically; every phase resumes from what is
there and stops scheduling new work after 17 minutes (rerun it to continue).
"""
from __future__ import annotations

import gzip
import hashlib
import json
import math
import os
import random
import re
import sys
import time
import urllib.parse
from collections import Counter, defaultdict
from concurrent.futures import ThreadPoolExecutor, as_completed
from datetime import datetime, timedelta, timezone

from lab import common as c

GAMMA = "https://gamma-api.polymarket.com/markets"
DATA = "https://data-api.polymarket.com/v2/trades"
CLOB = "https://clob.polymarket.com/prices-history"
HERE = c.ROOT / "screens" / "2026-11-26-wallet-follow-fast"
# Bulky downloads (tens of MB of high-entropy ids) go to the git-ignored logs/ folder, not to the committed screen
# folder. The screen folder keeps the sample, pool, selection, results and compact test units.
WORK = c.ROOT / "logs" / "screen-2026-11-26-wallet-follow-fast"
# Data API v2 /v2/trades: 300 requests per 10 s published (docs.polymarket.com, rate limits) -> 18/s, 60% of it, the
# rate screens 16-17 ran without failures.
c.set_rate("data-api.polymarket.com", 18.0)
# CLOB /prices-history: 1,000 requests per 10 s published (lab/common.py) -> 60/s, 60% of it.
c.set_rate("clob.polymarket.com", 60.0)
# gamma-api.polymarket.com stays at the lab's 4/s (lab/common.py).


def ts(s: str) -> int:
    return int(datetime.fromisoformat(s).replace(tzinfo=timezone.utc).timestamp())


F_START, F_END, F_CUT = ts("2026-08-01T00:00:00"), ts("2026-09-24T23:59:59"), ts("2026-09-30T23:59:59")
T_START, T_END, T_CUT = ts("2026-10-01T00:00:00"), ts("2026-11-15T23:59:59"), ts("2026-11-25T00:00:00")
LIST_FIRST, LIST_DAYS = datetime(2026, 8, 1, tzinfo=timezone.utc), 61          # end days 08-01 .. 09-30
VOL_MIN = 20000
N_SAMPLE, SEED_SAMPLE, SEED_ORDER, SEED_CONTROL = 1500, 20261126, 20261127, 20261128
POOL_MIN, POOL_CAP = 3, 2000
TAPE_PAGES, REC_PAGES = 5, 10
FACTS_PER_WALLET, SCORED_PER_WALLET, MIN_ELIGIBLE = 80, 40, 20
N_FOLLOW, N_CONTROL, CONTROL_FROM_RANK = 50, 50, 101
P_LO, P_HI = 0.03, 0.97
RUNS = {"primary": (120, 0.01), "stress": (300, 0.02)}
INFO = {"d60": (60, 0.01), "d600": (600, 0.01)}
MAX_AGE, WIN_BEFORE, WIN_AFTER, MARK_WIN = 180, 120, 660, 7200
BANK, STAKE, DAYS_TEST = 1000.0, 10.0, 55
BAR_T = 2.40                         # S = 18: max(2, sqrt(2 ln 18))
DEADLINE_S = 17 * 60
STARTED = time.monotonic()
EXCL = re.compile(r"updown|up-or-down", re.I)


# ---------- plumbing ----------

def out_of_time() -> bool:
    return time.monotonic() - STARTED > DEADLINE_S


def log_hash(phase: str, path=None) -> str:
    p = path or (HERE / "PROTOCOL.md")
    sha = hashlib.sha256(p.read_bytes()).hexdigest()
    c.append_jsonl(HERE / "protocol-hashes.jsonl", {"phase": phase, "file": p.name, "at": c.iso(c.now()), "sha256": sha})
    return sha


def write_gz(path, obj) -> None:
    path.parent.mkdir(parents=True, exist_ok=True)
    tmp = path.with_name(path.name + ".tmp")
    with gzip.open(tmp, "wt", encoding="utf-8") as f:
        json.dump(obj, f, separators=(",", ":"))
    os.replace(tmp, path)


def read_gz(path):
    with gzip.open(path, "rt", encoding="utf-8") as f:
        return json.load(f)


def load_dir(sub: str) -> dict:
    out = {}
    for p in sorted((WORK / sub).glob("*.json.gz")):
        out.update(read_gz(p))
    return out


def excluded(slug, title) -> bool:
    return bool(EXCL.search(slug or "")) or "up or down" in (title or "").lower()


def parse_time(s) -> int | None:
    if not s:
        return None
    s = str(s).replace(" ", "T").replace("Z", "+00:00")
    if s.endswith("+00"):
        s += ":00"
    try:
        d = datetime.fromisoformat(s)
    except ValueError:
        return None
    return int((d if d.tzinfo else d.replace(tzinfo=timezone.utc)).timestamp())


def jl(x):
    if isinstance(x, str):
        try:
            return json.loads(x)
        except json.JSONDecodeError:
            return None
    return x


def run_pool(fn, items, workers: int):
    """fn over items in threads; returns {item: result} for those that succeeded, and the failure count. Stops
    submitting new work at the deadline (finished work is kept)."""
    out, fails = {}, 0
    with ThreadPoolExecutor(workers) as ex:
        futs = {}
        it = iter(items)
        for x in it:
            futs[ex.submit(fn, x)] = x
            if len(futs) >= workers * 4:
                break
        while futs:
            done = next(as_completed(list(futs)))
            x = futs.pop(done)
            try:
                out[x] = done.result()
            except Exception as e:  # noqa: BLE001 - a failed fetch is not cached; a rerun fills it
                fails += 1
                if fails <= 5:
                    print("fail", str(x)[:60], repr(e)[:160], flush=True)
            if not out_of_time():
                for y in it:
                    futs[ex.submit(fn, y)] = y
                    break
    return out, fails


def batched(sub: str, keys: list, fn, workers: int, size: int) -> int:
    """Fetch fn(key) for every key not yet in work/<sub>/, in batch files of `size` keys. Returns keys still missing."""
    have = set(load_dir(sub))
    todo = [k for k in keys if k not in have]
    print(f"{sub}: {len(keys)} keys, {len(todo)} to fetch", flush=True)
    n_file = len(list((WORK / sub).glob("*.json.gz"))) if (WORK / sub).exists() else 0
    for i in range(0, len(todo), size):
        if out_of_time():
            break
        got, fails = run_pool(fn, todo[i:i + size], workers)
        if got:
            write_gz(WORK / sub / f"{n_file:05d}.json.gz", got)
            n_file += 1
        print(f"{c.iso(c.now())} {sub}: batch {i // size} saved {len(got)}, failed {fails}", flush=True)
    left = len(set(keys) - set(load_dir(sub)))
    print(f"{sub}: missing {left}", flush=True)
    return left


# ---------- fetchers ----------

def list_day(i: int) -> list[dict]:
    d0 = LIST_FIRST + timedelta(days=i)
    lo, hi = d0.strftime("%Y-%m-%dT%H:%M:%SZ"), (d0 + timedelta(days=1)).strftime("%Y-%m-%dT%H:%M:%SZ")

    def pages(vmin, vmax=None):
        rows = []
        for off in range(0, 2100, 100):
            p = dict(closed="true", end_date_min=lo, end_date_max=hi, volume_num_min=vmin, limit=100, offset=off)
            if vmax:
                p["volume_num_max"] = vmax
            r = c.get(GAMMA, **p)
            rows += r
            if len(r) < 100:
                return rows, False
        return rows, True

    rows, capped = pages(VOL_MIN)
    if capped:
        rows = []
        for a, b in ((20000, 50000), (50000, 200000), (200000, None)):
            r, cap2 = pages(a, b)
            rows += r
            if cap2:
                print("still capped", d0.date(), a, b, flush=True)
    out = {}
    for x in rows:
        ev = (x.get("events") or [{}])[0]
        out[x["conditionId"]] = {"cid": x["conditionId"], "slug": x.get("slug") or "", "q": (x.get("question") or "")[:120],
                                 "end": x.get("endDate"), "vol": x.get("volumeNum"), "event": ev.get("slug") or ""}
    return list(out.values())


def tape_wallets(cid: str) -> list[str]:
    ws, cur = set(), None
    for _ in range(TAPE_PAGES):
        p = dict(condition=cid, taker_only="true", limit=1000)
        if cur:
            p["cursor"] = cur
        j = c.get(DATA, **p)
        for r in j.get("data") or []:
            if r.get("side") == "BUY" and F_START <= int(r["timestamp"]) <= F_END:
                ws.add((r.get("proxy_wallet") or "").lower())
        cur = (j.get("pagination") or {}).get("next_cursor")
        if not cur:
            break
    ws.discard("")
    return sorted(ws)


def record(w: str, start: int, end: int, keep: int | None) -> dict:
    """The wallet's taker buys in [start, end], reduced to its signals at once (only signals are stored). `keep`:
    store only the first `keep` signals in the seeded order (formation); None stores all of them (test)."""
    rows, cur = [], None
    for _ in range(REC_PAGES):
        p = dict(user=w, taker_only="true", side="BUY", start=start, end=end, limit=1000)
        if cur:
            p["cursor"] = cur
        j = c.get(DATA, **p)
        for r in j.get("data") or []:
            if (r.get("proxy_wallet") or "").lower() != w or r.get("side") != "BUY":
                continue
            t = int(r["timestamp"])
            if start <= t <= end:
                rows.append([t, r.get("token_id") or "", r.get("condition_id") or "", float(r.get("price") or 0),
                             r.get("event_slug") or "", r.get("slug") or "", (r.get("title") or "")[:100]])
        cur = (j.get("pagination") or {}).get("next_cursor")
        if not cur:
            sig = signals(rows)
            n = len(sig)
            if keep is not None:
                sig = ordered(sig)[:keep]
            return {"bot": False, "buys": len(rows), "n_signals": n, "signals": sig}
    return {"bot": True, "buys": None, "n_signals": None, "signals": []}


def market_min(x: dict) -> dict:
    ev = (x.get("events") or [{}])[0]
    fs = x.get("feeSchedule") or {}
    try:
        prices = [float(v) for v in (jl(x.get("outcomePrices")) or [])]
    except (TypeError, ValueError):
        prices = []
    return {"tokens": [str(t) for t in (jl(x.get("clobTokenIds")) or [])], "prices": prices,
            "closed": bool(x.get("closed")), "closed_t": parse_time(x.get("closedTime")),
            "fee_rate": float(fs.get("rate") or 0) if x.get("feesEnabled") else 0.0,
            "fee_exp": float(fs.get("exponent") or 1), "event": ev.get("slug") or "", "slug": x.get("slug") or "",
            "q": (x.get("question") or "")[:120]}


def facts_batch(cids: tuple, states=("true",)) -> dict:
    found = {}
    for closed in states:
        todo = [x for x in cids if x not in found]
        if not todo:
            break
        q = urllib.parse.urlencode([("condition_ids", x) for x in todo] + [("closed", closed), ("limit", 100)])
        for x in c.get(f"{GAMMA}?{q}"):
            found[x["conditionId"]] = market_min(x)
    return {x: found.get(x) or {} for x in cids}


def window(key: str) -> list:
    token, t0 = key.split(":")
    t0 = int(t0)
    h = c.get(CLOB, market=token, startTs=t0 - WIN_BEFORE, endTs=t0 + WIN_AFTER, fidelity=1)
    return [[int(p["t"]), float(p["p"])] for p in (h.get("history") or [])]


def mark_window(token: str) -> list:
    h = c.get(CLOB, market=token, startTs=T_CUT - MARK_WIN, endTs=T_CUT, fidelity=1)
    return [[int(p["t"]), float(p["p"])] for p in (h.get("history") or [])]


# ---------- rules ----------

def signals(rows: list) -> list[dict]:
    """The wallet's first remaining buy in each event (PROTOCOL.md, "Signals")."""
    best = {}
    for t, tok, cid, px, ev, slug, title in sorted(rows, key=lambda r: (r[0], r[1])):
        if excluded(slug, title) or px < P_LO or px > P_HI or not tok or not cid:
            continue
        k = ev or slug or cid
        if k not in best:
            best[k] = {"t0": t, "token": str(tok), "cid": cid, "px": px, "event": k}
    return sorted(best.values(), key=lambda s: (s["t0"], s["token"]))


def ordered(sig: list) -> list:
    s = list(sig)
    random.Random(SEED_ORDER).shuffle(s)
    return s


def final_payout(f: dict, token: str, cut: int):
    """Payout per share when the market closed by `cut` with every price 0, 0.5 or 1; else None."""
    if not f or not f.get("closed") or f.get("closed_t") is None or f["closed_t"] > cut:
        return None
    if token not in f.get("tokens", []) or len(f["prices"]) != len(f["tokens"]):
        return None
    if any(min(abs(p - v) for v in (0.0, 0.5, 1.0)) > 1e-6 for p in f["prices"]):
        return None
    return round(f["prices"][f["tokens"].index(token)] * 2) / 2


def entry_price(win: list, t0: int, d: int):
    at = t0 + d
    pts = [(t, p) for t, p in win if t <= at]
    if not pts:
        return None
    t, p = max(pts)
    return p if t >= at - MAX_AGE else None


def follow(s: dict, f: dict, win, d: int, h: float, cut: int, mark=None) -> dict:
    """One follower trade (PROTOCOL.md, "The follower's trade"). status: ok, no_price, skip."""
    if not f:
        return {"status": "no_price", "why": "facts"}
    if excluded(f.get("slug"), f.get("q")):
        return {"status": "skip", "why": "excluded"}
    if win is None:
        return {"status": "no_price", "why": "window"}
    p = entry_price(win, s["t0"], d)
    if p is None:
        return {"status": "no_price", "why": "entry"}
    if f.get("closed_t") is not None and f["closed_t"] < s["t0"] + d:
        return {"status": "skip", "why": "closed"}
    if p <= 0.02 or p + h >= 0.99:
        return {"status": "skip", "why": "band"}
    fee = f.get("fee_rate", 0.0) * (p * (1 - p)) ** f.get("fee_exp", 1.0)
    pay = final_payout(f, s["token"], cut)
    exit_t = f.get("closed_t") if pay is not None else cut
    if pay is None:
        if mark is None:
            return {"status": "no_price", "why": "mark"}
        pay = max(0.0, mark - h)
    return {"status": "ok", "p": p, "fee": fee, "pay": pay, "ret": pay / (p + h + fee) - 1, "exit_t": exit_t,
            "entry_t": s["t0"] + d, "marked": final_payout(f, s["token"], cut) is None}


def mark_price(win):
    """The last midpoint at or before the cutoff inside the 2-hour mark window, or None."""
    pts = [(t, p) for t, p in (win or []) if T_CUT - MARK_WIN <= t <= T_CUT]
    return max(pts)[1] if pts else None


# ---------- phases ----------

def phase_pool():
    log_hash("pool")
    have = load_dir("list")
    todo = [i for i in range(LIST_DAYS) if str(i) not in have]
    if todo:
        got, fails = run_pool(list_day, todo, 4)
        n_file = len(list((WORK / "list").glob("*.json.gz"))) if (WORK / "list").exists() else 0
        if got:
            write_gz(WORK / "list" / f"{n_file:05d}.json.gz", {str(k): v for k, v in got.items()})
        print("list days", len(got), "failed", fails, flush=True)
    lists = load_dir("list")
    if len(lists) < LIST_DAYS:
        print("listing incomplete; rerun pool", flush=True)
        return
    mk = {}
    for rows in lists.values():
        for m in rows:
            mk[m["cid"]] = m
    keep = sorted(cid for cid, m in mk.items() if not excluded(m["slug"], m["q"]))
    sample = random.Random(SEED_SAMPLE).sample(keep, min(N_SAMPLE, len(keep)))
    print("formation markets", len(mk), "kept", len(keep), "sampled", len(sample), flush=True)
    c.write_json(HERE / "sample.json", {"listed": len(mk), "kept": len(keep), "sample": sorted(sample)})
    left = batched("tapes", sorted(sample), tape_wallets, 12, 300)
    if left:
        print("tapes incomplete; rerun pool", flush=True)
        return
    tapes = load_dir("tapes")
    cnt = Counter(w for ws in tapes.values() for w in ws)
    ranked = sorted((w for w, n in cnt.items() if n >= POOL_MIN), key=lambda w: (-cnt[w], w))
    pool = ranked[:POOL_CAP]
    c.write_json(HERE / "pool.json", {"wallets_seen": len(cnt), "with_3": len(ranked), "pool": pool,
                                      "markets_per_wallet_min": cnt[pool[-1]] if pool else None})
    print("wallets seen", len(cnt), ">=3 markets", len(ranked), "pool", len(pool), flush=True)


def phase_records():
    log_hash("records")
    pool = c.read_json(HERE / "pool.json")["pool"]
    batched("records", pool, lambda w: record(w, F_START, F_END, FACTS_PER_WALLET), 12, 200)


def formation_signals() -> dict:
    recs = load_dir("records")
    return {w: recs[w]["signals"][:FACTS_PER_WALLET] for w in sorted(recs) if not recs[w]["bot"]}


def phase_fmarkets():
    log_hash("fmarkets")
    sig = formation_signals()
    cids = sorted({s["cid"] for ss in sig.values() for s in ss})
    groups = [tuple(cids[i:i + 100]) for i in range(0, len(cids), 100)]
    have = load_dir("ffacts")
    todo = [g for g in groups if g[0] not in have or g[-1] not in have]
    print("fmarkets: cids", len(cids), "requests to do", len(todo), flush=True)
    n_file = len(list((WORK / "ffacts").glob("*.json.gz"))) if (WORK / "ffacts").exists() else 0
    for i in range(0, len(todo), 200):
        if out_of_time():
            break
        got, fails = run_pool(lambda g: facts_batch(g, ("true",)), todo[i:i + 200], 4)
        merged = {}
        for v in got.values():
            merged.update(v)
        if merged:
            write_gz(WORK / "ffacts" / f"{n_file:05d}.json.gz", merged)
            n_file += 1
        print(f"{c.iso(c.now())} ffacts batch saved {len(merged)}, failed {fails}", flush=True)
    print("ffacts missing", len(set(cids) - set(load_dir("ffacts"))), flush=True)


def scored_formation() -> dict:
    sig, facts = formation_signals(), load_dir("ffacts")
    out = {}
    for w, ss in sig.items():
        keep = [s for s in ss if final_payout(facts.get(s["cid"]) or {}, s["token"], F_CUT) is not None
                and not excluded((facts.get(s["cid"]) or {}).get("slug"), (facts.get(s["cid"]) or {}).get("q"))]
        out[w] = keep[:SCORED_PER_WALLET]
    return out


def phase_fprices():
    log_hash("fprices")
    sc = scored_formation()
    keys = sorted({f"{s['token']}:{s['t0']}" for ss in sc.values() for s in ss})
    batched("fwin", keys, window, 48, 4000)


def phase_select():
    log_hash("select")
    sc, facts, wins = scored_formation(), load_dir("ffacts"), load_dir("fwin")
    missing = sum(1 for ss in sc.values() for s in ss if f"{s['token']}:{s['t0']}" not in wins)
    if missing:
        print("windows missing", missing, "- rerun fprices", flush=True)
        return
    stats = {}
    for w, ss in sc.items():
        rets = {k: [] for k in RUNS}
        for s in ss:
            f = facts.get(s["cid"]) or {}
            win = wins.get(f"{s['token']}:{s['t0']}")
            for k, (d, h) in RUNS.items():
                r = follow(s, f, win, d, h, F_CUT)
                if r["status"] == "ok":
                    rets[k].append(r["ret"])
        m, t = c.mean_t(rets["primary"])
        ms, _ = c.mean_t(rets["stress"])
        stats[w] = {"n": len(rets["primary"]), "mean": m, "t": t, "mean_stress": ms, "n_stress": len(rets["stress"])}
    elig = [w for w, v in stats.items() if v["n"] >= MIN_ELIGIBLE and v["t"] is not None]
    ranked = sorted(elig, key=lambda w: (-stats[w]["t"], w))
    followed = [w for w in ranked if stats[w]["mean"] > 0][:N_FOLLOW]
    rest = ranked[CONTROL_FROM_RANK - 1:]
    control = random.Random(SEED_CONTROL).sample(rest, min(N_CONTROL, len(rest)))
    allp = [stats[w]["mean"] for w in elig]
    sel = {"written": c.iso(c.now()), "note": "chosen from formation buys (08-01..09-24) on markets closed by 09-30 only; "
           "no test-window request was made before this file",
           "wallets_scored": len(stats), "eligible": len(elig),
           "eligible_mean_of_means": sum(allp) / len(allp) if allp else None,
           "followed": [{"wallet": w, **{k: (round(v, 4) if isinstance(v, float) else v) for k, v in stats[w].items()}}
                        for w in followed],
           "control": [{"wallet": w, **{k: (round(v, 4) if isinstance(v, float) else v) for k, v in stats[w].items()}}
                       for w in control]}
    c.write_json(HERE / "selection.json", sel)
    log_hash("selection", HERE / "selection.json")
    print("scored", len(stats), "eligible", len(elig), "followed", len(followed), "control", len(control), flush=True)
    print("followed t range", stats[followed[0]]["t"] if followed else None, stats[followed[-1]]["t"] if followed else None)


def selection():
    sel = c.read_json(HERE / "selection.json")
    sha = hashlib.sha256((HERE / "selection.json").read_bytes()).hexdigest()
    logged = [r for r in c.read_jsonl(HERE / "protocol-hashes.jsonl") if r.get("file") == "selection.json"]
    if not logged or logged[-1]["sha256"] != sha:
        raise SystemExit("selection.json's hash is not logged: run select first")
    return [x["wallet"] for x in sel["followed"]], [x["wallet"] for x in sel["control"]]


def phase_trecords():
    log_hash("trecords")
    fol, con = selection()
    batched("trecords", sorted(set(fol) | set(con)), lambda w: record(w, T_START, T_END, None), 12, 200)


def test_signals() -> dict:
    recs = load_dir("trecords")
    return {w: ([] if r["bot"] else r["signals"]) for w, r in recs.items()}


def phase_tmarkets():
    log_hash("tmarkets")
    sig = test_signals()
    cids = sorted({s["cid"] for ss in sig.values() for s in ss})
    groups = [tuple(cids[i:i + 100]) for i in range(0, len(cids), 100)]
    got, fails = run_pool(lambda g: facts_batch(g, ("true", "false")), groups, 4)
    merged = {}
    for v in got.values():
        merged.update(v)
    write_gz(WORK / "tfacts" / "00000.json.gz", {**load_dir("tfacts"), **merged})
    print("tfacts", len(merged), "failed requests", fails, "missing", len(set(cids) - set(load_dir("tfacts"))), flush=True)


def phase_tprices():
    log_hash("tprices")
    sig, facts = test_signals(), load_dir("tfacts")
    keys = sorted({f"{s['token']}:{s['t0']}" for ss in sig.values() for s in ss})
    batched("twin", keys, window, 48, 4000)
    toks = sorted({s["token"] for ss in sig.values() for s in ss
                   if final_payout(facts.get(s["cid"]) or {}, s["token"], T_CUT) is None})
    batched("tmark", toks, mark_window, 48, 4000)


# ---------- scoring ----------

def welch(a: list, b: list):
    if len(a) < 2 or len(b) < 2:
        return None
    ma, mb = sum(a) / len(a), sum(b) / len(b)
    va = sum((x - ma) ** 2 for x in a) / (len(a) - 1)
    vb = sum((x - mb) ** 2 for x in b) / (len(b) - 1)
    se = math.sqrt(va / len(a) + vb / len(b))
    return (ma - mb) / se if se > 0 else None


def event_means(units: list) -> dict:
    g = defaultdict(list)
    for u in units:
        g[u["event"]].append(u["ret"])
    return {k: sum(v) / len(v) for k, v in g.items()}


def summary(units: list) -> dict:
    if not units:
        return {"n": 0}
    xs, cl = [u["ret"] for u in units], [u["event"] for u in units]
    m, t = c.clustered_t(xs, cl)
    by_ev = defaultdict(float)
    for u in units:
        by_ev[u["event"]] += u["ret"]
    best = max(by_ev, key=by_ev.get)
    rest = [u for u in units if u["event"] != best]
    m2, t2 = c.clustered_t([u["ret"] for u in rest], [u["event"] for u in rest]) if len(rest) > 1 else (None, None)
    return {"n": len(xs), "events": len(by_ev), "wallets": len({u["wallet"] for u in units}),
            "mean": round(m, 5), "t": round(t, 3) if t is not None else None,
            "wins": sum(1 for u in units if u["pay"] > 0), "mean_price": round(sum(u["p"] for u in units) / len(units), 4),
            "marked": sum(1 for u in units if u["marked"]), "best_event": best,
            "mean_without_best_event": round(m2, 5) if m2 is not None else None,
            "t_without_best_event": round(t2, 3) if t2 is not None else None}


def bank(units: list) -> dict:
    cash, open_, taken, skipped = BANK, [], 0, 0
    for u in sorted(units, key=lambda u: (u["entry_t"], u["event"], u["wallet"])):
        keep = []
        for (t, v) in open_:
            if t <= u["entry_t"]:
                cash += v
            else:
                keep.append((t, v))
        open_ = keep
        if cash >= STAKE - 1e-9:
            cash -= STAKE
            open_.append((u["exit_t"], STAKE * (1 + u["ret"])))
            taken += 1
        else:
            skipped += 1
    final = cash + sum(v for _, v in open_)
    pnl = final - BANK
    return {"taken": taken, "skipped_no_cash": skipped, "pnl_usd": round(pnl, 2),
            "monthly_pct": round(pnl / BANK * 30 / DAYS_TEST * 100, 3)}


def phase_score():
    log_hash("score")
    fol, con = selection()
    sig, facts, wins, marks = test_signals(), load_dir("tfacts"), load_dir("twin"), load_dir("tmark")
    groups = {"followed": fol, "control": con}
    res = {"windows": {"formation": "2026-08-01..09-24, closed by 09-30", "test": "2026-10-01..11-15, cutoff 11-25"},
           "bar_t": BAR_T}
    units = {g: {k: [] for k in list(RUNS) + list(INFO)} for g in groups}
    counts = {g: {k: Counter() for k in list(RUNS) + list(INFO)} for g in groups}
    for g, ws in groups.items():
        for w in ws:
            for s in sig.get(w, []):
                f = facts.get(s["cid"]) or {}
                win = wins.get(f"{s['token']}:{s['t0']}")
                mk = mark_price(marks.get(s["token"]))
                for k, (d, h) in {**RUNS, **INFO}.items():
                    r = follow(s, f, win, d, h, T_CUT, mk)
                    counts[g][k][r["status"] + ("" if r["status"] == "ok" else ":" + r["why"])] += 1
                    if r["status"] == "ok":
                        units[g][k].append({**r, "event": s["event"], "wallet": w, "cid": s["cid"],
                                            "fee_rate": f.get("fee_rate", 0.0)})
    for g in groups:
        res[g] = {k: summary(units[g][k]) for k in units[g]}
        res[g]["counts"] = {k: dict(v) for k, v in counts[g].items()}
        res[g]["signals"] = sum(len(sig.get(w, [])) for w in groups[g])
        res[g]["wallets_with_signals"] = sum(1 for w in groups[g] if sig.get(w))
    fp, cp = units["followed"]["primary"], units["control"]["primary"]
    ea, eb = event_means(fp), event_means(cp)
    wt = welch(list(ea.values()), list(eb.values()))
    b = bank(fp)
    best = res["followed"]["primary"].get("best_event")
    b2 = bank([u for u in fp if u["event"] != best])
    res["followed_minus_control"] = {"diff": round(res["followed"]["primary"]["mean"] - res["control"]["primary"]["mean"], 5)
                                     if fp and cp else None, "welch_t_event_means": round(wt, 3) if wt is not None else None}
    res["bank"] = b
    res["bank_without_best_event"] = b2
    # information: by fee rate (>= 0.03 is mostly sports)
    res["info_by_fee"] = {"fee>=0.03": summary([u for u in fp if u["fee_rate"] >= 0.03]),
                          "fee<0.03": summary([u for u in fp if u["fee_rate"] < 0.03])}
    # forward power at the stress effect
    fs = units["followed"]["stress"]
    em = list(event_means(fs).values())
    if len(em) > 1:
        mu = sum(em) / len(em)
        sd = math.sqrt(sum((x - mu) ** 2 for x in em) / (len(em) - 1))
        per42 = len(em) / 46 * 42
        need = (2.84 * sd / mu) ** 2 if mu > 0 else None
        res["power"] = {"event_sd_stress": round(sd, 3), "effect_stress": round(mu, 5), "events_per_42d": round(per42),
                        "events_needed_80pct_t2": round(need) if need else None,
                        "forward_testable": bool(need and need <= per42)}
    fol_n = res["followed"]["wallets_with_signals"]
    n_sig = sum(counts["followed"]["primary"].values())
    no_price = sum(v for k, v in counts["followed"]["primary"].items() if k.startswith("no_price"))
    void = []
    if sum(1 for w in fol if any(u["wallet"] == w for u in fp)) < 25:
        void.append("fewer than 25 followed wallets with a scored test signal")
    if n_sig and no_price / n_sig > 0.30:
        void.append(f"{no_price / n_sig:.0%} of followed signals have no price")
    p, s = res["followed"]["primary"], res["followed"]["stress"]
    gates = {
        "1_luck": bool(p.get("n") and p["mean"] > 0 and (p["t"] or 0) >= BAR_T),
        "2_stress": bool(s.get("n") and s["mean"] > 0),
        "3_control": bool(res["followed_minus_control"]["diff"] is not None and res["followed_minus_control"]["diff"] > 0
                          and (wt or 0) >= 1.0),
        "4_money": b["monthly_pct"] >= 5.0,
        "5_not_one_bet": bool((p.get("mean_without_best_event") or -1) > 0 and b2["monthly_pct"] >= 2.5),
    }
    res["gates"] = gates
    res["void"] = void
    res["no_price_share_followed"] = round(no_price / n_sig, 4) if n_sig else None
    res["verdict"] = "VOID" if void else ("PASS-SCREEN" if all(gates.values()) else "FAIL")
    sel = c.read_json(HERE / "selection.json")
    res["formation_followed"] = {"n_wallets": len(sel["followed"]),
                                 "mean_of_means": round(sum(x["mean"] for x in sel["followed"]) / max(1, len(sel["followed"])), 4),
                                 "t_range": [sel["followed"][-1]["t"], sel["followed"][0]["t"]] if sel["followed"] else None}
    res["formation_control_mean_of_means"] = round(sum(x["mean"] for x in sel["control"]) / max(1, len(sel["control"])), 4)
    c.write_json(HERE / "results.json", res)
    log_hash("results", HERE / "results.json")
    # Compact units (2026-11-26 16:5x, storage only): the first score wrote 22 MB of plain JSONL with condition ids,
    # too large to commit. One gzip file of rows without the condition id; results.json is unchanged by this.
    cols = ["group", "run", "wallet", "event", "entry_t", "p", "fee", "pay", "marked", "ret", "exit_t"]
    rows = [cols]
    for g in groups:
        for k in ("primary", "stress"):
            for u in units[g][k]:
                rows.append([g, k, u["wallet"], u["event"], u["entry_t"], round(u["p"], 4), round(u["fee"], 5),
                             round(u["pay"], 4), u["marked"], round(u["ret"], 5), u["exit_t"]])
    (HERE / "units.jsonl").unlink(missing_ok=True)
    write_gz(HERE / "units.json.gz", rows)
    print(json.dumps({k: res[k] for k in ("verdict", "gates", "void", "bank", "bank_without_best_event",
                                          "followed_minus_control")}, indent=1))
    print("followed primary", json.dumps(res["followed"]["primary"]))
    print("followed stress", json.dumps(res["followed"]["stress"]))
    print("control primary", json.dumps(res["control"]["primary"]))


PHASES = {"pool": phase_pool, "records": phase_records, "fmarkets": phase_fmarkets, "fprices": phase_fprices,
          "select": phase_select, "trecords": phase_trecords, "tmarkets": phase_tmarkets, "tprices": phase_tprices,
          "score": phase_score}

if __name__ == "__main__":
    PHASES[sys.argv[1]]()
