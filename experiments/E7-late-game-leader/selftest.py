"""Synthetic checks of E7's code, with no market data: the rule's functions, one stage run on a fake game record (the
forward-only start, eligibility, signals, every kind of failed fill, the free-cash rule with a result published
mid-stage, a partial order), fake results, two steps in a row and a rerun after a lost cursor (no duplicate rows, the
same decisions), the luck statistic, metrics, checkpoints and both falsifiers. Nothing here reads lab/gamedata/,
Gamma or the CLOB.
Run: .venv/bin/python -I lab/tick.py --run E7 selftest.py
"""
import gzip
import importlib.util
import json
import math
import shutil
import tempfile
from datetime import datetime, timedelta, timezone
from pathlib import Path
from types import SimpleNamespace

from lab import common as c

HERE = Path(__file__).resolve().parent
spec = importlib.util.spec_from_file_location("e7exp", HERE / "exp.py")
E = importlib.util.module_from_spec(spec)
spec.loader.exec_module(E)
P0 = json.loads((HERE / "params.json").read_text())
UTC = timezone.utc
FEES = {"feeSchedule": {"exponent": 1, "rate": 0.05, "rebateRate": 0.15, "takerOnly": True}, "feesEnabled": True}


def close(a, b, tol=1e-6) -> bool:
    return abs(a - b) <= tol


