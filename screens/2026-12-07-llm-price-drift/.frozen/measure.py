"""Measurement (lead directive 9, reports/lead-20261207-4.md): do E4's and E5's forecasts predict where the market's
midpoint goes? Director, 2026-12-07. Rules: PROTOCOL.md; gates: gates.json. No bet, no change to E4 or E5.

    --run screens 2026-12-07-llm-price-drift/measure.py interim   # a reading now, information only
    --run screens 2026-12-07-llm-price-drift/measure.py final     # exits 3 until the window is complete

`interim` writes work/interim-<UTC stamp>.json. `final` writes results.json once the 100th forecast of the window
(rule 2) is 7 days and 1 hour old; before that it prints coverage and exits 3.
"""
from __future__ import annotations

import json
import math
import sys
from collections import Counter, defaultdict
from concurrent.futures import ThreadPoolExecutor

from lab import common as c

HERE = c.ROOT / "screens" / "2026-12-07-llm-price-drift"
WORK = HERE / "work"
EXPS = {"E4": c.ROOT / "experiments" / "E4-llm-early", "E5": c.ROOT / "experiments" / "E5-llm-short"}
CLOB = "https://clob.polymarket.com/prices-history"   # 410 Gone since 2026-12-11; kept for the record, not called
V2 = "https://data-api.polymarket.com/v2/prices-history"
c.set_rate("data-api.polymarket.com", 9.0)   # no published limit found; the lab ran this host at 25 a second
#                                              (screens/2026-11-22-wallet-follow/pm.py) without HTTP 429; 9 stays under
DAY = 86400
HORIZONS = (1, 3, 7)
WINDOW_N = 100
GAP_MIN = 0.06
MARGIN_S = 3600
BANDS = ((0.0, 0.03, "<3c"), (0.03, 0.06, "3-6c"), (0.06, 0.12, "6-12c"), (0.12, 9.0, ">=12c"))


def ts(s: str) -> int:
    return int(c.parse(s).timestamp())


def rows_now() -> tuple[list[dict], list[dict]]:
    """Rule 1: one row per forecast market with a probability and a two-sided first book read; and the records."""
    rows, recs = [], []
    for eid, d in EXPS.items():
        for rec in c.read_jsonl(d / "state" / "forecasts.jsonl"):
            rec["_exp"] = eid
            recs.append(rec)
            for m in rec.get("markets") or []:
                s1, q = m.get("s1") or {}, m.get("p_yes")
                if not isinstance(q, (int, float)) or not (0 <= q <= 1):
                    continue
                if not all(isinstance(s1.get(k), (int, float)) for k in ("bid", "ask", "mid", "spread")):
                    continue
                if s1["spread"] <= 0 or not s1.get("at"):
                    continue
                rows.append({"exp": eid, "event": str(rec["key"]), "market": str(m["id"]), "token": m["token"],
                             "t0": ts(s1["at"]), "end": ts(m["end"]) if m.get("end") else None,
                             "q": float(q), "mid0": float(s1["mid"]), "spread0": float(s1["spread"]),
                             "gap": float(q) - float(s1["mid"]),
                             "bet": rec.get("status") == "bought" and (rec.get("pick") or {}).get("market") == m["id"],
                             "status": rec.get("status")})
    return rows, recs


def window(rows: list[dict]) -> tuple[list[str], int | None]:
    """Rule 2: the first 100 events (both experiments) by their first book read; the time the window completes."""
    first = {}
    for r in rows:
        first[r["event"]] = min(first.get(r["event"], r["t0"]), r["t0"])
    order = sorted(first, key=lambda e: (first[e], e))[:WINDOW_N]
    done = (max(first[e] for e in order) + 7 * DAY + MARGIN_S) if len(order) == WINDOW_N else None
    return order, done


def as_of(token: str, at: int):
    """Rule 3: the YES token's last price-history point at or before `at`, as (time, price); None when there is none;
    ("error", text) when the fetch failed. Fix 2026-12-18: the CLOB's /prices-history answers 410 Gone since 2026-12-11
    (docs.polymarket.com/changelog/predictions); its replacement, Data API v2 /prices-history with `as_of`, returns
    exactly this point (LEARNINGS, strategy 25's data note)."""
    for attempt in range(3):
        try:
            d = c.get(V2, token_id=token, as_of=at).get("data") or []
            return (int(d[-1]["timestamp"]), float(d[-1]["price"])) if d else None
        except c.Transient as e:
            if attempt == 2:
                return ("error", repr(e)[:120])
        except Exception as e:  # noqa: BLE001  a failed fetch leaves the row without a path; it is counted
            return ("error", repr(e)[:120])


