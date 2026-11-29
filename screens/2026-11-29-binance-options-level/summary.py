"""Summarize probe.json into the numbers RESULT.md quotes (medians over the Mac records), and save summary.json.

    .venv/bin/python -I lab/tick.py --run screens 2026-11-29-binance-options-level/summary.py
"""
from __future__ import annotations

import json
import statistics as st
from pathlib import Path

D = Path(__file__).resolve().parent
p = json.loads((D / "probe.json").read_text())
out = {}
for u, rows in p["snaps"].items():
    b = [s["bid_iv"] for s in rows if s["bid_iv"]]
    m = [s["mark_iv"] for s in rows if s["mark_iv"]]
    a = [s["ask_iv"] for s in rows if s["ask_iv"]]
    rv = p["realized"].get(u, {})
    tr = [s["trades_24h_expiry"] for s in rows]
    o = {"records": len(rows), "bid_quoted": len(b), "bid": st.median(b) if b else None,
         "mark": st.median(m) if m else None, "ask": st.median(a) if a else None,
         "rv7": rv.get("rv7"), "rv30": rv.get("rv30"), "trades_min": min(tr), "trades_max": max(tr),
         "expiries": sorted({s["exp"] for s in rows}), "h_left": [min(s["h_left"] for s in rows), max(s["h_left"] for s in rows)]}
    if o["bid"] and o["rv30"]:
        o["bid_minus_rv30_pts"] = 100 * (o["bid"] - o["rv30"])
    if u in p["deribit"]:
        mk = {s["t"]: s["mark_iv"] for s in rows}
        diffs = [d["iv_median"] / 100 - mk[d["t"]] for d in p["deribit"][u] if d["iv_median"] and mk.get(d["t"])]
        o["deribit_minus_binance_mark_pts"] = 100 * st.median(diffs) if diffs else None
        o["deribit_records"] = len(diffs)
        o["deribit_trades"] = [min(d["n"] for d in p["deribit"][u] if d["n"]), max(d["n"] for d in p["deribit"][u])]
    out[u] = o
    f = lambda v: "-" if v is None else f"{100 * v:.1f}"
    print(f"{u:5s} recs {o['records']} exp {o['expiries']} h {o['h_left']}  bid {f(o['bid'])} ({o['bid_quoted']} quoted)  "
          f"mark {f(o['mark'])}  ask {f(o['ask'])}  rv7 {f(o['rv7'])}  rv30 {f(o['rv30'])}  "
          f"bid-rv30 {o.get('bid_minus_rv30_pts') and round(o['bid_minus_rv30_pts'], 1)}  trades {o['trades_min']}-{o['trades_max']}"
          + (f"  deribit-mark {o['deribit_minus_binance_mark_pts'] and round(o['deribit_minus_binance_mark_pts'], 1)} "
             f"over {o['deribit_records']} records, trades {o['deribit_trades']}" if "deribit_records" in o else ""))
(D / "summary.json").write_text(json.dumps(out, indent=1))
