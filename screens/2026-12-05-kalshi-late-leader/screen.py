"""Screen 32 (2026-12-05): the late-game leader on Kalshi. Rules: PROTOCOL.md (rules 1-14); numbers: params.json.

    --run screens 2026-12-05-kalshi-late-leader/screen.py list      # Kalshi listing + ESPN scoreboards -> matches
    --run screens 2026-12-05-kalshi-late-leader/screen.py espn      # ESPN plays of the matched games (resumable)
    --run screens 2026-12-05-kalshi-late-leader/screen.py candles   # Kalshi 1-minute candles (resumable)
    --run screens 2026-12-05-kalshi-late-leader/screen.py sim       # states, signals, fills, bank, P&L -> results.json

Each download phase stops itself after T_LIMIT_S and exits 0, printing "incomplete"; rerun it until it prints
"complete". `sim` exits 3 while a download is incomplete. Downloads go to work/ compressed, written atomically."""
from __future__ import annotations

import bisect
import difflib
import gzip
import json
import math
import re
import statistics as st
import sys
import time
import urllib.error
from collections import Counter, defaultdict
from datetime import datetime, timedelta, timezone

from lab import common as c

HERE = c.ROOT / "screens" / "2026-12-05-kalshi-late-leader"
WORK = HERE / "work"
K = "https://api.elections.kalshi.com/trade-api/v2"
KHOST = "api.elections.kalshi.com"
ESPN = "https://site.api.espn.com/apis/site/v2/sports"
P = json.loads((HERE / "params.json").read_text())
SER = P["series"]
T_LIMIT_S = 17 * 60          # each download run stops itself inside tick.py's 20-minute limit
TAPE_LIMIT_S = 12 * 60       # sim: the trade-tape reads (information only) stop after this; a rerun continues them
MON = {m: i + 1 for i, m in enumerate("JAN FEB MAR APR MAY JUN JUL AUG SEP OCT NOV DEC".split())}
ET = timezone(timedelta(hours=-5))   # US Eastern standard time for dates after 11-01; see et_date()


def ts(s) -> int:
    return int(c.parse(s).timestamp())


def wgz(path, obj) -> None:
    path.parent.mkdir(parents=True, exist_ok=True)
    tmp = path.with_suffix(path.suffix + ".tmp")
    tmp.write_bytes(gzip.compress(json.dumps(obj, separators=(",", ":")).encode()))
    tmp.replace(path)


def rgz(path):
    return json.loads(gzip.decompress(path.read_bytes()))


def rate() -> None:
    # Kalshi basic tier: 20 reads a second published (docs.kalshi.com, rate limits); its listing and candle routes
    # drew HTTP 429 above about 4 a second (LEARNINGS, 2026-11-30), so params.json kalshi_rate_per_s.
    c.set_rate(KHOST, float(P["kalshi_rate_per_s"]))
    # ESPN publishes no rate limit: the lab's default cap (lab/common.py DEFAULT_RATE, 0.4 a second) applies.


def get_retry(url: str, tries: int = 6, **q):
    for k in range(tries):
        try:
            return c.get(url, **q)
        except urllib.error.HTTPError as e:
            if e.code in (400, 404) or k == tries - 1:
                raise
        except Exception:  # noqa: BLE001 - transient after the lab's own retries: retried in place
            if k == tries - 1:
                raise
        time.sleep(5 * (k + 1))


def dollars(d: dict | None, key: str = "close") -> float | None:
    """A candle side's close in dollars: live candles carry `close_dollars`, older ones `close` (cents or dollars)."""
    if not d:
        return None
    s = d.get(f"{key}_dollars")
    if s in (None, ""):
        s = d.get(key)
    if s in (None, ""):
        return None
    s = str(s)
    return float(s) if "." in s else float(s) / 100.0


def et_date(t: int) -> str:
    """US Eastern calendar date (EDT until 2026-11-01 06:00 UTC, EST after) for the 'best date' exclusion."""
    off = -4 if t < ts("2026-11-01T06:00:00Z") else -5
    return datetime.fromtimestamp(t + off * 3600, timezone.utc).strftime("%Y-%m-%d")


# ---------- rule 2: names ----------

