"""Screen 36 (2026-12-07): late-game momentum on Kalshi. Rules: PROTOCOL.md (rules 1-13); numbers: params.json.

    .venv/bin/python -I lab/tick.py --run screens 2026-12-07-kalshi-late-momentum/screen.py sim

Reads screen 32's downloads (params.json `source`, pinned by `inputs_sha256`; exits 2 on any other input set),
replays the rule, writes results.json and work/positions.json.gz. Downloads nothing."""
from __future__ import annotations

import bisect
import gzip
import hashlib
import json
import math
import statistics as st
import sys
from collections import Counter, defaultdict
from datetime import datetime, timezone

from lab import common as c

HERE = c.ROOT / "screens" / "2026-12-07-kalshi-late-momentum"
WORK = HERE / "work"
P = json.loads((HERE / "params.json").read_text())
SRC = c.ROOT / P["source"]
SER = P["series"]
EPS = 1e-9


def ts(s) -> int:
    return int(c.parse(s).timestamp())


def rgz(path):
    return json.loads(gzip.decompress(path.read_bytes()))


def wgz(path, obj) -> None:
    path.parent.mkdir(parents=True, exist_ok=True)
    tmp = path.with_suffix(path.suffix + ".tmp")
    tmp.write_bytes(gzip.compress(json.dumps(obj, separators=(",", ":")).encode()))
    tmp.replace(path)


# ---------- data section: the pinned input set ----------

def input_files() -> list:
    fs = [SRC / "games.json.gz"]
    for sub in ("candles", "espn"):
        fs += sorted((SRC / sub).glob("part-*.json.gz"))
        if (SRC / sub / "failed.json").exists():
            fs.append(SRC / sub / "failed.json")
    return fs


def input_hash(fs: list) -> str:
    h = hashlib.sha256()
    for p in fs:
        h.update(str(p.relative_to(SRC)).encode() + b"\0" + hashlib.sha256(p.read_bytes()).hexdigest().encode() + b"\n")
    return h.hexdigest()


def load_parts(sub: str) -> dict:
    out = {}
    for p in sorted((SRC / sub).glob("part-*.json.gz")):
        out.update(rgz(p))
    return out


# ---------- helpers ----------

def et_date(t: int) -> str:
    """US Eastern calendar date (EDT until 2026-11-01 06:00 UTC, EST after), for the best-date exclusion."""
    off = -4 if t < ts("2026-11-01T06:00:00Z") else -5
    return datetime.fromtimestamp(t + off * 3600, timezone.utc).strftime("%Y-%m-%d")


def valid(x) -> bool:
    return x is not None and 0 < x < 1


class Quotes:
    """Rule 2: a market's quote at T is the last candle ending at or before T, if it ended after T - quote_max_age_s."""

    def __init__(self, rows: list):
        rows = sorted(rows, key=lambda r: r[0])
        self.end = [r[0] for r in rows]
        self.rows = rows

    def at(self, t: int):
        i = bisect.bisect_right(self.end, t) - 1
        if i < 0 or self.end[i] <= t - int(P["quote_max_age_s"]):
            return None
        return self.rows[i][1], self.rows[i][2]


def fee(q: float) -> float:
    """Kalshi's taker fee for one order of `contracts` at price q, rounded up to the cent (Costs)."""
    return math.ceil(round(float(P["fee_rate"]) * int(P["contracts"]) * q * (1 - q) * 100, 9)) / 100.0


def payout(m: dict) -> float | None:
    """Rule 8."""
    if m.get("result") == "yes":
        return 1.0
    if m.get("result") == "no":
        return 0.0
    try:
        v = float(m.get("sv"))
        return v if 0 <= v <= 1 else None
    except (TypeError, ValueError):
        return None


def in_band(x) -> bool:
    return valid(x) and P["ask_min"] - EPS <= x <= P["ask_max"] + EPS


def secs_left(s: str, period: int, txt) -> float | None:
    """Seconds left in the period from ESPN's clock text (rule 3); the NHL's clock counts up."""
    if txt is None:
        return None
    try:
        if ":" in str(txt):
            mm, ss = str(txt).split(":", 1)
            v = int(mm) * 60 + float(ss)
        else:
            v = float(txt)
    except ValueError:
        return None
    cfg = SER[s]
    if cfg["clock"] == "elapsed":
        if period <= cfg["final_period"]:
            return cfg["period_len_s"] - v
        if period <= cfg["max_period"]:
            return cfg["ot_len_s"] - v
        return None
    return v