def rule_functions() -> None:
    E.init(P0)
    row = [1, "100-90", "Q4", "03:00", True, False, 1, [[0.03, 10.0]], [[0.97, 10.0]], 0.97, 1000]
    assert E.eligible(row, 1030) == (0, 100, 90, 180, 30.0)
    assert E.eligible(row, 1121) is None                                   # state 121 s old
    assert E.eligible(row, 1120) is not None                               # 120 s is allowed
    assert E.eligible(row[:10], 1030) is None                              # no state_upd (rows before the fix)
    assert E.eligible(row, None) is None
    for i, bad in ((1, "88-88"), (1, None), (1, "3-2 (SO)"), (2, "End Q4"), (2, "Q3"), (2, "2OT"), (3, "05:01"),
                   (3, ""), (3, "45.3"), (4, False), (4, None), (5, True), (5, None)):
        r = list(row)
        r[i] = bad
        assert E.eligible(r, 1030) is None, (i, bad)
    for per in ("Q4", "H2", "P3", "OT"):
        r = list(row)
        r[2] = per
        assert E.eligible(r, 1030) is not None
    r = list(row)
    r[3] = "05:00"
    assert E.eligible(r, 1030)[3] == 300
    r[3] = "0:07"
    assert E.eligible(r, 1030)[3] == 7
    r[1] = "50-60"
    assert E.eligible(r, 1030)[0] == 1                                     # the second outcome leads
    # asks of each side: the second's asks are 1 - the first's bids, same sizes, cheapest first
    bk = [1, "1-0", "Q4", "01:00", True, False, 1, [[0.03, 5.0], [0.02, 7.0], [0.5, 0.0]], [[0.99, 1.0], [0.97, 2.0]],
          None, 1]
    assert E.side_asks(bk, 0) == [(0.97, 2.0), (0.99, 1.0)]
    assert E.side_asks(bk, 1) == [(0.97, 5.0), (0.98, 7.0)]
    nb = list(bk)
    nb[6] = None
    assert E.side_asks(nb, 0) == [] and E.side_asks(nb, 1) == []
    assert E.side_asks([1, "", "", "", True, False, 1, [[0.015, 1.0]], [], None, 1], 1) == [(0.985, 1.0)]
    # the band
    assert E.in_band(0.95) and E.in_band(0.985) and E.in_band(1 - 0.015) and E.in_band(0.97)
    assert not E.in_band(0.949) and not E.in_band(0.986) and not E.in_band(0.99)
    # the walk under the limit
    sp, sh, dp = E.walk_limit([(0.975, 50.0), (0.98, 100.0), (0.99, 1000.0)], 100.0)
    assert close(sp, 100.0) and close(sh, 50 + 51.25 / 0.98) and close(dp, 0.975 * 50 + 98.0)
    sp, sh, dp = E.walk_limit([(0.99, 1000.0)], 100.0)
    assert sp == 0 and sh == 0 and dp == 0
    sp, sh, dp = E.walk_limit([(0.98, 3.0)], 100.0)
    assert close(sp, 2.94) and close(dp, 2.94)
    sp, sh, dp = E.walk_limit([(0.97, 1000.0)], 0.0)
    assert sp == 0 and close(dp, 970.0)
    # fills
    assert E.try_fill(None, False, 0, 100.0)[0] == "no_fill_snapshot"
    assert E.try_fill(None, True, 0, 100.0)[0] == "absent_at_fill"
    assert E.try_fill(nb, True, 0, 100.0)[0] == "no_book_at_fill"
    hi = [1, "1-0", "Q4", "01:00", True, False, 1, [], [[0.99, 1000.0]], None, 1]
    assert E.try_fill(hi, True, 0, 100.0)[0] == "no_ask_at_limit"
    thin = [1, "1-0", "Q4", "01:00", True, False, 1, [], [[0.98, 3.0]], None, 1]
    assert E.try_fill(thin, True, 0, 100.0)[0] == "thin"
    ok = [1, "1-0", "Q4", "01:00", True, False, 1, [], [[0.96, 100.0], [0.98, 1000.0], [0.99, 1000.0]], None, 1]
    st, f = E.try_fill(ok, True, 0, 100.0)
    assert st == "fill" and close(f["stake"], 100.0) and close(f["shares"], 100 + 4.0 / 0.98)
    assert close(f["price"], 100.0 / (100 + 4.0 / 0.98), 1e-7)
    assert close(f["depth_f"], 96.0 + 980.0) and close(f["stake600"], 600.0)
    # fees
    assert E.fee_params({"fee_schedule": FEES}) == (0.05, 1.0)
    assert E.fee_params({"fee_schedule": {"feesEnabled": False, "feeSchedule": FEES["feeSchedule"]}}) == (0.0, 1.0)
    assert E.fee_params({}) == (0.05, 1.0)
    assert close(E.fee_of(0.05, 1.0, 0.975, 100 / 0.975), 0.125)
    # results
    assert E.parse_ts("2026-12-05 01:48:06.922564+00") == int(datetime(2026, 12, 5, 1, 48, 6, tzinfo=UTC).timestamp())
    assert E.parse_ts("2026-12-05T01:48:06Z") == int(datetime(2026, 12, 5, 1, 48, 6, tzinfo=UTC).timestamp())
    assert E.parse_ts(None) is None and E.parse_ts("garbage") is None
    cm = {"closed": True, "tokens": [{"token_id": "11", "outcome": "Lions", "winner": True},
                                     {"token_id": "12", "outcome": "Bears", "winner": False}]}
    assert E.payout_of(cm, "11", "x") == 1.0 and E.payout_of(cm, "12", "x") == 0.0
    assert E.payout_of(cm, "99", "Bears") == 0.0 and E.payout_of(cm, "99", "Nobody") is None
    assert E.payout_of({"closed": False, "tokens": cm["tokens"]}, "11", "Lions") is None
    half = {"closed": True, "accepting_orders": False, "tokens": [{"token_id": "1", "outcome": "A", "price": 0.5},
                                                                 {"token_id": "2", "outcome": "B", "price": 0.5}]}
    assert E.payout_of(half, "1", "A") == 0.5
    # the binomial test and the luck statistic
    assert close(E.binom_cdf(0, 112, 0.02378), (1 - 0.02378) ** 112, 1e-12)
    assert close(E.binom_cdf(1, 10, 0.1), 0.9 ** 10 + 10 * 0.1 * 0.9 ** 9, 1e-12)
    assert E.binom_cdf(10, 10, 0.3) == 1.0 and E.binom_cdf(-1, 10, 0.3) == 0.0
    sh = 100 / 0.975
    fee = E.fee_of(0.05, 1.0, 0.975, sh)
    w, lo = (sh - 100 - fee) / 100, (100 + fee) / 100
    t, t1, z, qs, L = E.luck([sh - 100 - fee] * 112, [100.0] * 112, [w] * 112, [lo] * 112, [False] * 112)
    # identical wins: the sd is 0 up to rounding, so the ordinary t is None or huge, and the binomial z decides
    assert (t1 is None or t1 > 1e6) and L == 0, (t1, L)
    assert close(qs, w / (w + lo)) and close(qs, 0.02378, 1e-4), qs
    assert close(z, E.ND.inv_cdf(1 - (1 - qs) ** 112), 1e-9) and close(t, z) and 1.4 < z < 1.6, (z, t)
    pn = [sh - 100 - fee] * 300 + [-100 - fee] * 2 + [1.0]
    t, t1, z, qs, L = E.luck(pn, [100.0] * 303, [w] * 303, [lo] * 303, [False] * 300 + [True] * 2 + [False])
    assert L == 2 and t1 is not None and t == min(t1, z)
    print("rule functions: ok")


