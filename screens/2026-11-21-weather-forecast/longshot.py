"""Candidate 2 (README, written before this ran): NO on temperature buckets whose YES midpoint at T = D-1 12:00 UTC is
3-15 cents. Uses only the screen's cached listing and midpoints. Writes results-longshot.json in this folder."""
from __future__ import annotations

import json
import sys
from collections import defaultdict
from datetime import date

sys.path.insert(0, str(__import__("pathlib").Path(__file__).resolve().parent))
import screen as S  # noqa: E402

from lab import common as c  # noqa: E402

LO, HI, PER_EVENT = 0.03, 0.15, 3


def main() -> None:
    mids = {}
    for f in S.CACHE.glob("hist-*.jsonl"):
        for r in c.read_jsonl(f):
            mids[r["id"]] = r["pt"]
    pos, calib = [], defaultdict(lambda: [0, 0.0, 0])
    for e in S.load_events():
        d = date.fromisoformat(e["date"])
        if not (S.REPLAY[0] <= d <= S.REPLAY[1]) or e["city"] not in S.STATIONS or not S.STATIONS[e["city"]].get("lat_lon"):
            continue
        pe = S.parse_event(e)
        if not pe or pe["winner"] is None:
            continue
        T = int(S.decide_at(d).timestamp())
        cands = []
        for i, m in enumerate(pe["markets"]):
            pt = mids.get(m["id"])
            if not pt or pt[0] is None or T - pt[0] > S.MAX_AGE_S:
                continue
            mid, y = float(pt[1]), 1 if i == pe["winner"] else 0
            if 0.01 <= mid <= 0.99:
                b = min(int(mid * 20), 19)            # 5-cent bands for the calibration table
                calib[b][0] += 1
                calib[b][1] += mid
                calib[b][2] += y
            if LO <= mid <= HI:
                rate = max(float((m.get("fee") or {}).get("rate") or 0), S.RATE_MIN) if isinstance(m.get("fee"), dict) \
                    else S.RATE_MIN
                cands.append({"ev": e["id"], "date": e["date"], "unit": pe["unit"], "m": 1 - mid, "mid_yes": mid,
                              "pay": 1 - y, "rate": rate})
        cands.sort(key=lambda x: -x["mid_yes"])
        pos += cands[:PER_EVENT]

    def net(x, h, rate=None):
        px = min(x["m"] + h, 0.999)
        sh = S.STAKE / px
        fee = sh * (x["rate"] if rate is None else rate) * px * (1 - px)
        return (sh * x["pay"] - S.STAKE - fee) / (S.STAKE + fee)

    def block(xs):
        if not xs:
            return {"n": 0}
        r = [net(x, S.H) for x in xs]
        rs = [net(x, S.H_STRESS, S.RATE_STRESS) for x in xs]
        r0 = [net(x, 0.0, 0.0) for x in xs]
        m, t = c.clustered_t(r, [x["ev"] for x in xs])
        _, td = c.clustered_t(r, [x["date"] for x in xs])
        ms, _ = c.clustered_t(rs, [x["ev"] for x in xs])
        m0, t0 = c.clustered_t(r0, [x["ev"] for x in xs])
        return {"n": len(xs), "events": len({x["ev"] for x in xs}), "no_win": round(sum(x["pay"] for x in xs) / len(xs), 4),
                "no_mid": round(sum(x["m"] for x in xs) / len(xs), 4), "net_per_usd": round(m, 4),
                "t_event": round(t, 2) if t else None, "t_day": round(td, 2) if td else None,
                "net_stress_per_usd": round(ms, 4), "at_mid_no_cost": round(m0, 4), "t_at_mid": round(t0, 2) if t0 else None,
                "pnl_usd": round(sum(r) * S.STAKE, 1)}

    out = {"all": block(pos),
           "yes_mid_3_6": block([x for x in pos if x["mid_yes"] < 0.06]),
           "yes_mid_6_10": block([x for x in pos if 0.06 <= x["mid_yes"] < 0.10]),
           "yes_mid_10_15": block([x for x in pos if x["mid_yes"] >= 0.10]),
           "unit_F": block([x for x in pos if x["unit"] == "F"]), "unit_C": block([x for x in pos if x["unit"] == "C"]),
           "first_half": block([x for x in pos if x["date"] <= "2026-10-28"]),
           "second_half": block([x for x in pos if x["date"] > "2026-10-28"])}
    out["_calibration_all_fresh_buckets"] = {f"{b * 5}-{b * 5 + 5}c": {"n": v[0], "mean_mid": round(v[1] / v[0], 4),
                                                                        "win": round(v[2] / v[0], 4)}
                                             for b, v in sorted(calib.items()) if v[0]}
    a = out["all"]
    out["_gate"] = {"rule": "mean net per dollar at primary costs > 0", "net_per_usd": a.get("net_per_usd"),
                    "t": a.get("t_event"), "pass": bool(a.get("n") and a["net_per_usd"] > 0)}
    (S.HERE / "results-longshot.json").write_text(json.dumps(out, indent=1))
    print("gate:", json.dumps(out["_gate"]))
    for k, v in out.items():
        if not k.startswith("_"):
            print(f"{k:14s}", json.dumps(v))
    print("calibration:", json.dumps(out["_calibration_all_fresh_buckets"]))


if __name__ == "__main__":
    main()
