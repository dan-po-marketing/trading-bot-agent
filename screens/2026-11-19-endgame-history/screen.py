"""Development screen of E2's rule (end-game favourites, map family E) on point-in-time Polymarket history.
Director, 2026-11-19. Never counts toward any bar. Design and pass rule: README.md in this folder (written first).

    --run screens 2026-11-19-endgame-history/screen.py list 2026-10-16 2026-11-16   # closed markets, by end day
    --run screens 2026-11-19-endgame-history/screen.py stats 2026-10-16 2026-11-16
    --run screens 2026-11-19-endgame-history/screen.py hist 2026-10-16 2026-11-16   # midpoints at each tick
    --run screens 2026-11-19-endgame-history/screen.py sim 2026-10-16 2026-11-16    # the replay and its breakdowns

Raw downloads go to experiments/E2-endgame-favourites/cache/ (gitignored); the summary is printed and written to
results.json in this folder. Each phase resumes from its cache, so a 20-minute --run limit only splits the work.
"""
from __future__ import annotations

import hashlib
import json
import math
import re
import sys
import time
import urllib.error
from collections import Counter, defaultdict
from concurrent.futures import ThreadPoolExecutor
from datetime import timedelta

from lab import common as c

GAMMA, CLOB = "https://gamma-api.polymarket.com", "https://clob.polymarket.com"
CACHE = c.ROOT / "experiments" / "E2-endgame-favourites" / "cache" / "screen-2026-11-19"
HERE = c.ROOT / "screens" / "2026-11-19-endgame-history"
T0 = c.parse("2026-08-01T00:00:00Z")
TICK_S = 5 * 3600            # one simulated lab tick every 5 hours ...
JITTER_S = 1800              # ... plus a fixed pseudo-random 0-30 min delay, like GitHub's cron
HOURS = 48                   # E2: end date in (T, T + 48 h]
MIN_FINAL_VOL = 1000         # listing filter; a superset of every market E2 could buy (entry volume <= final volume)
HALF = 0.01                  # primary: buy at midpoint + 1 cent (E2's own test run: mean spread 1.4 cents)
HALF_STRESS = 0.02           # stress: midpoint + 2 cents ...
STRESS_RATE = 0.07           # ... and fees at 0.07 x p(1 - p)
BAND = (0.90, 0.98)          # E2's band on the ask
STAKE, EVENT_CAP = 10.0, 30.0
WORKERS = 32                 # latency-bound (~1 s a request); the 40/s limiter below still caps the rate
SAMPLE_MOD = 4               # keep events whose id hashes to 0 mod 4: a random quarter, independent of outcomes
                             # (added for run time, before 22:02 UTC; day 1 alone gave 565 positions, far more than needed)
DEADLINE_S = 17 * 60         # stop a phase before tick.py's 20-minute --run limit; rerun to resume

# Taker fee rates in force from 2026-11-20 23:59 UTC (knowledge/LEARNINGS.md, Ops), by gamma feeType prefix.
NEW_RATE = {"sports": 0.05, "crypto": 0.01, "culture": 0.01, "weather": 0.01, "economics": 0.01, "mentions": 0.01,
            "politics": 0.01, "elections": 0.05, "finance": 0.05, "tech": 0.05, "geopolitics": 0.0}

STARTED = time.monotonic()


def jl(x):
    if isinstance(x, str):
        try:
            return json.loads(x)
        except json.JSONDecodeError:
            return None
    return x


def days(a: str, b: str):
    d = c.parse(a + "T00:00:00Z")
    while d < c.parse(b + "T00:00:00Z"):
        yield d
        d += timedelta(days=1)