def write_record(root: Path, snaps: list[dict], games: dict, last: int) -> None:
    root.mkdir(parents=True, exist_ok=True)
    by_day: dict = {}
    for s in snaps:
        by_day.setdefault(datetime.fromtimestamp(s["slot"], UTC).date().isoformat(), []).append(s)
    for d, ss in by_day.items():
        p = root / f"{d}.jsonl.gz"
        old = []
        if p.exists():
            with gzip.open(p, "rt") as f:
                old = [json.loads(x) for x in f if x.strip()]
        have = {s["ts"]: s for s in old + ss}
        with gzip.open(p, "wt") as f:
            for ts in sorted(have):
                f.write(json.dumps(have[ts]) + "\n")
    (root / "games.json").write_text(json.dumps(games))
    (root / "status.json").write_text(json.dumps({"last_ts": last, "pulled_at": last + 60}))


def g(gid: int, league: str, ended=None) -> dict:
    return {"id": gid, "slug": f"{league}-g{gid}", "league": league, "outcomes": [f"A{gid}", f"B{gid}"],
            "t0": f"{gid}0", "t1": f"{gid}1", "fee_schedule": FEES, "ended_seen": ended, "done": 0}


def live(gid, score="100-90", per="Q4", clock="03:00", asks=None, bids=None, age=30, st=0, book=True):
    return [gid, score, per, clock, True, False, 1 if book else None, bids or [], asks or [], None, st - age]


