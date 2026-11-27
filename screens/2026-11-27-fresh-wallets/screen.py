"""Development screen S = 23, family L: copy large first bets from brand-new Polymarket wallets. Director, 2026-11-27.
Never counts toward any bar. Design and gates: PROTOCOL.md in this folder (written first; its sha256 is appended to
protocol-hashes.jsonl at the start of every phase).

    --run screens 2026-11-27-fresh-wallets/screen.py tape      # global tape of taker buys >= $1,000, back to 09-22
    --run screens 2026-11-27-fresh-wallets/screen.py facts     # gamma facts of the buys' markets
    --run screens 2026-11-27-fresh-wallets/screen.py wallets   # each wallet's first eligible buy, its age then
    --run screens 2026-11-27-fresh-wallets/screen.py prices    # 1-minute midpoint windows and cutoff marks
    --run screens 2026-11-27-fresh-wallets/screen.py score     # results.json

Downloads go to the git-ignored logs/ folder as compressed batch files, written atomically; every phase resumes from
what is there and stops scheduling new work after 17 minutes (rerun it to continue).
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
from datetime import datetime, timezone

from lab import common as c

GAMMA = "https://gamma-api.polymarket.com/markets"
DATA = "https://data-api.polymarket.com/v2/trades"
CLOB = "https://clob.polymarket.com/prices-history"
HERE = c.ROOT / "screens" / "2026-11-27-fresh-wallets"
WORK = c.ROOT / "logs" / "screen-2026-11-27-fresh-wallets"
# Data API v2 /v2/trades: 300 requests per 10 s published (docs.polymarket.com, rate limits) -> 18/s, 60% of it, the
# rate screens 16-18 ran without failures.
c.set_rate("data-api.polymarket.com", 18.0)
# CLOB /prices-history: 1,000 requests per 10 s published (lab/common.py) -> 60/s, 60% of it.
c.set_rate("clob.polymarket.com", 60.0)
# gamma-api.polymarket.com stays at the lab's 4/s (lab/common.py).


def ts(s: str) -> int:
    return int(datetime.fromisoformat(s).replace(tzinfo=timezone.utc).timestamp())


W_START, W_END, CUT = ts("2026-09-22T00:00:00"), ts("2026-11-17T23:59:59"), ts("2026-11-27T18:00:00")
MIN_CASH, P_LO, P_HI = 1000.0, 0.05, 0.90
END_MAX = 7 * 86400
NEW_MAX_TRADES, NEW_MAX_AGE = 20, 7 * 86400
RUNS = {"primary": (120, 0.01), "stress": (300, 0.02)}
INFO = {"d600": (600, 0.01)}
MAX_AGE, WIN_BEFORE, WIN_AFTER, MARK_WIN = 180, 120, 660, 7200
BANK, STAKE, DAYS = 1000.0, 20.0, 66
BANK_DAYS = [66.0]                   # set in phase_score from the window actually covered
N_CONTROL, SEED_CONTROL = 4000, 20261127
MIN_EVENTS, MAX_NO_PRICE, MIN_DAYS = 150, 0.30, 30
BAR_T = 2.50                         # S = 23: max(2, sqrt(2 ln 23)) = 2.504 -> 2.50 as shown by tick.py
DEADLINE_S = 17 * 60
STARTED = time.monotonic()
EXCL = re.compile(r"updown|up-or-down|up or down|temperature|bitcoin|ethereum|solana|dogecoin|xrp|\bbtc\b|\beth\b",
                  re.I)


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


def excluded(*texts) -> bool:
    return any(EXCL.search(t or "") for t in texts)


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


# ---------- phase tape ----------

def phase_tape():
    log_hash("tape")
    st_path = WORK / "tape_state.json"
    st = c.read_json(st_path, {"cursor": None, "pages": 0, "oldest": None, "done": False, "kept": 0, "seen": 0})
    if st["done"]:
        print("tape already complete", st)
        return
    n_file = len(list((WORK / "tape").glob("*.json.gz"))) if (WORK / "tape").exists() else 0
    buf = {}
    while not out_of_time():
        p = dict(limit=1000, taker_only="true", side="BUY", filterType="CASH", filterAmount=int(MIN_CASH))
        if st["cursor"]:
            p["cursor"] = st["cursor"]
        j = c.get(DATA, **p)
        rows = j.get("data") or []
        st["pages"] += 1
        st["seen"] += len(rows)
        for r in rows:
            t = int(r["timestamp"])
            if t < W_START or t > W_END or r.get("side") != "BUY":
                continue
            px, sz = float(r.get("price") or 0), float(r.get("size") or 0)
            if px * sz < MIN_CASH or not (P_LO <= px <= P_HI):
                continue
            if excluded(r.get("slug"), r.get("title")):
                continue
            k = f"{r.get('transaction_hash')}:{r.get('token_id')}:{(r.get('proxy_wallet') or '').lower()}"
            buf[k] = [t, (r.get("proxy_wallet") or "").lower(), str(r.get("token_id") or ""), r.get("condition_id") or "",
                      px, sz, r.get("event_slug") or "", r.get("slug") or "", (r.get("title") or "")[:90]]
        if rows:
            st["oldest"] = int(rows[-1]["timestamp"])
        st["cursor"] = (j.get("pagination") or {}).get("next_cursor")
        end = (not rows) or (not st["cursor"]) or (st["oldest"] is not None and st["oldest"] < W_START)
        if len(buf) >= 5000 or end or st["pages"] % 25 == 0:
            if buf:
                write_gz(WORK / "tape" / f"{n_file:05d}.json.gz", buf)
                n_file += 1
                st["kept"] += len(buf)
                buf = {}
            c.write_json(st_path, st)
            print(f"{c.iso(c.now())} pages {st['pages']} oldest {c.iso(st['oldest'])} kept {st['kept']}", flush=True)
        if end:
            st["done"] = True
            st["why_end"] = "window start reached" if st["oldest"] is not None and st["oldest"] < W_START else \
                "tape ended (no rows or no cursor)"
            break
    if buf:
        write_gz(WORK / "tape" / f"{n_file:05d}.json.gz", buf)
        st["kept"] += len(buf)
    c.write_json(st_path, st)
    print("tape state", {k: v for k, v in st.items() if k != "cursor"})


def tape_rows() -> list:
    return list(load_dir("tape").values())


# ---------- phase facts ----------

def market_min(x: dict) -> dict:
    ev = (x.get("events") or [{}])[0]
    fs = x.get("feeSchedule") or {}
    try:
        prices = [float(v) for v in (jl(x.get("outcomePrices")) or [])]
    except (TypeError, ValueError):
        prices = []
    fs_names = " ".join(str(v) for v in (fs.values() if isinstance(fs, dict) else [fs]) if isinstance(v, str))
    return {"tokens": [str(t) for t in (jl(x.get("clobTokenIds")) or [])], "prices": prices,
            "closed": bool(x.get("closed")), "closed_t": parse_time(x.get("closedTime")),
            "end_t": parse_time(x.get("endDate")),
            "fee_rate": float(fs.get("rate") or 0) if (x.get("feesEnabled") and isinstance(fs, dict)) else 0.0,
            "fee_exp": float(fs.get("exponent") or 1) if isinstance(fs, dict) else 1.0,
            "sports": bool(x.get("sportsMarketType")) or "sport" in fs_names.lower(),
            "event": ev.get("slug") or "", "slug": x.get("slug") or "", "q": (x.get("question") or "")[:140]}


def facts_batch(cids: tuple) -> dict:
    found = {}
    for closed in ("true", "false"):
        todo = [x for x in cids if x not in found]
        if not todo:
            break
        q = urllib.parse.urlencode([("condition_ids", x) for x in todo] + [("closed", closed), ("limit", 100)])
        for x in c.get(f"{GAMMA}?{q}"):
            found[x["conditionId"]] = market_min(x)
    return {x: found.get(x) or {} for x in cids}


def phase_facts():
    log_hash("facts")
    st = c.read_json(WORK / "tape_state.json", {})
    cids = sorted({r[3] for r in tape_rows() if r[3]})
    have = load_dir("facts")
    todo = [x for x in cids if x not in have]
    print(f"facts: {len(cids)} markets, {len(todo)} to fetch; tape done {st.get('done')}", flush=True)
    groups = [tuple(todo[i:i + 50]) for i in range(0, len(todo), 50)]
    n_file = len(list((WORK / "facts").glob("*.json.gz"))) if (WORK / "facts").exists() else 0
    for i in range(0, len(groups), 40):
        if out_of_time():
            break
        got, fails = run_pool(facts_batch, groups[i:i + 40], 4)
        merged = {}
        for g, d in got.items():
            merged.update(d)
        if merged:
            write_gz(WORK / "facts" / f"{n_file:05d}.json.gz", merged)
            n_file += 1
        print(f"{c.iso(c.now())} facts: groups {i}-{i + 40} saved {len(merged)}, failed {fails}", flush=True)
    print("facts missing", len(set(cids) - set(load_dir("facts"))))


# ---------- rules ----------

def eligible(r: list, f: dict) -> bool:
    t, w, tok, cid, px, sz, ev, slug, title = r
    if not f or not f.get("tokens") or tok not in f["tokens"]:
        return False
    if px * sz < MIN_CASH or not (P_LO <= px <= P_HI):
        return False
    if f.get("sports") or excluded(slug, title, f.get("slug"), f.get("q")):
        return False
    e = f.get("end_t")
    return e is not None and t < e <= t + END_MAX


def first_signals(rows: list, facts: dict) -> dict:
    """Each wallet's first eligible buy in the window (by t0, then token)."""
    best = {}
    for r in sorted(rows, key=lambda r: (r[0], r[2])):
        if r[1] in best:
            continue
        if eligible(r, facts.get(r[3]) or {}):
            best[r[1]] = {"t0": r[0], "wallet": r[1], "token": r[2], "cid": r[3], "px": r[4], "cash": r[4] * r[5],
                          "event": (facts.get(r[3]) or {}).get("event") or r[6] or r[3]}
    return best


