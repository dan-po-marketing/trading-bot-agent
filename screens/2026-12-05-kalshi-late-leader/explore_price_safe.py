"""Exploration after the verdict, part 2 (lead directive 7's addendum, diagnosis 1): does Kalshi's price already tell a
lead that is safe by the score-and-clock arithmetic from one that is not? Director, 2026-12-07.

Reads only the screen's own downloads (work/games.json.gz, work/espn, work/candles) and work/positions.json.gz; no
download; no rule, number or threshold of the screen is changed. Information only: counts toward no bar.

Every eligible game-minute of rules 4-7 (screen.candidates without the price band: the state two minutes old, at most
300 s left in a final period or overtime, a leader, the leader's market still trading), with the leader's bid and ask
at that minute (rule 8), whether the lead is safe by explore_safe_lead.safe(), and whether the leader's market paid.
Minutes of one game share its result, so the game counts are given beside the minute counts.

    --run screens 2026-12-05-kalshi-late-leader/explore_price_safe.py
"""
from __future__ import annotations

import gzip
import importlib.util
import json
from collections import defaultdict

from lab import common as c

HERE = c.ROOT / "screens" / "2026-12-05-kalshi-late-leader"
SPORT = {"KXNBAGAME": "basketball", "KXNCAAMBGAME": "basketball", "KXNFLGAME": "football",
         "KXNCAAFGAME": "football", "KXNHLGAME": "hockey"}


def load(name: str):
    spec = importlib.util.spec_from_file_location(f"s32_{name}", HERE / f"{name}.py")
    m = importlib.util.module_from_spec(spec)
    spec.loader.exec_module(m)
    return m


S = load("screen")
X = load("explore_safe_lead")


def minutes(g: dict, plays: list, qs: dict) -> list[dict]:
    """screen.candidates' loop up to the price band (rules 4-7), keeping every eligible minute."""
    s, lag = g["series"], int(S.P["state_lag_s"])
    tk_of = {v: k for k, v in g["side"].items()}
    out = []
    if not plays:
        return out
    t = (plays[0][1] + lag + 59) // 60 * 60
    i = -1
    while t < g["close"]:
        while i + 1 < len(plays) and plays[i + 1][1] <= t - lag:
            i += 1
        if i >= 0 and t - plays[i][1] <= int(S.P["state_max_age_s"]):
            w, mx, per, ck, home, away = plays[i]
            left = S.secs_left(s, per, ck)
            fp, mp = S.SER[s]["final_period"], S.SER[s]["max_period"]
            if fp <= per <= mp and left is not None and 0 < left <= int(S.P["clock_max_s"]) \
                    and home is not None and away is not None and home != away:
                tk = tk_of["home" if home > away else "away"]
                if g["markets"][tk]["close"] > t:
                    q0 = qs[tk].at(t)
                    out.append({"series": s, "lead": abs(home - away), "left": left, "event": g["event"],
                                "ask": q0[1] if q0 and S.valid(q0[1]) else None,
                                "bid": q0[0] if q0 and S.valid(q0[0]) else None,
                                "pay": S.payout(g["markets"][tk])})
        t += 60
    return out


def lead_bucket(sport: str, lead: int) -> str:
    edges = {"basketball": (3, 6, 9, 14), "football": (3, 8, 16), "hockey": (1, 2)}[sport]
    lo = 1
    for e in edges:
        if lead <= e:
            return f"{lo}-{e}" if lo != e else f"{e}"
        lo = e + 1
    return f"{lo}+"


def clock_bucket(left: float) -> str:
    return "0-60s" if left <= 60 else ("61-180s" if left <= 180 else "181-300s")


def summ(ms: list[dict]) -> dict:
    n = len(ms)
    if not n:
        return {"minutes": 0}
    asks = [m["ask"] for m in ms if m["ask"] is not None]
    mids = [(m["ask"] + m["bid"]) / 2 for m in ms if m["ask"] is not None and m["bid"] is not None]
    lo, hi = S.P["price_floor"] - 1e-9, S.P["price_limit"] + 1e-9
    lost = [m for m in ms if m["pay"] == 0.0]
    return {"minutes": n, "games": len({m["event"] for m in ms}),
            "games_leader_lost": len({m["event"] for m in lost}),
            "leader_lost_pct_of_minutes": round(100 * len(lost) / n, 2),
            "mean_ask_cents": round(100 * sum(asks) / len(asks), 2) if asks else None,
            "mean_mid_cents": round(100 * sum(mids) / len(mids), 2) if mids else None,
            "mid_implied_loss_pct": round(100 - 100 * sum(mids) / len(mids), 2) if mids else None,
            "no_ask_pct": round(100 * (n - len(asks)) / n, 1),
            "ask_above_band_pct": round(100 * sum(1 for a in asks if a > hi) / n, 1),
            "ask_in_band_pct": round(100 * sum(1 for a in asks if lo <= a <= hi) / n, 1),
            "ask_below_band_pct": round(100 * sum(1 for a in asks if a < lo) / n, 1)}


def main() -> None:
    games = S.rgz(S.WORK / "games.json.gz")
    plays_all, cds_all = S.load_parts("espn"), S.load_parts("candles")
    ms = []
    for g in games:
        e, cd = plays_all.get(g["espn_id"]), cds_all.get(g["event"])
        if e is None or cd is None or not e["n_wall"]:
            continue
        qs = {tk: S.Quotes(cd.get(tk) or []) for tk in g["markets"]}
        ms += [m for m in minutes(g, e["plays"], qs) if m["pay"] in (0.0, 1.0)]
    for m in ms:
        m["sport"], m["safe"] = SPORT[m["series"]], X.safe(m)
    out = {"eligible_minutes_settled": len(ms)}
    by = defaultdict(list)
    for m in ms:
        by[(m["sport"], "safe" if m["safe"] else "unsafe")].append(m)
    out["by_sport_safety"] = {f"{k[0]} {k[1]}": summ(v) for k, v in sorted(by.items())}
    cells = defaultdict(list)
    for m in ms:
        cells[(m["sport"], lead_bucket(m["sport"], m["lead"]), clock_bucket(m["left"]))].append(m)
    out["cells"] = {f"{k[0]} lead {k[1]}, {k[2]} left": summ(v) for k, v in sorted(cells.items())}
    ps = json.loads(gzip.decompress((HERE / "work" / "positions.json.gz").read_bytes()))
    fills = defaultdict(list)
    for p in ps:
        fills[SPORT[p["series"]]].append(p)
    out["fills_by_sport"] = {k: X.summary(v) for k, v in sorted(fills.items())}
    c.write_json(HERE / "work" / "price_safe.json", out)
    print(json.dumps({"eligible_minutes_settled": len(ms), "fills_by_sport": out["fills_by_sport"]}, indent=1))
    for name, d in [("by_sport_safety", out["by_sport_safety"]), ("cells", out["cells"])]:
        print(name)
        for k, v in d.items():
            print(f" {k}: " + ", ".join(f"{a} {b}" for a, b in v.items()))


if __name__ == "__main__":
    main()