def norm(s: str) -> str:
    s = (s or "").lower().replace("&", " and ").replace("é", "e")
    s = re.sub(r"[.'()’-]", " ", s)
    s = re.sub(r"\bst\b", "state", s)
    s = re.sub(r"\bsaint\b", "state", s)
    return " ".join(s.split())


def team_names(t: dict) -> list[str]:
    out = [t.get(k) for k in ("location", "displayName", "shortDisplayName", "name", "abbreviation")]
    if t.get("location") and t.get("name"):
        out.append(f"{t['location']} {t['name']}")
    return [norm(x) for x in out if x]


def sim_name(label: str, code: str, t: dict) -> float:
    lab = norm(label)
    best = 0.0
    for n in team_names(t):
        if lab == n:
            return 1.0
        r = difflib.SequenceMatcher(None, lab, n).ratio()
        if n.startswith(lab) or lab.startswith(n):
            r = max(r, 0.9)
        best = max(best, r)
    if code and (t.get("abbreviation") or "").upper() == code.upper():
        best = max(best, 0.95)
    return best


def ev_date(event_ticker: str) -> str | None:
    m = re.match(r"^[A-Z]+-(\d\d)([A-Z]{3})(\d\d)", event_ticker)
    return f"20{m.group(1)}{MON[m.group(2)]:02d}{m.group(3)}" if m and m.group(2) in MON else None


# ---------- phase: list ----------

KEEP = ("ticker", "event_ticker", "yes_sub_title", "close_time", "settlement_ts", "result",
        "settlement_value_dollars", "status")


def kalshi_listing() -> list[dict]:
    p = WORK / "listing_full.json.gz"
    if p.exists():
        return rgz(p)
    rows = []
    for s in SER:
        cur = None
        for _ in range(400):
            q = {"series_ticker": s, "status": "settled", "limit": 1000,
                 "min_close_ts": ts(P["close_from"]), "max_close_ts": ts(P["close_to"]) - 1}
            if cur:
                q["cursor"] = cur
            r = get_retry(f"{K}/markets", **q)
            rows += [{"series": s, **{k: m.get(k) for k in KEEP}} for m in r.get("markets", [])]
            cur = r.get("cursor")
            if not cur or not r.get("markets"):
                break
    rows = [m for m in rows if m.get("close_time") and ts(P["close_from"]) <= ts(m["close_time"]) < ts(P["close_to"])]
    wgz(p, rows)
    return rows


def compact_game(e: dict) -> dict:
    comp = (e.get("competitions") or [{}])[0]
    return {"id": e.get("id"), "date": e.get("date"),
            "completed": bool(((e.get("status") or {}).get("type") or {}).get("completed")),
            "teams": [{"homeAway": x.get("homeAway"),
                       "team": {k: (x.get("team") or {}).get(k) for k in
                                ("location", "displayName", "shortDisplayName", "name", "abbreviation")}}
                      for x in (comp.get("competitors") or [])]}


def scoreboard(s: str, d: str, t0: float) -> list[dict] | None:
    p = WORK / "sb" / f"{s}-{d}.json.gz"
    if p.exists():
        return rgz(p)
    if time.monotonic() - t0 > T_LIMIT_S:
        return None
    games = []
    for g in (SER[s]["groups"] or [None]):
        q = {"dates": d, "limit": 300}
        if g:
            q["groups"] = g
        games += [compact_game(e) for e in (get_retry(f"{ESPN}/{SER[s]['espn']}/scoreboard", **q).get("events") or [])]
    wgz(p, games)
    return games