def tick_times(a, b) -> list:
    """Simulated tick times in [a, b): k x 5 h after T0 plus a fixed per-tick delay from a hash of k."""
    k = max(0, int((a - T0).total_seconds() // TICK_S) - 1)
    out = []
    while True:
        t = T0 + timedelta(seconds=k * TICK_S + int(hashlib.sha256(str(k).encode()).hexdigest()[:8], 16) % JITTER_S)
        if t >= b:
            return out
        if t >= a:
            out.append(t)
        k += 1


def out_of_time() -> bool:
    return time.monotonic() - STARTED > DEADLINE_S


# ---------- phase 1: list closed markets by end day ----------

KEEP = ("id", "slug", "conditionId", "clobTokenIds", "outcomes", "outcomePrices", "endDate", "startDate", "createdAt",
        "closedTime", "volumeNum", "feeType", "feeSchedule", "feesEnabled", "enableOrderBook", "negRisk",
        "umaResolutionStatus", "orderPriceMinTickSize")


def list_slice(a, b) -> list[dict]:
    rows = []
    for page in range(21):
        try:
            r = c.get(f"{GAMMA}/markets", closed="true", limit=100, offset=page * 100, volume_num_min=MIN_FINAL_VOL,
                      end_date_min=c.iso(a), end_date_max=c.iso(b))
        except urllib.error.HTTPError as e:
            if e.code == 422:
                return None
            raise
        rows += r
        if len(r) < 100:
            return rows
    return None                                   # 2,100 rows: gamma's cap; the caller splits the slice


def phase_list(a: str, b: str) -> None:
    for d in days(a, b):
        f = CACHE / f"list-{d:%Y-%m-%d}.jsonl"
        if f.exists():
            continue
        if out_of_time():
            print("deadline: rerun to continue listing")
            return
        stack, got = [(d, d + timedelta(hours=2) - timedelta(seconds=1))], {}
        stack = [(d + timedelta(hours=h), d + timedelta(hours=h + 2) - timedelta(seconds=1)) for h in range(0, 24, 2)]
        while stack:
            x, y = stack.pop()
            rows = list_slice(x, y)
            if rows is None:
                if (y - x) < timedelta(minutes=1):
                    raise RuntimeError(f"cannot split {x}..{y} below 2,100 rows")
                m = x + (y - x) / 2
                stack += [(x, m), (m + timedelta(seconds=1), y)]
                continue
            for r in rows:
                ev = (r.get("events") or [{}])[0] or {}
                got[str(r["id"])] = {**{k: r.get(k) for k in KEEP}, "event": str(ev.get("id")),
                                     "event_slug": ev.get("slug")}
        c.write_json(f.with_suffix(".tmp2"), [])  # placeholder so a crash mid-write is visible
        f.write_text("".join(json.dumps(v) + "\n" for v in got.values()))
        f.with_suffix(".tmp2").unlink()
        print(f"{d:%Y-%m-%d}: {len(got)} closed markets with final volume >= ${MIN_FINAL_VOL:,}")


def load_list(a: str, b: str) -> list[dict]:
    out = []
    for d in days(a, b):
        f = CACHE / f"list-{d:%Y-%m-%d}.jsonl"
        if f.exists():
            out += c.read_jsonl(f)
    return out


def sampled(m: dict) -> bool:
    return int(hashlib.sha256(str(m.get("event")).encode()).hexdigest()[:8], 16) % SAMPLE_MOD == 0


def kind(m: dict) -> str:
    ft = str(m.get("feeType") or "none")
    return ft.split("_")[0]


def short_window(m: dict) -> int | None:
    """Seconds of trading window for crypto up/down series (their price starts near 50/50 at the window start)."""
    s = str(m.get("slug") or "")
    mm = re.search(r"updown-(\d+)([mh])-", s)
    if mm:
        return int(mm.group(1)) * (60 if mm.group(2) == "m" else 3600)
    if "up-or-down" in s:
        return 3600 if re.search(r"-\d{1,2}(am|pm)-et", s) else 86400
    return None


def phase_stats(a: str, b: str) -> None:
    ms = load_list(a, b)
    binary = [m for m in ms if len(jl(m.get("outcomes")) or []) == 2]
    print(f"listed {len(ms)}, binary {len(binary)}")
    print("kind:", Counter(kind(m) for m in binary).most_common())
    print("feeSchedule sample:", Counter(json.dumps(jl(m.get("feeSchedule")), sort_keys=True)[:90]
                                         for m in binary).most_common(8))
    print("short windows:", Counter(short_window(m) for m in binary).most_common())
    print("crypto slug prefixes:", Counter("-".join(str(m["slug"]).split("-")[:3]) for m in binary
                                           if kind(m) == "crypto").most_common(15))
    print("outcomePrices:", Counter(tuple(jl(m.get("outcomePrices")) or []) for m in binary).most_common(5))
    ex = [m for m in binary if short_window(m)][:3]
    for m in ex:
        print("short example:", m["slug"], m["startDate"], m["createdAt"], m["endDate"], m["closedTime"])
    per_day = Counter(m["endDate"][:10] for m in binary)
    print("binary per end day:", sorted(per_day.items())[:5], "...", sorted(per_day.items())[-3:])


# ---------- phase 2: midpoints at the simulated ticks ----------

def window_of(m: dict):
    """(first, last) time the market could be looked at, and the ticks inside its last 48 h."""
    end = c.parse(m["endDate"])
    born = c.parse(m.get("createdAt") or m.get("startDate"))
    sw = short_window(m)
    lo = max(end - timedelta(hours=HOURS), born + timedelta(minutes=1))
    if sw:                                        # before its window opens an up/down market sits near 50/50
        lo = max(lo, end - timedelta(seconds=sw))
    return lo, end, tick_times(lo, end)


def fetch_hist(m: dict) -> dict:
    lo, end, ts = window_of(m)
    if not ts:
        return {"id": m["id"], "ticks": []}
    tok = (jl(m.get("clobTokenIds")) or [None])[0]
    fid = 1 if (end - ts[0]) <= timedelta(hours=3) else 10
    h = c.get(f"{CLOB}/prices-history", market=tok, startTs=int(ts[0].timestamp()) - 60 * fid - 60,
              endTs=int(ts[-1].timestamp()) + 1, fidelity=fid).get("history", [])
    h = sorted((int(x["t"]), float(x["p"])) for x in h)
    out, i = [], 0
    for t in ts:
        tt = int(t.timestamp())
        while i < len(h) and h[i][0] <= tt:
            i += 1
        if i == 0:
            out.append([tt, None, None])
            continue
        out.append([tt, h[i - 1][1], tt - h[i - 1][0]])     # midpoint of token 0 and its age in seconds
    return {"id": m["id"], "fid": fid, "ticks": out, "n": len(h)}


def phase_hist(a: str, b: str) -> None:
    for d in days(a, b):
        f = CACHE / f"hist-{d:%Y-%m-%d}.jsonl"
        lf = CACHE / f"list-{d:%Y-%m-%d}.jsonl"
        if not lf.exists():
            print(f"{d:%Y-%m-%d}: not listed yet")
            continue
        done = {r["id"] for r in c.read_jsonl(f)} if f.exists() else set()
        todo = [m for m in c.read_jsonl(lf) if len(jl(m.get("outcomes")) or []) == 2 and jl(m.get("clobTokenIds"))
                and m.get("endDate") and (m.get("createdAt") or m.get("startDate")) and m["id"] not in done
                and sampled(m)]
        if not todo:
            continue
        if out_of_time():
            print("deadline: rerun to continue")
            return
        rows, errs = [], 0
        with ThreadPoolExecutor(WORKERS) as ex:
            for m, r in zip(todo, ex.map(lambda m: _safe(fetch_hist, m), todo)):
                if r is None:
                    errs += 1
                else:
                    rows.append(r)
        c.append_jsonl(f, rows)
        print(f"{d:%Y-%m-%d}: {len(rows)} histories, {errs} errors, {time.monotonic() - STARTED:.0f}s")


def _safe(fn, m):
    try:
        return fn(m)
    except Exception as e:  # noqa: BLE001
        print("err", m.get("slug"), repr(e)[:120])
        return None


# ---------- phase 3: the replay ----------

def rate_of(m: dict) -> tuple[float, float]:
    """(rate, exponent) of the market's own fee schedule, raised to the post-2026-11-20 rate of its type if higher."""
    if m.get("feesEnabled") is False:
        own, ex = 0.0, 1.0
    else:
        s = jl(m.get("feeSchedule")) or {}
        s = s if isinstance(s, dict) else {}
        own = float(s.get("rate") if s.get("rate") is not None else 0.05)
        ex = float(s.get("exponent") if s.get("exponent") is not None else 1)
    new = NEW_RATE.get(kind(m), 0.05)
    if kind(m) == "crypto" and str(m.get("slug", "")).startswith(("btc-updown", "bitcoin-up-or-down")):
        new = 0.05
    return max(own, new), ex


def payout(m: dict, fav: int) -> float | None:
    px = [float(v) for v in (jl(m.get("outcomePrices")) or [])]
    if len(px) != 2:
        return None
    if px == [0.5, 0.5]:
        return 0.5
    if sorted(px) != [0.0, 1.0]:
        return None                                   # not finally resolved in the listing
    return px[fav]


def cluster(m: dict) -> str:
    return ("crypto:" + m["endDate"][:10]) if kind(m) == "crypto" else ("event:" + str(m.get("event")))


def phase_sim(a: str, b: str) -> None:
    ms = {m["id"]: m for m in load_list(a, b)}
    hs = {}
    for d in days(a, b):
        f = CACHE / f"hist-{d:%Y-%m-%d}.jsonl"
        if f.exists():
            for r in c.read_jsonl(f):
                hs[r["id"]] = r
    # every (tick, market) where the market is a candidate, in E2's processing order
    by_tick = defaultdict(list)
    for mid, h in hs.items():
        m = ms.get(mid)
        if not m or not sampled(m):
            continue
        for tt, p0, age in h["ticks"]:
            if p0 is None or age is None or age > (h.get("fid", 10) * 60 + 120):
                continue                               # no fresh midpoint: the market was not quoting
            by_tick[tt].append((m["endDate"], str(m["id"]), p0, age))
    bought, ev_usd, seen = [], defaultdict(float), set()
    for tt in sorted(by_tick):
        for end, mid, p0, age in sorted(by_tick[tt]):
            if mid in seen:
                continue
            m = ms[mid]
            fav, mp = (0, p0) if p0 >= 0.5 else (1, 1 - p0)
            ask = round(mp + HALF, 6)
            if not (BAND[0] - 1e-9 <= ask <= BAND[1] + 1e-9):
                continue
            if ev_usd[m["event"]] + STAKE > EVENT_CAP + 1e-9:
                continue
            pay = payout(m, fav)
            if pay is None:
                continue
            seen.add(mid)
            ev_usd[m["event"]] += STAKE
            rate, ex = rate_of(m)
            bought.append({"id": mid, "t": tt, "end": end, "hours": (c.parse(end).timestamp() - tt) / 3600,
                           "mid": mp, "pay": pay, "rate": rate, "ex": ex, "kind": kind(m), "cl": cluster(m),
                           "vol": float(m.get("volumeNum") or 0), "short": bool(short_window(m)),
                           "slug": m.get("slug")})
    res = summarize(bought)
    (HERE / "results.json").write_text(json.dumps(res, indent=1))
    print("gate:", json.dumps(res["_gate"]))
    print(f"{'group':14s} {'n':>6s} {'clus':>5s} {'win':>6s} {'mid':>6s} {'fill':>6s} {'net/$':>7s} {'t':>6s} "
          f"{'stress':>7s} {'atmid':>7s} {'pnl$':>8s} {'wo_best$':>8s}")
    for k, v in res.items():
        if k.startswith("_") or not v.get("n"):
            continue
        f = lambda x: "-" if x is None else f"{x:.2f}"
        print(f"{k:14s} {v['n']:6d} {v['clusters']:5d} {v['win']:6.3f} {v['mid']:6.3f} {v['fill']:6.3f} "
              f"{v['net_per_usd']:+7.4f} {f(v['t']):>6s} {v['net_stress_per_usd']:+7.4f} {v['gross_at_mid_per_usd']:+7.4f} "
              f"{v['pnl_usd']:8.0f} {v['pnl_wo_best_cluster_usd']:8.0f}")
    print("end days covered:", len(res["_design"]["end_days"]), res["_design"]["end_days"][:1], res["_design"]["end_days"][-1:])


def net_of(x: dict, half: float, rate: float | None = None) -> float:
    """Per-dollar net of one $10 position: buy at midpoint + half, pay the taker fee, hold to resolution."""
    px = min(x["mid"] + half, 0.999)
    sh = STAKE / px
    fee = sh * (x["rate"] if rate is None else rate) * (px * (1 - px)) ** (x["ex"] if rate is None else 1)
    return (sh * x["pay"] - STAKE - fee) / (STAKE + fee)


def block(xs: list[dict]) -> dict:
    if not xs:
        return {"n": 0}
    r = [net_of(x, HALF) for x in xs]
    rs = [net_of(x, HALF_STRESS, STRESS_RATE) for x in xs]
    r0 = [net_of(x, 0.0, 0.0) for x in xs]
    cl = [x["cl"] for x in xs]
    m, t = c.clustered_t(r, cl)
    ms_, ts_ = c.clustered_t(rs, cl)
    m0, t0 = c.clustered_t(r0, cl)
    win = sum(x["pay"] for x in xs) / len(xs)
    fill = sum(min(x["mid"] + HALF, 0.999) for x in xs) / len(xs)
    pnl = defaultdict(float)
    for x, v in zip(xs, r):
        pnl[x["cl"]] += v * STAKE
    best = max(pnl, key=pnl.get)
    return {"n": len(xs), "clusters": len(set(cl)), "win": round(win, 4), "mid": round(sum(x["mid"] for x in xs) / len(xs), 4),
            "fill": round(fill, 4), "net_per_usd": round(m, 4), "t": round(t, 2) if t else None,
            "net_stress_per_usd": round(ms_, 4), "t_stress": round(ts_, 2) if ts_ else None,
            "gross_at_mid_per_usd": round(m0, 4), "t_mid": round(t0, 2) if t0 else None,
            "pnl_usd": round(sum(pnl.values()), 2), "pnl_wo_best_cluster_usd": round(sum(pnl.values()) - pnl[best], 2),
            "best_cluster": best}


def summarize(xs: list[dict]) -> dict:
    groups = {
        "all": xs,
        "no_crypto": [x for x in xs if x["kind"] != "crypto"],
        "sports": [x for x in xs if x["kind"] == "sports"],
        "crypto": [x for x in xs if x["kind"] == "crypto"],
        "other_kinds": [x for x in xs if x["kind"] not in ("sports", "crypto")],
        "band_90_93": [x for x in xs if x["mid"] + HALF < 0.93],
        "band_93_96": [x for x in xs if 0.93 <= x["mid"] + HALF < 0.96],
        "band_96_98": [x for x in xs if x["mid"] + HALF >= 0.96],
        "h_0_12": [x for x in xs if x["hours"] <= 12],
        "h_12_24": [x for x in xs if 12 < x["hours"] <= 24],
        "h_24_48": [x for x in xs if x["hours"] > 24],
        "vol_1k_10k": [x for x in xs if x["vol"] < 1e4],
        "vol_10k_100k": [x for x in xs if 1e4 <= x["vol"] < 1e5],
        "vol_100k_up": [x for x in xs if x["vol"] >= 1e5],
    }
    for k in sorted({x["kind"] for x in xs}):
        groups[f"kind_{k}"] = [x for x in xs if x["kind"] == k]
    halves = sorted(xs, key=lambda x: x["t"])
    groups["first_half"], groups["second_half"] = halves[: len(halves) // 2], halves[len(halves) // 2:]
    out = {k: block(v) for k, v in groups.items()}
    a = out["all"]
    out["_gate"] = {"rule": "mean net per dollar over all positions at primary costs > 0 (beats cash)",
                    "net_per_usd": a.get("net_per_usd"), "t": a.get("t"),
                    "pass": bool(a.get("n") and a["net_per_usd"] > 0)}
    out["_design"] = {"tick_hours": TICK_S / 3600, "half_spread": HALF, "half_spread_stress": HALF_STRESS,
                      "stress_rate": STRESS_RATE, "band_on_ask": BAND, "hours": HOURS, "min_final_volume": MIN_FINAL_VOL,
                      "event_cap_usd": EVENT_CAP, "sample": f"events with sha256(id) % {SAMPLE_MOD} == 0",
                      "end_days": sorted({x["end"][:10] for x in xs}),
                      "first_tick": c.iso(min(x["t"] for x in xs)) if xs else None,
                      "last_tick": c.iso(max(x["t"] for x in xs)) if xs else None}
    return out


if __name__ == "__main__":
    phase, a, b = sys.argv[1], sys.argv[2], sys.argv[3]
    CACHE.mkdir(parents=True, exist_ok=True)
    c.RATE_PER_S["clob.polymarket.com"] = 40.0   # /prices-history: 1,000 req/10 s published -> 40% of it
    {"list": phase_list, "stats": phase_stats, "hist": phase_hist, "sim": phase_sim}[phase](a, b)
