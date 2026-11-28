"""Development screen S = 24, new family P: short a Binance perpetual against an equal-weight basket of unlock-schedule
tokens in the 14 days before a cliff unlock of >= 1% of its scheduled supply to insiders or private-sale investors.
Director, 2026-11-28. Never counts toward any bar. Design and gate: PROTOCOL.md in this folder (written first; its
sha256 is appended to protocol-hashes.jsonl here at the start of every phase).

    --run screens 2026-11-28-token-unlocks/screen.py events     # schedules -> events (no prices)
    --run screens 2026-11-28-token-unlocks/screen.py prices     # Binance 1d klines + funding (resumable)
    --run screens 2026-11-28-token-unlocks/screen.py identity   # coins.llama.fi vs Binance at 2026-10-01
    --run screens 2026-11-28-token-unlocks/screen.py sim        # the replay -> results.json, units.json.gz
    --run screens 2026-11-28-token-unlocks/screen.py count      # download progress only
"""
from __future__ import annotations

import csv
import gzip
import hashlib
import io
import json
import math
import re
import sys
import time
import urllib.error
import urllib.request
import zipfile
from collections import Counter, defaultdict
from concurrent.futures import ThreadPoolExecutor
from datetime import datetime, timedelta, timezone

from lab import common as c

HERE = c.ROOT / "screens" / "2026-11-28-token-unlocks"
LOGS = c.ROOT / "logs" / "screen-2026-11-28-unlocks"
EMI = LOGS / "emissions"
DS = "https://defillama-datasets.llama.fi"
BV = "https://data.binance.vision/data/futures/um/monthly"
c.set_rate("defillama-datasets.llama.fi", 4.0)   # public dataset host (static JSON); no published limit
c.set_rate("coins.llama.fi", 2.0)                # free API, published 500 requests a minute; far below
# data.binance.vision: the lab's default 5/s (common.py)
DAY = 86400
CATS = ("insiders", "privateSale")
MIN_SIZE = 0.01
D_FIRST = datetime(2025, 1, 15, tzinfo=timezone.utc)
D_LAST = datetime(2026, 10, 31, tzinfo=timezone.utc)
HOLD = 14
MIN_AGE_D, VOL_DAYS, MIN_VOL = 30, 30, 2_000_000.0
COST = {"primary": 0.0040, "stress": 0.0080}     # two legs x entry and exit x (fee + slippage)
STAKE, BANK, MAX_OPEN = 150.0, 1000.0, 12
WINDOW_DAYS = 668                                 # 2025-01-01 .. 2026-10-31
BAR_T = 2.52
MIN_EVENTS = 300
ID_TS = int(datetime(2026, 10, 1, tzinfo=timezone.utc).timestamp())
KL_MONTHS = [f"{y}-{m:02d}" for y in (2024, 2025, 2026) for m in range(1, 13)
             if "2024-11" <= f"{y}-{m:02d}" <= "2026-10"]
FU_MONTHS = [m for m in KL_MONTHS if m >= "2024-12"]
STARTED = time.monotonic()
DEADLINE_S = 18 * 60


def log_protocol(phase: str) -> None:
    sha = hashlib.sha256((HERE / "PROTOCOL.md").read_bytes()).hexdigest()
    c.append_jsonl(HERE / "protocol-hashes.jsonl", {"phase": phase, "file": "PROTOCOL.md", "at": c.iso(c.now()),
                                                    "sha256": sha})


def rgz(p):
    try:
        return json.loads(gzip.decompress(p.read_bytes()))
    except (OSError, EOFError, json.JSONDecodeError):
        return None


def wgz(p, obj):
    p.parent.mkdir(parents=True, exist_ok=True)
    tmp = p.with_name(p.name + ".tmp")
    tmp.write_bytes(gzip.compress(json.dumps(obj, separators=(",", ":")).encode(), 6))
    tmp.replace(p)


def d0(ts: float) -> datetime:
    t = datetime.fromtimestamp(ts, timezone.utc)
    return t.replace(hour=0, minute=0, second=0, microsecond=0)


# ---------- schedules ----------