class State:
    """Rule 3: the game state at T is the latest ESPN play whose running-maximum wall-clock stamp is at or before T."""

    def __init__(self, plays: list):
        self.mx = [r[1] for r in plays]
        self.plays = plays

    def at(self, t: int):
        i = bisect.bisect_right(self.mx, t) - 1
        return self.plays[i] if i >= 0 else None


# ---------- rules 1-5 for one game ----------

def window_start(g: dict, plays: list) -> tuple[int, int] | None:
    """Rules 1 and 3: (first decision minute, B) or None. B = the earliest wall-clock stamp of a final-period play."""
    fp = int(SER[g["series"]]["final_period"])
    fin = [r[0] for r in plays if r[0] is not None and int(r[2] or 0) >= fp]
    if not fin:
        return None
    b = min(fin)
    first = (b + int(P["start_lag_s"]) + 59) // 60 * 60
    return first, b


def in_progress(g: dict, row) -> tuple[bool, float | None]:
    """Rule 3: the state shows the final period or overtime with time left on the clock."""
    if row is None:
        return False, None
    s = g["series"]
    per = int(row[2] or 0)
    left = secs_left(s, per, row[3])
    ok = SER[s]["final_period"] <= per <= SER[s]["max_period"] and left is not None and left > 0
    return ok, left


def signals(g: dict, first: int, b: int, plays: list, qs: dict, cnt: Counter) -> list:
    L, fd, lag = int(P["look_back_s"]), int(P["fill_delay_s"]), int(P["state_lag_s"])
    tks = sorted(g["markets"])
    last_close = max(g["markets"][tk]["close"] for tk in tks)
    state = State(plays)
    out = []
    t = first
    while t + fd < last_close:
        ok, left = in_progress(g, state.at(t - lag))
        if not ok:
            cnt["minutes_not_in_progress"] += 1
            t += 60
            continue
        cnt["decision_minutes"] += 1
        for tk in tks:
            m = g["markets"][tk]
            if m["close"] <= t + fd:
                continue
            q0, qr = qs[tk].at(t), qs[tk].at(t - L)
            if not q0 or not qr:
                continue
            (b0, a0), (br, ar) = q0, qr
            if not (valid(b0) and valid(a0) and valid(br) and valid(ar)):
                continue
            if a0 - b0 > P["spread_max"] + EPS or ar - br > P["spread_max"] + EPS:
                continue
            rise = (b0 + a0) / 2 - (br + ar) / 2
            if rise < P["move_min"] - EPS or not in_band(a0):
                continue
            f = t + fd
            q1 = qs[tk].at(f)
            if m["close"] <= f:
                status, q, bid = "closed", None, None
            elif not q1 or not valid(q1[1]):
                status, q, bid = "no_quote_at_fill", None, None
            elif not in_band(q1[1]):
                status, q, bid = "out_of_band_at_fill", None, None
            else:
                status, q, bid = "filled", q1[1], q1[0]
            other = next((x for x in tks if x != tk), None)
            out.append({"t": t, "f": f, "event": g["event"], "series": g["series"], "ticker": tk, "other": other,
                        "status": status, "q": q, "bid": bid, "rise": round(rise, 4), "bid0": b0, "ask0": a0,
                        "b": b, "left": left, "min_into_final": (t - b) / 60.0})
        t += 60
    return out


# ---------- information measures for a filled position ----------

def info(x: dict, g: dict, qs: dict) -> dict:
    C, q = int(P["contracts"]), x["q"]
    m = g["markets"][x["ticker"]]
    pay = payout(m)
    out = {"pnl_mid_dec": None, "pnl_mid_fill": None, "pnl_mirror": None}
    if pay is not None:
        out["pnl_mid_dec"] = C * (pay - (x["bid0"] + x["ask0"]) / 2)
        if valid(x["bid"]):
            out["pnl_mid_fill"] = C * (pay - (x["bid"] + q) / 2)
    if x["other"]:
        qo = qs[x["other"]].at(x["f"])
        po = payout(g["markets"][x["other"]])
        if qo and valid(qo[1]) and po is not None:
            out["pnl_mirror"] = C * (po - qo[1]) - fee(qo[1])
    for lag in P["info_after_s"]:
        out[f"mid_move_{lag}"], out[f"pnl_exit_{lag}"] = None, None
        fl = x["f"] + int(lag)
        if m["close"] > fl:
            ql = qs[x["ticker"]].at(fl)
            if ql and valid(ql[0]) and valid(ql[1]) and valid(x["bid"]):
                out[f"mid_move_{lag}"] = (ql[0] + ql[1]) / 2 - (x["bid"] + q) / 2
            if ql and valid(ql[0]):
                out[f"pnl_exit_{lag}"] = C * (ql[0] - q) - fee(q) - fee(ql[0])
    return out