def cmd_list() -> int:
    rate()
    t0 = time.monotonic()
    rows = kalshi_listing()
    ev = defaultdict(list)
    for m in rows:
        ev[(m["series"], m["event_ticker"])].append(m)
    kept = {k: v for k, v in ev.items() if len(v) == 2}
    dates = sorted({(k[0], ev_date(k[1])) for k in kept if ev_date(k[1])})
    boards, missing = {}, 0
    for s, d in dates:
        b = scoreboard(s, d, t0)
        if b is None:
            missing += 1
        else:
            boards[(s, d)] = b
    if missing:
        print(json.dumps({"phase": "list", "status": "incomplete", "scoreboards_left": missing,
                          "scoreboards_done": len(boards)}))
        return 0
    cand, why = {}, Counter()
    for (s, et), ms in sorted(kept.items()):
        d = ev_date(et)
        games = [g for g in boards.get((s, d), []) if len(g["teams"]) == 2]
        a, b = sorted(ms, key=lambda m: m["ticker"])
        ca, cb = a["ticker"].rsplit("-", 1)[-1], b["ticker"].rsplit("-", 1)[-1]
        scored = []
        for g in games:
            t0_, t1_ = g["teams"][0]["team"], g["teams"][1]["team"]
            s01 = min(sim_name(a["yes_sub_title"] or "", ca, t0_), sim_name(b["yes_sub_title"] or "", cb, t1_))
            s10 = min(sim_name(a["yes_sub_title"] or "", ca, t1_), sim_name(b["yes_sub_title"] or "", cb, t0_))
            if s01 >= s10:
                scored.append((s01, g, {a["ticker"]: 0, b["ticker"]: 1}))
            else:
                scored.append((s10, g, {a["ticker"]: 1, b["ticker"]: 0}))
        scored.sort(key=lambda x: -x[0])
        if not scored:
            why["no_espn_games_that_date"] += 1
            continue
        best, second = scored[0], (scored[1][0] if len(scored) > 1 else 0.0)
        if best[0] < P["match_min"] or best[0] - second < P["match_margin"]:
            why["no_match"] += 1
            continue
        if not best[1]["completed"]:
            why["espn_not_completed"] += 1
            continue
        g = best[1]
        side = {tk: g["teams"][i]["homeAway"] for tk, i in best[2].items()}
        if sorted(side.values()) != ["away", "home"]:
            why["no_home_away"] += 1
            continue
        cand.setdefault((s, g["id"]), []).append(
            {"series": s, "event": et, "espn_id": g["id"], "start": g["date"], "side": side,
             "close": max(ts(m["close_time"]) for m in ms),
             "markets": {m["ticker"]: {"result": m.get("result"), "sv": m.get("settlement_value_dollars"),
                                       "settle": ts(m["settlement_ts"]) if m.get("settlement_ts") else None,
                                       "close": ts(m["close_time"])} for m in ms}})
    games = []
    for k, v in cand.items():
        if len(v) > 1:
            why["espn_game_claimed_twice"] += len(v)
            continue
        games.append(v[0])
    games.sort(key=lambda g: (g["close"], g["event"]))
    wgz(WORK / "games.json.gz", games)
    out = {"phase": "list", "status": "complete", "markets": len(rows), "events": len(ev), "kept": len(kept),
           "matched": len(games), "unmatched": dict(why), "scoreboards": len(boards),
           "matched_by_series": dict(Counter(g["series"] for g in games))}
    (WORK / "list_counts.json").write_text(json.dumps(out, indent=1))
    print(json.dumps(out))
    return 0


# ---------- phase: espn ----------

def clock_text(p: dict) -> str | None:
    ck = p.get("clock") or {}
    v = ck.get("displayValue")
    return str(v) if v not in (None, "") else None


def compact_plays(sm: dict, s: str) -> dict:
    plays = sm.get("plays") or []
    if not plays and isinstance(sm.get("drives"), dict):
        seen, plays = set(), []
        drives = list(sm["drives"].get("previous") or [])
        cur = sm["drives"].get("current")
        if isinstance(cur, dict):
            drives.append(cur)
        for d in drives:
            for p in d.get("plays") or []:
                if p.get("id") in seen:
                    continue
                seen.add(p.get("id"))
                plays.append(p)
    rows, mx, home, away = [], None, None, None
    for p in plays:
        if p.get("homeScore") is not None:
            home = int(p["homeScore"])
        if p.get("awayScore") is not None:
            away = int(p["awayScore"])
        if not p.get("wallclock"):
            continue
        w = ts(p["wallclock"])
        mx = w if mx is None else max(mx, w)
        rows.append([w, mx, int((p.get("period") or {}).get("number") or 0), clock_text(p), home, away])
    fp = SER[s]["final_period"]
    first = next((i for i, r in enumerate(rows) if r[2] >= fp), None)
    keep = rows[max(first - 1, 0):] if first is not None else []
    return {"n_plays": len(plays), "n_wall": len(rows), "wallclock_available": sm.get("wallclockAvailable"),
            "final": [home, away], "plays": keep}