def attach_paths(rows: list[dict], now: int) -> None:
    def one(r):
        out = {}
        for k in HORIZONS:
            tk = r["t0"] + k * DAY
            if tk <= now:
                out[k] = as_of(r["token"], tk)
        return out

    with ThreadPoolExecutor(8) as ex:
        paths = list(ex.map(one, rows))
    for r, h in zip(rows, paths):
        errs = [v[1] for v in h.values() if v and v[0] == "error"]
        r["fetch_error"] = errs[0] if errs else None
        # a point counts only inside the path's own window [t0, t0 + k days] (never before t0, rule 3)
        pts = {k: v for k, v in h.items() if v and v[0] != "error" and r["t0"] <= v[0] <= r["t0"] + k * DAY}
        r["points"] = len(pts)
        for k in HORIZONS:
            tk = r["t0"] + k * DAY
            r[f"move{k}"] = (pts[k][1] - r["mid0"]) if (tk <= now and k in pts and not r["fetch_error"]) else None
            r[f"ended{k}"] = bool(r["end"] is not None and r["end"] <= tk)
        r["ph0"] = None


def ols_clustered(xs: list[float], ys: list[float], gs: list[str]) -> tuple:
    """Slope of y on x with an intercept, and its t from a standard error clustered by g."""
    n = len(xs)
    if n < 3:
        return None, None
    mx, my = sum(xs) / n, sum(ys) / n
    sxx = sum((x - mx) ** 2 for x in xs)
    if sxx <= 0:
        return None, None
    b = sum((x - mx) * (y - my) for x, y in zip(xs, ys)) / sxx
    a = my - b * mx
    g: dict = defaultdict(float)
    for x, y, k in zip(xs, ys, gs):
        g[k] += (x - mx) * (y - a - b * x)
    G = len(g)
    if G < 2:
        return b, None
    var = G / (G - 1) * sum(v * v for v in g.values()) / sxx ** 2
    return b, (b / math.sqrt(var) if var > 0 else None)


def summary(rows: list[dict]) -> dict:
    out = {"rows": len(rows), "events": len({r["event"] for r in rows}),
           "fetch_errors": sum(1 for r in rows if r.get("fetch_error")),
           "rows_without_points": sum(1 for r in rows if not r.get("points"))}
    for k in HORIZONS:
        rk = [r for r in rows if r.get(f"move{k}") is not None]
        b, t = ols_clustered([r["gap"] for r in rk], [r[f"move{k}"] for r in rk], [r["event"] for r in rk])
        big = [r for r in rk if abs(r["gap"]) >= GAP_MIN]
        sgn = lambda r: 1 if r["gap"] > 0 else -1   # noqa: E731
        mv = [sgn(r) * r[f"move{k}"] for r in big]
        m_mv, t_mv = c.clustered_t(mv, [r["event"] for r in big]) if len(big) >= 2 else ((mv[0] if mv else None), None)
        sp = sum(r["spread0"] for r in big) / len(big) if big else None
        h = {"rows": len(rk), "events": len({r["event"] for r in rk}), "slope": b, "slope_t": t,
             "rows_gap6": len(big), "events_gap6": len({r["event"] for r in big}),
             "share_gap6_moved_toward": (sum(1 for x in mv if x > 0) / len(mv)) if mv else None,
             "mean_move_toward_c_gap6": 100 * m_mv if m_mv is not None else None, "t_move_gap6": t_mv,
             "mean_spread_c_gap6": 100 * sp if sp is not None else None,
             "mean_half_spread_c_gap6": 50 * sp if sp is not None else None,
             "move_minus_spread_c": (100 * (m_mv - sp)) if (m_mv is not None and sp is not None) else None,
             "ended_by_horizon": sum(1 for r in rk if r[f"ended{k}"])}
        bands = {}
        for lo, hi, lab in BANDS:
            sub = [r for r in rk if lo <= abs(r["gap"]) < hi]
            xs = [sgn(r) * r[f"move{k}"] for r in sub]
            m, tt = c.clustered_t(xs, [r["event"] for r in sub]) if len(sub) >= 2 else ((xs[0] if xs else None), None)
            bands[lab] = {"rows": len(sub), "mean_move_toward_c": 100 * m if m is not None else None, "t": tt}
        h["by_gap_band"] = bands
        for lab, sub in (("bet", [r for r in rk if r["bet"]]), ("no_bet", [r for r in rk if not r["bet"]])):
            xs = [sgn(r) * r[f"move{k}"] for r in sub]
            m, tt = c.clustered_t(xs, [r["event"] for r in sub]) if len(sub) >= 2 else ((xs[0] if xs else None), None)
            bb, bt = ols_clustered([r["gap"] for r in sub], [r[f"move{k}"] for r in sub], [r["event"] for r in sub])
            h[lab] = {"rows": len(sub), "mean_move_toward_c": 100 * m if m is not None else None, "t": tt,
                      "slope": bb, "slope_t": bt}
        out[f"d{k}"] = h
    return out


