"""Exploration after the verdict (screens/README.md, section 6.5): it cannot change VERDICT.json.

Checks that the published-part rule behaves as designed and says where it lost:
- the spread of rule 4's log errors by k (days published), over the included weeks of the window;
- calibration at every 12:00 ET market-decision with a two-sided quote: the rule's P and the standing midpoint against
  the outcome, by P band and by k (Brier of each).

Run: .venv/bin/python -I lab/tick.py --run screens 2026-12-03-tsa-weekly/explore.py
"""
from __future__ import annotations

import importlib.util
import json
import math
import statistics as st
from collections import defaultdict
from datetime import timedelta

from lab import common as c

HERE = c.ROOT / "screens" / "2026-12-03-tsa-weekly"
spec = importlib.util.spec_from_file_location("tsa_screen", HERE / "screen.py")
S = importlib.util.module_from_spec(spec)
spec.loader.exec_module(S)


def main() -> None:
    ms, tsa = S.listing(), S.tsa_table()
    weeks, _ = S.universe(ms)
    cands = {mon: S.rgz(HERE / "work" / "candles" / f"{mon.isoformat()}.json.gz") for mon in weeks}
    out = {"error_sd_by_k": {}, "calibration_by_p": {}, "brier_by_k": {}}
    for k in range(5):
        es = []
        for mon in sorted(weeks):
            if k == 0 and S.excluded(mon - timedelta(days=7)):
                continue
            p, a = S.predict(mon, k, tsa), S.actual(mon, tsa)
            if p and a:
                es.append(math.log(a / p))
        out["error_sd_by_k"][k] = {"weeks": len(es), "mean_pct": 100 * st.mean(es), "sd_pct": 100 * st.stdev(es),
                                   "p95_abs_pct": 100 * sorted(abs(e) for e in es)[int(0.95 * len(es))]}
    all_weeks = S.tsa_weeks(tsa)
    cal = defaultdict(lambda: [0, 0.0, 0.0, 0.0])        # n, sum P, sum mid, sum outcome
    bk = defaultdict(lambda: [0, 0.0, 0.0])              # n, Brier model, Brier mid
    for mon in sorted(weeks):
        for k in range(5):
            if k == 0 and S.excluded(mon - timedelta(days=7)):
                continue
            pred = S.predict(mon, k, tsa)
            if pred is None:
                continue
            errs = []
            for w in reversed(all_weeks):
                if w >= mon or S.excluded(w) or (k == 0 and S.excluded(w - timedelta(days=7))):
                    continue
                pw, aw = S.predict(w, k, tsa), S.actual(w, tsa)
                if pw and aw:
                    errs.append(math.log(aw / pw))
                if len(errs) >= 52:
                    break
            if len(errs) < 26:
                continue
            T = S.et_ts(mon + timedelta(days=k), 12)
            for m in weeks[mon]:
                op, cl = c.parse(m["open"]).timestamp(), c.parse(m["close"]).timestamp()
                if not (op <= T and T + 3600 < cl):
                    continue
                q = S.quote(cands[mon].get(m["ticker"]) or [], T)
                if not q or not (S.valid(q[1]) and S.valid(q[2])):
                    continue
                cnt = sum(1 for e in errs if math.log(pred) + e > math.log(m["x"]))
                p = (cnt + 1) / (len(errs) + 2)
                mid = (q[1] + q[2]) / 2
                o = 1.0 if m["result"] == "yes" else 0.0
                band = f"{min(int(p * 10), 9) / 10:.1f}"
                r = cal[band]
                r[0] += 1; r[1] += p; r[2] += mid; r[3] += o
                b = bk[k]
                b[0] += 1; b[1] += (p - o) ** 2; b[2] += (mid - o) ** 2
    out["calibration_by_p"] = {k: {"n": v[0], "mean_p": v[1] / v[0], "mean_mid": v[2] / v[0], "freq_yes": v[3] / v[0]}
                               for k, v in sorted(cal.items())}
    out["brier_by_k"] = {k: {"n": v[0], "model": v[1] / v[0], "mid": v[2] / v[0]} for k, v in sorted(bk.items())}
    (HERE / "explore.json").write_text(json.dumps(out, indent=1))
    print(json.dumps(out, indent=1))


if __name__ == "__main__":
    main()