def load_parts(sub: str) -> dict:
    out = {}
    for p in sorted((WORK / sub).glob("part-*.json.gz")):
        out.update(rgz(p))
    return out


def save_part(sub: str, data: dict) -> None:
    if not data:
        return
    d = WORK / sub
    d.mkdir(parents=True, exist_ok=True)
    k = len(list(d.glob("part-*.json.gz")))
    wgz(d / f"part-{k:04d}.json.gz", data)


def failures(sub: str) -> dict:
    p = WORK / sub / "failed.json"
    return json.loads(p.read_text()) if p.exists() else {}


def save_failures(sub: str, f: dict) -> None:
    (WORK / sub).mkdir(parents=True, exist_ok=True)
    (WORK / sub / "failed.json").write_text(json.dumps(f, indent=0))


def cmd_espn() -> int:
    rate()
    t0 = time.monotonic()
    games = rgz(WORK / "games.json.gz")
    done, fail = load_parts("espn"), failures("espn")
    todo = [g for g in games if g["espn_id"] not in done and fail.get(g["espn_id"], 0) < 2]
    buf = {}
    for g in todo:
        if time.monotonic() - t0 > T_LIMIT_S:
            break
        try:
            sm = get_retry(f"{ESPN}/{SER[g['series']]['espn']}/summary", tries=4, event=g["espn_id"])
            buf[g["espn_id"]] = compact_plays(sm, g["series"])
        except Exception:  # noqa: BLE001 - counted; retried once at the next run of this phase
            fail[g["espn_id"]] = fail.get(g["espn_id"], 0) + 1
            save_failures("espn", fail)
        if len(buf) >= 25:
            save_part("espn", buf)
            buf = {}
    save_part("espn", buf)
    done = load_parts("espn")
    left = [g for g in games if g["espn_id"] not in done and fail.get(g["espn_id"], 0) < 2]
    print(json.dumps({"phase": "espn", "status": "complete" if not left else "incomplete", "done": len(done),
                      "left": len(left), "failed_twice": sum(1 for v in fail.values() if v >= 2)}))
    return 0


# ---------- phase: candles ----------

def candle_window(g: dict) -> tuple[int, int]:
    end = g["close"] + int(P["candle_after_close_s"])
    start = ts(g["start"]) + int(P["candle_from_start_s"]) if g.get("start") else end - 5 * 3600
    start = max(start, end - 8 * 3600)
    return start - start % 60, end


def cmd_candles() -> int:
    rate()
    t0 = time.monotonic()
    games = rgz(WORK / "games.json.gz")
    done, fail = load_parts("candles"), failures("candles")
    todo = [g for g in games if g["event"] not in done and fail.get(g["event"], 0) < 2]
    buf = {}
    for g in todo:
        if time.monotonic() - t0 > T_LIMIT_S:
            break
        a, b = candle_window(g)
        if a >= b:   # the markets closed before the game's window began: no quote exists to read (rules 8 and 11)
            buf[g["event"]] = {tk: [] for tk in g["markets"]}
            continue
        try:
            r = get_retry(f"{K}/markets/candlesticks", tries=4, market_tickers=",".join(sorted(g["markets"])),
                          start_ts=a, end_ts=b, period_interval=1)
            got = {}
            for m in r.get("markets", []):
                got[m["market_ticker"]] = [[int(cd["end_period_ts"]), dollars(cd.get("yes_bid")),
                                            dollars(cd.get("yes_ask"))]
                                           for cd in (m.get("candlesticks") or []) if cd.get("end_period_ts")]
            for tk in g["markets"]:
                got.setdefault(tk, [])
            buf[g["event"]] = got
        except Exception:  # noqa: BLE001
            fail[g["event"]] = fail.get(g["event"], 0) + 1
            save_failures("candles", fail)
        if len(buf) >= 50:
            save_part("candles", buf)
            buf = {}
    save_part("candles", buf)
    done = load_parts("candles")
    left = [g for g in games if g["event"] not in done and fail.get(g["event"], 0) < 2]
    print(json.dumps({"phase": "candles", "status": "complete" if not left else "incomplete", "done": len(done),
                      "left": len(left), "failed_twice": sum(1 for v in fail.values() if v >= 2)}))
    return 0


# ---------- phase: sim ----------

