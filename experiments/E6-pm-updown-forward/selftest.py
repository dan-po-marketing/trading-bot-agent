"""Synthetic checks of E6's code, with no market data: rule A's functions (measure.py's own selftest cases), the
stage's target days, one target day run on a fake record and fake perp bars (signals, fills, the day cap, the
forward-only start), fake results, two steps in a row (no duplicate rows), and metrics. Nothing here reads the
order-book record, Binance or Polymarket.
Run: .venv/bin/python -I lab/tick.py --run E6 selftest.py
"""
import importlib.util
import json
import math
import tempfile
from datetime import date, datetime, timedelta, timezone
from pathlib import Path
from types import SimpleNamespace

from lab import common as c

HERE = Path(__file__).resolve().parent
spec = importlib.util.spec_from_file_location("e6exp", HERE / "exp.py")
E = importlib.util.module_from_spec(spec)
spec.loader.exec_module(E)
P0 = json.loads((HERE / "params.json").read_text())
UTC = timezone.utc


def ts(y, mo, d, h, mi=0) -> int:
    return int(datetime(y, mo, d, h, mi, tzinfo=UTC).timestamp())


def rule_functions() -> None:
    E.init(P0)
    assert abs(E.walk([[0.50, 30.0], [0.52, 100.0]], 25.0) - 25.0 / (30 + 10 / 0.52)) < 1e-12
    assert E.walk([[0.5, 10.0]], 25.0) is None
    lv = [[0.50, 40.0], [0.505, 20.0], [0.51, 10.0], [0.52, 1000.0]]
    st, a = E.stake_and_ask(lv)
    assert abs(st - (0.50 * 40 + 0.505 * 20 + 0.51 * 10)) < 1e-9 and abs(a - st / 70.0) < 1e-12
    st, a = E.stake_and_ask([[0.40, 1000.0]])
    assert st == 100.0 and abs(a - 0.40) < 1e-12
    assert E.stake_and_ask([[0.40, 10.0], [0.42, 1000.0]]) is None
    d10 = E.decision_times(date(2026, 12, 10))
    assert len(d10) == 34 and d10[0] == ts(2026, 12, 9, 22) and d10[-1] == ts(2026, 12, 10, 14, 25)
    assert len(E.decision_times(date(2026, 12, 7))) == 130
    assert len(E.decision_times(date(2026, 12, 28))) == 2 * 91 + 1 + 1
    row = {"bids": [[0.52, 500.0]], "asks": [[0.53, 500.0]]}
    s = E.evaluate(row, 0.62)
    assert s is not None and s[0] == 0 and abs(s[2] - 0.53) < 1e-12 and s[4] == 100.0
    assert E.evaluate(row, 0.60) is None
    ok = {7: {"bids": [[0.53, 500.0]], "asks": [[0.54, 500.0]]}}
    assert E.try_fill(ok, 7, 0, 0.53, 100.0)[0] == "fill"
    assert E.try_fill({7: {"bids": [[0.53, 500.0]], "asks": [[0.545, 500.0]]}}, 7, 0, 0.53, 100.0)[0] == "moved"
    assert E.try_fill(None, 7, 0, 0.53, 100.0)[0] == "no_fill_snapshot"
    assert abs(E.fee_of(0.5, 200.0) - 2.5) < 1e-12
    assert E.payout_side({"closed": True, "tokens": [{"outcome": "Up", "winner": True}, {"outcome": "Down"}]}, "Up") == 1.0
    assert E.payout_side({"closed": True, "tokens": [{"outcome": "Up", "winner": True}, {"outcome": "Down"}]}, "Down") == 0.0
    assert E.payout_side({"closed": False, "tokens": []}, "Up") is None
    # by token id first: relabelled outcomes still score right; an unknown token with unknown labels stays open
    yes_no = {"closed": True, "tokens": [{"token_id": "11", "outcome": "Yes", "winner": False},
                                         {"token_id": "12", "outcome": "No", "winner": True}]}
    assert E.payout_side(yes_no, "Down", "12") == 1.0 and E.payout_side(yes_no, "Up", "11") == 0.0
    assert E.payout_side(yes_no, "Up", "99") is None and E.payout_side(yes_no, "Up") is None
    up_dn = {"closed": True, "tokens": [{"token_id": "21", "outcome": "Up", "winner": True},
                                        {"token_id": "22", "outcome": "Down", "winner": False}]}
    assert E.payout_side(up_dn, "Up", "21") == 1.0 and E.payout_side(up_dn, "Down", "22") == 0.0
    assert E.payout_side(up_dn, "Up", "99") == 1.0          # an unmatched id falls back to the outcome name
    half = {"closed": True, "accepting_orders": False, "tokens": [{"token_id": "31", "outcome": "Up", "price": 0.5},
                                                                  {"token_id": "32", "outcome": "Down", "price": 0.5}]}
    assert E.payout_side(half, "Down", "32") == 0.5
    # the stage: registered Saturday 2026-12-05 15:00 UTC for 29 days -> 18 target days, 12-07..12-31, no 12-25
    st0 = datetime(2026, 12, 5, 15, tzinfo=UTC)
    sd = E.stage_days(st0, st0 + timedelta(days=29))
    assert len(sd) == 18 and sd[0] == date(2026, 12, 7) and sd[-1] == date(2026, 12, 31), sd
    assert date(2026, 12, 25) not in sd and date(2026, 12, 24) in sd
    # a start inside a weekday's window moves to the next target day once that window has passed
    sd2 = E.stage_days(datetime(2026, 12, 8, 15, tzinfo=UTC), datetime(2026, 12, 12, tzinfo=UTC))
    assert sd2 == [date(2026, 12, 9), date(2026, 12, 10), date(2026, 12, 11)], sd2
    print("rule functions ok")


