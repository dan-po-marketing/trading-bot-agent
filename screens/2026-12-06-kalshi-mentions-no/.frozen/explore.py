"""Exploration after the verdict (2026-12-06): where screen 35's loss came from. Information only: no rule, no gate.

    --run screens 2026-12-06-kalshi-mentions-no/explore.py

For every market with a decision hour under rules 2-6 (before rule 7's fill test and the bank), the YES midpoint at
the decision hour minus whether the word was said (the premium a NO buyer would collect), overall and by month,
decision hour, midpoint band and what rule 7 then did. For the markets rule 7 filled, the NO result per contract at
five prices. Reads only the cache in work/ and screen.py's own functions; writes work/explore.json."""
from __future__ import annotations

import importlib.util
import json
from collections import defaultdict
from datetime import datetime, timezone

from lab import common as c

HERE = c.ROOT / "screens" / "2026-12-06-kalshi-mentions-no"
_spec = importlib.util.spec_from_file_location("screen35", HERE / "screen.py")
s = importlib.util.module_from_spec(_spec)
_spec.loader.exec_module(s)


def said(m: dict):
    r = str(m.get("result") or "").lower()
    return 1.0 if r == "yes" else 0.0 if r == "no" else None


def stat(rows: list[dict], key: str) -> dict:
    """Mean in cents and its t clustered by event."""
    xs = [r[key] for r in rows if r.get(key) is not None]
    ev = [r["event"] for r in rows if r.get(key) is not None]
    if len(xs) < 2:
        return {"n": len(xs)}
    m, t = c.clustered_t(xs, ev)
    return {"n": len(xs), "events": len(set(ev)), "mean_cents": round(100 * m, 2),
            "t_by_event": round(t, 2) if t is not None else None}


def by(rows: list[dict], fn, key: str) -> dict:
    g = defaultdict(list)
    for r in rows:
        g[fn(r)].append(r)
    return {str(k): stat(v, key) for k, v in sorted(g.items())}


def main() -> None:
    s.check_series_file()
    ev, _ = s.universe(s.series())
    rows = []
    for k in sorted(ev):
        cd = s.rgz(s.WORK / "cd" / f"{s.safe(k)}.json.gz")
        for x in ev[k]:
            qs = cd["q"].get(x["ticker"]) or []
            y = said(x["m"])
            if y is None:
                continue
            for j in range(s.NDEC):
                h = x["H1"] + j * s.H
                if h >= x["close"]:
                    break
                q = s.standing(qs, h)
                if not s.two_sided(q) or q[2] - q[1] > s.MAXSPREAD + 1e-9 or not (s.LO - 1e-9 <= q[1] <= s.HI + 1e-9):
                    continue
                mid = (q[1] + q[2]) / 2
                a = 1.0 - q[1]
                r = {"event": k, "k": j + 1, "month": datetime.fromtimestamp(h, timezone.utc).strftime("%Y-%m"),
                     "band": "0.20-0.40" if mid < 0.40 else "0.40-0.60" if mid < 0.60 else "0.60-0.80",
                     "prem": mid - y}
                f = h + s.FILL
                if x["close"] <= f:
                    r["status"] = "closed_in_fill_hour"
                else:
                    qf = s.standing(qs, f)
                    if not s.two_sided(qf):
                        r["status"] = "fill_quote_not_two_sided"
                    else:
                        af = 1.0 - qf[1]
                        r["move"] = (qf[1] + qf[2]) / 2 - mid
                        if af > a + s.TOL + 1e-9:
                            r["status"] = "fill_price_moved"
                        else:
                            n = 1.0 - y
                            r["status"] = "filled"
                            r["no_protocol_fill"] = n - max(a, af)
                            r["no_fill_hour_ask"] = n - af
                            r["no_decision_ask"] = n - a
                            r["no_decision_mid"] = n - (1.0 - mid)
                            r["no_fill_hour_mid"] = n - (1.0 - (qf[1] + qf[2]) / 2)
                            r["fee"] = s.fee(max(a, af), x["fm"]) / s.C
                rows.append(r)
                break
    filled = [r for r in rows if r["status"] == "filled"]
    out = {
        "about": "Exploration after the verdict; information only. prem = YES midpoint at the decision hour minus "
                 "1 if the word was said (positive: YES was dear, NO cheap). move = YES midpoint at the fill hour "
                 "minus at the decision hour. no_* = NO payout minus a price, per contract, before the fee.",
        "decisions": len(rows),
        "premium_all_decisions": stat(rows, "prem"),
        "premium_by_status": by(rows, lambda r: r["status"], "prem"),
        "premium_by_month": by(rows, lambda r: r["month"], "prem"),
        "premium_by_decision_hour": by(rows, lambda r: r["k"], "prem"),
        "premium_by_mid_band": by(rows, lambda r: r["band"], "prem"),
        "yes_mid_move_h_to_f_by_status": by([r for r in rows if "move" in r], lambda r: r["status"], "move"),
        "filled_no_per_contract_before_fee": {key: stat(filled, key) for key in
                                              ("no_protocol_fill", "no_fill_hour_ask", "no_decision_ask",
                                               "no_decision_mid", "no_fill_hour_mid", "fee")},
    }
    (s.WORK / "explore.json").write_text(json.dumps(out, indent=1))
    print(json.dumps(out, indent=1))


if __name__ == "__main__":
    main()