def schedule(r: dict):
    cliffs, lin = [], defaultdict(list)
    for e in (r.get("metadata") or {}).get("events") or []:
        ts = e.get("timestamp")
        if ts is None:
            continue
        n = [float(x) for x in (e.get("noOfTokens") or []) if x is not None]
        cat = e.get("category") or "?"
        if e.get("unlockType") == "cliff":
            cliffs.append((int(ts), sum(n), cat))
        elif e.get("unlockType") == "linear":
            lin[cat].append((int(ts), n[-1] if n else 0.0, float(e.get("rateDurationDays") or 0)))
    return cliffs, {k: sorted(v) for k, v in lin.items()}


def supply_before(t: int, cliffs, lin) -> float:
    s = sum(n for ts, n, _ in cliffs if ts < t)
    for L in lin.values():
        for i, (ts, rate, dur) in enumerate(L):
            if t <= ts:
                continue
            end = ts + dur * DAY
            if i + 1 < len(L):
                end = min(end, L[i + 1][0])
            s += rate * max(0.0, min(t, end) - ts) / (7 * DAY)
    return s


def binance_usdt() -> set:
    perps, marker = set(), ""
    while True:
        url = ("https://s3-ap-northeast-1.amazonaws.com/data.binance.vision?delimiter=/&prefix=data/futures/um/"
               f"monthly/klines/{'&marker=' + marker if marker else ''}")
        txt = c.get_text(url)
        ps = re.findall(r"<Prefix>data/futures/um/monthly/klines/([A-Z0-9]+)/</Prefix>", txt)
        perps |= set(ps)
        if "<IsTruncated>true</IsTruncated>" in txt and ps:
            marker = f"data/futures/um/monthly/klines/{ps[-1]}/"
        else:
            return {p for p in perps if p.endswith("USDT")}


def phase_events() -> None:
    log_protocol("events")
    slugs = c.get(f"{DS}/emissionsProtocolsList")
    em = {}
    for s in slugs:
        f = EMI / f"{s}.json.gz"
        r = rgz(f) if f.exists() else None
        if r is None:
            try:
                r = c.get(f"{DS}/emissions/{s}")
                wgz(f, r)
            except Exception as e:  # noqa: BLE001
                print("schedule failed", s, repr(e)[:100])
                continue
        em[s] = r
    gids = sorted({r.get("gecko_id") for r in em.values() if isinstance(r, dict) and r.get("gecko_id")})
    sym = {}
    for i in range(0, len(gids), 60):
        keys = ",".join(f"coingecko:{g}" for g in gids[i:i + 60])
        r = c.get(f"https://coins.llama.fi/prices/current/{keys}")
        for k, v in (r.get("coins") or {}).items():
            sym[k.split(":", 1)[1]] = (v.get("symbol") or "").upper()
    usdt = binance_usdt()
    by_symbol = defaultdict(list)
    for s, r in em.items():
        g = r.get("gecko_id")
        sy = sym.get(g or "")
        if not sy:
            continue
        for k, mult in ((f"{sy}USDT", 1), (f"1000{sy}USDT", 1000), (f"1000000{sy}USDT", 10 ** 6)):
            if k in usdt:
                n_cl = sum(1 for e in (r.get("metadata") or {}).get("events") or [] if e.get("unlockType") == "cliff")
                by_symbol[k].append((n_cl, s, g, mult))
                break
    # a symbol reached from several protocols keeps the one with the most cliff events (chosen blind to prices)
    universe, dup = {}, 0
    for k, lst in by_symbol.items():
        lst.sort(reverse=True)
        dup += len(lst) - 1
        n_cl, s, g, mult = lst[0]
        universe[k] = {"slug": s, "gecko": g, "mult": mult}
    events, n_raw = [], Counter()
    for k, u in universe.items():
        cliffs, lin = schedule(em[u["slug"]])
        day = defaultdict(lambda: [0.0, Counter()])
        for ts, n, cat in cliffs:
            if cat in CATS:
                dd = d0(ts)
                day[dd][0] += n
                day[dd][1][cat] += n
        for dd, (n, cc) in day.items():
            if not (D_FIRST <= dd <= D_LAST):
                continue
            n_raw["in window"] += 1
            sb = supply_before(int(dd.timestamp()), cliffs, lin)
            if sb <= 0:
                n_raw["no supply before"] += 1
                continue
            size = n / sb
            if size < MIN_SIZE:
                n_raw["below 1%"] += 1
                continue
            events.append({"sym": k, "slug": u["slug"], "D": dd.strftime("%Y-%m-%d"), "size": round(size, 6),
                           "cats": {a: round(b) for a, b in cc.items()}})
    events.sort(key=lambda e: (e["D"], e["sym"]))
    wgz(HERE / "events.json.gz", {"universe": universe, "events": events, "counts": dict(n_raw),
                                  "duplicate_protocols": dup})
    print(f"universe {len(universe)} symbols ({dup} duplicate protocols dropped); events >= 1%: {len(events)}; "
          f"counts {dict(n_raw)}")
    print("events a month:", dict(sorted(Counter(e["D"][:7] for e in events).items())))