def secs_left(s: str, period: int, txt: str | None) -> float | None:
    if txt is None:
        return None
    try:
        if ":" in txt:
            mm, ss = txt.split(":", 1)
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


class Quotes:
    def __init__(self, rows: list):
        rows = sorted(rows)
        self.end = [r[0] for r in rows]
        self.rows = rows

    def at(self, t: int):
        """Rule 8: the last candle ending at or before t and after t - quote_max_age_s: (bid, ask) or None."""
        i = bisect.bisect_right(self.end, t) - 1
        if i < 0 or self.end[i] <= t - int(P["quote_max_age_s"]):
            return None
        return self.rows[i][1], self.rows[i][2]

    def after(self, a: int, b: int):
        i = bisect.bisect_right(self.end, a)
        while i < len(self.end) and self.end[i] <= b:
            yield self.rows[i]
            i += 1


def valid(x) -> bool:
    return x is not None and 0 < x < 1


def fee(q: float, mult: float = 1.0) -> float:
    return math.ceil(round(float(P["fee_rate"]) * mult * int(P["contracts"]) * q * (1 - q) * 100, 9)) / 100.0


def payout(m: dict) -> float | None:
    if m.get("result") == "yes":
        return 1.0
    if m.get("result") == "no":
        return 0.0
    try:
        v = float(m.get("sv"))
        return v if 0 <= v <= 1 else None
    except (TypeError, ValueError):
        return None


def binom_z(n: int, losses: int, q: float) -> float:
    """z of P(Binomial(n, q) <= losses), one-sided: large when the losses are few against break-even q."""
    if n == 0 or not 0 < q < 1:
        return float("nan")
    lp = [math.lgamma(n + 1) - math.lgamma(k + 1) - math.lgamma(n - k + 1) + k * math.log(q) + (n - k) * math.log1p(-q)
          for k in range(losses + 1)]
    mx = max(lp)
    p = math.exp(mx) * sum(math.exp(x - mx) for x in lp)
    p = min(max(p, 1e-300), 1 - 1e-16)
    return -st.NormalDist().inv_cdf(p)


def candidates(g: dict, plays: list, qs: dict) -> tuple[list, Counter]:
    """Rules 4-9 for one game: every signal minute, with what rule 11 would find at its fill time."""
    s, lag, cnt = g["series"], int(P["state_lag_s"]), Counter()
    tk_of = {v: k for k, v in g["side"].items()}          # 'home' / 'away' -> ticker
    out = []
    if not plays:
        return out, cnt
    t = (plays[0][1] + lag + 59) // 60 * 60
    i = -1
    while t < g["close"]:
        while i + 1 < len(plays) and plays[i + 1][1] <= t - lag:
            i += 1
        if i >= 0 and t - plays[i][1] <= int(P["state_max_age_s"]):
            w, mx, per, ck, home, away = plays[i]
            left = secs_left(s, per, ck)
            fp, mp = SER[s]["final_period"], SER[s]["max_period"]
            if fp <= per <= mp and left is not None and 0 < left <= int(P["clock_max_s"]) \
                    and home is not None and away is not None and home != away:
                cnt["eligible_minutes"] += 1
                lead = "home" if home > away else "away"
                tk = tk_of[lead]
                if g["markets"][tk]["close"] <= t:      # the leader's market no longer trades
                    t += 60
                    continue
                q0 = qs[tk].at(t)
                if q0 and valid(q0[1]) and P["price_floor"] - 1e-9 <= q0[1] <= P["price_limit"] + 1e-9:
                    f = t + int(P["fill_delay_s"])
                    if g["markets"][tk]["close"] <= f:
                        status, q, bid = "closed", None, None
                    else:
                        q1 = qs[tk].at(f)
                        if not q1 or not valid(q1[1]):
                            status, q, bid = "no_quote_at_fill", None, None
                        elif q1[1] > P["price_limit"] + 1e-9:
                            status, q, bid = "above_limit", None, None
                        else:
                            status, q, bid = "filled", q1[1], q1[0]
                    out.append({"t": t, "f": f, "event": g["event"], "series": s, "ticker": tk, "ask0": q0[1],
                                "status": status, "q": q, "bid": bid, "left": left, "period": per,
                                "lead": abs(home - away)})
        t += 60
    return out, cnt