def history(key: str) -> dict:
    w, t0 = key.split(":")
    j = c.get(DATA, user=w, limit=100, taker_only="false", end=int(t0) - 1)
    rows = [r for r in (j.get("data") or []) if int(r["timestamp"]) < int(t0)]
    return {"n": len(rows), "oldest": min((int(r["timestamp"]) for r in rows), default=None)}


def is_new(h: dict, t0: int) -> bool:
    return h["n"] <= NEW_MAX_TRADES and (h["oldest"] is None or h["oldest"] >= t0 - NEW_MAX_AGE)


def phase_wallets():
    log_hash("wallets")
    st = c.read_json(WORK / "tape_state.json", {})
    if not st.get("done"):
        print("tape not complete; run the tape phase first")
        return
    sig = first_signals(tape_rows(), load_dir("facts"))
    keys = sorted(f"{w}:{s['t0']}" for w, s in sig.items())
    print("wallets with an eligible buy:", len(keys), flush=True)
    batched("hist", keys, history, 12, 1500)


def classified():
    sig = first_signals(tape_rows(), load_dir("facts"))
    hist = load_dir("hist")
    new, est, missing = [], [], 0
    for w, s in sig.items():
        h = hist.get(f"{w}:{s['t0']}")
        if h is None:
            missing += 1
            continue
        s = {**s, "n_prev": h["n"], "first": h["n"] == 0}
        (new if is_new(h, s["t0"]) else est).append(s)
    new.sort(key=lambda s: (s["t0"], s["wallet"]))
    est.sort(key=lambda s: (s["t0"], s["wallet"]))
    if len(est) > N_CONTROL:
        est = sorted(random.Random(SEED_CONTROL).sample(est, N_CONTROL), key=lambda s: (s["t0"], s["wallet"]))
    return new, est, missing