# ---------- prices ----------

def fetch_zip(url: str):
    try:
        raw = c._send(urllib.request.Request(url, headers={"User-Agent": "paper-lab/1"}))
    except urllib.error.HTTPError as e:
        if e.code == 404:
            return "missing"
        raise
    z = zipfile.ZipFile(io.BytesIO(raw))
    return z.read(z.namelist()[0]).decode()


def get_file(kind: str, s: str, m: str) -> str:
    f = LOGS / kind / s / f"{m}.json.gz"
    if f.exists():
        return "have"
    url = (f"{BV}/klines/{s}/1d/{s}-1d-{m}.zip" if kind == "kl" else f"{BV}/fundingRate/{s}/{s}-fundingRate-{m}.zip")
    try:
        txt = fetch_zip(url)
    except Exception as e:  # noqa: BLE001 -- not stored, so a rerun retries it
        return f"error {e!r:.80}"
    if txt == "missing":
        wgz(f, {"missing": True})
        return "missing"
    rows = []
    for row in csv.reader(io.StringIO(txt)):
        if not row or not row[0].strip().isdigit():
            continue
        if kind == "kl":
            t = int(row[0])
            t = t // 1000 if t > 10 ** 14 else t       # microseconds in some newer files
            rows.append([t // 1000, float(row[1]), float(row[7])])
        else:
            t = int(row[0])
            t = t // 1000 if t > 10 ** 14 else t
            rows.append([t // 1000, float(row[2])])
    wgz(f, {"rows": rows})
    return "ok"


def phase_prices() -> None:
    log_protocol("prices")
    ev = rgz(HERE / "events.json.gz")
    syms = sorted(ev["universe"])
    jobs = [("kl", s, m) for s in syms for m in KL_MONTHS] + [("fu", s, m) for s in syms for m in FU_MONTHS]
    todo = [j for j in jobs if not (LOGS / j[0] / j[1] / f"{j[2]}.json.gz").exists()]
    print(f"{len(jobs)} files, {len(todo)} to fetch", flush=True)
    res = Counter()
    with ThreadPoolExecutor(8) as ex:
        for i in range(0, len(todo), 200):
            if time.monotonic() - STARTED > DEADLINE_S:
                print("deadline: rerun to continue", flush=True)
                break
            for r in ex.map(lambda j: get_file(*j), todo[i:i + 200]):
                res[r.split(" ")[0]] += 1
            print(f"{i + 200}/{len(todo)} {dict(res)}", flush=True)
    left = sum(1 for j in jobs if not (LOGS / j[0] / j[1] / f"{j[2]}.json.gz").exists())
    print(f"done this run {dict(res)}; still to fetch {left}")
    if left == 0:
        (LOGS / "prices.done").write_text(c.iso(c.now()))


def load(kind: str, s: str, months) -> tuple[list, list]:
    rows, missing = [], []
    for m in months:
        j = rgz(LOGS / kind / s / f"{m}.json.gz")
        if j is None or j.get("missing"):
            missing.append(m)
            continue
        rows += j["rows"]
    rows.sort()
    return rows, missing


# ---------- identity ----------

def phase_identity() -> None:
    log_protocol("identity")
    ev = rgz(HERE / "events.json.gz")
    uni = ev["universe"]
    gk = sorted({u["gecko"] for u in uni.values()})
    px = {}
    for i in range(0, len(gk), 50):
        keys = ",".join(f"coingecko:{g}" for g in gk[i:i + 50])
        r = c.get(f"https://coins.llama.fi/prices/historical/{ID_TS}/{keys}", searchWidth="6h")
        for k, v in (r.get("coins") or {}).items():
            px[k.split(":", 1)[1]] = v.get("price")
    ok, why = {}, Counter()
    for s, u in sorted(uni.items()):
        kl, _ = load("kl", s, ["2026-10"])
        op = next((o for t, o, q in kl if t == ID_TS), None)
        lp = px.get(u["gecko"])
        if op is None or lp is None or lp <= 0:
            why["no price"] += 1
            continue
        ratio = (op / u["mult"]) / lp
        if 1 / 1.15 <= ratio <= 1.15:
            ok[s] = round(ratio, 4)
        else:
            why["mismatch"] += 1
    c.write_json(HERE / "identity.json", {"checked_at": ID_TS, "ok": ok, "dropped": dict(why)})
    print(f"identity: {len(ok)} of {len(uni)} pass; dropped {dict(why)}")


# ---------- the replay ----------

def phase_sim() -> None:
    log_protocol("sim")
    ev = rgz(HERE / "events.json.gz")
    ids = c.read_json(HERE / "identity.json")["ok"]
    syms = sorted(ids)
    import bisect
    opens, vol, first, ftimes, fcum, fmiss = {}, {}, {}, {}, {}, {}
    for s in syms:
        kl, _ = load("kl", s, KL_MONTHS)
        opens[s] = {t: o for t, o, q in kl}
        vol[s] = {t: q for t, o, q in kl}
        first[s] = kl[0][0] if kl else None
        fr, miss = load("fu", s, FU_MONTHS)
        ftimes[s] = [t for t, r in fr]
        cum = [0.0]
        for t, r in fr:
            cum.append(cum[-1] + r)
        fcum[s], fmiss[s] = cum, set(miss)
    _trad = {}

    def tradable(s, te):
        k = (s, te)
        if k not in _trad:
            if first.get(s) is None or first[s] > te - MIN_AGE_D * DAY:
                _trad[k] = False
            else:
                q = [vol[s][t] for t in range(te - VOL_DAYS * DAY, te, DAY) if t in vol[s]]
                _trad[k] = bool(q) and sum(q) / len(q) >= MIN_VOL
        return _trad[k]

    def fsum(s, a, b):
        """Sum of funding rates settled in (a, b]."""
        T, C = ftimes[s], fcum[s]
        return C[bisect.bisect_right(T, b)] - C[bisect.bisect_right(T, a)]

    def months_of(a, b):
        out, t = set(), a
        while t <= b:
            out.add(datetime.fromtimestamp(t, timezone.utc).strftime("%Y-%m"))
            t += DAY
        return out

    def leg(s, a, b):
        """Hedged short return per $1 (before costs) and funding parts, or None."""
        if s not in opens or a not in opens[s] or b not in opens[s]:
            return None
        bask = [x for x in syms if x != s and a in opens[x] and b in opens[x] and tradable(x, a)]
        if not bask:
            return None
        rt = opens[s][b] / opens[s][a] - 1
        rb = sum(opens[x][b] / opens[x][a] - 1 for x in bask) / len(bask)
        ft = fsum(s, a, b)
        fb = sum(fsum(x, a, b) for x in bask) / len(bask)
        return {"rt": rt, "rb": rb, "ft": ft, "fb": fb, "nb": len(bask)}

    counts = Counter()
    taken, last_exit = [], {}
    for e in ev["events"]:
        s = e["sym"]
        counts["events >= 1%"] += 1
        if s not in ids:
            counts["no identity"] += 1
            continue
        D = int(datetime.strptime(e["D"], "%Y-%m-%d").replace(tzinfo=timezone.utc).timestamp())
        E = D - HOLD * DAY
        if E not in opens[s] or D not in opens[s]:
            counts["no price"] += 1
            continue
        if not tradable(s, E):
            counts["not tradable"] += 1
            continue
        if last_exit.get(s, 0) > E:
            counts["overlaps own position"] += 1
            continue
        if months_of(E, D) & fmiss[s]:
            counts["no funding file"] += 1
            continue
        L = leg(s, E, D)
        if L is None:
            counts["no basket"] += 1
            continue
        last_exit[s] = D
        gross = -L["rt"] + L["rb"] + L["ft"] - L["fb"]
        u = {**e, "E": E, "Dts": D, **{k: round(v, 6) for k, v in L.items()},
             "r": gross - COST["primary"], "r_stress": gross - COST["stress"]}
        # information: 7-day window and the post-unlock window
        L7 = leg(s, D - 7 * DAY, D)
        u["r7"] = (-L7["rt"] + L7["rb"] + L7["ft"] - L7["fb"] - COST["primary"]) if L7 else None
        Lp = leg(s, D, D + HOLD * DAY)
        u["r_post"] = (-Lp["rt"] + Lp["rb"] + Lp["ft"] - Lp["fb"] - COST["primary"]) if Lp else None
        taken.append(u)
        counts["taken"] += 1
    passing_1_3 = counts["events >= 1%"] - counts["no identity"]
    no_price_share = counts["no price"] / passing_1_3 if passing_1_3 else 1.0

    def stats(units, key="r"):
        xs = [u[key] for u in units if u.get(key) is not None]
        cl = [datetime.fromtimestamp(u["E"], timezone.utc).strftime("%Y-%m-%d") for u in units if u.get(key) is not None]
        m, t = c.clustered_t(xs, cl)
        sd = (sum((x - m) ** 2 for x in xs) / (len(xs) - 1)) ** 0.5 if len(xs) > 1 else None
        return {"n": len(xs), "mean": m, "t": t, "sd": sd, "clusters": len(set(cl))}

    def bank(units, key="r"):
        """$150 short + $150 basket per event, at most 12 open, booked at exit; daily marks for the ruin rule."""
        open_, pnl, took, skipped, ruin, marks = [], 0.0, [], 0, None, []
        evs = sorted(units, key=lambda u: (u["E"], u["sym"]))
        days = sorted({t for u in evs for t in range(u["E"], u["Dts"] + DAY, DAY)})
        i = 0
        for day in days:
            for u in [u for u in open_ if u["Dts"] <= day]:
                pnl += STAKE * u[key]
                open_.remove(u)
            while i < len(evs) and evs[i]["E"] <= day:
                u = evs[i]
                i += 1
                if u["E"] < day:
                    continue
                if len(open_) >= MAX_OPEN:
                    skipped += 1
                    continue
                open_.append(u)
                took.append(u)
            if open_ and ruin is None:
                unreal = 0.0
                for u in open_:
                    s = u["sym"]
                    p = opens[s].get(day)
                    if p is None:
                        continue
                    unreal += STAKE * (-(p / opens[s][u["E"]] - 1))
                    bk = [x for x in syms if x != s and u["E"] in opens[x] and day in opens[x]]
                    if bk:
                        unreal += STAKE * sum(opens[x][day] / opens[x][u["E"]] - 1 for x in bk) / len(bk)
                eq = BANK + pnl + unreal
                marks.append((day, eq))
                if eq <= 0.02 * 2 * STAKE * len(open_):
                    ruin = datetime.fromtimestamp(day, timezone.utc).strftime("%Y-%m-%d")
        for u in open_:
            pnl += STAKE * u[key]
        # information: daily change of marked equity against the equal-weight basket's daily return
        xs, ys = [], []
        for (d1, e1), (d2, e2) in zip(marks, marks[1:]):
            if d2 - d1 != DAY:
                continue
            bk = [x for x in syms if d1 in opens[x] and d2 in opens[x]]
            if bk:
                xs.append(e2 - e1)
                ys.append(sum(opens[x][d2] / opens[x][d1] - 1 for x in bk) / len(bk))
        corr = None
        if len(xs) > 2:
            mx, my = sum(xs) / len(xs), sum(ys) / len(ys)
            sxy = sum((a - mx) * (b - my) for a, b in zip(xs, ys))
            sxx, syy = sum((a - mx) ** 2 for a in xs), sum((b - my) ** 2 for b in ys)
            corr = sxy / math.sqrt(sxx * syy) if sxx > 0 and syy > 0 else None
        return {"pnl": pnl, "monthly_pct": pnl / BANK * 30 / WINDOW_DAYS * 100, "taken": len(took),
                "skipped_full": skipped, "ruin": ruin, "corr_with_basket_daily": corr}

    prim, stre = stats(taken, "r"), stats(taken, "r_stress")
    by_tok = defaultdict(float)
    for u in taken:
        by_tok[u["sym"]] += u["r"]
    best = max(by_tok, key=by_tok.get) if by_tok else None
    wo = [u for u in taken if u["sym"] != best]
    b_prim, b_stress, b_wo = bank(taken, "r"), bank(taken, "r_stress"), bank(wo, "r")
    wo_s = stats(wo, "r")
    gates = {
        "luck": bool(prim["mean"] is not None and prim["mean"] > 0 and (prim["t"] or 0) >= BAR_T),
        "stress": bool(stre["mean"] is not None and stre["mean"] > 0),
        "money": b_prim["monthly_pct"] >= 5.0 and b_prim["ruin"] is None,   # a ruined bank fails the money gate
        "not_one_bet": bool(wo_s["mean"] is not None and wo_s["mean"] > 0 and b_wo["monthly_pct"] >= 2.5),
    }
    void = len(taken) < MIN_EVENTS or no_price_share > 0.20
    verdict = "VOID" if void else ("PASS-SCREEN" if all(gates.values()) else "FAIL")
    months = max(1.0, WINDOW_DAYS / 30)
    rate = len(taken) / months
    n_stage = rate * 42 / 30
    power_n = ((2.84 * stre["sd"] / stre["mean"]) ** 2) if (stre["mean"] and stre["mean"] > 0 and stre["sd"]) else None

    def sub(f):
        return stats([u for u in taken if f(u)], "r")

    info = {
        "post_window": stats(taken, "r_post"),
        "window_7d": stats(taken, "r7"),
        "size_1_2pct": sub(lambda u: u["size"] < 0.02),
        "size_2_5pct": sub(lambda u: 0.02 <= u["size"] < 0.05),
        "size_5pct_up": sub(lambda u: u["size"] >= 0.05),
        "insiders_only": sub(lambda u: set(u["cats"]) == {"insiders"}),
        "private_only": sub(lambda u: set(u["cats"]) == {"privateSale"}),
        "both": sub(lambda u: set(u["cats"]) == {"insiders", "privateSale"}),
        "year_2025": sub(lambda u: u["D"] < "2026"),
        "year_2026": sub(lambda u: u["D"] >= "2026"),
        "token_leg_mean": sum(-u["rt"] for u in taken) / len(taken) if taken else None,
        "basket_leg_mean": sum(u["rb"] for u in taken) / len(taken) if taken else None,
        "funding_net_mean": sum(u["ft"] - u["fb"] for u in taken) / len(taken) if taken else None,
        "tokens": len(by_tok), "best_token": best, "best_token_sum_r": by_tok.get(best),
        "events_a_month": rate, "stage_42d_events": n_stage, "power_n_needed_at_stress": power_n,
    }
    res = {"verdict": verdict, "gates": gates, "bar_t": BAR_T, "counts": dict(counts),
           "no_price_share": no_price_share,
           "no_price_or_identity_share": ((counts["no price"] + counts["no identity"]) / counts["events >= 1%"]
                                          if counts["events >= 1%"] else None),
           "primary": prim, "stress": stre, "without_best": wo_s,
           "bank_primary": b_prim, "bank_stress": b_stress, "bank_without_best": b_wo, "info": info,
           "registration_power_ok": bool(verdict == "PASS-SCREEN" and power_n is not None and n_stage >= power_n)}
    c.write_json(HERE / "results.json", res)
    wgz(HERE / "units.json.gz", [{k: u[k] for k in ("sym", "D", "size", "cats", "E", "rt", "rb", "ft", "fb", "nb",
                                                     "r", "r_stress", "r7", "r_post")} for u in taken])
    log_protocol("results")
    print(json.dumps(res, indent=1, default=str))


def phase_count() -> None:
    for k in ("kl", "fu"):
        d = LOGS / k
        n = sum(1 for _ in d.rglob("*.json.gz")) if d.exists() else 0
        print(k, n)


if __name__ == "__main__":
    {"events": phase_events, "prices": phase_prices, "identity": phase_identity, "sim": phase_sim,
     "count": phase_count}[sys.argv[1]]()