# ---------- a fake target day: Thursday 2026-12-10 (C = Wednesday 12-09 16:00 ET = 21:00 UTC)

D = date(2026, 12, 10)
META = {101: {"ticker": "AAPL", "end_ts": ts(2026, 12, 10, 21), "condition_id": "0xa", "up_token": "1010",
              "down_token": "1011"},
        102: {"ticker": "MSFT", "end_ts": ts(2026, 12, 10, 21), "condition_id": "0xm", "up_token": "1020",
              "down_token": "1021"},
        103: {"ticker": "NVDA", "end_ts": ts(2026, 12, 10, 21), "condition_id": "0xn", "up_token": "1030",
              "down_token": "1031"}}
JUMP_AAPL, DROP_NVDA, STALE_END = ts(2026, 12, 10, 1, 55), ts(2026, 12, 10, 2, 55), ts(2026, 12, 10, 3, 30)


def fake_raw(set_id, lo, hi, root=None):
    t = ts(2026, 12, 9, 22)
    while t <= ts(2026, 12, 10, 14, 45):
        if lo <= t <= hi:
            aapl_ask = 0.50 if t < STALE_END else 0.90
            yield {"ts": t, "rows": [[101, t, [[0.48, 300.0]], [[aapl_ask, 300.0]], None],
                                     [102, t, [[0.45, 300.0]], [[0.55, 300.0]], None],
                                     [103, t, [[0.49, 1000.0]], [[0.51, 1000.0]], None]]}
        t += 300


def fake_bars(c_, cache, syms, days, today):
    keys, closes = {}, {}
    for s in syms:
        k, cl = [], {}
        t = ts(2026, 12, 9, 20)
        while t <= ts(2026, 12, 10, 15):
            px = 100.0
            if s == "AAPLUSDT" and t >= JUMP_AAPL:
                px = 103.0
            if s == "NVDAUSDT" and t >= DROP_NVDA:
                px = 97.0
            k.append(t)
            cl[t] = px
            t += 60
        keys[s], closes[s] = k, cl
    return keys, closes, [], False


def fake_closes(c_, cache, st, syms, days, today):
    for s in syms:
        for i, d in enumerate(days):
            st.setdefault(s, {})[d.isoformat()] = 100.0 if i % 2 == 0 else 102.0
    return True


def fake_clob(c_, cid):
    win = {"0xa": "Up", "0xm": "Down", "0xn": "Down"}[cid]
    m = next(v for v in META.values() if v["condition_id"] == cid)
    return {"closed": True, "tokens": [{"token_id": m["up_token"], "outcome": "Up", "winner": win == "Up"},
                                       {"token_id": m["down_token"], "outcome": "Down", "winner": win == "Down"}]}