def window(key: str) -> list:
    token, t0 = key.split(":")
    t0 = int(t0)
    h = c.get(CLOB, market=token, startTs=t0 - WIN_BEFORE, endTs=t0 + WIN_AFTER, fidelity=1)
    return [[int(p["t"]), float(p["p"])] for p in (h.get("history") or [])]


def mark_window(token: str) -> list:
    h = c.get(CLOB, market=token, startTs=CUT - MARK_WIN, endTs=CUT, fidelity=1)
    return [[int(p["t"]), float(p["p"])] for p in (h.get("history") or [])]


def final_payout(f: dict, token: str, cut: int):
    if not f or not f.get("closed") or f.get("closed_t") is None or f["closed_t"] > cut:
        return None
    if token not in f.get("tokens", []) or len(f["prices"]) != len(f["tokens"]):
        return None
    if any(min(abs(p - v) for v in (0.0, 0.5, 1.0)) > 1e-6 for p in f["prices"]):
        return None
    return round(f["prices"][f["tokens"].index(token)] * 2) / 2


def phase_prices():
    log_hash("prices")
    new, est, missing = classified()
    print(f"new {len(new)}, established sample {len(est)}, wallets without history {missing}", flush=True)
    facts = load_dir("facts")
    keys = sorted({f"{s['token']}:{s['t0']}" for s in new + est})
    batched("win", keys, window, 32, 3000)
    toks = sorted({s["token"] for s in new + est if final_payout(facts.get(s["cid"]) or {}, s["token"], CUT) is None})
    batched("mark", toks, mark_window, 32, 3000)