def stage_run() -> None:
    E.init(P0)
    R = int(datetime(2026, 12, 10, tzinfo=UTC).timestamp())
    S = {"S0": R - 60, "S1": R + 100, "S2": R + 160, "S3": R + 220, "S4": R + 280, "S5": R + 460, "S6": R + 520,
         "S7": R + 580, "S8": R + 640, "S9": R + 3600}
    games = {str(k): v for k, v in {
        1: g(1, "nba", R + 500), 2: g(2, "cbb", R + 3000), 3: g(3, "nhl"), 4: g(4, "nfl"), 5: g(5, "cfb"),
        6: g(6, "nba"), 7: g(7, "nba"), 8: g(8, "wnba"), 9: g(9, "nba"), 10: g(10, "cbb"), 11: g(11, "nba"),
        **{i: g(i, "cbb", R + 3000) for i in range(20, 30)}}.items()}

    def snap(name, rows):
        ts = S[name]
        return {"ts": ts, "slot": ts - 8, "state_ts": ts, "n": len(rows), "rows": rows}

    a97 = [[0.97, 1000.0]]
    snaps = [
        snap("S0", [live(7, asks=a97, st=S["S0"])]),
        snap("S1", [live(1, asks=a97, st=S["S1"]), live(2, score="50-60", bids=[[0.03, 2000.0]], st=S["S1"]),
                    live(4, asks=a97, st=S["S1"]), live(5, asks=a97, st=S["S1"]),
                    live(6, asks=[[0.949, 1000.0]], st=S["S1"]), live(8, asks=a97, st=S["S1"]),
                    live(9, score="88-88", asks=a97, st=S["S1"]), live(10, per="End Q4", clock="", asks=a97, st=S["S1"]),
                    live(11, asks=a97, age=121, st=S["S1"])]),
        snap("S2", [live(1, asks=[[0.975, 50.0], [0.98, 100.0], [0.99, 1000.0]], st=S["S2"]),
                    live(4, asks=[[0.99, 1000.0]], st=S["S2"]), live(5, asks=[[0.98, 3.0]], st=S["S2"]),
                    live(6, asks=[[0.986, 1000.0]], st=S["S2"]), live(10, clock="05:01", asks=a97, st=S["S2"])]),
        snap("S3", [live(2, score="50-60", bids=[[0.03, 2000.0]], st=S["S3"]), live(5, asks=[[0.98, 3.0]], st=S["S3"]),
                    live(10, clock="05:00", asks=a97, st=S["S3"])]),
        snap("S4", [live(2, score="50-60", bids=[[0.025, 5000.0]], st=S["S4"]), live(3, asks=a97, st=S["S4"])]),
        snap("S5", [live(3, clock="05:30", asks=a97, st=S["S5"])]),
        snap("S6", [live(i, asks=a97, st=S["S6"]) for i in range(20, 29)]),
        snap("S7", [live(i, asks=a97, st=S["S7"]) for i in range(20, 27)]
             + [live(27, asks=[[0.97, 40.0 / 0.97]], st=S["S7"]), live(28, asks=[[0.96, 1000.0]], st=S["S7"]),
                live(29, asks=[[0.95, 1000.0]], st=S["S7"])]),
        snap("S8", [live(28, asks=[[0.965, 1000.0]], st=S["S8"]), live(29, asks=[[0.95, 1000.0]], st=S["S8"])]),
        snap("S9", []),
    ]
    results = {f"nba-g1": (1.0, R + 550), "cbb-g2": (1.0, R + 7200), **{f"cbb-g{i}": (1.0, R + 7200) for i in range(20, 27)},
               "cbb-g27": (0.0, R + 7200), "cbb-g28": (1.0, R + 7200), "cbb-g29": (0.5, R + 7200)}
    calls = []

    def fake_fetch(_c, slug, token, name):
        calls.append(slug)
        pay, pub = results[slug]
        return {"closed": True, "published_ts": pub, "payout": pay, "cid": "c-" + slug, "gamma_price": pay}

    tmp = Path(tempfile.mkdtemp(prefix="e7-selftest-"))
    try:
        rec = tmp / "gamedata"
        write_record(rec, snaps, games, S["S9"])
        E.GAMEDIR, E.FETCH = rec, fake_fetch
        ctx = SimpleNamespace(id="E7", dir=HERE, state=tmp / "state", now=datetime.fromtimestamp(R + 2 * 86400, UTC),
                              registered_at=datetime.fromtimestamp(R, UTC), params=P0, test=True, c=c)
        ctx.state.mkdir()
        out = E.step(ctx)
        sig = c.read_jsonl(ctx.state / "signals.jsonl")
        by = {}
        for x in sig:
            by.setdefault(x["gid"], []).append(x)
        st = {gid: [x["status"] for x in sorted(xs, key=lambda x: x["T"])] for gid, xs in by.items()}
        assert st == {"1": ["fill"], "2": ["absent_at_fill", "fill"], "3": ["no_fill_snapshot"], "4": ["no_ask_at_limit"],
                      "5": ["thin", "thin", "absent_at_fill"], "10": ["absent_at_fill"],
                      **{str(i): ["fill"] for i in range(20, 28)}, "28": ["cap", "fill"], "29": ["fill"]}, st
        pos = {x["gid"]: x for x in sig if x["status"] == "fill"}
        assert close(pos["1"]["price"], 100.0 / (50 + 51.25 / 0.98), 1e-7) and close(pos["1"]["stake"], 100.0)
        assert pos["2"]["k"] == 1 and pos["2"]["token"] == "21" and pos["2"]["leader"] == "B2"
        assert close(pos["2"]["price"], 0.975) and close(pos["27"]["stake"], 40.0) and close(pos["27"]["order"], 100.0)
        assert close(pos["28"]["order"], 100.0) and close(pos["28"]["price"], 0.965)
        assert close(pos["29"]["order"], 60.0) and close(pos["29"]["stake"], 60.0) and close(pos["29"]["free"], 60.0)
        cap = [x for x in sig if x["status"] == "cap"][0]
        assert cap["gid"] == "28" and cap["T"] == S["S6"] and close(cap["free"], 0.0) and cap["order"] == 0.0
        assert "nba-g1" in calls                                   # read once for the cash rule at S6
        cur = c.read_json(ctx.state / "cursor.json")
        assert cur["ts"] == S["S8"] and out["processed_through"] == c.iso(S["S8"])
        seen = {x["key"] for x in c.read_jsonl(ctx.state / "games.jsonl")}
        assert seen == {"1", "2", "3", "4", "5", "6", "10", *[str(i) for i in range(20, 30)]}, seen
        res = {x["key"]: x for x in c.read_jsonl(ctx.state / "resolved.jsonl")}
        assert set(res) == {"1", "2", *[str(i) for i in range(20, 30)]} and res["1"]["published_ts"] == R + 550
        m1 = E.metrics(ctx)
        # the book by hand
        exp_pnl, units = 0.0, []
        for gid, x in pos.items():
            pay = res[gid]["payout"]
            v = x["shares"] * pay - x["stake"] - x["shares"] * 0.05 * x["price"] * (1 - x["price"])
            exp_pnl += v
            units.append(v)
        assert close(m1["net_usd"], round(exp_pnl, 2), 0.006) and m1["positions"] == 12 and m1["units"] == 12
        assert m1["losses"] == 2 and m1["lost_in_first_60"] == 1 and m1["open_positions"] == 0
        assert m1["signal_status"] == {"fill": 12, "absent_at_fill": 3, "no_fill_snapshot": 1, "no_ask_at_limit": 1,
                                       "thin": 2, "cap": 1}, m1["signal_status"]
        mm = sum(units) / 12
        sd = math.sqrt(sum((u - mm) ** 2 for u in units) / 11)
        assert close(m1["t_classic"], mm / (sd / math.sqrt(12)), 1e-9) and m1["t"] == min(m1["t_classic"], m1["z_binomial"])
        assert m1["money_bar_usd"] == round(1000 * 0.2 * (E.stage_window(ctx)[1].timestamp() - R) / 86400 / 30, 2)
        assert m1["flags"] == [], m1["flags"]
        assert len(m1["headline"]) <= 70
        # a second step adds nothing; a rerun after a lost cursor decides the same way and adds nothing
        sizes = {p.name: p.read_text() for p in ctx.state.glob("*.jsonl") if p.name != "ticks.jsonl"}
        E.step(ctx)
        assert {p.name: p.read_text() for p in ctx.state.glob("*.jsonl") if p.name != "ticks.jsonl"} == sizes
        (ctx.state / "cursor.json").unlink()
        E.step(ctx)
        assert {p.name: p.read_text() for p in ctx.state.glob("*.jsonl") if p.name != "ticks.jsonl"} == sizes
        m2 = E.metrics(ctx)
        assert m2["net_usd"] == m1["net_usd"] and m2["t"] == m1["t"] and m2["flags"] == []
        # checkpoint at day 7, once; then the flow falsifier once the record spans 8 days with 12 fills
        ctx.now = datetime.fromtimestamp(R + 7 * 86400 + 600, UTC)
        o = E.step(ctx)
        assert o.get("checkpoint", {}).get("days") == [7]
        assert len(c.read_jsonl(ctx.state / "checkpoints.jsonl")) == 1
        E.step(ctx)
        assert len(c.read_jsonl(ctx.state / "checkpoints.jsonl")) == 1
        far = R + 8 * 86400
        write_record(rec, [{"ts": far, "slot": far - 8, "state_ts": far, "n": 0, "rows": []},
                           {"ts": far + 600, "slot": far + 592, "state_ts": far + 600, "n": 0, "rows": []}], games, far + 600)
        ctx.now = datetime.fromtimestamp(far + 3600, UTC)
        E.step(ctx)
        m3 = E.metrics(ctx)
        assert m3["processed_days"] >= 8 and m3["fills_per_day"] < 2 and "falsified" in m3["flags"], m3
        # a duplicate row is flagged
        with open(ctx.state / "resolved.jsonl", "a") as f:
            f.write(json.dumps(c.read_jsonl(ctx.state / "resolved.jsonl")[0]) + "\n")
        assert "duplicate_rows" in E.metrics(ctx)["flags"]
        # the loss falsifier: 3 of the first 60 positions lost
        st2 = tmp / "state2"
        st2.mkdir()
        rows = [dict(pos["20"], key=f"9{i}|{R + 100 + i}", gid=f"9{i}", T=R + 100 + i, ts=R + 100 + i) for i in range(3)]
        c.append_jsonl(st2 / "signals.jsonl", rows)
        c.append_jsonl(st2 / "resolved.jsonl", [{"key": f"9{i}", "payout": 0.0, "published_ts": R + 999} for i in range(3)])
        ctx2 = SimpleNamespace(**{**vars(ctx), "state": st2, "now": datetime.fromtimestamp(R + 86400, UTC)})
        m4 = E.metrics(ctx2)
        assert m4["lost_in_first_60"] == 3 and "falsified" in m4["flags"] and m4["positions"] == 3
        # forward only: in test mode the start is now, so the fake record (all before now) yields nothing
        st3 = tmp / "state3"
        st3.mkdir()
        ctx3 = SimpleNamespace(**{**vars(ctx), "state": st3, "registered_at": None,
                                  "now": datetime.fromtimestamp(far + 7200, UTC)})
        o3 = E.step(ctx3)
        assert o3["signals_new"] == 0 and not (st3 / "signals.jsonl").exists()
        m5 = E.metrics(ctx3)
        assert m5["positions"] == 0 and m5["net_pct"] is None and m5["flags"] == [], m5
        print(f"stage run: ok (12 positions, net ${m1['net_usd']}, t {m1['t']:.3f}, t_classic {m1['t_classic']:.3f}, "
              f"z {m1['z_binomial']:.3f}, q* {m1['q_star']:.4f})")
    finally:
        E.GAMEDIR, E.FETCH = None, None
        shutil.rmtree(tmp, ignore_errors=True)


if __name__ == "__main__":
    rule_functions()
    stage_run()
    print("selftest: all ok")