def align_delays(g: dict, plays: list, qs: dict) -> list[int]:
    """Rule 13 for one game."""
    s, out = g["series"], []
    tk_of = {v: k for k, v in g["side"].items()}
    prev = None
    for w, mx, per, ck, home, away in plays:
        cur = None if home is None or away is None or home == away else ("home" if home > away else "away")
        if prev and cur and cur != prev and per >= SER[s]["final_period"]:
            old = qs[tk_of[prev]]
            q0 = old.at(w - 120)
            if q0 and valid(q0[0]) and valid(q0[1]) and (q0[0] + q0[1]) / 2 >= P["align_old_mid_min"]:
                win = int(P["align_window_s"])
                for e, b, a in old.after(w - win, w + win):
                    if valid(b) and valid(a) and (a + b) / 2 <= 0.5:
                        out.append(e - w)
                        break
        if cur:
            prev = cur
        elif home is not None and away is not None and home == away:
            prev = None
    return out


def tape(ps: list) -> dict:
    """Information: contracts that YES takers bought at or under each position's fill price within F +/- 60 s."""
    p = WORK / "tape.json.gz"
    have = rgz(p) if p.exists() else {}
    win = int(P["tape_window_s"])
    t0 = time.monotonic()
    for j, x in enumerate(ps):
        k = f"{x['ticker']}|{x['f']}"
        if k in have and have[k] is not None:
            continue
        if time.monotonic() - t0 > TAPE_LIMIT_S:
            break
        if j % 100 == 99:
            wgz(p, have)
        n, cur, ok = 0.0, None, True
        try:
            for _ in range(20):
                q = {"ticker": x["ticker"], "min_ts": x["f"] - win, "max_ts": x["f"] + win, "limit": 1000}
                if cur:
                    q["cursor"] = cur
                r = get_retry(f"{K}/markets/trades", tries=4, **q)
                for tr in r.get("trades", []):
                    if tr.get("taker_side") != "yes":
                        continue
                    yp = tr.get("yes_price_dollars")
                    yp = float(yp) if yp not in (None, "") else (float(tr.get("yes_price") or 0) / 100.0)
                    cnt = tr.get("count_fp")
                    cnt = float(cnt) if cnt not in (None, "") else float(tr.get("count") or 0)
                    if yp <= x["q"] + 1e-9:
                        n += cnt
                cur = r.get("cursor")
                if not cur or not r.get("trades"):
                    break
        except Exception:  # noqa: BLE001 - information only
            ok = False
        have[k] = n if ok else None
    wgz(p, have)
    return have