# ---------- scoring ----------

def entry_price(win: list, t0: int, d: int):
    at = t0 + d
    pts = [(t, p) for t, p in win if t <= at]
    if not pts:
        return None
    t, p = max(pts)
    return p if t >= at - MAX_AGE else None


def mark_price(win):
    pts = [(t, p) for t, p in (win or []) if CUT - MARK_WIN <= t <= CUT]
    return max(pts)[1] if pts else None


def follow(s: dict, f: dict, win, d: int, h: float, mark=None) -> dict:
    if not f:
        return {"status": "no_price", "why": "facts"}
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
    pay = final_payout(f, s["token"], CUT)
    exit_t = f.get("closed_t") if pay is not None else CUT
    marked = pay is None
    if pay is None:
        if mark is None:
            return {"status": "no_price", "why": "mark"}
        pay = max(0.0, mark - h)
    return {"status": "ok", "p": p, "fee": fee, "pay": pay, "ret": pay / (p + h + fee) - 1, "exit_t": exit_t,
            "entry_t": s["t0"] + d, "marked": marked}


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
    return {"n": len(xs), "events": len(by_ev), "mean": round(m, 5) if m is not None else None,
            "t": round(t, 3) if t is not None else None,
            "wins": sum(1 for u in units if u["pay"] > 0.5), "mean_price": round(sum(u["p"] for u in units) / len(units), 4),
            "marked": sum(1 for u in units if u["marked"]), "best_event": best,
            "best_event_sum": round(by_ev[best], 3),
            "mean_without_best_event": round(m2, 5) if m2 is not None else None,
            "t_without_best_event": round(t2, 3) if t2 is not None else None}


def bank(units: list, days: float | None = None) -> dict:
    """Bank rerun. `days`: the window start to the cutoff (PROTOCOL.md "Bank"; the window start moves to the oldest
    tape row when the tape ends after 09-22, as "Windows" says). The 66-day figure is kept as a stricter side line."""
    days = days or BANK_DAYS[0]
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
    return {"taken": taken, "skipped_no_cash": skipped, "pnl_usd": round(pnl, 2), "days": round(days, 1),
            "monthly_pct": round(pnl / BANK * 30 / days * 100, 3),
            "monthly_pct_66_days": round(pnl / BANK * 30 / DAYS * 100, 3)}


