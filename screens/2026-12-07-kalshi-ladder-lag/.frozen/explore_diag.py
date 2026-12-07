"""Exploration after the verdict (information only; it never changes VERDICT.json): the diagnosis of screen 41's
positions (lead directive 7's addendum). Director, 2026-12-07.

Reads the frozen screen's positions (work/positions.json.gz) and its candle files, and splits each position's result
into the parts a taker pays: the gain at the fill minute's midpoint with no fee (the gain before costs, as in #47 and
#48), the half quote crossed at the fill and the fee. Also the model's calibration, the fill against the decision price,
and the same split by series, by minutes to the close and for the placebo arm. Writes work/diag.json.

    --run screens 2026-12-07-kalshi-ladder-lag/explore_diag.py
"""
from __future__ import annotations

import importlib.util
import json
from collections import defaultdict

from lab import common as c

HERE = c.ROOT / "screens" / "2026-12-07-kalshi-ladder-lag"
spec = importlib.util.spec_from_file_location("screen41", HERE / "screen.py")
S = importlib.util.module_from_spec(spec)
spec.loader.exec_module(S)
N = int(S.P["contracts"])
SCALE = float(S.P["month_days"]) / float(S.P["period_days"])


def side_mid(q, side):
    if not S.two_sided(q):
        return None
    m = (q[0] + q[1]) / 2
    return m if side == "yes" else 1 - m


def summ(rows: list, key: str) -> dict:
    """Mean of a per-contract value in cents, its t by date, and the dollars (x 25 contracts) a month on the bank."""
    rs = [r for r in rows if r.get(key) is not None]
    if not rs:
        return {"n": 0}
    days = defaultdict(float)
    for r in rs:
        days[r["date"]] += N * r[key]
    m_pos = sum(r[key] for r in rs) / len(rs)
    _, t = c.mean_t([days[d] for d in sorted(days)])
    total = sum(days.values())
    return {"n": len(rs), "c_per_contract": round(100 * m_pos, 3), "t_by_date": None if t is None else round(t, 2),
            "usd": round(total, 2), "usd_month": round(total * SCALE, 2),
            "pct_month": round(total * SCALE / float(S.P["bank_usd"]) * 100, 2)}