def run(params: dict, start: datetime, now: datetime, tmp: Path) -> tuple[list, dict]:
    E.books.raw = fake_raw
    E.books.last_ts = lambda set_id, root=None: ts(2026, 12, 11, 23)
    E.books.markets = lambda set_id: META
    E.load_bars = fake_bars
    E.official_closes = fake_closes
    E.clob_market = fake_clob
    outs = []
    for _ in range(2):
        ctx = SimpleNamespace(id="E6-selftest", dir=tmp, state=tmp / "state", now=now, registered_at=start,
                              params=params, test=False, c=c)
        outs.append(E.step(ctx))
    m = E.metrics(ctx)
    return outs, m


def fake_day() -> None:
    start = datetime(2026, 12, 5, 15, tzinfo=UTC)
    now = datetime(2026, 12, 11, 12, tzinfo=UTC)        # D 12-10 processed and resolved; D 12-11 not yet recorded
    with tempfile.TemporaryDirectory() as tmp:
        outs, m = run(dict(P0), start, now, Path(tmp))
        pos = c.read_jsonl(Path(tmp) / "state" / "positions.jsonl")
        days = c.read_jsonl(Path(tmp) / "state" / "days.jsonl")
        assert outs[0]["days_processed"] == 4 and outs[0]["fills_new"] == 2, outs[0]
        assert outs[1].get("days_processed", 0) == 0 and outs[1].get("fills_new", 0) == 0, outs[1]
        assert [d["D"] for d in days] == ["2026-12-07", "2026-12-08", "2026-12-09", "2026-12-10"], days
        by = {p["tk"]: p for p in pos}
        assert set(by) == {"AAPL", "NVDA"}, by
        assert by["AAPL"]["side"] == "Up" and by["AAPL"]["t"] == ts(2026, 12, 10, 2) and by["AAPL"]["price"] == 0.5
        assert by["AAPL"]["ts_f"] == ts(2026, 12, 10, 2, 5) and by["AAPL"]["stake"] == 100.0
        assert by["AAPL"]["token"] == "1010" and by["NVDA"]["token"] == "1031", by
        assert by["NVDA"]["side"] == "Down" and by["NVDA"]["t"] == ts(2026, 12, 10, 3)
        assert abs(by["NVDA"]["price"] - 0.51) < 1e-9
        pnl = (200 - 100 - 2.5) + (100 / 0.51 - 100 - E.fee_of(0.51, 100 / 0.51))
        assert abs(m["net_usd"] - round(pnl, 2)) < 0.011, (m["net_usd"], pnl)
        assert m["units"] == 1 and m["positions"] == 2 and m["open_positions"] == 0 and m["t"] is None
        assert m["days_with_fill"] == 1 and m["target_days_processed"] == 4 and m["target_days"] == 18
        bar = round(P0["bank_usd"] * P0["money_bar_monthly"] * P0["forward_days"] / 30, 2)   # $96.67 at 29 days
        assert "duplicate_rows" not in m["flags"] and m["bank_usd"] == 500.0 and m["money_bar_usd"] == bar, m
        assert m["net_wo_best_pct"] is not None and m["pnl_by_side"].keys() == {"Up", "Down"}
        print("fake day ok:", m["headline"])
    with tempfile.TemporaryDirectory() as tmp:        # the day cap: $150 lets only the first $100 fill through
        _, m = run({**P0, "day_cap_usd": 150.0, "bank_usd": 150.0}, start, now, Path(tmp))
        days = c.read_jsonl(Path(tmp) / "state" / "days.jsonl")
        assert m["positions"] == 1 and days[-1]["fill_status"].get("cap", 0) >= 1, (m["positions"], days[-1])
        print("day cap ok:", days[-1]["fill_status"])
    with tempfile.TemporaryDirectory() as tmp:        # forward only: registered Thursday 02:10 UTC, mid-window
        _, m = run(dict(P0), datetime(2026, 12, 10, 2, 10, tzinfo=UTC), now, Path(tmp))
        pos = {p["tk"]: p for p in c.read_jsonl(Path(tmp) / "state" / "positions.jsonl")}
        days = c.read_jsonl(Path(tmp) / "state" / "days.jsonl")
        assert [d["D"] for d in days] == ["2026-12-10"] and days[0]["decision_times"] == 25, days
        assert pos["AAPL"]["t"] == ts(2026, 12, 10, 2, 30), pos["AAPL"]
        print("forward-only start ok")


def main() -> None:
    rule_functions()
    fake_day()
    print("selftest ok")


if __name__ == "__main__":
    main()