def phase_score():
    log_hash("score")
    st = c.read_json(WORK / "tape_state.json", {})
    new, est, missing = classified()
    facts, wins, marks = load_dir("facts"), load_dir("win"), load_dir("mark")
    groups = {"new": new, "established": est}
    units = {g: {k: [] for k in list(RUNS) + list(INFO)} for g in groups}
    counts = {g: {k: Counter() for k in list(RUNS) + list(INFO)} for g in groups}
    for g, sigs in groups.items():
        for s in sigs:
            f = facts.get(s["cid"]) or {}
            win = wins.get(f"{s['token']}:{s['t0']}")
            mk = mark_price(marks.get(s["token"]))
            for k, (d, h) in {**RUNS, **INFO}.items():
                r = follow(s, f, win, d, h, mk)
                counts[g][k][r["status"] + ("" if r["status"] == "ok" else ":" + r["why"])] += 1
                if r["status"] == "ok":
                    units[g][k].append({**r, "event": s["event"], "wallet": s["wallet"], "cash": s["cash"],
                                        "first": s["first"], "px0": s["px"]})
    oldest = st.get("oldest")
    days_cov = (W_END - max(W_START, oldest or W_START)) / 86400
    BANK_DAYS[0] = (CUT - max(W_START, oldest or W_START)) / 86400
    res = {"window": "buys 2026-09-22..11-17, cutoff 11-27 18:00 UTC", "bar_t": BAR_T,
           "tape": {k: v for k, v in st.items() if k != "cursor"}, "days_covered": round(days_cov, 1),
           "window_start": c.iso(max(W_START, oldest or W_START)), "bank_days": round(BANK_DAYS[0], 1),
           "wallets_without_history": missing, "signals": {g: len(v) for g, v in groups.items()}}
    for g in groups:
        res[g] = {k: summary(units[g][k]) for k in units[g]}
        res[g]["counts"] = {k: dict(v) for k, v in counts[g].items()}
    npr, epr = units["new"]["primary"], units["established"]["primary"]
    ea, eb = event_means(npr), event_means(epr)
    wt = welch(list(ea.values()), list(eb.values()))
    b = bank(npr)
    best = res["new"]["primary"].get("best_event")
    b2 = bank([u for u in npr if u["event"] != best])
    diff = (res["new"]["primary"]["mean"] - res["established"]["primary"]["mean"]) if npr and epr else None
    res["new_minus_established"] = {"diff": round(diff, 5) if diff is not None else None,
                                    "welch_t_event_means": round(wt, 3) if wt is not None else None}
    res["bank"], res["bank_without_best_event"] = b, b2
    res["info"] = {
        "price<0.30": summary([u for u in npr if u["p"] < 0.30]),
        "price0.30-0.60": summary([u for u in npr if 0.30 <= u["p"] <= 0.60]),
        "price>0.60": summary([u for u in npr if u["p"] > 0.60]),
        "cash1-5k": summary([u for u in npr if u["cash"] < 5000]),
        "cash5-20k": summary([u for u in npr if 5000 <= u["cash"] < 20000]),
        "cash20k+": summary([u for u in npr if u["cash"] >= 20000]),
        "no_earlier_trade": summary([u for u in npr if u["first"]]),
        "established_all_bank": bank(epr),
    }
    fs = units["new"]["stress"]
    em = list(event_means(fs).values())
    if len(em) > 1:
        mu = sum(em) / len(em)
        sd = math.sqrt(sum((x - mu) ** 2 for x in em) / (len(em) - 1))
        per42 = len(em) / max(days_cov, 1) * 42
        need = (2.84 * sd / mu) ** 2 if mu > 0 else None
        res["power"] = {"event_sd_stress": round(sd, 3), "effect_stress": round(mu, 5), "events_per_42d": round(per42),
                        "events_needed_80pct_t2": round(need) if need else None,
                        "forward_testable": bool(need and need <= per42)}
    n_sig = sum(counts["new"]["primary"].values())
    no_price = sum(v for k, v in counts["new"]["primary"].items() if k.startswith("no_price"))
    void = []
    if res["new"]["primary"].get("events", 0) < MIN_EVENTS:
        void.append(f"only {res['new']['primary'].get('events', 0)} events with a scored new-wallet signal (< {MIN_EVENTS})")
    if n_sig and no_price / n_sig > MAX_NO_PRICE:
        void.append(f"{no_price / n_sig:.0%} of new-wallet signals have no price")
    if days_cov < MIN_DAYS:
        void.append(f"window covers {days_cov:.0f} days (< {MIN_DAYS})")
    p, s = res["new"]["primary"], res["new"]["stress"]
    gates = {
        "1_luck": bool(p.get("n") and p["mean"] > 0 and (p["t"] or 0) >= BAR_T),
        "2_stress": bool(s.get("n") and s["mean"] > 0),
        "3_control": bool(diff is not None and diff > 0 and (wt or 0) >= 1.0),
        "4_money": b["monthly_pct"] >= 5.0,
        "5_not_one_bet": bool((p.get("mean_without_best_event") or -1) > 0 and b2["monthly_pct"] >= 2.5),
    }
    res["gates"], res["void"] = gates, void
    res["no_price_share_new"] = round(no_price / n_sig, 4) if n_sig else None
    res["verdict"] = "VOID" if void else ("PASS-SCREEN" if all(gates.values()) else "FAIL")
    c.write_json(HERE / "results.json", res)
    log_hash("results", HERE / "results.json")
    cols = ["group", "run", "event", "entry_t", "p", "fee", "pay", "marked", "ret", "exit_t", "cash", "first"]
    rows = [cols]
    for g in groups:
        for k in ("primary", "stress"):
            for u in units[g][k]:
                rows.append([g, k, u["event"], u["entry_t"], round(u["p"], 4), round(u["fee"], 5), round(u["pay"], 4),
                             u["marked"], round(u["ret"], 5), u["exit_t"], round(u["cash"]), u["first"]])
    write_gz(HERE / "units.json.gz", rows)
    print(json.dumps({k: res[k] for k in ("verdict", "gates", "void", "bank", "bank_without_best_event",
                                          "new_minus_established", "signals", "days_covered")}, indent=1))
    print("new primary", json.dumps(res["new"]["primary"]))
    print("new stress", json.dumps(res["new"]["stress"]))
    print("established primary", json.dumps(res["established"]["primary"]))
    print("power", json.dumps(res.get("power")))
    print("counts new primary", json.dumps(res["new"]["counts"]["primary"]))


PHASES = {"tape": phase_tape, "facts": phase_facts, "wallets": phase_wallets, "prices": phase_prices,
          "score": phase_score}

if __name__ == "__main__":
    PHASES[sys.argv[1]]()