def enrich(arm: str, ps: list, events: dict, files: dict) -> list:
    by_key = defaultdict(list)
    for p in ps:
        by_key[S.gkey(events[p["event"]])].append(p)
    out = []
    for key, plist in by_key.items():
        need = {p["ticker"] for p in plist}
        raw = defaultdict(list)
        for k in files[key]:
            d = S.rgz(S.cand_file(key, k))
            for tk in need & d.keys():
                raw[tk].extend(d[tk])
        for p in plist:
            g = S.quote_grid(raw[p["ticker"]], p["close"])
            g0 = p["close"] - S.GRID_FROM_MIN * 60
            q1 = g[(p["fill_ts"] - g0) // 60]
            win, f, side = p["win"], p["fill"], p["side"]
            m1 = side_mid(q1, side)
            mt = side_mid((p["bid_t"], p["ask_t"]), side)
            ps_ = p["p"] if side == "yes" else 1 - p["p"]
            out.append({
                "date": p["date"], "series": p["series"], "kind": p["kind"], "tau": p["tau"], "side": side,
                "edge": p["edge"], "p_side": ps_, "fill": f, "dprice": p["dprice"], "win": win,
                "fee_c": p["fee"] / N,
                "at_fill_mid": None if m1 is None else win - m1,          # before costs (no spread, no fee)
                "at_fill_no_fee": win - f,                                # the ask paid, no fee
                "after_costs": p["pnl"] / N,                              # the screen's primary result
                "half_quote": None if m1 is None else f - m1,             # what crossing at the fill cost
                "at_decision_mid": None if mt is None else win - mt,
                "fill_minus_decision": round(f - p["dprice"], 6),
                "model_minus_fill": ps_ - f,
                "lag_c": p["lag_c"],
                "spread_fill": None if not S.two_sided(q1) else q1[1] - q1[0],
            })
    return out


def bucket(rows, keyf, keys=("at_fill_mid", "at_fill_no_fee", "after_costs")):
    g = defaultdict(list)
    for r in rows:
        g[keyf(r)].append(r)
    return {str(k): {"n": len(v), **{x: summ(v, x).get("c_per_contract") for x in keys},
                     "t_after_costs": summ(v, "after_costs").get("t_by_date"),
                     "usd_after_costs": summ(v, "after_costs").get("usd"),
                     "win": round(sum(r["win"] for r in v) / len(v), 4),
                     "mean_fill": round(sum(r["fill"] for r in v) / len(v), 4),
                     "mean_p_side": round(sum(r["p_side"] for r in v) / len(v), 4)}
            for k, v in sorted(g.items(), key=lambda kv: str(kv[0]))}


def main() -> None:
    pos = S.rgz(HERE / "work" / "positions.json.gz")
    events = {e["event"]: e for e in S.rgz(S.LOGS / "events.json.gz")}
    files = defaultdict(list)
    for key, k, tks, a, b in S.rgz(S.LOGS / "candle_jobs.json.gz"):
        files[key].append(k)
    res = {}
    for arm in ("rule", "placebo"):
        rows = enrich(arm, pos[arm], events, files)
        fees = sum(N * r["fee_c"] for r in rows)
        halfq = sum(N * r["half_quote"] for r in rows if r["half_quote"] is not None)
        res[arm] = {
            "split": {k: summ(rows, k) for k in ("at_fill_mid", "at_fill_no_fee", "after_costs", "at_decision_mid",
                                                  "half_quote", "fee_c", "fill_minus_decision", "model_minus_fill")},
            "fees_usd": round(fees, 2), "half_quote_usd": round(halfq, 2),
            "fill_mid_known": sum(1 for r in rows if r["at_fill_mid"] is not None), "positions": len(rows),
            "win_rate": round(sum(r["win"] for r in rows) / len(rows), 4) if rows else None,
            "mean_fill": round(sum(r["fill"] for r in rows) / len(rows), 4) if rows else None,
            "mean_p_side": round(sum(r["p_side"] for r in rows) / len(rows), 4) if rows else None,
            "mean_spread_fill_c": round(100 * sum(r["spread_fill"] for r in rows if r["spread_fill"] is not None)
                                        / max(1, sum(1 for r in rows if r["spread_fill"] is not None)), 3),
            "by_model_p": bucket(rows, lambda r: f"{min(9, int(r['p_side'] * 10)) * 10:02d}-{min(9, int(r['p_side'] * 10)) * 10 + 9:02d}"),
            "by_fill_vs_decision": bucket(rows, lambda r: ("a. 3c+ cheaper" if r["fill_minus_decision"] <= -0.03 else
                                                           "b. 1-2c cheaper" if r["fill_minus_decision"] < -0.005 else
                                                           "c. same" if r["fill_minus_decision"] <= 0.005 else
                                                           "d. 1c dearer")),
            "by_series": bucket(rows, lambda r: r["series"]),
            "by_kind": bucket(rows, lambda r: r["kind"]),
            "by_tau": bucket(rows, lambda r: f"{(r['tau'] - 10) // 10 * 10 + 10:02d}+"),
        }
    c.write_json(HERE / "work" / "diag.json", res)
    for arm in ("rule", "placebo"):
        print(arm, json.dumps({k: res[arm][k] for k in ("positions", "fill_mid_known", "win_rate", "mean_fill",
                                                        "mean_p_side", "mean_spread_fill_c", "fees_usd",
                                                        "half_quote_usd")}))
        for k, v in res[arm]["split"].items():
            print("  ", k, json.dumps(v))


if __name__ == "__main__":
    main()