def cmd_sim() -> int:
    fs = input_files()
    h = input_hash(fs)
    if h != P["inputs_sha256"] or len(fs) != int(P["inputs_n_files"]):
        print(json.dumps({"phase": "sim", "refused": "input set differs from params.json", "sha256": h,
                          "files": len(fs)}))
        return 2
    games = rgz(SRC / "games.json.gz")
    plays_all, cds_all = load_parts("espn"), load_parts("candles")
    cnt, cands, by_event = Counter(), [], {}
    for g in games:
        cnt["games"] += 1
        e, cd = plays_all.get(g["espn_id"]), cds_all.get(g["event"])
        if e is None or cd is None:
            cnt["missing_download"] += 1
            continue
        if not e.get("n_wall"):
            cnt["no_wallclock"] += 1
            continue
        plays = e.get("plays") or []
        win = window_start(g, plays)
        if win is None:
            cnt["no_final_period_play"] += 1
            continue
        cnt["with_final_period"] += 1
        qs = {tk: Quotes(cd.get(tk) or []) for tk in g["markets"]}
        cs = signals(g, win[0], win[1], plays, qs, cnt)
        cands += cs
        by_event[g["event"]] = (g, qs)
    # rules 6-7 across all games, minutes in time order
    cands.sort(key=lambda x: (x["t"], x["event"], x["ticker"]))
    taken, open_until, ps, status = set(), [], [], Counter()
    max_open = 0
    C = int(P["contracts"])
    for x in cands:
        if x["event"] in taken:
            continue
        status["signal"] += 1
        open_until = [u for u in open_until if u > x["t"]]
        if len(open_until) * float(P["slot_usd"]) >= float(P["bank_usd"]) - EPS:
            status["cap"] += 1
            continue
        if x["status"] != "filled":
            status[x["status"]] += 1
            continue
        status["filled"] += 1
        g, qs = by_event[x["event"]]
        m = g["markets"][x["ticker"]]
        settle = m["settle"] or (m["close"] + int(P["settle_fallback_s"]))
        open_until.append(settle)
        max_open = max(max_open, len(open_until))
        taken.add(x["event"])
        pay, q = payout(m), x["q"]
        qs_ = q + float(P["stress_add"])
        rec = {k: x[k] for k in ("event", "series", "ticker", "t", "f", "q", "bid", "rise", "bid0", "ask0", "left",
                                 "min_into_final")}
        rec.update({"pay": pay, "cost": C * q + fee(q), "fee": fee(q), "settle": settle,
                    "pnl": None if pay is None else C * (pay - q) - fee(q),
                    "pnl_s": None if pay is None else C * (pay - qs_) - fee(qs_),
                    "date": et_date(x["t"]), "week": datetime.fromtimestamp(x["t"], timezone.utc).strftime("%G-W%V"),
                    **info(x, g, qs)})
        ps.append(rec)
    unres = [p for p in ps if p["pnl"] is None]
    ps = [p for p in ps if p["pnl"] is not None]
    n = len(ps)
    months = float(P["window_days"]) / float(P["month_days"])
    bank = float(P["bank_usd"])
    pn = [p["pnl"] for p in ps]
    tot, tot_s = sum(pn), sum(p["pnl_s"] for p in ps)
    m_, t_cl = c.mean_t(pn)
    by_date, by_week = defaultdict(float), defaultdict(float)
    for p in ps:
        by_date[p["date"]] += p["pnl"]
        by_week[p["week"]] += p["pnl"]
    best = max([0.0, max(pn, default=0.0), max(by_date.values(), default=0.0), max(by_week.values(), default=0.0)])
    pct = lambda usd: usd / bank / months * 100.0  # noqa: E731
    _, t_date = c.clustered_t(pn, [p["date"] for p in ps]) if n >= 2 else (None, None)
    stake = sum(p["cost"] for p in ps)
    wins = sum(1 for p in ps if p["pay"] == 1.0)

    def cents(xs):
        """Mean per contract in cents and its t, from per-position dollars."""
        mm, tt = c.mean_t(xs)
        return {"n": len(xs), "cents_per_contract": round(mm / C * 100, 3) if mm is not None else None,
                "t": round(tt, 3) if tt is not None else None}

    def moves(key):
        xs = [p[key] for p in ps if p[key] is not None]
        mm, tt = c.mean_t(xs)
        return {"n": len(xs), "mean_cents": round(mm * 100, 3) if mm is not None else None,
                "t": round(tt, 3) if tt is not None else None}

    def grp(key):
        d = defaultdict(list)
        for p in ps:
            d[key(p)].append(p)
        res = {}
        for k, v in sorted(d.items()):
            mm, tt = c.mean_t([x["pnl"] for x in v])
            mids = [x["pnl_mid_dec"] for x in v if x["pnl_mid_dec"] is not None]
            res[str(k)] = {"n": len(v), "usd": round(sum(x["pnl"] for x in v), 2),
                           "per_dollar": round(sum(x["pnl"] for x in v) / sum(x["cost"] for x in v), 5),
                           "t": round(tt, 3) if tt is not None else None,
                           "win_rate": round(sum(1 for x in v if x["pay"] == 1.0) / len(v), 4),
                           "mean_fill": round(st.mean(x["q"] for x in v), 4),
                           "decision_mid_cents_per_contract": round(st.mean(mids) / C * 100, 3) if mids else None}
        return res

    def bucket(v, edges, labels):
        for e, lab in zip(edges, labels):
            if v < e:
                return lab
        return labels[-1]

    metrics = {
        "units": n, "t": round(t_cl, 4) if t_cl is not None else 0.0,
        "pct_month": round(pct(tot), 4), "stress_pct_month": round(pct(tot_s), 4),
        "pct_month_without_best": round(pct(tot - best), 4),
        "usd_month": round(tot / months, 2), "bank_usd": bank,
        "t_by_date": round(t_date, 4) if t_date is not None else None,
        "win_rate": round(wins / n, 5) if n else None,
        "mean_fill": round(st.mean(p["q"] for p in ps), 5) if n else None,
        "win_minus_fill_cents": round((wins / n - st.mean(p["q"] for p in ps)) * 100, 3) if n else None,
        "fee_cents_per_contract": round(st.mean(p["fee"] for p in ps) / C * 100, 3) if n else None,
        "per_dollar": round(tot / stake, 5) if stake else None,
        "per_dollar_stress": round(tot_s / sum(p["cost"] + C * float(P["stress_add"]) for p in ps), 5) if n else None,
        "pnl_usd": round(tot, 2), "pnl_stress_usd": round(tot_s, 2), "months": round(months, 4),
        "fills_per_day": round(n / float(P["window_days"]), 3), "best_removed_usd": round(best, 2),
        "unresolved": len(unres), "max_open_positions": max_open,
    }
    out = {"metrics": metrics,
           "counts": {**cnt, "signal_minutes": len(cands), **{f"status_{k}": v for k, v in status.items()}},
           "decision_midpoint_no_fee": cents([p["pnl_mid_dec"] for p in ps if p["pnl_mid_dec"] is not None]),
           "fill_midpoint_no_fee": cents([p["pnl_mid_fill"] for p in ps if p["pnl_mid_fill"] is not None]),
           "mirror_faller_at_ask": cents([p["pnl_mirror"] for p in ps if p["pnl_mirror"] is not None]),
           **{f"mid_move_next_{lag}_s": moves(f"mid_move_{lag}") for lag in P["info_after_s"]},
           **{f"exit_at_bid_after_{lag}_s": cents([p[f"pnl_exit_{lag}"] for p in ps if p[f"pnl_exit_{lag}"] is not None])
              for lag in P["info_after_s"]},
           "by_league": grp(lambda p: p["series"]),
           "by_rise_cents": grp(lambda p: bucket(p["rise"] * 100, [15 - EPS, 20 - EPS], ["10-15", "15-20", "20+"])),
           "by_fill_cents": grp(lambda p: bucket(p["q"] * 100, [30, 50, 70], ["10-29", "30-49", "50-69", "70-90"])),
           "by_clock_left": grp(lambda p: "over_5_min" if p["left"] is not None and p["left"] > P["clock_split_s"]
                                else "5_min_or_less"),
           "by_half": grp(lambda p: "first" if p["t"] < ts(P["half_split"]) else "second"),
           "best": {"game": round(max(pn, default=0.0), 2),
                    "date": max(by_date.items(), key=lambda kv: kv[1]) if by_date else None,
                    "week": max(by_week.items(), key=lambda kv: kv[1]) if by_week else None},
           "dates_with_fill": len(by_date), "inputs_sha256": h}
    wgz(WORK / "positions.json.gz", ps)
    (HERE / "results.json").write_text(json.dumps(out, indent=1, default=str))
    print(json.dumps(out["metrics"], indent=1))
    return 0


if __name__ == "__main__":
    cmd = sys.argv[1] if len(sys.argv) > 1 else ""
    fn = {"sim": cmd_sim}.get(cmd)
    if not fn:
        raise SystemExit(__doc__)
    raise SystemExit(fn())