def cmd_sim() -> int:
    rate()
    games = rgz(WORK / "games.json.gz")
    plays_all, fail_e = load_parts("espn"), failures("espn")
    cds_all, fail_c = load_parts("candles"), failures("candles")
    left_e = [g for g in games if g["espn_id"] not in plays_all and fail_e.get(g["espn_id"], 0) < 2]
    left_c = [g for g in games if g["event"] not in cds_all and fail_c.get(g["event"], 0) < 2]
    if left_e or left_c:
        print(json.dumps({"phase": "sim", "refused": "downloads incomplete", "espn_left": len(left_e),
                          "candles_left": len(left_c)}))
        return 3
    cnt, cands, aligns = Counter(), [], []
    mism, mism_n = 0, 0
    for g in games:
        e = plays_all.get(g["espn_id"])
        cd = cds_all.get(g["event"])
        if e is None:
            cnt["espn_failed"] += 1
            continue
        if cd is None:
            cnt["candles_failed"] += 1
            continue
        if not e["n_wall"]:
            cnt["no_wallclock"] += 1
            continue
        cnt["with_plays"] += 1
        res = {g["side"][tk]: m.get("result") for tk, m in g["markets"].items()}
        h, a = e["final"]
        if res.get("home") in ("yes", "no") and res.get("away") in ("yes", "no") and h is not None and a is not None:
            mism_n += 1
            k_win = "home" if res["home"] == "yes" and res["away"] == "no" else (
                "away" if res["away"] == "yes" and res["home"] == "no" else None)
            e_win = "home" if h > a else ("away" if a > h else None)
            mism += int(k_win != e_win)
        qs = {tk: Quotes(cd.get(tk) or []) for tk in g["markets"]}
        cs, cc = candidates(g, e["plays"], qs)
        cnt.update(cc)
        cands += [dict(x, game=g) for x in cs]
        aligns += align_delays(g, e["plays"], qs)
    # rules 10-11 across all games, minutes in time order
    cands.sort(key=lambda x: (x["t"], x["event"]))
    taken, open_until, ps, status = set(), [], [], Counter()
    for x in cands:
        if x["event"] in taken:
            continue
        status["signal"] += 1
        open_until = [u for u in open_until if u > x["t"]]
        if len(open_until) * float(P["slot_usd"]) >= float(P["bank_usd"]):
            status["cap"] += 1
            continue
        if x["status"] != "filled":
            status[x["status"]] += 1
            continue
        status["filled"] += 1
        g, m = x["game"], x["game"]["markets"][x["ticker"]]
        settle = m["settle"] or (m["close"] + int(P["settle_fallback_s"]))
        open_until.append(settle)
        taken.add(x["event"])
        pay = payout(m)
        C, q = int(P["contracts"]), x["q"]
        cost = C * q + fee(q)
        qs_ = q + float(P["stress_add"])
        cost_s = C * qs_ + fee(qs_)
        mid = (x["bid"] + q) / 2 if valid(x["bid"]) else None
        ps.append({"event": x["event"], "series": x["series"], "ticker": x["ticker"], "t": x["t"], "f": x["f"],
                   "q": q, "ask0": x["ask0"], "bid": x["bid"], "left": x["left"], "period": x["period"],
                   "lead": x["lead"], "pay": pay, "cost": cost, "cost_s": cost_s, "settle": settle,
                   "pnl": None if pay is None else C * pay - cost, "pnl_s": None if pay is None else C * pay - cost_s,
                   "pnl_mid": None if (pay is None or mid is None) else C * (pay - mid),
                   "date": et_date(x["t"]), "week": datetime.fromtimestamp(x["t"], timezone.utc).strftime("%G-W%V")})
    unres = [p for p in ps if p["pnl"] is None]
    ps = [p for p in ps if p["pnl"] is not None]
    n = len(ps)
    months = float(P["window_days"]) / float(P["month_days"])
    bank = float(P["bank_usd"])
    pn = [p["pnl"] for p in ps]
    tot, tot_s = sum(pn), sum(p["pnl_s"] for p in ps)
    m_, t_cl = c.mean_t(pn)
    losses = sum(1 for p in ps if p["pnl"] < 0)
    stake = sum(p["cost"] for p in ps)
    C = int(P["contracts"])
    qstar = sum(p["cost"] * (C - p["cost"]) / C for p in ps) / stake if stake else float("nan")
    z = binom_z(n, losses, qstar) if n else float("nan")
    t_main = min([x for x in (t_cl, z) if x is not None and not math.isnan(x)] or [0.0]) if n >= 2 else 0.0
    by_date, by_week = defaultdict(float), defaultdict(float)
    for p in ps:
        by_date[p["date"]] += p["pnl"]
        by_week[p["week"]] += p["pnl"]
    best = max([max(pn, default=0.0), max(by_date.values(), default=0.0), max(by_week.values(), default=0.0)])
    pct = lambda usd: usd / bank / months * 100.0  # noqa: E731
    _, t_date = c.clustered_t(pn, [p["date"] for p in ps]) if n >= 2 else (None, None)
    wins = sum(1 for p in ps if p["pay"] == 1.0)

    def grp(key):
        d = defaultdict(list)
        for p in ps:
            d[key(p)].append(p)
        return {str(k): {"n": len(v), "usd": round(sum(x["pnl"] for x in v), 2),
                         "per_dollar": round(sum(x["pnl"] for x in v) / sum(x["cost"] for x in v), 5),
                         "losses": sum(1 for x in v if x["pnl"] < 0),
                         "mean_fill": round(st.mean(x["q"] for x in v), 4)} for k, v in sorted(d.items())}

    mids = [p["pnl_mid"] for p in ps if p["pnl_mid"] is not None]
    mm, tm = c.mean_t(mids)
    tp = tape(ps)
    ev_n = [tp.get(f"{p['ticker']}|{p['f']}") for p in ps]
    known = [v for v in ev_n if v is not None]
    big = [p for p, v in zip(ps, ev_n) if v is not None and v >= int(P["contracts"])]
    al = sorted(aligns)
    al_med = al[len(al) // 2] if al else float("nan")
    align_bad = int(len(al) < int(P["align_min_events"]) or al_med > float(P["align_max_median_s"]))
    matched = len(games)
    metrics = {
        "units": n, "t": round(t_main, 4),
        "pct_month": round(pct(tot), 4), "stress_pct_month": round(pct(tot_s), 4),
        "pct_month_without_best": round(pct(tot - best), 4),
        "usd_month": round(tot / months, 2), "bank_usd": bank,
        "mismatch_share": round(mism / mism_n, 4) if mism_n else 1.0,
        "align_bad": align_bad,
        "espn_failed_share": round(cnt["espn_failed"] / matched, 4) if matched else 1.0,
        "candles_failed_share": round(cnt["candles_failed"] / matched, 4) if matched else 1.0,
        "t_classic": round(t_cl, 4) if t_cl is not None else None, "z_binom": round(z, 4),
        "t_by_date": round(t_date, 4) if t_date is not None else None,
        "losses": losses, "q_star": round(qstar, 5), "loss_rate": round(losses / n, 5) if n else None,
        "win_rate": round(wins / n, 5) if n else None, "mean_fill": round(st.mean(p["q"] for p in ps), 5) if n else None,
        "win_minus_ask_cents": round((wins / n - st.mean(p["q"] for p in ps)) * 100, 3) if n else None,
        "per_dollar": round(tot / stake, 5) if stake else None,
        "per_dollar_stress": round(tot_s / sum(p["cost_s"] for p in ps), 5) if n else None,
        "pnl_usd": round(tot, 2), "pnl_stress_usd": round(tot_s, 2), "months": round(months, 4),
        "fills_per_day": round(n / float(P["window_days"]), 3),
        "best_removed_usd": round(best, 2),
        "unresolved": len(unres),
    }
    out = {"metrics": metrics,
           "counts": {"matched_games": matched, **cnt, "mismatch": mism, "mismatch_checked": mism_n,
                      "signal_minutes": len(cands), **{f"status_{k}": v for k, v in status.items()}},
           "by_league": grp(lambda p: p["series"]), "by_fill_cents": grp(lambda p: round(p["q"] * 100)),
           "by_seconds_left": grp(lambda p: "0-60" if p["left"] <= 60 else ("61-180" if p["left"] <= 180 else "181-300")),
           "by_period": grp(lambda p: "overtime" if p["period"] > SER[p["series"]]["final_period"] else "regulation"),
           "by_half": grp(lambda p: "first" if p["t"] < ts("2026-11-05T00:00:00Z") else "second"),
           "midpoint": {"n": len(mids), "mean_usd": round(mm, 4) if mm is not None else None,
                        "t": round(tm, 3) if tm is not None else None,
                        "per_dollar": round(sum(mids) / sum(p["cost"] for p in ps if p["pnl_mid"] is not None), 5)
                        if mids else None},
           "tape": {"known": len(known), "median_contracts": st.median(known) if known else None,
                    "share_ge_stake": round(len(big) / len(known), 4) if known else None,
                    "pnl_usd_ge_stake": round(sum(p["pnl"] for p in big), 2), "n_ge_stake": len(big)},
           "align": {"events": len(al), "median_s": al_med,
                     "quartiles_s": [al[len(al) // 4], al[3 * len(al) // 4]] if al else None},
           "best": {"game": round(max(pn, default=0.0), 2),
                    "date": max(by_date.items(), key=lambda kv: kv[1]) if by_date else None,
                    "week": max(by_week.items(), key=lambda kv: kv[1]) if by_week else None},
           "dates_with_fill": len(by_date)}
    wgz(WORK / "positions.json.gz", [{k: v for k, v in p.items()} for p in ps])
    (HERE / "results.json").write_text(json.dumps(out, indent=1, default=str))
    print(json.dumps(out["metrics"], indent=1))
    return 0


if __name__ == "__main__":
    cmd = sys.argv[1] if len(sys.argv) > 1 else ""
    fn = {"list": cmd_list, "espn": cmd_espn, "candles": cmd_candles, "sim": cmd_sim}.get(cmd)
    if not fn:
        raise SystemExit(__doc__)
    raise SystemExit(fn())