def diagnosis(recs: list[dict]) -> dict:
    """Directive 9's last item: why forecasts led to no bet, in counts, from each experiment's own frozen numbers."""
    out = {}
    for eid, d in EXPS.items():
        p = c.read_json(d / "params.json")
        lo, hi, theta = p["side_ask_min"], p["side_ask_max"], p["theta"]
        cnt = Counter()
        for rec in (r for r in recs if r["_exp"] == eid):
            st = rec.get("status")
            if st != "no_edge":
                cnt[st] += 1
                continue
            best, in_band = None, False
            for m in rec.get("markets") or []:
                s1, q = m.get("s1") or {}, m.get("p_yes")
                if not isinstance(q, (int, float)):
                    continue
                for side, a, qq in (("yes", s1.get("yes"), q), ("no", s1.get("no"), 1 - q)):
                    if not isinstance(a, (int, float)) or not (lo <= a <= hi):
                        continue
                    in_band = True
                    rate = m["fee_rate"] if isinstance(m.get("fee_rate"), (int, float)) else p["default_fee_rate"]
                    expo = m["fee_exp"] if isinstance(m.get("fee_exp"), (int, float)) else 1.0
                    fee = rate * (a * (1 - a)) ** expo
                    e = qq - a - fee
                    best = e if best is None else max(best, e)
            if not in_band:
                cnt["no_edge: no side's ask in the 35-92c band"] += 1
            elif best is not None and best < theta:
                cnt["no_edge: best edge under 6c"] += 1
            else:
                cnt["no_edge: other"] += 1
        ticks = c.read_jsonl(d / "state" / "ticks.jsonl")
        cnt["events skipped before a forecast: no market with a two-sided book 6c wide or less (ticks)"] = \
            sum(int(t.get("events_no_book") or 0) for t in ticks)
        out[eid] = dict(cnt)
    return out


def main(mode: str) -> None:
    now = int(c.now().timestamp())
    rows, recs = rows_now()
    order, done = window(rows)
    cover = {"now": c.iso(now), "rows": len(rows), "events": len({r["event"] for r in rows}),
             "events_in_window": len(order), "window_complete_at": c.iso(done) if done else None}
    first = {}
    for r in rows:
        first[r["event"]] = min(first.get(r["event"], r["t0"]), r["t0"])
    for k in HORIZONS:
        cover[f"events_with_{k}d_path"] = sum(1 for e, t in first.items() if t + k * DAY <= now)
    if done is None and len(first) >= 2:     # projection at the pace so far (information)
        span = max(first.values()) - min(first.values())
        rate = (len(first) - 1) / span if span > 0 else None
        cover["projected_100th_forecast"] = c.iso(min(first.values()) + (WINDOW_N - 1) / rate) if rate else None
        cover["projected_window_complete"] = c.iso(min(first.values()) + (WINDOW_N - 1) / rate + 7 * DAY
                                                   + MARGIN_S) if rate else None
    print(json.dumps(cover, indent=1), flush=True)
    if mode == "final":
        if done is None or now < done:
            print("window not complete; rerun `measure.py final` after", cover.get("window_complete_at")
                  or cover.get("projected_window_complete"))
            sys.exit(3)
        win = [r for r in rows if r["event"] in set(order)]
        attach_paths(win, done)            # nothing after the window's completion time is read
        s = summary(win)
        d7 = s["d7"]
        cands = [s[f"d{k}"]["move_minus_spread_c"] for k in (3, 7) if s[f"d{k}"]["move_minus_spread_c"] is not None]
        metrics = {"units": d7["events"], "slope_7d": d7["slope"] if d7["slope"] is not None else 0.0,
                   "slope_t_7d": d7["slope_t"] if d7["slope_t"] is not None else 0.0,
                   "move_minus_spread_c": max(cands) if cands else -1e9,
                   "rows_7d": d7["rows"], "rows_gap6_7d": d7["rows_gap6"]}
        c.write_json(HERE / "results.json", {"metrics": metrics, "summary": s, "coverage": cover,
                                             "diagnosis_no_bet": diagnosis(recs), "window_events": order})
        print(json.dumps(metrics, indent=1))
        return
    attach_paths(rows, now)
    s = summary(rows)
    out = {"kind": "interim reading, information only (rule 6)", "coverage": cover, "summary": s,
           "diagnosis_no_bet": diagnosis(recs),
           "rows": [{k: r.get(k) for k in ("exp", "event", "market", "t0", "q", "mid0", "spread0", "gap", "bet",
                                           "status", "points", "move1", "move3", "move7")} for r in rows]}
    WORK.mkdir(parents=True, exist_ok=True)
    name = f"interim-{c.iso(now).replace(':', '').replace('-', '')}.json"
    c.write_json(WORK / name, out)
    print(json.dumps({"coverage": cover, "d1": {k: v for k, v in s["d1"].items() if k not in ("by_gap_band",)},
                      "diagnosis_no_bet": out["diagnosis_no_bet"]}, indent=1, default=str))
    print("wrote", WORK / name)


if __name__ == "__main__":
    main(sys.argv[1])
